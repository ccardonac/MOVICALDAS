# Guía de sustentación profesional

**Propósito** Presentar y defender MOVICALDAS en una sustentación universitaria o entrevista técnica.  
**Para quién** Camilo Cardona Calvo y revisores del proyecto.

## Apertura de 45 segundos

«MOVICALDAS nace de una pregunta cotidiana en Caldas, Antioquia: ¿ya pasó el bus? El proyecto incorpora rutas, sentidos, paraderos, ubicaciones y tiempos de llegada en una misma consulta. Construí una beta en Python que puedo presentar sin registro como demostración pública. En una instancia local uso FastAPI, sesiones, base de datos y un canal WebSocket para reproducir y verificar el flujo conectado. La demostración y el análisis se basan en escenarios sintéticos».

Si te piden cuantificar el problema, cita el diagnóstico de movilidad de Caldas, que usa la encuesta origen-destino de 2017. Puedes mencionar 93.713 viajes diarios y 29 % en transporte público colectivo como antecedentes históricos. Describe los tres participantes de la prueba académica de usabilidad como una muestra exploratoria. Enmarca los futuros convenios, precisión GPS y validación comercial como hipótesis.

## Demostración de siete minutos

| Tiempo | Acción y mensaje |
| --- | --- |
| 0:00–1:00 | Explica la pregunta del pasajero. Abre la edición pública y señala el origen sintético de la flota. |
| 1:00–2:30 | Elige ruta, cambia sentido y elige paradero. Muestra dónde aparecen última actualización y estimación. |
| 2:30–3:30 | Enseña la excepción de señal vencida o sentido incompatible. Describe por qué desaparece la ETA. |
| 3:30–4:30 | Abre **Análisis**. Explica el conjunto sintético, corte temporal, línea base y MAE. |
| 4:30–5:45 | Abre la arquitectura y muestra la separación del puerto de posiciones y las capas. Si tienes la instalación local, muestra la API o la vista autenticada con datos de prueba. |
| 5:45–7:00 | Presenta pruebas, dos compromisos de diseño y qué evidencia necesitas antes de incorporar un operador real. |

![Arquitectura para la sustentación](../diagrams/01-arquitectura.svg)

## Tres fragmentos para explicar

1. **`AuthService` en `application/accounts.py`.** Muestra los contratos `IdentityRepository` y `Credentials`. Explica cómo el servicio usa interfaces para probar lógica de acceso con adaptadores o dobles.
2. **`Simulator` en `simulator/engine.py`.** Sigue el paso de un tiempo observado a la distancia recorrida, la coordenada interpolada y las estimaciones vigentes. Recuerda distinguir la aceleración del reloj y los minutos virtuales.
3. **`evaluate_model` en `analytics/metrics.py`.** Identifica la variable objetivo, el orden temporal y la línea base. Usa el resultado verificado de MAE alrededor de 0,48 min únicamente para explicar el experimento sintético.

## Preguntas técnicas y respuestas

**¿Por qué un monolito?** Los módulos comparten casos de uso y despliegue en una fase temprana. La separación entre dominio y adaptadores permite medir qué parte exige recursos o una evolución independiente antes de añadir coordinación de red.

**¿Qué pasa cuando el dispositivo pierde señal?** Se conserva la última observación, se muestra su vigencia y se omite su estimación si está vencida. La prueba de regresión usa instantes programados de pérdida de señal.

**¿Cómo conectarías GPS real?** Diseñaría un adaptador que garantice identificador, tiempo y vigencia del reporte. Acordaría finalidad, frecuencia, formato y permisos con un transportador, y validaría precisión, conectividad y revocación en una ruta controlada.

**¿Por qué separamos el sitio público?** GitHub Pages publica archivos estáticos. La exportación Python permite explorar el comportamiento sin exponer funciones de escritura. La instalación local permite probar los contratos conectados y la persistencia.

**¿Qué protege las cuentas?** Hash de contraseñas Argon2id, sesiones opacas con caducidad, protección CSRF en operaciones de sesión, comprobación de roles y límites de solicitudes. La seguridad de un piloto exige revisar infraestructura, secretos y procedimientos de mantenimiento.

**¿Puede generalizarse el modelo?** El corte temporal y la comparación con una media histórica demuestran un proceso de evaluación. El error real depende de condiciones que deben medirse con datos autorizados, cobertura suficiente y pruebas por trayecto.

**¿Cómo probarías el producto?** Comenzaría por pruebas reproducibles de geometría, sentido, vigencia, sesión y restauración. En un piloto mediría tareas de pasajeros, latencia de reportes y errores de ETA, con reglas de protección de datos.

## Cierre y próximos pasos

Propón una ruta piloto con un operador y objetivos medibles. Define antes el contrato de datos, las ventanas de seguimiento, la accesibilidad, la medición de latencia y el método de recolección. Solicita permiso sobre toda posición operativa y conserva la edición pública con datos sintéticos para entrevistas.

## Referencias

- Alcaldía de Caldas. (s. f.). [Revisión y ajuste del PBOT. Vías y transporte](https://anterior.caldasantioquia.gov.co/wp-content/uploads/2024/09/11.-Diagnostico-Dimension-Funcional-Vias-y-Transporte.pdf#page=123).
- Equipo MOVICALDAS. (2026). *MOVICALDAS, tercera entrega* [Trabajo académico, capítulos 7, 10 y 12]. Politécnico Grancolombiano.
