"""Generación reproducible, estadísticas y evaluación de tiempos sintéticos."""

from collections import defaultdict
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from functools import lru_cache
from random import Random
from statistics import mean

from movicaldas.simulator.catalog import MODE, ROUTES, Route

SEED = 20261216
BOGOTA = timezone(timedelta(hours=-5))
TRAFFIC_LEVELS = {"light": 0, "moderate": 1, "heavy": 2}
FEATURE_NAMES = (
    "route_index",
    "direction_index",
    "distance_km",
    "hour",
    "weekday",
    "traffic_index",
    "intermediate_stops",
)


@dataclass(frozen=True, slots=True)
class HistoricalTrip:
    """Observación fabricada de un viaje completo para análisis y pruebas."""

    route_id: str
    direction_id: str
    departure_at: datetime
    distance_km: float
    intermediate_stops: int
    traffic: str
    synthetic_demand: int
    duration_min: float
    delay_min: float

    def features(self) -> tuple[float, ...]:
        """Devuelve únicamente variables disponibles antes del inicio del viaje."""
        route_index = next(index for index, route in enumerate(ROUTES) if route.id == self.route_id)
        return (
            route_index,
            int(self.direction_id == "inbound"),
            self.distance_km,
            self.departure_at.hour,
            self.departure_at.weekday(),
            TRAFFIC_LEVELS[self.traffic],
            self.intermediate_stops,
        )


def _fake_trip(
    route: Route,
    direction_index: int,
    departure: datetime,
    random: Random,
) -> HistoricalTrip:
    direction = route.directions[direction_index]
    peak = departure.hour in (6, 7, 8, 17, 18)
    weekend = departure.weekday() >= 5
    weights = (26, 44, 30) if peak and not weekend else (62, 29, 9)
    traffic = random.choices(tuple(TRAFFIC_LEVELS), weights=weights)[0]
    distance = direction.length_m / 1_000
    stops = len(direction.stops) - 2
    demand = max(0, round(random.gauss(31 if peak and not weekend else 14, 5)))
    baseline = distance * 60 / route.cruise_kmh + stops * 0.25
    traffic_delay = (0, 0.31, 0.76)[TRAFFIC_LEVELS[traffic]] * baseline
    duration = max(0.6, baseline + traffic_delay + demand * 0.013 + random.gauss(0, 0.55))
    return HistoricalTrip(
        route.id,
        direction.id,
        departure,
        round(distance, 3),
        stops,
        traffic,
        demand,
        round(duration, 2),
        round(max(0, duration - baseline), 2),
    )


@lru_cache(maxsize=2)
def generate_history(seed: int = SEED, days: int = 14) -> tuple[HistoricalTrip, ...]:
    """Genera salidas, tráfico, afluencia ilustrativa y duraciones reproducibles.

    Args:
        seed: Semilla de generación.
        days: Días consecutivos desde el 1 de diciembre del escenario.

    Returns:
        Viajes sintéticos ordenados por hora de salida y ruta.
    """
    if not 2 <= days <= 45:
        raise ValueError("Se requieren entre 2 y 45 días de escenario")
    random = Random(seed)
    start = datetime(2026, 12, 1, tzinfo=BOGOTA)
    trips = []
    for day in range(days):
        for hour in range(5, 22):
            for route in ROUTES:
                for direction_index in range(len(route.directions)):
                    starts = random.sample(range(2, 58), k=2 if hour in (6, 7, 8, 17, 18) else 1)
                    for minute in starts:
                        departure = start + timedelta(days=day, hours=hour, minutes=minute)
                        trips.append(_fake_trip(route, direction_index, departure, random))
    return tuple(sorted(trips, key=lambda item: item.departure_at))


def _averages(trips: list[HistoricalTrip] | tuple[HistoricalTrip, ...]) -> dict[str, int | float]:
    return {
        "trips": len(trips),
        "average_duration_min": round(mean(trip.duration_min for trip in trips), 2),
        "average_delay_min": round(mean(trip.delay_min for trip in trips), 2),
    }


