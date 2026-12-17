"""Recursos de prueba aislados para la aplicación conectada."""

from collections.abc import Iterator
from pathlib import Path
from secrets import token_urlsafe

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from movicaldas.bootstrap import create_admin, seed_catalog
from movicaldas.main import create_app
from movicaldas.shared.config import Settings


@pytest.fixture
def password() -> str:
    """Genera una credencial efímera por prueba."""
    return token_urlsafe(24)


@pytest.fixture
def server(tmp_path: Path) -> Iterator[TestClient]:
    """Inicializa el mismo ASGI con una base privada y vacía en cada prueba."""
    app = create_app(
        Settings(
            database_url=f"sqlite:///{(tmp_path / 'test.db').as_posix()}",
            environment="test",
            public_origin="http://testserver",
        )
    )
    with TestClient(app) as client:
        yield client


@pytest.fixture
def admin(server: TestClient, password: str) -> TestClient:
    """Prepara un administrador con sesión válida y catálogo de demostración."""
    with Session(server.app.state.engine) as db:
        create_admin(db, "admin@example.org", "Equipo de prueba", password)
        assert seed_catalog(db) == 6
        assert seed_catalog(db) == 0
    result = server.post(
        "/api/v1/auth/login", json={"email": "admin@example.org", "password": password}
    )
    assert result.status_code == 200
    server.headers["X-CSRF-Token"] = result.json()["csrf_token"]
    return server
