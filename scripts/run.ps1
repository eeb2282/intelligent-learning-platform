# Windows: start the site at http://localhost:8000 (Ctrl+C to stop).
$ErrorActionPreference = "Stop"
Set-Location (Join-Path $PSScriptRoot "..")
$port = if ($env:PORT) { $env:PORT } else { "8000" }
if (Test-Path "data\ilp.sqlite3") { & .\.venv\Scripts\python.exe manage.py backup_db | Out-Null }   # safety copy before migrating
& .\.venv\Scripts\python.exe manage.py migrate --noinput
& .\.venv\Scripts\python.exe manage.py runserver "127.0.0.1:$port"
