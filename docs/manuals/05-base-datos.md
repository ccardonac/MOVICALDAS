# Manual de base de datos

**Propósito** Comprender el esquema relacional, aplicar migraciones y verificar la restauración del entorno.  
**Para quién** Responsables técnicos, DBA y desarrolladores.

## Modelo conceptual y lógico

Un operador organiza rutas y vehículos. Una ruta tiene paraderos, horarios y tarifas con entidades separadas. Una asignación vincula un conductor, un vehículo y una ruta. Un trayecto registra el comienzo, fin y consentimiento GPS. Cada posición e incidente se asocia al trayecto que los produjo. El usuario puede conservar favoritos con una clave compuesta. La sesión y la recuperación se administran de forma independiente del perfil.

![Modelo entidad-relación](../diagrams/09-entidad-relacion.svg)

El catálogo relacional es administrable. El catálogo sintético del simulador tiene sus propias geometrías en Python y puede exportarse a JSON. Los identificadores de favoritos admiten rutas de demostración, por lo que su columna `route_id` es una referencia lógica y `user_id` tiene clave foránea.

La sigla PK identifica la clave primaria, FK una referencia a otra tabla y UQ una restricción de unicidad. Por ejemplo, dos paraderos de rutas distintas pueden ocupar el primer lugar. En una misma ruta, la pareja de ruta y orden no se puede repetir.

## Diccionario físico de tablas

| Tabla | Clave y relaciones | Datos principales |
| --- | --- | --- |
| `operators` | PK `id`, UQ `name`. | Nombre, web, estado. |
| `users` | PK `id`, UQ `email`, FK opcional `operator_id`. | Nombre, hash, rol, tema, activo, versión y fecha de consentimiento. |
| `auth_sessions`, `password_resets` | PK `digest`, FK `user_id`. | Digest y hora de expiración. |
| `favorites` | PK compuesta `user_id, route_id`. | Ruta guardada y fecha de creación. |
| `routes` | PK `id`, FK `operator_id`. | Tipo, nombre, origen, destino, sentido, estado y origen sintético. |
| `stops` | PK `id`, FK `route_id`, UQ `route_id, sequence`. | Nombre, orden y coordenadas en grados. |
| `schedules` | PK `id`, FK `route_id`. | Grupo de días, primera y última salida, intervalo en minutos. |
| `fares` | PK `id`, FK `route_id`. | Etiqueta y precio en COP mayor o igual que cero. |
| `vehicles` | PK `id`, FK `operator_id`, UQ `code`. | Código de flota y estado. |
| `assignments` | PK `id`, FK `driver_id, vehicle_id, route_id`, combinación UQ. | Asignación activa y pertenencia. |
| `trips` | PK `id`, FK `driver_id, vehicle_id, route_id`. | Estado, tiempos de inicio y fin, y prueba de consentimiento GPS. |
| `positions` | PK `id`, FK `trip_id`. | Coordenadas, velocidad opcional en km/h y fecha de captura. |
| `incidents` | PK `id`, FK `trip_id`. | Tipo, descripción, aviso público, estado y fecha. |
| `audit_events` | PK `id`, FK opcional `actor_id`. | Acción, recurso y fecha. |

La normalización separa identidad, catálogo y telemetría y evita duplicar información de ruta para cada vehículo. La validación de coordenadas protege el rango físico. Los índices únicos parciales sobre conductor y vehículo de un trayecto activo impiden abrir dos recorridos en paralelo para dichos recursos. `ix_positions_trip_recorded_at` acelera la consulta por trayecto y hora.

## Consultas y migraciones

```sql
SELECT trip_id, latitude, longitude, recorded_at
FROM positions
WHERE trip_id = :trip_id
ORDER BY recorded_at DESC
LIMIT 1;
```

Desde la revisión 0002, PostgreSQL/PostGIS incorpora `geo_point` en `stops` y `positions` como geografía de tipo punto con SRID 4326. La columna se calcula a partir de longitud y latitud. La consulta siguiente puede utilizar el índice GiST. Su radio se expresa en metros.

```sql
SELECT name
FROM stops
WHERE ST_DWithin(
  geo_point,
  ST_SetSRID(ST_MakePoint(-75.635, 6.091), 4326)::geography,
  500
);
```

Aplica `python -m alembic upgrade head` después de revisar los cambios y ejecuta `python -m alembic current` para verificar el estado. Ante un cambio de modelo, escribe una revisión explícita, prueba el recorrido ascendente y documenta el retroceso o migración correctiva. Valida que `postgis_full_version()` funcione en el perfil PostgreSQL.

## Respaldo y recuperación

Establece `DATABASE_URL` en el proceso para identificar la base de origen. Conserva los respaldos fuera del repositorio, en un directorio con acceso restringido y almacenamiento cifrado. Ejecuta desde el entorno virtual de la aplicación.

```bash
python -m movicaldas.infrastructure.database.backup backup --directory /ruta/privada
```

Elige un destino diferente y configura `DATABASE_URL` para ese destino. Usa un archivo SQLite nuevo o una base PostgreSQL vacía cuyo nombre termine en `_restore`. Sustituye la ruta del ejemplo por el archivo generado y conserva junto a él su manifiesto JSON.

```bash
python -m movicaldas.infrastructure.database.backup restore --archive /ruta/privada/copia
```

En PostgreSQL, verifica que el cliente incluya `pg_dump` y `pg_restore` compatibles con el servidor. Valida extensión, revisión de migraciones, recuentos de tablas clave e inicio de sesión de prueba. Registra el tiempo, el resultado y la suma de verificación.

La variante SQLite utiliza una copia a través de la API de respaldo del motor. Comprueba `PRAGMA integrity_check` sobre la copia. Mantén los respaldos con nombres por fecha y confirma la lectura antes de eliminar una copia anterior. Aplica nuevamente las supresiones registradas si restauras datos que ya debieron eliminarse.

## Referencias

- PostgreSQL Global Development Group. (s. f.). [pg_dump](https://www.postgresql.org/docs/current/app-pgdump.html) y [pg_restore](https://www.postgresql.org/docs/current/app-pgrestore.html).
- PostGIS Project. (s. f.). [ST_DWithin](https://postgis.net/docs/ST_DWithin.html).
- SQLAlchemy Authors. (s. f.). [Alembic tutorial](https://alembic.sqlalchemy.org/en/latest/tutorial.html).
