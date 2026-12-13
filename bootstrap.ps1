param(
    [switch]$Build,
    [switch]$LaunchAfterBuild,
    [switch]$SkipTests,
    [switch]$ProbeUsb
)

$ErrorActionPreference = 'Stop'
$ProjectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $ProjectRoot
$env:PYTHONPATH = if ($env:PYTHONPATH) { $ProjectRoot + [IO.Path]::PathSeparator + $env:PYTHONPATH } else { $ProjectRoot }

if ($LaunchAfterBuild -and !$Build) {
    throw 'Параметр -LaunchAfterBuild можно использовать только вместе с -Build.'
}

Write-Host 'DJI Mic Hub 1.0.0' -ForegroundColor Cyan
Write-Host "Project: $ProjectRoot" -ForegroundColor DarkGray
Write-Host 'Technical revision: R11.14 — TX battery header placement probe' -ForegroundColor DarkCyan

Write-Host '==> Checking bundled four-transmitter Mini 2S RX artwork' -ForegroundColor Cyan
if (!(Test-Path -LiteralPath (Join-Path $ProjectRoot 'assets\rx_mini2s_receiver_4tx.png') -PathType Leaf)) { throw 'The owner-provided DJI Mic Mini 2S 4-TX receiver image is missing from this package.' }

$VenvPython = Join-Path $ProjectRoot '.venv\Scripts\python.exe'
if (!(Test-Path $VenvPython)) {
    Write-Host '==> First-time setup' -ForegroundColor Cyan
    & (Join-Path $ProjectRoot 'setup.ps1')
    if (!(Test-Path -LiteralPath $VenvPython -PathType Leaf)) { throw 'setup.ps1 did not create the Python environment.' }
}

Write-Host '==> Checking release integrity' -ForegroundColor Cyan
& $VenvPython (Join-Path $ProjectRoot 'scripts\verify_release_build.py')
if ($LASTEXITCODE -ne 0) { throw 'The source package failed the release integrity check.' }
& $VenvPython (Join-Path $ProjectRoot 'scripts\verify_licenses.py')
if ($LASTEXITCODE -ne 0) { throw 'The bilingual and third-party license checks failed.' }

if (!$SkipTests) {
    Write-Host '==> Running tests' -ForegroundColor Cyan
    & $VenvPython -m pytest -q
    if ($LASTEXITCODE -ne 0) { throw 'Tests failed. Application launch/build was stopped.' }
}


Write-Host '==> GUI import preflight' -ForegroundColor Cyan
& $VenvPython (Join-Path $ProjectRoot 'scripts\preflight.py')
if ($LASTEXITCODE -ne 0) { throw 'GUI import preflight failed. Build/launch was stopped.' }


if ($ProbeUsb) {
    Write-Host '==> Running read-only Mini 2S USB probe' -ForegroundColor Cyan
    & $VenvPython (Join-Path $ProjectRoot 'scripts\probe_usb.py')
    if ($LASTEXITCODE -ne 0) { throw 'USB probe failed. Application build/launch was stopped.' }
}

if ($Build) {
    Write-Host '==> Building portable Windows package' -ForegroundColor Cyan
    # The tests above already passed. Avoid running the same suite twice.
    & (Join-Path $ProjectRoot 'build-release.ps1') -SkipTests
    if ($LASTEXITCODE -ne 0) { throw 'build-release.ps1 failed.' }

    if ($LaunchAfterBuild) {
        $Exe = Join-Path $ProjectRoot 'Release\windows\DJI Mic Hub\DJI Mic Hub.exe'
        if (!(Test-Path $Exe)) { throw "Собранный EXE не найден: $Exe" }
        Write-Host '==> Launching the newly built application' -ForegroundColor Green
        Start-Process -FilePath $Exe
    }
    return
}

Write-Host '==> Starting application' -ForegroundColor Green
& $VenvPython (Join-Path $ProjectRoot 'main.py')
if ($LASTEXITCODE -ne 0) { throw "Application exited with code $LASTEXITCODE" }
