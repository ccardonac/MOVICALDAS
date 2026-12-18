# Operación, respaldo y recuperación

GitHub Pages contiene la demostración estática. Estos procedimientos se aplican a una instalación con base de datos propia. El programador opcional se instala solo al incluir el archivo adicional en Compose.

## Respaldo automático de PostgreSQL en Docker

1. En la raíz de MOVICALDAS define una contraseña aleatoria alfanumérica en el campo `POSTGRES_PASSWORD` del archivo local `.env`. El archivo de ejemplo no contiene credenciales.
2. Valida la configuración sin imprimir las variables resueltas y arranca los tres servicios.

```bash
docker compose -f docker-compose.yml -f deployment/backup.compose.yml config --quiet
docker compose -f docker-compose.yml -f deployment/backup.compose.yml up --build -d
docker compose -f docker-compose.yml -f deployment/backup.compose.yml ps
docker compose -f docker-compose.yml -f deployment/backup.compose.yml logs --tail=20 backup
```

El proceso de respaldo espera a que la aplicación responda a la verificación de salud. Genera una copia al arrancar y, tras cada éxito, espera 24 horas. Si falla, deja un aviso y reintenta a los 15 minutos. El indicador de salud busca una pareja de archivo y manifiesto de menos de 25 horas. El registro de un archivo nuevo acredita la generación de la copia. Solo la prueba de recuperación comprueba que es utilizable.

El nombre incluye la fecha UTC y cada archivo `.dump` cuenta con un manifiesto `.dump.json` que incluye una suma SHA-256. El directorio `/app/backups` corresponde al volumen `backups` de Compose, compartido con el servicio de aplicación. Restringe el acceso a Docker. Una caída del disco anfitrión también afectaría al volumen. Conserva una segunda copia cifrada y con acceso restringido en almacenamiento independiente. El programador deja intactas las copias anteriores. Antes de un piloto configura la expiración según la [política de conservación](../docs/legal/conservacion.md), vigila el espacio disponible y prueba la restauración periódicamente.

## Ejecución directa en Windows o Linux

Usa el entorno virtual del [manual de instalación](../docs/manuals/03-instalacion.md) con la aplicación instalada. El proceso lee `DATABASE_URL` del entorno. Para SQLite selecciona la base de origen, por ejemplo `sqlite:///./data/movicaldas.db`. Para PostgreSQL instala los clientes `pg_dump`, `pg_restore` y `psql` compatibles con la versión del servidor y configura la conexión mediante un almacén de secretos de la instalación. No escribas las credenciales en comandos o registros.

```bash
python -m movicaldas.infrastructure.database.backup backup --directory ../respaldos-privados
```

El directorio requiere permisos privados y soporte de enlaces físicos para publicar archivos de forma atómica. En SQLite la copia se realiza mediante la API de respaldo del motor y se validan integridad y claves foráneas. Los archivos generados se reconocen por los sufijos `.sqlite3` y `.sqlite3.json`. En PostgreSQL el comando genera un archivo en formato personalizado y lo comprueba mediante `pg_restore`.

## Simulacro de recuperación

1. Parte de un par de archivos de procedencia verificada. SHA-256 ayuda a detectar alteraciones accidentales. Si también se sustituye el manifiesto, la suma por sí sola no garantiza autenticidad.
2. En un proceso independiente define `DATABASE_URL` con un archivo SQLite que aún no exista o una base de PostgreSQL vacía terminada en `_restore` o `_recovery`. Confirma que la instalación tenga PostGIS disponible y permisos para crear la extensión. Mantén el origen de escritura aislado del destino de ensayo.
3. Sustituye la ruta de ejemplo por la del archivo de datos, con el manifiesto en la misma carpeta.

```bash
python -m movicaldas.infrastructure.database.backup restore --archive ../respaldos-privados/copia.sqlite3
python -m alembic current
```

4. Compara la revisión de Alembic, el número de rutas y paraderos y los permisos de una cuenta de prueba. Revisa que se apliquen las supresiones y los plazos vigentes antes de cualquier puesta en servicio. Registra el tiempo de recuperación, el resultado y la antigüedad de la copia. Si algo falla, conserva el origen y repite en otro destino vacío.

## Evidencia y reproducción

- [Calidad local](quality-local.json) recoge los casos de pytest y la cobertura de sentencias de `src/movicaldas`. Se extrajeron las métricas de JUnit y coverage.py omitiendo datos del equipo. El resultado excluye las pruebas de navegador, las migraciones y la ejecución en PostgreSQL. Hay una advertencia de obsolescencia de Starlette por el adaptador HTTP de TestClient. La recuperación de contraseña usa un doble SMTP local.
- [Medición de carga](performance-local.json) usa SQLite temporal y ASGITransport en el mismo proceso, cuatro calentamientos excluidos y seis solicitudes concurrentes. La latencia de la red, GitHub Pages y el rendimiento del proveedor de mapas quedan fuera de este ensayo.
- [Pruebas de recuperación](../tests/integration/test_recovery.py) comprueban migraciones ascendentes y descendentes, integridad del respaldo SQLite, detección de alteraciones y rechazo de sobrescrituras. Los casos locales de la interfaz PostgreSQL usan dobles. [El script de CI](../scripts/check_postgis.py) requiere una base PostgreSQL efímera local terminada en `_ci`, recién migrada, y crea otra base para comparar los datos y los índices geográficos tras la restauración. Consulta el resultado remoto en [Actions](https://github.com/ccardonac/MOVICALDAS/actions).

Desde la raíz, con el entorno de desarrollo instalado, se pueden repetir las mediciones con los comandos siguientes. Los archivos de evidencia sin depurar pueden incluir datos del equipo y deben quedar en una carpeta privada.

```bash
python -m ruff check src tests scripts
python -m mypy src scripts/check_postgis.py
python -m pytest -q --cov=movicaldas --cov-report=term-missing --cov-fail-under=85
python tests/performance/load.py
```
