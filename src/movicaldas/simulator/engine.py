"""Posiciones y tiempos de llegada deterministas para una flota simulada."""

from bisect import bisect_right
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from random import Random
from time import monotonic
from typing import Literal, Protocol, TypedDict

from .catalog import MODE, ROUTES, Direction, Point, Route

INTERVAL_MS = 2_000
SIMULATED_SECONDS_PER_SECOND = 4
STALE_AFTER_S = 15
Traffic = Literal["light", "moderate", "heavy"]
VehicleState = Literal["moving", "waiting", "delayed", "stale"]
TRAFFIC_FACTORS: dict[Traffic, float] = {"light": 1.0, "moderate": 0.73, "heavy": 0.43}


class VehiclePosition(TypedDict):
    """Posición pública, sin información personal ni identificadores reales."""

    id: str
    route_id: str
    direction_id: str
    lat: float
    lon: float
    speed_kmh: float
    distance_m: float
    progress: float
    state: VehicleState
    last_report_at: str
    age_s: int
    next_stop_id: str | None
    eta_minutes: float | None
    stop_etas: dict[str, float | None]
    delay_s: int


class Incident(TypedDict):
    """Novedad del escenario, vinculada a una ruta y un sentido."""

    id: str
    route_id: str
    direction_id: str
    title: str
    description: str
    severity: Literal["info", "warning"]
    started_at: str


class TrafficReport(TypedDict):
    """Nivel de tráfico de un recorrido orientado."""

    route_id: str
    direction_id: str
    level: Traffic


class Snapshot(TypedDict):
    """Contrato compartido por HTTP, WebSocket y el demostrador estático."""

    mode: str
    generated_at: str
    elapsed_s: int
    vehicles: list[VehiclePosition]
    incidents: list[Incident]
    traffic: list[TrafficReport]


class PositionSource(Protocol):
    """Puerto de lectura para el adaptador de posiciones vigente."""

    def current_snapshot(self) -> Snapshot:
        """Devuelve un corte consistente de las observaciones disponibles."""
        ...


@dataclass(frozen=True, slots=True)
class Movement:
    """Intervalo de avance o detención, medido en segundos virtuales."""

    direction: Direction
    start_s: float
    end_s: float
    start_m: float
    end_m: float
    speed_kmh: float
    traffic: Traffic
    stop_id: str
    delay_before_s: float
    trip_arrivals: tuple[tuple[str, float], ...]


@dataclass(frozen=True, slots=True)
class VehiclePlan:
    """Calendario cíclico reproducible para un vehículo de demostración."""

    id: str
    route: Route
    offset_s: int
    movements: tuple[Movement, ...]
    movement_starts: tuple[float, ...]

    def current_movement(self, elapsed_s: int) -> tuple[Movement, float]:
        """Busca en tiempo logarítmico el intervalo de la posición solicitada."""
        phase = (elapsed_s * SIMULATED_SECONDS_PER_SECOND + self.offset_s) % self.movements[
            -1
        ].end_s
        index = bisect_right(self.movement_starts, phase) - 1
        return self.movements[index], phase


def point_on_shape(direction: Direction, travelled_m: float) -> Point:
    """Interpola por distancia acumulada sobre el segmento activo del recorrido."""
    travelled_m = max(0.0, min(direction.length_m, travelled_m))
    index = min(len(direction.shape) - 2, bisect_right(direction.cumulative_m, travelled_m) - 1)
    start, end = direction.cumulative_m[index : index + 2]
    ratio = (travelled_m - start) / (end - start)
    start_lat, start_lon = direction.shape[index]
    end_lat, end_lon = direction.shape[index + 1]
    return (
        start_lat + (end_lat - start_lat) * ratio,
        start_lon + (end_lon - start_lon) * ratio,
    )


