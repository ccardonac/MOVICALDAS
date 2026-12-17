"""Ciclo completo de catálogo, permisos, reportes y geolocalización."""

from dataclasses import replace
from datetime import timedelta
from io import BytesIO

from fastapi.testclient import TestClient
from openpyxl import load_workbook
from sqlalchemy import select
from sqlalchemy.orm import Session

from movicaldas.bootstrap import DEMO_OPERATOR_ID, purge_data
from movicaldas.infrastructure.database.connection import utc_now
from movicaldas.infrastructure.database.models import Position

ADMIN = "/api/v1/admin"
DRIVER = "/api/v1/driver"
OPS = "/api/v1/operations"
AUTH = "/api/v1/auth"


def register(client: TestClient, local_part: str, password: str) -> str:
    """Registra una cuenta pendiente de asignar en el panel de pruebas."""
    result = client.post(
        f"{AUTH}/register",
        json={
            "name": local_part,
            "email": f"{local_part}@example.org",
            "password": password,
            "consent": True,
        },
    )
    assert result.status_code == 201
    return result.json()["id"]


def login(client: TestClient, local_part: str, password: str) -> None:
    """Rota cookie y token al probar con otro rol."""
    result = client.post(
        f"{AUTH}/login", json={"email": f"{local_part}@example.org", "password": password}
    )
    assert result.status_code == 200
    client.headers["X-CSRF-Token"] = result.json()["csrf_token"]


def create(client: TestClient, resource: str, **payload: object) -> dict:
    """Comprueba la escritura de cada registro mediante una segunda consulta."""
    result = client.post(f"{ADMIN}/{resource}", json=payload)
    assert result.status_code == 201, result.text
    record = result.json()
    assert client.get(f"{ADMIN}/{resource}/{record['id']}").json() == record
    return record


def test_reports_access_administration_and_audit(admin, password):
    stats = {"active_trips": 0, "open_incidents": 0, "users": 1, "vehicles": 3, "routes": 6}
    assert admin.get(f"{ADMIN}/dashboard").json() == stats
    assert admin.get(f"{ADMIN}/unknown").status_code == 404
    schemas = admin.get(f"{ADMIN}/schemas").json()
    assert set(schemas) == {
        "operators",
        "routes",
        "stops",
        "vehicles",
        "schedules",
        "fares",
        "assignments",
        "users",
        "incidents",
    }
    assert schemas["routes"]["properties"]["kind"]["enum"] == ["urban", "metropolitan", "rural"]
    admin_id = admin.get(f"{ADMIN}/users").json()[0]["id"]
    assert admin.patch(f"{ADMIN}/users/{admin_id}", json={"role": "passenger"}).status_code == 409
    assert (
        admin.request("DELETE", "/api/v1/users/me", json={"password": password}).status_code == 409
    )
    assert admin.get(f"{ADMIN}/users/missing").status_code == 404
    assert admin.patch(f"{ADMIN}/users/missing", json={"role": "passenger"}).status_code == 404
    assert admin.patch(f"{ADMIN}/incidents/missing", json={"status": "open"}).status_code == 404
    user_id = register(admin, "passenger", password)
    wrong_role = {"role": "passenger", "operator_id": DEMO_OPERATOR_ID}
    assert admin.patch(f"{ADMIN}/users/{user_id}", json=wrong_role).status_code == 422
    assert admin.patch(f"{ADMIN}/users/{user_id}", json={"role": "driver"}).status_code == 422
    assert (
        admin.patch(
            f"{ADMIN}/users/{user_id}", json={"role": "passenger", "active": False}
        ).status_code
        == 200
    )
    assert admin.get(f"{ADMIN}/users/{user_id}").json()["active"] is False
    assert "password" not in admin.get(f"{ADMIN}/users").text
    assert admin.get(f"{ADMIN}/users?limit=1&offset=2").json() == []
    assert admin.get(f"{ADMIN}/users?limit=1000").status_code == 422
    audit = admin.get(f"{ADMIN}/audit")
    assert "user_access_changed" in audit.text
    assert "@" not in audit.text and password not in audit.text
    csv = admin.get(f"{ADMIN}/reports/csv")
    assert "Usuarios registrados,2" in csv.content.decode("utf-8-sig")
    assert "@example.org" not in csv.text
    xlsx = admin.get(f"{ADMIN}/reports/xlsx")
    assert load_workbook(BytesIO(xlsx.content)).active["B2"].value == 2
    assert admin.get(f"{ADMIN}/reports/pdf").content.startswith(b"%PDF")
    assert admin.get(f"{ADMIN}/reports/other").status_code == 422


