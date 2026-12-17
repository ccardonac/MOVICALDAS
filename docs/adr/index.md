# Decisiones arquitectónicas

**Versión** 0.3.0-beta.1. Decisiones adoptadas para la beta.

## ADR-001 · Monolito modular con puertos

El proyecto exige un despliegue reproducible desde un solo repositorio. FastAPI ensambla la aplicación y los módulos de negocio definen contratos de identidad y telemetría. Esto permite sustituir adaptadores en pruebas. Una arquitectura distribuida exige autenticación, trazas y coordinación entre servicios. Se considerará la extracción de módulos si aparece una carga, un equipo o un ciclo de despliegue independiente.

## ADR-002 · Leaflet y cliente web nativo

Leaflet manipula teselas, rutas y marcadores. La interfaz controla composición y accesibilidad mediante HTML, CSS y JavaScript. Python ejecuta la lógica de aplicación y el generador. NiceGUI requiere un servidor para su modo interactivo habitual. El cliente elegido puede servirse también con GitHub Pages y un catálogo pregenerado.

## ADR-003 · Demostración pública y laboratorio conectado

GitHub Pages aloja la edición de lectura y distribuye instantáneas sintéticas. FastAPI ejecuta cuentas, gestión y WebSocket en una instancia local. Alojar todo dinámicamente aumenta la superficie pública de administración y los requisitos de operación. La beta conserva los flujos operativos en un entorno controlado.

## ADR-004 · Dos motores y migraciones explícitas

SQLite simplifica el arranque local. PostgreSQL con PostGIS permite evaluar concurrencia y consultas espaciales en Docker y CI. SQLAlchemy mapea el modelo físico y Alembic registra cambios de esquema. La compatibilidad requiere probar restricciones, extensiones y restauración en cada motor publicado.

## ADR-005 · Sesiones revocables

Las cookies contienen un identificador opaco y la base guarda un digest. Argon2id verifica credenciales y la caducidad limita el uso de la sesión. La revocación permite cerrar el acceso cuando se elimina la cuenta o cambian las credenciales. OAuth será pertinente al disponer de un operador de identidad y reglas de altas y bajas.

## ADR-006 · Simulación como fuente predeterminada

Una semilla conocida permite reproducir movimientos, esperas y pérdida de señal. Un GPS real requiere permiso, contrato de datos y validación de oportunidad, precisión y visibilidad. Su implementación puede ajustarse al puerto de posiciones en vez de acoplarse al cliente.

## ADR-007 · Indicadores experimentales separados del ETA

El mapa utiliza progresión y tiempos del recorrido simulado. La evaluación analítica compara una regresión con una línea base sobre registros sintéticos. Aplicar un modelo en un piloto requiere muestras autorizadas, medición del error por ruta y umbrales acordados con el operador.

## ADR-008 · Privacidad por finalidad

La ubicación de pasajero se usa en el dispositivo. Un envío de conductor necesita autorización separada y un recorrido activo. En la edición estática se publican datos sintéticos. Antes de un piloto se revisarán el mapa base, la política de conservación y las responsabilidades de cada proveedor.

[Arquitectura](../architecture/index.md) · [Alcance de la beta](../requirements.md)