def _trip_plan(
    route: Route,
    direction: Direction,
    starts_s: float,
    random: Random,
) -> tuple[Movement, ...]:
    # Las demoras se programan por tramo para poder calcular llegadas futuras
    # sin extrapolar la velocidad instantánea de un vehículo detenido.
    schedule: list[tuple[float, float, float, float, float, Traffic, str, float]] = []
    arrivals = [(direction.stops[0].id, starts_s)]
    ends_s = starts_s + 18.0
    delay_s = 0.0
    schedule.append((starts_s, ends_s, 0, 0, 0, "light", direction.stops[0].id, 0))
    for index, (from_stop, to_stop) in enumerate(
        zip(direction.stops, direction.stops[1:], strict=False)
    ):
        traffic = random.choices(tuple(TRAFFIC_FACTORS), weights=(58, 28, 14))[0]
        nominal_speed = route.cruise_kmh * random.uniform(0.90, 1.10)
        speed = nominal_speed * TRAFFIC_FACTORS[traffic]
        metres = to_stop.distance_m - from_stop.distance_m
        duration_s = metres * 3.6 / speed
        arrival_s = ends_s + duration_s
        schedule.append(
            (
                ends_s,
                arrival_s,
                from_stop.distance_m,
                to_stop.distance_m,
                speed,
                traffic,
                to_stop.id,
                delay_s,
            )
        )
        delay_s += duration_s - metres * 3.6 / nominal_speed
        arrivals.append((to_stop.id, arrival_s))
        ends_s = arrival_s + (25 if index == len(direction.stops) - 2 else 15)
        schedule.append(
            (
                arrival_s,
                ends_s,
                to_stop.distance_m,
                to_stop.distance_m,
                0,
                traffic,
                to_stop.id,
                delay_s,
            )
        )
    trip_arrivals = tuple(arrivals)
    return tuple(Movement(direction, *movement, trip_arrivals) for movement in schedule)


def _vehicle_plans(seed: int) -> tuple[VehiclePlan, ...]:
    random = Random(seed)
    plans: list[VehiclePlan] = []
    for route in ROUTES:
        prefix = {"urban": "U", "metropolitan": "M", "rural": "V"}[route.type]
        for number in range(101, 104):
            outbound = _trip_plan(route, route.directions[0], 0.0, random)
            inbound = _trip_plan(route, route.directions[1], outbound[-1].end_s, random)
            movements = outbound + inbound
            # Reparte la flota inicial entre ida, regreso y un origen próximo.
            offset = {
                101: 30,
                102: int(outbound[-1].end_s + 60),
                103: 95,
            }[number]
            plans.append(
                VehiclePlan(
                    f"{prefix}-{number}",
                    route,
                    offset,
                    movements,
                    tuple(movement.start_s for movement in movements),
                )
            )
    return tuple(plans)


def _iso(value: datetime) -> str:
    return value.astimezone(UTC).isoformat(timespec="seconds").replace("+00:00", "Z")


