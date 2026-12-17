"""Administración, auditoría y exportaciones de la instalación."""

from typing import Annotated, NamedTuple

from fastapi import APIRouter, Query, Response
from sqlalchemy import select, update

from movicaldas.domain.transport import Role, RuleViolation
from movicaldas.infrastructure.database.connection import Base, utc_now
from movicaldas.infrastructure.database.identity import SqlIdentity
from movicaldas.infrastructure.database.models import (
    Assignment,
    AuditEvent,
    Fare,
    Incident,
    Operator,
    Route,
    Schedule,
    Stop,
    Trip,
    User,
    Vehicle,
)
from movicaldas.infrastructure.database.read_models import admin_counts, row_data
from movicaldas.infrastructure.reports import ReportFormat, report_bytes

from .accounts import invalidate_sessions
from .dependencies import AdminAccount, Db
from .schemas import (
    AccountRoleUpdate,
    AssignmentInput,
    FareInput,
    Identifier,
    IncidentReview,
    Input,
    OperatorInput,
    RouteInput,
    ScheduleInput,
    StopInput,
    VehicleInput,
)

router = APIRouter(prefix="/api/v1/admin", tags=["Administración"])
Limit = Annotated[int, Query(ge=1, le=250)]
Offset = Annotated[int, Query(ge=0, le=100000)]
user_fields = ("id", "email", "name", "role", "operator_id", "active", "created_at")
incident_fields = ("id", "trip_id", "kind", "description", "status", "public_notice", "created_at")


class Resource(NamedTuple):
    model: type[Base]
    schema: type[Input]


RESOURCES = {
    "operators": Resource(Operator, OperatorInput),
    "routes": Resource(Route, RouteInput),
    "stops": Resource(Stop, StopInput),
    "schedules": Resource(Schedule, ScheduleInput),
    "fares": Resource(Fare, FareInput),
    "vehicles": Resource(Vehicle, VehicleInput),
    "assignments": Resource(Assignment, AssignmentInput),
}


def get_resource(key: str) -> Resource:
    """Restringe CRUD genérico a entidades con un esquema explícito."""
    resource = RESOURCES.get(key)
    if resource is None:
        raise RuleViolation("Recurso administrativo no encontrado.", 404)
    return resource


def fetch_or_fail(db: Db, model: type[Base], object_id: str) -> Base:
    """Entrega una entidad por ID o un error de recurso inexistente."""
    instance = db.get(model, object_id)
    if instance is None:
        raise RuleViolation("Registro no encontrado.", 404)
    return instance


def validate_values(db: Db, model: Input) -> dict[str, object]:
    """Valida referencias operativas antes de escribir una entidad."""
    if isinstance(model, AssignmentInput):
        driver = db.get(User, model.driver_id)
        route = db.get(Route, model.route_id)
        vehicle = db.get(Vehicle, model.vehicle_id)
        if (
            driver is None
            or driver.role != Role.DRIVER
            or not driver.active
            or route is None
            or vehicle is None
            or not route.active
            or not vehicle.active
            or (driver.operator_id, route.operator_id) != (vehicle.operator_id, vehicle.operator_id)
        ):
            raise RuleViolation(
                "Conductor, vehículo y ruta deben estar activos en el mismo operador."
            )
    values = model.model_dump(mode="json")
    if isinstance(model, ScheduleInput):
        values["first_departure"] = model.first_departure.strftime("%H:%M")
        values["last_departure"] = model.last_departure.strftime("%H:%M")
        if model.first_departure > model.last_departure:
            raise RuleViolation("El primer despacho debe ser anterior o igual al último.", 422)
    return values


@router.get("/dashboard")
def dashboard(_admin: AdminAccount, db: Db) -> dict[str, int]:
    return admin_counts(db)


@router.get("/schemas")
def schemas(_admin: AdminAccount) -> dict[str, object]:
    """Entrega las mismas reglas que usa el servidor para formularios administrativos."""
    forms = {key: item.schema for key, item in RESOURCES.items()}
    forms.update(users=AccountRoleUpdate, incidents=IncidentReview)
    return {resource: model.model_json_schema() for resource, model in forms.items()}


@router.get("/audit")
def audit(
    _admin: AdminAccount, db: Db, limit: Limit = 100, offset: Offset = 0
) -> list[dict[str, object]]:
    rows = db.scalars(
        select(AuditEvent).order_by(AuditEvent.created_at.desc()).limit(limit).offset(offset)
    )
    return [
        row_data(event, ("id", "actor_id", "action", "resource", "created_at")) for event in rows
    ]


@router.get("/reports/{output_format}")
def report(output_format: ReportFormat, _admin: AdminAccount, db: Db) -> Response:
    content, media_type = report_bytes(admin_counts(db), output_format)
    return Response(
        content,
        media_type=media_type,
        headers={
            "Content-Disposition": f'attachment; filename="movicaldas-indicadores.{output_format}"'
        },
    )


@router.get("/users")
def users(
    _admin: AdminAccount, db: Db, limit: Limit = 100, offset: Offset = 0
) -> list[dict[str, object]]:
    rows = db.scalars(select(User).order_by(User.created_at.desc()).limit(limit).offset(offset))
    return [row_data(user, user_fields) for user in rows]


@router.get("/users/{user_id}")
def load_user(user_id: Identifier, _admin: AdminAccount, db: Db) -> dict[str, object]:
    return row_data(fetch_or_fail(db, User, user_id), user_fields)


