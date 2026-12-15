#!/usr/bin/env bash
set -euo pipefail
umask 027
cd -- "$(dirname -- "${BASH_SOURCE[0]}")"

gid=${PYTHON_LOG_GID:-10001}
if [[ ! $gid =~ ^[1-9][0-9]{0,9}$ ]] || (( gid > 4294967294 )); then
    echo 'PYTHON_LOG_GID debe ser un GID numérico distinto de cero.' >&2
    exit 1
fi

dirs=(data/logs/api data/logs/script)
for path in data data/logs "${dirs[@]}"; do
    if [[ -L "$path" || ( -e "$path" && ! -d "$path" ) ]]; then
        printf 'Ruta de logs no válida: %s\n' "$path" >&2
        exit 1
    fi
done

mkdir -p "${dirs[@]}"
if ! chgrp "$gid" "${dirs[@]}"; then
    if [[ "$(uname -s)" != Linux || ! -t 0 ]]; then
        echo 'No se pudo asignar el grupo; consulta la sección de permisos del README.' >&2
        exit 1
    fi
    sudo chgrp "$gid" "${dirs[@]}"
fi
chmod 2770 "${dirs[@]}"
printf 'Directorios listos: %s\n' "${dirs[*]}"
