# Manual de despliegue y mantenimiento

**Propósito** Publicar la demostración, operar la instalación local y recuperar una versión reproducible.  
**Para quién** Responsables de mantenimiento y DevOps.

## Alojamiento público

GitHub Pages aloja la demostración y MkDocs bajo el repositorio del proyecto. El artefacto contiene el cliente, los datos sintéticos preparados en Python y la documentación. El servicio público es de lectura. Las cuentas, escrituras, PostgreSQL y WebSockets se ejecutan en una instancia local o en pruebas controladas.

![Despliegue público y entorno local](../diagrams/11-despliegue.svg)

## Preparar una publicación

1. En una copia limpia revisa que la versión, los datos sintéticos y los manuales describan la misma entrega. Comprueba que el árbol versionado no contenga `.env`, respaldos con información, tokens, exportaciones personales ni credenciales.
2. Ejecuta Ruff, MyPy, pytest, la exportación sintética y el build estricto de MkDocs.
3. Publica el cambio a GitHub después de revisar el diff. Verifica el flujo en la [pestaña Actions](https://github.com/ccardonac/MOVICALDAS/actions) y el resultado de cada trabajo.
4. Abre la [demostración](https://ccardonac.github.io/MOVICALDAS/) y la [documentación](https://ccardonac.github.io/MOVICALDAS/docs/). Comprueba HTTPS, imágenes, datos, navegación directa a páginas de ayuda y funcionamiento móvil.
5. Registra el commit, la fecha, los resultados y la revisión de versión. Conserva el identificador de la ejecución para reproducción y diagnóstico.

GitHub Pages publica mediante un artefacto estático. La comprobación en remoto incluye rutas bajo el prefijo `/MOVICALDAS/`, archivos de datos y la ausencia de endpoints de administración en el árbol público.

## Instalación de servicio con Docker

Prepara `.env` con un `POSTGRES_PASSWORD` aleatorio alfanumérico antes de iniciar por primera vez. Revisa el [manual de instalación](03-instalacion.md) para la configuración de desarrollo.

```bash
docker compose up --build -d --wait
docker compose ps
docker compose logs --tail=100
```

Desde la instancia comprueba `GET /api/health` y `GET /api/v1/status`, lectura del catálogo, conexión a PostgreSQL y habilitación de PostGIS. Para una prueba controlada de cuenta configura el origen de desarrollo y credenciales aisladas. Si alguna instalación futura usa un proxy HTTPS, conserva el host esperado, permite el upgrade del WebSocket, verifica el origen externo y conserva restringida la publicación de posiciones reales. Esta beta autoriza GitHub Pages como destino público.

## Monitoreo y operación

| Señal | Verificación y respuesta |
| --- | --- |
| Compilación o despliegue fallido | Abre el trabajo que falló y lee el mensaje inicial. Comprueba dependencias, rutas, entorno y permisos del flujo. |
| Estado del mapa | Comprueba que el proveedor entregue teselas y que las rutas de datos respondan dentro del subdirectorio de Pages. |
| Servicio local | Revisa estado del proceso, conectividad de base, cambios de esquema, sesgos de reloj y desconexiones. |
| Seguridad y privacidad | Revisa dependencias y rotación de credenciales de prueba. Confirma acceso por rol y la vigencia del origen y del consentimiento. |
| Conservación y respaldo | Aplica el mantenimiento según los plazos definidos y valida la restauración en otra base. Los volúmenes por sí solos no reemplazan un respaldo. |

## Retención y recuperación

Planifica la copia en un directorio privado a una frecuencia coherente con la pérdida máxima de datos tolerable. Conserva el manifiesto de integridad y comprueba la restauración en un destino vacío. Registra evidencia de la restauración, las versiones y los tiempos. El [manual de base de datos](05-base-datos.md) detalla el procedimiento.

Para automatizar las copias de PostgreSQL en el entorno local puedes añadir el servicio opcional `backup`. Desde la raíz del repositorio, con la configuración de Compose ya revisada, ejecuta estos comandos.

```bash
docker compose -f docker-compose.yml -f deployment/backup.compose.yml up -d --build
docker compose -f docker-compose.yml -f deployment/backup.compose.yml logs backup
```

Tras cada copia correcta, el servicio espera 24 horas. Ante un fallo, espera 15 minutos y vuelve a intentar la operación. Comprueba que existan el archivo `.dump` y su manifiesto `.dump.json` en el volumen de copias. Replica las copias verificadas en un almacenamiento protegido fuera del equipo y aplica una política de rotación.

Para aplicar la retención ejecuta `python -m movicaldas.bootstrap purge` en el entorno correcto. El comando elimina sesiones y recuperaciones vencidas, posiciones anteriores a `GPS_RETENTION_DAYS` y eventos de auditoría con más de 90 días de antigüedad. Verifica primero los plazos aplicables y el respaldo. Comprueba que una restauración no reincorpore datos que debieron suprimirse.

## Actualización y rollback

Registra primero el commit aprobado y el estado de las migraciones. Para recuperar Pages, revierte el cambio defectuoso en la rama de publicación y deja que el mismo proceso construya y despliegue el estado anterior. Verifica URL, recursos y documentación tras la ejecución. Los datos estáticos se pueden regenerar desde código, versión de dependencias y semilla.

En el servidor local, cierra la ventana de escritura antes de cambios con riesgo de esquema. Conserva la copia validada, aplica una migración correctiva o restaura en un entorno apartado. Valida integridad y pruebas de operación antes de sustituir un almacén utilizado. Guarda la copia previa hasta cerrar la verificación.

## Referencias

- GitHub. (s. f.). [Using custom workflows with GitHub Pages](https://docs.github.com/en/pages/getting-started-with-github-pages/using-custom-workflows-with-github-pages).
- Docker. (s. f.). [Docker Compose](https://docs.docker.com/compose/).
- MkDocs. (s. f.). [Deploying your docs](https://www.mkdocs.org/user-guide/deploying-your-docs/).
