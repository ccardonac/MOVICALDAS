# Historial de cambios

Este archivo registra cambios funcionales de MOVICALDAS. Las fechas corresponden a las entregas documentadas. La versión de distribución Python `0.3.0b1` corresponde a `0.3.0-beta.1`.

## 0.3.0-beta.1 · 17 de diciembre de 2026

### Consulta y simulación

- Mapa Leaflet con rutas ilustrativas urbanas, metropolitanas y veredales, búsqueda de origen y destino, favoritos, cercanía opcional y selección del sentido.
- Simulador Python con nueve vehículos, tiempos de parada, variaciones de tráfico y pérdida de señal. La llegada al paradero se calcula con el progreso del vehículo y la vigencia de su reporte.
- Dos modos de entrega de posiciones. GitHub Pages reproduce un escenario exportado de dos minutos y FastAPI usa un WebSocket de simulación.
- Interfaz adaptable con tema claro y oscuro, manifiesto web, caché de recursos públicos y exportación local de validación.

### Servidor y datos

- Cuentas de prueba, sesiones revocables, Argon2id, roles, preferencias y recuperación de contraseña mediante SMTP configurable.
- Gestión de operadores, rutas, paraderos, vehículos, horarios, tarifas, asignaciones, incidentes y reportes. Envío puntual de posición por conductores autorizados.
- Persistencia con SQLAlchemy, migraciones Alembic, SQLite local y configuración Docker Compose para PostgreSQL y PostGIS.
- Indicadores sobre 1.848 viajes sintéticos y evaluación cronológica de un modelo experimental de duración total con scikit-learn.

### Verificación y documentación

- Pruebas de dominio, API, seguridad, recuperación y carga local. Configuración de Ruff, MyPy, pytest, Playwright y GitHub Actions.
- Documentación MkDocs, manuales en español, decisiones de arquitectura y diagramas editables. Consulta el [informe ejecutivo](https://ccardonac.github.io/MOVICALDAS/docs/informe/) para conocer el estado de verificación de la entrega.

### Límites de la versión

La integración con GPS de un operador, la validación de horarios y tarifas, y el piloto con personas quedan pendientes de autorización y verificación de campo. El despliegue público se limita a la demostración y la documentación en GitHub Pages.

## MVP 0.2 · Antecedente académico

El prototipo documentado en la tercera entrega reunía las vistas de pasajero, conductor, empresa y validación. Permitía cambiar de sentido, reconocer reportes vencidos, consultar una estimación ilustrativa y descargar respuestas. La [síntesis de requisitos](docs/requirements.md) explica cómo esas observaciones guiaron la beta.
