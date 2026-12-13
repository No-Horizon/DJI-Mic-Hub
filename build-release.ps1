param(
    [switch]$SingleExe,
    [switch]$SkipTests
)

$ErrorActionPreference = 'Stop'
$ProjectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
if (!(Test-Path -LiteralPath (Join-Path $ProjectRoot 'assets\rx_mini2s_receiver_4tx.png') -PathType Leaf)) { throw 'The owner-provided DJI Mic Mini 2S 4-TX receiver image is missing from this package.' }
Set-Location $ProjectRoot
$VenvPython = Join-Path $ProjectRoot '.venv\Scripts\python.exe'

if (!(Test-Path $VenvPython)) {
    Write-Host '==> Python окружение не найдено; выполняю setup.ps1' -ForegroundColor Cyan
    & (Join-Path $ProjectRoot 'setup.ps1')
}

& $VenvPython (Join-Path $ProjectRoot 'scripts\verify_release_build.py')
if ($LASTEXITCODE -ne 0) { throw 'Release integrity check failed.' }
& $VenvPython (Join-Path $ProjectRoot 'scripts\verify_licenses.py')
if ($LASTEXITCODE -ne 0) { throw 'Bilingual/third-party license verification failed.' }

if (!$SkipTests) {
    Write-Host '==> Protocol test suite' -ForegroundColor Cyan
    & $VenvPython -m pytest -q
    if ($LASTEXITCODE -ne 0) { throw 'Тесты не прошли. Сборка остановлена.' }
}

Write-Host '==> GUI import preflight' -ForegroundColor Cyan
& $VenvPython (Join-Path $ProjectRoot 'scripts\preflight.py')
if ($LASTEXITCODE -ne 0) { throw 'GUI import preflight failed. PyInstaller was not started.' }

$Mode = if ($SingleExe) { '--onefile' } else { '--onedir' }
$Name = 'DJI Mic Hub'
$Dist = Join-Path $ProjectRoot 'dist'
$Work = Join-Path $ProjectRoot 'build\pyinstaller'
$Spec = Join-Path $ProjectRoot 'build\spec'
$Release = Join-Path $ProjectRoot 'Release\windows'

# Remove the previous PyInstaller output first so a build cannot accidentally
# package stale modules or DLLs left by an earlier onefile/onedir build.
$PreviousOutput = if ($SingleExe) {
    Join-Path $Dist "$Name.exe"
} else {
    Join-Path $Dist $Name
}
if (Test-Path $PreviousOutput) {
    Remove-Item $PreviousOutput -Recurse -Force
}

New-Item -ItemType Directory -Force -Path $Release, $Work, $Spec | Out-Null

Write-Host "==> PyInstaller $Mode" -ForegroundColor Cyan
$PyInstallerArgs = @(
    '-m', 'PyInstaller',
    '--clean', '--noconfirm', '--windowed', $Mode,
    '--name', $Name,
    '--distpath', $Dist,
    '--workpath', $Work,
    '--specpath', $Spec,
    '--icon', (Join-Path $ProjectRoot 'assets\dji_mic_hub.ico'),
    '--version-file', (Join-Path $ProjectRoot 'assets\version_info.txt'),
    '--add-data', ((Join-Path $ProjectRoot 'assets') + ';assets'),
    '--collect-all', 'libusb_package',
    '--collect-binaries', 'libusb_package',
    '--hidden-import', 'usb.backend.libusb1',
    '--hidden-import', 'usb.backend.openusb',
    '--copy-metadata', 'PyUSB',
    '--copy-metadata', 'libusb-package',
    'main.py'
)
& $VenvPython @PyInstallerArgs
if ($LASTEXITCODE -ne 0) { throw 'PyInstaller завершился с ошибкой.' }

$Readme = Join-Path $ProjectRoot 'README.md'
$ReadmeRu = Join-Path $ProjectRoot 'README_RU.md'
$License = Join-Path $ProjectRoot 'LICENSE'
$LicenseRu = Join-Path $ProjectRoot 'LICENSE_RU.txt'
$Notices = Join-Path $ProjectRoot 'THIRD_PARTY_NOTICES.md'
$Changelog = Join-Path $ProjectRoot 'CHANGELOG.md'
$Docs = Join-Path $ProjectRoot 'docs'
$ThirdParty = Join-Path $ProjectRoot 'third_party'

