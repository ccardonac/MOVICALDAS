
# Requisitos y alcance de la beta

**Autor del proyecto** Camilo Cardona Calvo  
**Versión analizada** 0.3.0-beta.1  
**Actualización** 17 de diciembre de 2026

## Problema y objetivos

Quien espera el bus necesita identificar el recorrido, su sentido y un paradero, y saber si la referencia de llegada sigue vigente. La dispersión de la información dificulta esa decisión. El diagnóstico de Caldas reporta 93.713 viajes diarios y 29 % de uso de transporte público colectivo con base en la encuesta origen-destino de 2017. Es evidencia histórica para justificar el problema de investigación. La magnitud actual, la cobertura efectiva y los horarios operativos requieren datos nuevos y autorizados (Alcaldía de Caldas, s. f., p. 123).

El objetivo es concentrar en una consulta la ruta, el paradero, los vehículos y su llegada estimada. Para hacerlo verificable, la beta debe reproducir un trayecto sintético, explicar cuándo se calcula cada estimación e identificar señales antiguas. La instalación con servidor debe demostrar el paso de eventos entre el conductor, los roles administrativos y los consumidores de información. La instrumentación de pruebas y la documentación permiten evaluar la siguiente iteración.

## Evidencia de partida

| Fuente | Hallazgo y uso |
| --- | --- |
| Tercera entrega, capítulos 1 a 6 | Contexto municipal, cuatro actores, propuesta de valor, Canvas e hipótesis. Los convenios y la disposición de pago siguen por probar. |
| Tercera entrega, capítulo 7 | Prueba exploratoria del 24 de noviembre de 2026 con dos pasajeros y un conductor. El consolidado documenta 9 de 9 tareas autorreportadas, facilidad media 4,3/5 y utilidad 5/5. La muestra y el método limitan generalización. Ninguna empresa participó. |
| Tercera entrega, capítulo 12 | El MVP 0.2 añadió dirección, ubicación ilustrativa, reportes vencidos y validación con exportación JSON. El ETA demostrativo usaba segmentos de 500 m y velocidad constante de 18 km/h. El capítulo registra el estado del enlace en su fecha. |
| Prototipo anterior recuperado | La respuesta HTTP actual identifica el sitio como «MOVICALDAS · MVP 0.2». Se preservan las referencias azul y naranja y la separación de las vistas principales. La consulta actual al sitio complementa la referencia histórica del informe. |
| Presentación y pitch de validación | Se preserva el propósito de probar en una ruta con un operador. Los tamaños y porcentajes señalados como simulados en las diapositivas se excluyen de la evidencia empírica y comercial. |

El código actual sustituye la distancia demostrativa uniforme por geometrías sintéticas y evolución de una flota reproducible. La siguiente prueba de usabilidad propuesta por el trabajo académico convoca ocho pasajeros, cinco conductores y dos representantes empresariales. Es un objetivo de reclutamiento. El piloto y la corroboración con GPS real se ejecutarán por separado.

## Propuesta de valor y actores

| Actor | Necesidad | Alcance de la entrega |
| --- | --- | --- |
| Pasajero | Encontrar una ruta, distinguir ida y regreso, localizar paradero y reconocer una estimación vigente | Acceso sin cuenta en la demostración. Cuenta de prueba y favoritos en instalación con servidor. |
| Conductor | Compartir posición durante un trayecto que pueda finalizar por decisión propia | Flujo de prueba autenticado y control de autorización. |
| Operador o administrador | Mantener el catálogo, observar la situación de prueba y revisar incidentes | Funciones disponibles en instancia con servidor según rol. |
| Entidad de movilidad | Consultar información agregada para orientar un eventual piloto | Actor interesado. La beta ofrece resultados de demostración. |
| Reclutador o revisor académico | Ver el proyecto sin credenciales y reproducir la arquitectura y los resultados | Demostración de lectura, manuales, código y pruebas. |

El modelo Canvas prevé acceso básico gratuito para pasajeros y una suscripción empresarial posible por seguimiento y reportes. La unidad de cobro, los costos de integración y el valor para el operador dependen de entrevistas, un piloto acordado y cotizaciones. Los convenios institucionales se consideran una hipótesis. El escenario académico de COP 11.500.000 es un ejercicio de planeación y carece de la condición de gasto ejecutado o presupuesto aprobado.

## Requisitos funcionales y aceptación

