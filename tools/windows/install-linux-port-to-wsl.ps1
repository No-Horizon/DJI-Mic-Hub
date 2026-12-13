[CmdletBinding()]
param(
    [string]$ArchivePath = '',
    [string]$Distro = ''
)

$ErrorActionPreference = 'Stop'
$ScriptDirectory = Split-Path -Parent $MyInvocation.MyCommand.Path
$Downloads = Join-Path $env:USERPROFILE 'Downloads'
$ArchiveName = 'DJI-Mic-Hub-v1.0.0-linux-port-test-r1-source.zip'
$ExpectedSha256 = ''

if ([string]::IsNullOrWhiteSpace($ArchivePath)) {
    $ArchivePath = Join-Path $Downloads $ArchiveName
}
if (!(Test-Path -LiteralPath $ArchivePath -PathType Leaf)) {
    $besideScript = Join-Path $ScriptDirectory $ArchiveName
    if (Test-Path -LiteralPath $besideScript -PathType Leaf) { $ArchivePath = $besideScript }
    else { throw "Linux source archive not found: $ArchivePath" }
}

$actualSha256 = (Get-FileHash -LiteralPath $ArchivePath -Algorithm SHA256).Hash.ToLowerInvariant()
if ([string]::IsNullOrWhiteSpace($ExpectedSha256)) {
    $checksumPath = "$ArchivePath.sha256"
    if (Test-Path -LiteralPath $checksumPath -PathType Leaf) {
        $checksumLine = Get-Content -LiteralPath $checksumPath -TotalCount 1
        if ($checksumLine -match '^\s*([0-9a-fA-F]{64})') {
            $ExpectedSha256 = $Matches[1].ToLowerInvariant()
        }
        else {
            throw "The checksum file is malformed: $checksumPath"
        }
    }
}
if (![string]::IsNullOrWhiteSpace($ExpectedSha256) -and $actualSha256 -ne $ExpectedSha256.ToLowerInvariant()) {
    throw "SHA-256 mismatch. Expected $ExpectedSha256, got $actualSha256"
}
Write-Host "Source SHA-256: $actualSha256" -ForegroundColor DarkGray

if ([string]::IsNullOrWhiteSpace($Distro)) {
    $available = @(& wsl.exe --list --quiet 2>$null | ForEach-Object {
        ($_ -replace [char]0, '').Trim()
    } | Where-Object { $_ })
    $preferred = @('Ubuntu-24.04', 'Ubuntu') | Where-Object { $available -contains $_ } | Select-Object -First 1
    if (!$preferred) {
        $ubuntu = @($available | Where-Object { $_ -match '^Ubuntu' })
        if ($ubuntu.Count -eq 1) { $preferred = $ubuntu[0] }
    }
    if (!$preferred) {
        throw "Could not select one Ubuntu WSL distribution. Available: $($available -join ', '). Pass -Distro explicitly."
    }
    $Distro = [string]$preferred
}

$ExtractRoot = Join-Path $Downloads ('DJI-Mic-Hub-Linux-Test-R1-' + (Get-Date -Format 'yyyyMMdd-HHmmss'))
New-Item -ItemType Directory -Path $ExtractRoot -Force | Out-Null
Write-Host '==> Extracting the local Linux test source archive' -ForegroundColor Cyan
Expand-Archive -LiteralPath $ArchivePath -DestinationPath $ExtractRoot -Force
$ProjectRoot = Join-Path $ExtractRoot 'DJI-Mic-Hub-v1.0.0-linux-port-test-r1'
if (!(Test-Path -LiteralPath (Join-Path $ProjectRoot 'setup-linux.sh') -PathType Leaf)) {
    throw 'The source archive has an unexpected layout; setup-linux.sh was not found.'
}

$SourceWsl = (& wsl.exe -d $Distro -- wslpath -a $ProjectRoot).Trim()
if ($LASTEXITCODE -ne 0 -or [string]::IsNullOrWhiteSpace($SourceWsl)) {
    throw "Could not convert the Windows project path for WSL distribution '$Distro'."
}
$HomeWsl = (& wsl.exe -d $Distro -- bash -lc 'printf "%s" "$HOME"').Trim()
if ($LASTEXITCODE -ne 0 -or [string]::IsNullOrWhiteSpace($HomeWsl)) {
    throw "Could not read the home directory from WSL distribution '$Distro'."
}
$TargetWsl = "$HomeWsl/DJI-Mic-Hub-Linux-Test-R1-" + (Get-Date -Format 'yyyyMMdd-HHmmss')
function ConvertTo-ShellSingleQuoted([string]$Value) {
    $replacement = ([string][char]39) + [char]34 + [char]39 + [char]34 + [char]39
    return ([string][char]39) + $Value.Replace([string][char]39, $replacement) + ([string][char]39)
}
$SourceQuoted = ConvertTo-ShellSingleQuoted $SourceWsl
$TargetQuoted = ConvertTo-ShellSingleQuoted $TargetWsl
$Shell = "set -Eeuo pipefail; mkdir -p $TargetQuoted; cp -a $SourceQuoted/. $TargetQuoted/; cd $TargetQuoted; chmod +x ./*.sh; ./setup-linux.sh; ./test-linux.sh"

Write-Host "==> Copying the project into WSL2: $Distro" -ForegroundColor Cyan
Write-Host "WSL project path: $TargetWsl" -ForegroundColor DarkGray
Write-Host 'The Linux setup will install system packages with sudo and Python packages in a local .venv.' -ForegroundColor DarkGray
& wsl.exe -d $Distro -- bash -lc $Shell
if ($LASTEXITCODE -ne 0) {
    throw "WSL setup or tests failed in '$Distro' (exit code $LASTEXITCODE). The source files are still copied to $TargetWsl."
}

Write-Host ''
Write-Host 'Linux test source copied, setup completed, and selected tests/preflight passed.' -ForegroundColor Green
Write-Host 'To install the Mini 2S USB rule later, run inside WSL:' -ForegroundColor Cyan
Write-Host "  cd '$TargetWsl' && ./install-udev-linux.sh" -ForegroundColor White
Write-Host 'No GitHub commit, upload, or release was performed.' -ForegroundColor Green
