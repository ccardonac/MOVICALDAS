# Referencia de interfaces

En la instancia local, el esquema OpenAPI se genera en `/openapi.json` y Swagger UI abre en `/api/docs`. Para ReDoc usa `/api/redoc`. Estas rutas de documentación de la API requieren `EXPOSE_DOCS=true`. Consulta `/api/health` para verificar el acceso a la base y `/api/v1/status` para comprobar el modo de ejecución y la disponibilidad de recuperación por correo. En GitHub Pages, `docs/` corresponde a esta documentación y los datos de demostración se leen de `data/`.

| Método | Ruta | Uso |
| --- | --- | --- |
| GET | `/api/v1/transport/catalog` | Rutas, sentidos y paraderos sintéticos. |
| GET | `/api/v1/transport/snapshot` | Hora de observación, flota, tráfico e incidentes. |
| GET | `/api/v1/transport/nearby` | Paraderos próximos ordenados por distancia. |
| GET | `/api/v1/transport/eta` | Llegadas elegibles según ruta, sentido y paradero. |
| WebSocket | `/ws/vehicles` | Instantáneas posteriores, aproximadamente cada dos segundos. |
| GET | `/api/v1/analytics/summary` y `/model` | Agregados y evaluación reproducible del modelo. |
| POST | `/api/v1/auth/register`, `/login` y `/logout` | Alta, inicio y cierre de sesión. |
| GET | `/api/v1/auth/session` | Cuenta y datos de la sesión actual. |
| POST | `/api/v1/auth/password/forgot` y `/reset` | Recuperación de acceso, con correo configurado para entregar el vínculo. |
| GET, PATCH, DELETE | `/api/v1/users/me` | Lectura, actualización y baja de cuenta. |
| GET | `/api/v1/users/me/favorites` | Lista de identificadores favoritos. |
| PUT, DELETE | `/api/v1/users/me/favorites/{route_id}` | Guardar o retirar un favorito. |
| GET | `/api/v1/operations/catalog` | Catálogo administrado con filtros `origin` y `destination`. |
| GET | `/api/v1/operations/notices` | Avisos revisados. |
| GET | `/api/v1/operations/vehicles` | Posiciones operativas vigentes, solo si están habilitadas para publicación. |
| GET | `/api/v1/operations/operator` | Posiciones restringidas al operador activo del usuario. |

```bash
curl -fsS http://127.0.0.1:8000/api/v1/transport/catalog
curl -fsS http://127.0.0.1:8000/api/v1/transport/snapshot
```

Para consultar cercanía desde una integración usa `lat`, `lon` y `limit` entre 1 y 15. Emplea datos ficticios. La consulta de llegada toma `route_id`, `stop_id` y `direction_id`, que puede ser `outbound` o `inbound`. Obtén los identificadores del catálogo. Un arreglo `arrivals` vacío indica que la simulación carece de una unidad elegible en ese momento.

## Recorridos autorizados

El prefijo es `/api/v1/driver` y requiere una cuenta con rol `driver`. Un vehículo y una ruta deben estar asignados a la cuenta en la misma empresa.

| Método | Sufijo | Entrada o respuesta |
| --- | --- | --- |
| GET | `/assignments` y `/trips/active` | Asignaciones y trayecto en curso. |
| POST | `/trips` | `route_id` y `vehicle_id`. Usa el ID devuelto al modificar el trayecto. |
| POST | `/trips/{id}/position` | `latitude`, `longitude`, `consent` afirmativo y `speed_kmh` opcional. |
| DELETE | `/trips/{id}/position` | Revocar el envío durante el trayecto. |
| PATCH | `/trips/{id}/status` | `status` con un estado de servicio válido. |
| POST | `/incidents` | `trip_id`, `kind` y `description`. |
| POST | `/trips/{id}/finish` | Finalizar y cerrar la transmisión. |

## Catálogo y permisos

Las operaciones bajo `/api/v1/admin` requieren una cuenta `admin`. Usa `GET /dashboard`, `GET /audit` y `GET /reports/{output_format}` para consultar indicadores, eventos y reportes en `csv`, `xlsx` o `pdf`. Las listas paginadas aceptan `limit` de 1 a 250 y `offset` de 0 a 100000.

| Recurso | Campos del contrato para escritura |
| --- | --- |
| `operators` | `name`, `website`, `active` |
| `routes` | `operator_id`, `name`, `kind`, `origin`, `destination`, `direction`, `active`, `synthetic` |
| `stops` | `route_id`, `name`, `sequence`, `latitude`, `longitude` |
| `schedules` | `route_id`, `day_group`, `first_departure`, `last_departure`, `headway_minutes` |
| `fares` | `route_id`, `label`, `price_cop` |
| `vehicles` | `operator_id`, `code`, `active` |
| `assignments` | `driver_id`, `vehicle_id`, `route_id`, `active` |

Usa GET o POST en `/{resource}` para listar o crear y GET, PATCH o DELETE en `/{resource}/{id}` para consultar, editar o retirar un registro. Los recursos `users` e `incidents` admiten consulta y actualización específica mediante PATCH. Un cambio de rol o estado del usuario revoca sus sesiones. Un aviso público exige estado revisado y texto apropiado. Los esquemas concretos, sus campos opcionales y restricciones se encuentran en [schemas.py](https://github.com/ccardonac/MOVICALDAS/blob/main/src/movicaldas/presentation/api/schemas.py).

## Clientes autenticados

Consulta OpenAPI antes de construir cuerpos JSON de escritura. El navegador utiliza cookies del mismo origen. Cuando corresponde, las mutaciones requieren el token CSRF de la sesión. Las respuestas 401 o 403 indican sesión inválida, permiso insuficiente o validación de origen. Una respuesta 422 indica una entrada fuera del esquema y 429 indica que se alcanzó un límite de solicitudes.

El WebSocket entrega cortes completos con hora y vigencia. Los eventos del canal público corresponden al simulador. Las coordenadas enviadas por un conductor siguen el flujo autenticado asociado al trayecto y la autorización registrada.
