# <img src="web/logo.svg" width="36" height="36" alt=""> MOVICALDAS

**How soon will the bus arrive, and when did it last report its position?** This software engineering project explores both questions using a simulated transit network in Caldas, Antioquia, Colombia.

[![CI](https://github.com/ccardonac/MOVICALDAS/actions/workflows/pages.yml/badge.svg?branch=main)](https://github.com/ccardonac/MOVICALDAS/actions/workflows/pages.yml)
![Beta](https://img.shields.io/badge/0.3.0-beta.1-e8721c)
![Python 3.12](https://img.shields.io/badge/Python-3.12-0b5cab)
![FastAPI](https://img.shields.io/badge/FastAPI-REST%20%2B%20WebSocket-087861)
![PostGIS](https://img.shields.io/badge/PostgreSQL-PostGIS-335a83)

**[Try the demo](https://ccardonac.github.io/MOVICALDAS/)** · [Architecture](https://ccardonac.github.io/MOVICALDAS/docs/architecture/) · [Documentation](https://ccardonac.github.io/MOVICALDAS/docs/) · [Executive report](https://ccardonac.github.io/MOVICALDAS/docs/informe/) · [Español](README.md)

[![Urban route, waiting stop and simulated vehicle positions in MOVICALDAS](docs/img/mapa.png)](https://ccardonac.github.io/MOVICALDAS/#mapa)

> **Academic beta using synthetic data.** Consult a local transit operator for actual routes, schedules and fares. The interface and manuals are in Spanish.

## Try the signal loss scenario

1. Open [Mapa](https://ccardonac.github.io/MOVICALDAS/#mapa). Choose the urban route, outbound direction (**Ida**) and **Hospital** stop. Compare the arrival estimate with the timestamp of the most recent report.
2. Open [Conductor](https://ccardonac.github.io/MOVICALDAS/#conductor), pick `U-101` and click **Iniciar recorrido**, then **Interrumpir señal**. Check [Empresa](https://ccardonac.github.io/MOVICALDAS/#empresa). The bus now appears as stale and drops out of the active fleet count. Restore its signal from **Conductor**.
3. Open [Análisis](https://ccardonac.github.io/MOVICALDAS/#analisis) to compare demand, frequency and delays. Select an hour or download the [synthetic dataset](web/data/synthetic-trips.csv).
4. [Validación](https://ccardonac.github.io/MOVICALDAS/#validacion) lets you save a usability questionnaire as a local JSON file.

[Mobile layout](docs/img/movil.png) · [Driver controls](docs/img/conductor.png) · [Analytics dashboard](docs/img/analisis.png)

## Runtime options

| GitHub Pages | Local FastAPI installation |
| --- | --- |
| No account needed. Browse three sample routes in both directions. Save favorites in the browser. | Try the same map plus passenger accounts, saved preferences, company access and an administrator dashboard. |
| A Python-generated replay loops over 60 snapshots at two-second intervals. | A WebSocket streams simulated positions for nine vehicles every two seconds. |
| Practice signal loss, inspect synthetic analytics and export feedback on the device. | Assign drivers, start trips, share an individual location with consent, review incidents and export administrative reports in CSV, Excel or PDF. |

Passenger location is optional. The nearest-stop calculation runs on the device. OpenStreetMap receives tile requests for the visible area. Account recovery requires a configured SMTP server. See [privacy](docs/legal/privacidad.md) and [security](SECURITY.md).

## Architecture and evaluation

![Modular monolith and adapters](docs/diagrams/01-arquitectura.svg)

[FastAPI](src/movicaldas/main.py) assembles a modular monolith. [Account services](src/movicaldas/application/accounts.py) define ports for storage and credentials. Adapters use SQLAlchemy and Argon2id. Pydantic validates HTTP input. The [Leaflet client](web/) works with both static assets and a connected API.

The [simulator](src/movicaldas/simulator/engine.py) interpolates positions along route segments, accounts for waiting and traffic, and excludes reports over 15 seconds old from stop estimates. The `PositionSource` protocol describes how an authorized data provider could replace the simulator.

A separate [scikit-learn experiment](src/movicaldas/analytics/metrics.py) predicts total trip duration. A random forest trained on 1,320 synthetic trips and evaluated on 528 later ones achieved a mean absolute error of 0.481 minutes. A baseline using the training average per route and direction scored 1.876 minutes. [These metrics](web/data/analytics.json) apply to the generated dataset only. Field evaluation remains pending.

[Requirements](docs/requirements.md) · [Architecture decisions](docs/adr/index.md) · [12 editable diagrams](docs/diagrams/index.md) · [REST and WebSocket reference](docs/api/index.md)

## Run locally with SQLite

Use Git and Python 3.12 in a fresh checkout. Keep any existing `.env` file and review the database URL before applying migrations.

<details>
<summary><strong>Windows · PowerShell</strong></summary>

```powershell
git clone https://github.com/ccardonac/MOVICALDAS.git
Set-Location MOVICALDAS
py -3.12 -m venv .venv
if (-not (Test-Path -LiteralPath .env)) { Copy-Item .env.example .env }
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt -e .
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe -m movicaldas.bootstrap seed
.\.venv\Scripts\python.exe -m mkdocs build --strict
.\.venv\Scripts\python.exe -m uvicorn movicaldas.main:app --host 127.0.0.1 --port 8000
```

</details>

<details open>
<summary><strong>Linux · Bash</strong></summary>

```bash
git clone https://github.com/ccardonac/MOVICALDAS.git
cd MOVICALDAS
python3.12 -m venv .venv
source .venv/bin/activate
test -e .env || cp .env.example .env
python -m pip install -r requirements-dev.txt -e .
python -m alembic upgrade head
python -m movicaldas.bootstrap seed
python -m mkdocs build --strict
python -m uvicorn movicaldas.main:app --host 127.0.0.1 --port 8000
```

</details>

Open [the app](http://127.0.0.1:8000/), [health check](http://127.0.0.1:8000/api/health), [Swagger UI](http://127.0.0.1:8000/api/docs) and [manuals](http://127.0.0.1:8000/docs/). In Visual Studio Code, select the `.venv` interpreter and use the **MOVICALDAS · FastAPI** launch configuration when port 8000 is free.

Run the following from another terminal with the virtual environment active. The administrator setup asks for a password interactively.

```bash
python -m movicaldas.bootstrap admin --email admin@example.org --name "Test administrator"
```

Register a fictional passenger, then use the administrator account to assign the driver role and an operator. Pair the driver with a vehicle and route from the same operator. Sign in again as the driver to try the trip workflow.

## Run with PostgreSQL and PostGIS

With Docker Compose installed, copy `.env.example` to `.env` if needed. Set `POSTGRES_PASSWORD` to a private random alphanumeric value before first use and free up port 8000.

```bash
docker compose up --build -d --wait
docker compose exec app python -m movicaldas.bootstrap seed
docker compose ps
```

Compose applies the database migrations. Prefix the administrator command with `docker compose exec app` to create an account in this environment. Run `docker compose down` to stop services and keep volumes. See [database and recovery](docs/manuals/05-base-datos.md).

## Quality checks

Run these commands from the repository root with the virtual environment active.

```bash
python -m ruff check src tests scripts
python -m mypy src
python -m pytest -q --cov=movicaldas --cov-report=term-missing --cov-fail-under=85
python -m playwright install chromium
python tests/e2e/browser.py --browser chromium
python tests/performance/load.py
python -m pip_audit -r requirements.txt
```

The 85% coverage threshold applies to the Python package. The load test uses temporary SQLite storage and an in-process ASGI transport. Check [the workflow](.github/workflows/pages.yml) and [individual runs](https://github.com/ccardonac/MOVICALDAS/actions) for the status of each revision. Rebuild the sample data in a separate folder with `python -m movicaldas.simulator.export tmp/demo`.

## Roadmap

- **Next beta** — Test passenger, driver and operator tasks. Check keyboard navigation, screen readers and color contrast against WCAG 2.2 AA goals.
- **One-route pilot** — Obtain permission from a transit operator, define data retention and access, validate route geometry and measure stop-level arrival errors.
- **Stable release** — Verify acceptance criteria, security and recovery procedures. Evaluate capacity and costs before adding municipalities.

[Manuals](https://ccardonac.github.io/MOVICALDAS/docs/manuals/) · [Manuals and diagrams ZIP](https://ccardonac.github.io/MOVICALDAS/manuales.zip) · [Source ZIP](https://github.com/ccardonac/MOVICALDAS/archive/refs/heads/main.zip) · [Changelog](CHANGELOG.md) · [Contributing](CONTRIBUTING.md)

**Camilo Cardona Calvo** · Software Engineering, Politécnico Grancolombiano · [Portfolio](https://ccardonac.github.io/portafolio-camilo-cardona/ingenieria-software/#movicaldas)

Map data © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright). [Leaflet](web/vendor/LICENSE) retains its own license. The author reserves the rights to the original MOVICALDAS code.
