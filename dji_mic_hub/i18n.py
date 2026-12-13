"""Persisted Russian/English interface language support.

Russian remains the source language.  The widget-tree translator keeps the
original source text on each Qt widget so changing languages never translates
an already translated string a second time.
"""
from __future__ import annotations

from PySide6.QtCore import QSettings, Qt
from PySide6.QtWidgets import (
    QCheckBox, QComboBox, QGroupBox, QLabel, QLineEdit, QPlainTextEdit,
    QPushButton, QToolButton, QWidget,
)

_LANGUAGE = "en"
_SUPPORTED = {"ru", "en"}

_TRANSLATIONS: dict[str, str] = {
    # Navigation and shell
    "УСТРОЙСТВО": "DEVICE",
    "Обзор": "Overview",
    "Приёмник": "Receiver",
    "Передатчики": "Transmitters",
    "Внутренняя запись": "Internal Recording",
    "Конфигурация и журнал": "Configuration & Logs",
    "Конфигурация и диагностика": "Configuration & Diagnostics",
    "ОБЗОР": "OVERVIEW",
    "ПРИЁМНИК": "RECEIVER",
    "ПЕРЕДАТЧИКИ": "TRANSMITTERS",
    "АУДИОРЕЖИМ": "AUDIO MODE",
    "ОБЩАЯ ЁМКОСТЬ": "TOTAL CAPACITY",
    "ОСТАТОК": "REMAINING",
    "ВНУТРЕННЯЯ ЗАПИСЬ": "INTERNAL RECORDING",
    "КОНФИГУРАЦИЯ": "CONFIGURATION",
    "Поиск приёмника…": "Searching for receiver…",
    "Автоматический выбор": "Automatic selection",
    "Переподключить": "Reconnect",
    "Переключить светлую / тёмную тему": "Toggle light / dark theme",
    "Автор проекта и ссылки": "Project author and links",
    "Язык интерфейса": "Interface language",
    "Русский": "Русский",
    "English": "English",
    "Если подключено несколько совместимых USB-устройств, выберите нужное и переподключитесь.": "If several compatible USB devices are connected, select the desired one and reconnect.",
    "Файл журнала:": "Log file:",
    "Запущен поиск DJI Mic Mini 2S": "Searching for DJI Mic Mini 2S",
    "Язык интерфейса изменён": "Interface language changed",
    "Запрошено безопасное переподключение USB…": "Safe USB reconnection requested…",

    # Overview
    "Состояние приёмника и всех передатчиков в реальном времени.": "Real-time status of the receiver and all transmitters.",
    "Не подключён": "Not connected",
    "Активные TX": "Active TX units",
    "Аудиорежим": "Audio mode",
    "Каналы приёмника": "Receiver channels",
    "Идентификация и питание": "Identity and power",
    "Ожидание устройства": "Waiting for device",
    "Подключите DJI Mic Mini 2S по USB.": "Connect DJI Mic Mini 2S via USB.",
    "Заряд RX": "RX battery",
    "Индикатор заряда Mini 2S: исходный код батареи 1–7, без процентов.": "Mini 2S battery indicator: raw battery code 1–7, no percentage.",
    "Индикатор батареи": "Battery indicator",
    "Уровень заряда неизвестен": "Battery level unknown",
    "Уровень заряда не считан": "Battery level not read",
    "Код индикатора Mini 2S: {level} из 7{charging}": "Mini 2S battery code: {level} of 7{charging}",
    ", идёт зарядка": ", charging",
    "До четырёх независимых каналов Mini 2S": "Up to four independent Mini 2S channels",
    "НЕ ПОДКЛЮЧЁН": "DISCONNECTED",
    "●  ОЖИДАНИЕ УСТРОЙСТВА": "●  WAITING FOR RECEIVER",
    "ИДЁТ ЗАПИСЬ": "RECORDING",
    "ОЖИДАНИЕ": "STANDBY",
    "ПОДКЛЮЧЁН": "CONNECTED",
    "Батарея": "Battery",
    "Батарея TX": "TX battery",
    "Шумоподавление: —": "NC: —",
    "Шумоподавление:": "NC:",
    "Шумоподавление (общее): —": "Noise cancellation (global): —",
    "Шумоподавление (общее):": "Noise cancellation (global):",
    "Усиление: —": "Gain: —",
    "Тембр: —": "Voice tone: —",
    "Тембр": "Voice tone",
    "Входной уровень": "Input level",
    "Запись: — · Память: —": "Recording: — · Storage: —",
    "Ожидание идентификации": "Waiting for identification",
    "Серийный номер ожидается": "Waiting for serial number",
    "Подключён": "Connected",
    "● Подключён": "● Connected",
    "○ Не подключён": "○ Disconnected",
    "Текущий статус выбранного передатчика.": "Current status of the selected transmitter.",
    "Ожидание": "Waiting",
    "Ожидание": "Waiting",
    "USB активен, ждём данные": "USB is active; waiting for data",
    "Активные передатчики": "Active transmitters",
    "Режим приёмника": "Receiver mode",
    "Запись": "Recording",
    "Ёмкость": "Capacity",
    "доступно": "available",
    "Нет данных уровня": "No input-level data",
    "Значения телеметрии": "Telemetry values",
    "Приёмник подключён": "Receiver connected",
    "Приёмник отключён": "Receiver disconnected",

    # Receiver
    "Аудиоканалы": "Audio channels",
    "Аудиоканалы, питание и параметры аппаратного приёмника.": "Audio channels, power, and receiver hardware settings.",
    "При переключении Mono / Stereo / 4CH USB-аудиоустройство может переподключиться.": "Switching Mono / Stereo / 4CH may reconnect the USB audio device.",
    "Режим каналов": "Channel mode",
    "Mini 2S поддерживает моно, стерео и четырёхканальный режим.": "Mini 2S supports mono, stereo, and four-channel modes.",
    "Настройки приёмника": "Receiver settings",
    "Отдельные функции RX. Plug-Free может перезапустить приёмник.": "RX-specific functions. Plug-Free may restart the receiver.",
    "Safety Track": "Safety Track",
    "Резервная дорожка с пониженным уровнем.": "A backup track recorded at a lower level.",
    "RX Clipping Control": "RX Clipping Control",
    "Ограничение клиппинга на стороне приёмника.": "Clipping protection on the receiver.",
    "Автоматическое выключение": "Auto power-off",
    "Автоотключение при бездействии.": "Automatically powers off when idle.",
    "Питание вслед за камерой": "Power with camera",
    "Приёмник включается и выключается вместе с камерой.": "The receiver powers on and off with the camera.",
    "Изменение параметра может перезапустить RX.": "Changing this option may restart the RX.",

    # Transmitters
    "Ожидание передатчика": "Waiting for transmitter",
    "Усиление микрофона": "Microphone gain",
    "Выбери уровень от −12 до +12 dB и нажми «Применить». Значение обновится после подтверждения приёмником.": "Choose a level from −12 to +12 dB and click Apply. The value updates after the receiver confirms it.",
    "Тембр обработки голоса для этого передатчика.": "Voice processing tone for this transmitter.",
    "REC: — · свободная память: —": "REC: — · free storage: —",
    "Каждый передатчик управляется отдельно. Усиление и Voice Tone находятся прямо в его карточке.": "Each transmitter is controlled independently. Gain and Voice Tone are available on its card.",
    "Общие настройки TX": "Shared TX settings",
    "Эти параметры применяются ко всем подключённым передатчикам.": "These settings apply to all connected transmitters.",
    "Шумоподавление": "Noise cancellation",
    "Off отключает шумоподавление; Basic и Strong задают интенсивность.": "Off disables noise cancellation; Basic and Strong set its intensity.",
    "Кнопка шумоподавления TX": "TX noise-cancellation button",
    "Разрешить переключение NC физической кнопкой.": "Allow NC to be toggled with the physical button.",
    "Ослабляет низкочастотный шум.": "Reduces low-frequency noise.",
    "Защита сигнала передатчика от перегрузки.": "Protects the transmitter signal from clipping.",
    "Адаптивное выравнивание громкости.": "Adaptive loudness balancing.",
    "Автоотключение TX": "TX auto power-off",
    "Выключить индикатор TX": "Turn off TX LED",
    "Управление световым индикатором передатчика.": "Controls the transmitter status LED.",
    "Виброотклик · все TX": "Vibration · all TX units",
    "На Mini 2S виброотклик применяется ко всей группе подключённых TX.": "On Mini 2S, vibration is a shared setting for all connected TX units.",
    "Индивидуальное управление": "Individual controls",
    "Отдельный уровень усиления и тембр для каждого подключённого TX. Значение считается применённым только после чтения его обратно из приёмника.": "Independent gain and voice tone for each connected TX. A value is considered applied only after it is read back from the receiver.",
    "Подключён": "Connected",
    "Ожидание": "Waiting",

    # Recording
    "Управление записью и параметрами памяти каждого передатчика.": "Manage recording and storage settings for each transmitter.",
    "Выбор передатчика": "Select transmitter",
    "Параметры записи применяются только к выбранному TX.": "Recording settings apply only to the selected TX.",
    "Передатчик": "Transmitter",
    "Общая ёмкость": "Total capacity",
    "Значение по данным протокола": "Value reported by the protocol",
    "Остаток": "Remaining",
    "Управление записью": "Recording controls",
    "REC, формат файла и автоматическое начало записи.": "REC, file format, and automatic recording start.",
    "Внутренняя запись (REC)": "Internal recording (REC)",
    "Начать или остановить локальную запись на TX.": "Start or stop local recording on the TX.",
    "Запись с расширенным динамическим диапазоном.": "Recording with extended dynamic range.",
    "Параметр обработки внутреннего файла.": "Internal file processing option.",
    "Совместимость с соответствующими приёмниками.": "Compatibility with the corresponding receivers.",
    "Автозапись при включении TX с Mini 2S RX.": "Automatically starts recording when the TX powers on with a Mini 2S RX.",
    "Автозапись при подключении к RX.": "Automatically starts recording when connected to the RX.",
    "Автозапись в режиме низкого энергопотребления.": "Automatic recording in low-power mode.",
    "Циклическая запись.": "Loop recording.",
    "REC Stop Lock": "REC Stop Lock",
    "Блокировка остановки внутренней записи кнопкой REC. Это настройка защиты, а не команда остановки.": "Prevents stopping internal recording with the REC button. This is a protection setting, not a stop command.",
    "🔥 Форматировать память выбранного TX…": "🔥 Format selected TX storage…",
    "🔥 Форматирование TX{index}…": "🔥 Formatting TX{index}…",
    "Виброотклик передатчика.": "Transmitter vibration feedback.",
    "Остановить запись выбранного TX": "Stop recording on selected TX",
    "Форматировать память выбранного TX…": "Format selected TX storage…",
    "Форматирование необратимо удаляет все внутренние записи выбранного передатчика.": "Formatting permanently deletes all internal recordings on the selected transmitter.",
    "Передатчик не подключён": "Transmitter not connected",
    "Raw / 10 из статуса Mini 2S": "Raw / 10 from Mini 2S status",
    "подключён": "connected",
    "не подключён": "not connected",

    # Configuration and diagnostics
    "JSON-профили, полный снимок состояния и журнал USB-сессии.": "JSON profiles, full device-state snapshot, and USB session log.",
    "JSON-конфигурация": "JSON configuration",
    "Формат совместим с dji-mic-mo: rx, tx, tx1, tx2, tx3, tx4.": "Format is compatible with dji-mic-mo: rx, tx, tx1, tx2, tx3, tx4.",
    "Импорт JSON…": "Import JSON…",
    "Экспорт текущей конфигурации…": "Export current configuration…",
    "Текущее состояние": "Current state",
    "Последний декодированный снимок устройства.": "Most recently decoded device snapshot.",
    "Журнал событий": "Event log",
    "Сообщения соединения, чтения USB и отправки команд.": "Connection, USB read, and command transmission messages.",
    "Импорт конфигурации": "Import configuration",
    "Ошибка импорта": "Import error",
    "Экспорт конфигурации": "Export configuration",
    "Применить конфигурацию": "Apply configuration",
    "Экспорт": "Export",
    "Конфигурация сохранена.": "Configuration saved.",
    "Ошибка экспорта": "Export error",
    "Некорректная конфигурация": "Invalid configuration",
    "Конфигурация": "Configuration",
    "В JSON нет применимых настроек.": "The JSON contains no applicable settings.",

    # Reusable controls / dynamic fragments
    "Отправка…": "Sending…",
    "Нет подтверждения": "Not confirmed",
    "не считано": "not read",
    "Ожидание статуса": "Waiting for status",
    "Состояние ещё не получено от RX; штрих означает неизвестное значение.": "No state has been received from the RX yet; the dash means unknown.",
    "Команда отправлена; ожидается подтверждение от RX.": "Command sent; waiting for confirmation from the RX.",
    "Состояние восстановлено по последнему подтверждённому статусу RX.": "State restored from the last confirmed RX status.",
    "Состояние получено из последнего статуса RX.": "State received in the latest RX status.",
    "Текущее значение ещё не получено от RX.": "The current value has not been received from the RX yet.",
    "Текущее значение получено из последнего статуса RX.": "The current value was received in the latest RX status.",
    "Полный заряд": "Full",
    "Хороший": "Good",
    "Низкий": "Low",
    "Очень низкий": "Very low",
    "Критический": "Critical",
    "Уровень заряда не считан": "Battery level not read",
    "Уровень заряда неизвестен": "Battery level unknown",
    "Заряжается": "Charging",
    ", заряжается": ", charging",
    "{title}: уровень заряда": "{title}: battery level",
    "{label}; код индикатора {level} из 7{charging_text}": "{label}; gauge code {level} of 7{charging_text}",
    "Выбери точное значение усиления": "Choose an exact gain value",
    "Применить": "Apply",
    "Отправить выбранное усиление передатчику": "Send the selected gain to the transmitter",
    "ожидается подтверждение": "awaiting confirmation",
    "не применено": "not applied",
    "подтверждено": "confirmed",
    "без изменений": "unchanged",
    "отправка, ждём подтверждение…": "sending; waiting for confirmation…",
    "устройство не подтвердило": "not confirmed by device",
    "ожидание статуса": "waiting for status",
    "подтверждено устройством": "confirmed by device",
    "текущее значение": "current value",
    "Шумоподавление (общее):": "Noise cancellation (global):",
    "Усиление:": "Gain:",
    "Тембр:": "Voice tone:",
    "Запись:": "Recording:",
    "Память": "Storage",
    "память": "storage",
    "ВНИМАНИЕ:": "WARNING:",
    "Продолжить?": "Continue?",
    "Форматирование внутренней памяти": "Format internal storage",
    "ВНИМАНИЕ: будут безвозвратно удалены все записи во внутренней памяти {tx_name}.\n\nПродолжить?": "WARNING: all recordings in {tx_name} internal storage will be permanently deleted.\n\nContinue?",
    "Форматирование {tx_name}": "Formatting {tx_name}",
    "Будет отправлено команд: {count}. Устройство может перезапустить отдельные функции.{warning} Продолжить?": "{count} command(s) will be sent. The device may restart some functions.{warning} Continue?",
    "ВНИМАНИЕ: Plug-Free может перезапустить приёмник и прервать USB-соединение.": "WARNING: Plug-Free may restart the receiver and interrupt the USB connection.",
    "Изменение этой настройки может перезапустить приёмник и на короткое время прервать USB-соединение. Продолжить?": "Changing this setting may restart the receiver and briefly interrupt the USB connection. Continue?",
    "История скалярных значений inputLevel из статуса Mini 2S. Это телеметрия уровня, не аудио PCM.": "History of scalar inputLevel values from Mini 2S status. This is level telemetry, not PCM audio.",
    "Нет данных уровня": "No input-level data",
    "Форматирование отклонено:": "Formatting rejected:",
    "Команда не отправлена: USB-подключение отсутствует.": "Command not sent: no USB connection.",
    "Конфигурация не применена: USB-подключение отсутствует.": "Configuration not applied: no USB connection.",
    "Отключено": "Disconnected",
    "Связь прервана · выполняется переподключение…": "Connection interrupted · reconnecting…",
    "Переподключение USB…": "Reconnecting USB…",
    "USB открыт · проверяем модель приёмника…": "USB opened · checking receiver model…",
    "DJI Mic Mini 2S подключён": "DJI Mic Mini 2S connected",
    "ВЕРСИЯ {version}": "VERSION {version}",
    # Service and USB diagnostics translation catalog
    'Файл журнала: {path}': 'Log file: {path}',
    'USB-поток ещё завершает чтение; повторный запуск не будет создан параллельно.': 'The USB worker is still finishing a read; a parallel worker will not be started.',
    'Команда не поставлена в очередь: достигнут предел': 'Command not queued: queue limit reached',
    'Дождись обработки предыдущих изменений.': 'Wait for the previous changes to be processed.',
    'Очередь: заменено устаревшее значение на новое —': 'Queue: replaced an outdated value with a newer one —',
    'В очереди:': 'Queued:',
    'USB: поиск DJI Mic Mini 2S...': 'USB: searching for DJI Mic Mini 2S...',
    'USB: выполняется повторный поиск по запросу пользователя.': "USB: retrying the search at the user's request.",
    'Приёмник не найден · повторный поиск…': 'Receiver not found · searching again…',
    'Обнаружено устройств:': 'Devices found:',
    'Выбрано': 'Selected',
    'USB: фоновый поток остановлен.': 'USB: background worker stopped.',
    'неподдерживаемая модель': 'unsupported model',
    'Отключено до подтверждения модели': 'Disconnected until the model is verified',
    'USB-сеанс завершён': 'USB session ended',
    'USB: сеанс завершён; повторный поиск устройства.': 'USB: session ended; searching for the device again.',
    'USB: сброшен stall Bulk IN 0x84; чтение продолжено без перезапуска RX.': 'USB: cleared Bulk IN 0x84 stall; reading resumed without restarting the RX.',
    'USB: не удалось очистить stall IN 0x84:': 'USB: failed to clear IN 0x84 stall:',
    'USB: stall на Bulk OUT 0x04; очищаю endpoint и повторяю пакет один раз.': 'USB: Bulk OUT 0x04 stalled; clearing the endpoint and retrying the packet once.',
    'Bulk OUT 0x04 всё ещё не работает после clear_halt:': 'Bulk OUT 0x04 is still failing after clear_halt:',
    'USB: Bulk OUT 0x04 восстановлен; повторная передача завершена.': 'USB: Bulk OUT 0x04 recovered; packet retransmission completed.',
    'Команды форматирования никогда не повторяются автоматически.': 'Formatting commands are never retried automatically.',
    'Отменено команд:': 'Commands cancelled:',
    'Отменено опасных команд форматирования:': 'Destructive formatting commands cancelled:',
    'они не будут автоматически повторяться.': 'they will not be retried automatically.',
    'Подтверждение обновлено: для': 'Confirmation updated: the latest selected value is now awaited for',
    'ожидается последнее выбранное значение.': 'the latest selected value.',
    'СТАТУС УСТРОЙСТВА:': 'DEVICE STATUS:',
    'усиление подтверждено чтением:': 'gain confirmed by read-back:',
    'Статус': 'Status',
    'Статус RX:': 'RX status:',
    'ПОДТВЕРЖДЕНО устройством:': 'CONFIRMED by device:',
    'НЕ ПОДТВЕРЖДЕНО:': 'NOT CONFIRMED:',
    'Команда была отправлена, но новое значение не пришло в статусе Mini 2S.': 'The command was sent, but the new value was not reported in the Mini 2S status.',
    'Отправлена синхронизация даты/времени; настройки пойдут по одной команде.': 'Date/time synchronization sent; settings will be sent one command at a time.',
    'больше не подтверждён как Mini 2S.': 'is no longer verified as a Mini 2S.',
    'Без изменений:': 'Unchanged:',
    'уже имеет нужное значение.': 'already has the requested value.',
    'Команда отклонена локально': 'Command rejected locally',
    'USB OUT ошибка для': 'USB OUT error for',
    'ОТПРАВЛЕНО:': 'SENT:',
    'байт. Ожидается чтение значения из статуса 0x03.': 'bytes. Waiting for the value to be read from status 0x03.',
    'ожидается подтверждение в статусном пакете 0x03.': 'waiting for confirmation in status packet 0x03.',
    'Режим каналов:': 'Channel mode:',
    'USB: сохранено для повторной отправки настроек без подтверждения: ': 'USB: preserved settings for retry after missing confirmation: ',
    'Не удалось перечислить USB interface descriptors:': 'Failed to enumerate USB interface descriptors:',
    'Не удалось добавить каталог libusb DLL:': 'Could not add the libusb DLL directory:',
    'Не удалось загрузить libusb1 backend.': 'Failed to load the libusb1 backend.',
    'Причина:': 'Reason:',
    'PyUSB не смог создать libusb1 backend.': 'PyUSB could not create a libusb1 backend.',
    'Путь libusb:': 'libusb path:',
    'Проверь целостность пакета libusb-package в .venv и наличие': 'Check the libusb-package installation in .venv and make sure',
    'в portable-сборке. Небезопасный backend по умолчанию': 'is present in the portable build. An unsafe default backend',
    'не используется.': 'is not used.',
    'Ошибка перечисления USB через libusb1:': 'USB enumeration error through libusb1:',
    'USB: пропущен дескриптор, который не удалось прочитать:': 'USB: skipped a descriptor that could not be read:',
    'Не удалось прочитать USB configuration descriptor;': 'Could not read the USB configuration descriptor;',
    'последняя ошибка:': 'last error:',
    'Не удалось захватить DJI vendor interface 4 / alt 1.': 'Could not claim DJI vendor interface 4 / alt 1.',
    'Проверь, что WinUSB установлен именно для Interface 4 и что': 'Make sure WinUSB is installed for Interface 4 and that',
    'другой процесс не удерживает интерфейс.': 'no other process is holding the interface.',
    'Ошибка:': 'Error:',
}


