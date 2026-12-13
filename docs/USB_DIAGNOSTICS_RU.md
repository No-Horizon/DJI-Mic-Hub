# Диагностика USB — DJI Mic Hub 1.0

В dev.4 исправлена ошибка dev.2: программа больше не требует, чтобы PyUSB lookup `cfg[(4, 1)]` содержал Bulk endpoints `0x84/0x04`. В диагностике реального Mini 2S endpoint pair обнаруживается в descriptor tuple `(3, 1)`, при этом Windows PnP назначает WinUSB `MI_04`, а реальный probe подтверждает успешные `claim_interface(4)`, `set_interface_altsetting(4, 1)` и чтение `0x84`. В приложении эти две проверки разделены.

## Автоматический read-only probe

Из PowerShell в корне проекта: сначала закрой другие DJI Mic Control и браузерную WebUSB вкладку, подключи включённый RX и выполни:

```powershell
Set-ExecutionPolicy -Scope Process Bypass -Force
.\bootstrap.ps1 -ProbeUsb
```

Probe ничего не записывает в приёмник и не отправляет команды настроек. Он открывает USB-интерфейс и читает до восьми входящих DUML-кадров в течение восьми секунд.

## Ожидаемые диагностические строки

- `USB backend ready` — libusb1 backend загрузился.
- `USB scan complete ... matches: 1` — Mini 2S найден по VID/PID.
- `USB descriptors: bulk endpoints 0x84/0x04 found at descriptor 3/alt 1` — PyUSB нашёл protocol endpoint pair в конфигурационных дескрипторах.
- `claim_interface(4) succeeded` и `interface 4 / alt 1 acquired` — WinUSB интерфейс захвачен.
- `RX frame ... CRC-valid` — приёмник передаёт валидные кадры.
- `RX identity: DJI Mic Mini 2S` — получен пакет идентификации RX.

Первый кадр может оказаться коротким TX level push (payload type `0x05`), а не идентификацией RX. Это не ошибка: probe продолжает чтение, ожидая последующие identity/status кадры. Настройки не отправляются, пока приложение не подтвердит точное имя `DJI Mic Mini 2S`.

## Важно

Не меняй Zadig, если WinUSB уже назначен PnP interface `MI_04` и read-only probe подтверждает захват и чтение. Не присылай серийные номера; встроенные логи их не выводят.


## Состояние после пользовательского probe

Read-only probe на Windows 11 подтвердил для `2CA3:4015`: явный libusb1, PyUSB automatic и helper backend каждый перечисляли устройство; `claim_interface(4)`, `set_interface_altsetting(4, 1)` и чтение endpoint `0x84` были успешны. Восемь кадров прошли CRC; среди них был 130-байтовый identity frame `0x01`, декодированный как `DJI Mic Mini 2S`, а также TX1 identity. Поэтому последующие проблемы GUI/команд необходимо искать выше уровня базового USB acquisition.
