"""Registro, autenticación y gestión de perfiles y favoritos."""

from fastapi import APIRouter, BackgroundTasks, Request, Response
from sqlalchemy import select, update

from movicaldas.domain.transport import Role, RuleViolation
from movicaldas.infrastructure.database.connection import utc_now
from movicaldas.infrastructure.database.identity import SqlIdentity, account_from
from movicaldas.infrastructure.database.models import Favorite, Route, Trip, User
from movicaldas.infrastructure.security.mailer import send_recovery_email

from .dependencies import COOKIE_NAME, Auth, CurrentAccount, Db, settings_of
from .schemas import (
    DeleteAccount,
    EmailRequest,
    Identifier,
    Login,
    Register,
    Reset,
    SessionView,
    UserUpdate,
    UserView,
)

router = APIRouter(prefix="/api/v1", tags=["Cuentas"])


def drop_cookie(response: Response, request: Request) -> None:
    """Elimina la cookie con los mismos atributos que se usaron para emitirla."""
    response.delete_cookie(
        COOKIE_NAME, secure=settings_of(request).secure_cookies, httponly=True, samesite="lax"
    )


@router.post("/auth/register", status_code=201)
def register(payload: Register, service: Auth, db: Db) -> UserView:
    account = service.register(str(payload.email).lower(), payload.name, payload.password)
    db.commit()
    return UserView.for_account(account)


@router.post("/auth/login")
def login(
    payload: Login, service: Auth, db: Db, request: Request, response: Response
) -> SessionView:
    try:
        account, token, csrf = service.login(
            str(payload.email).lower(), payload.password, utc_now()
        )
    except RuleViolation:
        db.commit()  # Conserva el evento de acceso denegado sin guardar datos de credenciales.
        raise
    previous = request.cookies.get(COOKIE_NAME)
    if previous:
        service.repository.delete_session(service.credentials.digest(previous))
    db.commit()
    settings = settings_of(request)
    response.set_cookie(
        COOKIE_NAME,
        token,
        max_age=settings.session_ttl_minutes * 60,
        secure=settings.secure_cookies,
        httponly=True,
        samesite="lax",
    )
    return SessionView(user=UserView.for_account(account), csrf_token=csrf)


@router.get("/auth/session")
def session(account: CurrentAccount, request: Request, service: Auth) -> SessionView:
    token = request.cookies[COOKIE_NAME]
    return SessionView(
        user=UserView.for_account(account), csrf_token=service.credentials.csrf(token)
    )


@router.post("/auth/logout", status_code=204)
def logout(
    account: CurrentAccount, request: Request, response: Response, service: Auth, db: Db
) -> None:
    service.repository.delete_session(service.credentials.digest(request.cookies[COOKIE_NAME]))
    service.repository.audit(account.id, "logout", "account")
    db.commit()
    drop_cookie(response, request)


@router.post("/auth/password/forgot", status_code=202)
def forgot(
    payload: EmailRequest, request: Request, service: Auth, db: Db, tasks: BackgroundTasks
) -> dict[str, str]:
    settings = settings_of(request)
    if not settings.smtp_enabled:
        raise RuleViolation("La recuperación por correo no está habilitada.", 503)
    email = str(payload.email).lower()
    token = service.issue_reset(email, utc_now())
    db.commit()
    if token:
        tasks.add_task(send_recovery_email, settings, email, token)
    return {"message": "Si existe una cuenta activa, recibirás un enlace de recuperación."}


@router.post("/auth/password/reset", status_code=204)
def reset(payload: Reset, request: Request, response: Response, service: Auth, db: Db) -> None:
    service.reset(payload.token, payload.password, utc_now())
    db.commit()
    drop_cookie(response, request)


@router.get("/users/me")
def profile(account: CurrentAccount) -> UserView:
    return UserView.for_account(account)


@router.patch("/users/me")
def update_profile(payload: UserUpdate, account: CurrentAccount, db: Db) -> UserView:
    user = db.get_one(User, account.id)
    for key, value in payload.model_dump(exclude_none=True).items():
        setattr(user, key, value)
    db.commit()
    return UserView.for_account(account_from(user))


@router.delete("/users/me", status_code=204)
def delete_account(
    payload: DeleteAccount,
    account: CurrentAccount,
    request: Request,
    response: Response,
    service: Auth,
    db: Db,
) -> None:
    if account.role == Role.ADMIN:
        raise RuleViolation("Otro administrador debe gestionar la eliminación de tu cuenta.", 409)
    if not service.credentials.verify(account.password_hash, payload.password):
        raise RuleViolation("La contraseña es incorrecta.", 403)
    db.execute(
        update(Trip)
        .where(Trip.driver_id == account.id, Trip.ended_at.is_(None))
        .values(ended_at=utc_now(), status="finished")
    )
    service.repository.audit(None, "account_deleted", "account")
    db.delete(db.get_one(User, account.id))
    db.commit()
    drop_cookie(response, request)


@router.get("/users/me/favorites")
def favorites(account: CurrentAccount, db: Db) -> list[str]:
    return list(
        db.scalars(
            select(Favorite.route_id)
            .where(Favorite.user_id == account.id)
            .order_by(Favorite.created_at)
        )
    )


@router.put("/users/me/favorites/{route_id}", status_code=204)
def favorite_add(route_id: Identifier, account: CurrentAccount, db: Db) -> None:
    from movicaldas.simulator.catalog import ROUTES

    route = db.get(Route, route_id)
    if not (route and route.active) and all(item.id != route_id for item in ROUTES):
        raise RuleViolation("Ruta no encontrada.", 404)
    if db.get(Favorite, (account.id, route_id)) is None:
        db.add(Favorite(user_id=account.id, route_id=route_id))
        db.commit()


@router.delete("/users/me/favorites/{route_id}", status_code=204)
def favorite_remove(route_id: Identifier, account: CurrentAccount, db: Db) -> None:
    favorite = db.get(Favorite, (account.id, route_id))
    if favorite:
        db.delete(favorite)
        db.commit()


def invalidate_sessions(account_id: str, db: Db) -> None:
    """Revoca las sesiones de una cuenta tras un cambio administrativo de acceso."""
    from sqlalchemy import delete

    from movicaldas.infrastructure.database.models import AuthSession, PasswordReset

    db.execute(delete(AuthSession).where(AuthSession.user_id == account_id))
    db.execute(delete(PasswordReset).where(PasswordReset.user_id == account_id))
    SqlIdentity(db).audit(account_id, "sessions_revoked", "account")
