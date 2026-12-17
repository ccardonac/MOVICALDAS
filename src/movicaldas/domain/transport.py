"""Reglas del dominio de transporte independientes de la persistencia."""

from enum import StrEnum


class Role(StrEnum):
    """Roles con permisos diferenciados en una instalación conectada."""

    PASSENGER = "passenger"
    DRIVER = "driver"
    OPERATOR = "operator"
    ADMIN = "admin"


class Direction(StrEnum):
    """Sentidos de un recorrido."""

    OUTBOUND = "outbound"
    INBOUND = "inbound"


class ServiceStatus(StrEnum):
    """Estados que puede reportar el conductor en un recorrido abierto."""

    IN_SERVICE = "in_service"
    DELAYED = "delayed"
    PAUSED = "paused"


class IncidentKind(StrEnum):
    """Clasificación de novedades operacionales."""

    TRAFFIC = "traffic"
    BREAKDOWN = "breakdown"
    DETOUR = "detour"
    OTHER = "other"


class IncidentStatus(StrEnum):
    """Estados de revisión disponibles en el panel administrativo."""

    OPEN = "open"
    REVIEWED = "reviewed"
    RESOLVED = "resolved"


class RuleViolation(Exception):
    """Regla de negocio incumplida que se puede mostrar a la persona usuaria."""

    def __init__(self, message: str, status: int = 409) -> None:
        super().__init__(message)
        self.status = status
