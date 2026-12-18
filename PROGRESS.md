# MOVICALDAS · 0.3.0-beta.1

## 16 de diciembre de 2026

1. **Fuentes revisadas.** Se consultaron la tercera entrega en Word y PDF (84 páginas), la segunda entrega, las correcciones, las dos presentaciones y la página histórica de Netlify. El capítulo 12 describe la versión 0.2 y el HTML público recuperado también se identifica como 0.2. Los capítulos 10 a 12 están integrados en la tercera entrega. Se preservaron los originales fuera del repositorio.
2. **Alcance.** Conservar los cuatro recorridos de usuario del MVP, la identidad azul y naranja, los dos itinerarios ilustrativos y los controles de consentimiento. Añadir un ejemplo metropolitano, mapa, simulación temporal, análisis y servicios para cuentas y operación. La validación exploratoria previa corresponde al prototipo académico.
3. **Decisiones.** Monolito modular en Python. FastAPI aloja el cliente y la API. La edición pública de consulta reproduce datos generados en Python para poder publicarse como sitio estático y funcionar sin iniciar sesión. Los servicios con escritura requieren un servidor. Se inició un repositorio independiente y se verificó una copia Git del portafolio.
4. **Plan de trabajo.** Implementar la interfaz, la persistencia y la simulación. Contrastar las pruebas, el despliegue y la documentación con las evidencias.

## 17 de diciembre de 2026

- **Fases 1 a 6.** Se documentaron el levantamiento, los supuestos, ocho decisiones arquitectónicas y doce diagramas en Draw.io y SVG. Se configuraron el entorno de VS Code, el paquete de Python y dos migraciones.
- **Fases 7 a 12.** La edición conectada incluye FastAPI, roles, sesiones, catálogo, administración y recorridos. El simulador en Python alimenta nueve vehículos por WebSocket y una reproducción de sesenta escenas en GitHub Pages. El modelo de duración utiliza 1.848 registros sintéticos.
- **Fase 13.** Pasaron 48 pruebas en SQLite con cobertura de sentencias del 98,22 % para el paquete Python. Se probó restauración a una base nueva y carga local. Chrome y Edge completaron el registro, la asignación y la retirada de la autorización de GPS. Los informes de calidad y rendimiento están en `deployment/`.
- **Correcciones.** Se preservaron los registradores durante la migración, se unificó el tipo metropolitano y se restringieron novedades en asignaciones inactivas. El panel distingue cuentas por correo y el mapa móvil reserva espacio para los controles. El Firefox local de Playwright devolvió un error de arranque en Windows. El flujo de CI incluye el mismo escenario en Linux.
- **Fase 14.** Ocho manuales con versiones Markdown, Word y PDF. Se contrastaron títulos y paginación. Se preservan los documentos académicos originales fuera del repositorio.
- **Fases 15 a 18.** Repositorio independiente, integración destacada en el portafolio y flujo en GitHub Actions. Revisar la [última ejecución](https://github.com/ccardonac/MOVICALDAS/actions/workflows/pages.yml) y el [informe](docs/informe.md) antes de retomar.

- **Comprobación de publicación.** En la [ejecución de integración](https://github.com/ccardonac/MOVICALDAS/actions/runs/50210325666) se verificaron PostgreSQL con PostGIS 3.5, recuperación de 30 paraderos y dos índices GiST, Docker Compose, Chromium 160 y Firefox 162 en Linux. La [tarjeta del portafolio](https://ccardonac.github.io/portafolio-camilo-cardona/ingenieria-software/#movicaldas) pasó las pruebas desde la URL pública. Los 16 archivos PDF y Word descargados desde GitHub Pages coincidieron por SHA-256 con los originales preparados.

- **Regresión de la PWA.** La URL con fragmento de sección impedía encontrar el HTML guardado tras cortar la red. La caché usa ahora la dirección del recurso sin el fragmento. Se verificó la recarga sin conexión de mapa, rutas y análisis tras la instalación. Las teselas siguen requiriendo acceso al proveedor.

### Siguiente iteración

Mantener el despliegue público limitado a GitHub Pages. Antes del piloto se requieren fuentes de transporte y permisos verificables, revisión de protección de datos, evaluación de accesibilidad con usuarios y calibración en campo. Validar un proveedor SMTP con datos ficticios en una instalación de prueba. Evaluar la migración de TestClient por el aviso de obsolescencia de Starlette.
