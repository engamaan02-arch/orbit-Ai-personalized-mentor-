#!/usr/bin/env sh
# Production WSGI startup script for Render Free (512 MB RAM safe defaults).
# Writes public PostgreSQL root CA PEM from env var to an owner-only file when set.
set -eu

if [ -n "${ORBIT_PG_CA_PEM:-}" ] && [ -z "${ORBIT_PG_CA:-}" ]; then
    CA_PATH="/tmp/orbit-pg-ca.crt"
    umask 077
    python -c 'import os, pathlib; pathlib.Path("/tmp/orbit-pg-ca.crt").write_text(os.environ["ORBIT_PG_CA_PEM"].replace("\\n", "\n").strip() + "\n", encoding="utf-8")'
    chmod 600 "$CA_PATH"
    export ORBIT_PG_CA="$CA_PATH"
fi

# Note: Free instances have 512 MB RAM — keep 1 worker x 4 threads by default.
exec gunicorn config.wsgi:application \
    --bind "0.0.0.0:${PORT:-8000}" \
    --workers "${WEB_CONCURRENCY:-1}" \
    --threads "${GUNICORN_THREADS:-4}" \
    --timeout "${GUNICORN_TIMEOUT:-60}" \
    --access-logfile - \
    --error-logfile -
