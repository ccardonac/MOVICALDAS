"""Ejecuta una carga acotada sobre el propio servidor ASGI sin tráfico de red."""

import asyncio
import json
from collections import Counter
from datetime import UTC, datetime
from math import ceil
from pathlib import Path
from platform import python_version
from statistics import median
from tempfile import TemporaryDirectory
from time import perf_counter

import httpx
from sqlalchemy.orm import Session

from movicaldas.bootstrap import seed_catalog
from movicaldas.main import create_app
from movicaldas.shared.config import Settings

PATHS = (
    "/api/v1/transport/catalog",
    "/api/v1/transport/snapshot",
    "/api/v1/operations/catalog",
    "/api/health",
)
REQUESTS = 120
CONCURRENCY = 6


async def run(database: Path) -> dict[str, object]:
    """Mide latencias de lectura en memoria de proceso y SQLite temporal."""
    app = create_app(Settings(database_url=f"sqlite:///{database.as_posix()}", environment="test"))
    semaphore = asyncio.Semaphore(CONCURRENCY)
    async with app.router.lifespan_context(app):
        with Session(app.state.engine) as db:
            seed_catalog(db)
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app), base_url="http://testserver"
        ) as client:

            async def measure(path: str) -> tuple[int, float]:
                async with semaphore:
                    start = perf_counter()
                    response = await client.get(path)
                    return response.status_code, (perf_counter() - start) * 1_000

            for path in PATHS:
                assert (await measure(path))[0] == 200
            start = perf_counter()
            samples = await asyncio.gather(
                *(measure(PATHS[i % len(PATHS)]) for i in range(REQUESTS))
            )
            elapsed = perf_counter() - start

    latencies = sorted(delay for _, delay in samples)
    return {
        "generated_at": datetime.now(UTC).isoformat(),
        "python": python_version(),
        "method": "ASGITransport, SQLite, synthetic, local, 4 warmups excluded",
        "paths": PATHS,
        "concurrency": CONCURRENCY,
        "requests": REQUESTS,
        "statuses": dict(Counter(code for code, _ in samples)),
        "p50_ms": round(median(latencies), 2),
        "p95_ms": round(latencies[ceil(REQUESTS * 0.95) - 1], 2),
        "maximum_ms": round(latencies[-1], 2),
        "requests_per_second": round(REQUESTS / elapsed, 2),
    }


if __name__ == "__main__":
    with TemporaryDirectory() as directory:
        result = asyncio.run(run(Path(directory) / "test.db"))
    print(json.dumps(result, indent=2))
    if result["statuses"] != {200: REQUESTS}:
        raise SystemExit(1)
