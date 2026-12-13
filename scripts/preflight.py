"""Import and smoke-test the redesigned full-width dashboard before packaging."""
from __future__ import annotations

import os
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import main  # noqa: F401
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication, QBoxLayout, QFrame
from PySide6.QtGui import QIcon, QPixmap
from dji_mic_hub.ui.widgets import BatteryBar, ChoiceRow, DownwardComboBox, RecordingButton, SliderRow, ToggleRow, ToxicLevelMeter, ReceiverArtworkWidget, VibrationButton
from dji_mic_hub.storage import RecordingEntry
from dji_mic_hub.ui.pages import (
    ConfigurationPage, OverviewPage, ReceiverPage, RecordingPage,
    StorageBrowserDialog, TransmittersPage,
)
from dji_mic_hub.ui.main_window import MainWindow
from dji_mic_hub.resources import asset_path
from dji_mic_hub.i18n import get_language, set_language, tr

app = QApplication.instance() or QApplication([])
assert get_language() == "en", "English must be the default UI language"
set_language("ru")

# Construct page classes still maintained for compatibility and the two
# dedicated destination screens; RX/TX settings are now surfaced on Overview.
page_types = (OverviewPage, ReceiverPage, TransmittersPage, RecordingPage, ConfigurationPage)
constructed_pages = [page_type() for page_type in page_types]
storage_dialog = StorageBrowserDialog()
assert storage_dialog.table.columnCount() == 7
assert storage_dialog.rename_button is not None and not storage_dialog.rename_button.isEnabled()
assert storage_dialog.delete_button is not None and not storage_dialog.delete_button.isEnabled()
assert storage_dialog.player is not None, "Qt Multimedia playback must be available in the supported Windows package."
assert storage_dialog.play_button.text() == "▶ Прослушать"
assert storage_dialog.table.isSortingEnabled()
assert "Mini 2S" in storage_dialog.windowTitle()
# Exercise default TX grouping, all-column sorting keys and selection identity
# with synthetic entries; this is independent of host drive letters.
synthetic_entries = [
    RecordingEntry(Path("E:/TX_MIC001_20261213_100000/TX02_MIC002_20261213_110000_orig.wav"), Path("E:/"), 2, datetime(2026, 12, 13, 11, 0, 0), "orig", 900, datetime(2026, 12, 13, 11, 0, 0)),
    RecordingEntry(Path("D:/TX_MIC001_20261213_100000/TX01_MIC001_20261213_090000_orig.wav"), Path("D:/"), 1, datetime(2026, 12, 13, 9, 0, 0), "orig", 120, datetime(2026, 12, 13, 9, 0, 0)),
    RecordingEntry(Path("D:/TX_MIC001_20261213_100000/TX01_MIC001_20261213_120000_edit.wav"), Path("D:/"), 1, datetime(2026, 12, 13, 12, 0, 0), "edit", 450, datetime(2026, 12, 13, 12, 0, 0)),
]
storage_dialog._populate_entries(synthetic_entries)
assert [storage_dialog.table.item(r, 0).text() for r in range(3)] == ["TX1", "TX1", "TX2"]
assert storage_dialog.table.item(0, 2).text().endswith("120000_edit.wav")
storage_dialog.table.sortItems(4, Qt.SortOrder.AscendingOrder)
assert [storage_dialog.table.item(r, 0).data(Qt.ItemDataRole.UserRole).size for r in range(3)] == [120, 450, 900]
storage_dialog.table.sortItems(0, Qt.SortOrder.AscendingOrder)
storage_dialog.table.selectRow(0)
assert storage_dialog._selected_entries()[0].path.name.endswith("120000_edit.wav")
assert storage_dialog.rename_button.isEnabled() and storage_dialog.delete_button.isEnabled()

overview = constructed_pages[0]
assert overview.header is None, "The primary workspace must not show an Overview page title."
for tx_index, tx_card in enumerate(overview.tx_cards, start=1):
    tx_header = tx_card.layout().itemAt(0).layout()
    assert tx_header is not None, f"TX{tx_index} header layout must be attached to its card."
    assert tx_header.itemAt(0).widget() is tx_card.product_image, f"TX{tx_index} artwork must be in the visible header."
    assert tx_card.name.text() == f"TX{tx_index}", f"TX{tx_index} slot label must be present."
    battery_index = tx_header.indexOf(tx_card.battery)
    assert battery_index == tx_header.count() - 1, f"TX{tx_index} battery must be the rightmost header item."
    battery_item = tx_header.itemAt(battery_index)
    assert battery_item.alignment() & Qt.AlignmentFlag.AlignRight, f"TX{tx_index} battery must be right-aligned."
    assert battery_item.alignment() & Qt.AlignmentFlag.AlignTop, f"TX{tx_index} battery must be top-aligned."
    assert tx_card.layout_box.indexOf(tx_card.battery) == -1, f"TX{tx_index} battery must not occupy a separate body row."
