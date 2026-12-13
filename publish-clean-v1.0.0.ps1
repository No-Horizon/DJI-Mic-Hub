[CmdletBinding()]
param(
    [switch]$Publish,
    [string]$RepositoryUrl = 'https://github.com/No-Horizon/DJI-Mic-Hub.git',
    [string]$ArchivePath = ''
)

$ErrorActionPreference = 'Stop'
$ScriptDirectory = Split-Path -Parent $MyInvocation.MyCommand.Path
$ProjectRoot = $ScriptDirectory
$projectMarkers = @(
    'README.md', 'README_RU.md', 'LICENSE', 'LICENSE_RU.txt', 'THIRD_PARTY_NOTICES.md',
    '.github\workflows\release-windows.yml', 'scripts\verify_release_build.py'
)
$isProjectRoot = $true
foreach ($marker in $projectMarkers) {
    if (!(Test-Path -LiteralPath (Join-Path $ProjectRoot $marker) -PathType Leaf)) {
        $isProjectRoot = $false
        break
    }
}

# When this helper is placed beside the source ZIP in Downloads, extract the
# project automatically and run the actual publisher from the extracted root.
if (!$isProjectRoot) {
    if ([string]::IsNullOrWhiteSpace($ArchivePath)) {
        $ArchivePath = Join-Path $ScriptDirectory 'DJI-Mic-Hub-v1.0.0-source.zip'
    }
    if (!(Test-Path -LiteralPath $ArchivePath -PathType Leaf)) {
        throw ("The source archive was not found: {0}. Put it beside this script or pass -ArchivePath." -f $ArchivePath)
    }

    $extractBase = Join-Path $ScriptDirectory ('DJI-Mic-Hub-v1.0.0-publish-' + (Get-Date -Format 'yyyyMMdd-HHmmss'))
    if (Test-Path -LiteralPath $extractBase) {
        $extractBase = Join-Path $ScriptDirectory ('DJI-Mic-Hub-v1.0.0-publish-' + (Get-Date -Format 'yyyyMMdd-HHmmssfff'))
    }
    New-Item -ItemType Directory -Path $extractBase -Force | Out-Null
    Write-Host '==> Automatically extracting the clean v1.0.0 source archive' -ForegroundColor Cyan
    Expand-Archive -LiteralPath $ArchivePath -DestinationPath $extractBase -Force
    $innerScript = Join-Path $extractBase 'DJI-Mic-Hub-v1.0.0\publish-clean-v1.0.0.ps1'
    if (!(Test-Path -LiteralPath $innerScript -PathType Leaf)) {
        throw 'The extracted source archive does not contain its publisher script.'
    }
    & $innerScript -Publish:$Publish -RepositoryUrl $RepositoryUrl
    if (-not $?) { throw 'The extracted publisher script failed.' }
    return
}

Set-Location $ProjectRoot

function Invoke-CheckedGit {
    param([string[]]$Arguments, [string]$FailureMessage)
    & git @Arguments
    if ($LASTEXITCODE -ne 0) { throw $FailureMessage }
}

Write-Host 'DJI Mic Hub 1.0.0 - clean repository publisher (two README images)' -ForegroundColor Cyan
Write-Host ("Project: {0}" -f $ProjectRoot) -ForegroundColor DarkGray

# Add the exact owner-selected hero photo from the user's Downloads folder.
# The original Zadig PNG is already included in the source archive.
$HeroImageSource = Join-Path (Join-Path $env:USERPROFILE 'Downloads') 'dji_mic_mini_2s.jpg'
$ImageFolder = Join-Path $ProjectRoot 'docs\images'
$HeroImageTarget = Join-Path $ImageFolder 'dji_mic_mini_2s.jpg'
$ZadigImageTarget = Join-Path $ImageFolder 'zadig-winusb-interface-4.png'
New-Item -ItemType Directory -Path $ImageFolder -Force | Out-Null
if (!(Test-Path -LiteralPath $HeroImageSource -PathType Leaf)) {
    throw ("Required hero image is missing: {0}. Put your exact dji_mic_mini_2s.jpg there. No Git repository was initialized and nothing was pushed." -f $HeroImageSource)
}
$heroBytes = [IO.File]::ReadAllBytes($HeroImageSource)
if ($heroBytes.Length -lt 10000 -or $heroBytes[0] -ne 255 -or $heroBytes[1] -ne 216 -or $heroBytes[2] -ne 255) {
    throw 'The hero image is not a valid JPEG or is unexpectedly small. No Git repository was initialized and nothing was pushed.'
}
Copy-Item -LiteralPath $HeroImageSource -Destination $HeroImageTarget -Force
if (!(Test-Path -LiteralPath $ZadigImageTarget -PathType Leaf)) {
    throw 'The original Zadig screenshot is missing from docs/images. No Git repository was initialized and nothing was pushed.'
}
$zadigBytes = [IO.File]::ReadAllBytes($ZadigImageTarget)
$pngSignature = @(137,80,78,71,13,10,26,10)
for ($i = 0; $i -lt 8; $i++) {
    if ($zadigBytes.Length -le $i -or $zadigBytes[$i] -ne $pngSignature[$i]) {
        throw 'The Zadig screenshot is not a valid PNG. No Git repository was initialized and nothing was pushed.'
    }
}

