$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $MyInvocation.MyCommand.Path
$prod = Join-Path $root "prod"
$backend = Join-Path $root "backend"
$requiredApiVersion = "1.2.0"

Write-Host "Проверяю локальную ML-модель..." -ForegroundColor Cyan
$modelPath = Join-Path $prod "models\category_model.joblib"
if (-not (Test-Path $modelPath)) {
    Write-Host "Не найдена модель: $modelPath" -ForegroundColor Red
    Write-Host "Один раз запусти обучение: python train_model.py (из папки prod)." -ForegroundColor Yellow
    exit 1
}

Write-Host "Освобождаю порт ML API от старой версии сервиса..." -ForegroundColor Cyan
$listeners = @(Get-NetTCPConnection -LocalPort 8000 -State Listen -ErrorAction SilentlyContinue)
foreach ($listener in ($listeners | Sort-Object -Property OwningProcess -Unique)) {
    $processId = [int]$listener.OwningProcess
    $processInfo = Get-CimInstance Win32_Process -Filter "ProcessId = $processId" -ErrorAction SilentlyContinue
    if ($processInfo -and $processInfo.CommandLine -match "uvicorn\s+api:app") {
        Stop-Process -Id $processId -Force
        Write-Host "Остановлен старый ML API (PID $processId)." -ForegroundColor Yellow
    }
    else {
        Write-Host "Порт 8000 занят другим приложением (PID $processId). Останови его и повтори запуск." -ForegroundColor Red
        exit 1
    }
}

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
        & $candidate -c "import fastapi, uvicorn, pandas, sklearn, joblib, torch, transformers, vaderSentiment" 2>$null
        if ($LASTEXITCODE -eq 0) { $pythonExe = $candidate; break }
    }
}

if (-not $pythonExe) {
    Write-Host "Не найден Python со всеми ML-зависимостями." -ForegroundColor Red
    Write-Host "Установи зависимости: python -m pip install -r requirements.txt (из папки prod)." -ForegroundColor Yellow
    exit 1
}

Write-Host "Запускаю актуальный ML API..." -ForegroundColor Yellow
$command = "Set-Location -LiteralPath '$prod'; & '$pythonExe' -m uvicorn api:app --host 127.0.0.1 --port 8000"
Start-Process -FilePath "powershell.exe" -ArgumentList @("-NoExit", "-ExecutionPolicy", "Bypass", "-Command", $command)

$mlReady = $false
for ($i = 0; $i -lt 45; $i++) {
    Start-Sleep -Seconds 2
    try {
        $health = Invoke-RestMethod -Uri "http://127.0.0.1:8000/health" -TimeoutSec 2
        if ($health.status -eq "ok" -and $health.api_version -eq $requiredApiVersion) {
            $mlReady = $true
            break
        }
    } catch {}
}

if (-not $mlReady) {
    Write-Host "Актуальный ML API не запустился. Проверь окно Python." -ForegroundColor Red
    exit 1
}

Write-Host "ML API $requiredApiVersion доступен: http://127.0.0.1:8000/docs" -ForegroundColor Green
Write-Host "Запускаю Backend..." -ForegroundColor Cyan
Set-Location -LiteralPath $backend

# Запрашиваем пароль PostgreSQL безопасно, если он ещё не задан в окружении.
# Пароль не сохраняется в файлах и передаётся только процессу Maven/Java.
if ([string]::IsNullOrWhiteSpace($env:DB_PASSWORD)) {
    $dbUser = $env:DB_USERNAME
    if ([string]::IsNullOrWhiteSpace($dbUser)) { $dbUser = "postgres" }

    $securePassword = Read-Host "Введите пароль PostgreSQL для пользователя '$dbUser'" -AsSecureString
    if ($securePassword.Length -eq 0) {
        Write-Host "Пароль не введён. Backend не запущен." -ForegroundColor Red
        exit 1
    }

    $passwordPointer = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($securePassword)
    try {
        $env:DB_PASSWORD = [Runtime.InteropServices.Marshal]::PtrToStringBSTR($passwordPointer)
    }
    finally {
        [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($passwordPointer)
    }
}

try {
    & .\mvnw.cmd spring-boot:run
}
finally {
    Remove-Item Env:DB_PASSWORD -ErrorAction SilentlyContinue
}
