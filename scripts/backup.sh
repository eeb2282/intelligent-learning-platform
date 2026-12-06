#!/usr/bin/env bash
# Back up the learning records to data/backups/ (safe while the site is running). Owner-only files.
# Options are passed through, e.g.  scripts/backup.sh --keep 30
set -euo pipefail
cd "$(dirname "$0")/.."
umask 077
PY=python3; [ -x .venv/bin/python ] && PY=.venv/bin/python
"$PY" manage.py backup_db "$@"
