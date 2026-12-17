"""Dependencias de los adaptadores HTTP y verificación de permisos."""

from collections.abc import Generator
from datetime import timedelta
from hmac import compare_digest
from typing import Annotated

from fastapi import Depends, Request
from sqlalchemy.orm import Session

from movicaldas.application.accounts import Account, AuthService
from movicaldas.domain.transport import Role, RuleViolation
from movicaldas.infrastructure.database.connection import utc_now
from movicaldas.infrastructure.database.identity import SqlIdentity
from movicaldas.infrastructure.security.credentials import ArgonCredentials
from movicaldas.shared.config import Settings

COOKIE_NAME = "movicaldas_session"


def database(request: Request) -> Generator[Session, None, None]:
    """Ofrece una transacción por solicitud y revierte al cerrar si quedó pendiente."""
    with Session(request.app.state.engine, expire_on_commit=False) as db:
        yield db


def settings_of(request: Request) -> Settings:
    """Obtiene la configuración inyectada al construir el servidor."""
    settings: Settings = request.app.state.settings
    return settings


def credentials_of(request: Request) -> ArgonCredentials:
    """Obtiene la instancia criptográfica compartida de la aplicación."""
    credentials: ArgonCredentials = request.app.state.credentials
    return credentials


Db = Annotated[Session, Depends(database)]


def auth_service(db: Db, request: Request) -> AuthService:
    """Conecta el caso de uso con su adaptador de persistencia."""
    return AuthService(
        SqlIdentity(db),
        credentials_of(request),
        timedelta(minutes=settings_of(request).session_ttl_minutes),
    )


Auth = Annotated[AuthService, Depends(auth_service)]


def current_account(request: Request, service: Auth) -> Account:
    """Autoriza la lectura por sesión y comprueba CSRF para escrituras."""
    token = request.cookies.get(COOKIE_NAME)
    account = service.authenticate(token, utc_now())
    if request.method not in {"GET", "HEAD", "OPTIONS"} and (
        token is None
        or not compare_digest(
            request.headers.get("X-CSRF-Token", "").encode(),
            service.credentials.csrf(token).encode(),
        )
    ):
        raise RuleViolation("La verificación de la solicitud falló. Actualiza la página.", 403)
    return account


CurrentAccount = Annotated[Account, Depends(current_account)]


def admin_account(account: CurrentAccount) -> Account:
    """Restringe administración a las cuentas con ese rol asignado."""
    if account.role != Role.ADMIN:
        raise RuleViolation("Esta acción requiere el rol de administrador.", 403)
    return account


def driver_account(account: CurrentAccount) -> Account:
    """Restringe el módulo de transmisión a conductores autenticados."""
    if account.role != Role.DRIVER:
        raise RuleViolation("Esta acción requiere el rol de conductor.", 403)
    return account


AdminAccount = Annotated[Account, Depends(admin_account)]
DriverAccount = Annotated[Account, Depends(driver_account)]
