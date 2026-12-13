"""Static import-contract checks run before PyInstaller packaging."""

import ast
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _classes(path: Path) -> set[str]:
    tree = ast.parse(path.read_text(encoding="utf-8-sig"))
    return {node.name for node in tree.body if isinstance(node, ast.ClassDef)}


def test_every_widget_imported_by_pages_is_defined():
    widgets_path = ROOT / "dji_mic_hub" / "ui" / "widgets.py"
    pages_path = ROOT / "dji_mic_hub" / "ui" / "pages.py"
    defined = _classes(widgets_path)
    tree = ast.parse(pages_path.read_text(encoding="utf-8-sig"))
    imported = set()
    for node in tree.body:
        if isinstance(node, ast.ImportFrom) and node.module == "widgets":
            imported.update(alias.name for alias in node.names)
    missing = sorted(imported - defined)
    assert not missing, f"pages.py imports missing widget classes: {missing}"


def test_battery_bar_exposes_page_api():
    widgets_path = ROOT / "dji_mic_hub" / "ui" / "widgets.py"
    tree = ast.parse(widgets_path.read_text(encoding="utf-8-sig"))
    battery = next(
        (node for node in tree.body if isinstance(node, ast.ClassDef) and node.name == "BatteryBar"),
        None,
    )
    assert battery is not None, "BatteryBar class is missing"
    methods = {node.name for node in battery.body if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))}
    assert "set_battery" in methods, "BatteryBar.set_battery() is required by OverviewPage and TX cards"


def test_every_referenced_qt_class_in_widgets_is_imported():
    """Prevent runtime NameError from an omitted QtWidgets import."""
    import re

    widgets_path = ROOT / "dji_mic_hub" / "ui" / "widgets.py"
    tree = ast.parse(widgets_path.read_text(encoding="utf-8-sig"))
    imported = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom) and node.module and node.module.startswith("PySide6"):
            imported.update(alias.asname or alias.name for alias in node.names)
    referenced = {
        node.id for node in ast.walk(tree)
        if isinstance(node, ast.Name) and re.match(r"^Q[A-Z]", node.id)
    }
    missing = sorted(referenced - imported)
    assert not missing, f"widgets.py references Qt classes that are not imported: {missing}"


def test_battery_bar_uses_mini2s_ordinal_gauge_not_percentages():
    widgets_path = ROOT / "dji_mic_hub" / "ui" / "widgets.py"
    source = widgets_path.read_text(encoding="utf-8-sig")
    assert '1: ("Полный заряд", 5, "good")' in source
    assert '7: ("Критический", 0, "critical")' in source
    assert "integer in self._GAUGE" in source
    assert 'f"{self._level}%"' not in source


def test_main_window_coalesces_state_updates_and_refreshes_only_active_page():
    path = ROOT / "dji_mic_hub" / "ui" / "main_window.py"
    source = path.read_text(encoding="utf-8-sig")
    assert "setInterval(100)" in source
    assert "page = self.stack.currentWidget()" in source
    assert "for page in self._pages" not in source[source.index("def _update_state"):source.index("def _send_setting")]

def test_gain_apply_button_starts_disabled_until_a_draft_exists():
    widgets_path = ROOT / "dji_mic_hub" / "ui" / "widgets.py"
    source = widgets_path.read_text(encoding="utf-8-sig")
    slider_row = source[source.index("class SliderRow(QWidget):"):]
    constructor = slider_row[slider_row.index("    def __init__"):slider_row.index("    def _sync_spin")]
    assert "self.apply_button.setEnabled(False)" in constructor



def test_gain_row_uses_compact_checkmark_and_has_no_duplicate_readback_label():
    widgets_path = ROOT / "dji_mic_hub" / "ui" / "widgets.py"
    source = widgets_path.read_text(encoding="utf-8-sig")
    slider_row = source[source.index("class SliderRow(QWidget):"):]
    constructor = slider_row[slider_row.index("    def __init__"):slider_row.index("    def _sync_spin")]
    assert 'self.apply_button = QPushButton("✓")' in constructor
    assert "setFixedSize(34 if compact else 38, 32)" in constructor
    assert "self.apply_button.setEnabled(False)" in constructor
    assert "self.value_label" not in slider_row


def test_charging_bolt_uses_a_dark_high_contrast_color():
    widgets_path = ROOT / "dji_mic_hub" / "ui" / "widgets.py"
    source = widgets_path.read_text(encoding="utf-8-sig")
    battery_segments = source[source.index("class BatterySegments(QWidget):"):source.index("class BatteryBar(QWidget):")]
    assert 'QColor("#163020")' in battery_segments
    assert 'QColor("#F7FFF0")' not in battery_segments


