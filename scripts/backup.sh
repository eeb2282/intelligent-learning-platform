#!/usr/bin/env bash
# Back up the learning records to data/backups/ (safe while the site is running).
set -euo pipefail
cd "$(dirname "$0")/.."
PY=python3; [ -x .venv/bin/python ] && PY=.venv/bin/python
"$PY" manage.py backup_db "$@"
