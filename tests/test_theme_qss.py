from pathlib import Path

from dji_mic_hub.ui.theme import DARK_QSS, LIGHT_QSS


def test_dark_and_light_theme_style_cards_by_real_object_name():
    assert "QFrame#Card" in DARK_QSS
    assert "QFrame#Card" in LIGHT_QSS
    assert "QFrame.Card {" not in DARK_QSS
    assert "QFrame.Card {" not in LIGHT_QSS


def test_both_themes_paint_scroll_area_viewport_explicitly():
    assert "QScrollArea::viewport" in DARK_QSS
    assert "QScrollArea::viewport" in LIGHT_QSS
    assert "QWidget#ScrollContent" in DARK_QSS
    assert "QWidget#ScrollContent" in LIGHT_QSS
