#!/usr/bin/env bash
# Script de construcción para Render (también sirve para cualquier hosting con Python).
set -o errexit
pip install --upgrade pip
pip install -r requirements.txt
python manage.py collectstatic --noinput
python manage.py migrate --noinput
python manage.py seed_curriculum          # áreas y competencias base (idempotente)
python manage.py ensure_superadmin        # solo si DJANGO_SUPERUSER_* están definidas
if [ -n "${DEMO_PASSWORD:-}" ]; then
  python manage.py seed_demo --password "$DEMO_PASSWORD"   # datos ficticios para el evaluador
fi
