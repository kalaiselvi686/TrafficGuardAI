# Launch both independent TrafficGuard AI services locally in separate PowerShell windows
$root = Split-Path -Parent $MyInvocation.MyCommand.Path

Write-Host "Starting Flask AI Microservice on http://127.0.0.1:5000 ..." -ForegroundColor Cyan
Start-Process powershell -ArgumentList "-NoExit", "-Command", "cd '$root\flask_ai_service'; python app.py"

Start-Sleep -Seconds 2

Write-Host "Starting Django Main Web App on http://127.0.0.1:8000 ..." -ForegroundColor Green
Start-Process powershell -ArgumentList "-NoExit", "-Command", "cd '$root\django_app'; python manage.py runserver 127.0.0.1:8000"

Write-Host ""
Write-Host "TrafficGuard AI is starting!" -ForegroundColor Yellow
Write-Host "  Django Dashboard : http://127.0.0.1:8000"
Write-Host "  Django Admin     : http://127.0.0.1:8000/admin/"
Write-Host "  Flask AI Health  : http://127.0.0.1:5000/api/health"
