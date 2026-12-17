# Seguridad de MOVICALDAS

La versión `0.3.0-beta.1` es una entrega académica para evaluación con datos sintéticos. Las correcciones se integran en `main`. Los prototipos académicos anteriores se conservan como antecedentes.

## Informar un problema de forma privada

Usa el [canal de contacto de Camilo Cardona Calvo](docs/legal/privacidad.md#solicitudes) con el asunto **MOVICALDAS · Seguridad**. Evita publicar detalles sensibles en incidencias, comentarios o solicitudes de cambios.

Incluye la versión o el identificador del commit, el modo de ejecución, la función afectada, el impacto observado y los pasos mínimos para reproducir el problema con datos ficticios. Elimina cookies, encabezados de autorización, enlaces de restablecimiento, contraseñas, direcciones personales y coordenadas precisas de cualquier evidencia. Si observas información ajena, detén la prueba y comunica el hallazgo sin copiar los registros.

## Límites de la beta

| Área | Medida aplicada | Verificación sugerida |
| --- | --- | --- |
| GitHub Pages | Publica el cliente, el escenario sintético y los manuales. Los favoritos del visitante se conservan en su navegador. | Revisar el artefacto generado y abrir la demostración en una sesión limpia. |
| Cuentas | Argon2id y sesiones revocables. La base conserva una huella del identificador de sesión. | Confirmar que cerrar sesión o cambiar permisos invalide la sesión correspondiente. |
| Navegador | Cookie `HttpOnly` y `SameSite=Lax`. El atributo `Secure` depende del origen HTTPS. La aplicación comprueba origen y exige `X-CSRF-Token` en escrituras de sesión. | Probar acceso denegado con cuentas de prueba y revisar la configuración de `PUBLIC_ORIGIN`. |
| Geolocalización | El pasajero calcula cercanía localmente. El conductor decide enviar una ubicación puntual durante un trayecto autorizado. La difusión pública de esas posiciones está desactivada por defecto. | Comprobar que denegar el permiso permite la consulta manual y que retirar autorización retira la posición de la consulta vigente. |
| Operación | Control por roles, límites de solicitudes por proceso y registro de eventos. | Revisar el alcance de cada empresa, la caducidad de sesión y la gestión de incidentes. |

## Procedimiento de mantenimiento

1. Trabaja en un entorno aislado. Usa cuentas de prueba y una base dedicada. Guarda credenciales fuera del código, las imágenes, los informes y los archivos de configuración versionados. Conserva vacíos los campos sensibles de `.env.example`.
2. Ejecuta `python -m pip_audit -r requirements.txt` al revisar dependencias. Verifica también el entorno instalado con `python -m pip_audit --local --skip-editable`. Actualiza los componentes afectados y repite las pruebas de regresión. Revisa por separado Leaflet y las imágenes de contenedor.
3. Si se filtra una credencial, revócala en su emisor y reemplázala. Evalúa las sesiones activas, los registros, los artefactos y los respaldos afectados. Documenta el alcance y conserva la evidencia en un canal restringido.
4. Reproduce el defecto con datos ficticios, agrega una prueba, aplica la corrección y repite los controles. Publica un resumen prudente en el [historial](CHANGELOG.md) cuando exista una versión corregida.
5. Comprueba los [respaldos y la restauración](docs/manuals/05-base-datos.md) en un destino aislado. Revisa la [conservación](docs/legal/conservacion.md) antes de programar tareas de eliminación.

Antes de un piloto con personas, revisa la [lista de verificación jurídica](docs/legal/verificacion.md), la autorización del operador, la protección de los respaldos, la terminación HTTPS y la coordinación de límites de acceso entre instancias. El [manual de pruebas](docs/manuals/06-calidad.md) describe el alcance de la evidencia técnica.
