#!/usr/bin/env sh
# Safe production build step for Render Free / PaaS hosts.
# Materializes & validates ORBIT_PG_CA from ORBIT_PG_CA_PEM BEFORE collectstatic.
# Intentionally does NOT run migrate, flush, seed, or content import automatically.
set -eu

python -m pip install --upgrade pip
python -m pip install -r requirements-production.txt

if [ -n "${ORBIT_PG_CA_PEM:-}" ] || [ -n "${ORBIT_PG_CA:-}" ]; then
    ORBIT_PG_CA="$(python -m config.pg_ca)"
    export ORBIT_PG_CA
fi

python manage.py collectstatic --noinput
