"""Entorno de migración con configuraciones SQLite y PostgreSQL."""

from logging.config import fileConfig

from alembic import context

from movicaldas.infrastructure.database import models
from movicaldas.infrastructure.database.connection import UtcDateTime, build_engine
from movicaldas.shared.config import Settings

settings = Settings.from_env()
config = context.config
# En uso programático, la aplicación anfitriona conserva sus manejadores.
if config.config_file_name is not None and config.cmd_opts is not None:
    fileConfig(config.config_file_name, disable_existing_loggers=False)


def omit_postgis_objects(name: str | None, kind: str) -> bool:
    """Preserva los objetos geográficos que no se modelan en el ORM."""
    if kind == "table" and name == "spatial_ref_sys":
        return False
    if kind in {"column", "index"} and name in {"geo_point", "ix_positions_geo", "ix_stops_geo"}:
        return False
    return True


def render_item(kind: str, value: object, _context: object) -> str | bool:
    """Representa UTC en el DDL con el tipo nativo del motor."""
    if kind == "type" and isinstance(value, UtcDateTime):
        return "sa.DateTime(timezone=True)"
    return False


def migrate() -> None:
    """Usa las credenciales de la instalación y conserva el DDL sin secretos."""
    if context.is_offline_mode():
        context.configure(
            url=settings.database_url, target_metadata=models.Base.metadata,
            literal_binds=True, dialect_opts={"paramstyle": "named"},
        )
        with context.begin_transaction():
            context.run_migrations()
        return
    engine = build_engine(settings.database_url)
    with engine.connect() as connection:
        context.configure(
            connection=connection,
            target_metadata=models.Base.metadata,
            compare_type=True,
            include_name=lambda name, kind, _: omit_postgis_objects(name, kind),
            render_item=render_item,
        )
        with context.begin_transaction():
            context.run_migrations()
    engine.dispose()


migrate()