| ID | Historia o caso de uso | Criterio de aceptación | Entorno |
| --- | --- | --- | --- |
| RF-01 | Como pasajero quiero consultar rutas y sentidos sin crear cuenta | Elegir ruta y sentido actualiza geometría, paraderos, vehículos y estados visibles. El origen de los datos es evidente desde la primera vista. | Público y servidor |
| RF-02 | Como pasajero quiero ubicar el paradero adecuado | El mapa responde al control de ubicación si otorgo permiso. Al denegarlo, puedo seguir explorando manualmente. Los resultados de cercanía se ordenan por distancia. | Según modo |
| RF-03 | Como pasajero quiero distinguir una referencia de llegada válida | Para el sentido seleccionado se muestra ETA si existe un vehículo elegible. Una posición vencida se identifica y deja de alimentar la estimación. | Público y servidor |
| RF-04 | Como conductor quiero iniciar y terminar un recorrido de prueba | La operación requiere autenticación y vehículo asociado. Las coordenadas inválidas o no autorizadas se rechazan. El fin de trayecto deshabilita el envío para ese recorrido. | Servidor |
| RF-05 | Como administrador quiero consultar y mantener información de prueba | Las mutaciones verifican el rol. El panel permite revisar información operativa y exportarla cuando el usuario está autorizado. | Servidor |
| RF-06 | Como usuario con cuenta quiero gestionar mis datos y favoritos | El servicio protege el inicio de sesión, revoca sesiones cuando corresponde y ofrece operaciones de perfil y favoritos. La recuperación depende de SMTP configurado. | Servidor |
| RF-07 | Como evaluador quiero comprobar que el simulador es reproducible | Una semilla y un intervalo configurables reproducen posiciones, esperas e incidencias. La UI distingue una reproducción de una fuente autorizada. | Público y servidor |
| RF-08 | Como revisor quiero interpretar la evidencia de ETA | El análisis identifica origen sintético, partición temporal, variables, línea base y métricas verificables. | Público y servidor |
| RF-09 | Como participante de una prueba quiero conservar mis observaciones | La interfaz informa qué información se guarda o exporta y permite descargar evidencia local sin sustituir la observación directa. | Validación exploratoria |

## Requisitos no funcionales

| ID | Área | Criterio |
| --- | --- | --- |
| RNF-01 | Mantenibilidad | Dominio independiente del almacenamiento y del transporte HTTP. Las fuentes GPS y repositorios pueden reemplazarse en los adaptadores. |
| RNF-02 | Accesibilidad | Usar teclado y etiquetas legibles para controles, leyenda y estado. Validar diseños móvil, tableta y escritorio. WCAG 2.2 AA es una meta de verificación. |
| RNF-03 | Integridad | Validar coordenadas y transición de estado. Persistir referencias coherentes entre ruta, vehículo, trayecto y reporte. |
| RNF-04 | Privacidad | Posición del pasajero solo con permiso y uso en el dispositivo. Restringir posición del conductor y conservar el mínimo necesario. |
| RNF-05 | Seguridad defensiva | HTTPS donde se publique, contraseñas con Argon2id, controles de sesión, rol y CSRF, limitación de solicitudes y secretos fuera del repositorio. |
| RNF-06 | Operación | Builds reproducibles, respaldo con restauración probada en entorno controlado y revisión de reportes de dependencia antes de promover una versión. |
| RNF-07 | Desempeño | Medir latencia, actualización y accesibilidad en entornos controlados. Dimensionar la infraestructura de un piloto con datos medidos. |

## Restricciones, riesgos y viabilidad

| Riesgo | Control de la beta | Prueba o acción posterior |
| --- | --- | --- |
| Confundir la demostración con un servicio oficial | Identificar la simulación y el origen de mapas y rutas. | Aprobar una ruta real con el transportador y la autoridad competente. |
| Exponer coordenadas o identificar conductores | Mantener posiciones del pasajero en el dispositivo y restringir telemetría real. | Evaluar propósito, campos, ventana de captura, retención, visibilidad y consentimiento. |
| Señal débil, antigüedad o desfase temporal | Mostrar la última actualización y omitir ETAs obsoletas. | Medir latencia y pérdida de datos en contexto real bajo protocolo aprobado. |
| Dependencia de teselas externas | Mantener acceso a la lista textual si falla el mapa. | Confirmar capacidad, contrato y atribución del proveedor para un piloto. |
| Sobreinterpretar métricas del modelo | Etiquetar datos sintéticos y comparar con línea base. | Validar con datos autorizados, separación temporal y error por ruta/sentido. |
| Crecer antes de verificar costos y soporte | Monolito modular y demostración estática. | Evaluar operadores, demanda, acuerdos y SLA antes de distribuir componentes. |

## Referencias

- Alcaldía de Caldas. (s. f.). [Revisión y ajuste del PBOT. Dimensión funcional, vías y transporte](https://anterior.caldasantioquia.gov.co/wp-content/uploads/2024/09/11.-Diagnostico-Dimension-Funcional-Vias-y-Transporte.pdf#page=123).
- Cardona Calvo, C., y equipo. (2026). *MOVICALDAS, tercera entrega* [Trabajo académico, capítulos 1–12]. Politécnico Grancolombiano.
- Equipo MOVICALDAS. (2026). *Presentación y pitch de validación* [Presentaciones académicas].
- Área Metropolitana del Valle de Aburrá. (s. f.). [Conoce tu recurso. Transporte](https://www.metropol.gov.co/area-metropolitana/Pages/Transporte/conoce-tu-recurso.aspx).
