"""Casos de uso de identidad y sesiones contra puertos de persistencia."""

from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Protocol

from movicaldas.domain.transport import Role, RuleViolation

POLICY_VERSION = "2026-12-16"


@dataclass(frozen=True)
class Account:
    """Información necesaria para administrar una cuenta y verificar su acceso."""

    id: str
    email: str
    name: str
    role: str
    operator_id: str | None
    theme: str
    active: bool
    password_hash: str


class IdentityRepository(Protocol):
    """Límite entre los casos de uso y el almacenamiento de identidades."""

    def by_email(self, email: str, *, lock: bool = False) -> Account | None: ...
    def add(self, email: str, name: str, password_hash: str, role: Role) -> Account: ...
    def add_session(self, digest: str, user_id: str, until: datetime) -> None: ...
    def authenticated(self, digest: str, now: datetime) -> Account | None: ...
    def delete_session(self, digest: str) -> None: ...
    def add_reset(self, digest: str, user_id: str, until: datetime) -> None: ...
    def consume_reset(self, digest: str, now: datetime, password_hash: str) -> str | None: ...
    def audit(self, actor_id: str | None, action: str, resource: str) -> None: ...


class Credentials(Protocol):
    """Operaciones criptográficas sin vincular al dominio con una biblioteca concreta."""

    def hash_password(self, password: str) -> str: ...
    def verify(self, password_hash: str | None, password: str) -> bool: ...
    def new_token(self) -> str: ...
    def digest(self, token: str) -> str: ...
    def csrf(self, token: str) -> str: ...


@dataclass(frozen=True)
class AuthService:
    """Orquesta sesiones opacas y recuperación de contraseñas de un solo uso."""

    repository: IdentityRepository
    credentials: Credentials
    session_duration: timedelta

    def register(self, email: str, name: str, password: str) -> Account:
        """Crea exclusivamente cuentas de pasajero desde el registro público."""
        if self.repository.by_email(email):
            raise RuleViolation("Esta dirección ya está registrada.")
        account = self.repository.add(
            email, name, self.credentials.hash_password(password), Role.PASSENGER
        )
        self.repository.audit(account.id, "register", "account")
        return account

    def login(self, email: str, password: str, now: datetime) -> tuple[Account, str, str]:
        """Valida una contraseña y emite una nueva sesión con vencimiento fijo."""
        account = self.repository.by_email(email, lock=True)
        password_hash = account.password_hash if account is not None else None
        verified = self.credentials.verify(password_hash, password)
        if not verified or account is None or not account.active:
            self.repository.audit(None, "login_denied", "account")
            raise RuleViolation("Credenciales incorrectas.", 401)
        token = self.credentials.new_token()
        self.repository.add_session(
            self.credentials.digest(token), account.id, now + self.session_duration
        )
        self.repository.audit(account.id, "login", "account")
        return account, token, self.credentials.csrf(token)

    def authenticate(self, token: str | None, now: datetime) -> Account:
        """Resuelve una sesión vigente y una cuenta habilitada."""
        account = (
            self.repository.authenticated(self.credentials.digest(token), now) if token else None
        )
        if account is None:
            raise RuleViolation("Inicia sesión para continuar.", 401)
        return account

    def issue_reset(self, email: str, now: datetime) -> str | None:
        """Crea un enlace que caduca a los 20 minutos para una cuenta activa."""
        account = self.repository.by_email(email, lock=True)
        if account is None or not account.active:
            return None
        token = self.credentials.new_token()
        self.repository.add_reset(
            self.credentials.digest(token), account.id, now + timedelta(minutes=20)
        )
        self.repository.audit(account.id, "reset_requested", "account")
        return token

    def reset(self, token: str, password: str, now: datetime) -> None:
        """Canjea el enlace de forma atómica y revoca las sesiones previas."""
        actor_id = self.repository.consume_reset(
            self.credentials.digest(token), now, self.credentials.hash_password(password)
        )
        if actor_id is None:
            raise RuleViolation("La solicitud es inválida o ya venció.", 400)
        self.repository.audit(actor_id, "password_reset", "account")
