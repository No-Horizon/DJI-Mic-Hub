# Сборка и запуск DJI Mic Hub 1.0.0 в Windows

Архив содержит полный исходный проект. Для сборки необходимы Windows 10/11 x64, Python 3.13 x64, Python Launcher (`py.exe`) и доступ к интернету для установки Python-пакетов. Аппаратно проверялась Windows 11 x64.

## Первичная настройка

Открой PowerShell в корне проекта и выполни:

```powershell
Set-ExecutionPolicy -Scope Process Bypass -Force
.\setup.ps1
```

Скрипт создаёт локальное `.venv`, обновляет pip, устанавливает зависимости из `requirements-dev.txt` и выполняет `pip check`. Системные Python-пакеты не меняются.

## Тесты

```powershell
.\test.ps1
```

Тесты не требуют подключённого RX/TX.

## Запуск

```powershell
.\run.ps1
```

## Portable-сборка и установщик

```powershell
.\build-release.ps1
```

Скрипт запускает тесты, выполняет GUI import preflight, собирает приложение в режиме PyInstaller `onedir`, собирает применимые сторонние лицензии в `ThirdPartyLicenses`, создаёт portable ZIP и двуязычный установщик Inno Setup.

Ожидаемые артефакты:

```text
Release\windows\DJI Mic Hub\DJI Mic Hub.exe
Release\windows\DJI-Mic-Hub-v1.0.0-portable.zip
Release\windows\DJI-Mic-Hub-v1.0.0-Setup.exe
```

Рекомендуется `onedir`: библиотеки Qt и другие shared libraries остаются отдельными файлами и могут заменяться в рамках применимых условий LGPL. Не удаляй Qt DLL, Qt license files и сторонние уведомления из portable-папки.

Для сборки onefile EXE:

```powershell
.\build-release.ps1 -SingleExe
```

Onefile не является рекомендуемым публичным вариантом распространения, поскольку onedir проще проверять на соответствие требованиям к заменяемым shared libraries.

## Полностью автоматическая проверка, сборка и запуск

```powershell
Set-ExecutionPolicy -Scope Process Bypass -Force
.\bootstrap.ps1 -Build -LaunchAfterBuild
```

Скрипт создаёт окружение при необходимости, проверяет целостность исходников и версию продукта, запускает тесты и GUI preflight, собирает portable-приложение и запускает новый EXE. Постоянная Execution Policy Windows не меняется.

## USB-подключение и диагностика

Для обычного управления приёмник подключается по USB. Приложение использует служебный vendor-интерфейс Mini 2S; Bluetooth не используется. Если приёмник уже работает с приложением, не меняй драйвер. Перед использованием Zadig прочитай `USB_DRIVER_WINDOWS_RU.md` и убедись, что выбран именно `MI_04` / `com.dji.mic`.

Журнал приложения:

```text
%LOCALAPPDATA%\DJI Mic Hub\logs\app.log
```

Последние записи можно посмотреть так:

```powershell
Get-Content "$env:LOCALAPPDATA\DJI Mic Hub\logs\app.log" -Tail 160
```