assert overview.rx_settings_panel.isHidden()
assert not overview.tx_shared_panel.isHidden()
assert not hasattr(overview, "tx_shared_button"), "Shared TX settings must not be collapsible."
assert not hasattr(overview, "tx_shared_header"), "Redundant shared-TX subheading must be removed."

# Full receiver and shared-TX control groups are now embedded into the main workspace.
overview.set_state({
    "rx": {"deviceName": "DJI Mic Mini 2S", "batteryLevel": 1, "charging": False},
    "audioMode": "quad",
    "tx": {
        "noiseCancellation": True, "noiseCancellationStrong": True,
        "lowCut": True, "loudnessBalance": False, "vibration": False,
    },
    "tx1": {
        "deviceName": "DJI Mic Mini 2S", "batteryLevel": 2, "charging": False,
        "voiceToneRich": True, "voiceToneBright": False,
        "transmitterGain": -3, "inputLevel": 72, "vibration": False,
    },
    "tx2": {
        "deviceName": "DJI Mic Mini 2S", "batteryLevel": 3, "charging": True,
        "voiceToneRich": False, "voiceToneBright": True, "vibration": True,
    },
})
assert overview.noise_mode.combo.currentData() == "strong"
assert overview.shared_toggles["lowCut"]._confirmed_value is True
assert overview.rx_toggles["safetyTrack"]._confirmed_value is None
unknown_toggle = overview.shared_toggles["noiseCancellationViaButton"]
assert unknown_toggle.status.text() == "", "Unknown state must not show a confusing 'not read' label."
assert unknown_toggle.toggle.checkState() == Qt.CheckState.PartiallyChecked
setting_requests = []
overview.setting_requested.connect(
    lambda scope, key, value: setting_requests.append((scope, key, value))
)
unknown_toggle.toggle.click()
assert unknown_toggle.status.text() == tr("Отправка…")
assert unknown_toggle._pending_value is True
assert setting_requests == [("tx", "noiseCancellationViaButton", True)], (
    "The first click from an unknown tri-state must dispatch a TX setting request."
)
unknown_toggle.set_value(True)
assert unknown_toggle.status.text() == "", "Successful read-back is represented by the toggle itself."
assert unknown_toggle._confirmed_value is True
# Once a value is known, the same control remains binary and sends the opposite value.
unknown_toggle.toggle.click()
assert unknown_toggle.status.text() == tr("Отправка…")
assert unknown_toggle._pending_value is False
assert setting_requests[-1] == ("tx", "noiseCancellationViaButton", False)
unknown_toggle.set_value(False)
unknown_choice = ChoiceRow("Preflight mode", "", [("Off", "off"), ("On", "on")])
assert unknown_choice.combo.currentText() == "—", "Unknown choice must use a neutral dash placeholder."
assert unknown_choice.status.text() == ""
assert overview.audio_mode.combo.currentData() == "quad"
assert overview.tx_cards[0].voice_tone.combo.currentData() == "rich"
assert overview.tx_cards[1].voice_tone.combo.currentData() == "bright"
assert overview.tx_cards[0].gain.slider.value() == -3
assert overview.tx_cards[0].level_meter.value == 72
assert overview.tx_cards[0].battery.percentage == 85
assert overview.tx_cards[0].battery.value_label.text() == "≈85%"
assert overview.tx_cards[1].battery.percentage == 70
assert overview.tx_cards[1].battery.charging
assert overview.rx_battery.percentage == 100, "RX battery readout must remain unchanged."
assert overview.rx_image.connected_slots == (True, True, False, False)
assert overview.tx_cards[0].connection.objectName() == "Success"
assert overview.tx_cards[1].connection.objectName() == "Success"
assert isinstance(overview.tx_cards[0].record_button, RecordingButton)
assert "vibration" not in overview.shared_toggles
assert overview.vibration_button._confirmed_value is False
assert overview.vibration_button.text() == "", "Shared vibration must be a standalone icon-only button."
overview.vibration_button.click()
assert overview.vibration_button.property("vibrationState") == "pending"
assert setting_requests[-1] == ("tx", "vibration", True)
overview.vibration_button.set_vibration_state(True, True)
assert overview.vibration_button.property("vibrationState") == "active"
assert "all connected TX" in overview.vibration_button.toolTip() or "всех подключённых TX" in overview.vibration_button.toolTip()
assert overview.tx_cards[0].record_button.isEnabled() is True
record_requests = []
overview.tx_cards[0].setting_requested.connect(lambda node, key, value: record_requests.append((node, key, value)))
overview.tx_cards[0].record_button.set_recording_state(False, True)
overview.tx_cards[0].record_button.click()
assert record_requests == [("tx1", "rec", True)]
overview.tx_cards[0].record_button.set_recording_state(True, True)
assert overview.tx_cards[0].record_button.property("recordingState") == "active"
assert overview.tx_cards[0].record_button.toolTip() == tr("Запись идёт. Нажми REC, чтобы остановить запись этого TX.")
overview.tx_cards[0].record_button.click()
assert record_requests[-1] == ("tx1", "rec", False)
lock_requests = []
recording_page_for_lock = constructed_pages[3]
recording_page_for_lock.setting_requested.connect(lambda node, key, value: lock_requests.append((node, key, value)))
recording_page_for_lock.set_state({"rx": {"deviceName": "DJI Mic Mini 2S"}, "tx1": {"deviceName": "DJI Mic Mini 2S", "recStop": False}})
assert "recStop" in recording_page_for_lock.toggles
recording_page_for_lock.toggles["recStop"].set_value(False)
recording_page_for_lock.toggles["recStop"].toggle.click()
assert lock_requests == [("tx1", "recStop", True)]
recording_page = constructed_pages[3]
assert isinstance(recording_page, RecordingPage)
assert isinstance(recording_page.summary_total, QFrame)
assert isinstance(recording_page.summary_remaining, QFrame)
assert isinstance(recording_page.record_button, RecordingButton)
assert "rec" not in recording_page.toggles
assert "vibration" not in recording_page.toggles
assert "recStop" in recording_page.toggles
assert len(recording_page.toggles) == 8
assert recording_page.toggle_grid.columnCount() == 2
# The selector model is never replaced during the 10 Hz state refresh; the
# popup therefore remains stable while the user moves between TX1 and TX2.
recording_page.set_state({
    "rx": {"deviceName": "DJI Mic Mini 2S"},
    "tx1": {"deviceName": "DJI Mic Mini 2S"},
    "tx2": {"deviceName": "DJI Mic Mini 2S"},
})
recording_page.tx_selector.setCurrentIndex(1)
selector_model = recording_page.tx_selector.model()
for _ in range(5):
    recording_page.set_state({
        "rx": {"deviceName": "DJI Mic Mini 2S"},
        "tx1": {"deviceName": "DJI Mic Mini 2S"},
        "tx2": {"deviceName": "DJI Mic Mini 2S"},
    })
