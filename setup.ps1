param(
    [switch]$ForceRecreate
)

$ErrorActionPreference = 'Stop'
$ProjectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $ProjectRoot

function Get-PythonCommand {
    $pyLauncher = Get-Command py.exe -ErrorAction SilentlyContinue
    if ($pyLauncher) {
        & $pyLauncher.Source -3.13 -c "import sys; print(sys.version_info[:2])" *> $null
        if ($LASTEXITCODE -eq 0) {
            return @{ Executable = $pyLauncher.Source; Prefix = @('-3.13') }
        }
    }

    $pythonCommand = Get-Command python.exe -ErrorAction SilentlyContinue
    if ($pythonCommand) {
        $version = & $pythonCommand.Source -c "import sys; print(f'{sys.version_info.major}.{sys.version_info.minor}')"
        if ($LASTEXITCODE -eq 0 -and $version -eq '3.13') {
            return @{ Executable = $pythonCommand.Source; Prefix = @() }
        }
    }

    throw 'Python 3.13 не найден. Установи Python 3.13 x64 и включи Python Launcher / Add to PATH.'
}

$Python = Get-PythonCommand
$Venv = Join-Path $ProjectRoot '.venv'
$VenvPython = Join-Path $Venv 'Scripts\python.exe'

if ($ForceRecreate -and (Test-Path $Venv)) {
    Remove-Item $Venv -Recurse -Force
}

if (!(Test-Path $VenvPython)) {
    Write-Host '==> Создание виртуального окружения Python 3.13' -ForegroundColor Cyan
    $VenvArgs = @($Python.Prefix) + @('-m', 'venv', $Venv)
    & $Python.Executable @VenvArgs
    if ($LASTEXITCODE -ne 0) { throw 'Не удалось создать виртуальное окружение.' }
}

Write-Host '==> Обновление pip' -ForegroundColor Cyan
& $VenvPython -m pip install --upgrade pip
if ($LASTEXITCODE -ne 0) { throw 'Не удалось обновить pip.' }

Write-Host '==> Установка зависимостей приложения и тестов' -ForegroundColor Cyan
& $VenvPython -m pip install -r requirements-dev.txt
if ($LASTEXITCODE -ne 0) { throw 'Не удалось установить зависимости. Проверь интернет-соединение и повтори setup.ps1.' }

Write-Host '==> Проверка установленных пакетов' -ForegroundColor Cyan
& $VenvPython -m pip check
if ($LASTEXITCODE -ne 0) { throw 'Обнаружен конфликт Python-зависимостей.' }

Write-Host "`nГОТОВО. Python окружение создано: $Venv" -ForegroundColor Green
Write-Host 'Следующая команда: .\test.ps1'
