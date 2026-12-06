#!/usr/bin/env bash
# Serve the site from this Mac to the family's iPhone/iPad on the SAME home Wi-Fi.
# DEBUG is off; a private secret key is created once in data/ (never committed).
# Stop with Ctrl+C. Nothing is published to the internet: do NOT port-forward this to the router.
set -euo pipefail
cd "$(dirname "$0")/.."
umask 077                       # everything this script creates is owner-only
PORT="${PORT:-8000}"
mkdir -p data && chmod 700 data
[ -f data/.secret_key ] || python3 -c "import secrets; print(secrets.token_urlsafe(50))" > data/.secret_key
chmod 600 data/.secret_key
IP="$(ipconfig getifaddr en0 2>/dev/null || ipconfig getifaddr en1 2>/dev/null || hostname -I 2>/dev/null | awk '{print $1}')"
HOST="$(scutil --get LocalHostName 2>/dev/null || hostname -s)"
if [ -z "${IP}" ]; then echo "Could not find this computer's Wi-Fi address. Is Wi-Fi on?"; exit 1; fi
# Safety: only serve on a private (home) address. A public address would expose the children's records.
case "${IP}" in
  10.*|192.168.*|172.1[6-9].*|172.2[0-9].*|172.3[0-1].*|169.254.*) ;;
  *) if [ "${ILP_ALLOW_PUBLIC_IP:-0}" != "1" ]; then
       echo "Refusing to start: ${IP} is not a private home-network address (is this a hotspot or public network?)."; exit 1
     fi ;;
esac
export APP_ENV=local DEBUG=false LOCAL_NETWORK=true SECRET_KEY="$(cat data/.secret_key)"
export ALLOWED_HOSTS="localhost,127.0.0.1,${IP},${HOST}.local"
export CSRF_TRUSTED_ORIGINS="http://${IP}:${PORT},http://${HOST}.local:${PORT},http://localhost:${PORT},http://127.0.0.1:${PORT}"
# Daily safety copy before migrating (skipped if one from the last day exists). A failure is reported, not hidden.
if [ -f data/ilp.sqlite3 ]; then
  python3 manage.py backup_db --daily || echo "WARNING: automatic backup failed; see the message above."
fi
python3 manage.py migrate --noinput
[ -f data/ilp.sqlite3 ] && chmod 600 data/ilp.sqlite3*
echo ""
echo "  On this Mac:            http://localhost:${PORT}"
echo "  On iPhone / iPad:       http://${IP}:${PORT}   (same Wi-Fi)"
echo "                     or   http://${HOST}.local:${PORT}"
echo "  Home Wi-Fi only; traffic is not encrypted (HTTP). Use a strong Wi-Fi password."
echo ""
exec python3 manage.py runserver --insecure --noreload "0.0.0.0:${PORT}"
