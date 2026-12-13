$ErrorActionPreference = 'Stop'
$ProjectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $ProjectRoot
$VenvPython = Join-Path $ProjectRoot '.venv\Scripts\python.exe'
if (!(Test-Path $VenvPython)) {
    Write-Host 'Python-окружение не найдено. Запускаю setup.ps1...' -ForegroundColor Yellow
    & (Join-Path $ProjectRoot 'setup.ps1')
    if (!(Test-Path -LiteralPath $VenvPython -PathType Leaf)) { throw 'setup.ps1 did not create the Python environment.' }
}
if (!(Test-Path -LiteralPath (Join-Path $ProjectRoot 'assets\rx_mini2s_receiver_4tx.png') -PathType Leaf)) { throw 'The owner-provided DJI Mic Mini 2S 4-TX receiver image is missing from this package.' }
& $VenvPython (Join-Path $ProjectRoot 'scripts\verify_release_build.py')
if ($LASTEXITCODE -ne 0) { throw 'Проверка целостности релизного пакета не пройдена.' }
& $VenvPython (Join-Path $ProjectRoot 'scripts\verify_licenses.py')
if ($LASTEXITCODE -ne 0) { throw 'The bilingual and third-party license checks failed.' }
Write-Host 'DJI Mic Hub 1.0.0' -ForegroundColor Cyan
& $VenvPython (Join-Path $ProjectRoot 'main.py')
if ($LASTEXITCODE -ne 0) { throw "Программа завершилась с кодом $LASTEXITCODE" }
