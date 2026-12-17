"""Adaptador FastAPI para consultas y streaming de la simulación."""

from asyncio import Semaphore, sleep
from typing import Annotated

from anyio import create_task_group
from fastapi import APIRouter, Depends, HTTPException, Query, WebSocket, WebSocketDisconnect

from .catalog import MODE, ROUTE_BY_ID, DirectionId, catalog_payload, nearest_stops
from .engine import INTERVAL_MS, PositionSource, Simulator, Snapshot

router = APIRouter(tags=["Transporte simulado"])
_simulator = Simulator()
_connection_slots = Semaphore(80)


def get_position_source() -> PositionSource:
    """Resuelve el adaptador de posiciones compartido por HTTP y WebSocket."""
    return _simulator


@router.get("/api/v1/transport/catalog")
def read_catalog() -> dict[str, object]:
    """Consulta el catálogo geográfico de demostración."""
    return catalog_payload()


@router.get("/api/v1/transport/snapshot")
def read_snapshot(source: Annotated[PositionSource, Depends(get_position_source)]) -> Snapshot:
    """Consulta una observación instantánea del escenario simulado."""
    return source.current_snapshot()


@router.get("/api/v1/transport/nearby")
def read_nearby(
    lat: Annotated[float, Query(ge=-90, le=90)],
    lon: Annotated[float, Query(ge=-180, le=180)],
    limit: Annotated[int, Query(ge=1, le=15)] = 5,
) -> dict[str, object]:
    """Consulta paraderos ordenados por distancia geodésica en línea recta."""
    return {"mode": MODE, "distance_method": "haversine", "stops": nearest_stops((lat, lon), limit)}


@router.get("/api/v1/transport/eta")
def read_eta(
    source: Annotated[PositionSource, Depends(get_position_source)],
    route_id: Annotated[str, Query(max_length=64)],
    stop_id: Annotated[str, Query(max_length=64)],
    direction_id: DirectionId = "outbound",
) -> dict[str, object]:
    """Devuelve llegadas de vehículos vigentes al paradero y sentido indicados."""
    route = ROUTE_BY_ID.get(route_id)
    if route is None:
        raise HTTPException(status_code=404, detail="Ruta desconocida")
    direction = next(candidate for candidate in route.directions if candidate.id == direction_id)
    if not any(stop.id == stop_id for stop in direction.stops):
        raise HTTPException(status_code=404, detail="Paradero desconocido en este recorrido")
    snapshot = source.current_snapshot()
    arrivals = []
    for vehicle in snapshot["vehicles"]:
        eta = vehicle["stop_etas"].get(stop_id)
        if vehicle["route_id"] == route_id and vehicle["direction_id"] == direction_id:
            if vehicle["state"] != "stale" and eta is not None:
                arrivals.append((eta, vehicle["id"]))
    return {
        "mode": MODE,
        "generated_at": snapshot["generated_at"],
        "route_id": route_id,
        "direction_id": direction_id,
        "stop_id": stop_id,
        "arrivals": [
            {"vehicle_id": vehicle_id, "eta_minutes": eta} for eta, vehicle_id in sorted(arrivals)
        ],
    }


@router.websocket("/ws/vehicles")
async def track_vehicles(
    websocket: WebSocket,
    source: Annotated[PositionSource, Depends(get_position_source)],
) -> None:
    """Difunde un corte cada dos segundos y libera tareas al desconectar."""
    origin = websocket.headers.get("origin")
    host = websocket.headers.get("host")
    if origin and origin not in {f"http://{host}", f"https://{host}"}:
        await websocket.close(code=1008, reason="Origen incompatible")
        return
    if _connection_slots.locked():
        await websocket.close(code=1013, reason="Capacidad del canal superada")
        return

    async with _connection_slots:
        await websocket.accept()
        async with create_task_group() as group:

            async def send_positions() -> None:
                try:
                    while True:
                        await websocket.send_json(source.current_snapshot())
                        await sleep(INTERVAL_MS / 1_000)
                except (WebSocketDisconnect, OSError):
                    group.cancel_scope.cancel()

            group.start_soon(send_positions)
            message = await websocket.receive()
            if message["type"] == "websocket.receive":
                # El canal es de solo lectura y nunca procesa mensajes del cliente.
                await websocket.close(code=1008, reason="Canal de solo lectura")
            group.cancel_scope.cancel()
