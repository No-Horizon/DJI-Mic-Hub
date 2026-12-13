"""Application pages. The view layer only emits setting requests; USB I/O
stays in the service/worker layer.
"""

from __future__ import annotations

import json
from pathlib import Path
from threading import Event
from typing import Any

from PySide6.QtCore import Qt, Signal, QSignalBlocker, QThread, QUrl, QTimer, QPropertyAnimation
from PySide6.QtGui import QDesktopServices, QPixmap, QColor
try:
    from PySide6.QtMultimedia import QAudioOutput, QMediaPlayer
except ImportError:  # Keep the application usable if the optional multimedia backend is unavailable.
    QAudioOutput = QMediaPlayer = None
from PySide6.QtWidgets import (
    QComboBox, QFileDialog, QFrame, QGridLayout, QHBoxLayout, QLabel,
    QMessageBox, QPlainTextEdit, QPushButton, QScrollArea, QVBoxLayout,
    QWidget, QDialog, QTableWidget, QTableWidgetItem, QHeaderView,
    QAbstractItemView, QProgressBar, QToolButton, QSizePolicy, QSlider,
    QGraphicsDropShadowEffect, QInputDialog,
)

from ..protocol.commands import build_configuration_requests
from ..i18n import tr, translate_widget_tree
from ..resources import asset_path
from ..protocol.rules import RULES
from ..storage import RecordingEntry, copy_recordings, delete_recordings, rename_recording, scan_recordings
from .status_labels import noise_cancellation_label, voice_tone_label
from .widgets import (
    BatteryBar, Card, ChoiceRow, MutedLabel, PageHeader,
    RecordingButton, SectionLabel, SliderRow, ToggleRow, ToxicLevelMeter, ReceiverArtworkWidget, VibrationButton,
)


class ScrollPage(QWidget):
    def __init__(self, title: str, subtitle: str, parent=None) -> None:
        super().__init__(parent)
        self.setObjectName("ScrollPage")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        outer = QVBoxLayout(self)
        self.outer_layout = outer
        if title or subtitle:
            outer.setContentsMargins(22, 18, 22, 20)
            outer.setSpacing(10)
            self.header = PageHeader(title, subtitle)
            outer.addWidget(self.header)
        else:
            outer.setContentsMargins(22, 14, 22, 16)
            outer.setSpacing(6)
            self.header = None
        self.scroll = QScrollArea()
        self.scroll.setObjectName("PageScrollArea")
        self.scroll.setWidgetResizable(True)
        self.scroll.setFrameShape(QFrame.Shape.NoFrame)
        self.scroll.viewport().setAutoFillBackground(True)
        self.scroll.viewport().setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        content = QWidget()
        content.setObjectName("ScrollContent")
        content.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.content_layout = QVBoxLayout(content)
        self.content_layout.setContentsMargins(0, 0, 8, 8)
        self.content_layout.setSpacing(14)
        self.scroll.setWidget(content)
        outer.addWidget(self.scroll, 1)

    def add_card(self, title: str, subtitle: str = "") -> tuple[Card, QVBoxLayout]:
        card = Card()
        head = QVBoxLayout()
        head.setSpacing(3)
        label = SectionLabel(title)
        head.addWidget(label)
        if subtitle:
            sub = MutedLabel(subtitle)
            sub.setWordWrap(True)
            head.addWidget(sub)
        card.layout_box.addLayout(head)
        self.content_layout.addWidget(card)
        return card, card.layout_box

    def add_spacer(self) -> None:
        self.content_layout.addStretch(1)


class SummaryPill(QFrame):
    """One compact inline metric; avoids oversized dashboard tiles."""

    def __init__(self, title: str, value: str = "—", parent=None) -> None:
        super().__init__(parent)
        self.setObjectName("SummaryPill")
        row = QHBoxLayout(self)
        row.setContentsMargins(11, 6, 12, 6)
        row.setSpacing(7)
        self.dot = QLabel("●")
        self.dot.setObjectName("SummaryDot")
        self.title = QLabel(title)
        self.title.setObjectName("SummaryTitle")
        self.value = QLabel(value)
        self.value.setObjectName("SummaryValue")
        row.addWidget(self.dot)
        row.addWidget(self.title)
        row.addWidget(self.value)
        self._active: bool | None = None
        self.set_active(None)

    def set_value(self, value: str, active: bool | None = None) -> None:
        self.value.setText(value)
        self.set_active(active)

    def set_active(self, active: bool | None) -> None:
        self._active = active
        self.dot.setProperty("active", "unknown" if active is None else ("yes" if active else "no"))
        self.dot.style().unpolish(self.dot)
        self.dot.style().polish(self.dot)


class RecordingMetricPill(QFrame):
    """Compact inline capacity metric used in the Recording TX selector row."""

    def __init__(self, title: str, value: str = "—", detail: str = "", parent=None) -> None:
        super().__init__(parent)
        self.setObjectName("RecordingMetricPill")
        self.setMinimumHeight(40)
        self.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Fixed)
        row = QHBoxLayout(self)
        row.setContentsMargins(10, 5, 11, 5)
        row.setSpacing(9)
        self.title = QLabel(title)
        self.title.setObjectName("RecordingMetricTitle")
        self.value = QLabel(value)
        self.value.setObjectName("RecordingMetricValue")
        row.addWidget(self.title)
        row.addWidget(self.value)
        self.setToolTip(detail)
        self.title.setToolTip(detail)
        self.value.setToolTip(detail)

    def set_values(self, value: str, detail: str = "") -> None:
        self.value.setText(value)
        self.setToolTip(detail)
        self.title.setToolTip(detail)
        self.value.setToolTip(detail)


