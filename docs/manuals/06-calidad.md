# Manual de pruebas y aseguramiento de calidad

**Propósito** Reproducir las pruebas y distinguir los resultados técnicos de la evaluación con usuarios.  
**Para quién** QA, desarrolladores y responsables del piloto.

## Alcance y datos

Las pruebas de esta beta usan registros ficticios. La validación de usabilidad del 24 de noviembre de 2026 pertenece al prototipo académico anterior. Sus dos pasajeros y un conductor completaron nueve tareas autorreportadas de nueve. Facilidad media 4,3/5 y utilidad percibida 5/5 son medidas exploratorias de ese grupo. Un piloto exige pruebas adicionales con participación autorizada y condiciones operativas medibles.

## Matriz de casos

| Caso | Preparación y acción | Resultado esperado |
| --- | --- | --- |
| QA-01 | Cargar las rutas. Cambiar de sentido y comparar IDs y orden de paraderos. | Geometría y paraderos coherentes, origen sintético visible. |
| QA-02 | Repetir semilla y tiempo del simulador. | Misma posición y mismo estado del vehículo. |
| QA-03 | Avanzar hasta un reporte vencido y pedir ETA. | Posición congelada, indicación de antigüedad y ETA excluida. |
| QA-04 | Abrir el WebSocket desde origen admitido y recibir dos cortes. | Evento válido y posterior al anterior. El canal es de lectura. |
| QA-05 | Crear cuenta de prueba, entrar y salir. Repetir mutación sin sesión o sin permiso. | La cuenta puede usar su sesión. Los controles bloquean la escritura fuera del permiso esperado. |
| QA-06 | Abrir recorrido con asignación. Intentar reportar sin consentimiento o fuera del recorrido. | La posición se acepta solo para el trayecto y permiso aplicables. |
| QA-07 | Generar histórico y evaluar métrica cronológica. | Totales y métricas coinciden con la semilla. El material muestra que es sintético. |
| QA-08 | Usar teclado, anchos de 320 a 1.366 px y cartografía bloqueada. Cancelar y aceptar la ubicación. | Los controles siguen alcanzables y la lista textual permite consultar. |
| QA-09 | Migrar en base vacía y probar un respaldo. | Esquema actual, datos recuperables y validación de integridad. |

## Cómo medir cobertura y operación

```bash
python -m pytest --cov=movicaldas --cov-report=term-missing --cov-report=xml
python -m ruff check .
python -m mypy src
python -m mkdocs build --strict
```

Revisa código, rama, motores usados y el alcance medido. La meta de la entrega es 85 % de cobertura de código propio. Un porcentaje de un subconjunto se interpreta únicamente sobre ese subconjunto. Preserva el log exacto de cada corrida y las pruebas que ejercitan casos críticos de autorización y persistencia.

En navegador revisa texto, contraste, estado de enfoque, zoom, desplazamiento, controles de mapa y alternativas al color. Para medir desempeño registra entorno, ruta, duración, muestra, percentil de respuesta y errores. Define carga sobre instancias propias, con credenciales y datos de prueba. La validación de capacidad y la compatibilidad de navegadores deben reportar navegador, tamaño de ventana y servicio alcanzado.

## Pruebas de navegador y carga

Desde la raíz del repositorio, con el paquete instalado en modo editable, ejecuta la prueba en un navegador disponible. Para las variantes de Playwright puedes instalar Chromium y Firefox con el primer comando. Los canales `chrome` y `msedge` usan los navegadores instalados en el equipo.

```bash
python -m playwright install chromium firefox
python tests/e2e/browser.py --browser chromium
python tests/e2e/browser.py --browser firefox
python tests/performance/load.py
```

## Resultados, evidencias y correcciones

La ejecución local con Python 3.12.16 y SQLite completó 48 pruebas de pytest en 31,71 s, sin fallos ni omisiones. Se ejecutaron 1.823 de las 1.856 sentencias de `src/movicaldas`, una cobertura del 98,22 %. Se superó el objetivo del 85 % para ese paquete. El porcentaje excluye la interfaz web, la automatización de GitHub y las migraciones.

Ruff y MyPy finalizaron sin errores. Quedó un aviso de compatibilidad de Starlette sobre el uso de TestClient con httpx. Se comprobó la recuperación de SQLite y se usó correo simulado. La regresión verifica que una asignación desactivada impida cambiar el estado y registrar incidentes. También comprueba que la migración preserve los registros.

En Windows, Playwright completó los escenarios estático y conectado con Chrome 159.0.8154.59 y Edge 159.0.4402.55. La vista estática se probó en anchos de 320, 390, 768 y 1.366 píxeles, con teclado, ubicación ficticia, pérdida de señal, análisis y descarga JSON. En la versión conectada se ejercitaron WebSocket, registro, favoritos, administración, conductor, novedades y revocación. Se ajustó la selección de cuentas por correo para distinguir usuarios en administración. La comprobación de accesibilidad es parcial y requiere una evaluación manual más amplia.

Consulta la [pestaña Actions](https://github.com/ccardonac/MOVICALDAS/actions) para verificar por separado los resultados del commit, incluidos los trabajos de PostgreSQL y PostGIS cuando se ejecuten.

La [prueba de carga local](https://github.com/ccardonac/MOVICALDAS/blob/main/deployment/performance-local.json) del 17 de diciembre de 2026 usó Python 3.12.16, ASGITransport, SQLite y datos sintéticos. Con seis solicitudes simultáneas se obtuvieron 120 respuestas HTTP 200 de 120, tras excluir cuatro llamadas de calentamiento. Se midieron el catálogo, la instantánea del simulador, el catálogo administrado y el estado de la base. La prueba se hizo en el mismo proceso, sin medir tráfico de red ni capacidad de GitHub Pages.

| Indicador de rendimiento local | Resultado |
| --- | --- |
| Mediana de latencia | 21,15 ms |
| Percentil 95 | 44,32 ms |
| Latencia máxima | 56,76 ms |
| Solicitudes por segundo | 224,04 |

En la primera captura de escritorio, la cartografía solo había cargado en una parte del mapa. Se ajustó la captura para esperar a que el navegador terminara de obtener las teselas y se verificó el resultado en escritorio y móvil. En móvil se redujo el espacio que ocupaban los controles antes del mapa.

La auditoría local de dependencias con `pip-audit` examinó 102 dependencias sin detectar vulnerabilidades conocidas en esa ejecución. Esta verificación debe repetirse al cambiar versiones y complementarse con revisión del código y de la configuración.

Los datos de analítica incluyen 1.848 trayectos sintéticos. La muestra cronológica de evaluación contiene 528. En ella, MAE 0,481 min, RMSE 0,597 min y R² 0,987 describen el resultado del modelo, frente a MAE 1,876 min de la línea base. Estas métricas pertenecen a la evaluación del algoritmo y no son cobertura, latencia de API ni precisión de campo.

## Criterio de liberación

Revisa que la documentación, el mapa, las rutas, los archivos exportados y las acciones desplegadas correspondan a la misma versión. Trata como pendientes del piloto las pruebas con operadores, la calidad de GPS en zonas de baja señal, la precisión del ETA en campo y la operación con datos personales reales.

## Referencias

- Equipo MOVICALDAS. (2026). *MOVICALDAS, tercera entrega* [Trabajo académico, capítulos 7 y 12]. Politécnico Grancolombiano.
- Pytest. (s. f.). [How to invoke pytest](https://docs.pytest.org/en/stable/how-to/usage.html).
- World Wide Web Consortium. (2023). [Web Content Accessibility Guidelines 2.2](https://www.w3.org/TR/WCAG22/).
