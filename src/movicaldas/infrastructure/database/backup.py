"""Respalda y restaura SQLite o PostgreSQL hacia un destino nuevo."""

import argparse
import hashlib
import json
import os
import sqlite3
import subprocess
from collections.abc import Iterator
from contextlib import closing, contextmanager
from datetime import UTC, datetime
from pathlib import Path
from tempfile import NamedTemporaryFile

from sqlalchemy.engine import URL, make_url
from sqlalchemy.exc import ArgumentError

EMPTY_POSTGRES = """
    SELECT count(*)
    FROM pg_class AS relation
    JOIN pg_namespace AS schema ON schema.oid = relation.relnamespace
    WHERE schema.nspname NOT IN ('pg_catalog', 'information_schema')
      AND schema.nspname !~ '^pg_'
      AND relation.relkind IN ('r', 'p', 'f', 'm', 'v', 'S')
      AND NOT EXISTS (
        SELECT 1 FROM pg_depend AS dependency
        WHERE dependency.classid = 'pg_class'::regclass
          AND dependency.objid = relation.oid
          AND dependency.deptype = 'e'
      )
"""
RESTORED_POSTGRES = """
    SELECT count(*)
    FROM pg_tables
    WHERE schemaname NOT IN ('pg_catalog', 'information_schema')
      AND schemaname !~ '^pg_'
      AND tablename IN ('users', 'positions', 'trips', 'routes', 'stops')
"""


class BackupError(Exception):
    """Error de respaldo que puede mostrarse sin divulgar la conexión."""


@contextmanager
def _temporary_sibling(destination: Path) -> Iterator[Path]:
    destination.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    with NamedTemporaryFile(dir=destination.parent, prefix=".movicaldas-", delete=False) as file:
        temporary = Path(file.name)
    try:
        yield temporary
    finally:
        temporary.unlink(missing_ok=True)


def _publish_new_file(temporary: Path, destination: Path) -> None:
    # El enlace en el mismo sistema de archivos es atómico y falla si existe
    # el destino, incluso si otro proceso lo crea durante la restauración.
    try:
        os.link(temporary, destination)
    except FileExistsError:
        raise BackupError("El archivo destino ya existe. Usa un nombre nuevo.") from None


def _sqlite_path(url: URL) -> Path:
    if not url.database or url.database == ":memory:" or url.query:
        raise BackupError("Usa una URL SQLite de archivo sin parámetros URI.")
    return Path(url.database).absolute()


def _check_sqlite(database: Path) -> None:
    with closing(
        sqlite3.connect(database.absolute().as_uri() + "?mode=ro", uri=True)
    ) as connection:
        if connection.execute("PRAGMA integrity_check").fetchall() != [("ok",)]:
            raise BackupError("SQLite detectó corrupción en el archivo.")
        if connection.execute("PRAGMA foreign_key_check").fetchone() is not None:
            raise BackupError("SQLite detectó claves externas inválidas.")


def _sqlite_backup(source: Path, destination: Path) -> None:
    if not source.is_file():
        raise BackupError("La base SQLite de origen no existe.")
    with closing(sqlite3.connect(source.as_uri() + "?mode=ro", uri=True)) as origin:
        with closing(sqlite3.connect(destination)) as target:
            origin.backup(target)
    _check_sqlite(destination)


def _pg_env(url: URL) -> dict[str, str]:
    supported_query = {"sslmode": "PGSSLMODE", "sslrootcert": "PGSSLROOTCERT"}
    if set(url.query) - supported_query.keys():
        raise BackupError(
            "La conexión PostgreSQL contiene parámetros no admitidos por el respaldo."
        )
    if not url.database or not url.host or not url.username:
        raise BackupError("Indica un servidor, usuario y nombre de base PostgreSQL explícitos.")
    if "=" in url.database or url.database.startswith(("postgres://", "postgresql://")):
        raise BackupError("El nombre de la base PostgreSQL no puede ser una cadena de conexión.")

    environment = {
        key: value
        for key, value in os.environ.items()
        if key.upper() in {"PATH", "SYSTEMROOT", "WINDIR", "TEMP", "TMP", "HOME", "USERPROFILE"}
    }
    environment.update(
        {
            "PGHOST": url.host,
            "PGPORT": str(url.port or 5432),
            "PGUSER": url.username,
            "PGDATABASE": url.database,
            "PGCONNECT_TIMEOUT": "10",
        }
    )
    if url.password is not None:
        environment["PGPASSWORD"] = url.password
    for key, value in url.query.items():
        if not isinstance(value, str):
            raise BackupError("Revisa los parámetros repetidos de la conexión PostgreSQL.")
        environment[supported_query[key]] = value
    return environment


def _run_pg(environment: dict[str, str], *args: str) -> str:
    try:
        result = subprocess.run(
            args,
            env=environment,
            check=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=900,
        )
    except FileNotFoundError:
        raise BackupError(f"Herramienta PostgreSQL ausente: {args[0]}.") from None
    except (subprocess.CalledProcessError, subprocess.TimeoutExpired):
        raise BackupError(
            f"{args[0]} falló. Revisa versión, conexión y permisos del cliente PostgreSQL."
        ) from None
    return result.stdout.strip()


