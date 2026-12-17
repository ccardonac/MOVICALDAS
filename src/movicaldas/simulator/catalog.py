"""Catálogo demostrativo independiente del proveedor de posiciones."""

from dataclasses import asdict, dataclass
from math import asin, cos, radians, sin, sqrt
from typing import Literal

Point = tuple[float, float]
RouteType = Literal["urban", "metropolitan", "rural"]
DirectionId = Literal["outbound", "inbound"]
CENTER: Point = (6.09170, -75.63600)
MODE = "synthetic"


@dataclass(frozen=True, slots=True)
class Stop:
    """Paradero ilustrativo situado sobre un vértice del trazado."""

    id: str
    name: str
    lat: float
    lon: float
    distance_m: float


@dataclass(frozen=True, slots=True)
class Direction:
    """Recorrido orientado y distancias acumuladas desde su origen."""

    id: DirectionId
    name: str
    origin: str
    destination: str
    shape: tuple[Point, ...]
    stops: tuple[Stop, ...]
    cumulative_m: tuple[float, ...]

    @property
    def length_m(self) -> float:
        """Devuelve la longitud total del trazado en metros."""
        return self.cumulative_m[-1]


@dataclass(frozen=True, slots=True)
class Route:
    """Ficha de demostración sin datos de operación comercial."""

    id: str
    name: str
    type: RouteType
    color: str
    description: str
    directions: tuple[Direction, Direction]
    cruise_kmh: float
    transport_company: None = None
    fare_cop: None = None
    official_schedule: None = None


def distance_m(origin: Point, destination: Point) -> float:
    """Calcula la distancia de arco terrestre entre coordenadas WGS84."""
    lat_a, lon_a = map(radians, origin)
    lat_b, lon_b = map(radians, destination)
    haversine = sin((lat_b - lat_a) / 2) ** 2 + (
        cos(lat_a) * cos(lat_b) * sin((lon_b - lon_a) / 2) ** 2
    )
    return 2 * 6_371_008.8 * asin(sqrt(min(1.0, haversine)))


def _direction(
    direction_id: DirectionId,
    shape: tuple[Point, ...],
    anchors: tuple[tuple[int, str, str], ...],
) -> Direction:
    cumulative = [0.0]
    for first, second in zip(shape, shape[1:], strict=False):
        cumulative.append(round(cumulative[-1] + distance_m(first, second), 2))
    stops = tuple(
        Stop(stop_id, name, *shape[index], cumulative[index]) for index, stop_id, name in anchors
    )
    return Direction(
        direction_id,
        "Ida" if direction_id == "outbound" else "Regreso",
        stops[0].name,
        stops[-1].name,
        shape,
        stops,
        tuple(cumulative),
    )


def _route(
    *,
    route_id: str,
    name: str,
    route_type: RouteType,
    color: str,
    description: str,
    cruise_kmh: float,
    shape: tuple[Point, ...],
    stops: tuple[tuple[int, str, str], ...],
) -> Route:
    return Route(
        route_id,
        name,
        route_type,
        color,
        description,
        (
            _direction("outbound", shape, stops),
            _direction(
                "inbound",
                shape[::-1],
                tuple((len(shape) - 1 - index, sid, name) for index, sid, name in stops[::-1]),
            ),
        ),
        cruise_kmh,
    )


