"""Prueba los límites de confianza sin depender de servicios de terceros."""

from secrets import token_urlsafe
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient
from starlette.websockets import WebSocketDisconnect

from movicaldas.infrastructure.security.limits import RateLimiter
from movicaldas.infrastructure.security.mailer import send_recovery_email
from movicaldas.shared.config import Settings


def test_socket_requires_the_configured_origin(server: TestClient) -> None:
    """El host de una solicitud no puede sustituir al origen configurado."""
    with pytest.raises(WebSocketDisconnect) as error:
        with server.websocket_connect("/ws/vehicles", headers={"origin": "https://other.test"}):
            pytest.fail("La conexión no autorizada no debió abrirse")
    assert error.value.code == 1008


def test_request_size_limit_also_covers_streams(server: TestClient) -> None:
    """Se rechaza una transmisión excesiva aun cuando no declare su longitud."""
    response = server.post(
        "/api/v1/auth/login",
        headers={"Content-Type": "application/json"},
        content=iter([b" " * 65536, b"{}"]),
    )
    assert response.status_code == 413
    assert response.headers["cache-control"] == "no-store"


def test_mail_failure_keeps_address_and_token_out_of_logs(caplog) -> None:
    """La salida del proveedor podría incluir datos confidenciales."""
    settings = Settings(smtp_host="smtp.example.org", smtp_from="avisos@example.org")
    recipient = "persona@example.org"
    token = token_urlsafe()
    with patch("smtplib.SMTP", side_effect=OSError(f"{recipient} {token}")):
        send_recovery_email(settings, recipient, token)
    assert "proveedor SMTP" in caplog.text
    assert token not in caplog.text and recipient not in caplog.text


def test_rate_limit_window_and_memory_bound() -> None:
    """El límite se libera tras vencer cada ventana, sin desalojar clientes activos."""
    limiter = RateLimiter(maximum_clients=2)
    with patch("movicaldas.infrastructure.security.limits.monotonic") as clock:
        clock.return_value = 0
        assert limiter.allow("a", limit=1, seconds=60)
        assert limiter.allow("b", limit=1, seconds=10)
        assert not limiter.allow("b", limit=1, seconds=10)
        assert not limiter.allow("c", limit=1)
        clock.return_value = 10
        assert limiter.allow("b", limit=1, seconds=10)
        assert not limiter.allow("a", limit=1)
        clock.return_value = 60
        assert limiter.allow("c", limit=1)
        assert list(limiter.buckets) == ["c"]


@pytest.mark.parametrize(
    "settings",
    [
        Settings(public_origin="https://example.org/app"),
        Settings(environment="unknown"),
        Settings(session_ttl_minutes=0),
        Settings(gps_retention_days=0),
        Settings(
            environment="production",
            public_origin="https://example.org",
            smtp_host="smtp.example.org",
            smtp_from="avisos@example.org",
            smtp_starttls=False,
        ),
    ],
)
def test_invalid_settings_fail_before_serving_traffic(settings: Settings) -> None:
    """La instalación rechaza valores que impidan aplicar límites o cifrado."""
    with pytest.raises(ValueError):
        settings.validate()


def test_database_url_translation(monkeypatch) -> None:
    """Selecciona el mismo adaptador para nombres PostgreSQL compatibles."""
    monkeypatch.setenv("MOVICALDAS_ENV", "test")
    monkeypatch.setenv("PUBLIC_ORIGIN", "http://127.0.0.1:8000/")
    for prefix in ("postgres", "postgresql"):
        monkeypatch.setenv("DATABASE_URL", f"{prefix}://localhost/movicaldas_ci")
        settings = Settings.from_env()
        assert settings.database_url == "postgresql+psycopg://localhost/movicaldas_ci"
        assert settings.public_origin == "http://127.0.0.1:8000"
