"""Pruebas de migración, respaldo, restauración y rechazo de destinos inseguros."""

import json
import os
import sqlite3
import sys
from contextlib import closing
from pathlib import Path
from secrets import token_urlsafe
from subprocess import CalledProcessError
from unittest.mock import patch

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import inspect
from sqlalchemy.orm import Session

from movicaldas import bootstrap
from movicaldas.infrastructure.database import backup
from movicaldas.infrastructure.database.connection import Base, build_engine

ROOT = Path(__file__).resolve().parents[2]


def sqlite_url(database: Path) -> str:
    return f"sqlite:///{database.as_posix()}"


def test_upgrade_recovery_and_schema_downgrade(tmp_path, monkeypatch, capsys):
    source = tmp_path / "initial.db"
    source_url = sqlite_url(source)
    monkeypatch.setenv("DATABASE_URL", source_url)
    monkeypatch.setenv("MOVICALDAS_ENV", "test")
    config = Config(str(ROOT / "alembic.ini"))
    command.upgrade(config, "head")
    command.check(config)
    engine = build_engine(source_url)
    try:
        assert set(inspect(engine).get_table_names()) == set(Base.metadata.tables) | {
            "alembic_version"
        }
        with Session(engine) as db:
            assert bootstrap.seed_catalog(db) == 6
    finally:
        engine.dispose()

    directory = tmp_path / "snapshots"
    monkeypatch.setattr(sys, "argv", ["backup", "backup", "--directory", str(directory)])
    backup.main()
    archive = next(directory.glob("*.sqlite3"))
    assert archive.name in capsys.readouterr().out
    manifest = json.loads(archive.with_suffix(".sqlite3.json").read_text())
    assert manifest["engine"] == "sqlite" and len(manifest["sha256"]) == 64
    restored = tmp_path / "restored.db"
    monkeypatch.setenv("DATABASE_URL", sqlite_url(restored))
    monkeypatch.setattr(sys, "argv", ["backup", "restore", "--archive", str(archive)])
    backup.main()
    with closing(sqlite3.connect(restored)) as db:
        assert db.execute("PRAGMA integrity_check").fetchall() == [("ok",)]
        assert db.execute("PRAGMA foreign_key_check").fetchall() == []
        assert db.execute("SELECT version_num FROM alembic_version").fetchone()[0] == "0002"
        assert db.execute("SELECT count(*) FROM routes").fetchone()[0] == 6
        assert db.execute("SELECT count(*) FROM stops").fetchone()[0] > 0
    with pytest.raises(backup.BackupError, match="ya existe"):
        backup.restore_backup(source_url, archive)
    with pytest.raises(SystemExit) as conflict:
        backup.main()
    assert conflict.value.code == 1
    archive.write_bytes(b"damaged")
    with pytest.raises(backup.BackupError, match="manifiesto"):
        backup.restore_backup(sqlite_url(tmp_path / "rejected.db"), archive)
    assert not (tmp_path / "rejected.db").exists()
    command.downgrade(config, "base")
    engine = build_engine(sqlite_url(restored))
    try:
        assert set(inspect(engine).get_table_names()) == {"alembic_version"}
    finally:
        engine.dispose()


@pytest.mark.parametrize(
    "url",
    [
        "",
        "bad",
        "oracle://",
        "sqlite://",
        "sqlite:///:memory:",
        "sqlite:///empty?uri=true",
        "postgresql://",
        "postgres://reader@localhost/demo?invalid=yes",
    ],
)
def test_backup_rejects_unsupported_configuration(tmp_path, url):
    with pytest.raises(backup.BackupError):
        backup.create_backup(url, tmp_path)
    assert not list(tmp_path.iterdir())


def test_missing_input_does_not_create_database_or_invalid_archive(tmp_path):
    source = tmp_path / "missing.db"
    with pytest.raises(backup.BackupError):
        backup.create_backup(sqlite_url(source), tmp_path)
    with pytest.raises(backup.BackupError):
        backup.restore_backup(sqlite_url(source), tmp_path / "unknown.sqlite3")
    assert not list(tmp_path.iterdir())


def test_postgres_cli_arguments_and_safeguards(tmp_path, monkeypatch):
    """Comprueba el adaptador de consola sin conectar a ningún sistema externo."""
    secret = token_urlsafe()
    source = f"postgresql+psycopg://reader:{secret}@localhost/demo?sslmode=require"
    monkeypatch.setenv("UNRELATED_ENV", "private")
    commands = []

    def fake_run(environment, *args):
        assert secret not in " ".join(args)
        assert environment["PGPASSWORD"] == secret
        assert environment["PGSSLMODE"] == "require"
        assert "UNRELATED_ENV" not in environment
        commands.append(args)
        if args[0] == "pg_dump":
            Path(args[-1]).write_bytes(b"sample")
        if args[0] == "psql":
            return "0" if args[-1] == backup.EMPTY_POSTGRES else "5"
        return ""

    monkeypatch.setattr(backup, "_run_pg", fake_run)
    archive = backup.create_backup(source, tmp_path)
    assert secret not in archive.with_suffix(".dump.json").read_text()
    with pytest.raises(backup.BackupError, match="sufijo"):
        backup.restore_backup(source, archive)
    target = source.replace("/demo?", "/demo_restore?")
    backup.restore_backup(target, archive)
    assert "--single-transaction" in commands[-2]
    assert "--clean" not in commands[-2]
    monkeypatch.setattr(backup, "_pg_scalar", lambda *_: 1)
    with pytest.raises(backup.BackupError, match="contiene datos"):
        backup.restore_backup(target, archive)


def test_failed_postgres_command_does_not_expose_details(tmp_path):
    secret = token_urlsafe()
    failure = CalledProcessError(1, "pg_dump", stderr=secret)
    with patch("subprocess.run", side_effect=failure):
        with pytest.raises(backup.BackupError) as result:
            backup.create_backup(f"postgresql://user:{secret}@localhost/db", tmp_path)
    assert secret not in str(result.value)
    assert not list(tmp_path.iterdir())


def test_maintenance_cli_and_initial_user(tmp_path, monkeypatch, password):
    monkeypatch.setenv("DATABASE_URL", sqlite_url(tmp_path / "seed.db"))
    monkeypatch.setenv("MOVICALDAS_ENV", "test")
    for operation in ("seed", "purge"):
        monkeypatch.setattr(sys, "argv", ["bootstrap", operation])
        bootstrap.main()
    monkeypatch.setattr(bootstrap, "getpass", lambda _: password)
    monkeypatch.setattr(
        sys, "argv", ["bootstrap", "admin", "--email", "admin@example.org", "--name", "Gestión"]
    )
    bootstrap.main()
    with pytest.raises(SystemExit) as duplicate:
        bootstrap.main()
    assert duplicate.value.code == 2
    engine = build_engine(os.environ["DATABASE_URL"])
    with Session(engine) as db:
        with pytest.raises(ValueError):
            bootstrap.create_admin(db, "not_valid", "Persona", password)
        with pytest.raises(ValueError):
            bootstrap.create_admin(db, "other@example.org", "Persona", "")
    engine.dispose()