# Compact dashboard, live telemetry meter and storage browser translations.
_TRANSLATIONS.update({
    "Ожидание": "Waiting",
    "⌁  ПОКАЗАТЬ": "⌁  SHOW",
    "⌁  СКРЫТЬ": "⌁  HIDE",
    "Входной уровень": "Input level",
    "Входной уровень по телеметрии Mini 2S, 0–100%.": "Mini 2S input-level telemetry, 0–100%.",
    "Сегментный индикатор по коду батареи Mini 2S, без процентов.": "Segmented battery indicator based on the Mini 2S battery code, not a percentage.",
    "Полный заряд": "Full",
    "Высокий": "High",
    "Хороший": "Good",
    "Средний": "Medium",
    "Низкий": "Low",
    "Очень низкий": "Very low",
    "Критический": "Critical",
    "Код индикатора Mini 2S: {level} из 7; активны сегменты: {segments} из 5{charging}": "Mini 2S battery indicator code: {level} of 7; active segments: {segments} of 5{charging}",
    ", идёт зарядка": ", charging",
    "Внутреннее хранилище": "Internal storage",
    "Просмотр и экспорт WAV-записей, доступных на подключённом накопителе Mini 2S.": "Browse and export WAV recordings available on a connected Mini 2S storage volume.",
    "Для доступа подключи передатчик магнитным кабелем или стандартный зарядный кейс Mini 2S по USB-C.": "To access storage, connect a transmitter with the magnetic cable or connect the standard Mini 2S charging case over USB-C.",
    "Открыть хранилище записей…": "Browse recording storage…",
    "Внутреннее хранилище DJI Mic Mini 2S": "DJI Mic Mini 2S internal storage",
    "Экспорт записей": "Export recordings",
    "Записи передатчиков": "Transmitter recordings",
    "Подключи TX магнитным кабелем или стандартный кейс Mini 2S к ПК по USB-C. Маленький кейс комплекта с Mobile RX не поддерживает экспорт.": "Connect a TX with its magnetic cable or connect the standard Mini 2S case to the PC over USB-C. The small case supplied with the Mobile RX kit does not support export.",
    "Беспроводной экспорт через RX пока не подтверждён для Mini 2S. В этой версии доступен только штатно смонтированный USB-накопитель.": "Wireless export through the RX has not been verified for Mini 2S. This build supports storage volumes mounted over USB only.",
    "Нажми «Обновить», чтобы найти накопители.": "Click Refresh to scan for storage volumes.",
    "TX": "TX",
    "Тип": "Type",
    "● REC": "● REC",
    "◌ REC…": "◌ REC…",
    "Кнопка начинает запись, а при активной записи останавливает её.": "The button starts recording and stops it while recording is active.",
    "Команда записи отправлена; ожидается подтверждение статуса TX.": "Recording command sent; waiting for TX status confirmation.",
    "Приёмник не подтвердил изменение состояния записи. Проверь статус TX.": "The receiver did not confirm the recording state change. Check TX status.",
    "Запись идёт. Нажми REC, чтобы остановить запись этого TX.": "Recording is active. Press REC to stop recording on this TX.",
    "Начать внутреннюю запись на этом передатчике.": "Start internal recording on this transmitter.",
    "Кнопка доступна после подключения TX.": "This button is available when the TX is connected.",
    "Дата и время": "Date and time",
    "Файл": "File",
    "Размер": "Size",
    "Накопитель": "Volume",
    "Папка": "Folder",
    "Обновить": "Refresh",
    "Открыть файл": "Open file",
    "Открыть папку": "Open folder",
    "Скопировать выбранное…": "Copy selected…",
    "Закрыть": "Close",
    "Найдено файлов: {count} · общий объём: {size}": "Files found: {count} · total size: {size}",
    "Записи не найдены. Проверь подключение кабеля и наличие папок TX_MIC… на диске. Если включена защита паролем, временно отключи её в DJI Mimo.": "No recordings found. Check the cable and look for TX_MIC… folders on the volume. If password protection is enabled, temporarily disable it in DJI Mimo.",
    "Сначала выбери файл в списке.": "Select a file in the list first.",
    "Хранилище": "Storage",
    "Папка для экспорта записей": "Select an export folder",
    "Сначала выбери один или несколько файлов.": "Select one or more files first.",
    "Копирование файлов…": "Copying files…",
    "Копирование: {name} · {done} / {total}": "Copying: {name} · {done} / {total}",
    "Скопировано файлов: {copied}. Ошибок: {failed}.": "Files copied: {copied}. Errors: {failed}.",
    "Экспорт завершён с ошибками": "Export completed with errors",
    "Экспорт завершён": "Export completed",
    "Выбери папку для экспорта записей": "Choose a folder for exported recordings",
    "Оригинал": "Original",
    "Обработанный": "Edited",
    "WAV": "WAV",
    "Подключён": "Connected",
    "Ожидание": "Waiting",
    "●  ПРИЁМНИК ПОДКЛЮЧЁН": "●  RECEIVER CONNECTED",
    "●  ОЖИДАНИЕ УСТРОЙСТВА": "●  WAITING FOR DEVICE",
    "НЕ ПОДКЛЮЧЁН": "NOT CONNECTED",
    "ПОДКЛЮЧЁН": "CONNECTED",
    "Шумоподавление: —": "NC: —",
    "Шумоподавление:": "NC:",
    "Шумоподавление (общее): —": "Noise cancellation (shared): —",
    "Тембр: —": "Voice tone: —",
    "Усиление: —": "Gain: —",
    "Запись: — · Память: —": "Recording: — · Storage: —",
    "Шумоподавление: {value}": "NC: {value}",
    "Шумоподавление (общее): {value}": "Noise cancellation (shared): {value}",
    "Тембр: {value}": "Tone: {value}",
    "Усиление: {value} dB": "Gain: {value} dB",
    "{rec}  ·  Ёмкость {total} / Доступно {remaining}": "{rec}  ·  Capacity {total} / Available {remaining}",
    "Нажми «Обновить», чтобы найти накопители.": "Click Refresh to scan for storage volumes.",
})