def test_shared_tx_subheading_is_removed_from_dashboard():
    pages_path = ROOT / "dji_mic_hub" / "ui" / "pages.py"
    source = pages_path.read_text(encoding="utf-8-sig")
    overview = source[source.index("class OverviewPage(ScrollPage):"):source.index("class ReceiverPage(ScrollPage):")]
    assert "Дополнительные общие параметры" not in overview
    assert "self.tx_shared_panel = QWidget()" in overview


def test_toggle_rows_do_not_show_unknown_or_success_labels_at_rest():
    widgets_path = ROOT / "dji_mic_hub" / "ui" / "widgets.py"
    source = widgets_path.read_text(encoding="utf-8-sig")
    toggle = source[source.index("class ToggleRow(QWidget):"):source.index("class ChoiceRow(QWidget):")]
    assert 'self.status.setText(tr("Не считано"))' not in toggle
    assert 'self.status.setText(tr("Подтверждено"))' not in toggle
    assert 'self.status.setText(tr("Отправка…"))' in toggle
    assert 'self.status.setText(tr("Нет подтверждения"))' in toggle
    assert "Qt.CheckState.PartiallyChecked" in toggle
    assert "Состояние ещё не получено от RX; штрих означает неизвестное значение." in toggle


def test_choice_rows_use_a_neutral_placeholder_until_rx_readback():
    widgets_path = ROOT / "dji_mic_hub" / "ui" / "widgets.py"
    source = widgets_path.read_text(encoding="utf-8-sig")
    choice = source[source.index("class ChoiceRow(QWidget):"):source.index("class BatterySegments(QWidget):")]
    assert 'self.combo.addItem("—", "__unknown__")' in choice
    assert 'self.status.setText(tr("Не считано"))' not in choice
    assert 'self.status.setText(tr("Подтверждено"))' not in choice


def test_unknown_toggle_first_click_dispatches_and_then_stays_binary():
    widgets_path = ROOT / "dji_mic_hub" / "ui" / "widgets.py"
    widgets = widgets_path.read_text(encoding="utf-8-sig")
    toggle = widgets[widgets.index("class BinaryUnknownCheckBox(QCheckBox):"):widgets.index("class ChoiceRow(QWidget):")]
    assert "def nextCheckState(self)" in toggle
    assert "self.toggle.clicked.connect(self._handle_clicked)" in toggle
    assert "self.requested.emit(value)" in toggle

    pages_path = ROOT / "dji_mic_hub" / "ui" / "pages.py"
    pages = pages_path.read_text(encoding="utf-8-sig")
    assert "row.requested.connect" in pages
    assert ".toggle.toggled.connect" not in pages


def test_tx_recording_button_uses_device_readback_and_glowing_active_state():
    widgets_path = ROOT / "dji_mic_hub" / "ui" / "widgets.py"
    source = widgets_path.read_text(encoding="utf-8-sig")
    assert "class RecordingButton(QPushButton):" in source
    record = source[source.index("class RecordingButton(QPushButton):"):source.index("class ToggleRow(QWidget):")]
    assert 'self.requested.emit("rec", target)' in record
    assert "self._glow.setBlurRadius(19 if active and not pending else 0)" in record
    assert "self._pending_target" in record
    assert "self._pending_timer.setInterval(6_000)" in record
    assert "REC Stop Lock setting, not a stop command" in record


def test_storage_table_has_typed_sort_items_and_keeps_entry_identity_after_sort():
    pages = (ROOT / "dji_mic_hub" / "ui" / "pages.py").read_text(encoding="utf-8-sig")
    assert "class StorageSortItem(QTableWidgetItem):" in pages
    assert "self.table.setSortingEnabled(True)" in pages
    assert "self.table.sortItems(0, Qt.SortOrder.AscendingOrder)" in pages
    assert "entry = item.data(Qt.ItemDataRole.UserRole)" in pages
    assert 'tr("Тип")' in pages



