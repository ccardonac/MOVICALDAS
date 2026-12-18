# Informe ejecutivo de MOVICALDAS

**Camilo Cardona Calvo · Ingeniería de Software · Politécnico Grancolombiano**  
Caldas, Antioquia · 17 de diciembre de 2026 · **0.3.0-beta.1**

[Probar MOVICALDAS](https://ccardonac.github.io/MOVICALDAS/) · [Portafolio](https://ccardonac.github.io/portafolio-camilo-cardona/ingenieria-software/#movicaldas) · [GitHub](https://github.com/ccardonac/MOVICALDAS) · [Manuales](manuals/index.md) · [Código ZIP](https://github.com/ccardonac/MOVICALDAS/archive/refs/heads/main.zip)

## 1. Resumen

MOVICALDAS explora una pregunta cotidiana en Caldas. ¿Cuánto falta para que un bus llegue al paradero y qué tan reciente es su señal? La beta permite cambiar de sentido, seguir vehículos y comprobar cómo afecta la pérdida de señal a la espera estimada. Conserva los recorridos ilustrativos y la identidad azul y naranja del prototipo académico. Agrega una muestra metropolitana y datos sintéticos de dos semanas.

La **demostración pública** reproduce en el navegador 60 escenas generadas en Python, a intervalos de dos segundos. Se puede usar sin registro. La **instalación conectada** ejecuta FastAPI, la base de datos, administración, autenticación y el canal WebSocket en un entorno controlado. Los itinerarios, la demanda y las posiciones son de prueba. Para planificar viajes se requiere información verificada del transportador.

![Mapa con llegada al paradero Hospital](img/mapa.png)

## 2 a 5. Arquitectura, tecnología y funciones

El [monolito modular](architecture/index.md) separa reglas, casos de uso, adaptadores y presentación. Los puertos de identidad y credenciales se inyectan en los servicios. El contrato de posiciones permite incorporar un proveedor autorizado. En esta beta, parte de la coordinación de operaciones y consultas SQL sigue en los controladores. Extraer esas operaciones a casos de uso facilitará añadir otro canal.

| Ubicación | Responsabilidad y tecnología |
| --- | --- |
| `src/movicaldas/domain` y `application` | Reglas y cuentas en Python 3.12.16 |
| `infrastructure` y `migrations` | SQLAlchemy 2.0.59, Alembic 1.20.1, SQLite o PostgreSQL 16 con PostGIS 3.5, psycopg 3.3.10 |
| `presentation` y `main.py` | FastAPI 0.168.1, Uvicorn 0.58.0 y Pydantic 2.14.4. [Contratos REST y WebSocket](api/index.md) |
| `simulator` y `analytics` | Flota, distancias, demoras, eventos, históricos y scikit-learn 1.10.0 |
| `web` | HTML, CSS, JavaScript, Leaflet 1.9.4, cartografía de OpenStreetMap, manifest y caché limitada |
| `tests`, `deployment` y `.github` | Pytest 9.2.0, Playwright 1.66.0, Ruff 0.17.7, mypy 2.5.0, Docker Compose y GitHub Actions |
| `docs` | MkDocs 1.6.1 y Material 9.8.2. [Ocho decisiones](adr/index.md) y [doce diagramas editables](diagrams/index.md) |

Se eligió un cliente web que puede cargarse en GitHub Pages sin ejecutar Python en el servidor. La lógica de simulación y entrenamiento se conserva en Python. El mapa gestiona en el navegador la ubicación optativa del pasajero y los cálculos de proximidad. No se desplegaron Redis ni microservicios.

- **Pasajero.** Tres rutas de ejemplo, dos sentidos, búsqueda, favoritas, paraderos, última señal y llegadas. La instalación conectada añade el catálogo con horarios, tarifas, operadores y avisos que registre la administración.
- **Conductor y empresa.** Práctica de interrupción de señal en público. Con cuenta y permisos se pueden asignar servicios, enviar una posición puntual con consentimiento, retirar autorización, cambiar de estado y reportar novedades. La empresa consulta su flota autorizada.
- **Administración.** Roles, catálogo, indicadores, asignaciones, auditoría y reportes en CSV, XLSX y PDF.
- **Datos.** Gráfico horario, frecuencia, retrasos y experimento de duración. Un bosque aleatorio se entrenó con 1.320 registros de diez días y se probó con 528 de los cuatro siguientes. MAE de 0,481 minutos, RMSE de 0,597 y R² de 0,987. La referencia por ruta y sentido obtuvo MAE de 1,876 minutos. El modelo estima duración total sobre datos simulados. El mapa calcula la llegada al paradero a partir del movimiento simulado. [Datos y métricas](https://github.com/ccardonac/MOVICALDAS/blob/main/web/data/analytics.json).

## 6 a 8. Pruebas, cobertura y seguridad

| Control | Resultado y alcance |
| --- | --- |
| [Pytest y cobertura por módulo](https://github.com/ccardonac/MOVICALDAS/blob/main/deployment/quality-local.json) | 48 de 48 pruebas aprobadas en Windows y SQLite. 1.823 de 1.856 sentencias de `src/movicaldas` cubiertas, **98,22 %**. Excluye interfaz, migraciones y flujos de CI. |
| Calidad | Ruff y mypy sin errores. Se registró un aviso de obsolescencia en el uso de httpx con TestClient de Starlette. |
| [Pruebas de extremo a extremo](https://github.com/ccardonac/MOVICALDAS/blob/main/tests/e2e/browser.py) | Chrome 159 y Edge 159 en Windows. Chromium 160 y Firefox 162 en Linux. Pasaron la demo y el flujo conectado con anchos de 320, 390, 768 y 1366 px, geolocalización ficticia, falta de cartografía, persistencia y revocación. El ejecutable local de Firefox falló al arrancar en Windows. |
| [Accesibilidad y dependencias](https://github.com/ccardonac/MOVICALDAS/blob/main/deployment/web-audit.json) | axe-core 4.14.1 en 6 vistas con tema claro a 1366 px y oscuro a 390 px. Cero infracciones automáticas en esos 12 escenarios y comprobaciones inconclusas que requieren revisión. El barrido local con pip-audit no detectó vulnerabilidades conocidas en 102 paquetes. |
| [Carga controlada](https://github.com/ccardonac/MOVICALDAS/blob/main/deployment/performance-local.json) | 120 respuestas HTTP 200, concurrencia 6. Mediana de 21,15 ms y p95 de 44,32 ms. ASGI en memoria con SQLite temporal. La medición excluye red, arranque y cuatro solicitudes de calentamiento. |
| [Recuperación y despliegue](https://github.com/ccardonac/MOVICALDAS/actions/runs/50210325666) | Se comprobó la restauración SQLite en un destino nuevo. En Linux se migró y restauró PostgreSQL con PostGIS 3.5, se verificaron 30 paraderos y dos índices GiST y se comprobó la salud de la aplicación con Docker Compose. La copia periódica se activa por separado. |

Se utilizaron sesiones revocables con cookie HttpOnly, control por rol y origen, validación CSRF, Argon2id, límites de solicitudes y validación de campos. Se excluyeron bases, archivos de entorno reales, originales académicos y entornos virtuales de la entrega. La revisión de rutas y patrones de secretos cubre los archivos entregados. Sigue siendo necesaria una auditoría independiente antes del piloto. Véanse [privacidad](legal/privacidad.md), [autorización](legal/autorizacion.md), [retención](legal/conservacion.md) y [fuentes oficiales de Colombia y revisión jurídica](legal/verificacion.md).

## 9. Ejecución en Visual Studio Code

Con Python 3.12, abre la raíz del proyecto, crea un entorno virtual y selecciona su intérprete. En PowerShell, dentro de una copia nueva, ejecuta lo siguiente.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt -e .
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe -m movicaldas.bootstrap seed
.\.venv\Scripts\python.exe -m mkdocs build --strict
```

Pulsa F5 con el perfil **MOVICALDAS · FastAPI** y abre [la aplicación local](http://127.0.0.1:8000/). La [guía de instalación](manuals/03-instalacion.md) cubre Linux, Docker y configuración. El alta administrativa solicita una clave por entrada oculta. La recuperación de contraseña requiere un remitente SMTP configurado. Las pruebas emplearon un doble de correo.

## 10 a 15. Accesos y entregables

| Entrega | Acceso |
| --- | --- |
| Repositorio | [ccardonac/MOVICALDAS](https://github.com/ccardonac/MOVICALDAS) |
| Aplicación | [Mapa](https://ccardonac.github.io/MOVICALDAS/#mapa) · [Análisis](https://ccardonac.github.io/MOVICALDAS/#analisis) |
| Portafolio | [Ingeniería de Software](https://ccardonac.github.io/portafolio-camilo-cardona/ingenieria-software/#movicaldas) |
| Documentación | [Índice técnico](index.md) · [Diseño](architecture/index.md) · [API](api/index.md) |
| Manuales | [Ocho guías en Markdown, Word y PDF](manuals/index.md) · [Descargar colección y figuras](https://ccardonac.github.io/MOVICALDAS/manuales.zip) |
| Código completo | [ZIP de la rama principal](https://github.com/ccardonac/MOVICALDAS/archive/refs/heads/main.zip) |

## 16. Infraestructura y costos

**Costo adicional previsto de esta beta pública, USD 0 al mes**, dentro de la disponibilidad de [GitHub Pages para repositorios públicos](https://docs.github.com/en/pages/getting-started-with-github-pages/what-is-github-pages). Se mantiene el dominio de GitHub y la operación conectada en un equipo propio. Se excluyen el equipo, internet y la electricidad. No se contrataron servicios.

Para una fase posterior se evaluaron [Render](https://render.com/docs/free), [Railway](https://docs.railway.com/pricing/plans) y [Fly.io](https://docs.fly.io/about/free-plan) como alternativas de cómputo sujetas a límites y condiciones de uso. [Neon](https://neon.com/pricing) y [Supabase](https://supabase.com/pricing) ofrecen opciones de datos con cuotas. Un piloto requiere dimensionar servidor, almacenamiento PostGIS, conexiones persistentes, mapas, copias y correo. La cotización depende de la carga prevista y del nivel de servicio.

## 17 a 19. Límites, recomendaciones y hoja de ruta

1. **Siguiente beta.** Completar la evaluación manual de accesibilidad, revisar la navegación con lector de pantalla y validar el proveedor de correo. Repetir pruebas de tareas con consentimiento.
2. **Piloto.** Acordar con un operador la trazabilidad de datos, retención, permisos de geolocalización y criterios de publicación. Validar trayectos, horarios, tarifas y precisión de llegada en campo.
3. **Versión estable.** Revisar seguridad, alertas y restauraciones periódicas. Medir capacidad con carga representativa y presupuestar la operación. Incorporar identificadores municipales antes de ampliar la cobertura.

## 20. Matriz de cumplimiento

Los estados evalúan la beta de demostración y su instalación conectada de prueba. La [matriz funcional](requirements.md) detalla los casos de uso.

| Requisito | Estado | Evidencia |
| --- | --- | --- |
| Aplicación, mapa y simulación | Completado | [Mapa](https://ccardonac.github.io/MOVICALDAS/) y [guía de uso](manuals/01-usuario.md) |
| Arquitectura, código y diagramas | Completado | [Arquitectura](architecture/index.md), diagramas y controles de calidad |
| Base de datos, respaldo y recuperación | Completado | SQLite local y PostgreSQL con PostGIS en [Actions](https://github.com/ccardonac/MOVICALDAS/actions/runs/50210325666/job/154852947039) |
| Autenticación y administración | Completado | Pruebas de cuentas, permisos, reportes y servicio conectado local |
| Datos y predicción experimental | Completado | Histórico reproducible y métricas fuera de muestra |
| Diseño adaptable y pruebas | Completado | Playwright local y pruebas del portafolio en ocho anchos de 320 a 1440 px |
| Seguridad y credenciales | Completado | Barrido de dependencias y revisión de archivos para esta entrega |
| Documentación y ocho manuales | Completado | [Colección](manuals/index.md) con 38 páginas en PDF y originales editables |
| Repositorio e integración continua | Completado | [Historial](https://github.com/ccardonac/MOVICALDAS/commits/main/) y flujo versionado |
| Despliegue, portafolio y enlaces públicos | Completado | [Demo](https://github.com/ccardonac/MOVICALDAS/actions/runs/50210325666) y [portafolio](https://github.com/ccardonac/portafolio-camilo-cardona/actions/runs/50210829789) en Pages. Los 16 PDF y Word descargados coinciden con las copias locales mediante SHA-256. |
| Accesibilidad WCAG 2.2 AA | Parcialmente completado | Controles automáticos y de teclado. Falta auditoría manual completa |
| Correo externo | Pendiente | SMTP probado con sustituto local |
| GPS comercial y operación en campo | Bloqueado | Se necesitan datos autorizados y acuerdos con transportadores |

La versión permanece en beta hasta validar las condiciones del piloto. La edición pública excluye la escritura de datos personales y el servidor Python.
