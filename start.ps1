Set-Location $PSScriptRoot
if (-not (Test-Path ".\.venv\Scripts\python.exe")) {
    $py313 = Get-Command "C:\Program Files\Python313\python.exe" -ErrorAction SilentlyContinue
    if ($py313) {
        & $py313.Source -m venv .venv
    } else {
        py -3.13 -m venv .venv
        if ($LASTEXITCODE -ne 0) { py -m venv .venv }
    }
    .\.venv\Scripts\python.exe -m pip install -r requirements.txt
}
Write-Host "Starting Echo Intelligence 360..." -ForegroundColor Cyan
Write-Host "Home Gateway:      http://127.0.0.1:8000/home" -ForegroundColor Cyan
Write-Host "Employee Portal:   http://127.0.0.1:8000/user" -ForegroundColor Green
Write-Host "Admin Console:     http://127.0.0.1:8000/admin" -ForegroundColor Yellow
.\.venv\Scripts\python.exe -m uvicorn app:app --host 127.0.0.1 --port 8000
