# Plantilla Docker para Python

Base oficial Python sobre Debian Trixie slim para APIs o scripts; la base no incluye un framework, Java ni compiladores. `compose.yaml` extiende la misma base con `dockerfile_inline` donde hace falta. Los ejemplos usan el UID/GID `10001:10001`, código y configuración de solo lectura, `cap_drop: [ALL]`, `no-new-privileges` y un `/tmp` temporal.

## Prueba local

En macOS, antes de ejecutar `setup.sh`, exporta un grupo local no privilegiado:

```bash
export PYTHON_LOG_GID="$(id -g)"
```

Para construir desde una etiqueta local, usa un builder con driver `docker` (`docker buildx ls` muestra el driver). En el entorno Kiri probado, ejecuta `export DOCKER_CONTEXT=default BUILDX_BUILDER=default` antes de construir. Si usas un builder `docker-container`, otra opción es usar una base publicada, accesible desde el builder y el daemon: descarga la imagen con `docker pull` y exporta su referencia en `PYTHON_BASE_IMAGE`.

```bash
export PYTHON_VERSION=3.12   # También: 3.11 y 3.14
bash setup.sh
docker build --pull --build-arg PYTHON_VERSION="$PYTHON_VERSION" \
  -f python.Dockerfile -t "python-base:${PYTHON_VERSION}-trixie" .
docker compose up --build --wait api
curl --fail "http://127.0.0.1:${API_PORT:-8000}/health"
docker compose run --rm script
```

El ejemplo de API solo publica en `127.0.0.1` (ajusta `API_PORT` si `8000` está ocupado). El script es una tarea de una sola ejecución, sin puerto ni reinicio automático. Para un worker persistente, cambia `command` por su módulo o script y configura el reinicio según el servicio.

**Permisos:** en Docker Linux sin remapeo, `setup.sh` usa el GID `10001` por defecto y, si hace falta, solicita `sudo` solo para asignar el grupo de los dos directorios de logs. En macOS o con un GID distinto, exporta `PYTHON_LOG_GID` tanto para `setup.sh` como para Compose. Si el daemon es remoto, los bind mounts deben existir en su host; con Docker rootless o `userns-remap`, comprueba el mapeo de permisos antes de desplegar. No uses `chmod 777`.

## Logs

Cada servicio escribe en `data/logs/<servicio>/app.log` mediante `data/logging.json`; ese mismo log se envía a stdout. El archivo rota a 10 MiB con tres copias. `docker compose logs api` muestra la salida capturada por Docker, que también tiene rotación. Ejecuta `setup.sh` de nuevo cuando prepares otro host; no borra los archivos de log.

Si restauras un `app.log` desde otro host, `setup.sh` no modifica ese archivo. Con el servicio detenido, y después de verificar que es un archivo regular y no un enlace, dale permisos de escritura al grupo configurado, sin truncar el contenido. Por ejemplo, para la API (usa `sudo` solo si el archivo o el grupo lo requiere):

```bash
chgrp "${PYTHON_LOG_GID:-10001}" data/logs/api/app.log
chmod 660 data/logs/api/app.log
```

Usa un solo proceso y una sola instancia por archivo con `RotatingFileHandler`; para varios workers o réplicas, usa stdout y un colector, o configura un archivo por proceso. Si tu aplicación no carga `data/logging.json`, solo se capturará stdout/stderr mediante Docker a menos que configures su propio logger. Evita registrar contraseñas, tokens o datos sensibles.

## Adaptar un proyecto

- **FastAPI:** cambia `api:app` y las dependencias del ejemplo. Actualiza el `healthcheck` para apuntar a la ruta real. **Flask:** instala Gunicorn y sustituye el comando por `python -m gunicorn -b 0.0.0.0:8000 modulo:app`; configura sus logs por separado.
- **Scripts:** sustituye `job.py`; si necesitas dependencias, añade al servicio un `build` como el de `api` y elimina `image` y `pull_policy: never` del ejemplo. Para crear otro servicio, usa su propio `data/logs/<servicio>` y agrégalo a `setup.sh`.
- **Extender:** instala paquetes específicos en `dockerfile_inline` durante el build y termina con `USER 10001:10001`. Para extensiones compiladas, usa etapas de build y runtime de la misma versión y conserva solo las librerías necesarias. Habilita explícitamente en `.dockerignore` cualquier archivo adicional del que dependa el build; no incluyas secretos en el contexto, en `ARG` ni en la imagen.
- **Producción:** valida permisos, puertos y dependencias por servicio. Usa imágenes por digest y dependencias bloqueadas, escanea ambas y reconstruye periódicamente con parches. Para `babel` y `sync-pword`, valida Java/JDBC sobre Debian antes de migrar; para `sync-pword`, confirma además el comando real de arranque.

Pruebas de configuración: `python3 -B -m unittest discover -s tests -v`.