# Each README must contain exactly two local image embeds, in the intended order.
# Capture the link target itself (not the whole Markdown expression, which ends
# with ')'). This avoids rejecting correct links because of the closing bracket.
foreach ($readmeName in @('README.md', 'README_RU.md')) {
    $readmePath = Join-Path $ProjectRoot $readmeName
    if (!(Test-Path -LiteralPath $readmePath -PathType Leaf)) { throw ("Missing {0}" -f $readmeName) }
    $readmeText = Get-Content -LiteralPath $readmePath -Raw -Encoding UTF8
    $imageRefs = [regex]::Matches($readmeText, '!\[[^\]]*\]\((docs/images/[^)\r\n]+)\)')
    if ($imageRefs.Count -ne 2) { throw ("{0} must contain exactly two local images; found {1}. Nothing was pushed." -f $readmeName, $imageRefs.Count) }
    $firstImage = $imageRefs[0].Groups[1].Value
    $secondImage = $imageRefs[1].Groups[1].Value
    if ($firstImage -ne 'docs/images/dji_mic_mini_2s.jpg' -or $secondImage -ne 'docs/images/zadig-winusb-interface-4.png') {
        throw ("{0} must show DJI Mic Mini 2S first and Zadig second. Nothing was pushed." -f $readmeName)
    }
}
Write-Host 'README images: OK (DJI Mic Mini 2S first; original Zadig screenshot second)' -ForegroundColor Green

$requiredFiles = @(
    'README.md', 'README_RU.md', 'LICENSE', 'LICENSE_RU.txt', 'THIRD_PARTY_NOTICES.md',
    'docs\RELEASE_DESCRIPTION_1.0.0.md', '.github\workflows\release-windows.yml',
    'scripts\verify_release_build.py', 'scripts\verify_licenses.py',
    'assets\rx_mini2s_receiver_4tx.png', 'docs\images\dji_mic_mini_2s.jpg',
    'docs\images\zadig-winusb-interface-4.png'
)
foreach ($relativePath in $requiredFiles) {
    if (!(Test-Path -LiteralPath (Join-Path $ProjectRoot $relativePath) -PathType Leaf)) {
        throw ("Required release file is missing: {0}" -f $relativePath)
    }
}

# Assert the EXE-release workflow is manual-only. Pushing main or v1.0.0 does
# not build or publish an EXE; a separate manual Actions run is required later.
$workflowText = Get-Content -LiteralPath (Join-Path $ProjectRoot '.github\workflows\release-windows.yml') -Raw -Encoding UTF8
if ($workflowText -notmatch '(?m)^on:\s*\r?\n\s+workflow_dispatch:' -or $workflowText -match '(?m)^\s+(push|release|create):\s*$') {
    throw 'Windows EXE release workflow must remain manual-only (workflow_dispatch). No GitHub changes were made.'
}

$VenvPython = Join-Path $ProjectRoot '.venv\Scripts\python.exe'
if (!(Test-Path -LiteralPath $VenvPython -PathType Leaf)) {
    Write-Host '==> Creating Python 3.13 environment and installing build/test dependencies' -ForegroundColor Cyan
    & (Join-Path $ProjectRoot 'setup.ps1')
    if ($LASTEXITCODE -ne 0 -or !(Test-Path -LiteralPath $VenvPython -PathType Leaf)) {
        throw 'setup.ps1 did not create the Python 3.13 virtual environment.'
    }
}

Write-Host '==> Verifying product version and TX/RX release integrity' -ForegroundColor Cyan
& $VenvPython (Join-Path $ProjectRoot 'scripts\verify_release_build.py')
if ($LASTEXITCODE -ne 0) { throw 'Release integrity check failed.' }

Write-Host '==> Verifying bilingual and third-party licenses' -ForegroundColor Cyan
& $VenvPython (Join-Path $ProjectRoot 'scripts\verify_licenses.py')
if ($LASTEXITCODE -ne 0) { throw 'License verification failed.' }

Write-Host '==> Running full automated test suite' -ForegroundColor Cyan
& $VenvPython -m pytest -q
if ($LASTEXITCODE -ne 0) { throw 'Automated tests failed. No Git repository was initialized or pushed.' }

