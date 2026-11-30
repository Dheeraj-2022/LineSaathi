# LineSaathi local development: backend (FastAPI, :8000) + frontend (Vite, :5173) in two windows.
# First run installs dependencies. Usage:  .\start-dev.ps1   (add -Reset to wipe local demo data)
param([switch]$Reset)
$root = $PSScriptRoot
$backend = Join-Path $root "backend"
$frontend = Join-Path $root "frontend"

if (-not (Test-Path "$backend\.venv")) {
    Write-Host "Creating Python venv (needs uv or Python 3.11+)..."
    if (Get-Command uv -ErrorAction SilentlyContinue) { uv venv "$backend\.venv" --python 3.11; uv pip install --python "$backend\.venv" -r "$backend\requirements.txt" -r "$backend\requirements-dev.txt" }
    else { py -3.11 -m venv "$backend\.venv"; & "$backend\.venv\Scripts\pip.exe" install -r "$backend\requirements.txt" -r "$backend\requirements-dev.txt" }
}
if (-not (Test-Path "$backend\.env")) { Copy-Item "$backend\.env.example" "$backend\.env" }
if (-not (Test-Path "$frontend\node_modules")) { Push-Location $frontend; npm install; Pop-Location }
if ($Reset -and (Test-Path "$backend\data\localstore.json")) { Remove-Item "$backend\data\localstore.json"; Write-Host "Local demo data reset." }

Start-Process powershell -ArgumentList "-NoExit", "-Command", "Set-Location '$backend'; .\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000"
Start-Process powershell -ArgumentList "-NoExit", "-Command", "Set-Location '$frontend'; npm run dev"
Write-Host ""
Write-Host "LineSaathi: http://localhost:5173   (API docs: http://127.0.0.1:8000/docs)"
Write-Host "Demo login: ravi@demo.linesaathi.in / LineSaathi@2026  (see README for all roles)"