def get_language() -> str:
    return _LANGUAGE


def set_language(language: str) -> str:
    global _LANGUAGE
    value = str(language).strip().lower()
    _LANGUAGE = value if value in _SUPPORTED else "en"
    return _LANGUAGE


def load_saved_language() -> str:
    settings = QSettings("No horizon", "DJI Mic Hub")
    return set_language(settings.value("ui/language", "en", type=str))


def save_language(language: str) -> str:
    value = set_language(language)
    settings = QSettings("No horizon", "DJI Mic Hub")
    settings.setValue("ui/language", value)
    settings.sync()
    return value


def tr(text: str) -> str:
    if _LANGUAGE != "en" or not text:
        return text
    exact = _TRANSLATIONS.get(text)
    if exact is not None:
        return exact
    translated = text
    for source in sorted(_TRANSLATIONS, key=len, reverse=True):
        if source in translated:
            translated = translated.replace(source, _TRANSLATIONS[source])
    return translated


def _get_source(widget: QWidget, key: str, current: str) -> str:
    last = widget.property(f"_dji_last_{key}")
    source = widget.property(f"_dji_source_{key}")
    if source is None or current != last:
        source = current
        widget.setProperty(f"_dji_source_{key}", source)
    return str(source)


def translate_widget_tree(root: QWidget) -> None:
    """Translate visible text while retaining a stable Russian source per widget."""
    widgets = [root, *root.findChildren(QWidget)]
    text_widgets = (QLabel, QPushButton, QToolButton, QCheckBox, QGroupBox)
    for widget in widgets:
        if isinstance(widget, text_widgets):
            source = _get_source(widget, "text", widget.text())
            translated = tr(source)
            widget.setText(translated)
            widget.setProperty("_dji_last_text", translated)
        if isinstance(widget, QComboBox):
            for index in range(widget.count()):
                current = widget.itemText(index)
                original = widget.itemData(index, Qt.ItemDataRole.UserRole + 1)
                if original is None or current != widget.itemData(index, Qt.ItemDataRole.UserRole + 2):
                    original = current
                    widget.setItemData(index, original, Qt.ItemDataRole.UserRole + 1)
                translated = tr(str(original))
                widget.setItemText(index, translated)
                widget.setItemData(index, translated, Qt.ItemDataRole.UserRole + 2)
        if isinstance(widget, (QLineEdit, QPlainTextEdit)):
            source = _get_source(widget, "placeholder", widget.placeholderText())
            translated = tr(source)
            widget.setPlaceholderText(translated)
            widget.setProperty("_dji_last_placeholder", translated)
        tooltip = widget.toolTip()
        if tooltip:
            source = _get_source(widget, "tooltip", tooltip)
            translated = tr(source)
            widget.setToolTip(translated)
            widget.setProperty("_dji_last_tooltip", translated)

