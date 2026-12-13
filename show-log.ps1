$ErrorActionPreference = 'Stop'
$LogPath = Join-Path $env:LOCALAPPDATA 'DJI Mic Hub\logs\app.log'
if (!(Test-Path $LogPath)) {
    Write-Host "Application log not found: $LogPath" -ForegroundColor Yellow
    exit 1
}
Write-Host "Last 160 lines from: $LogPath" -ForegroundColor Cyan
Get-Content -LiteralPath $LogPath -Tail 160
