
# Conservación y eliminación de datos

**Actualización** 16 de diciembre de 2026

La conservación se limita a las finalidades informadas, el funcionamiento de la cuenta y las obligaciones aplicables. La demostración pública reproduce archivos sintéticos y los procesos de operación que se describen aquí corresponden a una instancia con servidor.

| Información | Criterio de conservación |
| --- | --- |
| Nombre, cuenta, favoritos y preferencias | Mientras la cuenta esté activa o hasta su eliminación válida. El responsable define si debe conservar evidencia mínima de una obligación o de un reclamo. |
| Sesión y recuperación | La sesión y el token tienen vencimientos técnicos. Deshabilitar una cuenta, cerrar sesión o cambiar credenciales invalida el acceso que corresponda. |
| Coordenadas de pasajero | En memoria del dispositivo mientras se presenta la función de ubicación. |
| Coordenadas operativas | La configuración base establece 30 días. Para aplicar el límite hay que ejecutar periódicamente `python -m movicaldas.bootstrap purge`. El piloto debe validar necesidad, retención y restricciones por rol. |
| Eventos de seguridad y consentimiento | El mismo comando elimina los eventos de auditoría de más de 90 días y las credenciales temporales vencidas. La conservación de la prueba de autorización se evalúa según la finalidad y las obligaciones aplicables. Separar la evidencia mínima de copias operativas. |
| Respaldos | Acceso restringido, ciclo de expiración configurado y restauración en un entorno controlado. Tras restaurar, aplicar nuevamente las supresiones confirmadas que el respaldo aún contenga. |
| Registros de proveedores | Según finalidad y política de cada servicio. El operador debe confirmar sus plazos y condiciones de eliminación. |

## Ejercicio de derechos

La eliminación desde la cuenta, cuando esté disponible, permite solicitar la baja de la cuenta o iniciar el procedimiento aplicable. Para consultar el alcance, un respaldo o una restricción de conservación, escribe por el canal de [tratamiento de datos](tratamiento.md#consultas-y-reclamos). Se verificará la identidad si es necesario y se informará qué se suprimió y qué obligación justifica cualquier retención.

## Referencias

- Congreso de Colombia. (2012). [Ley 1581 de 2012, arts. 4, 8 y 15](https://www.funcionpublica.gov.co/eva/gestornormativo/norma.php?i=49981).
- Presidencia de la República de Colombia. (2015). [Decreto 1074 de 2015, capítulo 25, limitaciones temporales](https://normativa.colpensiones.gov.co/colpens/docs/decreto_1074_2015_pr025.htm).
