# Windows: back up the learning records to data\backups\ (safe while the site is running).
$ErrorActionPreference = "Stop"
Set-Location (Join-Path $PSScriptRoot "..")
& .\.venv\Scripts\python.exe manage.py backup_db @args
