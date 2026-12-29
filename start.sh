#!/usr/bin/env sh
# Production WSGI startup script for Render Free (512 MB RAM safe defaults).
# Materializes & validates ORBIT_PG_CA via the shared config.pg_ca helper.
set -eu

if [ -n "${ORBIT_PG_CA_PEM:-}" ] || [ -n "${ORBIT_PG_CA:-}" ]; then
    ORBIT_PG_CA="$(python -m config.pg_ca)"
    export ORBIT_PG_CA
fi

# Note: Free instances have 512 MB RAM — keep 1 worker x 4 threads by default.
exec gunicorn config.wsgi:application \
    --bind "0.0.0.0:${PORT:-8000}" \
    --workers "${WEB_CONCURRENCY:-1}" \
    --threads "${GUNICORN_THREADS:-4}" \
    --timeout "${GUNICORN_TIMEOUT:-60}" \
    --access-logfile - \
    --error-logfile -
