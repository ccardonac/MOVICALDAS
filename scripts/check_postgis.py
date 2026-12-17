"""Valida una instalación efímera de CI y su recuperación en otra base.

Requiere DATABASE_URL a una base PostgreSQL recién migrada con sufijo _ci,
PostGIS disponible y permisos para crear una base de recuperación en el mismo
servidor efímero. No permite apuntar esta prueba a un servidor remoto.
"""

from pathlib import Path
from tempfile import TemporaryDirectory

from psycopg import connect, sql
from sqlalchemy import make_url, text
from sqlalchemy.orm import Session

from movicaldas.bootstrap import seed_catalog
from movicaldas.infrastructure.database.backup import create_backup, restore_backup
from movicaldas.infrastructure.database.connection import build_engine
from movicaldas.shared.config import Settings


def check_spatial_data(url: str) -> tuple[str, int, int]:
    """Comprueba cantidad, orden de ejes, proyección e índices geográficos."""
    engine = build_engine(url)
    try:
        with engine.connect() as connection:
            version = connection.scalar(text("SELECT PostGIS_Version()"))
            stops = connection.scalar(
                text("""
                SELECT COUNT(*) FROM stops
                WHERE ST_SRID(geo_point::geometry) = 4326
                AND ST_DWithin(geo_point,
                    ST_SetSRID(ST_MakePoint(longitude, latitude), 4326)::geography, 0.01)
            """)
            )
            indexes = connection.scalar(
                text("""
                SELECT COUNT(*) FROM pg_indexes WHERE schemaname = 'public'
                AND indexname IN ('ix_stops_geo', 'ix_positions_geo')
                AND indexdef LIKE '%USING gist%'
            """)
            )
            assert stops and stops == connection.scalar(text("SELECT COUNT(*) FROM stops"))
            assert indexes == 2
            return version, stops, indexes
    finally:
        engine.dispose()


def main() -> None:
    """Prepara datos, realiza la copia, restaura y contrasta ambas bases."""
    url = Settings.from_env().database_url
    source = make_url(url)
    if (
        source.get_backend_name() != "postgresql"
        or source.host not in {"localhost", "127.0.0.1"}
        or not source.database
        or not source.database.endswith("_ci")
        or source.query
    ):
        raise SystemExit("Se requiere PostgreSQL local con una base de prueba terminada en _ci.")
    recovery_name = source.database + "_restore"
    recovery = source.set(database=recovery_name)
    with connect(
        source.set(drivername="postgresql").render_as_string(hide_password=False), autocommit=True
    ) as connection:
        connection.execute(
            sql.SQL("CREATE DATABASE {} TEMPLATE template0").format(sql.Identifier(recovery_name))
        )

    engine = build_engine(url)
    try:
        with Session(engine) as session:
            assert seed_catalog(session) == 6
    finally:
        engine.dispose()

    before = check_spatial_data(url)
    target = recovery.render_as_string(hide_password=False)
    with TemporaryDirectory() as folder:
        archive = create_backup(url, Path(folder))
        restore_backup(target, archive)
    assert before == check_spatial_data(target)
    print(
        f"PostGIS {before[0]} · {before[1]} paraderos · {before[2]} índices GiST · copia verificada"
    )


if __name__ == "__main__":
    main()
