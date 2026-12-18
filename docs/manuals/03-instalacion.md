# Instalación y configuración

**Propósito** Preparar MOVICALDAS en Windows o Linux y verificar que el servicio inicia.  
**Para quién** Desarrolladores y evaluadores.

## Herramientas requeridas

Instala Python 3.12 o superior, Git y Visual Studio Code. Para PostgreSQL con PostGIS, instala Docker y el complemento Docker Compose. En VS Code abre la carpeta MOVICALDAS, usa **Python: Select Interpreter** para elegir `.venv` y habilita las extensiones Python, Pylance y Ruff. Los archivos de `.vscode` contienen preferencias de desarrollo.

## Windows con PowerShell

```powershell
git clone https://github.com/ccardonac/MOVICALDAS.git
Set-Location MOVICALDAS
py -3.12 -m venv .venv
Copy-Item .env.example .env
New-Item -ItemType Directory -Path data -Force
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m pip install -e .
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe -m uvicorn movicaldas.main:app --app-dir src
```

Se puede invocar directamente el ejecutable del entorno, incluso si la política de PowerShell restringe los scripts de activación. Si el iniciador `py` no está disponible, usa `python -m venv .venv` después de verificar que el intérprete sea 3.12 o superior.

## Linux

```bash
git clone https://github.com/ccardonac/MOVICALDAS.git
cd MOVICALDAS
python3.12 -m venv .venv
cp .env.example .env
mkdir -p data
.venv/bin/python -m pip install -r requirements-dev.txt
.venv/bin/python -m pip install -e .
.venv/bin/python -m alembic upgrade head
.venv/bin/python -m uvicorn movicaldas.main:app --app-dir src
```

En ambos sistemas, abre [la URL local](http://127.0.0.1:8000/) y prueba la vista **Mapa**. La [referencia Swagger local](http://127.0.0.1:8000/api/docs) permite probar las operaciones de lectura. Si el puerto está ocupado y ya tienes un servicio activo, cambia el argumento `--port` y mantén coherente `PUBLIC_ORIGIN`.

## Configuración y base de datos

| Variable | Uso |
| --- | --- |
| `MOVICALDAS_ENV` | Entorno de desarrollo, prueba o producción. |
| `PUBLIC_ORIGIN` | Esquema, host y puerto del sitio. La configuración de producción exige HTTPS. |
| `DATABASE_URL` | SQLite en el perfil local o PostgreSQL con el adaptador psycopg. |
| `SESSION_TTL_MINUTES` | Minutos de vigencia de una sesión. La plantilla puede definir un valor distinto del valor interno. |
| `EXPOSE_DOCS` | Controla si Swagger se expone en el servicio. |
| `PUBLIC_POSITIONS_ENABLED` | Publicación de posiciones operativas. Mantén desactivado en desarrollo común y en cualquier demostración. |
| `GPS_RETENTION_DAYS` | Ventana operativa de conservación de posiciones. |
| `SMTP_*` | Correo opcional para recuperar contraseña. Usa credenciales de prueba fuera del repositorio. |

Utiliza SQLite para iniciar con un almacén local. Para PostgreSQL/PostGIS, establece antes del primer arranque `POSTGRES_PASSWORD` en el archivo local `.env` con un valor aleatorio alfanumérico generado por tu gestor de contraseñas. Mantén este archivo fuera del repositorio, deja libre el puerto de la aplicación y ejecuta estos comandos desde la raíz.

```bash
docker compose up --build -d --wait
docker compose ps
docker compose logs --tail=100
```

Compose arranca los servicios `db` y `app`. Verifica que ambos aparezcan como saludables. Con `docker compose down` puedes detener los servicios y conservar el volumen de datos para el siguiente arranque.

Comprueba la versión del motor y PostGIS en la sesión de PostgreSQL con `SELECT version(), postgis_full_version();`. Consulta la [guía de base de datos](05-base-datos.md) antes de restaurar información o migrar un esquema de prueba existente.

## Crear datos de prueba y un administrador

Desde la raíz, con el entorno virtual activo y después de migrar la base, usa los comandos siguientes. El segundo solicita dos veces una contraseña de 12 a 128 caracteres mediante entrada oculta. Utiliza un correo ficticio distinto de los que ya existan.

```bash
python -m movicaldas.bootstrap seed
python -m movicaldas.bootstrap admin --email admin@example.org --name "Equipo de prueba"
```

Si usas Compose, antepón `docker compose exec app` a cada comando para actuar sobre el PostgreSQL del contenedor. La carga añade un operador, los dos sentidos de cada ruta y tres vehículos de ejemplo. Crea una cuenta de pasajero de prueba y usa la cuenta administradora para asignarle el rol de conductor y una empresa. Asocia después esa cuenta con una ruta y un vehículo activos de la misma empresa. Si cambias el rol, vuelve a iniciar sesión.

## Pruebas, documentación y datos de ejemplo

Ejecuta los comandos con el Python de `.venv` activo o mediante su ruta explícita.

```bash
python -m pytest --cov=movicaldas --cov-report=term-missing
python -m ruff check .
python -m mypy src
python -m mkdocs build --strict
python -m movicaldas.simulator.export web/data
```

Compila MkDocs antes de iniciar o reiniciar FastAPI si quieres servir los manuales en `/docs/`. Verifica [el estado local de la base](http://127.0.0.1:8000/api/health) y abre [la referencia de interfaces](../api/index.md) para probar una petición.

## Errores frecuentes

| Problema | Acción |
| --- | --- |
| `ModuleNotFoundError` | Selecciona el intérprete de `.venv`, reinstala dependencias e instala el paquete editable. |
| Permiso o ruta SQLite inválida | Comprueba que exista `data` y que el proceso pueda escribir en la carpeta. |
| Error de conexión PostgreSQL | Revisa estado del contenedor, credenciales, almacenamiento y host de `DATABASE_URL`. Dentro de Compose se usa el nombre del servicio. |
| Formularios que fallan por origen | Alinea `PUBLIC_ORIGIN` con la URL abierta, incluido puerto y esquema. |
| Recuperación con correo sin entregar | Verifica remitente, servidor, credenciales y STARTTLS desde una cuenta de prueba. |

## Referencias

- Python Software Foundation. (s. f.). [venv — Creation of virtual environments](https://docs.python.org/3/library/venv.html).
- Microsoft. (s. f.). [Python in Visual Studio Code](https://code.visualstudio.com/docs/languages/python).
- Docker. (s. f.). [Docker Compose](https://docs.docker.com/compose/).