@router.patch("/users/{user_id}")
def update_user(
    user_id: Identifier, payload: AccountRoleUpdate, admin: AdminAccount, db: Db
) -> dict[str, object]:
    if user_id == admin.id:
        raise RuleViolation("Otro administrador debe gestionar tu rol y estado.")
    user = db.scalar(select(User).where(User.id == user_id).with_for_update())
    if user is None:
        raise RuleViolation("Cuenta no encontrada.", 404)
    if payload.role in {Role.DRIVER, Role.OPERATOR}:
        operator = db.get(Operator, payload.operator_id) if payload.operator_id else None
        if operator is None or not operator.active:
            raise RuleViolation("Selecciona un operador habilitado para ese rol.", 422)
    elif payload.operator_id:
        raise RuleViolation("El rol elegido no se asocia a una empresa transportadora.", 422)

    changed = (user.role, user.operator_id, user.active) != (
        payload.role,
        payload.operator_id,
        payload.active,
    )
    if changed:
        if user.role == Role.DRIVER:
            db.execute(
                update(Trip)
                .where(Trip.driver_id == user.id, Trip.ended_at.is_(None))
                .values(ended_at=utc_now(), status="finished")
            )
            db.execute(
                update(Assignment).where(Assignment.driver_id == user.id).values(active=False)
            )
        user.role = payload.role.value
        user.operator_id = payload.operator_id
        user.active = payload.active
        invalidate_sessions(user.id, db)
        SqlIdentity(db).audit(admin.id, "user_access_changed", "account")
        db.commit()
    return row_data(user, user_fields)


@router.get("/incidents")
def incidents(
    _admin: AdminAccount, db: Db, limit: Limit = 100, offset: Offset = 0
) -> list[dict[str, object]]:
    rows = db.scalars(
        select(Incident).order_by(Incident.created_at.desc()).limit(limit).offset(offset)
    )
    return [row_data(incident, incident_fields) for incident in rows]


@router.get("/incidents/{incident_id}")
def load_incident(incident_id: Identifier, _admin: AdminAccount, db: Db) -> dict[str, object]:
    return row_data(fetch_or_fail(db, Incident, incident_id), incident_fields)


@router.patch("/incidents/{incident_id}")
def review_incident(
    incident_id: Identifier, payload: IncidentReview, admin: AdminAccount, db: Db
) -> dict[str, object]:
    incident = db.get(Incident, incident_id)
    if incident is None:
        raise RuleViolation("Incidente no encontrado.", 404)
    incident.status = payload.status.value
    incident.public_notice = (
        payload.public_notice.strip() or None if payload.public_notice else None
    )
    SqlIdentity(db).audit(admin.id, "incident_reviewed", "incident")
    db.commit()
    return row_data(incident, incident_fields)


@router.get("/{resource}")
def list_records(
    resource: str, _admin: AdminAccount, db: Db, limit: Limit = 100, offset: Offset = 0
) -> list[dict[str, object]]:
    record = get_resource(resource)
    rows = db.scalars(select(record.model).order_by("id").limit(limit).offset(offset))
    return [row_data(item, ("id", *record.schema.model_fields)) for item in rows]


@router.get("/{resource}/{object_id}")
def get_record(
    resource: str, object_id: Identifier, _admin: AdminAccount, db: Db
) -> dict[str, object]:
    record = get_resource(resource)
    return row_data(fetch_or_fail(db, record.model, object_id), ("id", *record.schema.model_fields))


@router.post("/{resource}", status_code=201)
def create_record(
    resource: str, payload: dict[str, object], admin: AdminAccount, db: Db
) -> dict[str, object]:
    record = get_resource(resource)
    fields = validate_values(db, record.schema.model_validate(payload))
    item = record.model(**fields)
    db.add(item)
    SqlIdentity(db).audit(admin.id, "record_created", resource)
    db.commit()
    return row_data(item, ("id", *record.schema.model_fields))


@router.patch("/{resource}/{object_id}")
def patch_record(
    resource: str, object_id: Identifier, payload: dict[str, object], admin: AdminAccount, db: Db
) -> dict[str, object]:
    record = get_resource(resource)
    item = fetch_or_fail(db, record.model, object_id)
    previous = row_data(item, record.schema.model_fields)
    fields = validate_values(db, record.schema.model_validate(previous | payload))
    if isinstance(item, (Vehicle, Route)) and fields["operator_id"] != item.operator_id:
        raise RuleViolation("Crea un registro nuevo si cambia el operador del vehículo o la ruta.")
    for key, value in fields.items():
        setattr(item, key, value)
    SqlIdentity(db).audit(admin.id, "record_updated", resource)
    db.commit()
    return row_data(item, ("id", *record.schema.model_fields))


@router.delete("/{resource}/{object_id}", status_code=204)
def delete_record(resource: str, object_id: Identifier, admin: AdminAccount, db: Db) -> None:
    record = get_resource(resource)
    item = fetch_or_fail(db, record.model, object_id)
    if isinstance(item, Route):
        from sqlalchemy import delete

        from movicaldas.infrastructure.database.models import Favorite

        db.execute(delete(Favorite).where(Favorite.route_id == object_id))
    db.delete(item)
    SqlIdentity(db).audit(admin.id, "record_deleted", resource)
    db.commit()