def test_catalog_and_synthetic_route_editing(admin):
    route_name = "Enlace metropolitano de prueba"
    active = admin.patch(f"{ADMIN}/routes/metro-la-estrella", json={"name": route_name})
    assert active.status_code == 200, active.text
    assert active.json()["kind"] == "metropolitan"
    assert active.json()["name"] == route_name
    company = create(admin, "operators", name="Empresa ficticia", website="https://example.org")
    address = {"name": "Operador", "website": "https://usuario@example.org/"}
    assert admin.post(f"{ADMIN}/operators", json=address).status_code == 422
    assert admin.post(f"{ADMIN}/operators", json={"name": "Empresa ficticia"}).status_code == 409
    assert (
        admin.post(
            f"{ADMIN}/operators", json={"name": "Otra", "website": "file:///test"}
        ).status_code
        == 422
    )
    route = create(
        admin,
        "routes",
        operator_id=company["id"],
        name="Barrio",
        kind="urban",
        origin="Origen",
        destination="Llegada",
        direction="outbound",
    )
    route_url = f"{ADMIN}/routes/{route['id']}"
    assert admin.patch(route_url, json={"operator_id": DEMO_OPERATOR_ID}).status_code == 409
    stop = create(
        admin,
        "stops",
        route_id=route["id"],
        name="Parada",
        sequence=1,
        latitude=6.1,
        longitude=-75.5,
    )
    invalid = {
        "route_id": route["id"],
        "name": "Duplicado",
        "sequence": 1,
        "latitude": 6,
        "longitude": -75,
    }
    assert admin.post(f"{ADMIN}/stops", json=invalid).status_code == 409
    assert admin.patch(f"{ADMIN}/stops/{stop['id']}", json={"latitude": 91}).status_code == 422
    schedule = {
        "route_id": route["id"],
        "day_group": "daily",
        "first_departure": "06:00",
        "last_departure": "18:00",
        "headway_minutes": 20,
    }
    create(admin, "schedules", **schedule)
    for invalid_time in ("20:00", "06:00Z", "06:00:30"):
        invalid_schedule = schedule | {"first_departure": invalid_time}
        assert admin.post(f"{ADMIN}/schedules", json=invalid_schedule).status_code == 422
    create(admin, "fares", route_id=route["id"], label="Ejemplo", price_cop=0)
    found = admin.get(f"{OPS}/catalog", params={"origin": "ORIG", "destination": "lleg"}).json()
    assert (
        len(found["routes"])
        == len(found["stops"])
        == len(found["schedules"])
        == len(found["fares"])
        == 1
    )
    assert found["routes"][0]["synthetic"] is True
    assert admin.get(f"{OPS}/catalog", params={"origin": "%"}).json()["routes"] == []
    assert admin.delete(route_url).status_code == 204
    assert admin.get(route_url).status_code == 404
    assert admin.get(f"{ADMIN}/stops/{stop['id']}").status_code == 404
    assert admin.delete(f"{ADMIN}/operators/{company['id']}").status_code == 204


