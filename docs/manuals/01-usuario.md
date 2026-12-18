# Manual de usuario

**Propósito** Consultar rutas, localizar paraderos e interpretar el movimiento de los vehículos en la beta.  
**Para quién** Pasajeros, revisores y participantes de pruebas.

## Antes de empezar

Abre [MOVICALDAS](https://ccardonac.github.io/MOVICALDAS/) en un navegador reciente con JavaScript. Puedes usar celular, tableta o computador. La demostración emplea recorridos y posiciones de ejemplo. Los horarios y las tarifas se muestran solo cuando existen registros en la instalación conectada. Consulta al transportador para planificar un viaje real.

La demostración carga el mapa base desde OpenStreetMap. Los controles y las fichas de ruta permiten explorar los datos aunque las teselas tarden en cargar. El permiso de ubicación es opcional. Su alcance se explica en el [consentimiento de geolocalización](../legal/geolocalizacion.md).

## Encontrar una ruta y un paradero

1. Abre **Mapa** para ver el territorio o **Rutas** para consultar recorridos y paraderos desde una lista.
2. Selecciona una ruta y el sentido **Ida** o **Regreso**. Los puntos y las líneas del mapa corresponden a ese sentido.
3. Selecciona un paradero. La aplicación muestra los vehículos pertinentes y, cuando hay datos vigentes, el tiempo estimado de llegada al paradero.
4. Lee el estado y la hora del último reporte. Si ves una señal vencida o una estimación vacía, espera una actualización o explora otro paradero.

En **Rutas**, escribe el nombre de dos paraderos en **Origen** y **Destino**. Pulsa **Buscar** y elige **Ver en el mapa** en la ficha. Los resultados tienen en cuenta el orden de los paraderos. Pulsa **Limpiar** para volver al catálogo completo. En **Mapa**, despliega **Horarios, tarifa y empresa** para conocer qué información está disponible en el escenario.

La distancia a un paradero se calcula en línea recta. El recorrido a pie puede ser más largo según calles, cruces y acceso.

## Mapa y seguimiento

![Ruta, paraderos y ubicación simulada en la vista de escritorio](../img/mapa.png)

Usa los controles de zoom o los gestos de tu dispositivo. Pulsa **Buscar paradero cercano** y acepta **Usar mi ubicación** si quieres calcular distancias en el dispositivo. Puedes elegir el paradero manualmente si deniegas el permiso. Pulsa **Quitar ubicación** para borrar el punto del mapa. Para revocar el permiso abre los ajustes de privacidad del navegador y elige este sitio.

La estimación de llegada (ETA) indica cuántos minutos virtuales faltan para que un vehículo alcance el paradero. Cada segundo de reproducción equivale a cuatro segundos de movimiento simulado. Un bus queda fuera del cálculo si circula en el sentido contrario, ya pasó el paradero o su señal ha vencido. El color y el texto de los estados ayudan a reconocer cambios.

Pulsa **Ubicar** junto al identificador de un bus para enfocarlo y **Ajustar al recorrido** para recuperar el trazado completo. **Pausar** congela la vista. Al reanudarla, comprueba que el reloj avance y que la lista de vehículos se actualice.

![Consulta de una ruta en pantalla móvil](../img/movil.png)

Usa la estrella junto a la ruta para guardarla. En **Rutas** marca **Solo favoritas**. Sin sesión, la selección se conserva en ese navegador. Si quieres quitar la marca, regresa a la ruta y pulsa la estrella otra vez.

## Practicar la pérdida de señal

1. En **Conductor**, selecciona un vehículo de prueba y pulsa **Iniciar recorrido**.
2. Pulsa **Interrumpir señal**. En **Empresa**, localiza el vehículo y comprueba el estado de señal vencida. En **Mapa**, la unidad deja de contribuir a las llegadas estimadas.
3. Vuelve a **Conductor**, restablece la señal y pulsa **Finalizar**. La práctica afecta solo a tu pestaña y usa posiciones sintéticas.

![Práctica con un vehículo del simulador](../img/conductor.png)

## Cuentas, conductor y empresa

En GitHub Pages accedes sin registro. En la instalación conectada con FastAPI, abre **Mi cuenta**. Usa un nombre y un correo de prueba, elige una contraseña de 12 a 128 caracteres, revisa la autorización y acéptala si estás de acuerdo. Al entrar, confirma tu nombre y tu rol. La recuperación por correo requiere que el administrador configure SMTP.

Puedes actualizar tu nombre y tu tema desde el perfil. Los favoritos de la cuenta pertenecen a esa instalación. Para eliminar una cuenta de pasajero, revisa los datos, pide la eliminación y confirma con tu contraseña. Los administradores necesitan que otro administrador gestione su rol antes de solicitar la baja.

Con una cuenta de conductor habilitada, abre **Conductor** y verifica la asignación. Inicia el servicio con el vehículo autorizado. Para enviar una posición puntual, lee el propósito, marca la autorización y pulsa **Enviar posición actual**. El navegador puede pedirte permiso. Usa **Retirar autorización** para dejar de compartir la posición. También puedes informar un incidente, marcar un retraso o finalizar el servicio.

En **Empresa**, la cuenta vinculada al operador consulta las posiciones autorizadas de su flota. Pulsa **Actualizar** para obtener los reportes de los últimos dos minutos. La tabla de vehículos simulados se presenta por separado.

Si administras la instalación, abre **Administración** y selecciona el tipo de registro, por ejemplo **Vehículos**. Para crear una unidad, selecciona **Crear registro**, elige la empresa, indica un código de prueba único y guarda. Verifica la unidad en la tabla. El mismo panel permite asignar roles, revisar incidentes, consultar la auditoría y descargar indicadores en XLSX, CSV o PDF.

## Análisis, validación y preferencias

En **Análisis** encontrarás una muestra generada por el simulador y resultados de un modelo experimental. Usa los datos para estudiar cómo se comparan duración, frecuencia y retrasos por ruta. Elige la métrica del gráfico y pulsa una barra para ver el valor de esa hora. Puedes descargar los viajes en formato CSV.

![Actividad horaria y duración por ruta en datos sintéticos](../img/analisis.png)

En **Validación**, marca las tareas realizadas, indica el rol y puntúa tu experiencia. Evita datos personales en los comentarios. Revisa tus respuestas y, si aceptas participar, pulsa **Descargar respuestas en JSON**. Conserva el archivo en una carpeta privada.

El selector de tema permite elegir la apariencia del sitio. El navegador conserva la preferencia local. En equipos compartidos, cierra sesión al terminar y borra tus datos de navegación si corresponde.

## Solución de problemas

| Situación | Qué hacer |
| --- | --- |
| Teselas incompletas | Recarga el mapa y comprueba la conexión. Consulta **Rutas** mientras tanto. |
| Permiso de ubicación bloqueado | Selecciona el paradero manualmente o revisa los permisos del sitio en el navegador. |
| ETA vacía | Verifica ruta, sentido y vigencia de la señal. El vehículo puede estar fuera de ese recorrido o haber pasado el paradero. |
| Error de acceso en local | Comprueba que abriste la instancia correcta. Solicita al administrador revisar permisos o confirmar si SMTP está disponible. |
| Datos avanzan rápido | La reproducción acelera el reloj del escenario. Las estimaciones se muestran en minutos virtuales. |

## Preguntas frecuentes

**¿Puedo planear un viaje con esta información?** Usa un canal oficial del transportador. La beta ilustra cómo funcionaría la consulta.

**¿Se comparte mi posición de pasajero con MOVICALDAS?** La aplicación la procesa en el dispositivo con tu permiso. Cargar teselas puede revelar al proveedor el área del mapa solicitada.

**¿Qué diferencia hay entre el mapa y el modelo experimental?** El mapa toma tiempos del escenario simulado. El panel de análisis evalúa un modelo separado sobre recorridos sintéticos.

## Referencias

- OpenStreetMap Foundation. (s. f.). [Tile Usage Policy](https://operations.osmfoundation.org/policies/tiles/).
- Equipo MOVICALDAS. (2026). *MOVICALDAS, tercera entrega* [Trabajo académico, capítulo 12]. Politécnico Grancolombiano.
