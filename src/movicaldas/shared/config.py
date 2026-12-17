"""Configuración de la instalación mediante variables de entorno."""

import os
from dataclasses import dataclass
from urllib.parse import urlsplit

from dotenv import load_dotenv


def enabled(name: str, *, default: bool = False) -> bool:
    """Interpreta banderas explícitas sin permitir valores ambiguos."""
    return os.getenv(name, str(default)).lower() in {"true", "1", "yes", "on"}


@dataclass(frozen=True)
class Settings:
    """Parámetros del servidor y del adaptador SMTP."""

    database_url: str = "sqlite:///./data/movicaldas.db"
    environment: str = "development"
    public_origin: str = "http://127.0.0.1:8000"
    session_ttl_minutes: int = 480
    public_positions_enabled: bool = False
    expose_docs: bool = True
    smtp_host: str = ""
    smtp_port: int = 587
    smtp_username: str = ""
    smtp_password: str = ""
    smtp_from: str = ""
    smtp_starttls: bool = True
    gps_retention_days: int = 30

    @property
    def secure_cookies(self) -> bool:
        """Identifica instalaciones HTTPS."""
        return self.public_origin.startswith("https://")

    @property
    def smtp_enabled(self) -> bool:
        """Indica si existe un proveedor de recuperación configurado."""
        return bool(self.smtp_host and self.smtp_from)

    def validate(self) -> None:
        """Comprueba que la configuración sea coherente antes de servir tráfico."""
        parsed = urlsplit(self.public_origin)
        if (
            parsed.scheme not in {"http", "https"}
            or not parsed.hostname
            or parsed.username is not None
            or parsed.path
            or parsed.query
            or parsed.fragment
        ):
            raise ValueError("PUBLIC_ORIGIN debe ser un origen HTTP(S) sin ruta.")
        if self.environment not in {"development", "test", "production"}:
            raise ValueError("MOVICALDAS_ENV debe ser development, test o production.")
        if self.environment == "production" and (
            not self.secure_cookies or (self.smtp_enabled and not self.smtp_starttls)
        ):
            raise ValueError("Producción exige origen HTTPS y SMTP con STARTTLS cuando se usa.")
        if not 5 <= self.session_ttl_minutes <= 1440 or self.gps_retention_days < 1:
            raise ValueError("La vigencia de sesiones o retención de GPS está fuera de rango.")

    @classmethod
    def from_env(cls) -> "Settings":
        """Carga los valores explícitos del proceso y del archivo local .env."""
        load_dotenv()
        environment = os.getenv("MOVICALDAS_ENV", "development")
        database_url = os.getenv("DATABASE_URL", cls.database_url)
        for alias in ("postgres://", "postgresql://"):
            if database_url.startswith(alias):
                database_url = database_url.replace(alias, "postgresql+psycopg://", 1)
                break
        origin = os.getenv("PUBLIC_ORIGIN", cls.public_origin).rstrip("/")
        settings = cls(
            database_url=database_url,
            environment=environment,
            public_origin=origin,
            session_ttl_minutes=int(os.getenv("SESSION_TTL_MINUTES", "480")),
            public_positions_enabled=enabled("PUBLIC_POSITIONS_ENABLED"),
            expose_docs=enabled("EXPOSE_DOCS", default=environment != "production"),
            smtp_host=os.getenv("SMTP_HOST", ""),
            smtp_port=int(os.getenv("SMTP_PORT", "587")),
            smtp_username=os.getenv("SMTP_USERNAME", ""),
            smtp_password=os.getenv("SMTP_PASSWORD", ""),
            smtp_from=os.getenv("SMTP_FROM", ""),
            smtp_starttls=enabled("SMTP_STARTTLS", default=True),
            gps_retention_days=int(os.getenv("GPS_RETENTION_DAYS", "30")),
        )
        settings.validate()
        return settings