def test_vibration_is_one_shared_group_setting_not_per_tx_buttons():
    rules = (ROOT / "dji_mic_hub" / "protocol" / "rules.py").read_text(encoding="utf-8-sig")
    tx_shared = rules[rules.index('    "tx": {'):rules.index('    "txi": {')]
    tx_individual = rules[rules.index('    "txi": {'):rules.index("\n}\n\nNODE_ADDRESSES")]
    assert '"vibration": FieldRule(0x03, 9, read_bit(0x01), 0x0004, encode_bool_1' in tx_shared
    assert '"vibration": FieldRule(0x03, 9, read_bit(0x01))' in tx_individual

    pages = (ROOT / "dji_mic_hub" / "ui" / "pages.py").read_text(encoding="utf-8-sig")
    card = pages[pages.index("class TransmitterControlCard(Card):"):pages.index("class TransmittersPage(ScrollPage):")]
    assert "self.vibration_button" not in card
    overview = pages[pages.index("class OverviewPage(ScrollPage):"):pages.index("class ReceiverPage(ScrollPage):")]
    assert 'self.vibration_button = VibrationButton()' in overview
    assert 'shared_heading.addWidget(self.vibration_button, 0, Qt.AlignmentFlag.AlignRight' in overview
    assert 'self.vibration_button.set_vibration_state(shared.get("vibration"), active_count > 0)' in overview
    assert '("vibration", "Виброотклик · все TX"' not in overview
    recording_page = pages[pages.index("class RecordingPage(ScrollPage):"):pages.index("class ConfigurationPage(ScrollPage):")]
    assert '("recStop", "REC Stop Lock"' in recording_page
    assert "self.toggle_grid.addWidget(row, index // 2, index % 2)" in recording_page


def test_storage_browser_has_in_window_qt_multimedia_playback_controls():
    pages = (ROOT / "dji_mic_hub" / "ui" / "pages.py").read_text(encoding="utf-8-sig")
    assert "from PySide6.QtMultimedia import QAudioOutput, QMediaPlayer" in pages
    assert 'self.player.setAudioOutput(self.audio_output)' in pages
    assert 'self.play_button = QPushButton("▶ Прослушать")' in pages
    assert "self.pause_button = QPushButton(\"Ⅱ\")" in pages
    assert "self.stop_button = QPushButton(\"■\")" in pages
    assert "self.seek_slider.sliderMoved.connect(self._seek_to)" in pages
    assert "def play_selected(self)" in pages
    assert "self.player.setSource(QUrl.fromLocalFile(str(entry.path.resolve())))" in pages


def test_recording_tx_selector_keeps_model_stable_and_format_activity_has_feedback():
    pages = (ROOT / "dji_mic_hub" / "ui" / "pages.py").read_text(encoding="utf-8-sig")
    recording = pages[pages.index("class RecordingPage(ScrollPage):"):pages.index("class ConfigurationPage(ScrollPage):")]
    assert "self.tx_selector.clear()" not in recording
    assert "self.tx_selector.setItemText(index, label)" not in recording
    assert "self.tx_selector.addItem(f\"TX{i}\", i - 1)" in recording
    assert "self.selector_status.setText(" in recording
    assert "def on_format_sent(self, tx_index: int)" in recording
    assert "self._format_pulse_timer.start()" in recording
    assert "self._format_finish_timer.start()" in recording
    assert "def _begin_format_fade(self)" in recording
    assert "self._format_fade_animation.start()" in recording
    assert 'self.format_button.setProperty("formatState", "active")' in recording


def test_format_feedback_is_emitted_only_after_successful_usb_write():
    worker = (ROOT / "dji_mic_hub" / "transport" / "worker.py").read_text(encoding="utf-8-sig")
    service = (ROOT / "dji_mic_hub" / "transport" / "service.py").read_text(encoding="utf-8-sig")
    assert "on_format_sent: Callback | None = None" in worker
    assert 'self.on_format_sent(int(request.node[-1]) - 1)' in worker
    assert "format_sent = Signal(int)" in service


def test_gui_preflight_shared_tx_toggle_contract_uses_icon_only_group_vibration():
    pages = (ROOT / "dji_mic_hub" / "ui" / "pages.py").read_text(encoding="utf-8-sig")
    preflight = (ROOT / "scripts" / "preflight.py").read_text(encoding="utf-8-sig")
    required_keys = {
        "noiseCancellationViaButton", "lowCut", "clippingControl",
        "loudnessBalance", "autoOff", "micLedOff",
    }
    for key in required_keys:
        assert f'("{key}",' in pages
        assert f'"{key}"' in preflight
    assert 'self.vibration_button = VibrationButton()' in pages
    assert '"Общий виброотклик"' in pages
    assert "set(overview.shared_toggles) == expected_shared_tx_toggles" in preflight
    assert "set(constructed_pages[2].shared_toggles) == expected_shared_tx_toggles" in preflight
    assert 'overview.vibration_button.click()' in preflight
    assert 'overview.vibration_button.set_vibration_state(True, True)' in preflight
    transmitters = pages[pages.index("class TransmittersPage(ScrollPage):"):pages.index("class _StorageCopyWorker(QThread):")]
    assert 'self.vibration_button = VibrationButton()' in transmitters
    assert 'shared_heading.addWidget(self.vibration_button, 0, Qt.AlignmentFlag.AlignRight' in transmitters
    assert 'self.vibration_button.set_vibration_state(shared.get("vibration"), bool(active))' in transmitters


