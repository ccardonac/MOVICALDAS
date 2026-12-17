"""Sesiones, privacidad, controles de entrada y recuperación de credenciales."""

import re
from dataclasses import replace
from datetime import timedelta
from secrets import token_urlsafe
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from movicaldas.bootstrap import purge_data
from movicaldas.infrastructure.database.connection import utc_now
from movicaldas.infrastructure.database.models import (
    AuditEvent,
    AuthSession,
    Favorite,
    PasswordReset,
    User,
)
from movicaldas.main import create_app
from movicaldas.presentation.api.dependencies import COOKIE_NAME
from movicaldas.shared.config import Settings

AUTH = "/api/v1/auth"
PROFILE = "/api/v1/users/me"
EMAIL = "persona@example.org"


def register_and_login(client: TestClient, password: str) -> str:
    """Crea una cuenta sintética, autentica y valida la respuesta de sesión."""
    account = {"email": EMAIL, "password": password}
    registered = client.post(
        f"{AUTH}/register", json={**account, "name": "Persona", "consent": True}
    )
    assert registered.status_code == 201
    assert registered.json()["role"] == "passenger"
    assert "password" not in registered.text
    authenticated = client.post(f"{AUTH}/login", json=account)
    assert authenticated.status_code == 200
    assert "HttpOnly" in authenticated.headers["set-cookie"]
    assert "SameSite=lax" in authenticated.headers["set-cookie"]
    assert authenticated.json() == client.get(f"{AUTH}/session").json()
    return authenticated.json()["csrf_token"]


def test_runtime_and_http_contract(server):
    assert server.get("/runtime.json").json() == server.get("/api/v1/status").json()
    assert server.get("/runtime.json").json()["mode"] == "connected"
    assert server.get("/api/health").json() == {"status": "ok", "database": "ready"}
    assert server.get("/api/docs").status_code == server.get("/api/redoc").status_code == 200
    assert f"{AUTH}/register" in server.get("/openapi.json").json()["paths"]
    assert server.get(PROFILE).status_code == 401
    assert "no-store" in server.get(PROFILE).headers["cache-control"]
    assert "frame-ancestors 'none'" in server.get("/").headers["content-security-policy"]
    assert server.get("/api/v1/admin/users").status_code == 401
    assert server.get("/api/v1/operations/vehicles").json() == {"enabled": False, "vehicles": []}
    assert server.post(f"{AUTH}/password/forgot", json={"email": EMAIL}).status_code == 503
    with server.websocket_connect("/ws/vehicles", headers={"origin": "http://testserver"}) as ws:
        assert len(ws.receive_json()["vehicles"]) == 9


def test_registration_rejects_missing_consent_mass_assignment_and_invalid_input(server, password):
    values = {"email": EMAIL, "password": password, "name": "Persona", "consent": True}
    for change in (
        {"role": "admin"},
        {"consent": False},
        {"password": "short"},
        {"email": "invalid"},
    ):
        denied = server.post(f"{AUTH}/register", json=values | change)
        assert denied.status_code == 422
        assert password not in denied.text
    register_and_login(server, password)
    assert server.post(f"{AUTH}/register", json=values).status_code == 409
    assert server.patch(PROFILE, json={"theme": "dark"}).status_code == 403
    assert server.get("/api/v1/driver/assignments").status_code == 403
    assert server.get("/api/v1/operations/operator").status_code == 403
    assert server.get("/api/v1/admin/dashboard").status_code == 403
    with Session(server.app.state.engine) as db:
        stored = db.scalar(select(User))
        assert stored.password_hash.startswith("$argon2id$")
        assert stored.password_hash != password
        assert db.scalar(select(AuthSession.digest)) != server.cookies[COOKIE_NAME]


def test_csrf_rotation_favorites_and_profile_deletion(server, password):
    token = register_and_login(server, password)
    values = {"email": EMAIL, "password": password}
    first = server.cookies[COOKIE_NAME]
    again = server.post(f"{AUTH}/login", json=values).json()
    assert first != server.cookies[COOKIE_NAME]
    server.headers["X-CSRF-Token"] = token
    assert server.patch(PROFILE, json={"name": "Otro nombre"}).status_code == 403
    server.headers["X-CSRF-Token"] = again["csrf_token"]
    updated = server.patch(PROFILE, json={"name": "Otro nombre", "theme": "dark"})
    assert updated.json()["theme"] == "dark"
    assert server.get(PROFILE).json()["name"] == "Otro nombre"
    favorites = f"{PROFILE}/favorites"
    assert server.put(f"{favorites}/unknown").status_code == 404
    for _ in range(2):
        assert server.put(f"{favorites}/urban-centro").status_code == 204
    assert server.get(favorites).json() == ["urban-centro"]
    assert server.delete(f"{favorites}/urban-centro").status_code == 204
    assert server.get(favorites).json() == []
    assert server.put(f"{favorites}/urban-centro").status_code == 204
    assert server.post(f"{AUTH}/logout").status_code == 204
    assert server.get(PROFILE).status_code == 401
    server.headers["X-CSRF-Token"] = server.post(f"{AUTH}/login", json=values).json()["csrf_token"]
    assert server.get(favorites).json() == ["urban-centro"]
    assert server.request("DELETE", PROFILE, json={"password": token_urlsafe()}).status_code == 403
    assert server.request("DELETE", PROFILE, json={"password": password}).status_code == 204
    assert server.post(f"{AUTH}/login", json=values).status_code == 401
    with Session(server.app.state.engine) as db:
        for model in (Favorite, User, AuthSession):
            assert db.scalar(select(model)) is None
        assert db.scalar(select(AuditEvent).where(AuditEvent.action == "account_deleted"))


