# Manual de arquitectura de software

**Propósito** Explicar los límites del sistema y justificar las decisiones de esta versión.  
**Para quién** Arquitectos, docentes y líderes técnicos.

## Contexto y calidad

MOVICALDAS reúne rutas, paraderos, posiciones, estimaciones y análisis en una interfaz de consulta. Esta beta debe ejecutarse en un equipo de desarrollo y ofrecer una demostración pública sin cuentas. La mantenibilidad se evalúa con cambios pequeños, contratos sustituibles, pruebas y rutas reproducibles. El modelo de privacidad parte de distinguir la posición opcional del pasajero, el recorrido autorizado del conductor y los datos sintéticos que se publican.

![Arquitectura y dependencias externas](../diagrams/01-arquitectura.svg)

## Arquitectura hexagonal y C4

En el contexto del sistema participan pasajeros, conductores, operadores y revisores. OpenStreetMap presta teselas y la recuperación de cuenta puede depender de SMTP en local. El contenedor de aplicación es el monolito Python y el cliente web se ejecuta en el navegador. Persistencia, publicación estática y generación de datos tienen responsabilidades propias.

En componentes, `AuthService` separa el caso de uso de identidad de los adaptadores de datos y hash. `PositionSource` desacopla consumidores de instantáneas del simulador. La capa de presentación valida la forma del dato y conoce HTTP. Las reglas de negocio y las pruebas pueden ejercitarse sin transportar una solicitud por la red. El punto de ensamblaje configura cada implementación.

![C4 de contenedores](../diagrams/03-c4-contenedores.svg)

## Comportamiento y estado

El estado de consulta del pasajero permanece en el cliente o en las preferencias de cuenta si hay sesión. La edición pública recorre archivos de simulación generados en un proceso reproducible. En la instalación local, FastAPI actualiza el cliente por WebSocket y el flujo de escritura confirma operaciones en la base de datos. La configuración de capturas, vencimientos y visibilidad impide tratar reportes antiguos como viajes vigentes.

![Flujo de datos y límites de privacidad](../diagrams/12-flujo-datos.svg)

## Compromisos de diseño

| Decisión | Ventaja | Límite |
| --- | --- | --- |
| Monolito modular | Un solo proceso y un solo ciclo de despliegue. | Compite por recursos y requiere límites claros para evitar acoplamiento. |
| Catálogo y reproducción pública | Una URL estable, sin autenticación ni operación de servidor. | La edición pública carece de escritura o sincronización entre equipos. |
| PostgreSQL/PostGIS y SQLite | Verificación de un entorno geoespacial y arranque local rápido. | Las restricciones y consultas específicas del motor requieren pruebas propias. |
| Identidad con sesiones opacas | Control explícito de caducidad y revocación. | Hace falta persistencia de sesiones y un diseño de seguridad del mismo origen. |
| Teselas externas | Instalación inicial simple y mapa reconocible. | Disponibilidad, límites y atribución dependen del proveedor. |

## Escalabilidad y deuda técnica

Antes de habilitar varias instancias del backend, mide el costo de calcular instantáneas para múltiples consumidores y la presión sobre la base. El límite de conexiones y las tasas requieren coordinación si el piloto se distribuye. Si conviene compartir cortes, publica una instantánea por intervalo en un servicio de difusión. Redis o un broker se justifican con mediciones y una estrategia de restablecimiento.

La beta debe validar GPS real, precisión del ETA, disponibilidad en campo, control multitenant por operador y un acuerdo de cartografía. Las migraciones y los respaldos requieren evidencia periódica. La accesibilidad del mapa depende también de su alternativa textual y de una auditoría manual de interacción.

## Documentos de diseño

- [Ocho decisiones arquitectónicas](../adr/index.md).
- [Doce diagramas editables Draw.io con exportación visual](../diagrams/index.md).
- [Reglas de aceptación y análisis académico](../requirements.md).

## Referencias

- Brown, S. (s. f.). [The C4 model](https://c4model.com/).
- Cockburn, A. (2005). [Hexagonal Architecture](https://alistair.cockburn.us/hexagonal-architecture).
- OpenStreetMap Foundation. (s. f.). [Tile Usage Policy](https://operations.osmfoundation.org/policies/tiles/).
