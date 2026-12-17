# Cómo aportar a MOVICALDAS

Empieza por los [requisitos](docs/requirements.md) y las [decisiones de arquitectura](docs/adr/index.md). Si el cambio trata un riesgo de seguridad o información personal, sigue el [procedimiento de reporte privado](SECURITY.md).

## Preparar una propuesta

1. Describe la tarea del pasajero, conductor, operador o administrador que quieres mejorar. Indica si afecta la demostración de Pages, la instalación con servidor o ambas.
2. Para un error, incluye pasos reproducibles, resultado esperado, resultado observado, versión y navegador o motor de base de datos. Usa siempre información ficticia.
3. Si tienes acceso de escritura, crea una rama de trabajo. Mantén un objetivo por cambio y explica cualquier migración de esquema o alteración del contrato de la API.
4. Sigue la [instalación de desarrollo](docs/manuals/03-instalacion.md). Trabaja en una base local de prueba con el paquete instalado en modo editable y el entorno virtual activo.

## Convenciones técnicas

- Usa identificadores descriptivos en inglés, anotaciones de tipos y docstrings en español que expliquen contratos y supuestos. Respeta PEP 8, PEP 257 y la configuración de [pyproject.toml](pyproject.toml).
- Mantén las reglas de dominio independientes de HTTP y SQLAlchemy. Define el puerto de una integración antes de conectar el adaptador y añade pruebas para los casos de error.
- Valida entradas con Pydantic, limita datos de salida por rol y conserva los controles de sesión y origen. Actualiza [la referencia de interfaces](docs/api/index.md) si cambia una ruta.
- Para cambios web revisa la vista móvil, la navegación por teclado, ambos temas, permisos denegados y el prefijo `/MOVICALDAS/` de Pages. Mantén visibles la procedencia de los datos y la atribución cartográfica.
- Agrega una migración de Alembic para cambios persistentes. Prueba primero con SQLite y luego con PostgreSQL y PostGIS cuando corresponda. Comprueba el procedimiento de recuperación en un destino de prueba.
- Usa datos sintéticos reproducibles. Para cambiar el simulador, genera una muestra con `python -m movicaldas.simulator.export tmp/demo` y compárala con `web/data/`. Regenera los recursos públicos solo si la diferencia es intencional. Si cambia el contenido almacenado por la aplicación, revisa también la versión y la lista de archivos de [sw.js](web/sw.js).

## Comprobaciones antes de revisión

Ejecuta los controles desde la raíz del repositorio.

```bash
python -m pip check
python -m ruff check src tests scripts
python -m mypy src
python -m pytest --cov=movicaldas --cov-report=term-missing --cov-fail-under=85
python -m playwright install chromium
python tests/e2e/browser.py --browser chromium
python -m mkdocs build --strict
```

Para cambios de rendimiento incorpora los resultados de `python tests/performance/load.py` junto con el entorno y la metodología. Revisa dependencias y secretos según [SECURITY.md](SECURITY.md).

## Solicitud de cambios

Usa [Conventional Commits](https://www.conventionalcommits.org/es/v1.0.0/) y resume el efecto de cada cambio.

```text
feat: add stop search by direction
fix: exclude stale vehicles from arrival estimates
test: cover driver consent withdrawal
docs: explain the simulation clock
```

Incluye el requisito cubierto, los controles ejecutados, los resultados y los límites pendientes. Para cambios visuales adjunta capturas con datos ficticios. Revisa el historial, los manuales, las decisiones y los diagramas afectados. Excluye `.env`, respaldos, bases de datos, credenciales, documentos académicos privados y archivos personales. Aporta solo material que tengas autorización para compartir.
