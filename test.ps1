$ErrorActionPreference = 'Stop'
$ProjectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $ProjectRoot
$VenvPython = Join-Path $ProjectRoot '.venv\Scripts\python.exe'
if (!(Test-Path $VenvPython)) {
    & (Join-Path $ProjectRoot 'setup.ps1')
}
& $VenvPython (Join-Path $ProjectRoot 'scripts\verify_release_build.py')
if ($LASTEXITCODE -ne 0) { throw 'Release integrity check failed.' }
& $VenvPython (Join-Path $ProjectRoot 'scripts\verify_licenses.py')
if ($LASTEXITCODE -ne 0) { throw 'License verification failed.' }
& $VenvPython -m pytest -q
if ($LASTEXITCODE -ne 0) { throw 'Protocol tests failed.' }