# Full-width main workspace and compact navigation translations.
_TRANSLATIONS.update({
    "Назад": "Back",
    "RX подключён": "RX CONNECTED",
    "Поиск RX…": "SEARCHING RX…",
    "Открыть управление внутренней записью и памятью передатчиков": "Open internal recording and transmitter storage controls",
    "Конфигурация и журнал": "Configuration & Log",
    "Настройки RX": "RX SETTINGS",
    "Общие настройки TX": "SHARED TX SETTINGS",
    "Усиление и тембр каждого TX — в его карточке.": "Gain and voice tone for each TX are available on its card.",
    "Режим каналов": "Channel mode",
    "Индивидуально для этого TX.": "Individual setting for this TX.",
    "Усиление": "Gain",
    "−12…+12 dB": "−12…+12 dB",
    "●  НЕ ПОДКЛЮЧЁН": "●  DISCONNECTED",
    "●  ПОДКЛЮЧЁН": "●  CONNECTED",
    "Передатчик не обнаружен в последнем статусе RX.": "Transmitter not present in the latest RX status.",
    "Передатчик подтверждён текущей телеметрией RX.": "Transmitter presence confirmed by current RX telemetry.",
    "REC: — · свободная память: —": "REC: — · free storage: —",
    "{rec} · Память {remaining} / {total}": "{rec} · Storage {remaining} / {total}",
    "Крупный индикатор батареи Mini 2S; процент приблизительный, исходный статус имеет 7 уровней.": "Large Mini 2S battery indicator; percentage is approximate because the device reports 7 discrete levels.",
    "Оценка заряда: {percent}% по 7-уровневому коду Mini 2S (не точное измерение). Код: {level} из 7{charging}": "Estimated charge: {percent}% based on the 7-step Mini 2S code (not a precise measurement). Code: {level} of 7{charging}",
    "Входной уровень по телеметрии Mini 2S, 0–100%.": "Mini 2S input-level telemetry, 0–100%.",
})


