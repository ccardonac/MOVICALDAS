"""Catálogo administrado y posiciones autorizadas de la instalación."""

from fastapi import APIRouter, Request
from sqlalchemy import select

from movicaldas.domain.transport import Role, RuleViolation
from movicaldas.infrastructure.database.models import (
    Fare,
    Incident,
    Operator,
    Route,
    Schedule,
    Stop,
)
from movicaldas.infrastructure.database.read_models import active_positions, row_data

from .dependencies import CurrentAccount, Db, settings_of

router = APIRouter(prefix="/api/v1/operations", tags=["Operación"])


@router.get("/catalog")
def catalog(db: Db, origin: str = "", destination: str = "") -> dict[str, object]:
    """Entrega rutas publicadas por la administración, separadas del simulador."""
    query = (
        select(Route)
        .join(Operator, Operator.id == Route.operator_id)
        .where(Route.active, Operator.active)
    )
    for column, search in ((Route.origin, origin), (Route.destination, destination)):
        if search.strip():
            query = query.where(column.icontains(search.strip()[:100], autoescape=True))
    routes = list(db.scalars(query.order_by(Route.name).limit(250)))
    ids = [route.id for route in routes]
    operators = list(
        db.scalars(select(Operator).where(Operator.active).order_by(Operator.name).limit(250))
    )
    stops = db.scalars(select(Stop).where(Stop.route_id.in_(ids)).order_by(Stop.sequence)).all()
    schedules = db.scalars(select(Schedule).where(Schedule.route_id.in_(ids))).all()
    fares = db.scalars(select(Fare).where(Fare.route_id.in_(ids))).all()
    return {
        "source": "managed_catalog",
        "operators": [row_data(item, ("id", "name", "website")) for item in operators],
        "routes": [
            row_data(
                item,
                (
                    "id",
                    "operator_id",
                    "name",
                    "kind",
                    "origin",
                    "destination",
                    "direction",
                    "synthetic",
                ),
            )
            for item in routes
        ],
        "stops": [
            row_data(item, ("id", "route_id", "name", "sequence", "latitude", "longitude"))
            for item in stops
        ],
        "schedules": [
            row_data(
                item,
                (
                    "id",
                    "route_id",
                    "day_group",
                    "first_departure",
                    "last_departure",
                    "headway_minutes",
                ),
            )
            for item in schedules
        ],
        "fares": [row_data(item, ("id", "route_id", "label", "price_cop")) for item in fares],
    }


@router.get("/vehicles")
def vehicles(request: Request, db: Db) -> dict[str, object]:
    """Muestra posiciones operacionales únicamente si se autorizó su publicación."""
    enabled = settings_of(request).public_positions_enabled
    return {"enabled": enabled, "vehicles": active_positions(db) if enabled else []}


@router.get("/operator")
def operator(account: CurrentAccount, db: Db) -> dict[str, object]:
    """Entrega posiciones vigentes únicamente a la empresa de la cuenta."""
    if account.role != Role.OPERATOR or account.operator_id is None:
        raise RuleViolation("Esta acción requiere una cuenta vinculada a un operador.", 403)
    company = db.get(Operator, account.operator_id)
    if company is None or not company.active:
        raise RuleViolation("El operador está inactivo.", 403)
    return {
        "operator_id": account.operator_id,
        "vehicles": active_positions(db, operator_id=account.operator_id),
    }


@router.get("/notices")
def notices(db: Db) -> list[dict[str, object]]:
    """Expone solo avisos redactados y aprobados por administración."""
    rows = db.scalars(
        select(Incident)
        .where(Incident.status == "reviewed", Incident.public_notice.is_not(None))
        .order_by(Incident.created_at.desc())
        .limit(50)
    )
    return [row_data(item, ("id", "kind", "public_notice", "created_at")) for item in rows]
