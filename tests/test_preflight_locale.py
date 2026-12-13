from pathlib import Path


def test_gui_preflight_checks_offline_tooltip_using_active_locale():
    source = (Path(__file__).resolve().parents[1] / "scripts" / "preflight.py").read_text(encoding="utf-8-sig")
    assert "from dji_mic_hub.i18n import get_language, set_language, tr" in source
    assert 'connection.toolTip() == tr("Передатчик не обнаружен в последнем статусе RX.")' in source
    assert 'set_language("en")' in source
    assert 'set_language("ru")' in source