# Transmitter vibration styling, two-column recording options and in-window WAV playback.
_TRANSLATIONS.update({
    "Виброотклик TX ещё не считан из статуса приёмника.": "TX vibration state has not yet been read from the receiver.",
    "Кнопка виброотклика доступна после подключения TX.": "Vibration control is available when the TX is connected.",
    "Команда виброотклика отправлена; ожидается подтверждение от TX.": "Vibration command sent; waiting for TX confirmation.",
    "TX не подтвердил изменение виброотклика. Проверь связь и статус передатчика.": "The TX did not confirm the vibration change. Check the transmitter connection and status.",
    "Виброотклик TX включён. Нажми, чтобы выключить.": "TX vibration is on. Click to turn it off.",
    "Виброотклик TX выключен. Нажми, чтобы включить.": "TX vibration is off. Click to turn it on.",
    "Встроенное прослушивание": "Built-in playback",
    "Выбери WAV-файл в списке, чтобы прослушать его здесь.": "Select a WAV file in the list to play it here.",
    "▶ Прослушать": "▶ Play recording",
    "Пауза / продолжить": "Pause / resume",
    "Остановить воспроизведение": "Stop playback",
    "Пауза": "Pause",
    "Продолжить воспроизведение": "Resume playback",
    "Прослушать выбранную WAV-запись внутри окна хранилища.": "Play the selected WAV recording inside the storage window.",
    "Встроенное воспроизведение недоступно в этой сборке.": "Built-in playback is not available in this build.",
    "Встроенное воспроизведение недоступно: модуль Qt Multimedia не установлен.": "Built-in playback is unavailable: the Qt Multimedia module is not installed.",
    "Сначала выбери WAV-файл в списке.": "Select a WAV file in the list first.",
    "Выбранный аудиофайл недоступен для воспроизведения.": "The selected audio file is not available for playback.",
    "Воспроизведение: {name}": "Playing: {name}",
    "Ошибка воспроизведения: {error}": "Playback error: {error}",
    "неизвестная ошибка": "unknown error",
})