def _estimated_interval(trips: list[HistoricalTrip] | tuple[HistoricalTrip, ...]) -> float:
    departures: dict[tuple[str, str, object], list[datetime]] = defaultdict(list)
    for trip in trips:
        key = (trip.route_id, trip.direction_id, trip.departure_at.date())
        departures[key].append(trip.departure_at)
    intervals = [
        (second - first).total_seconds() / 60
        for times in departures.values()
        for first, second in zip(times, times[1:], strict=False)
    ]
    return round(mean(intervals), 2) if intervals else 0.0


@lru_cache(maxsize=1)
def summary() -> dict[str, object]:
    """Calcula promedios, intervalo y hora pico a partir de viajes sintéticos."""
    trips = generate_history()
    by_hour: dict[int, list[HistoricalTrip]] = defaultdict(list)
    by_route: dict[str, list[HistoricalTrip]] = defaultdict(list)
    for trip in trips:
        by_hour[trip.departure_at.hour].append(trip)
        by_route[trip.route_id].append(trip)
    hourly = [
        {
            "hour": hour,
            "synthetic_demand": sum(trip.synthetic_demand for trip in entries),
            **_averages(entries),
        }
        for hour, entries in sorted(by_hour.items())
    ]
    return {
        "mode": MODE,
        "total_trips": len(trips),
        "average_duration_min": round(mean(trip.duration_min for trip in trips), 2),
        "average_delay_min": round(mean(trip.delay_min for trip in trips), 2),
        "estimated_interval_min": _estimated_interval(trips),
        "peak_hour": max(hourly, key=lambda item: item["synthetic_demand"])["hour"],
        "hourly": hourly,
        "routes": [
            {
                "route_id": route_id,
                "estimated_interval_min": _estimated_interval(entries),
                **_averages(entries),
            }
            for route_id, entries in by_route.items()
        ],
        "timezone": "America/Bogota",
        "time_window": [trips[0].departure_at.isoformat(), trips[-1].departure_at.isoformat()],
    }


@lru_cache(maxsize=1)
def evaluate_model() -> dict[str, object]:
    """Entrena y evalúa un estimador sobre una partición cronológica reproducible."""
    from sklearn.ensemble import RandomForestRegressor  # type: ignore[import-untyped]
    from sklearn.metrics import (  # type: ignore[import-untyped]
        mean_absolute_error,
        r2_score,
        root_mean_squared_error,
    )

    trips = generate_history()
    cutoff = trips[-1].departure_at.replace(hour=0, minute=0) - timedelta(days=3)
    train = [item for item in trips if item.departure_at < cutoff]
    test = [item for item in trips if item.departure_at >= cutoff]
    model = RandomForestRegressor(
        n_estimators=64,
        min_samples_leaf=4,
        random_state=SEED,
        n_jobs=1,
    )
    model.fit([item.features() for item in train], [item.duration_min for item in train])
    predicted = model.predict([item.features() for item in test])
    observed = [item.duration_min for item in test]

    prior: dict[tuple[str, str], list[float]] = defaultdict(list)
    for item in train:
        prior[item.route_id, item.direction_id].append(item.duration_min)
    prior_means = {key: mean(times) for key, times in prior.items()}
    baseline = [prior_means[item.route_id, item.direction_id] for item in test]

    return {
        "mode": MODE,
        "status": "experimental",
        "target": "Duración total del recorrido simulado, en minutos",
        "algorithm": "RandomForestRegressor",
        "features": FEATURE_NAMES,
        "split": "Primeros 10 días para entrenamiento y últimos 4 para evaluación",
        "cutoff": cutoff.isoformat(),
        "train_samples": len(train),
        "test_samples": len(test),
        "mae_minutes": round(float(mean_absolute_error(observed, predicted)), 3),
        "rmse_minutes": round(float(root_mean_squared_error(observed, predicted)), 3),
        "r2": round(float(r2_score(observed, predicted)), 3),
        "baseline_mae_minutes": round(float(mean_absolute_error(observed, baseline)), 3),
        "baseline": "Media de entrenamiento por ruta y sentido",
        "examples": [
            {
                "route_id": test[index].route_id,
                "hour": test[index].departure_at.hour,
                "actual_minutes": observed[index],
                "predicted_minutes": round(float(predicted[index]), 2),
            }
            for index in range(0, len(test), 1 + len(test) // 6)
        ],
    }
