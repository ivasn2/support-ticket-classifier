# Run from the repository root after starting the ML API and Backend.
# Sends UTF-8 JSON bytes and configures the Windows console for UTF-8.
$ErrorActionPreference = "Stop"
try { chcp 65001 | Out-Null } catch {}
$utf8 = New-Object System.Text.UTF8Encoding($false)
[Console]::InputEncoding = $utf8
[Console]::OutputEncoding = $utf8
$OutputEncoding = $utf8
$ticket = @{
    title = "Приложение вылетает при запуске"
    description = "После запуска приложение постоянно закрывается. Невозможно работать."
    criticality = "HIGH"
}
$json = $ticket | ConvertTo-Json -Compress
$body = $utf8.GetBytes($json)
Write-Host "Создаю тестовое обращение (UTF-8)..." -ForegroundColor Cyan
$created = Invoke-RestMethod -Uri "http://localhost:8080/tickets" -Method POST -ContentType "application/json; charset=utf-8" -Body $body
Write-Host "`nСозданное обращение:" -ForegroundColor Green
$created | ConvertTo-Json -Depth 8
Write-Host "`nПроверяю чтение из Backend/БД:" -ForegroundColor Cyan
$saved = Invoke-RestMethod -Uri "http://localhost:8080/tickets/$($created.id)" -Method GET -ContentType "application/json; charset=utf-8"
$saved | ConvertTo-Json -Depth 8
if ($saved.title -ne $ticket.title -or $saved.description -ne $ticket.description) { throw "UTF-8 round-trip check failed: text changed between POST and GET." }
if (-not $saved.category -or -not $saved.priority -or -not $saved.sentiment) { throw "Ticket was saved, but ML classification fields are missing." }
Write-Host "`nSUCCESS: Russian text survived POST -> PostgreSQL -> GET, and ML fields are populated." -ForegroundColor Green
