# Windows: back up the learning records to data\backups\ (safe while the site is running).
$ErrorActionPreference = "Stop"
Set-Location (Join-Path $PSScriptRoot "..")
& .\.venv\Scripts\python.exe manage.py backup_db @args
# Restrict the data folder (database + backups) to the current Windows user.
$data = (Resolve-Path "data").Path
icacls $data /inheritance:r /grant:r "$($env:USERNAME):(OI)(CI)F" | Out-Null
