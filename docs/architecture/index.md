# Arquitectura de MOVICALDAS

El monolito modular en Python sirve la interfaz, expone REST y WebSocket, y separa los contratos de los detalles de persistencia e infraestructura.

![Arquitectura general de MOVICALDAS](../diagrams/01-arquitectura.svg)

## Límites y responsabilidades

| Componente | Responsabilidad | Contrato |
| --- | --- | --- |
| `domain` | Roles, estados, sentidos y errores de negocio. | Tipos Python. |
| `application` | Casos de uso de cuenta e interfaces de persistencia y credenciales. | `IdentityRepository` y `Credentials`. |
| `infrastructure` | SQLAlchemy, configuración, hash de credenciales, sesiones, límites y correo. | Adaptadores inyectados. |
| `presentation` y `web` | Validación de entradas, HTTP, vistas, mapas y componentes. | Pydantic, REST, WebSocket y JSON estático. |
| `simulator` | Catálogo sintético, trayectoria temporal, distancias y exportación. | `PositionSource.current_snapshot`. |
| `analytics` | Análisis descriptivo y evaluación experimental de ETA. | Indicadores y métricas reproducibles. |
| `shared` | Configuración y utilidades transversales. | Variables de entorno. |

## Modos de ejecución

En local, FastAPI compone las dependencias y entrega el catálogo y un archivo de simulación inicial. El WebSocket actualiza los vehículos. Las rutas de escritura requieren los controles de sesión, origen y rol aplicables. La aplicación persiste identidad, catálogo administrable, operación e incidentes en SQLite o PostgreSQL. Docker y CI pueden ejecutar PostgreSQL con PostGIS.

GitHub Pages distribuye los archivos estáticos generados por Python. El navegador usa una reproducción secuencial de instantáneas con los datos del escenario. Las coordenadas voluntarias del pasajero se usan en su dispositivo en ambos modos.

## Evolución

Un proveedor GPS autorizado implementaría el contrato de posición preservando el formato, origen y semántica de vigencia. Usar múltiples réplicas exige evaluar la coordinación de señales, solicitudes concurrentes, los límites de tasa compartidos y la recuperación de conexiones antes de dividir servicios.

- [Decisiones arquitectónicas](../adr/index.md)
- [Galería C4 y diagramas editables](../diagrams/index.md)
- [Manual de arquitectura](../manuals/04-arquitectura.md)
- [Referencia API](../api/index.md)
