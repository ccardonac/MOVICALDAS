"""Tareas explícitas de inicialización, catálogo sintético y retención."""

import argparse
from datetime import timedelta
from getpass import getpass

from pydantic import EmailStr, TypeAdapter, ValidationError
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from movicaldas.domain.transport import Role
from movicaldas.infrastructure.database.connection import Base, build_engine, utc_now
from movicaldas.infrastructure.database.identity import SqlIdentity
from movicaldas.infrastructure.database.models import (
    AuditEvent,
    AuthSession,
    Operator,
    PasswordReset,
    Position,
    Route,
    Stop,
    Vehicle,
)
from movicaldas.infrastructure.security.credentials import ArgonCredentials
from movicaldas.shared.config import Settings
from movicaldas.simulator.catalog import ROUTES

AUDIT_RETENTION_DAYS = 90
DEMO_OPERATOR_ID = "operador-demostracion"


def create_admin(db: Session, email: str, name: str, password: str) -> str:
    """Crea una cuenta administrativa a partir de credenciales explícitas."""
    if not 12 <= len(password) <= 128 or not 2 <= len(name.strip()) <= 100:
        raise ValueError("Usa un nombre válido y una contraseña de 12 a 128 caracteres.")
    try:
        email = str(TypeAdapter(EmailStr).validate_python(email)).lower()
    except ValidationError as error:
        raise ValueError("Ingresa una dirección de correo válida.") from error
    repository = SqlIdentity(db)
    if repository.by_email(email):
        raise ValueError("Ya existe una cuenta con este correo.")
    user = repository.add(
        email, name.strip(), ArgonCredentials().hash_password(password), Role.ADMIN
    )
    repository.audit(user.id, "admin_created", "account")
    db.commit()
    return user.id


def seed_catalog(db: Session) -> int:
    """Agrega un catálogo sintético idempotente sin cuentas ni tarifas ficticias oficiales."""
    if db.get(Operator, DEMO_OPERATOR_ID) is None:
        db.add(Operator(id=DEMO_OPERATOR_ID, name="Operador sintético MOVICALDAS"))
        db.flush()
    created = 0
    for route in ROUTES:
        for direction in route.directions:
            route_id = route.id if direction.id == "outbound" else f"{route.id}-inbound"
            if db.get(Route, route_id) is not None:
                continue
            first, last = direction.stops[0], direction.stops[-1]
            db.add(
                Route(
                    id=route_id,
                    operator_id=DEMO_OPERATOR_ID,
                    name=route.name,
                    kind=route.type,
                    origin=first.name,
                    destination=last.name,
                    direction=direction.id,
                    synthetic=True,
                )
            )
            db.flush()
            for order, stop in enumerate(direction.stops, start=1):
                db.add(
                    Stop(
                        route_id=route_id,
                        name=stop.name,
                        sequence=order,
                        latitude=stop.lat,
                        longitude=stop.lon,
                    )
                )
            created += 1
    for index in range(1, 4):
        code = f"DEMO-{index:02d}"
        if db.scalar(select(Vehicle.id).where(Vehicle.code == code)) is None:
            db.add(Vehicle(operator_id=DEMO_OPERATOR_ID, code=code))
    db.commit()
    return created


def purge_data(db: Session, gps_days: int) -> None:
    """Elimina credenciales vencidas, GPS histórico y auditoría fuera de su retención."""
    now = utc_now()
    db.execute(delete(AuthSession).where(AuthSession.expires_at <= now))
    db.execute(delete(PasswordReset).where(PasswordReset.expires_at <= now))
    db.execute(delete(Position).where(Position.recorded_at < now - timedelta(days=gps_days)))
    db.execute(
        delete(AuditEvent).where(AuditEvent.created_at < now - timedelta(days=AUDIT_RETENTION_DAYS))
    )
    db.commit()


def main() -> None:
    """Ejecuta tareas de mantenimiento mediante parámetros de terminal."""
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    admin = sub.add_parser("admin", help="Crear un administrador inicial")
    admin.add_argument("--email", required=True)
    admin.add_argument("--name", required=True)
    sub.add_parser("seed", help="Cargar catálogo y vehículos sintéticos")
    sub.add_parser("purge", help="Eliminar credenciales y registros vencidos")
    args = parser.parse_args()
    settings = Settings.from_env()
    engine = build_engine(settings.database_url)
    try:
        if engine.dialect.name == "sqlite" and settings.environment != "production":
            Base.metadata.create_all(engine)
        with Session(engine) as db:
            if args.command == "admin":
                password = getpass("Contraseña para administrador: ")
                if password != getpass("Confirma la contraseña: "):
                    parser.error("Las contraseñas no coinciden.")
                create_admin(db, args.email, args.name, password)
                print("Administrador creado.")
            elif args.command == "seed":
                print(f"Recorridos sintéticos añadidos: {seed_catalog(db)}.")
            else:
                purge_data(db, settings.gps_retention_days)
                print("Se aplicaron los plazos de retención configurados.")
    except ValueError as error:
        parser.error(str(error))
    finally:
        engine.dispose()


if __name__ == "__main__":
    main()
