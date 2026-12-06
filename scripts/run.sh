#!/usr/bin/env bash
# Start the site. Development server by default; set APP_ENV=production to use gunicorn.
set -euo pipefail
cd "$(dirname "$0")/.."
umask 077                       # records and backups created by the site are owner-only
PORT="${PORT:-8000}"
mkdir -p data && chmod 700 data
if [ -f data/ilp.sqlite3 ]; then   # daily safety copy before migrating (once per day, failures are shown)
  python3 manage.py backup_db --daily || echo "WARNING: automatic backup failed; see the message above."
fi
python3 manage.py migrate --noinput
[ -f data/ilp.sqlite3 ] && chmod 600 data/ilp.sqlite3*
if [ "${APP_ENV:-development}" = "production" ]; then
  python3 manage.py collectstatic --noinput >/dev/null
  # One worker: the failed-login counters live in process memory (see docs/SECURITY_PRIVACY.md).
  exec gunicorn ilp_site.wsgi:application --bind "0.0.0.0:${PORT}" --workers 1 --threads 4 --timeout 30
else
  exec python3 manage.py runserver "0.0.0.0:${PORT}"
fi
