Set-Location $PSScriptRoot
if (-not (Test-Path ".\.venv\Scripts\python.exe")) {
    py -m venv .venv
    .\.venv\Scripts\python.exe -m pip install -r requirements.txt
}
Write-Host "Starting Echo Intelligence 360..." -ForegroundColor Cyan
Write-Host "Home Gateway:      http://127.0.0.1:8000/home" -ForegroundColor Cyan
Write-Host "Employee Portal:   http://127.0.0.1:8000/user" -ForegroundColor Green
Write-Host "Admin Console:     http://127.0.0.1:8000/admin" -ForegroundColor Yellow
.\.venv\Scripts\python.exe -m uvicorn server:app --host 127.0.0.1 --port 8000
