#!/usr/bin/env bash
# Start the site. Development server by default; set APP_ENV=production to use gunicorn.
set -euo pipefail
cd "$(dirname "$0")/.."
PORT="${PORT:-8000}"
[ -f data/ilp.sqlite3 ] && python3 manage.py backup_db >/dev/null 2>&1 || true   # safety copy before migrating
python3 manage.py migrate --noinput
if [ "${APP_ENV:-development}" = "production" ]; then
  python3 manage.py collectstatic --noinput >/dev/null
  exec gunicorn ilp_site.wsgi:application --bind "0.0.0.0:${PORT}" --workers 1 --threads 4 --timeout 30
else
  exec python3 manage.py runserver "0.0.0.0:${PORT}"
fi