class OverviewPage(ScrollPage):
    """Primary full-width workspace: RX controls, shared TX controls and four TX strips."""

    setting_requested = Signal(str, str, object)
    voice_tone_requested = Signal(int, str)
    noise_mode_requested = Signal(str)

    def __init__(self, parent=None) -> None:
        super().__init__("", "", parent)

        # Compact telemetry strip; the page intentionally has no "Overview" title.
        summary = QFrame()
        summary.setObjectName("SummaryStrip")
        summary_layout = QHBoxLayout(summary)
        summary_layout.setContentsMargins(0, 0, 0, 2)
        summary_layout.setSpacing(7)
        self.rx_summary = SummaryPill("RX", "Ожидание")
        self.tx_summary = SummaryPill("TX", "0 / 4")
        self.mode_summary = SummaryPill("AUDIO", "—")
        summary_layout.addWidget(self.rx_summary)
        summary_layout.addWidget(self.tx_summary)
        summary_layout.addWidget(self.mode_summary)
        summary_layout.addStretch(1)
        self.content_layout.addWidget(summary)

        # Two balanced panels make use of the width previously occupied by the sidebar.
        top_row = QWidget()
        top_grid = QGridLayout(top_row)
        top_grid.setContentsMargins(0, 0, 0, 0)
        top_grid.setHorizontalSpacing(12)
        top_grid.setVerticalSpacing(8)
        top_grid.setColumnStretch(0, 5)
        top_grid.setColumnStretch(1, 6)

        self.receiver_card = Card(accent=True)
        rx_layout = self.receiver_card.layout_box
        rx_head = QHBoxLayout()
        rx_title = SectionLabel("Приёмник")
        rx_head.addWidget(rx_title)
        rx_head.addStretch(1)
        self.rx_status = QLabel("●  ОЖИДАНИЕ УСТРОЙСТВА")
        self.rx_status.setObjectName("OfflineBadge")
        self.rx_status.setSizePolicy(QSizePolicy.Policy.Maximum, QSizePolicy.Policy.Fixed)
        self.rx_status.setMaximumWidth(210)
        rx_head.addWidget(self.rx_status)
        rx_layout.addLayout(rx_head)

        receiver_row = QHBoxLayout()
        receiver_row.setSpacing(12)
        self.rx_image = ReceiverArtworkWidget(asset_path("rx_mini2s_receiver_4tx.png"))
        self.rx_image.setFixedSize(232, 164)
        receiver_row.addWidget(self.rx_image, 0, Qt.AlignmentFlag.AlignVCenter)
        receiver_details = QVBoxLayout()
        receiver_details.setSpacing(5)
        self.rx_name = QLabel("Ожидание устройства")
        self.rx_name.setObjectName("Value")
        self.rx_meta = MutedLabel("Подключите DJI Mic Mini 2S по USB.")
        self.rx_meta.setWordWrap(True)
        self.rx_battery = BatteryBar("RX")
        self.audio_mode = ChoiceRow(
            "Режим каналов", "", [("Mono", "mono"), ("Stereo", "stereo"), ("4CH", "quad")], compact=True
        )
        self.audio_mode.combo.currentIndexChanged.connect(
            lambda: self.setting_requested.emit("rx", "__audio_mode__", self.audio_mode.combo.currentData())
        )
        receiver_details.addWidget(self.rx_name)
        receiver_details.addWidget(self.rx_meta)
        receiver_details.addWidget(self.rx_battery)
        receiver_details.addWidget(self.audio_mode)
        receiver_details.addStretch(1)
        receiver_row.addLayout(receiver_details, 1)
        rx_layout.addLayout(receiver_row)

        self.rx_settings_button, self.rx_settings_panel = self._make_disclosure("Настройки RX")
        rx_layout.addWidget(self.rx_settings_button)
        self.rx_toggles: dict[str, ToggleRow] = {}
        rx_toggle_specs = [
            ("safetyTrack", "Safety Track", "Резервная дорожка с пониженным уровнем."),
            ("clippingControl", "RX Clipping Control", "Ограничение клиппинга на стороне приёмника."),
            ("autoOff", "Автоматическое выключение", "Автоотключение при бездействии."),
            ("receiverOnOffWithCamera", "Питание вслед за камерой", "Приёмник включается и выключается вместе с камерой."),
            ("plugFreeExternalSpeaker", "Plug-Free External Speaker", "Изменение параметра может перезапустить RX."),
        ]
        rx_toggles_grid = QGridLayout(self.rx_settings_panel)
        rx_toggles_grid.setContentsMargins(4, 4, 4, 2)
        rx_toggles_grid.setHorizontalSpacing(14)
        rx_toggles_grid.setVerticalSpacing(2)
        for idx, (key, title, note) in enumerate(rx_toggle_specs):
            row = ToggleRow(title)
            row.setToolTip(tr(note))
            row.requested.connect(lambda checked, k=key: self.setting_requested.emit("rx", k, checked))
            rx_toggles_grid.addWidget(row, idx // 2, idx % 2)
            self.rx_toggles[key] = row
        self.rx_settings_panel.hide()
        rx_layout.addWidget(self.rx_settings_panel)
        top_grid.addWidget(self.receiver_card, 0, 0)

        self.shared_tx_card = Card()
        shared_layout = self.shared_tx_card.layout_box
        shared_heading = QHBoxLayout()
        shared_heading.setContentsMargins(2, 0, 2, 2)
        shared_heading.setSpacing(8)
        shared_heading.addWidget(SectionLabel("Общие настройки TX"))
        shared_heading.addStretch(1)
        self.vibration_button = VibrationButton()
        self.vibration_button.setAccessibleName(tr("Общий виброотклик"))
        self.vibration_button.requested.connect(
            lambda key, value: self.setting_requested.emit("tx", key, value)
        )
        shared_heading.addWidget(self.vibration_button, 0, Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        shared_layout.addLayout(shared_heading)
        self.noise_mode = ChoiceRow(
            "Шумоподавление",
            "Off отключает шумоподавление; Basic и Strong задают интенсивность для всех подключённых TX.",
            [("Off", "off"), ("Basic", "basic"), ("Strong", "strong")],
            compact=True,
        )
        self.noise_mode.combo.currentIndexChanged.connect(
            lambda: self.noise_mode_requested.emit(str(self.noise_mode.combo.currentData()))
        )
        shared_layout.addWidget(self.noise_mode)
        self.tx_shared_panel = QWidget()
        self.tx_shared_panel.setObjectName("InlineSettingsPanel")
        self.shared_toggles: dict[str, ToggleRow] = {}
        shared_specs = [
            ("noiseCancellationViaButton", "Кнопка шумоподавления TX", "Разрешить переключение NC физической кнопкой."),
            ("lowCut", "Low Cut", "Ослабляет низкочастотный шум."),
            ("clippingControl", "TX Clipping Control", "Защита сигнала передатчика от перегрузки."),
            ("loudnessBalance", "Loudness Balance", "Адаптивное выравнивание громкости."),
            ("autoOff", "Автоотключение TX", "Автоматическое выключение при бездействии."),
            ("micLedOff", "Выключить индикатор TX", "Управление световым индикатором передатчика."),
        ]
        shared_grid = QGridLayout(self.tx_shared_panel)
        shared_grid.setContentsMargins(4, 4, 4, 2)
        shared_grid.setHorizontalSpacing(14)
        shared_grid.setVerticalSpacing(2)
        for idx, (key, title, note) in enumerate(shared_specs):
            row = ToggleRow(title)
            row.setToolTip(tr(note))
            row.requested.connect(lambda checked, k=key: self.setting_requested.emit("tx", k, checked))
            shared_grid.addWidget(row, idx // 2, idx % 2)
            self.shared_toggles[key] = row
        # Shared TX controls are intentionally always visible; there is no
        # disclosure control that can collapse this group.
        shared_layout.addWidget(self.tx_shared_panel)
        shared_layout.addStretch(1)
        top_grid.addWidget(self.shared_tx_card, 0, 1)
        self.content_layout.addWidget(top_row)

        tx_heading = QHBoxLayout()
        tx_heading.addWidget(SectionLabel("Передатчики"))
        tx_heading.addStretch(1)
        self.tx_hint = MutedLabel("Усиление и тембр каждого TX — в его карточке.")
        tx_heading.addWidget(self.tx_hint)
        self.content_layout.addLayout(tx_heading)

        grid_widget = QWidget()
        grid = QGridLayout(grid_widget)
        grid.setContentsMargins(0, 0, 0, 0)
        grid.setHorizontalSpacing(10)
        grid.setVerticalSpacing(8)
        self.tx_cards: list[TransmitterControlCard] = []
        for index in range(4):
            tx_card = TransmitterControlCard(index)
            tx_card.setting_requested.connect(self.setting_requested)
            tx_card.voice_tone_requested.connect(self.voice_tone_requested)
            grid.addWidget(tx_card, 0, index)
            self.tx_cards.append(tx_card)
        self.content_layout.addWidget(grid_widget)
        self.content_layout.addStretch(1)

        self.rx_settings_button.toggled.connect(
            lambda checked: self._set_disclosure(self.rx_settings_button, self.rx_settings_panel, checked)
        )

    @staticmethod
    def _make_disclosure(text: str) -> tuple[QToolButton, QWidget]:
        button = QToolButton()
        button.setObjectName("SectionDisclosure")
        button.setText(text)
        button.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
        button.setArrowType(Qt.ArrowType.RightArrow)
        button.setCheckable(True)
        button.setCursor(Qt.CursorShape.PointingHandCursor)
        panel = QWidget()
        panel.setObjectName("InlineSettingsPanel")
        return button, panel

    @staticmethod
    def _set_disclosure(button: QToolButton, panel: QWidget, expanded: bool) -> None:
        panel.setVisible(expanded)
        button.setArrowType(Qt.ArrowType.DownArrow if expanded else Qt.ArrowType.RightArrow)

    def set_state(self, state: dict[str, Any]) -> None:
        rx = state.get("rx") or {}
        name = rx.get("deviceName") or tr("Ожидание идентификации")
        self.rx_name.setText(name)
        serial = rx.get("serialNumber") or tr("Серийный номер ожидается")
        firmware = rx.get("firmwareVersion") or "FW —"
        suffix = rx.get("addressSuffix") or ""
        self.rx_meta.setText(f"{serial}  ·  {firmware}" + (f"  ·  {suffix}" if suffix else ""))
        rx_connected = bool(rx.get("deviceName"))
        self.rx_battery.set_battery(rx.get("batteryLevel"), rx.get("charging", False))
        self.rx_status.setText(tr("●  ПРИЁМНИК ПОДКЛЮЧЁН") if rx_connected else tr("●  ОЖИДАНИЕ УСТРОЙСТВА"))
        self.rx_status.setObjectName("OnlineBadge" if rx_connected else "OfflineBadge")
        self.rx_status.style().unpolish(self.rx_status)
        self.rx_status.style().polish(self.rx_status)
        self.audio_mode.set_enabled(rx_connected)
        self.audio_mode.set_value(state.get("audioMode"))
        for key, row in self.rx_toggles.items():
            row.set_enabled(rx_connected)
            row.set_value(rx.get(key))
        self.rx_settings_button.setEnabled(rx_connected)

        txs = [state.get(f"tx{i}") for i in range(1, 5)]
        connected_slots = tuple(bool(tx and tx.get("deviceName") == "DJI Mic Mini 2S") for tx in txs)
        self.rx_image.set_connected_slots(connected_slots)
        active_count = sum(connected_slots)
        self.tx_summary.set_value(f"{active_count} / 4", active_count > 0)
        mode = state.get("audioMode", "—")
        mode_label = {"mono": "Mono", "stereo": "Stereo", "quad": "4CH"}.get(mode, "—")
        self.mode_summary.set_value(mode_label, None if mode_label == "—" else True)
        self.rx_summary.set_value(tr("Подключён") if rx_connected else tr("Ожидание"), rx_connected)

        shared = state.get("tx") or {}
        noise = None
        enabled = shared.get("noiseCancellation")
        strong = shared.get("noiseCancellationStrong")
        if enabled is not None and strong is not None:
            noise = "strong" if enabled and strong else "basic" if enabled else "off"
        self.noise_mode.set_enabled(active_count > 0)
        self.noise_mode.set_value(noise)
        for key, row in self.shared_toggles.items():
            row.set_enabled(active_count > 0)
            row.set_value(shared.get(key))
        self.vibration_button.set_vibration_state(shared.get("vibration"), active_count > 0)

        for card, tx in zip(self.tx_cards, txs):
            card.set_state(tx)


class ReceiverPage(ScrollPage):
    setting_requested = Signal(str, str, object)

    def __init__(self, parent=None) -> None:
        super().__init__("Приёмник", "Аудиоканалы, питание и параметры аппаратного приёмника.", parent)
        card, layout = self.add_card("Аудиоканалы", "При переключении Mono / Stereo / 4CH USB-аудиоустройство может переподключиться.")
        self.mode = ChoiceRow("Режим каналов", "Mini 2S поддерживает моно, стерео и четырёхканальный режим.", [("Mono", "mono"), ("Stereo", "stereo"), ("4CH", "quad")])
        self.mode.combo.currentIndexChanged.connect(lambda: self.setting_requested.emit("rx", "__audio_mode__", self.mode.combo.currentData()))
        layout.addWidget(self.mode)
        card, layout = self.add_card("Настройки приёмника", "Отдельные функции RX. Plug-Free может перезапустить приёмник.")
        self.toggles: dict[str, ToggleRow] = {}
        specs = [
            ("safetyTrack", "Safety Track", "Резервная дорожка с пониженным уровнем."),
            ("clippingControl", "RX Clipping Control", "Ограничение клиппинга на стороне приёмника."),
            ("autoOff", "Автоматическое выключение", "Автоотключение при бездействии."),
            ("receiverOnOffWithCamera", "Питание вслед за камерой", "Приёмник включается и выключается вместе с камерой."),
            ("plugFreeExternalSpeaker", "Plug-Free External Speaker", "Изменение параметра может перезапустить RX."),
        ]
        for key, title, note in specs:
            row = ToggleRow(title, note)
            row.requested.connect(lambda checked, k=key: self.setting_requested.emit("rx", k, checked))
            layout.addWidget(row)
            self.toggles[key] = row
        self.add_spacer()

    def set_state(self, state: dict[str, Any]) -> None:
        rx = state.get("rx") or {}
        connected = bool(rx.get("deviceName"))
        self.mode.set_enabled(connected)
        self.mode.set_value(state.get("audioMode"))
        for key, row in self.toggles.items():
            row.set_enabled(connected)
            row.set_value(rx.get(key))


class TransmitterControlCard(Card):
    """Individual TX strip embedded in the main dashboard."""

    setting_requested = Signal(str, str, object)
    voice_tone_requested = Signal(int, str)

    def __init__(self, index: int, parent=None) -> None:
        super().__init__(parent, accent=True)
        self.index = index
        self.node = f"tx{index + 1}"
        head = QHBoxLayout()
        head.setSpacing(8)
        self.product_image = QLabel()
        self.product_image.setObjectName("TransmitterProductImage")
        self.product_image.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.product_image.setFixedSize(58, 52)
        pixmap = QPixmap(str(asset_path("tx_mini2s_render.png")))
        if not pixmap.isNull():
            self.product_image.setPixmap(pixmap.scaled(
                self.product_image.size(), Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation,
            ))
        head.addWidget(self.product_image)
        title_column = QVBoxLayout()
        title_column.setSpacing(2)
        self.name = QLabel(f"TX{index + 1}")
        self.name.setObjectName("SectionTitle")
        self.connection = QLabel("●  НЕ ПОДКЛЮЧЁН")
        self.connection.setObjectName("Muted")
        title_column.addWidget(self.name)
        title_column.addWidget(self.connection)
        head.addLayout(title_column, 1)
        # Keep each transmitter's battery gauge and estimated percentage in
        # the upper-right corner of its own header.  This changes TX cards only;
        # the receiver battery widget remains in the receiver section.
        self.battery = BatteryBar("")
        self.battery.setObjectName("TXBattery")
        self.battery.setSizePolicy(QSizePolicy.Policy.Maximum, QSizePolicy.Policy.Fixed)
        head.addWidget(
            self.battery, 0,
            Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignTop,
        )
        # The TX header (product artwork, slot name, connection state and
        # battery readout) must be inserted into the card layout.
        self.layout_box.addLayout(head)

        self.identity = MutedLabel("Ожидание передатчика")
        self.layout_box.addWidget(self.identity)
        self.level_caption = MutedLabel("Входной уровень")
        self.layout_box.addWidget(self.level_caption)
        self.level_meter = ToxicLevelMeter()
        self.layout_box.addWidget(self.level_meter)

        self.gain = SliderRow(
            "Усиление", "−12…+12 dB", -12, 12, " dB", compact=True,
        )
        self.gain.valueCommitted.connect(
            lambda value: self.setting_requested.emit(self.node, "transmitterGain", value)
        )
        self.layout_box.addWidget(self.gain)

        self.voice_tone = ChoiceRow(
            "Тембр",
            "Индивидуально для этого TX.",
            [("Standard", "standard"), ("Rich", "rich"), ("Bright", "bright")],
            compact=True,
        )
        self.voice_tone.combo.currentIndexChanged.connect(
            lambda: self.voice_tone_requested.emit(self.index, str(self.voice_tone.combo.currentData()))
        )
        self.layout_box.addWidget(self.voice_tone)

        self.recording = MutedLabel("REC: — · свободная память: —")
        self.recording.setWordWrap(True)
        record_row = QHBoxLayout()
        record_row.setSpacing(8)
        record_row.addWidget(self.recording, 1)
        self.record_button = RecordingButton()
        self.record_button.requested.connect(
            lambda key, value: self.setting_requested.emit(self.node, key, value)
        )
        record_row.addWidget(self.record_button, 0, Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        self.layout_box.addLayout(record_row)
        self.set_state(None)

    def set_state(self, tx: dict[str, Any] | None) -> None:
        connected = bool(tx and tx.get("deviceName") == "DJI Mic Mini 2S")
        self.setEnabled(connected)
        if not connected:
            self.connection.setText(tr("●  НЕ ПОДКЛЮЧЁН"))
            self.connection.setObjectName("Muted")
            self.connection.setToolTip(tr("Передатчик не обнаружен в последнем статусе RX."))
            self.connection.style().unpolish(self.connection)
            self.connection.style().polish(self.connection)
            self.identity.setText(tr("Ожидание передатчика"))
            self.battery.set_battery(None)
            self.level_meter.set_value(None)
            self.gain.cancel_pending()
            self.gain.set_enabled(False)
            self.voice_tone.set_enabled(False)
            self.recording.setText(tr("REC: — · свободная память: —"))
            self.record_button.set_recording_state(None, False)
            return

        self.connection.setText(tr("●  ПОДКЛЮЧЁН"))
        self.connection.setObjectName("Success")
        self.connection.setToolTip(tr("Передатчик подтверждён текущей телеметрией RX."))
        self.connection.style().unpolish(self.connection)
        self.connection.style().polish(self.connection)
        firmware = tx.get("firmwareVersion") or "FW —"
        suffix = tx.get("addressSuffix") or ""
        self.identity.setText(f"{firmware}" + (f" · {suffix}" if suffix else ""))
        self.battery.set_battery(tx.get("batteryLevel"), tx.get("charging", False))
        raw_level = tx.get("inputLevel")
        try:
            level = float(raw_level) if raw_level is not None else None
        except (TypeError, ValueError):
            level = None
        self.level_meter.set_value(level if level is not None and 0 <= level <= 100 else None)
        self.gain.set_enabled(True)
        self.gain.set_value(tx.get("transmitterGain"))
        rich = tx.get("voiceToneRich")
        bright = tx.get("voiceToneBright")
        tone = None
        if rich is not None and bright is not None:
            tone = "bright" if bright else "rich" if rich else "standard"
        self.voice_tone.set_enabled(True)
        self.voice_tone.set_value(tone)
        total = tx.get("recordingTimeTotal")
        remaining = tx.get("recordingTimeRemaining")
        rec = tr("ИДЁТ ЗАПИСЬ") if tx.get("rec") else tr("ОЖИДАНИЕ")
        self.recording.setText(
            tr("{rec} · Память {remaining} / {total}").format(
                rec=rec, remaining=remaining if remaining is not None else "—",
                total=total if total is not None else "—",
            )
        )
        self.record_button.set_recording_state(tx.get("rec"), True)


class TransmittersPage(ScrollPage):
    setting_requested = Signal(str, str, object)
    voice_tone_requested = Signal(int, str)
    noise_mode_requested = Signal(str)

    def __init__(self, parent=None) -> None:
        super().__init__(
            "Передатчики",
            "Каждый передатчик управляется отдельно. Усиление и Voice Tone находятся прямо в его карточке.",
            parent,
        )
        card = Card()
        layout = card.layout_box
        shared_heading = QHBoxLayout()
        shared_heading.setContentsMargins(2, 0, 2, 2)
        shared_heading.setSpacing(8)
        shared_heading.addWidget(SectionLabel("Общие настройки TX"))
        shared_heading.addStretch(1)
        self.vibration_button = VibrationButton()
        self.vibration_button.setAccessibleName(tr("Общий виброотклик"))
        self.vibration_button.requested.connect(
            lambda key, value: self.setting_requested.emit("tx", key, value)
        )
        shared_heading.addWidget(self.vibration_button, 0, Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        layout.addLayout(shared_heading)
        shared_note = MutedLabel("Эти параметры применяются ко всем подключённым передатчикам.")
        shared_note.setWordWrap(True)
        layout.addWidget(shared_note)
        self.content_layout.addWidget(card)
        self.noise_mode = ChoiceRow(
            "Шумоподавление",
            "Off отключает шумоподавление; Basic и Strong задают интенсивность.",
            [("Off", "off"), ("Basic", "basic"), ("Strong", "strong")],
        )
        self.noise_mode.combo.currentIndexChanged.connect(
            lambda: self.noise_mode_requested.emit(str(self.noise_mode.combo.currentData()))
        )
        layout.addWidget(self.noise_mode)

        self.shared_toggles: dict[str, ToggleRow] = {}
        shared_specs = [
            ("noiseCancellationViaButton", "Кнопка шумоподавления TX", "Разрешить переключение NC физической кнопкой."),
            ("lowCut", "Low Cut", "Ослабляет низкочастотный шум."),
            ("clippingControl", "TX Clipping Control", "Защита сигнала передатчика от перегрузки."),
            ("loudnessBalance", "Loudness Balance", "Адаптивное выравнивание громкости."),
            ("autoOff", "Автоотключение TX", "Автоматическое выключение при бездействии."),
            ("micLedOff", "Выключить индикатор TX", "Управление световым индикатором передатчика."),
        ]
        toggles_grid = QGridLayout()
        toggles_grid.setHorizontalSpacing(28)
        toggles_grid.setVerticalSpacing(8)
        for index, (key, title, note) in enumerate(shared_specs):
            row = ToggleRow(title, note)
            row.requested.connect(
                lambda checked, k=key: self.setting_requested.emit("tx", k, checked)
            )
            toggles_grid.addWidget(row, index // 2, index % 2)
            self.shared_toggles[key] = row
        layout.addLayout(toggles_grid)

        card, layout = self.add_card(
            "Индивидуальное управление",
            "Отдельный уровень усиления и тембр для каждого подключённого TX. Значение считается применённым только после чтения его обратно из приёмника.",
        )
        grid = QGridLayout()
        grid.setHorizontalSpacing(10)
        grid.setVerticalSpacing(12)
        self.tx_cards: list[TransmitterControlCard] = []
        for index in range(4):
            tx_card = TransmitterControlCard(index)
            tx_card.setting_requested.connect(self.setting_requested)
            tx_card.voice_tone_requested.connect(self.voice_tone_requested)
            grid.addWidget(tx_card, index // 2, index % 2)
            self.tx_cards.append(tx_card)
        layout.addLayout(grid)
        self.add_spacer()

    def set_state(self, state: dict[str, Any]) -> None:
        txs = [state.get(f"tx{i}") for i in range(1, 5)]
        active = [tx for tx in txs if tx and tx.get("deviceName") == "DJI Mic Mini 2S"]
        shared = state.get("tx") or {}
        noise = None
        enabled = shared.get("noiseCancellation")
        strong = shared.get("noiseCancellationStrong")
        if enabled is not None and strong is not None:
            noise = "strong" if enabled and strong else "basic" if enabled else "off"
        self.noise_mode.set_enabled(bool(active))
        self.noise_mode.set_value(noise)
        for key, row in self.shared_toggles.items():
            row.set_enabled(bool(active))
            row.set_value(shared.get(key))
        self.vibration_button.set_vibration_state(shared.get("vibration"), bool(active))
        for card, tx in zip(self.tx_cards, txs):
            card.set_state(tx)


class _StorageCopyWorker(QThread):
    progress = Signal(int, int, str)
    completed = Signal(int, int, str)

    def __init__(self, entries: list[RecordingEntry], destination: Path, parent=None) -> None:
        super().__init__(parent)
        self.entries = entries
        self.destination = destination
        self.cancel_event = Event()

    def run(self) -> None:
        try:
            copied, errors = copy_recordings(
                self.entries,
                self.destination,
                progress=lambda done, total, name: self.progress.emit(done, total, name),
                cancel=self.cancel_event,
            )
            self.completed.emit(len(copied), len(errors), "\n".join(errors))
        except Exception as exc:  # defensive boundary for the worker thread
            self.completed.emit(0, 1, str(exc))


class StorageSortItem(QTableWidgetItem):
    """A table cell with a typed sort key (numbers/dates never sort as text)."""

    SORT_ROLE = int(Qt.ItemDataRole.UserRole) + 1

    def __init__(self, text: str, sort_key, entry: RecordingEntry | None = None) -> None:
        super().__init__(text)
        self.setData(self.SORT_ROLE, sort_key)
        if entry is not None:
            # Keep the real entry attached to its TX cell so selection remains
            # correct after the user sorts any of the visible columns.
            self.setData(Qt.ItemDataRole.UserRole, entry)

    def __lt__(self, other) -> bool:
        left = self.data(self.SORT_ROLE)
        right = other.data(self.SORT_ROLE) if isinstance(other, QTableWidgetItem) else None
        if left is None or right is None:
            return self.text().casefold() < other.text().casefold()
        return left < right


class StorageBrowserDialog(QDialog):
    """Browser, editor and safe exporter for mounted Mini 2S TX storage."""

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle(tr("Внутреннее хранилище DJI Mic Mini 2S"))
        self.resize(1080, 620)
        self.setMinimumSize(820, 480)
        self.entries: list[RecordingEntry] = []
        self._worker: _StorageCopyWorker | None = None
        self._busy = False

        root = QVBoxLayout(self)
        root.setContentsMargins(18, 16, 18, 16)
        root.setSpacing(10)

        title = QLabel("Записи передатчиков")
        title.setObjectName("PageTitle")
        root.addWidget(title)
        self.info = MutedLabel(
            "Подключи TX магнитным кабелем или стандартный кейс Mini 2S к ПК по USB-C. "
            "Маленький кейс комплекта с Mobile RX не поддерживает экспорт."
        )
        self.info.setWordWrap(True)
        root.addWidget(self.info)

        self.wireless_note = MutedLabel(
            "Беспроводной экспорт через RX пока не подтверждён для Mini 2S. В этой версии доступен только штатно смонтированный USB-накопитель."
        )
        self.wireless_note.setWordWrap(True)
        self.wireless_note.setObjectName("StorageExperimentalNote")
        root.addWidget(self.wireless_note)

        self.table = QTableWidget(0, 7)
        self.table.setHorizontalHeaderLabels([
            tr("TX"), tr("Дата и время"), tr("Файл"), tr("Тип"),
            tr("Размер"), tr("Накопитель"), tr("Папка"),
        ])
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setAlternatingRowColors(True)
        self.table.verticalHeader().setVisible(False)
        header = self.table.horizontalHeader()
        header.setSectionsClickable(True)
        header.setSortIndicatorShown(True)
        header.setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(2, QHeaderView.ResizeMode.Stretch)
        header.setSectionResizeMode(3, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(4, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(5, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(6, QHeaderView.ResizeMode.Stretch)
        root.addWidget(self.table, 1)

        # Native in-window WAV playback; the file remains on the mounted TX volume.
        self.playback_panel = QFrame()
        self.playback_panel.setObjectName("StoragePlaybackPanel")
        playback_layout = QVBoxLayout(self.playback_panel)
        playback_layout.setContentsMargins(10, 7, 10, 7)
        playback_layout.setSpacing(5)
        self.playback_status = MutedLabel("Выбери WAV-файл в списке, чтобы прослушать его здесь.")
        self.playback_status.setWordWrap(False)
        playback_layout.addWidget(self.playback_status)
        playback_controls = QHBoxLayout()
        playback_controls.setSpacing(6)
        self.play_button = QPushButton("▶ Прослушать")
        self.play_button.setObjectName("Primary")
        self.pause_button = QPushButton("Ⅱ")
        self.pause_button.setFixedWidth(38)
        self.pause_button.setToolTip(tr("Пауза / продолжить"))
        self.stop_button = QPushButton("■")
        self.stop_button.setFixedWidth(38)
        self.stop_button.setToolTip(tr("Остановить воспроизведение"))
        self.seek_slider = QSlider(Qt.Orientation.Horizontal)
        self.seek_slider.setRange(0, 0)
        self.seek_slider.setEnabled(False)
        self.time_label = QLabel("00:00 / 00:00")
        self.time_label.setObjectName("Muted")
        self.time_label.setMinimumWidth(94)
        self.time_label.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        playback_controls.addWidget(self.play_button)
        playback_controls.addWidget(self.pause_button)
        playback_controls.addWidget(self.stop_button)
        playback_controls.addWidget(self.seek_slider, 1)
        playback_controls.addWidget(self.time_label)
        playback_layout.addLayout(playback_controls)
        root.addWidget(self.playback_panel)

        self.player = None
        self.audio_output = None
        if QMediaPlayer is not None and QAudioOutput is not None:
            self.player = QMediaPlayer(self)
            self.audio_output = QAudioOutput(self)
            self.audio_output.setVolume(0.78)
            self.player.setAudioOutput(self.audio_output)
            self.player.positionChanged.connect(self._player_position_changed)
            self.player.durationChanged.connect(self._player_duration_changed)
            self.player.playbackStateChanged.connect(self._player_state_changed)
            self.player.errorOccurred.connect(self._player_error)
        else:
            self.playback_status.setText(tr("Встроенное воспроизведение недоступно: модуль Qt Multimedia не установлен."))

        self.status = MutedLabel("Нажми «Обновить», чтобы найти накопители.")
        root.addWidget(self.status)
        self.progress = QProgressBar()
        self.progress.setRange(0, 100)
        self.progress.setValue(0)
        self.progress.setVisible(False)
        root.addWidget(self.progress)

        buttons = QHBoxLayout()
        self.refresh_button = QPushButton("Обновить")
        self.open_button = QPushButton("Открыть файл")
        self.folder_button = QPushButton("Открыть папку")
        self.rename_button = QPushButton("Переименовать")
        self.rename_button.setToolTip(tr("Изменить имя WAV-файла непосредственно во внутреннем хранилище TX."))
        self.rename_button.setEnabled(False)
        self.delete_button = QPushButton("Удалить")
        self.delete_button.setObjectName("Danger")
        self.delete_button.setToolTip(tr("Безвозвратно удалить выбранные WAV-файлы из внутреннего хранилища TX."))
        self.delete_button.setEnabled(False)
        self.copy_button = QPushButton("Скопировать выбранное…")
        self.copy_button.setObjectName("Primary")
        self.close_button = QPushButton("Закрыть")
        buttons.addWidget(self.refresh_button)
        buttons.addWidget(self.open_button)
        buttons.addWidget(self.folder_button)
        buttons.addWidget(self.rename_button)
        buttons.addWidget(self.delete_button)
        buttons.addStretch(1)
        buttons.addWidget(self.copy_button)
        buttons.addWidget(self.close_button)
        root.addLayout(buttons)

        self.refresh_button.clicked.connect(self.refresh)
        self.open_button.clicked.connect(self.open_selected)
        self.folder_button.clicked.connect(self.open_folder)
        self.rename_button.clicked.connect(self.rename_selected)
        self.delete_button.clicked.connect(self.delete_selected)
        self.copy_button.clicked.connect(self.copy_selected)
        self.close_button.clicked.connect(self.reject)
        self.play_button.clicked.connect(self.play_selected)
        self.pause_button.clicked.connect(self.pause_or_resume)
        self.stop_button.clicked.connect(self.stop_playback)
        self.seek_slider.sliderMoved.connect(self._seek_to)
        self.table.itemSelectionChanged.connect(self._update_play_controls)
        self.table.itemDoubleClicked.connect(lambda *_: self.play_selected())
        self.pause_button.setEnabled(False)
        self.stop_button.setEnabled(False)
        self.play_button.setEnabled(False)
        self.refresh()
        self._update_play_controls()
        translate_widget_tree(self)

    @staticmethod
    def _format_time(milliseconds: int) -> str:
        total_seconds = max(0, int(milliseconds // 1000))
        minutes, seconds = divmod(total_seconds, 60)
        return f"{minutes:02d}:{seconds:02d}"

    def _update_play_controls(self) -> None:
        selected = self._selected_entries()
        has_selection = bool(selected)
        available = self.player is not None
        self.play_button.setEnabled(has_selection and available and not self._busy)
        self.rename_button.setEnabled(len(selected) == 1 and not self._busy)
        self.delete_button.setEnabled(has_selection and not self._busy)
        if self.player is None:
            self.play_button.setToolTip(tr("Встроенное воспроизведение недоступно в этой сборке."))
        else:
            self.play_button.setToolTip(tr("Прослушать выбранную WAV-запись внутри окна хранилища."))

    def play_selected(self) -> None:
        selected = self._selected_entries()
        if not selected:
            self.playback_status.setText(tr("Сначала выбери WAV-файл в списке."))
            return
        if self.player is None:
            self.playback_status.setText(tr("Встроенное воспроизведение недоступно: модуль Qt Multimedia не установлен."))
            return
        entry = selected[0]
        if entry.path.suffix.lower() != ".wav" or not entry.path.is_file():
            self.playback_status.setText(tr("Выбранный аудиофайл недоступен для воспроизведения."))
            return
        self.player.stop()
        self.player.setSource(QUrl.fromLocalFile(str(entry.path.resolve())))
        self.seek_slider.setValue(0)
        self.seek_slider.setEnabled(True)
        self.playback_status.setText(tr("Воспроизведение: {name}").format(name=entry.path.name))
        self.player.play()

    def pause_or_resume(self) -> None:
        if self.player is None:
            return
        if self.player.playbackState() == QMediaPlayer.PlaybackState.PlayingState:
            self.player.pause()
        elif self.player.source().isValid():
            self.player.play()

    def stop_playback(self) -> None:
        if self.player is None:
            return
        self.player.stop()
        self.seek_slider.setValue(0)

    def _seek_to(self, position: int) -> None:
        if self.player is not None:
            self.player.setPosition(int(position))

    def _player_position_changed(self, position: int) -> None:
        if not self.seek_slider.isSliderDown():
            self.seek_slider.setValue(int(position))
        self._update_time_label(position, self.player.duration() if self.player is not None else 0)

    def _player_duration_changed(self, duration: int) -> None:
        self.seek_slider.setRange(0, max(0, int(duration)))
        self.seek_slider.setEnabled(duration > 0)
        self._update_time_label(self.player.position() if self.player is not None else 0, duration)

    def _update_time_label(self, position: int, duration: int) -> None:
        self.time_label.setText(f"{self._format_time(position)} / {self._format_time(duration)}")

    def _player_state_changed(self, state) -> None:
        playing = state == QMediaPlayer.PlaybackState.PlayingState
        paused = state == QMediaPlayer.PlaybackState.PausedState
        self.pause_button.setEnabled(playing or paused)
        self.pause_button.setText("Ⅱ" if playing else "▶")
        self.pause_button.setToolTip(tr("Пауза" if playing else "Продолжить воспроизведение"))
        self.stop_button.setEnabled(state != QMediaPlayer.PlaybackState.StoppedState)

    def _player_error(self, error, error_string: str) -> None:
        if error == QMediaPlayer.Error.NoError:
            return
        self.playback_status.setText(tr("Ошибка воспроизведения: {error}").format(error=error_string or tr("неизвестная ошибка")))
        self.pause_button.setEnabled(False)
        self.stop_button.setEnabled(False)

    @staticmethod
    def _format_size(size: int) -> str:
        value = float(size)
        for unit in ("B", "KB", "MB", "GB"):
            if value < 1024 or unit == "GB":
                return f"{value:.1f} {unit}" if unit != "B" else f"{int(value)} B"
            value /= 1024
        return f"{value:.1f} GB"

    def refresh(self) -> None:
        if self._worker is not None and self._worker.isRunning():
            return
        self._populate_entries(scan_recordings())

    @staticmethod
    def _entry_timestamp(entry: RecordingEntry) -> float:
        stamp = entry.recorded_at or entry.modified_at
        try:
            return stamp.timestamp()
        except (OSError, OverflowError, ValueError):
            return 0.0

    def _populate_entries(self, entries: list[RecordingEntry]) -> None:
        self.entries = list(entries)
        self.table.setSortingEnabled(False)
        self.table.setRowCount(len(self.entries))
        for row, entry in enumerate(self.entries):
            stamp_value = entry.recorded_at or entry.modified_at
            stamp = stamp_value.strftime("%Y-%m-%d %H:%M:%S")
            tx_slot = entry.transmitter_slot if entry.transmitter_slot is not None else 99
            tx = f"TX{entry.transmitter_slot}" if entry.transmitter_slot is not None else "TX —"
            volume = entry.volume.drive or str(entry.volume)
            folder = str(entry.path.parent)
            filename = entry.path.name
            kind_label = tr("Оригинал") if entry.kind == "orig" else (tr("Обработанный") if entry.kind == "edit" else "WAV")
            timestamp = self._entry_timestamp(entry)
            values = [tx, stamp, filename, kind_label, self._format_size(entry.size), volume, folder]
            sort_keys = [
                (tx_slot, -timestamp, filename.casefold(), volume.casefold()),
                (timestamp, tx_slot, filename.casefold()),
                (filename.casefold(), tx_slot, -timestamp),
                (kind_label.casefold(), tx_slot, -timestamp),
                (int(entry.size), tx_slot, -timestamp),
                (volume.casefold(), tx_slot, -timestamp),
                (folder.casefold(), tx_slot, -timestamp),
            ]
            for column, value in enumerate(values):
                item = StorageSortItem(value, sort_keys[column], entry if column == 0 else None)
                if column in (2, 5, 6):
                    item.setToolTip(filename if column == 2 else (volume if column == 5 else folder))
                self.table.setItem(row, column, item)

        # Default is always TX order (TX1, TX2, TX3, TX4), with newest first
        # inside each group. Clicking any header switches to that column's
        # correctly typed sort key (numeric size, datetime, filename, etc.).
        self.table.setSortingEnabled(True)
        self.table.horizontalHeader().setSortIndicator(0, Qt.SortOrder.AscendingOrder)
        self.table.sortItems(0, Qt.SortOrder.AscendingOrder)
        if self.entries:
            self.status.setText(tr("Найдено файлов: {count} · общий объём: {size}").format(
                count=len(self.entries), size=self._format_size(sum(x.size for x in self.entries))
            ))
        else:
            self.status.setText(tr(
                "Записи не найдены. Проверь подключение кабеля и наличие папок TX_MIC… на диске. "
                "Если включена защита паролем, временно отключи её в DJI Mimo."
            ))

    def _selected_entries(self) -> list[RecordingEntry]:
        rows = sorted({index.row() for index in self.table.selectionModel().selectedRows()})
        selected: list[RecordingEntry] = []
        for row in rows:
            item = self.table.item(row, 0)
            entry = item.data(Qt.ItemDataRole.UserRole) if item is not None else None
            if isinstance(entry, RecordingEntry):
                selected.append(entry)
        return selected

    def open_selected(self) -> None:
        selected = self._selected_entries()
        if not selected:
            QMessageBox.information(self, tr("Хранилище"), tr("Сначала выбери файл в списке."))
            return
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(selected[0].path)))

    def open_folder(self) -> None:
        selected = self._selected_entries()
        if not selected:
            QMessageBox.information(self, tr("Хранилище"), tr("Сначала выбери файл в списке."))
            return
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(selected[0].path.parent)))

    def _stop_playback_for_file_change(self) -> None:
        if self.player is not None:
            self.player.stop()
            self.player.setSource(QUrl())

    def rename_selected(self) -> None:
        selected = self._selected_entries()
        if len(selected) != 1:
            QMessageBox.information(self, tr("Переименование записи"), tr("Выбери ровно одну WAV-запись."))
            return

        entry = selected[0]
        new_name, accepted = QInputDialog.getText(
            self, tr("Переименование записи"),
            tr("Новое имя файла (расширение .wav добавится автоматически):"),
            text=entry.path.stem,
        )
        if not accepted:
            return
        if not new_name.strip():
            return
        if new_name.strip() == entry.path.stem or new_name.strip() == entry.path.name:
            return

        warning = tr(
            "Имя файла будет изменено непосредственно во внутреннем хранилище TX. "
            "DJI Mimo или прошивка передатчика могут ожидать исходный формат имени. "
            "Сначала скопируй важную запись на компьютер. Продолжить?"
        )
        answer = QMessageBox.warning(
            self, tr("Подтверждение переименования"), warning,
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if answer != QMessageBox.StandardButton.Yes:
            return

        self._stop_playback_for_file_change()
        try:
            renamed = rename_recording(entry, new_name)
        except (OSError, ValueError, TypeError) as exc:
            QMessageBox.warning(
                self, tr("Не удалось переименовать запись"),
                tr("Файл не изменён: {error}").format(error=str(exc)),
            )
            return

        self.refresh()
        self.status.setText(tr("Переименовано: {name}").format(name=renamed.name))

    def delete_selected(self) -> None:
        selected = self._selected_entries()
        if not selected:
            QMessageBox.information(self, tr("Удаление записей"), tr("Сначала выбери один или несколько файлов."))
            return

        names = [entry.path.name for entry in selected[:6]]
        details = "\n".join(names)
        if len(selected) > len(names):
            details += tr("\n… и ещё {count}").format(count=len(selected) - len(names))
        question = tr(
            "Безвозвратно удалить {count} WAV-записей из внутреннего хранилища?"
        ).format(count=len(selected))
        warning = question + "\n\n" + details + "\n\n" + tr(
            "Убедись, что внутренняя запись остановлена и накопитель не используется другим приложением."
        ) + "\n\n" + tr(
            "Удалённые файлы нельзя восстановить из этой программы. Продолжить?"
        )
        answer = QMessageBox.warning(
            self, tr("Подтверждение удаления"), warning,
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if answer != QMessageBox.StandardButton.Yes:
            return

        self._stop_playback_for_file_change()
        deleted, errors = delete_recordings(selected)
        message = tr("Удалено файлов: {deleted}. Ошибок: {failed}.").format(
            deleted=len(deleted), failed=len(errors)
        )
        self.refresh()
        self.status.setText(message)
        if errors:
            QMessageBox.warning(
                self, tr("Удаление завершено с ошибками"),
                message + "\n\n" + "\n".join(errors)[:4000],
            )
        else:
            QMessageBox.information(self, tr("Удаление завершено"), message)

    def copy_selected(self) -> None:
        selected = self._selected_entries()
        if not selected:
            QMessageBox.information(self, tr("Экспорт записей"), tr("Сначала выбери один или несколько файлов."))
            return
        destination = QFileDialog.getExistingDirectory(self, tr("Папка для экспорта записей"))
        if not destination:
            return
        self._set_busy(True)
        self.progress.setVisible(True)
        self.progress.setRange(0, 100)
        self.progress.setValue(0)
        self.status.setText(tr("Копирование файлов…"))
        self._worker = _StorageCopyWorker(selected, Path(destination), self)
        self._worker.progress.connect(self._copy_progress)
        self._worker.completed.connect(self._copy_completed)
        self._worker.start()

    def _copy_progress(self, done: int, total: int, name: str) -> None:
        self.progress.setValue(int(done * 100 / total) if total > 0 else 0)
        self.status.setText(tr("Копирование: {name} · {done} / {total}").format(
            name=name, done=self._format_size(done), total=self._format_size(total)
        ))

    def _copy_completed(self, copied: int, failed: int, details: str) -> None:
        self._set_busy(False)
        self.progress.setVisible(False)
        message = tr("Скопировано файлов: {copied}. Ошибок: {failed}.").format(copied=copied, failed=failed)
        self.status.setText(message)
        if failed:
            QMessageBox.warning(self, tr("Экспорт завершён с ошибками"), message + "\n\n" + details[:4000])
        else:
            QMessageBox.information(self, tr("Экспорт завершён"), message)

    def _set_busy(self, busy: bool) -> None:
        self._busy = bool(busy)
        for button in (
            self.refresh_button, self.open_button, self.folder_button,
            self.rename_button, self.delete_button, self.copy_button,
        ):
            button.setEnabled(not busy)
        self.close_button.setEnabled(not busy)
        self._update_play_controls()

    def closeEvent(self, event) -> None:  # noqa: N802 - Qt override
        if self.player is not None:
            self.player.stop()
            self.player.setSource(QUrl())
        if self._worker is not None and self._worker.isRunning():
            self._worker.cancel_event.set()
            # Do not destroy a running QThread. The copy loop checks the cancel
            # event between 1 MiB chunks and removes any partial file.
            self._worker.wait()
        super().closeEvent(event)


class RecordingPage(ScrollPage):
    setting_requested = Signal(str, str, object)
    format_requested = Signal(int)

    def __init__(self, parent=None) -> None:
        super().__init__("Внутренняя запись", "Управление записью и параметрами памяти каждого передатчика.", parent)
        card, layout = self.add_card("Выбор передатчика", "Параметры записи применяются только к выбранному TX.")
        line = QHBoxLayout()
        line.setContentsMargins(0, 0, 0, 0)
        line.setSpacing(9)
        line.addWidget(QLabel("Передатчик"))
        self.tx_selector = QComboBox()
        self.tx_selector.setObjectName("RecordingTxSelector")
        self.tx_selector.setMinimumWidth(104)
        self.tx_selector.setMaximumWidth(132)
        for i in range(1, 5):
            # Keep popup row text immutable; live connection status is shown
            # beside the combo and cannot shift the rows under the pointer.
            self.tx_selector.addItem(f"TX{i}", i - 1)
        line.addWidget(self.tx_selector)
        self.selector_status = MutedLabel("Ожидание статуса TX")
        self.selector_status.setMinimumWidth(112)
        line.addWidget(self.selector_status)
        line.addStretch(1)
        self.summary_total = RecordingMetricPill("Общая ёмкость", "—", "Значение по данным протокола")
        self.summary_remaining = RecordingMetricPill("Остаток", "—", "Значение по данным протокола")
        line.addWidget(self.summary_total)
        line.addWidget(self.summary_remaining)
        layout.addLayout(line)

        card, layout = self.add_card("Управление записью", "REC, формат файла и автоматическое начало записи.")
        self.record_action_row = QHBoxLayout()
        self.record_button = RecordingButton()
        self.record_button.requested.connect(
            lambda key, value: self.setting_requested.emit(f"tx{self.selected_tx + 1}", key, value)
        )
        self.record_action_row.addWidget(self.record_button, 0, Qt.AlignmentFlag.AlignLeft)
        self.record_action_hint = MutedLabel("Кнопка начинает запись, а при активной записи останавливает её.")
        self.record_action_hint.setWordWrap(True)
        self.record_action_row.addWidget(self.record_action_hint, 1)
        layout.addLayout(self.record_action_row)

        self.toggles: dict[str, ToggleRow] = {}
        specs = [
            ("float32Recording", "32-bit Float Recording", "Запись с расширенным динамическим диапазоном."),
            ("fileOptionEditedFile", "File Option: Edited File", "Параметр обработки внутреннего файла."),
            ("startupAutoRecording1", "Startup Auto Recording (Mobile / Mini RX)", "Совместимость с соответствующими приёмниками."),
            ("startupAutoRecording2s", "Startup Auto Recording (Mini 2S RX)", "Автозапись при включении TX с Mini 2S RX."),
            ("autoRecordingWithReceiver", "Auto Recording With Receiver", "Автозапись при подключении к RX."),
            ("lowPowerAutoRecording", "Low Power Auto Recording", "Автозапись в режиме низкого энергопотребления."),
            ("loopRecording", "Loop Recording", "Циклическая запись."),
            ("recStop", "REC Stop Lock", "Блокировка остановки внутренней записи кнопкой REC. Это настройка защиты, а не команда остановки."),
        ]
        self.toggle_grid = QGridLayout()
        self.toggle_grid.setHorizontalSpacing(22)
        self.toggle_grid.setVerticalSpacing(4)
        for index, (key, title, note) in enumerate(specs):
            row = ToggleRow(title, note)
            row.requested.connect(lambda checked, k=key: self._send(k, checked))
            self.toggle_grid.addWidget(row, index // 2, index % 2)
            self.toggles[key] = row
        layout.addLayout(self.toggle_grid)
        self.format_button = QPushButton(tr("🔥 Форматировать память выбранного TX…"))
        self.format_button.setObjectName("Danger")
        self.format_button.setProperty("formatState", "idle")
        self.format_button.clicked.connect(self._format)
        self._formatting_tx: int | None = None
        self._format_pulse_step = 0
        self._format_glow = QGraphicsDropShadowEffect(self.format_button)
        self._format_glow.setOffset(0, 0)
        self._format_glow.setColor(QColor("#FF642E"))
        self._format_glow.setBlurRadius(0)
        self.format_button.setGraphicsEffect(self._format_glow)
        self._format_pulse_timer = QTimer(self)
        self._format_pulse_timer.setInterval(260)
        self._format_pulse_timer.timeout.connect(self._pulse_format_glow)
        self._format_finish_timer = QTimer(self)
        self._format_finish_timer.setSingleShot(True)
        self._format_finish_timer.setInterval(6500)
        self._format_finish_timer.timeout.connect(self._begin_format_fade)
        self._format_fade_animation = QPropertyAnimation(self._format_glow, b"blurRadius", self)
        self._format_fade_animation.setDuration(850)
        self._format_fade_animation.finished.connect(self._finish_format_activity)
        layout.addWidget(self.format_button)
        self.note = MutedLabel("Форматирование необратимо удаляет все внутренние записи выбранного передатчика.")
        self.note.setWordWrap(True)
        layout.addWidget(self.note)
        self.selected_tx = 0
        self.tx_selector.currentIndexChanged.connect(self._selection_changed)
        self._tx_states: list[dict[str, Any] | None] = [None] * 4

        storage_card, storage_layout = self.add_card(
            "Внутреннее хранилище",
            "Просмотр и экспорт WAV-записей, доступных на подключённом накопителе Mini 2S.",
        )
        storage_hint = MutedLabel(
            "Для доступа подключи передатчик магнитным кабелем или стандартный зарядный кейс Mini 2S по USB-C."
        )
        storage_hint.setWordWrap(True)
        storage_layout.addWidget(storage_hint)
        self.storage_button = QPushButton("Открыть хранилище записей…")
        self.storage_button.setObjectName("Primary")
        self.storage_button.clicked.connect(self._open_storage)
        storage_layout.addWidget(self.storage_button)
        self.add_spacer()

    def _open_storage(self) -> None:
        dialog = StorageBrowserDialog(self)
        dialog.exec()

    def _selection_changed(self, index: int) -> None:
        self.selected_tx = max(0, index)
        self._refresh()

    def _send(self, key: str, value: object) -> None:
        self.setting_requested.emit(f"tx{self.selected_tx + 1}", key, value)

    def _format(self) -> None:
        self.format_requested.emit(self.selected_tx)

    def _refresh(self) -> None:
        tx = self._tx_states[self.selected_tx] if self._tx_states else None
        connected = bool(tx and tx.get("deviceName") == "DJI Mic Mini 2S")
        self.selector_status.setText(
            tr("● Подключён") if connected else tr("○ Не подключён")
        )
        self.selector_status.setObjectName("Success" if connected else "Muted")
        self.selector_status.style().unpolish(self.selector_status)
        self.selector_status.style().polish(self.selector_status)
        self.selector_status.setToolTip(
            tr("Текущий статус выбранного передатчика.")
        )
        for key, row in self.toggles.items():
            row.set_enabled(connected)
            row.set_value(tx.get(key) if connected and tx is not None else None)
        self.record_button.set_recording_state(tx.get("rec") if connected and tx is not None else None, connected)
        self._refresh_format_button()
        if not connected:
            self.summary_total.set_values("—", "Передатчик не подключён")
            self.summary_remaining.set_values("—", "Передатчик не подключён")
        else:
            self.summary_total.set_values(str(tx.get("recordingTimeTotal", "—")), "Raw / 10 из статуса Mini 2S")
            self.summary_remaining.set_values(str(tx.get("recordingTimeRemaining", "—")), "Raw / 10 из статуса Mini 2S")

    def set_state(self, state: dict[str, Any]) -> None:
        self._tx_states = [state.get(f"tx{i}") for i in range(1, 5)]
        # The combo model and all row labels are immutable while the page is
        # alive. Updating even item text during an open native popup can make
        # Qt reposition the popup under the pointer. Live state is rendered
        # in selector_status outside the popup instead.
        self._refresh()

    def on_format_sent(self, tx_index: int) -> None:
        """Show a short animated fire/glow only after USB OUT succeeded."""
        self._formatting_tx = int(tx_index)
        self._format_fade_animation.stop()
        self._format_pulse_step = 0
        self._format_finish_timer.start()
        self._format_pulse_timer.start()
        self._refresh_format_button()

    def _pulse_format_glow(self) -> None:
        if self._formatting_tx is None:
            self._format_pulse_timer.stop()
            self._format_glow.setBlurRadius(0)
            return
        if self.selected_tx != self._formatting_tx:
            self._format_glow.setBlurRadius(0)
            return
        self._format_pulse_step = (self._format_pulse_step + 1) % 4
        self._format_glow.setBlurRadius((17, 26, 34, 24)[self._format_pulse_step])

    def _begin_format_fade(self) -> None:
        """Fade the fire glow smoothly after the bounded command activity window."""
        self._format_pulse_timer.stop()
        self._format_fade_animation.stop()
        self._format_fade_animation.setStartValue(float(self._format_glow.blurRadius()))
        self._format_fade_animation.setEndValue(0.0)
        self._format_fade_animation.start()

    def _finish_format_activity(self) -> None:
        self._format_pulse_timer.stop()
        self._format_fade_animation.stop()
        self._formatting_tx = None
        self._format_glow.setBlurRadius(0)
        self._refresh_format_button()

    def _refresh_format_button(self) -> None:
        formatting = self._formatting_tx == self.selected_tx
        if formatting:
            self.format_button.setText(tr("🔥 Форматирование TX{index}…").format(index=self.selected_tx + 1))
            self.format_button.setProperty("formatState", "active")
            self.format_button.setEnabled(False)
        else:
            self.format_button.setText(tr("🔥 Форматировать память выбранного TX…"))
            self.format_button.setProperty("formatState", "idle")
            tx = self._tx_states[self.selected_tx] if self._tx_states else None
            connected = bool(tx and tx.get("deviceName") == "DJI Mic Mini 2S")
            self.format_button.setEnabled(connected)
            self._format_glow.setBlurRadius(0)
        self.format_button.style().unpolish(self.format_button)
        self.format_button.style().polish(self.format_button)


class ConfigurationPage(ScrollPage):
    apply_requested = Signal(object)

    def __init__(self, parent=None) -> None:
        super().__init__("Конфигурация и диагностика", "JSON-профили, полный снимок состояния и журнал USB-сессии.", parent)
        card, layout = self.add_card("JSON-конфигурация", "Формат совместим с dji-mic-mo: rx, tx, tx1, tx2, tx3, tx4.")
        self.editor = QPlainTextEdit()
        self.editor.setPlaceholderText('{\n  "rx": {"stereo": true},\n  "tx1": {"transmitterGain": -3}\n}')
        self.editor.setMinimumHeight(245)
        self.editor.setLineWrapMode(QPlainTextEdit.LineWrapMode.NoWrap)
        layout.addWidget(self.editor)
        buttons = QHBoxLayout()
        self.import_button = QPushButton("Импорт JSON…")
        self.export_button = QPushButton("Экспорт текущей конфигурации…")
        self.apply_button = QPushButton("Применить конфигурацию")
        self.apply_button.setObjectName("Primary")
        buttons.addWidget(self.import_button)
        buttons.addWidget(self.export_button)
        buttons.addStretch(1)
        buttons.addWidget(self.apply_button)
        layout.addLayout(buttons)
        self.import_button.clicked.connect(self._import)
        self.export_button.clicked.connect(self._export)
        self.apply_button.clicked.connect(self._apply)

        card, layout = self.add_card("Текущее состояние", "Последний декодированный снимок устройства.")
        self.state_view = QPlainTextEdit()
        self.state_view.setReadOnly(True)
        self.state_view.setMinimumHeight(220)
        layout.addWidget(self.state_view)

        card, layout = self.add_card("Журнал событий", "Сообщения соединения, чтения USB и отправки команд.")
        self.log_view = QPlainTextEdit()
        self.log_view.setReadOnly(True)
        self.log_view.setMinimumHeight(170)
        layout.addWidget(self.log_view)
        self.add_spacer()
        self._last_state: dict[str, Any] = {}

    def _import(self) -> None:
        path, _ = QFileDialog.getOpenFileName(self, tr("Импорт конфигурации"), "", "JSON (*.json)")
        if not path:
            return
        try:
            with open(path, "r", encoding="utf-8") as file:
                data = json.load(file)
            self.editor.setPlainText(json.dumps(data, ensure_ascii=False, indent=2))
        except Exception as exc:
            QMessageBox.critical(self, tr("Ошибка импорта"), str(exc))

    def _export(self) -> None:
        path, _ = QFileDialog.getSaveFileName(self, tr("Экспорт конфигурации"), "dji-mic-config.json", "JSON (*.json)")
        if not path:
            return
        data = _state_to_config(self._last_state)
        try:
            with open(path, "w", encoding="utf-8") as file:
                json.dump(data, file, ensure_ascii=False, indent=2)
            QMessageBox.information(self, tr("Экспорт"), tr("Конфигурация сохранена."))
        except Exception as exc:
            QMessageBox.critical(self, tr("Ошибка экспорта"), str(exc))

    def _apply(self) -> None:
        try:
            data = json.loads(self.editor.toPlainText())
            requests = build_configuration_requests(data)
        except Exception as exc:
            QMessageBox.warning(self, tr("Некорректная конфигурация"), str(exc))
            return
        if not requests:
            QMessageBox.information(self, tr("Конфигурация"), tr("В JSON нет применимых настроек."))
            return
        self.apply_requested.emit(requests)

    def set_state(self, state: dict[str, Any]) -> None:
        self._last_state = state
        self.state_view.setPlainText(json.dumps(state, ensure_ascii=False, indent=2))

    def add_log(self, line: str) -> None:
        self.log_view.appendPlainText(line)
        doc = self.log_view.document()
        if doc.blockCount() > 600:
            cursor = self.log_view.textCursor()
            cursor.movePosition(cursor.MoveOperation.Start)
            cursor.select(cursor.SelectionType.LineUnderCursor)
            cursor.removeSelectedText()
            cursor.deleteChar()


def _state_to_config(state: dict[str, Any]) -> dict[str, Any]:
    output: dict[str, Any] = {"rx": {}, "tx": {}}
    rx = state.get("rx") or {}
    tx = state.get("tx") or {}
    rx_keys = ["safetyTrack", "clippingControl", "autoOff", "receiverOnOffWithCamera", "plugFreeExternalSpeaker"]
    tx_keys = list(RULES["tx"].keys())
    for key in rx_keys:
        if rx.get(key) is not None:
            output["rx"][key] = rx[key]
    mode = state.get("audioMode")
    if mode is not None:
        output["rx"]["stereo"] = mode == "stereo"
        output["rx"]["quadraphonic"] = mode == "quad"
    for key in tx_keys:
        if tx.get(key) is not None:
            output["tx"][key] = tx[key]
    tx_keys = [key for key, rule in RULES["txi"].items() if rule.writable]
    for index in range(1, 5):
        node = state.get(f"tx{index}")
        if not node:
            continue
        values = {key: node[key] for key in tx_keys if node.get(key) is not None}
        rich = node.get("voiceToneRich")
        bright = node.get("voiceToneBright")
        if rich is not None:
            values["voiceToneRich"] = rich
        if bright is not None:
            values["voiceToneBright"] = bright
        output[f"tx{index}"] = values
    return output
