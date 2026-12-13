from dji_mic_hub.i18n import (
    get_language, load_saved_language, save_language, set_language, tr,
)


def test_english_is_the_default_language():
    previous = get_language()
    try:
        assert set_language("en") == "en"
        assert tr("Обзор") == "Overview"
        assert tr("Переподключить") == "Reconnect"
        assert tr("АУДИОРЕЖИМ") == "AUDIO MODE"
        assert tr("ОБЩАЯ ЁМКОСТЬ") == "TOTAL CAPACITY"
        assert tr("ОСТАТОК") == "REMAINING"
        assert tr("Назад") == "Back"
        assert tr("Общие настройки TX") == "SHARED TX SETTINGS"
        assert tr("Настройки RX") == "RX SETTINGS"
        assert tr("Усиление и тембр каждого TX — в его карточке.") == "Gain and voice tone for each TX are available on its card."
        assert tr("Оценка заряда: {percent}% по 7-уровневому коду Mini 2S (не точное измерение). Код: {level} из 7{charging}").startswith("Estimated charge:")
        assert tr("Язык интерфейса изменён") == "Interface language changed"
    finally:
        set_language(previous)


def test_import_time_default_is_english():
    assert get_language() == "en"


def test_russian_remains_available_as_an_explicit_language():
    previous = get_language()
    try:
        assert set_language("ru") == "ru"
        assert tr("Обзор") == "Обзор"
        assert tr("Переподключить") == "Переподключить"
    finally:
        set_language(previous)


def test_english_catalog_translates_core_ui_and_dynamic_values():
    previous = get_language()
    try:
        assert set_language("en") == "en"
        assert tr("Обзор") == "Overview"
        assert tr("Приёмник") == "Receiver"
        assert tr("Шумоподавление (общее): Strong") == "Noise cancellation (global): Strong"
        assert tr("Усиление: +3 dB") == "Gain: +3 dB"
        assert tr("Остановить запись выбранного TX") == "Stop recording on selected TX"
        assert tr("ИДЁТ ЗАПИСЬ") == "RECORDING"
        assert tr("ОЖИДАНИЕ") == "STANDBY"
        assert tr("Выключить индикатор TX") == "Turn off TX LED"
        assert tr("Экспорт") == "Export"
        assert tr("Переименовать") == "Rename"
        assert tr("Удалить") == "Delete"
        assert tr("Подтверждение удаления") == "Confirm deletion"
        assert tr("—  ·  не считано") == "—  ·  not read"
        assert tr("Состояние ещё не получено от RX; штрих означает неизвестное значение.") == "No state has been received from the RX yet; the dash means unknown."
        assert tr("Команда отправлена; ожидается подтверждение от RX.") == "Command sent; waiting for confirmation from the RX."
        assert tr("Текущее значение ещё не получено от RX.") == "The current value has not been received from the RX yet."
        assert tr("Не удалось захватить DJI vendor interface 4 / alt 1.") == "Could not claim DJI vendor interface 4 / alt 1."
        assert tr("USB: сохранено для повторной отправки настроек без подтверждения: 2.") == "USB: preserved settings for retry after missing confirmation: 2."
    finally:
        set_language(previous)


def test_load_saved_language_defaults_to_english_when_unset(monkeypatch):
    previous = get_language()

    class EmptySettings:
        def __init__(self, organization, application):
            pass

        def value(self, key, default=None, type=None):
            return default

    try:
        monkeypatch.setattr("dji_mic_hub.i18n.QSettings", EmptySettings)
        assert load_saved_language() == "en"
    finally:
        set_language(previous)


def test_language_preference_is_persisted():
    previous = get_language()
    try:
        assert save_language("ru") == "ru"
        assert load_saved_language() == "ru"
        assert save_language("en") == "en"
        assert load_saved_language() == "en"
    finally:
        save_language(previous)


def test_unsupported_language_falls_back_to_english():
    previous = get_language()
    try:
        assert set_language("de") == "en"
        assert tr("Обзор") == "Overview"
    finally:
        set_language(previous)
