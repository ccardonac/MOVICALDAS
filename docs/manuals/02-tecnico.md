# Manual técnico y de código fuente

**Propósito** Seguir una consulta desde el navegador hasta el módulo Python o el adaptador persistente.  
**Para quién** Desarrolladores y revisores técnicos.

## Estructura del código

| Ubicación | Función |
| --- | --- |
| `src/movicaldas/domain` | Tipos de transporte, roles, estados y violaciones de reglas. |
| `src/movicaldas/application/accounts.py` | Caso de acceso, contrato de repositorio y contrato de credenciales. |
| `src/movicaldas/infrastructure/database` | Motor, mapeo de tablas y adaptador de identidad. |
| `src/movicaldas/infrastructure/security` | Credenciales, límites y correo. |
| `src/movicaldas/presentation/api` | Validación de solicitudes, dependencias y endpoints de cuenta y operación. |
| `src/movicaldas/simulator` | Catálogo, motor temporal, REST, WebSocket y exportación. |
| `src/movicaldas/analytics` | Generación de histórico, análisis, características y evaluación. |
| `web` | Cliente interactivo y sus recursos estáticos. |
| `migrations`, `tests`, `docs` | Evolución del esquema, pruebas y documentación. |

## Del puerto al adaptador

El servicio `AuthService` depende de `IdentityRepository` y `Credentials`. El caso de uso puede verificar un correo y una contraseña sin conocer la cookie ni el motor SQL. El router valida los datos, crea o elimina la cookie apropiada y obtiene el adaptador para cada sesión de base de datos. Es una aplicación concreta de inversión de dependencias, Repository y Adapter.

El puerto `PositionSource` define la forma en que los consumidores piden una instantánea. `Simulator` cumple ese contrato. La función de dependencia del router resuelve el adaptador con el que se atiende cada consulta. Una implementación GPS futura debe conservar identificadores, vigencia, control de acceso y origen.

![Contratos de identidad y simulación](../diagrams/05-clases.svg)

## Recorrido de una consulta

1. La UI solicita el catálogo, que reúne rutas, sentidos, paraderos y coordenadas de ejemplo.
2. El archivo `simulation.json` permite dibujar el primer estado antes de abrir el canal WebSocket.
3. En local, `/ws/vehicles` envía instantáneas cada dos segundos. La UI mantiene la ruta elegida y aplica posición, antigüedad y ETA al nuevo corte.
4. En Pages, los archivos publicados contienen un conjunto de instantáneas. El temporizador del cliente recorre ese conjunto para presentar el mismo tipo de estado.
5. La API de transporte expone consultas de ruta y paradero, cercanía y ETA. Swagger publica los parámetros y formas de respuesta.

Si se cierra el WebSocket, el cliente vuelve a la reproducción estática e intenta conectarse tras 10 segundos. La demostración pública repite una secuencia de 60 cortes, generados a intervalos de dos segundos. Cada segundo de reproducción equivale a cuatro en el reloj del trayecto simulado.

![Secuencia de la actualización de vehículos](../diagrams/07-secuencia.svg)

## Cómo se calcula el movimiento

`catalog.py` describe `Route`, `Direction` y `Stop`. `distance_m` usa la fórmula de Haversine para calcular distancias punto a punto. El motor crea planes reproducibles por semilla con movimientos, esperas, diferencias de velocidad, retrasos e incidentes. `point_on_shape` interpola la posición a partir de los metros recorridos sobre la línea. La ETA suma el tiempo simulado pendiente hasta el paradero y se omite si cambió el sentido, el vehículo ya pasó o el reporte está vencido. Un reporte simulado vence al superar los 15 segundos sin señal.

## Cómo se evalúa el modelo

`generate_history` crea los registros sintéticos. `evaluate_model` reserva los 4 últimos días para evaluación y usa 10 días para entrenar un `RandomForestRegressor` de 64 árboles, tamaño mínimo de hoja 4 y semilla 20261216. Las siete variables son los índices de ruta y sentido, distancia en kilómetros, hora de salida, día de semana, intensidad del tráfico y cantidad de paraderos intermedios. Las observaciones están ordenadas por salida y el corte se fija al inicio del 11 de diciembre de 2026, hora de Bogotá. La duración observada se excluye de la entrada. El objetivo es la duración total, expresada en minutos. Compara el modelo con la media de entrenamiento por ruta y sentido.

| Muestra y resultado | Valor |
| --- | --- |
| Entrenamiento | 1.320 recorridos sintéticos |
| Evaluación cronológica | 528 recorridos sintéticos |
| MAE y RMSE | 0,481 min y 0,597 min |
| R² | 0,987 |
| MAE de la línea base | 1,876 min |

El resultado está disponible en `web/data/analytics.json`. Los números cuantifican el ajuste en escenarios generados y su interpretación exige confirmar el error con datos autorizados de rutas y jornadas reales.

El MAE representa el error absoluto medio y conserva la unidad original. El RMSE aumenta la penalización por errores grandes. R² compara el residuo cuadrático con la dispersión del objetivo. Una relación fuerte entre distancia y duración, construida en los datos de prueba, facilita el ajuste. Antes de transferir el método a otro municipio conviene separar por fechas y por rutas, controlar la información disponible a la salida y revisar errores por sentido y hora.

## Identidad y persistencia

`create_app` configura el motor de base de datos y los routers. Cada petición usa una sesión SQLAlchemy de alcance limitado. `Settings.from_env` normaliza las URL de PostgreSQL y valida el origen. En PostgreSQL, Alembic crea los índices geográficos. En SQLite el arranque de desarrollo puede inicializar las tablas. La [guía de base de datos](05-base-datos.md) detalla ambos perfiles.

Para seguir una petición, abre `presentation/api/accounts.py` y localiza `login`. Después de comprobar credenciales, el servicio establece el identificador de sesión y entrega el valor para `X-CSRF-Token`. `current_account` protege las mutaciones autenticadas. `admin_account` y `driver_account` comprueban el rol. `owned_trip` limita el reporte al conductor del recorrido.

## Errores, pruebas y extensión

Pydantic rechaza entradas fuera de esquema con HTTP 422. Una colisión por restricción SQL devuelve 409 y un fallo de almacenamiento devuelve 503. Consulta la [referencia de interfaces](../api/index.md) para ubicar los contratos de lectura y escritura. Los casos de uso devuelven errores de negocio que se traducen en estados HTTP claros. Evita registrar valores de contraseña, tokens o posiciones personales. Para agregar un operador GPS, define cómo manejar pérdida de señal, añade el adaptador detrás del puerto, agrega pruebas de regresión y valida la representación en la lista y el mapa. Para cambiar un esquema, incorpora una migración y ejecuta una prueba en cada motor.

## Referencias

- FastAPI. (s. f.). [WebSockets](https://fastapi.tiangolo.com/advanced/websockets/).
- Scikit-learn. (s. f.). [RandomForestRegressor](https://scikit-learn.org/stable/modules/generated/sklearn.ensemble.RandomForestRegressor.html).
- Equipo MOVICALDAS. (2026). [Repositorio y código fuente](https://github.com/ccardonac/MOVICALDAS).