def _pg_scalar(environment: dict[str, str], sql: str) -> int:
    result = _run_pg(
        environment,
        "psql",
        "--no-password",
        "--no-psqlrc",
        "--no-align",
        "--tuples-only",
        "--set=ON_ERROR_STOP=1",
        "--command",
        sql,
    )
    if not result.isdecimal():
        raise BackupError("PostgreSQL no devolvió un resultado de integridad válido.")
    return int(result)


def _checksum(path: Path) -> str:
    with path.open("rb") as file:
        return hashlib.file_digest(file, "sha256").hexdigest()


def _database(database_url: str) -> URL:
    if not database_url:
        raise BackupError("Configura DATABASE_URL para seleccionar la base de datos.")
    if database_url.startswith("postgres://"):
        database_url = database_url.replace("postgres://", "postgresql://", 1)
    try:
        url = make_url(database_url)
    except (ArgumentError, ValueError):
        raise BackupError("DATABASE_URL no tiene un formato válido.") from None
    if url.get_backend_name() not in {"sqlite", "postgresql"}:
        raise BackupError("El respaldo admite SQLite y PostgreSQL.")
    return url


def create_backup(database_url: str, directory: Path) -> Path:
    """Crea una copia con nombre único y manifiesto SHA-256.

    Args:
        database_url: Conexión de solo lectura o autorizada para respaldar.
        directory: Directorio privado de almacenamiento.

    Returns:
        Ruta al archivo creado. Su manifiesto queda junto al archivo.
    """
    url = _database(database_url)
    backend = url.get_backend_name()
    instant = datetime.now(UTC)
    extension = ".sqlite3" if backend == "sqlite" else ".dump"
    archive = (directory / f"movicaldas-{instant:%Y%m%dT%H%M%S%fZ}{extension}").absolute()
    manifest = archive.with_suffix(archive.suffix + ".json")

    with _temporary_sibling(archive) as temporary:
        if backend == "sqlite":
            _sqlite_backup(_sqlite_path(url), temporary)
        else:
            environment = _pg_env(url)
            _run_pg(
                environment,
                "pg_dump",
                "--format=custom",
                "--no-password",
                "--file",
                str(temporary),
            )
            _run_pg(environment, "pg_restore", "--file", os.devnull, str(temporary))

        metadata = {
            "engine": backend,
            "sha256": _checksum(temporary),
            "created_at": instant.isoformat(),
        }
        with _temporary_sibling(manifest) as temporary_manifest:
            temporary_manifest.write_text(json.dumps(metadata, indent=2) + "\n", encoding="utf-8")
            _publish_new_file(temporary, archive)
            try:
                _publish_new_file(temporary_manifest, manifest)
            except (BackupError, OSError):
                archive.unlink()
                raise
    return archive


def _verify_archive(archive: Path, backend: str) -> None:
    manifest = archive.with_suffix(archive.suffix + ".json")
    try:
        metadata = json.loads(manifest.read_text(encoding="utf-8"))
        valid = (
            isinstance(metadata, dict)
            and metadata.get("engine") == backend
            and metadata.get("sha256") == _checksum(archive)
        )
    except (OSError, ValueError):
        valid = False
    if not valid:
        raise BackupError("Falta el manifiesto, el motor difiere o el archivo cambió.")


def restore_backup(database_url: str, archive: Path) -> None:
    """Restaura una copia confiable sin limpiar, sobrescribir ni reemplazar datos."""
    url = _database(database_url)
    backend = url.get_backend_name()
    archive = archive.absolute()
    _verify_archive(archive, backend)
    if backend == "sqlite":
        destination = _sqlite_path(url)
        if destination.exists():
            raise BackupError("El archivo destino ya existe. Usa un nombre nuevo.")
        with _temporary_sibling(destination) as temporary:
            _sqlite_backup(archive, temporary)
            _publish_new_file(temporary, destination)
        return

    if not url.database or not url.database.endswith(("_restore", "_recovery")):
        raise BackupError("Usa una base nueva con sufijo _restore o _recovery.")
    environment = _pg_env(url)
    if _pg_scalar(environment, EMPTY_POSTGRES):
        raise BackupError("La base PostgreSQL destino contiene datos. Usa una base nueva.")
    _run_pg(environment, "pg_restore", "--list", str(archive))
    _run_pg(
        environment,
        "pg_restore",
        "--no-password",
        "--single-transaction",
        "--exit-on-error",
        "--no-owner",
        "--no-privileges",
        "--dbname",
        url.database,
        str(archive),
    )
    if _pg_scalar(environment, RESTORED_POSTGRES) != 5:
        raise BackupError("La verificación no encontró el esquema de MOVICALDAS en la base nueva.")


def main() -> None:
    """Ejecuta desde la terminal utilizando la variable DATABASE_URL."""
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="operation", required=True)
    backup = commands.add_parser("backup", help="Genera una copia consistente")
    backup.add_argument("--directory", type=Path, required=True)
    restore = commands.add_parser("restore", help="Restaura hacia una base nueva")
    restore.add_argument("--archive", type=Path, required=True)
    args = parser.parse_args()
    database_url = os.environ.get("DATABASE_URL", "")
    try:
        if args.operation == "backup":
            print(create_backup(database_url, args.directory))
        else:
            restore_backup(database_url, args.archive)
            print("Restauración verificada en el destino nuevo.")
    except BackupError as error:
        parser.exit(1, f"{error}\n")
    except (OSError, sqlite3.Error):
        parser.exit(1, "No se pudo leer o escribir el respaldo. Revisa los archivos y permisos.\n")


if __name__ == "__main__":
    main()
