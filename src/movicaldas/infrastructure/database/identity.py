"""Implementación SQLAlchemy del puerto de identidad."""

from datetime import datetime

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from movicaldas.application.accounts import POLICY_VERSION, Account
from movicaldas.domain.transport import Role

from .models import AuditEvent, AuthSession, PasswordReset, User


def account_from(user: User) -> Account:
    """Copia un usuario de base de datos al modelo de aplicación."""
    return Account(
        user.id,
        user.email,
        user.name,
        user.role,
        user.operator_id,
        user.theme,
        user.active,
        user.password_hash,
    )


class SqlIdentity:
    """Almacena usuarios, credenciales derivadas y eventos de identidad."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def by_email(self, email: str, *, lock: bool = False) -> Account | None:
        query = select(User).where(User.email == email)
        user = self.db.scalar(query.with_for_update() if lock else query)
        return account_from(user) if user else None

    def add(self, email: str, name: str, password_hash: str, role: Role) -> Account:
        user = User(
            email=email,
            name=name,
            password_hash=password_hash,
            role=role.value,
            consent_version=POLICY_VERSION,
        )
        self.db.add(user)
        self.db.flush()
        return account_from(user)

    def add_session(self, digest: str, user_id: str, until: datetime) -> None:
        self.db.add(AuthSession(digest=digest, user_id=user_id, expires_at=until))

    def authenticated(self, digest: str, now: datetime) -> Account | None:
        user = self.db.scalar(
            select(User)
            .join(AuthSession, AuthSession.user_id == User.id)
            .where(AuthSession.digest == digest, AuthSession.expires_at > now, User.active)
        )
        return account_from(user) if user else None

    def delete_session(self, digest: str) -> None:
        self.db.execute(delete(AuthSession).where(AuthSession.digest == digest))

    def add_reset(self, digest: str, user_id: str, until: datetime) -> None:
        self.db.execute(delete(PasswordReset).where(PasswordReset.user_id == user_id))
        self.db.add(PasswordReset(digest=digest, user_id=user_id, expires_at=until))

    def consume_reset(self, digest: str, now: datetime, password_hash: str) -> str | None:
        identity = self.db.scalar(
            select(PasswordReset.user_id).where(
                PasswordReset.digest == digest, PasswordReset.expires_at > now
            )
        )
        if identity is None:
            return None
        user = self.db.scalar(
            select(User).where(User.id == identity, User.active).with_for_update()
        )
        if user is None:
            return None
        used = self.db.scalar(
            delete(PasswordReset)
            .where(PasswordReset.digest == digest, PasswordReset.expires_at > now)
            .returning(PasswordReset.user_id)
        )
        if used is None:
            return None
        user.password_hash = password_hash
        self.db.execute(delete(AuthSession).where(AuthSession.user_id == user.id))
        return user.id

    def audit(self, actor_id: str | None, action: str, resource: str) -> None:
        self.db.add(AuditEvent(actor_id=actor_id, action=action, resource=resource))