class Simulator:
    """Adaptador reproducible. La instancia no muta al generar una observación."""

    def __init__(self, seed: int = 20261216) -> None:
        self._plans = _vehicle_plans(seed)
        self._start = monotonic()

    def current_snapshot(self) -> Snapshot:
        """Devuelve la posición calculada para el reloj monotónico local."""
        return self.snapshot_at(int(monotonic() - self._start), datetime.now(UTC))

    def snapshot_at(self, elapsed_s: int, timestamp: datetime) -> Snapshot:
        """Genera una escena puntual con tráfico, pérdida de señal y ETAs.

        Args:
            elapsed_s: Segundos de reproducción transcurridos.
            timestamp: Instante de emisión con zona horaria.

        Returns:
            Escena serializable sin referencias a infraestructura externa.
        """
        if elapsed_s < 0 or timestamp.utcoffset() is None:
            raise ValueError("Se requiere tiempo no negativo y un instante con zona horaria")

        vehicles: list[VehiclePosition] = []
        incidents: dict[tuple[str, str], Incident] = {}
        traffic_by_direction: dict[tuple[str, str], Traffic] = {
            (route.id, direction.id): "light" for route in ROUTES for direction in route.directions
        }
        for plan in self._plans:
            cycle_s = elapsed_s % 120
            silence_s = cycle_s - 29 if plan.id == "U-103" and 30 <= cycle_s < 64 else 0
            movement, phase = plan.current_movement(elapsed_s - silence_s)
            position = self._position(plan, movement, phase, timestamp, silence_s)
            key = (plan.route.id, movement.direction.id)
            vehicles.append(position)

            if TRAFFIC_FACTORS[movement.traffic] < TRAFFIC_FACTORS[traffic_by_direction[key]]:
                traffic_by_direction[key] = movement.traffic
            if movement.traffic == "heavy":
                busy_s = (phase - movement.start_s) / SIMULATED_SECONDS_PER_SECOND
                incidents.setdefault(
                    key,
                    {
                        "id": f"trafico-{key[0]}-{key[1]}",
                        "route_id": key[0],
                        "direction_id": key[1],
                        "title": "Congestión simulada",
                        "description": "El escenario reduce la velocidad de un vehículo en este sentido.",
                        "severity": "warning",
                        "started_at": _iso(timestamp - timedelta(seconds=busy_s + silence_s)),
                    },
                )
            if position["state"] == "stale":
                incidents[(plan.id, key[1])] = {
                    "id": f"senal-{plan.id}",
                    "route_id": key[0],
                    "direction_id": key[1],
                    "title": "Último reporte vencido",
                    "description": "Se congeló la posición de un vehículo para simular pérdida de señal.",
                    "severity": "info",
                    "started_at": position["last_report_at"],
                }
        return {
            "mode": MODE,
            "generated_at": _iso(timestamp),
            "elapsed_s": elapsed_s,
            "vehicles": vehicles,
            "incidents": list(incidents.values()),
            "traffic": [
                {"route_id": route_id, "direction_id": direction, "level": level}
                for (route_id, direction), level in traffic_by_direction.items()
            ],
        }

    @staticmethod
    def _position(
        plan: VehiclePlan,
        movement: Movement,
        phase: float,
        timestamp: datetime,
        silence_s: int,
    ) -> VehiclePosition:
        ratio = (phase - movement.start_s) / (movement.end_s - movement.start_s)
        metres = movement.start_m + (movement.end_m - movement.start_m) * ratio
        lat, lon = point_on_shape(movement.direction, metres)
        moving = movement.speed_kmh > 0
        stale = silence_s > STALE_AFTER_S
        state: VehicleState = "moving"
        if stale:
            state = "stale"
        elif not moving:
            state = "waiting"
        elif movement.traffic == "heavy":
            state = "delayed"

        stop_etas: dict[str, float | None] = {}
        for stop_id, arrival_s in movement.trip_arrivals:
            if stale:
                stop_etas[stop_id] = None
            elif stop_id == movement.stop_id and not moving:
                stop_etas[stop_id] = 0.0
            elif arrival_s >= phase:
                stop_etas[stop_id] = round((arrival_s - phase) / 60, 1)
            else:
                stop_etas[stop_id] = None
        nominal_s = (metres - movement.start_m) * 3.6 / plan.route.cruise_kmh
        travelled_s = phase - movement.start_s if moving else 0
        delay_s = max(0, round(movement.delay_before_s + travelled_s - nominal_s))
        return {
            "id": plan.id,
            "route_id": plan.route.id,
            "direction_id": movement.direction.id,
            "lat": round(lat, 6),
            "lon": round(lon, 6),
            "speed_kmh": round(movement.speed_kmh, 1),
            "distance_m": round(metres, 1),
            "progress": round(metres / movement.direction.length_m, 4),
            "state": state,
            "last_report_at": _iso(timestamp - timedelta(seconds=silence_s)),
            "age_s": silence_s,
            "next_stop_id": None if stale else movement.stop_id,
            "eta_minutes": stop_etas[movement.stop_id],
            "stop_etas": stop_etas,
            "delay_s": delay_s,
        }
