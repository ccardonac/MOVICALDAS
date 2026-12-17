"""Regenera los recursos estáticos a partir de los mismos servicios del backend."""

import argparse
import csv
import json
from dataclasses import asdict
from datetime import UTC, datetime, timedelta
from pathlib import Path

from movicaldas.analytics.metrics import evaluate_model, generate_history, summary

from .catalog import MODE, catalog_payload
from .engine import INTERVAL_MS, SIMULATED_SECONDS_PER_SECOND, Simulator

SCENARIO_START = datetime(2026, 12, 16, 13, 0, tzinfo=UTC)
SCENARIO_DURATION_S = 120


def _write_json(path: Path, payload: dict[str, object]) -> None:
    path.write_text(
        json.dumps(payload, ensure_ascii=False, separators=(",", ":"), allow_nan=False) + "\n",
        encoding="utf-8",
    )


def export_demo(destination: Path) -> None:
    """Genera el catálogo, las escenas, los indicadores y el histórico CSV."""
    destination.mkdir(parents=True, exist_ok=True)
    simulator = Simulator()
    step_s = INTERVAL_MS // 1_000
    _write_json(destination / "catalog.json", catalog_payload())
    _write_json(
        destination / "simulation.json",
        {
            "mode": MODE,
            "interval_ms": INTERVAL_MS,
            "simulated_seconds_per_second": SIMULATED_SECONDS_PER_SECOND,
            "frames": [
                simulator.snapshot_at(second, SCENARIO_START + timedelta(seconds=second))
                for second in range(0, SCENARIO_DURATION_S, step_s)
            ],
        },
    )
    _write_json(
        destination / "analytics.json",
        {
            "mode": MODE,
            "summary": summary(),
            "model": evaluate_model(),
        },
    )
    rows = [asdict(trip) for trip in generate_history()]
    for row in rows:
        row["departure_at"] = row["departure_at"].isoformat()
        row["mode"] = MODE
    with (destination / "synthetic-trips.csv").open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def main() -> None:
    """Punto de entrada para generar el demostrador desde la terminal."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path, nargs="?", default=Path("web/data"))
    args = parser.parse_args()
    export_demo(args.destination)


if __name__ == "__main__":
    main()