Write-Host '==> Running GUI import preflight' -ForegroundColor Cyan
$previousQtPlatform = $env:QT_QPA_PLATFORM
$env:QT_QPA_PLATFORM = 'offscreen'
try {
    & $VenvPython (Join-Path $ProjectRoot 'scripts\preflight.py')
    if ($LASTEXITCODE -ne 0) { throw 'GUI import preflight failed. No Git repository was initialized or pushed.' }
}
finally {
    $env:QT_QPA_PLATFORM = $previousQtPlatform
}

if (!$Publish) {
    Write-Host ''
    Write-Host 'LOCAL CHECKS PASSED. No Git repository or remote has been changed.' -ForegroundColor Green
    Write-Host 'After deleting the old repository and creating a new EMPTY PRIVATE repository, rerun with -Publish.' -ForegroundColor Yellow
    Write-Host 'Do not initialize the new repository with README, license or .gitignore files.'
    return
}

if ([string]::IsNullOrWhiteSpace($RepositoryUrl) -or $RepositoryUrl -notmatch '^https://github\.com/No-Horizon/DJI-Mic-Hub(?:\.git)?$') {
    throw 'RepositoryUrl must be the exact No-Horizon/DJI-Mic-Hub HTTPS repository URL.'
}

if (Test-Path -LiteralPath (Join-Path $ProjectRoot '.git')) {
    throw 'A .git directory already exists. This publisher expects the clean source ZIP extracted into a fresh folder; it will not rewrite or reuse an existing Git history.'
}

Write-Host '==> Checking that the recreated GitHub repository is empty' -ForegroundColor Cyan
$remoteRefOutput = & git ls-remote --refs $RepositoryUrl 2>&1
$remoteRefExit = $LASTEXITCODE
if ($remoteRefExit -ne 0) {
    throw ("Could not inspect the remote repository. Check that it exists and GitHub authentication works. Details: {0}" -f (@($remoteRefOutput) -join ' '))
}
if (-not [string]::IsNullOrWhiteSpace((@($remoteRefOutput) -join '').Trim())) {
    throw 'The remote repository is not empty. Refusing to overwrite or force-push any existing branch or tag.'
}

Write-Host '==> Creating a fresh local Git history' -ForegroundColor Cyan
Invoke-CheckedGit -Arguments @('init') -FailureMessage 'git init failed.'
Invoke-CheckedGit -Arguments @('checkout', '-b', 'main') -FailureMessage 'Could not create the main branch.'
Invoke-CheckedGit -Arguments @('config', 'user.name', 'Vladimir Sergeyevich Litovchenko') -FailureMessage 'Could not set the local Git author name.'
Invoke-CheckedGit -Arguments @('config', 'user.email', 'gorizontam.net@gmail.com') -FailureMessage 'Could not set the local Git author email.'
Invoke-CheckedGit -Arguments @('add', '--all') -FailureMessage 'git add failed.'
Invoke-CheckedGit -Arguments @('diff', '--cached', '--check') -FailureMessage 'Staged changes contain whitespace errors.'
Invoke-CheckedGit -Arguments @('commit', '-m', 'release: publish DJI Mic Hub 1.0.0') -FailureMessage 'Initial release commit failed.'
Invoke-CheckedGit -Arguments @('tag', '-a', 'v1.0.0', '-m', 'DJI Mic Hub 1.0.0') -FailureMessage 'Could not create the v1.0.0 tag.'
Invoke-CheckedGit -Arguments @('remote', 'add', 'origin', $RepositoryUrl) -FailureMessage 'Could not configure origin.'

Write-Host '==> Pushing the clean main branch and v1.0.0 tag' -ForegroundColor Cyan
Invoke-CheckedGit -Arguments @('push', '--set-upstream', 'origin', 'main') -FailureMessage 'Could not push main. The new Git history remains local.'
Invoke-CheckedGit -Arguments @('push', 'origin', 'refs/tags/v1.0.0') -FailureMessage 'Could not push tag v1.0.0. The main branch is already pushed; inspect GitHub before retrying.'

Write-Host ''
Write-Host 'CLEAN SOURCE REPOSITORY PUSHED SUCCESSFULLY.' -ForegroundColor Green
Write-Host 'No EXE build or GitHub Release was started. The Windows release workflow is manual-only.' -ForegroundColor Yellow
Write-Host 'Later, when explicitly ready, open Actions > Build and publish Windows release and run it with tag v1.0.0.' -ForegroundColor Yellow
Write-Host 'The script did not delete any repository, change visibility, overwrite any remote ref, or create a release.' -ForegroundColor Yellow
