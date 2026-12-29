#!/usr/bin/env sh
# Safe production build step for Render Free / PaaS hosts.
# Intentionally does NOT run migrate, flush, seed, or content import automatically.
set -eu

python -m pip install --upgrade pip
python -m pip install -r requirements-production.txt
python manage.py collectstatic --noinput
