$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $MyInvocation.MyCommand.Path
$prod = Join-Path $root "prod"
$backend = Join-Path $root "backend"

Write-Host "Проверяю ML-сервис..." -ForegroundColor Cyan
$mlReady = $false
try {
    $health = Invoke-RestMethod -Uri "http://127.0.0.1:8000/health" -TimeoutSec 2
    if ($health.status -eq "ok") { $mlReady = $true }
} catch {}

if (-not $mlReady) {
    $candidates = @(
        (Join-Path $prod ".venv\Scripts\python.exe"),
        (Join-Path $prod "venv\Scripts\python.exe"),
        (Join-Path $root "venv\Scripts\python.exe"),
        (Join-Path $root ".venv\Scripts\python.exe")
    )
    $systemPython = Get-Command python -ErrorAction SilentlyContinue
    if ($systemPython) { $candidates += $systemPython.Source }

    $pythonExe = $null
    foreach ($candidate in $candidates) {
        if (Test-Path $candidate) {
            & $candidate -c "import fastapi, uvicorn" 2>$null
            if ($LASTEXITCODE -eq 0) { $pythonExe = $candidate; break }
        }
    }

    if (-not $pythonExe) {
        Write-Host "Не найден Python с установленными fastapi и uvicorn." -ForegroundColor Red
        Write-Host "Открой PowerShell в папке prod и выполни: python -m pip install -r requirements.txt"
        exit 1
    }

    Write-Host "Запускаю ML API в отдельном окне..." -ForegroundColor Yellow
    $command = "Set-Location -LiteralPath '$prod'; & '$pythonExe' -m uvicorn api:app --host 127.0.0.1 --port 8000"
    Start-Process -FilePath "powershell.exe" -ArgumentList @("-NoExit", "-ExecutionPolicy", "Bypass", "-Command", $command)

    $mlReady = $false
    for ($i = 0; $i -lt 30; $i++) {
        Start-Sleep -Seconds 2
        try {
            $health = Invoke-RestMethod -Uri "http://127.0.0.1:8000/health" -TimeoutSec 2
            if ($health.status -eq "ok") { $mlReady = $true; break }
        } catch {}
    }
}

if (-not $mlReady) {
    Write-Host "ML API не запустился. Проверь окно Python." -ForegroundColor Red
    exit 1
}

Write-Host "ML API доступен: http://127.0.0.1:8000/docs" -ForegroundColor Green
Write-Host "Запускаю Backend..." -ForegroundColor Cyan
Set-Location -LiteralPath $backend
& .\mvnw.cmd spring-boot:run