# Trazados esquemáticos de elaboración propia. Los puntos de referencia
# geográficos orientan la demostración. No describen rutas autorizadas.
ROUTES = (
    _route(
        route_id="urban-centro",
        name="Urbana · Centro–Terminal Norte",
        route_type="urban",
        color="#15865e",
        description="Conserva los paraderos ilustrativos de la ruta urbana del prototipo académico 0.2.",
        cruise_kmh=20.0,
        shape=(
            CENTER,
            (6.09228, -75.63576),
            (6.09260, -75.63522),
            (6.09280, -75.63400),
            (6.09369, -75.63378),
            (6.09480, -75.63350),
            (6.09543, -75.63299),
            (6.09577, -75.63193),
            (6.09620, -75.63120),
            (6.09741, -75.63069),
            (6.09820, -75.63062),
            (6.09900, -75.63000),
        ),
        stops=(
            (0, "centro", "Parque Principal"),
            (3, "alcaldia", "Alcaldía"),
            (5, "hospital", "Hospital"),
            (8, "colegio", "Colegio"),
            (11, "terminal-norte", "Terminal Norte"),
        ),
    ),
    _route(
        route_id="metro-la-estrella",
        name="Caldas · Estación La Estrella",
        route_type="metropolitan",
        color="#2563b4",
        description="Enlace demostrativo hacia el entorno de la estación La Estrella del Metro.",
        cruise_kmh=34.0,
        shape=(
            CENTER,
            (6.09226, -75.63530),
            (6.09397, -75.63464),
            (6.09566, -75.63370),
            (6.09812, -75.63237),
            (6.10096, -75.63147),
            (6.10362, -75.63146),
            (6.10594, -75.63183),
            (6.10859, -75.63208),
            (6.11131, -75.63148),
            (6.11519, -75.63051),
            (6.11871, -75.63005),
            (6.12210, -75.63022),
            (6.12533, -75.63069),
            (6.12878, -75.63094),
            (6.13195, -75.63031),
            (6.13457, -75.62918),
            (6.13803, -75.62883),
            (6.14130, -75.62824),
            (6.14468, -75.62743),
            (6.14790, -75.62681),
            (6.15091, -75.62643),
            (6.15267, -75.62655),
        ),
        stops=(
            (0, "centro", "Parque Principal"),
            (5, "salida-norte", "Salida norte"),
            (12, "sector-la-tablaza", "Sector La Tablaza"),
            (19, "corredor-sur", "Corredor Sur"),
            (22, "metro-estrella", "Estación La Estrella"),
        ),
    ),
    _route(
        route_id="rural-la-valeria",
        name="Veredal · Demostración",
        route_type="rural",
        color="#a65c13",
        description="Conserva los paraderos ilustrativos de la ruta veredal del prototipo académico 0.2.",
        cruise_kmh=22.0,
        shape=(
            CENTER,
            (6.09114, -75.63670),
            (6.09032, -75.63706),
            (6.08963, -75.63792),
            (6.08900, -75.63850),
            (6.08867, -75.63907),
            (6.08780, -75.63976),
            (6.08742, -75.64101),
            (6.08680, -75.64200),
            (6.08633, -75.64277),
            (6.08601, -75.64368),
            (6.08532, -75.64463),
            (6.08500, -75.64550),
            (6.08419, -75.64633),
            (6.08336, -75.64604),
            (6.08200, -75.64700),
        ),
        stops=(
            (0, "centro", "Parque Principal"),
            (4, "rural-a", "Paradero rural A"),
            (8, "rural-b", "Paradero rural B"),
            (12, "rural-c", "Paradero rural C"),
            (15, "vereda-final", "Vereda (final)"),
        ),
    ),
)
ROUTE_BY_ID = {route.id: route for route in ROUTES}


def catalog_payload() -> dict[str, object]:
    """Devuelve el contrato JSON público del catálogo."""
    routes = []
    for route in ROUTES:
        entry = asdict(route)
        entry.pop("cruise_kmh")
        for direction in entry["directions"]:
            direction.pop("cumulative_m")
        routes.append(entry)
    return {
        "mode": MODE,
        "center": CENTER,
        "routes": routes,
        "notice": "Trazados y paraderos ilustrativos. Consulta independiente del servicio oficial.",
        "references": [
            {
                "name": "Alcaldía de Caldas · Diagnóstico de vías y transporte",
                "url": "https://anterior.caldasantioquia.gov.co/wp-content/uploads/2024/09/11.-Diagnostico-Dimension-Funcional-Vias-y-Transporte.pdf",
            },
            {
                "name": "Metro de Medellín · Línea A",
                "url": "https://www.metrodemedellin.gov.co/usuarios/sistema-integrado/linea-a",
            },
            {
                "name": "OpenStreetMap · Referencias geográficas de Caldas",
                "url": "https://wiki.openstreetmap.org/wiki/ES:Caldas_(Antioquia)",
            },
        ],
    }


def nearest_stops(point: Point, limit: int = 5) -> list[dict[str, str | float]]:
    """Ordena paraderos físicos por distancia en línea recta al usuario."""
    entries: dict[str, dict[str, str | float]] = {}
    for route in ROUTES:
        for stop in route.directions[0].stops:
            entries.setdefault(
                stop.id,
                {
                    "id": stop.id,
                    "name": stop.name,
                    "lat": stop.lat,
                    "lon": stop.lon,
                    "distance_m": round(distance_m(point, (stop.lat, stop.lon)), 1),
                },
            )
    return sorted(entries.values(), key=lambda stop: float(stop["distance_m"]))[:limit]