def test_password_recovery_one_time_and_revocation(server, password):
    register_and_login(server, password)
    server.app.state.settings = replace(
        server.app.state.settings,
        smtp_host="smtp.example.org",
        smtp_username="mailer",
        smtp_password=token_urlsafe(),
        smtp_from="mail@example.org",
    )
    with patch("movicaldas.infrastructure.security.mailer.smtplib.SMTP") as smtp:
        forgot = f"{AUTH}/password/forgot"
        hidden = server.post(forgot, json={"email": "other@example.org"})
        smtp.assert_not_called()
        issued = server.post(forgot, json={"email": EMAIL})
        assert hidden.json() == issued.json()
        assert issued.status_code == 202
        connection = smtp.return_value.__enter__.return_value
        connection.starttls.assert_called_once()
        connection.login.assert_called_once()
        message = connection.send_message.call_args.args[0].get_content()
        token = re.search(r"#reset-token=([a-zA-Z0-9_-]{43})", message).group(1)
        assert token not in issued.text
    with Session(server.app.state.engine) as db:
        assert token != db.scalar(select(PasswordReset.digest))
    new_password = token_urlsafe()
    payload = {"token": token, "password": new_password}
    cookie = server.cookies[COOKIE_NAME]
    assert server.post(f"{AUTH}/password/reset", json=payload).status_code == 204
    assert server.post(f"{AUTH}/password/reset", json=payload).status_code == 400
    assert server.get(PROFILE, headers={"Cookie": f"{COOKIE_NAME}={cookie}"}).status_code == 401
    assert (
        server.post(f"{AUTH}/login", json={"email": EMAIL, "password": password}).status_code == 401
    )
    assert (
        server.post(f"{AUTH}/login", json={"email": EMAIL, "password": new_password}).status_code
        == 200
    )


def test_session_expiry_and_retention(server, password):
    register_and_login(server, password)
    with Session(server.app.state.engine) as db:
        db.scalar(select(AuthSession)).expires_at = utc_now() - timedelta(seconds=1)
        db.add(
            AuditEvent(action="old", resource="account", created_at=utc_now() - timedelta(days=91))
        )
        db.commit()
    assert server.get(PROFILE).status_code == 401
    with Session(server.app.state.engine) as db:
        purge_data(db, 30)
        assert db.scalar(select(AuthSession)) is None
        assert "old" not in set(db.scalars(select(AuditEvent.action)))


def test_origin_validation_type_body_and_rate_limit(server):
    endpoint = f"{AUTH}/login"
    assert (
        server.post(endpoint, json={}, headers={"Origin": "https://wrong.example"}).status_code
        == 403
    )
    assert server.post(endpoint, content="text").status_code == 415
    assert server.post(endpoint, content="a" * 65537).status_code == 413
    assert server.post(endpoint, headers={"Content-Encoding": "zip"}).status_code == 415
    for _ in range(14):
        assert server.post(endpoint, json={}).status_code == 422
    limited = server.post(endpoint, json={})
    assert limited.status_code == 429
    assert limited.headers["Retry-After"] == "60"


def test_production_requires_tls_and_hides_docs(monkeypatch, tmp_path, password):
    monkeypatch.setenv("MOVICALDAS_ENV", "production")
    monkeypatch.setenv("PUBLIC_ORIGIN", "http://example.org")
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{(tmp_path / 'tls.db').as_posix()}")
    with pytest.raises(ValueError):
        Settings.from_env()
    monkeypatch.setenv("PUBLIC_ORIGIN", "https://example.org")
    app = create_app(Settings.from_env(), initialize_database=True)
    with TestClient(app, base_url="https://example.org") as client:
        assert client.get("/openapi.json").status_code == 404
        register_and_login(client, password)
        assert client.cookies.jar.__iter__().__next__().secure
        assert "max-age" in client.get(PROFILE).headers["strict-transport-security"]


def test_unavailable_storage_reports_generic_error():
    app = create_app(Settings(database_url="sqlite://"), initialize_database=False)
    with TestClient(app) as client:
        failure = client.get("/api/health")
        assert failure.status_code == 503
        assert "SELECT" not in failure.text
