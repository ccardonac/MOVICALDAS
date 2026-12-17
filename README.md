# <img src="web/logo.svg" width="36" height="36" alt=""> MOVICALDAS

**¿Cuánto falta para que llegue el bus y qué tan reciente es su última señal?** MOVICALDAS permite explorar esa pregunta en Caldas, Antioquia, con un mapa, paraderos y una flota simulada. El proyecto reúne desarrollo web, servicios en Python, datos geográficos y aprendizaje automático.

[![CI](https://github.com/ccardonac/MOVICALDAS/actions/workflows/pages.yml/badge.svg?branch=main)](https://github.com/ccardonac/MOVICALDAS/actions/workflows/pages.yml)
![Beta](https://img.shields.io/badge/0.3.0-beta.1-e8721c)
![Python 3.12](https://img.shields.io/badge/Python-3.12-0b5cab)
![FastAPI](https://img.shields.io/badge/FastAPI-REST%20%2B%20WebSocket-087861)
![PostGIS](https://img.shields.io/badge/PostgreSQL-PostGIS-335a83)

**[Probar aplicación](https://ccardonac.github.io/MOVICALDAS/)** · [Arquitectura](https://ccardonac.github.io/MOVICALDAS/docs/architecture/) · [Documentación](https://ccardonac.github.io/MOVICALDAS/docs/) · [Informe ejecutivo](https://ccardonac.github.io/MOVICALDAS/docs/informe/) · [English](README.en.md)

[![Mapa de la ruta urbana con llegada estimada, paraderos y dos buses simulados](docs/img/mapa.png)](https://ccardonac.github.io/MOVICALDAS/#mapa)

> **Beta académica con datos sintéticos.** Las rutas y los tiempos son ilustrativos. Para un viaje real, confirma el servicio, los horarios y las tarifas con el transportador.

## Una prueba en dos minutos

1. En **[Mapa](https://ccardonac.github.io/MOVICALDAS/#mapa)** elige la ruta urbana, el sentido **Ida** y el paradero **Hospital**. Compara la hora del último reporte con la llegada estimada. Prueba **Regreso** para ver cómo cambian los paraderos y los buses elegibles.
2. En **[Conductor](https://ccardonac.github.io/MOVICALDAS/#conductor)** selecciona `U-101`, inicia un recorrido e interrumpe la señal. En **[Empresa](https://ccardonac.github.io/MOVICALDAS/#empresa)** comprueba que la unidad aparezca vencida y salga del conteo activo. Regresa al panel del conductor para restablecer la señal.
3. En **[Análisis](https://ccardonac.github.io/MOVICALDAS/#analisis)** alterna entre demanda, viajes y retraso. Elige una hora para ver su valor o descarga el [histórico sintético en CSV](web/data/synthetic-trips.csv).
4. En **[Validación](https://ccardonac.github.io/MOVICALDAS/#validacion)** puedes descargar tus respuestas en JSON. El archivo queda en tu dispositivo.

[Vista móvil](docs/img/movil.png) · [Práctica del conductor](docs/img/conductor.png) · [Panel de análisis](docs/img/analisis.png)

## Dos formas de probarlo

| Función | GitHub Pages | FastAPI local |
| --- | --- | --- |
| Consulta sin registro | Tres rutas de ejemplo, ida y regreso, búsqueda, favoritos locales y mapa | Misma consulta y catálogo administrable adicional |
| Nueve vehículos simulados | Reproducción en bucle de 60 escenas, una cada dos segundos | Instantáneas por WebSocket cada dos segundos |
| Cuentas y permisos | Acceso público sin cuentas | Registro, perfil, favoritos persistentes y roles de pasajero, conductor, empresa y administrador |
| Operación | Práctica de pérdida de señal en la pestaña | Asignaciones, trayectos, envío puntual de posición con consentimiento, novedades y revisión |
| Reportes | Analítica sintética y exportación de la prueba de uso | También indicadores administrativos en CSV, Excel y PDF |

La ubicación opcional del pasajero se procesa en el dispositivo. El mapa base de OpenStreetMap requiere conexión y recibe solicitudes de la zona visible. La recuperación de contraseñas en la instalación local requiere un servidor SMTP configurado. Consulta [privacidad](docs/legal/privacidad.md) y [seguridad](SECURITY.md).

## Cómo funciona

![Monolito modular de MOVICALDAS y sus adaptadores](docs/diagrams/01-arquitectura.svg)

El [punto de entrada](src/movicaldas/main.py) compone un monolito modular. Los [casos de uso de cuentas](src/movicaldas/application/accounts.py) definen puertos para persistencia y credenciales. Los adaptadores de infraestructura usan SQLAlchemy y Argon2id. [FastAPI y Pydantic](src/movicaldas/presentation/api/) gestionan los contratos HTTP. El [cliente web](web/) usa HTML, CSS, JavaScript y Leaflet para que la misma interfaz funcione en Pages y en la instalación conectada.

- **Llegada al paradero.** El [simulador](src/movicaldas/simulator/engine.py) interpola posiciones, incorpora tiempos de espera y tráfico, y excluye reportes de más de 15 segundos del cálculo. `PositionSource` define el contrato para integrar otra fuente autorizada.
- **Duración total del viaje.** El [experimento con scikit-learn](src/movicaldas/analytics/metrics.py) usa 1.320 viajes para entrenar un bosque aleatorio y 528 para evaluarlo en los cuatro días siguientes. El error absoluto medio es de 0,481 minutos frente a 1,876 para la media por ruta y sentido. Los [resultados](web/data/analytics.json) describen datos sintéticos. La precisión en campo queda por evaluar y el mapa calcula sus llegadas por separado.

[Requisitos e historias de usuario](docs/requirements.md) · [Decisiones técnicas](docs/adr/index.md) · [12 diagramas editables](docs/diagrams/index.md) · [Referencia REST y WebSocket](docs/api/index.md)

## Ejecución local con SQLite

Usa Git y Python 3.12 en una copia nueva. Los comandos preparan un entorno virtual, migran la base local, cargan datos de ejemplo y compilan la documentación. Si ya existe un archivo `.env`, conserva su contenido y revisa los valores antes de migrar.

<details open>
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

<details>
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

Abre [la aplicación](http://127.0.0.1:8000/), [el estado de la base](http://127.0.0.1:8000/api/health), [Swagger](http://127.0.0.1:8000/api/docs) y [los manuales locales](http://127.0.0.1:8000/docs/). En Visual Studio Code selecciona el intérprete de `.venv` y usa **MOVICALDAS · FastAPI** con F5 cuando el puerto esté libre.

Para probar la administración, desde otra terminal en la raíz usa el Python de `.venv`. El asistente solicita una contraseña de prueba por entrada oculta.

```bash
python -m movicaldas.bootstrap admin --email admin@example.org --name "Administración de prueba"
```

Registra un pasajero ficticio, entra como administrador y cambia el rol del pasajero a conductor. Asigna la misma empresa al conductor, al vehículo y a la ruta. Vuelve a iniciar sesión con la cuenta de conductor para probar el recorrido. La [guía de instalación](docs/manuals/03-instalacion.md) detalla la configuración.

## Ejecución con PostgreSQL y PostGIS

En una copia con Docker Compose, crea `.env` a partir de `.env.example` y define `POSTGRES_PASSWORD` con un valor aleatorio alfanumérico privado. Deja libre el puerto 8000. Compose inicia la base, espera a que esté disponible y aplica las migraciones.

```bash
docker compose up --build -d --wait
docker compose exec app python -m movicaldas.bootstrap seed
docker compose ps
```

La aplicación escucha en [127.0.0.1:8000](http://127.0.0.1:8000/). Para crear el administrador en esta variante antepón `docker compose exec app` al comando de creación. Usa `docker compose down` para detener los servicios y conservar los volúmenes. Consulta [respaldo y recuperación](docs/manuals/05-base-datos.md).

## Pruebas y publicación

Desde la raíz, con el entorno virtual activo, puedes ejecutar los controles principales.

```bash
python -m ruff check src tests scripts
python -m mypy src
python -m pytest -q --cov=movicaldas --cov-report=term-missing --cov-fail-under=85
python -m playwright install chromium
python tests/e2e/browser.py --browser chromium
python tests/performance/load.py
python -m pip_audit -r requirements.txt
```

El objetivo de cobertura del 85 % se aplica al paquete Python `movicaldas`. La [prueba de carga](tests/performance/load.py) utiliza SQLite temporal y un transporte ASGI en el mismo proceso. [GitHub Actions](.github/workflows/pages.yml) define los controles de calidad y la publicación de la demostración y los manuales. Consulta [las ejecuciones](https://github.com/ccardonac/MOVICALDAS/actions) para comprobar el estado de cada cambio.

Para regenerar la demostración en otra carpeta usa `python -m movicaldas.simulator.export tmp/demo`. Compara el catálogo, los eventos y las métricas con [web/data](web/data/) antes de actualizar los archivos públicos.

## Entregables y próximos pasos

[Ocho manuales](https://ccardonac.github.io/MOVICALDAS/docs/manuals/) · [Descargar manuales y figuras en ZIP](https://ccardonac.github.io/MOVICALDAS/manuales.zip) · [Código fuente en ZIP](https://github.com/ccardonac/MOVICALDAS/archive/refs/heads/main.zip) · [Historial](CHANGELOG.md) · [Contribuir](CONTRIBUTING.md)

| Etapa propuesta | Condición para avanzar |
| --- | --- |
| Siguiente beta | Evaluar tareas con pasajeros, conductores y operadores. Revisar teclado, contraste y lector de pantalla con WCAG 2.2 AA como objetivo. |
| Piloto en una ruta | Acordar con un operador la fuente de datos, la autorización, la retención y la visibilidad. Validar geometría, puntualidad de reportes y error por paradero. |
| Versión estable y expansión | Acreditar los criterios de aceptación, la recuperación y la seguridad. Evaluar capacidad y costos antes de añadir municipios. |

**Camilo Cardona Calvo** · Ingeniería de Software, Politécnico Grancolombiano · [Portafolio profesional](https://ccardonac.github.io/portafolio-camilo-cardona/ingenieria-software/#movicaldas)

Cartografía © [colaboradores de OpenStreetMap](https://www.openstreetmap.org/copyright). [Leaflet](web/vendor/LICENSE) conserva su licencia propia. El autor se reserva los derechos sobre el código original de MOVICALDAS.