# Stable TX selector, format activity feedback, shared vibration and corrected REC semantics.
_TRANSLATIONS.update({
    "REC Stop Lock": "REC Stop Lock",
    "Виброотклик · все TX": "Vibration · all TX units",
    "На Mini 2S виброотклик применяется ко всей группе подключённых TX.": "On Mini 2S, vibration is a shared setting for all connected TX units.",
    "Блокировка остановки внутренней записи кнопкой REC. Это настройка защиты, а не команда остановки.": "Prevents stopping internal recording with the REC button. This is a protection setting, not a stop command.",
    "🔥 Форматировать память выбранного TX…": "🔥 Format selected TX storage…",
    "🔥 Форматирование TX{index}…": "🔥 Formatting TX{index}…",
})


# Shared TX header: standalone icon-only group vibration control.
_TRANSLATIONS.update({
    "Общий виброотклик": "Shared vibration",
    "Управление виброоткликом всех подключённых передатчиков Mini 2S.": "Control vibration feedback for all connected Mini 2S transmitters.",
    "Общий виброотклик для подключённых TX. Нажми, чтобы включить; состояние уточняется по RX.": "Shared vibration for connected TX units. Click to enable; state is being read from the RX.",
    "Общий виброотклик доступен после подключения RX и хотя бы одного TX.": "Shared vibration is available after the RX and at least one TX are connected.",
    "Команда общего виброотклика отправлена; ожидается подтверждение от RX.": "Shared vibration command sent; waiting for RX confirmation.",
    "RX не подтвердил изменение общего виброотклика. Проверь связь с приёмником и TX.": "The RX did not confirm the shared vibration change. Check the receiver and TX connection.",
    "Общий виброотклик включён для всех подключённых TX. Нажми, чтобы выключить.": "Shared vibration is enabled for all connected TX units. Click to disable.",
    "Общий виброотклик выключен для всех подключённых TX. Нажми, чтобы включить.": "Shared vibration is disabled for all connected TX units. Click to enable.",
})

