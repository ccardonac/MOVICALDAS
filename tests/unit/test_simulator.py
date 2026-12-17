"""Reglas de catálogo, progreso y vigencia de las observaciones."""

from datetime import UTC, datetime, timedelta

import pytest

from movicaldas.simulator.catalog import CENTER, MODE, ROUTES, catalog_payload, nearest_stops
from movicaldas.simulator.engine import STALE_AFTER_S, Simulator, point_on_shape

NOW = datetime(2026, 12, 16, 13, 0, tzinfo=UTC)


def test_catalog_has_directional_geometry_and_no_official_facts():
    catalog = catalog_payload()
    assert catalog["mode"] == MODE
    assert {route.type for route in ROUTES} == {"urban", "metropolitan", "rural"}
    for route in ROUTES:
        outbound, inbound = route.directions
        assert outbound.shape == inbound.shape[::-1]
        assert outbound.length_m == pytest.approx(inbound.length_m, abs=0.05)
        assert [stop.id for stop in outbound.stops] == [stop.id for stop in inbound.stops][::-1]
        assert route.fare_cop is route.official_schedule is route.transport_company is None
        for direction in route.directions:
            assert direction.stops[0].distance_m == 0
            assert direction.stops[-1].distance_m == direction.length_m
            assert point_on_shape(direction, -1) == direction.shape[0]
            assert point_on_shape(direction, direction.length_m + 1) == direction.shape[-1]
            for stop in direction.stops:
                assert point_on_shape(direction, stop.distance_m) == pytest.approx(
                    (stop.lat, stop.lon)
                )


def test_nearby_deduplicates_main_stop_and_sorts_geodesic_distance():
    nearby = nearest_stops(CENTER)
    assert len(nearby) == 5
    assert nearby[0]["id"] == "centro"
    assert nearby[0]["distance_m"] == 0
    assert len({stop["id"] for stop in nearby}) == 5
    assert [stop["distance_m"] for stop in nearby] == sorted(stop["distance_m"] for stop in nearby)


def test_snapshot_is_reproducible_and_positions_progress():
    simulator = Simulator()
    first = simulator.snapshot_at(0, NOW)
    second = simulator.snapshot_at(2, NOW + timedelta(seconds=2))
    assert first == Simulator().snapshot_at(0, NOW)
    assert len(first["vehicles"]) == 9
    assert len(first["traffic"]) == 6
    assert first["vehicles"][0]["distance_m"] < second["vehicles"][0]["distance_m"]
    assert first["vehicles"][0]["direction_id"] == "outbound"
    assert first["vehicles"][0]["stop_etas"]["centro"] is None
    assert first["vehicles"][0]["stop_etas"]["hospital"] > 0
    assert all(0 <= position["progress"] <= 1 for position in second["vehicles"])


def test_stale_report_freezes_position_and_suppresses_arrivals():
    simulator = Simulator()
    fresh = simulator.snapshot_at(29, NOW + timedelta(seconds=29))["vehicles"][2]
    stale_snapshot = simulator.snapshot_at(58, NOW + timedelta(seconds=58))
    stale = stale_snapshot["vehicles"][2]
    assert stale["id"] == fresh["id"] == "U-103"
    assert stale["state"] == "stale"
    assert stale["age_s"] > STALE_AFTER_S
    assert stale["last_report_at"] == fresh["last_report_at"]
    assert (stale["lat"], stale["lon"]) == (fresh["lat"], fresh["lon"])
    assert stale["eta_minutes"] is None
    assert set(stale["stop_etas"].values()) == {None}
    assert any(incident["id"] == "senal-U-103" for incident in stale_snapshot["incidents"])
    recovered = simulator.snapshot_at(64, NOW + timedelta(seconds=64))["vehicles"][2]
    assert recovered["state"] != "stale"
    assert recovered["age_s"] == 0


def test_congestion_and_turnaround_occur_in_a_scene_sequence():
    simulator = Simulator()
    frames = [simulator.snapshot_at(step, NOW + timedelta(seconds=step)) for step in range(120)]
    assert any(position["state"] == "delayed" for frame in frames for position in frame["vehicles"])
    assert any(
        incident["id"].startswith("trafico") for frame in frames for incident in frame["incidents"]
    )
    assert {frame["vehicles"][0]["direction_id"] for frame in frames} == {"outbound", "inbound"}


def test_semantically_invalid_simulation_time_is_rejected():
    simulator = Simulator()
    with pytest.raises(ValueError):
        simulator.snapshot_at(-1, NOW)
    with pytest.raises(ValueError):
        simulator.snapshot_at(1, NOW.replace(tzinfo=None))
