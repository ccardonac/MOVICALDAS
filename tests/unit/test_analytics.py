"""Histórico reproducible y validación cronológica de la predicción."""

import csv
import json
from pathlib import Path

import pytest

from movicaldas.analytics.metrics import evaluate_model, generate_history, summary
from movicaldas.simulator.export import export_demo


def test_history_generation_is_ordered_and_seeded():
    history = generate_history()
    assert len(history) == 1_848
    assert generate_history(seed=1) != history
    assert history == tuple(sorted(history, key=lambda entry: entry.departure_at))
    assert all(row.duration_min >= row.delay_min >= 0 for row in history)
    with pytest.raises(ValueError):
        generate_history(days=0)


def test_aggregate_counts_and_model_metrics():
    aggregates = summary()
    model = evaluate_model()
    assert aggregates["total_trips"] == len(generate_history())
    assert sum(row["trips"] for row in aggregates["routes"]) == aggregates["total_trips"]
    assert sum(row["trips"] for row in aggregates["hourly"]) == aggregates["total_trips"]
    assert model["train_samples"] == 1_320
    assert model["test_samples"] == 528
    assert 0 < model["mae_minutes"] <= model["rmse_minutes"]
    assert model["mae_minutes"] < model["baseline_mae_minutes"]
    assert 0 <= model["r2"] <= 1


def test_public_data_export_matches_backend_logic(tmp_path: Path):
    export_demo(tmp_path)
    catalog = json.loads((tmp_path / "catalog.json").read_text(encoding="utf-8"))
    simulation = json.loads((tmp_path / "simulation.json").read_text(encoding="utf-8"))
    analytics = json.loads((tmp_path / "analytics.json").read_text(encoding="utf-8"))
    assert catalog["mode"] == simulation["mode"] == analytics["mode"] == "synthetic"
    assert simulation["interval_ms"] == 2_000
    assert len(simulation["frames"]) == 60
    assert {item["id"] for item in catalog["routes"]} == {
        row["route_id"] for row in simulation["frames"][0]["vehicles"]
    }
    with (tmp_path / "synthetic-trips.csv").open(newline="", encoding="utf-8") as file:
        rows = list(csv.DictReader(file))
    assert len(rows) == analytics["summary"]["total_trips"]
    assert {row["mode"] for row in rows} == {"synthetic"}
