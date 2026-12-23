# Run from the repository root after starting the ML API and Backend.
# ASCII-only source keeps this script safe in Windows PowerShell 5.1.
$ErrorActionPreference = "Stop"
try { chcp 65001 | Out-Null } catch {}
$utf8 = New-Object System.Text.UTF8Encoding($false)
[Console]::InputEncoding = $utf8
[Console]::OutputEncoding = $utf8
$OutputEncoding = $utf8
$ticket = '{"title":"\u041f\u0440\u0438\u043b\u043e\u0436\u0435\u043d\u0438\u0435 \u0432\u044b\u043b\u0435\u0442\u0430\u0435\u0442 \u043f\u0440\u0438 \u0437\u0430\u043f\u0443\u0441\u043a\u0435","description":"\u041f\u043e\u0441\u043b\u0435 \u0437\u0430\u043f\u0443\u0441\u043a\u0430 \u043f\u0440\u0438\u043b\u043e\u0436\u0435\u043d\u0438\u0435 \u043f\u043e\u0441\u0442\u043e\u044f\u043d\u043d\u043e \u0437\u0430\u043a\u0440\u044b\u0432\u0430\u0435\u0442\u0441\u044f. \u041d\u0435\u0432\u043e\u0437\u043c\u043e\u0436\u043d\u043e \u0440\u0430\u0431\u043e\u0442\u0430\u0442\u044c.","criticality":"HIGH"}' | ConvertFrom-Json
$json = $ticket | ConvertTo-Json -Compress
$body = $utf8.GetBytes($json)
Write-Host "Creating a UTF-8 test ticket..." -ForegroundColor Cyan
$created = Invoke-RestMethod -Uri "http://localhost:8080/tickets" -Method POST -ContentType "application/json; charset=utf-8" -Body $body
Write-Host "`nCreated ticket:" -ForegroundColor Green
$created | ConvertTo-Json -Depth 8
Write-Host "`nReading the ticket back from Backend/PostgreSQL:" -ForegroundColor Cyan
$saved = Invoke-RestMethod -Uri "http://localhost:8080/tickets/$($created.id)" -Method GET -ContentType "application/json; charset=utf-8"
$saved | ConvertTo-Json -Depth 8
if ($saved.title -ne $ticket.title -or $saved.description -ne $ticket.description) { throw "UTF-8 round-trip check failed: text changed between POST and GET." }
if (-not $saved.category -or -not $saved.priority -or -not $saved.sentiment) { throw "Ticket was saved, but ML classification fields are missing." }
Write-Host "`nSUCCESS: Russian text survived POST -> PostgreSQL -> GET, and ML fields are populated." -ForegroundColor Green