# Storage controls: guarded rename and permanent delete for mounted TX WAV recordings.
_TRANSLATIONS.update({
    "Изменить имя WAV-файла непосредственно во внутреннем хранилище TX.": "Rename a WAV file directly on the TX internal storage volume.",
    "Безвозвратно удалить выбранные WAV-файлы из внутреннего хранилища TX.": "Permanently delete selected WAV files from TX internal storage.",
    "Переименовать": "Rename",
    "Удалить": "Delete",
    "Переименование записи": "Rename recording",
    "Выбери ровно одну WAV-запись.": "Select exactly one WAV recording.",
    "Новое имя файла (расширение .wav добавится автоматически):": "New filename (the .wav extension is added automatically):",
    "Имя файла будет изменено непосредственно во внутреннем хранилище TX. DJI Mimo или прошивка передатчика могут ожидать исходный формат имени. Сначала скопируй важную запись на компьютер. Продолжить?": "The filename will be changed directly on the TX internal storage. DJI Mimo or the transmitter firmware may expect the original filename format. Copy important recordings to the computer first. Continue?",
    "Подтверждение переименования": "Confirm rename",
    "Не удалось переименовать запись": "Could not rename recording",
    "Файл не изменён: {error}": "The file was not changed: {error}",
    "Переименовано: {name}": "Renamed: {name}",
    "Удаление записей": "Delete recordings",
    "Сначала выбери один или несколько файлов.": "Select one or more files first.",
    "\n… и ещё {count}": "\n… and {count} more",
    "Безвозвратно удалить {count} WAV-записей из внутреннего хранилища?": "Permanently delete {count} WAV recording(s) from internal storage?",
    "Убедись, что внутренняя запись остановлена и накопитель не используется другим приложением.": "Make sure internal recording has stopped and the storage volume is not in use by another application.",
    "Удалённые файлы нельзя восстановить из этой программы. Продолжить?": "Deleted files cannot be recovered from this application. Continue?",
    "Подтверждение удаления": "Confirm deletion",
    "Удалено файлов: {deleted}. Ошибок: {failed}.": "Files deleted: {deleted}. Errors: {failed}.",
    "Удаление завершено с ошибками": "Deletion completed with errors",
    "Удаление завершено": "Deletion completed",
})
