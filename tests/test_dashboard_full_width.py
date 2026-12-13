from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def read(rel):
    return (ROOT / rel).read_text(encoding="utf-8-sig")


def test_main_window_has_full_width_shell_without_sidebar_or_overview_heading():
    source = read("dji_mic_hub/ui/main_window.py")
    assert "self.sidebar" not in source
    assert "self._nav_buttons" not in source
    assert "page_hint" not in source
    assert "QShortcut(QKeySequence(Qt.Key.Key_Escape), self)" in source
    assert "self._pages = [OverviewPage(), RecordingPage(), ConfigurationPage()]" in source
    assert "self.recording_button = QPushButton" in source
    assert "R11.13" not in source
    assert "R11.14" not in source
    assert "APP_VERSION_DISPLAY" in source
    assert "self.config_button = QPushButton" in source
    assert "def _go_back(self)" in source


def test_main_dashboard_hosts_rx_shared_tx_and_individual_tx_controls():
    source = read("dji_mic_hub/ui/pages.py")
    overview = source[source.index("class OverviewPage(ScrollPage):"):source.index("class ReceiverPage(ScrollPage):")]
    assert 'super().__init__("", "", parent)' in overview  # no Overview title or subtitle
    assert "self.rx_toggles" in overview
    assert "self.shared_toggles" in overview
    assert "self.vibration_button = VibrationButton()" in overview
    assert 'shared_heading.addWidget(self.vibration_button, 0, Qt.AlignmentFlag.AlignRight' in overview
    assert "self.audio_mode" in overview
    assert "self.tx_cards: list[TransmitterControlCard]" in overview
    tx_card = source[source.index("class TransmitterControlCard(Card):"):source.index("class TransmittersPage(ScrollPage):")]
    assert "self.voice_tone = ChoiceRow" in tx_card
    assert "self.gain = SliderRow" in tx_card
    assert "self.level_meter = ToxicLevelMeter()" in tx_card
    assert "self.record_button = RecordingButton()" in tx_card


def test_transmitter_card_header_is_inserted_into_its_layout():
    source = read("dji_mic_hub/ui/pages.py")
    tx_card = source[source.index("class TransmitterControlCard(Card):"):source.index("class TransmittersPage(ScrollPage):")]
    assert "self.product_image.setObjectName(\"TransmitterProductImage\")" in tx_card
    assert "head.addWidget(self.product_image)" in tx_card
    assert "head.addLayout(title_column, 1)" in tx_card
    assert "self.layout_box.addLayout(head)" in tx_card


def test_phone_batteries_show_estimated_percent_and_preserve_raw_level_code():
    source = read("dji_mic_hub/ui/widgets.py")
    assert "_PERCENT_BY_CODE = {1: 100, 2: 85, 3: 70, 4: 55, 5: 35, 6: 15, 7: 5}" in source
    assert "setFixedSize(52, 24)" in source
    assert "not a calibrated measurement" in source
    assert "self._level = parsed" in source


def test_additional_shared_tx_controls_are_always_visible_and_not_collapsible():
    source = read("dji_mic_hub/ui/pages.py")
    overview = source[source.index("class OverviewPage(ScrollPage):"):source.index("class ReceiverPage(ScrollPage):")]
    assert "Дополнительные общие параметры" not in overview
    assert "self.tx_shared_header" not in overview
    assert "self.tx_shared_panel = QWidget()" in overview
    assert "self.tx_shared_panel.hide()" not in overview
    assert "self.tx_shared_button" not in overview
    assert "tx_shared_button.toggled.connect" not in overview
