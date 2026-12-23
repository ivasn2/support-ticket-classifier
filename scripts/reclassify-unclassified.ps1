# Reclassifies existing tickets whose ML fields are empty.
# Run with Backend and ML API running; does not change ticket text or status.
$ErrorActionPreference = "Stop"
try { chcp 65001 | Out-Null } catch {}
$utf8 = New-Object System.Text.UTF8Encoding($false)
[Console]::OutputEncoding = $utf8
$OutputEncoding = $utf8
$tickets = Invoke-RestMethod -Uri "http://localhost:8080/tickets" -Method GET
$pending = @($tickets | Where-Object { -not $_.category -or -not $_.priority -or -not $_.sentiment })
if ($pending.Count -eq 0) { Write-Host "Все тикеты уже классифицированы." -ForegroundColor Green; exit 0 }
Write-Host "Найдено тикетов для повторной классификации: $($pending.Count)" -ForegroundColor Cyan
foreach ($ticket in $pending) {
    try {
        $result = Invoke-RestMethod -Uri "http://localhost:8080/tickets/$($ticket.id)/classify" -Method POST
        Write-Host ("ID {0}: category={1}; priority={2}; sentiment={3}" -f $result.id, $result.category.name, $result.priority, $result.sentiment) -ForegroundColor Green
    } catch {
        Write-Host ("ID {0}: не удалось классифицировать: {1}" -f $ticket.id, $_.Exception.Message) -ForegroundColor Red
    }
}
