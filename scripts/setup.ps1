# Windows setup (PowerShell). Run from the project folder:  powershell -ExecutionPolicy Bypass -File scripts\setup.ps1
$ErrorActionPreference = "Stop"
Set-Location (Join-Path $PSScriptRoot "..")
if (-not (Test-Path ".venv")) { py -3 -m venv .venv }
& .\.venv\Scripts\python.exe -m pip install -r requirements.txt
& .\.venv\Scripts\python.exe manage.py migrate --noinput
& .\.venv\Scripts\python.exe manage.py collectstatic --noinput | Out-Null
& .\.venv\Scripts\python.exe manage.py seed_demo
Write-Host "Setup complete. Start the site with: powershell -ExecutionPolicy Bypass -File scripts\run.ps1"
