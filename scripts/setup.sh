#!/usr/bin/env bash
# One-time / idempotent setup: install free dependencies, build the database, create demo data.
set -euo pipefail
cd "$(dirname "$0")/.."
python3 -m pip install -r requirements.txt
python3 manage.py makemigrations accounts learning --noinput   # no-op once migrations are committed
python3 manage.py migrate --noinput
python3 manage.py collectstatic --noinput >/dev/null
python3 manage.py seed_demo