assert recording_page.tx_selector.model() is selector_model
assert [recording_page.tx_selector.itemText(i) for i in range(4)] == ["TX1", "TX2", "TX3", "TX4"]
assert recording_page.tx_selector.currentData() == 1
assert recording_page.selector_status.text() == tr("● Подключён")
recording_page.on_format_sent(1)
assert recording_page.format_button.property("formatState") == "active"
assert "TX2" in recording_page.format_button.text()
assert recording_page.format_button.isEnabled() is False
recording_page._finish_format_activity()
assert recording_page.format_button.property("formatState") == "idle"

# RX settings remain collapsible; the complete shared-TX settings group is permanently visible.
overview.rx_settings_button.setChecked(True)
assert not overview.rx_settings_panel.isHidden()
assert not overview.tx_shared_panel.isHidden()
assert all(not row.isHidden() for row in overview.shared_toggles.values())
assert set(overview.rx_toggles) == {
    "safetyTrack", "clippingControl", "autoOff", "receiverOnOffWithCamera", "plugFreeExternalSpeaker"
}
expected_shared_tx_toggles = {
    "noiseCancellationViaButton", "lowCut", "clippingControl",
    "loudnessBalance", "autoOff", "micLedOff",
}
assert set(overview.shared_toggles) == expected_shared_tx_toggles
assert set(constructed_pages[2].shared_toggles) == expected_shared_tx_toggles
assert isinstance(overview.vibration_button, VibrationButton)
assert isinstance(constructed_pages[2].vibration_button, VibrationButton)
assert overview.vibration_button.text() == "" and constructed_pages[2].vibration_button.text() == ""

overview.set_state({
    "rx": {"deviceName": "DJI Mic Mini 2S"},
    "tx1": {"deviceName": "DJI Mic Mini 2S", "batteryLevel": 1},
})
assert overview.rx_image.connected_slots == (True, False, False, False)
assert overview.tx_cards[1].connection.objectName() == "Muted"
assert overview.tx_cards[1].battery.level is None
assert overview.tx_cards[1].level_meter.value is None

