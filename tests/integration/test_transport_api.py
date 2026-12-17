"""Contratos HTTP y WebSocket sobre la aplicación ASGI de simulación."""

from datetime import UTC, datetime

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from starlette.websockets import WebSocketDisconnect

from movicaldas.analytics.router import router as analytics_router
from movicaldas.simulator.engine import Simulator
from movicaldas.simulator.router import get_position_source
from movicaldas.simulator.router import router as transport_router


class FrozenPositions(Simulator):
    """Fija la observación durante las pruebas de recepción."""

    def current_snapshot(self):
        return self.snapshot_at(0, datetime(2026, 12, 16, 13, tzinfo=UTC))


@pytest.fixture
def client():
    app = FastAPI()
    app.include_router(transport_router)
    app.include_router(analytics_router)
    app.dependency_overrides[get_position_source] = FrozenPositions
    with TestClient(app) as test_client:
        yield test_client


def test_catalog_snapshot_and_nearby(client):
    catalog = client.get("/api/v1/transport/catalog").json()
    snapshot = client.get("/api/v1/transport/snapshot").json()
    latitude, longitude = catalog["center"]
    nearby = client.get("/api/v1/transport/nearby", params={"lat": latitude, "lon": longitude})
    assert len(catalog["routes"]) == 3
    assert len(snapshot["vehicles"]) == 9
    assert nearby.json()["stops"][0]["distance_m"] == 0
    assert client.get("/api/v1/transport/nearby", params={"lat": 101, "lon": 0}).status_code == 422


def test_eta_selects_direction_and_excludes_unavailable_stops(client):
    url = "/api/v1/transport/eta"
    query = {"route_id": "urban-centro", "stop_id": "hospital"}
    outbound = client.get(url, params=query)
    inbound = client.get(url, params={**query, "direction_id": "inbound"})
    assert outbound.status_code == inbound.status_code == 200
    assert [row["vehicle_id"] for row in outbound.json()["arrivals"]] == ["U-103", "U-101"]
    assert [row["vehicle_id"] for row in inbound.json()["arrivals"]] == ["U-102"]
    assert client.get(url, params={**query, "stop_id": "not-a-stop"}).status_code == 404
    assert client.get(url, params={**query, "route_id": "not-a-route"}).status_code == 404
    assert client.get(url, params={**query, "direction_id": "not-a-direction"}).status_code == 422


def test_read_only_socket_receives_same_contract_and_rejects_messages(client):
    with client.websocket_connect("/ws/vehicles", headers={"origin": "http://testserver"}) as ws:
        assert (
            ws.receive_json()["vehicles"]
            == client.get("/api/v1/transport/snapshot").json()["vehicles"]
        )
        ws.send_bytes(b"client message")
        with pytest.raises(WebSocketDisconnect) as failure:
            ws.receive_json()
        assert failure.value.code == 1_008


def test_socket_rejects_cross_origin_browser(client):
    with pytest.raises(WebSocketDisconnect) as failure:
        with client.websocket_connect("/ws/vehicles", headers={"origin": "https://other.test"}):
            pytest.fail("Cross-origin socket accepted")
    assert failure.value.code == 1_008


def test_analysis_endpoints_label_their_source(client):
    summary = client.get("/api/v1/analytics/summary").json()
    model = client.get("/api/v1/analytics/model").json()
    assert summary["mode"] == model["mode"] == "synthetic"
    assert model["status"] == "experimental"
    assert model["test_samples"] > 0
