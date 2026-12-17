"""Consultas de lectura para los paneles y los datos públicos autorizados."""

from collections.abc import Iterable
from datetime import timedelta

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from .connection import Base, utc_now
from .models import Assignment, Incident, Operator, Position, Route, Trip, User, Vehicle


def row_data(instance: Base, fields: Iterable[str]) -> dict[str, object]:
    """Proyecta exclusivamente los campos incluidos en el contrato HTTP."""
    return {name: getattr(instance, name) for name in fields}


def active_positions(db: Session, *, operator_id: str | None = None) -> list[dict[str, object]]:
    """Proyecta solo el punto más reciente de vehículos en servicio."""
    now = utc_now()
    rank = func.row_number().over(
        partition_by=Position.trip_id, order_by=(Position.recorded_at.desc(), Position.id.desc())
    )
    newest = (
        select(Position.id.label("position_id"), rank.label("rank"))
        .where(Position.recorded_at >= now - timedelta(minutes=2))
        .subquery()
    )
    query = (
        select(Position, Trip, Vehicle, Route)
        .join(newest, newest.c.position_id == Position.id)
        .join(Trip, Trip.id == Position.trip_id)
        .join(Vehicle, Vehicle.id == Trip.vehicle_id)
        .join(Route, Route.id == Trip.route_id)
        .join(Operator, Operator.id == Route.operator_id)
        .join(
            Assignment,
            (Assignment.driver_id == Trip.driver_id)
            & (Assignment.vehicle_id == Vehicle.id)
            & (Assignment.route_id == Route.id),
        )
        .where(newest.c.rank == 1, Trip.ended_at.is_(None), Trip.gps_consent_at.is_not(None))
        .where(Position.recorded_at >= Trip.gps_consent_at)
        .where(Vehicle.active, Route.active, Operator.active, Assignment.active)
        .order_by(Vehicle.code)
        .limit(250)
    )
    if operator_id is not None:
        query = query.where(Vehicle.operator_id == operator_id, Route.operator_id == operator_id)
    return [
        {
            "id": vehicle.id,
            "code": vehicle.code,
            "route_id": route.id,
            "direction": route.direction,
            "latitude": position.latitude,
            "longitude": position.longitude,
            "speed_kmh": position.speed_kmh,
            "recorded_at": position.recorded_at,
            "status": trip.status,
            "source": "authorized",
        }
        for position, trip, vehicle, route in db.execute(query)
    ]


def admin_counts(db: Session) -> dict[str, int]:
    """Cuenta registros independientes para el tablero y los reportes."""
    return {
        "users": db.scalar(select(func.count()).select_from(User)) or 0,
        "vehicles": db.scalar(select(func.count()).select_from(Vehicle)) or 0,
        "routes": db.scalar(select(func.count()).select_from(Route)) or 0,
        "active_trips": db.scalar(
            select(func.count()).select_from(Trip).where(Trip.ended_at.is_(None))
        )
        or 0,
        "open_incidents": db.scalar(
            select(func.count()).select_from(Incident).where(Incident.status == "open")
        )
        or 0,
    }