def test_driver_operator_visibility_revocation_and_incident_review(admin, password):
    driver = register(admin, "driver", password)
    observer = register(admin, "observer", password)
    other = register(admin, "other", password)
    foreign_company = create(admin, "operators", name="Empresa separada")["id"]
    for identity, role, company in (
        (driver, "driver", DEMO_OPERATOR_ID),
        (observer, "operator", DEMO_OPERATOR_ID),
        (other, "operator", foreign_company),
    ):
        data = {"role": role, "operator_id": company}
        assert admin.patch(f"{ADMIN}/users/{identity}", json=data).status_code == 200
    vehicle = admin.get(f"{ADMIN}/vehicles").json()[0]["id"]
    wrong = create(admin, "vehicles", code="EXTERNO", operator_id=foreign_company)["id"]
    trip = {"vehicle_id": vehicle, "route_id": "urban-centro"}
    mismatch = {**trip, "vehicle_id": wrong, "driver_id": driver}
    assert admin.post(f"{ADMIN}/assignments", json=mismatch).status_code == 409
    assignment = create(admin, "assignments", driver_id=driver, **trip)
    login(admin, "driver", password)
    assert admin.get(f"{DRIVER}/assignments").json()[0]["id"] == assignment["id"]
    assert admin.get(f"{DRIVER}/trips/active").json() is None
    assert admin.post(f"{DRIVER}/trips", json=trip | {"vehicle_id": wrong}).status_code == 403
    started = admin.post(f"{DRIVER}/trips", json=trip)
    assert started.status_code == 201
    assert admin.post(f"{DRIVER}/trips", json=trip).status_code == 409
    trip_id = started.json()["id"]
    path = f"{DRIVER}/trips/{trip_id}"
    assert admin.get(f"{DRIVER}/trips/active").json()["id"] == trip_id
    assert admin.patch(f"{path}/status", json={"status": "delayed"}).json()["status"] == "delayed"
    assert admin.post(f"{DRIVER}/trips/unknown/finish").status_code == 404

    point = {"latitude": 6.09, "longitude": -75.63, "speed_kmh": 20, "consent": True}
    assert admin.post(f"{path}/position", json=point | {"consent": False}).status_code == 422
    assert admin.post(f"{path}/position", json=point).status_code == 201
    assert admin.post(f"{path}/position", json=point).status_code == 429
    assert admin.get(f"{OPS}/vehicles").json()["vehicles"] == []
    admin.app.state.settings = replace(admin.app.state.settings, public_positions_enabled=True)
    shared = admin.get(f"{OPS}/vehicles").json()["vehicles"]
    assert len(shared) == 1 and shared[0]["id"] == vehicle and "driver_id" not in shared[0]
    incident = admin.post(
        f"{DRIVER}/incidents",
        json={"trip_id": trip_id, "kind": "traffic", "description": "Detalle reservado"},
    ).json()
    assert admin.get(f"{OPS}/notices").json() == []
    login(admin, "observer", password)
    assert admin.get(f"{OPS}/operator").json()["vehicles"] == shared
    login(admin, "other", password)
    assert admin.get(f"{OPS}/operator").json()["vehicles"] == []
    login(admin, "driver", password)
    assert admin.delete(f"{path}/position").status_code == 204
    assert admin.get(f"{OPS}/vehicles").json()["vehicles"] == []
    with Session(admin.app.state.engine) as db:
        db.scalar(select(Position)).recorded_at = utc_now() - timedelta(days=31)
        db.commit()
        purge_data(db, 30)
        assert db.scalar(select(Position)) is None
    assert admin.post(f"{path}/position", json=point).status_code == 201
    login(admin, "admin", password)
    review = f"{ADMIN}/incidents/{incident['id']}"
    assert admin.get(f"{ADMIN}/incidents").json() == [admin.get(review).json()]
    approved = {"status": "reviewed", "public_notice": "Tráfico de demostración"}
    assert admin.patch(review, json=approved).status_code == 200
    assert admin.get(f"{OPS}/notices").json()[0]["public_notice"] == approved["public_notice"]
    assert "reservado" not in admin.get(f"{OPS}/notices").text
    assert (
        admin.patch(f"{ADMIN}/assignments/{assignment['id']}", json={"active": False}).status_code
        == 200
    )
    assert admin.get(f"{OPS}/vehicles").json()["vehicles"] == []
    login(admin, "driver", password)
    assert admin.post(f"{path}/position", json=point).status_code == 403
    assert admin.patch(f"{path}/status", json={"status": "paused"}).status_code == 403
    report = {"trip_id": trip_id, "kind": "detour", "description": "Reporte de prueba"}
    assert admin.post(f"{DRIVER}/incidents", json=report).status_code == 403
    # Retirar el permiso y finalizar deben seguir siendo posibles tras una revocación.
    assert admin.delete(f"{path}/position").status_code == 204
    for _ in range(2):
        assert admin.post(f"{path}/finish").json()["status"] == "finished"
    assert admin.post(f"{path}/position", json=point).status_code == 409
    assert admin.get(f"{DRIVER}/trips/active").json() is None
    login(admin, "admin", password)
    assert admin.patch(f"{ADMIN}/users/{driver}", json={"role": "passenger"}).status_code == 200