def test_shared_vibration_button_is_standalone_icon_only_with_tooltip_and_hover_state():
    widgets = (ROOT / "dji_mic_hub" / "ui" / "widgets.py").read_text(encoding="utf-8-sig")
    theme = (ROOT / "dji_mic_hub" / "ui" / "theme.py").read_text(encoding="utf-8-sig")
    button = widgets[widgets.index("class VibrationButton(QPushButton):"):widgets.index("class ToggleRow(QWidget):")]
    assert 'self.setObjectName("SharedTxVibrationButton")' in button
    assert "self.setFixedSize(42, 42)" in button
    assert "self.setText(" not in button
    assert "self.setToolTip(tooltip)" in button
    assert "def cancel_pending(self)" in button
    assert "QPushButton#SharedTxVibrationButton:hover" in theme
    assert 'QPushButton#SharedTxVibrationButton[vibrationState="active"]' in theme


def test_language_selector_popup_is_pinned_below_in_both_locales():
    widgets = (ROOT / "dji_mic_hub" / "ui" / "widgets.py").read_text(encoding="utf-8-sig")
    main_window = (ROOT / "dji_mic_hub" / "ui" / "main_window.py").read_text(encoding="utf-8-sig")
    combo = widgets[widgets.index("class DownwardComboBox(QComboBox):"):widgets.index("class VibrationButton(QPushButton):")]
    assert "def showPopup(self)" in combo
    assert "QTimer.singleShot(0, self._position_popup_below)" in combo
    assert "self.mapToGlobal(QPoint(0, self.height()))" in combo
    assert "popup.setGeometry(x, y, width, height)" in combo
    assert "Never flip upward" in combo
    assert "self.language_combo = DownwardComboBox()" in main_window
    assert "self.language_combo.setMaxVisibleItems(2)" in main_window


def test_recording_page_uses_compact_inline_capacity_metrics():
    pages = (ROOT / "dji_mic_hub" / "ui" / "pages.py").read_text(encoding="utf-8-sig")
    recording = pages[pages.index("class RecordingPage(ScrollPage):"):pages.index("class ConfigurationPage(ScrollPage):")]
    assert "class RecordingMetricPill(QFrame):" in pages
    assert "self.summary_total = RecordingMetricPill(" in recording
    assert "self.summary_remaining = RecordingMetricPill(" in recording
    assert "line.addWidget(self.summary_total)" in recording
    assert "line.addWidget(self.summary_remaining)" in recording
    assert "metrics = QHBoxLayout()" not in recording
    assert "MetricCard(\"Общая ёмкость\"" not in recording
    theme = (ROOT / "dji_mic_hub" / "ui" / "theme.py").read_text(encoding="utf-8-sig")
    assert "QFrame#RecordingMetricPill" in theme
    assert "QLabel#RecordingMetricValue" in theme

def test_storage_browser_has_guarded_rename_and_delete_actions():
    source = (ROOT / "dji_mic_hub" / "ui" / "pages.py").read_text(encoding="utf-8-sig")
    storage = source[source.index("class StorageBrowserDialog(QDialog):"):source.index("class RecordingPage(ScrollPage):")]
    assert 'self.rename_button = QPushButton("Переименовать")' in storage
    assert 'self.delete_button = QPushButton("Удалить")' in storage
    assert 'self.delete_button.setObjectName("Danger")' in storage
    assert 'self.rename_button.clicked.connect(self.rename_selected)' in storage
    assert 'self.delete_button.clicked.connect(self.delete_selected)' in storage
    assert 'QMessageBox.StandardButton.No' in storage
    assert 'def rename_selected(self)' in storage
    assert 'def delete_selected(self)' in storage
    assert 'self.rename_button.setEnabled(len(selected) == 1 and not self._busy)' in storage
    assert 'self.delete_button.setEnabled(has_selection and not self._busy)' in storage



def test_tx_battery_and_estimated_percent_are_in_the_header_top_right():
    pages_path = ROOT / "dji_mic_hub" / "ui" / "pages.py"
    source = pages_path.read_text(encoding="utf-8-sig")
    card = source[source.index("class TransmitterControlCard(Card):"):source.index("class TransmittersPage(ScrollPage):")]
    assert 'self.battery = BatteryBar("")' in card
    assert 'self.battery.setObjectName("TXBattery")' in card
    assert "head.addWidget(" in card
    assert "self.battery, 0," in card
    assert "Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignTop" in card
    assert "self.layout_box.addWidget(self.battery)" not in card
    assert card.index("head.addWidget(") < card.index("self.layout_box.addLayout(head)")