if ($SingleExe) {
    $BuiltExe = Join-Path $Dist "$Name.exe"
    if (!(Test-Path $BuiltExe)) { throw "EXE не найден: $BuiltExe" }
    Copy-Item $BuiltExe (Join-Path $Release "$Name.exe") -Force
    Copy-Item -Path @($Readme, $ReadmeRu, $License, $LicenseRu, $Notices, $Changelog) -Destination $Release -Force
    if (Test-Path $Docs) { Copy-Item $Docs (Join-Path $Release 'docs') -Recurse -Force }
    if (Test-Path $ThirdParty) { Copy-Item $ThirdParty (Join-Path $Release 'third_party') -Recurse -Force }
    $PackageRoot = $Release
    $ZipName = 'DJI-Mic-Hub-v1.0.0-single-exe.zip'
} else {
    $BuiltFolder = Join-Path $Dist $Name
    if (!(Test-Path (Join-Path $BuiltFolder "$Name.exe"))) { throw "Portable EXE не найден в $BuiltFolder" }
    Copy-Item -Path @($Readme, $ReadmeRu, $License, $LicenseRu, $Notices, $Changelog) -Destination $BuiltFolder -Force
    if (Test-Path $Docs) { Copy-Item $Docs (Join-Path $BuiltFolder 'docs') -Recurse -Force }
    if (Test-Path $ThirdParty) { Copy-Item $ThirdParty (Join-Path $BuiltFolder 'third_party') -Recurse -Force }
    $ReleaseFolder = Join-Path $Release $Name
    if (Test-Path $ReleaseFolder) { Remove-Item $ReleaseFolder -Recurse -Force }
    Copy-Item $BuiltFolder $ReleaseFolder -Recurse -Force
    $PackageRoot = $ReleaseFolder
    $ZipName = 'DJI-Mic-Hub-v1.0.0-portable.zip'
}

# Preserve dependency license texts, especially Qt and libusb notices, beside the executable.
$LicenseOutput = Join-Path $PackageRoot 'ThirdPartyLicenses'
& $VenvPython (Join-Path $ProjectRoot 'scripts\collect_licenses.py') $LicenseOutput
if ($LASTEXITCODE -ne 0) { throw 'Collecting third-party licenses failed.' }

$ZipPath = Join-Path $Release $ZipName
if (Test-Path $ZipPath) { Remove-Item $ZipPath -Force }
Compress-Archive -Path (Join-Path $PackageRoot '*') -DestinationPath $ZipPath -CompressionLevel Optimal

if (!$SingleExe) {
    Write-Host '==> Inno Setup 7: compiling the bilingual Windows installer' -ForegroundColor Cyan
    $IssScript = Join-Path $ProjectRoot 'installer\DJI-Mic-Hub.iss'
    $Iscc = $env:INNO_SETUP_COMPILER
    if (!$Iscc -or !(Test-Path -LiteralPath $Iscc)) {
        $Candidates = @(
            (Join-Path $env:ProgramFiles 'Inno Setup 7\ISCC.exe'),
            (Join-Path ${env:ProgramFiles(x86)} 'Inno Setup 7\ISCC.exe'),
            (Join-Path $env:ProgramFiles 'Inno Setup 6\ISCC.exe'),
            (Join-Path ${env:ProgramFiles(x86)} 'Inno Setup 6\ISCC.exe')
        )
        $Iscc = $Candidates | Where-Object { Test-Path -LiteralPath $_ } | Select-Object -First 1
    }
    if (!$Iscc) {
        throw 'Inno Setup compiler ISCC.exe was not found. Install Inno Setup 7.1.1 from https://jrsoftware.org/inno-setup/downloads or set INNO_SETUP_COMPILER to the full ISCC.exe path.'
    }
    $InstallerArgs = @(
        "/DAppVersion=1.0.0",
        "/DAppSourceDir=$ReleaseFolder",
        "/DOutputDir=$Release",
        $IssScript
    )
    & $Iscc @InstallerArgs
    if ($LASTEXITCODE -ne 0) { throw 'Inno Setup compiler failed.' }
    $SetupExe = Join-Path $Release 'DJI-Mic-Hub-v1.0.0-Setup.exe'
    if (!(Test-Path -LiteralPath $SetupExe)) { throw "Inno Setup reported success but installer was not found: $SetupExe" }
    Write-Host "Windows installer: $SetupExe" -ForegroundColor Green
}

Write-Host "`n==> BUILD SUCCESS" -ForegroundColor Green
if ($SingleExe) {
    Write-Host "Portable EXE: $(Join-Path $Release "$Name.exe")"
} else {
    Write-Host "Portable folder: $(Join-Path $Release $Name)"
    Write-Host "Executable: $(Join-Path $Release "$Name\$Name.exe")"
}
Write-Host "Portable ZIP: $ZipPath"
Write-Host 'Note: onedir is the recommended package because Qt shared libraries remain replaceable for LGPL compliance.' -ForegroundColor Yellow
if (!$SingleExe) { Write-Host "Installer: $(Join-Path $Release 'DJI-Mic-Hub-v1.0.0-Setup.exe')" }
