"""Flujos de conducción, consentimiento, posición y novedades."""

from datetime import timedelta

from fastapi import APIRouter
from sqlalchemy import select
from sqlalchemy.orm import Session

from movicaldas.application.accounts import POLICY_VERSION
from movicaldas.domain.transport import RuleViolation
from movicaldas.infrastructure.database.connection import utc_now
from movicaldas.infrastructure.database.identity import SqlIdentity
from movicaldas.infrastructure.database.models import (
    Assignment,
    Incident,
    Operator,
    Position,
    Route,
    Trip,
    Vehicle,
)
from movicaldas.infrastructure.database.read_models import row_data

from .dependencies import Db, DriverAccount
from .schemas import Identifier, IncidentInput, PositionInput, ServiceUpdate, StartTrip

router = APIRouter(prefix="/api/v1/driver", tags=["Conductores"])
trip_fields = ("id", "route_id", "vehicle_id", "started_at", "ended_at", "status", "gps_consent_at")


def owned_trip(db: Session, trip_id: str, driver_id: str, *, open_only: bool) -> Trip:
    """Impide que un conductor consulte o modifique recorridos ajenos."""
    trip = db.scalar(
        select(Trip).where(Trip.id == trip_id, Trip.driver_id == driver_id).with_for_update()
    )
    if trip is None:
        raise RuleViolation("Recorrido no encontrado.", 404)
    if open_only and trip.ended_at is not None:
        raise RuleViolation("El recorrido ya finalizó.")
    return trip


@router.get("/assignments")
def assignments(account: DriverAccount, db: Db) -> list[dict[str, object]]:
    query = (
        select(Assignment, Route, Vehicle)
        .join(Route, Route.id == Assignment.route_id)
        .join(Vehicle, Vehicle.id == Assignment.vehicle_id)
        .join(Operator, Operator.id == Route.operator_id)
        .where(
            Assignment.driver_id == account.id,
            Assignment.active,
            Route.active,
            Vehicle.active,
            Operator.active,
            Operator.id == account.operator_id,
        )
        .order_by(Route.name, Vehicle.code)
    )
    return [
        {
            "id": item.id,
            "route_id": route.id,
            "route_name": route.name,
            "direction": route.direction,
            "vehicle_id": vehicle.id,
            "vehicle_code": vehicle.code,
        }
        for item, route, vehicle in db.execute(query)
    ]


@router.get("/trips/active")
def active_trip(account: DriverAccount, db: Db) -> dict[str, object] | None:
    trip = db.scalar(select(Trip).where(Trip.driver_id == account.id, Trip.ended_at.is_(None)))
    return row_data(trip, trip_fields) if trip else None


def require_assignment(route_id: str, vehicle_id: str, account: DriverAccount, db: Db) -> None:
    """Comprueba que la asignación siga activa incluso durante un recorrido."""
    eligible = db.scalar(
        select(Assignment.id)
        .join(Route, Route.id == Assignment.route_id)
        .join(Vehicle, Vehicle.id == Assignment.vehicle_id)
        .join(Operator, Operator.id == Route.operator_id)
        .where(
            Assignment.driver_id == account.id,
            Assignment.route_id == route_id,
            Assignment.vehicle_id == vehicle_id,
            Assignment.active,
            Route.active,
            Vehicle.active,
            Operator.active,
            Operator.id == account.operator_id,
            Vehicle.operator_id == Operator.id,
        )
    )
    if eligible is None:
        raise RuleViolation("La ruta y el vehículo no están asignados a tu cuenta.", 403)


@router.post("/trips", status_code=201)
def start_trip(payload: StartTrip, account: DriverAccount, db: Db) -> dict[str, object]:
    require_assignment(payload.route_id, payload.vehicle_id, account, db)
    trip = Trip(driver_id=account.id, **payload.model_dump())
    db.add(trip)
    SqlIdentity(db).audit(account.id, "trip_started", "trip")
    db.commit()
    return row_data(trip, trip_fields)


@router.post("/trips/{trip_id}/position", status_code=201)
def save_position(
    trip_id: Identifier, payload: PositionInput, account: DriverAccount, db: Db
) -> dict[str, object]:
    trip = owned_trip(db, trip_id, account.id, open_only=True)
    require_assignment(trip.route_id, trip.vehicle_id, account, db)
    now = utc_now()
    previous = db.scalar(
        select(Position.recorded_at)
        .where(Position.trip_id == trip_id)
        .order_by(Position.recorded_at.desc())
        .limit(1)
    )
    if previous is not None and now - previous < timedelta(seconds=2):
        raise RuleViolation("Espera dos segundos entre reportes de ubicación.", 429)
    if trip.gps_consent_at is None:
        trip.gps_consent_at = now
        trip.gps_consent_version = POLICY_VERSION
        SqlIdentity(db).audit(account.id, "gps_consent", "trip")
    position = Position(trip_id=trip_id, recorded_at=now, **payload.model_dump(exclude={"consent"}))
    db.add(position)
    db.commit()
    return {"id": position.id, "recorded_at": position.recorded_at}


@router.patch("/trips/{trip_id}/status")
def save_status(
    trip_id: Identifier, payload: ServiceUpdate, account: DriverAccount, db: Db
) -> dict[str, object]:
    trip = owned_trip(db, trip_id, account.id, open_only=True)
    require_assignment(trip.route_id, trip.vehicle_id, account, db)
    trip.status = payload.status.value
    SqlIdentity(db).audit(account.id, "trip_status_changed", "trip")
    db.commit()
    return row_data(trip, trip_fields)


@router.delete("/trips/{trip_id}/position", status_code=204)
def stop_sharing(trip_id: Identifier, account: DriverAccount, db: Db) -> None:
    trip = owned_trip(db, trip_id, account.id, open_only=True)
    trip.gps_consent_at = None
    trip.gps_consent_version = None
    SqlIdentity(db).audit(account.id, "gps_consent_withdrawn", "trip")
    db.commit()


@router.post("/trips/{trip_id}/finish")
def finish_trip(trip_id: Identifier, account: DriverAccount, db: Db) -> dict[str, object]:
    trip = owned_trip(db, trip_id, account.id, open_only=False)
    if trip.ended_at is None:
        trip.ended_at = utc_now()
        trip.status = "finished"
        SqlIdentity(db).audit(account.id, "trip_finished", "trip")
        db.commit()
    return row_data(trip, trip_fields)


@router.post("/incidents", status_code=201)
def report_incident(payload: IncidentInput, account: DriverAccount, db: Db) -> dict[str, object]:
    trip = owned_trip(db, payload.trip_id, account.id, open_only=True)
    require_assignment(trip.route_id, trip.vehicle_id, account, db)
    incident = Incident(**payload.model_dump(mode="json"))
    db.add(incident)
    SqlIdentity(db).audit(account.id, "incident_reported", "incident")
    db.commit()
    return row_data(incident, ("id", "trip_id", "kind", "status", "created_at"))
