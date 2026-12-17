"""Entradas HTTP validadas y salidas sin material de credenciales."""

from datetime import time
from typing import Annotated, Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    EmailStr,
    Field,
    HttpUrl,
    StringConstraints,
    field_validator,
)

from movicaldas.application.accounts import Account
from movicaldas.domain.transport import Direction, IncidentKind, IncidentStatus, Role, ServiceStatus

Identifier = Annotated[str, StringConstraints(pattern=r"^[a-zA-Z0-9][a-zA-Z0-9_-]{0,63}$")]
ShortText = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=120)]
PersonName = Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=100)]
Password = Annotated[str, StringConstraints(min_length=12, max_length=128)]
Theme = Literal["system", "light", "dark"]


class Input(BaseModel):
    """Rechaza campos extra para impedir asignaciones accidentales de atributos."""

    model_config = ConfigDict(extra="forbid")


class Register(Input):
    email: EmailStr
    name: PersonName
    password: Password
    consent: Literal[True]


class Login(Input):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


class EmailRequest(Input):
    email: EmailStr


class Reset(Input):
    token: str = Field(pattern=r"^[a-zA-Z0-9_-]{43}$")
    password: Password


class DeleteAccount(Input):
    password: str = Field(min_length=1, max_length=128)


class UserUpdate(Input):
    name: PersonName | None = None
    theme: Theme | None = None


class UserView(BaseModel):
    id: str
    email: str
    name: str
    role: str
    operator_id: str | None
    theme: str
    active: bool

    @classmethod
    def for_account(cls, user: Account) -> "UserView":
        """Construye la vista pública sin incluir información de autenticación."""
        return cls(
            id=user.id,
            email=user.email,
            name=user.name,
            role=user.role,
            operator_id=user.operator_id,
            theme=user.theme,
            active=user.active,
        )


class SessionView(BaseModel):
    user: UserView
    csrf_token: str


class StartTrip(Input):
    route_id: Identifier
    vehicle_id: Identifier


class PositionInput(Input):
    latitude: float = Field(ge=-90, le=90, allow_inf_nan=False)
    longitude: float = Field(ge=-180, le=180, allow_inf_nan=False)
    speed_kmh: float | None = Field(default=None, ge=0, le=160, allow_inf_nan=False)
    consent: Literal[True]


class ServiceUpdate(Input):
    status: ServiceStatus


class IncidentInput(Input):
    trip_id: Identifier
    kind: IncidentKind
    description: str = Field(min_length=4, max_length=800)


class OperatorInput(Input):
    name: ShortText
    website: HttpUrl | None = None
    active: bool = True

    @field_validator("website")
    @classmethod
    def validate_website(cls, value: HttpUrl | None) -> HttpUrl | None:
        """Rechaza credenciales o direcciones que no quepan en la columna de destino."""
        if value and (value.username or value.password or len(str(value)) > 240):
            raise ValueError("El sitio web del operador no es válido.")
        return value


class RouteInput(Input):
    operator_id: Identifier
    name: ShortText
    kind: Literal["urban", "metropolitan", "rural"]
    origin: ShortText = Field(max_length=100)
    destination: ShortText = Field(max_length=100)
    direction: Direction
    active: bool = True
    synthetic: bool = True


class StopInput(Input):
    route_id: Identifier
    name: ShortText
    sequence: int = Field(ge=1, le=100)
    latitude: float = Field(ge=-90, le=90, allow_inf_nan=False)
    longitude: float = Field(ge=-180, le=180, allow_inf_nan=False)


class ScheduleInput(Input):
    route_id: Identifier
    day_group: Literal["weekday", "saturday", "sunday_holiday", "daily"]
    first_departure: time
    last_departure: time
    headway_minutes: int = Field(ge=1, le=1440)

    @field_validator("first_departure", "last_departure")
    @classmethod
    def local_minute(cls, value: time) -> time:
        """Los despachos usan horas locales con precisión de minutos."""
        if value.tzinfo or value.second or value.microsecond:
            raise ValueError("Indica hora local con el formato HH:MM.")
        return value


class FareInput(Input):
    route_id: Identifier
    label: ShortText = Field(max_length=90)
    price_cop: int = Field(ge=0, le=1000000)


class VehicleInput(Input):
    operator_id: Identifier
    code: ShortText = Field(max_length=32)
    active: bool = True


class AssignmentInput(Input):
    driver_id: Identifier
    route_id: Identifier
    vehicle_id: Identifier
    active: bool = True


class AccountRoleUpdate(Input):
    role: Role
    operator_id: Identifier | None = None
    active: bool = True


class IncidentReview(Input):
    status: IncidentStatus
    public_notice: str | None = Field(default=None, max_length=240)
