"""Genera puntos WGS84 de paraderos y vehículos solo en PostgreSQL."""

from alembic import op

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None


def upgrade() -> None:
    """Mantiene una sola fuente de verdad para longitud y latitud."""
    if op.get_context().dialect.name != "postgresql":
        return
    op.execute("CREATE EXTENSION IF NOT EXISTS postgis")
    for table in ("stops", "positions"):
        # ST_MakePoint recibe primero X (longitud), luego Y (latitud).
        op.execute(
            f"ALTER TABLE {table} ADD COLUMN geo_point geography(Point, 4326) "
            "GENERATED ALWAYS AS (ST_SetSRID(ST_MakePoint(longitude, latitude), 4326)"
            "::geography) STORED"
        )
        op.execute(f"CREATE INDEX ix_{table}_geo ON {table} USING gist (geo_point)")


def downgrade() -> None:
    """Conserva la extensión porque puede ser compartida con otros esquemas."""
    if op.get_context().dialect.name != "postgresql":
        return
    for table in ("positions", "stops"):
        op.drop_index(f"ix_{table}_geo", table_name=table)
        op.drop_column(table, "geo_point")