# Physical lamp mapping still covers all four slots.
overview.set_state({"rx": {"deviceName": "DJI Mic Mini 2S"}, "tx4": {"deviceName": "DJI Mic Mini 2S"}})
assert overview.rx_image.connected_slots == (False, False, False, True)
overview.set_state({"rx": {"deviceName": "DJI Mic Mini 2S"}})
assert overview.rx_image.connected_slots == (False, False, False, False)
assert overview.tx_cards[0].connection.toolTip() == tr("Передатчик не обнаружен в последнем статусе RX.")
set_language("en")
overview.set_state({"rx": {"deviceName": "DJI Mic Mini 2S"}})
assert overview.tx_cards[0].connection.toolTip() == tr("Передатчик не обнаружен в последнем статусе RX.")
set_language("ru")

# Phone-style battery readout: larger body, percentage estimate and a raw-code tooltip.
battery = BatteryBar("Preflight battery")
battery.set_battery(None)
assert battery.level is None
assert battery.layout().direction() == QBoxLayout.Direction.LeftToRight
assert battery.gauge.width() == 52 and battery.gauge.height() == 24
battery.set_battery(1, False)
assert battery.level == 1 and battery.fill_level == 5 and battery.percentage == 100
assert battery.value_label.text() == "100%"
battery.set_battery(5, True)
assert battery.level == 5 and battery.fill_level == 1 and battery.charging
assert battery.percentage == 35 and "35%" in battery.value_label.text()
assert "оценка" in battery.toolTip().lower()
battery.set_battery(7, False)
assert battery.level == 7 and battery.fill_level == 0 and battery.percentage == 5
assert battery.value_label.text() == "≈5%"
battery.set_battery(100, False)
assert battery.level is None, "A displayed percentage must not be accepted as a raw Mini 2S code."

# Input level remains the real 0..100 telemetry; no historical graph is present.
level = ToxicLevelMeter()
level.set_value(72)
assert level.value == 72
level.set_value(101)
assert level.value is None
assert not hasattr(overview, "monitor_toggle")
assert not hasattr(overview, "signal_history")
assert all(hasattr(card, "level_meter") and hasattr(card, "voice_tone") and hasattr(card, "gain") for card in overview.tx_cards)

# Gain retains its explicit Apply/read-back flow, including on compact cards.
gain = SliderRow("Preflight gain", "−12…+12 dB", -12, 12, " dB", compact=True)
assert gain.slider.minimum() == -12 and gain.slider.maximum() == 12
assert gain.apply_button.isEnabled() is False, "Apply must start disabled until a gain draft exists."
assert gain.apply_button.text() == "✓", "Gain Apply should be a compact icon-only action."
assert gain.apply_button.width() <= 38, "Gain Apply action should stay compact."
assert not hasattr(gain, "value_label"), "Duplicated dB/readback status label must be removed."
gain.slider.setValue(1)
assert gain.apply_button.isEnabled(), "The checkmark should activate after the gain draft changes."

# Instantiate the actual main window to verify navigation, no sidebar, default home,
# REC/config destinations and Escape/back wiring. Stop the USB worker immediately.
window = MainWindow()
try:
    assert isinstance(window.language_combo, DownwardComboBox)
    assert window.language_combo.count() == 2
    assert window.language_combo.maxVisibleItems() == 2
    assert not hasattr(window, "sidebar")
    assert window.stack.count() == 3
    assert window.stack.currentIndex() == 0
    assert window.back_button.isHidden()
    assert not window.recording_button.isHidden() and not window.config_button.isHidden()
    assert window._escape_shortcut is not None
    window._select_page(1)
    assert window.stack.currentIndex() == 1
    assert not window.back_button.isHidden()
    assert window.recording_button.isHidden() and window.config_button.isHidden()
    window._go_back()
    assert window.stack.currentIndex() == 0
    window._select_page(2)
    assert window.stack.currentIndex() == 2
    window._go_back()
    assert window.stack.currentIndex() == 0
finally:
    window._service.stop()
    window.close()

for widget in [*constructed_pages, battery, gain, level, storage_dialog, unknown_choice]:
    widget.close()
app.processEvents()
icon_path = asset_path("dji_mic_hub.png")
assert icon_path.is_file() and not QIcon(str(icon_path)).isNull()
for artwork_name in ("rx_mini2s_receiver_4tx.png", "tx_mini2s_render.png"):
    artwork_path = asset_path(artwork_name)
    assert artwork_path.is_file() and not QPixmap(str(artwork_path)).isNull()
print("GUI import preflight: OK (TX controls, compact recording metrics, downward language popup, shared-vibration icon/read-back, stable selector, recording stop behavior, format fade, WAV playback and sortable storage)")
