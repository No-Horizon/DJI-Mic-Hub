"""Reusable polished Qt controls with explicit pending/read-back feedback."""

from __future__ import annotations


from PySide6.QtCore import Qt, QPoint, QRect, QRectF, QSize, QSignalBlocker, QTimer, Signal
from PySide6.QtGui import QColor, QFont, QIcon, QLinearGradient, QPainter, QPainterPath, QPen, QPixmap, QRadialGradient
from ..i18n import tr

from PySide6.QtWidgets import (
    QCheckBox, QComboBox, QFrame, QHBoxLayout, QLabel, QProgressBar,
    QPushButton, QSlider, QSpinBox, QVBoxLayout, QWidget, QGraphicsDropShadowEffect,
)


class DownwardComboBox(QComboBox):
    """Combo box whose popup is always anchored immediately below the control.

    Qt's native combo popup may align the current row with the edit/display
    area and consequently open above the widget for one selected index. The
    language picker has only two fixed rows, so pinning the popup container to
    the control's lower edge gives the same predictable direction in both
    locales without changing its model or selection semantics.
    """

    def showPopup(self) -> None:  # noqa: N802 - Qt override
        super().showPopup()
        QTimer.singleShot(0, self._position_popup_below)

    def _position_popup_below(self) -> None:
        popup = self.view().window()
        if popup is self or not popup.isVisible():
            return
        screen = self.screen()
        if screen is None:
            return

        available = screen.availableGeometry()
        anchor = self.mapToGlobal(QPoint(0, self.height()))
        width = min(max(self.width(), popup.width()), available.width())
        x = min(max(anchor.x(), available.left()), available.right() - width + 1)
        # Never flip upward: when the screen is constrained, keep the popup
        # below the selector and limit its height to the remaining space.
        y = min(max(anchor.y(), available.top()), available.bottom())
        room_below = max(1, available.bottom() - y + 1)
        height = min(max(popup.height(), popup.sizeHint().height()), room_below)
        popup.setGeometry(x, y, width, height)


class ReceiverArtworkWidget(QWidget):
    """Owner-supplied DJI Mic Mini 2S 4-TX receiver photo with live TX LEDs.

    LED centres are measured in the original 384x272 source image.  Looking at
    the receiver exactly as pictured, the printed labels run 4, 3, 2, 1 from
    left to right; therefore TX1 is the rightmost lamp and TX4 is leftmost.
    Only a translucent light is painted over each real indicator window —
    the product photo itself is never edited or replaced.
    """

    SOURCE_SIZE = (384.0, 272.0)
    LED_CENTERS_BY_TX = (
        (330.5, 55.5),  # TX1 — rightmost window
        (307.5, 55.5),  # TX2
        (284.5, 55.5),  # TX3
        (261.5, 55.5),  # TX4 — leftmost window
    )

    def __init__(self, image_path, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._pixmap = QPixmap(str(image_path))
        self._connected_slots = (False, False, False, False)
        self.setObjectName("ReceiverArtwork4Tx")
        self.setFixedSize(220, 156)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setAccessibleName("DJI Mic Mini 2S four-transmitter receiver")
        self.setToolTip(
            "Индикаторы на изображении соответствуют слотам TX1–TX4. "
            "TX1 — крайний справа, TX4 — крайний слева."
        )

    @property
    def connected_slots(self) -> tuple[bool, bool, bool, bool]:
        return self._connected_slots

    def set_connected_slots(self, states) -> None:
        values = tuple(bool(value) for value in states)
        values = (values + (False, False, False, False))[:4]
        if values == self._connected_slots:
            return
        self._connected_slots = values
        active = [f"TX{index + 1}" for index, value in enumerate(values) if value]
        if active:
            self.setToolTip("Подключены: " + ", ".join(active) + ". Индикаторы подсвечены на фотографии ресивера.")
        else:
            self.setToolTip("Нет подключённых TX. Четыре индикатора на фотографии неактивны.")
        self.update()

    def _image_rect(self) -> QRectF:
        if self._pixmap.isNull():
            return QRectF()
        scale = min(self.width() / self._pixmap.width(), self.height() / self._pixmap.height())
        width = self._pixmap.width() * scale
        height = self._pixmap.height() * scale
        return QRectF((self.width() - width) / 2.0, (self.height() - height) / 2.0, width, height)

    def paintEvent(self, event) -> None:  # noqa: N802 - Qt override
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)
        if self._pixmap.isNull():
            painter.end()
            return

        target = self._image_rect()
        source = QRectF(self._pixmap.rect())
        painter.drawPixmap(target, self._pixmap, source)
        scale = target.width() / self._pixmap.width()

        for index, connected in enumerate(self._connected_slots):
            if not connected:
                continue
            source_x, source_y = self.LED_CENTERS_BY_TX[index]
            cx = target.x() + source_x * scale
            cy = target.y() + source_y * scale

            painter.save()
            # Soft green halo; it remains constrained to the physical LED area.
            glow = QRadialGradient(cx, cy, 7.8 * scale)
            glow.setColorAt(0.0, QColor(75, 255, 142, 145))
            glow.setColorAt(0.48, QColor(42, 242, 122, 78))
            glow.setColorAt(1.0, QColor(42, 242, 122, 0))
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(glow)
            painter.drawEllipse(QRectF(cx - 7.8 * scale, cy - 9.0 * scale, 15.6 * scale, 18.0 * scale))

            # Bright inner capsule sits directly over the inactive grey window.
            lamp = QLinearGradient(cx, cy - 6.0 * scale, cx, cy + 6.0 * scale)
            lamp.setColorAt(0.0, QColor(220, 255, 224, 245))
            lamp.setColorAt(0.28, QColor(151, 255, 174, 255))
            lamp.setColorAt(0.72, QColor(57, 245, 126, 255))
            lamp.setColorAt(1.0, QColor(20, 176, 88, 245))
            painter.setCompositionMode(QPainter.CompositionMode.CompositionMode_SourceOver)
            painter.setBrush(lamp)
            painter.setPen(QPen(QColor(197, 255, 211, 210), max(0.45, 0.6 * scale)))
            painter.drawRoundedRect(
                QRectF(cx - 2.35 * scale, cy - 6.1 * scale, 4.7 * scale, 12.2 * scale),
                2.25 * scale,
                2.25 * scale,
            )
            painter.restore()
        painter.end()


class Card(QFrame):
    def __init__(self, parent: QWidget | None = None, *, accent: bool = False) -> None:
        super().__init__(parent)
        self.setObjectName("Card")
        self.setProperty("accent", accent)
        self.setFrameShape(QFrame.Shape.NoFrame)
        self.layout_box = QVBoxLayout(self)
        self.layout_box.setContentsMargins(14, 12, 14, 12)
        self.layout_box.setSpacing(8)


class PageHeader(QWidget):
    def __init__(self, title: str, subtitle: str = "", parent: QWidget | None = None) -> None:
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 8)
        layout.setSpacing(4)
        title_label = QLabel(title)
        title_label.setObjectName("PageTitle")
        layout.addWidget(title_label)
        if subtitle:
            sub = QLabel(subtitle)
            sub.setObjectName("Muted")
            sub.setWordWrap(True)
            layout.addWidget(sub)


class SectionLabel(QLabel):
    def __init__(self, text: str, parent: QWidget | None = None) -> None:
        super().__init__(text, parent)
        self.setObjectName("SectionTitle")


class MutedLabel(QLabel):
    def __init__(self, text: str = "", parent: QWidget | None = None) -> None:
        super().__init__(text, parent)
        self.setObjectName("Muted")


class MetricCard(Card):
    def __init__(self, title: str, value: str = "—", detail: str = "", parent=None) -> None:
        super().__init__(parent, accent=True)
        self.title = QLabel(title.upper())
        self.title.setObjectName("Muted")
        self.value = QLabel(value)
        self.value.setObjectName("MetricValue")
        self.detail = QLabel(detail)
        self.detail.setObjectName("Muted")
        self.layout_box.addWidget(self.title)
        self.layout_box.addWidget(self.value)
        self.layout_box.addWidget(self.detail)

    def set_values(self, value: str, detail: str = "") -> None:
        self.value.setText(value)
        self.detail.setText(detail)


class BinaryUnknownCheckBox(QCheckBox):
    """Binary user toggle with a one-time indeterminate initial state."""

    def nextCheckState(self) -> None:  # noqa: N802 - Qt virtual override
        # Unknown -> Checked on the first click. Thereafter the control is
        # strictly binary: Checked <-> Unchecked, never cycling back to unknown.
        next_state = (
            Qt.CheckState.Unchecked
            if self.checkState() == Qt.CheckState.Checked
            else Qt.CheckState.Checked
        )
        self.setCheckState(next_state)


class RecordingButton(QPushButton):
    """Per-transmitter REC action; the bright state follows TX read-back only."""

    requested = Signal(str, object)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__("● REC", parent)
        self.setObjectName("TxRecordButton")
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFixedSize(86, 34)
        self._connected = False
        self._recording: bool | None = None
        self._pending_target: bool | None = None
        self._failed = False

        self._pending_timer = QTimer(self)
        self._pending_timer.setSingleShot(True)
        self._pending_timer.setInterval(6_000)
        self._pending_timer.timeout.connect(self._pending_expired)
        self._failure_timer = QTimer(self)
        self._failure_timer.setSingleShot(True)
        self._failure_timer.setInterval(6_000)
        self._failure_timer.timeout.connect(self._clear_failure)

        self._glow = QGraphicsDropShadowEffect(self)
        self._glow.setOffset(0, 0)
        self._glow.setColor(QColor("#FF405B"))
        self._glow.setBlurRadius(0)
        self.setGraphicsEffect(self._glow)
        self.clicked.connect(self._request_toggle)
        self._render_state()

    def set_recording_state(self, value: object, connected: bool) -> None:
        self._connected = bool(connected)
        if not self._connected:
            self._pending_timer.stop()
            self._failure_timer.stop()
            self._recording = None
            self._pending_target = None
            self._failed = False
        elif value is not None:
            parsed = bool(value)
            self._recording = parsed
            if self._pending_target is not None and parsed == self._pending_target:
                self._pending_target = None
                self._pending_timer.stop()
                self._failed = False
                self._failure_timer.stop()
        self._render_state()

    def _request_toggle(self) -> None:
        if not self._connected or self._pending_target is not None:
            return
        target = self._recording is not True
        self._pending_target = target
        self._failed = False
        self._failure_timer.stop()
        self._pending_timer.start()
        self._render_state()
        # `rec` is the writable recording state: True starts and False stops.
        # `recStop` is a separate REC Stop Lock setting, not a stop command.
        self.requested.emit("rec", target)

    def _pending_expired(self) -> None:
        if self._pending_target is None:
            return
        self._pending_target = None
        self._failed = True
        self._render_state()
        self._failure_timer.start()

    def _clear_failure(self) -> None:
        self._failed = False
        self._render_state()

    def _render_state(self) -> None:
        pending = self._pending_target is not None
        active = self._recording is True
        self.setText("◌ REC…" if pending else "● REC")
        self.setEnabled(self._connected and not pending)
        self.setProperty("recordingState", "active" if active else "idle")
        self.setProperty("pendingState", "pending" if pending else "no")
        if pending:
            self.setToolTip(tr("Команда записи отправлена; ожидается подтверждение статуса TX."))
        elif self._failed:
            self.setToolTip(tr("Приёмник не подтвердил изменение состояния записи. Проверь статус TX."))
        elif active:
            self.setToolTip(tr("Запись идёт. Нажми REC, чтобы остановить запись этого TX."))
        elif self._connected:
            self.setToolTip(tr("Начать внутреннюю запись на этом передатчике."))
        else:
            self.setToolTip(tr("Кнопка доступна после подключения TX."))
        self._glow.setBlurRadius(19 if active and not pending else 0)
        style = self.style()
        style.unpolish(self)
        style.polish(self)
        self.update()


class VibrationButton(QPushButton):
    """Standalone icon-only shared vibration control for the connected TX group."""

    requested = Signal(str, object)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("SharedTxVibrationButton")
        self.setFixedSize(42, 42)
        self.setIconSize(QSize(28, 28))
        self.setAccessibleName(tr("Общий виброотклик"))
        self.setAccessibleDescription(tr("Управление виброоткликом всех подключённых передатчиков Mini 2S."))
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.setAutoDefault(False)
        self.setToolTip(tr("Общий виброотклик для подключённых TX. Нажми, чтобы включить; состояние уточняется по RX."))
        self._connected = False
        self._confirmed_value: bool | None = None
        self._pending_target: bool | None = None
        self._failed = False

        self._pending_timer = QTimer(self)
        self._pending_timer.setSingleShot(True)
        self._pending_timer.setInterval(6_000)
        self._pending_timer.timeout.connect(self._pending_expired)
        self._failure_timer = QTimer(self)
        self._failure_timer.setSingleShot(True)
        self._failure_timer.setInterval(6_000)
        self._failure_timer.timeout.connect(self._clear_failure)

        self._glow = QGraphicsDropShadowEffect(self)
        self._glow.setOffset(0, 0)
        self._glow.setColor(QColor("#48E69A"))
        self._glow.setBlurRadius(0)
        self.setGraphicsEffect(self._glow)
        self.clicked.connect(self._request_toggle)
        self._render_state()

    @staticmethod
    def _vibration_icon(color: str) -> QIcon:
        pixmap = QPixmap(28, 28)
        pixmap.fill(Qt.GlobalColor.transparent)
        painter = QPainter(pixmap)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        pen = QPen(QColor(color), 1.9, Qt.PenStyle.SolidLine,
                   Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin)
        painter.setPen(pen)
        painter.setBrush(Qt.BrushStyle.NoBrush)
        # Distinct vibration glyph: compact TX core surrounded by paired haptic waves.
        painter.drawRoundedRect(QRectF(11.0, 5.0, 8.0, 18.0), 3.2, 3.2)
        painter.drawRoundedRect(QRectF(13.1, 7.2, 3.8, 2.8), 1.2, 1.2)
        painter.drawLine(13.0, 19.5, 17.0, 19.5)
        for offset in (0.0, 2.0):
            left = QPainterPath()
            left.moveTo(8.0 - offset, 7.0 - offset * 0.35)
            left.cubicTo(4.1 - offset, 9.5, 4.1 - offset, 18.5, 8.0 - offset, 21.0 + offset * 0.35)
            right = QPainterPath()
            right.moveTo(22.0 + offset, 7.0 - offset * 0.35)
            right.cubicTo(25.9 + offset, 9.5, 25.9 + offset, 18.5, 22.0 + offset, 21.0 + offset * 0.35)
            painter.drawPath(left)
            painter.drawPath(right)
        # Short outer impulse marks distinguish vibration from a wireless/radio symbol.
        painter.drawLine(4.0, 12.0, 2.8, 12.0)
        painter.drawLine(4.0, 16.0, 2.8, 16.0)
        painter.drawLine(26.0, 12.0, 27.2, 12.0)
        painter.drawLine(26.0, 16.0, 27.2, 16.0)
        painter.end()
        return QIcon(pixmap)

    def _request_toggle(self) -> None:
        if not self._connected or self._pending_target is not None:
            return
        target = not self._confirmed_value if self._confirmed_value is not None else True
        self._pending_target = bool(target)
        self._failed = False
        self._failure_timer.stop()
        self._pending_timer.start()
        self._render_state()
        self.requested.emit("vibration", bool(target))

    def set_vibration_state(self, value: object, connected: bool) -> None:
        self._connected = bool(connected)
        if not self._connected:
            self._pending_timer.stop()
            self._failure_timer.stop()
            self._confirmed_value = None
            self._pending_target = None
            self._failed = False
        elif value is not None:
            parsed = bool(value)
            # Ignore a stale pre-command readback while a different value is pending.
            if self._pending_target is None:
                self._confirmed_value = parsed
                self._failed = False
                self._failure_timer.stop()
            elif parsed == self._pending_target:
                self._confirmed_value = parsed
                self._pending_target = None
                self._pending_timer.stop()
                self._failed = False
                self._failure_timer.stop()
        self._render_state()

    def _pending_expired(self) -> None:
        if self._pending_target is None:
            return
        self._pending_target = None
        self._failed = True
        self._render_state()
        self._failure_timer.start()

    def _clear_failure(self) -> None:
        self._failed = False
        self._render_state()

    def cancel_pending(self) -> None:
        self._pending_timer.stop()
        self._failure_timer.stop()
        self._pending_target = None
        self._failed = False
        self._render_state()

    def _render_state(self) -> None:
        if not self._connected:
            state = "disconnected"
            color = "#66798B"
            tooltip = tr("Общий виброотклик доступен после подключения RX и хотя бы одного TX.")
        elif self._pending_target is not None:
            state = "pending"
            color = "#E7B75C"
            tooltip = tr("Команда общего виброотклика отправлена; ожидается подтверждение от RX.")
        elif self._failed:
            state = "failed"
            color = "#E27B83"
            tooltip = tr("RX не подтвердил изменение общего виброотклика. Проверь связь с приёмником и TX.")
        elif self._confirmed_value is True:
            state = "active"
            color = "#48E69A"
            tooltip = tr("Общий виброотклик включён для всех подключённых TX. Нажми, чтобы выключить.")
        elif self._confirmed_value is False:
            state = "idle"
            color = "#9AAFC3"
            tooltip = tr("Общий виброотклик выключен для всех подключённых TX. Нажми, чтобы включить.")
        else:
            state = "unknown"
            color = "#8193A5"
            tooltip = tr("Общий виброотклик для подключённых TX. Нажми, чтобы включить; состояние уточняется по RX.")

        self.setProperty("vibrationState", state)
        self.setIcon(self._vibration_icon(color))
        self.setToolTip(tooltip)
        self.setEnabled(self._connected and self._pending_target is None)
        active = state == "active"
        self._glow.setColor(QColor("#48E69A"))
        self._glow.setBlurRadius(17 if active else 0)
        self.style().unpolish(self)
        self.style().polish(self)
        self.update()


class ToggleRow(QWidget):
    """Checkbox row that keeps the requested state visible until read-back."""

    requested = Signal(bool)

    def __init__(self, title: str, subtitle: str = "", parent: QWidget | None = None) -> None:
        super().__init__(parent)
        row = QHBoxLayout(self)
        row.setContentsMargins(0, 5, 0, 5)
        copy = QVBoxLayout()
        copy.setSpacing(2)
        self.title = QLabel(title)
        self.title.setStyleSheet("font-weight: 600;")
        copy.addWidget(self.title)
        self.subtitle = QLabel(subtitle)
        self.subtitle.setObjectName("Muted")
        self.subtitle.setWordWrap(True)
        if subtitle:
            copy.addWidget(self.subtitle)
        row.addLayout(copy, 1)
        self.status = QLabel("")
        self.status.setObjectName("ControlStatus")
        row.addWidget(self.status)
        self.toggle = BinaryUnknownCheckBox()
        self.toggle.setTristate(True)
        self.toggle.setCheckState(Qt.CheckState.PartiallyChecked)
        self.toggle.setCursor(Qt.CursorShape.PointingHandCursor)
        self.toggle.setToolTip(tr("Состояние ещё не получено от RX; штрих означает неизвестное значение."))
        row.addWidget(self.toggle, 0, Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        self._confirmed_value: bool | None = None
        self._pending_value: bool | None = None
        self._pending_timer = QTimer(self)
        self._pending_timer.setSingleShot(True)
        self._pending_timer.setInterval(6_000)
        self._pending_timer.timeout.connect(self._pending_expired)
        self._clear_status_timer = QTimer(self)
        self._clear_status_timer.setSingleShot(True)
        self._clear_status_timer.setInterval(1800)
        self._clear_status_timer.timeout.connect(lambda: self.status.setText(""))
        # clicked() fires even for the first transition out of PartiallyChecked.
        # QCheckBox.toggled(bool) does not reliably do so because Qt may treat
        # PartiallyChecked as already checked. Use a dedicated request signal so
        # every page forwards exactly the user-selected boolean to the worker.
        self.toggle.clicked.connect(self._handle_clicked)

    def _handle_clicked(self, checked: bool) -> None:
        value = bool(checked)
        self._mark_pending(value)
        self.requested.emit(value)

    def _mark_pending(self, value: bool) -> None:
        self._pending_value = bool(value)
        self.status.setText(tr("Отправка…"))
        self.toggle.setToolTip(tr("Команда отправлена; ожидается подтверждение от RX."))
        self._clear_status_timer.stop()
        self._pending_timer.start()

    def _pending_expired(self) -> None:
        if self._pending_value is None:
            return
        self._pending_value = None
        blocker = QSignalBlocker(self.toggle)
        self.toggle.setCheckState(
            Qt.CheckState.PartiallyChecked
            if self._confirmed_value is None
            else Qt.CheckState.Checked if self._confirmed_value else Qt.CheckState.Unchecked
        )
        del blocker
        self.toggle.setToolTip(
            tr("Состояние ещё не получено от RX; штрих означает неизвестное значение.")
            if self._confirmed_value is None
            else tr("Состояние восстановлено по последнему подтверждённому статусу RX.")
        )
        self.status.setText(tr("Нет подтверждения"))
        self._clear_status_timer.start()

    def set_value(self, value: object) -> None:
        if value is None:
            if self._pending_value is None and self._confirmed_value is None:
                blocker = QSignalBlocker(self.toggle)
                self.toggle.setCheckState(Qt.CheckState.PartiallyChecked)
                del blocker
                self.status.setText("")
                self.toggle.setToolTip(tr("Состояние ещё не получено от RX; штрих означает неизвестное значение."))
            return
        parsed = bool(value)
        if self._pending_value is not None:
            if parsed != self._pending_value:
                return
            self._pending_timer.stop()
            self._pending_value = None
        self.status.setText("")
        self._clear_status_timer.stop()
        self._confirmed_value = parsed
        self.toggle.setToolTip(tr("Состояние получено из последнего статуса RX."))
        blocker = QSignalBlocker(self.toggle)
        self.toggle.setCheckState(
            Qt.CheckState.Checked if parsed else Qt.CheckState.Unchecked
        )
        del blocker

    def cancel_pending(self) -> None:
        self._pending_timer.stop()
        self._pending_value = None
        blocker = QSignalBlocker(self.toggle)
        self.toggle.setCheckState(
            Qt.CheckState.PartiallyChecked
            if self._confirmed_value is None
            else Qt.CheckState.Checked if self._confirmed_value else Qt.CheckState.Unchecked
        )
        del blocker
        self.status.setText("")
        self.toggle.setToolTip(
            tr("Состояние ещё не получено от RX; штрих означает неизвестное значение.")
            if self._confirmed_value is None
            else tr("Состояние получено из последнего статуса RX.")
        )

    def set_enabled(self, enabled: bool) -> None:
        self.setEnabled(enabled)
        if not enabled:
            self.cancel_pending()
        elif self._confirmed_value is None and self._pending_value is None:
            self.status.setText("")
            self.toggle.setToolTip(tr("Состояние ещё не получено от RX; штрих означает неизвестное значение."))


class ChoiceRow(QWidget):
    """Combo row with pending-state protection against stale read-back."""

    def __init__(self, title: str, subtitle: str, items: list[tuple[str, str]], parent=None, *, compact: bool = False) -> None:
        super().__init__(parent)
        row = QHBoxLayout(self)
        row.setContentsMargins(0, 5, 0, 5)
        copy = QVBoxLayout()
        copy.setSpacing(2)
        self.title = QLabel(title)
        self.title.setStyleSheet("font-weight: 600;")
        self.subtitle = QLabel(subtitle)
        self.subtitle.setObjectName("Muted")
        self.subtitle.setWordWrap(True)
        copy.addWidget(self.title)
        if subtitle:
            copy.addWidget(self.subtitle)
        row.addLayout(copy, 1)
        self.status = QLabel("")
        self.status.setObjectName("ControlStatus")
        row.addWidget(self.status)
        self.combo = QComboBox()
        self.combo.setMinimumWidth(112 if compact else 170)
        if compact:
            self.combo.setMaximumWidth(142)
        self.combo.addItem("—", "__unknown__")
        self.combo.setToolTip(tr("Текущее значение ещё не получено от RX."))
        for label, value in items:
            self.combo.addItem(label, value)
        model = self.combo.model()
        if hasattr(model, "item") and model.item(0) is not None:
            model.item(0).setEnabled(False)
        self.combo.setCurrentIndex(0)
        row.addWidget(self.combo)
        self._confirmed_value: object | None = None
        self._pending_value: object | None = None
        self._pending_timer = QTimer(self)
        self._pending_timer.setSingleShot(True)
        self._pending_timer.setInterval(6_000)
        self._pending_timer.timeout.connect(self._pending_expired)
        self._clear_status_timer = QTimer(self)
        self._clear_status_timer.setSingleShot(True)
        self._clear_status_timer.setInterval(1800)
        self._clear_status_timer.timeout.connect(lambda: self.status.setText(""))
        self.combo.currentIndexChanged.connect(self._mark_pending)

    def _mark_pending(self, _index: int) -> None:
        self._pending_value = self.combo.currentData()
        self.status.setText(tr("Отправка…"))
        self.combo.setToolTip(tr("Команда отправлена; ожидается подтверждение от RX."))
        self._clear_status_timer.stop()
        self._pending_timer.start()

    def _pending_expired(self) -> None:
        if self._pending_value is None:
            return
        self._pending_value = None
        blocker = QSignalBlocker(self.combo)
        index = 0 if self._confirmed_value is None else self.combo.findData(self._confirmed_value)
        if index >= 0:
            self.combo.setCurrentIndex(index)
        del blocker
        self.combo.setToolTip(
            tr("Текущее значение ещё не получено от RX.")
            if self._confirmed_value is None
            else tr("Текущее значение получено из последнего статуса RX.")
        )
        self.status.setText(tr("Нет подтверждения"))
        self._clear_status_timer.start()

    def set_value(self, value: object) -> None:
        if value is None:
            if self._pending_value is None and self._confirmed_value is None:
                blocker = QSignalBlocker(self.combo)
                self.combo.setCurrentIndex(0)
                del blocker
                self.status.setText("")
                self.combo.setToolTip(tr("Текущее значение ещё не получено от RX."))
            return
        if self._pending_value is not None:
            if value != self._pending_value:
                return
            self._pending_timer.stop()
            self._pending_value = None
        self.status.setText("")
        self._clear_status_timer.stop()
        self._confirmed_value = value
        self.combo.setToolTip(tr("Текущее значение получено из последнего статуса RX."))
        blocker = QSignalBlocker(self.combo)
        index = self.combo.findData(value)
        if index >= 0:
            self.combo.setCurrentIndex(index)
        del blocker

    def set_enabled(self, enabled: bool) -> None:
        self.setEnabled(enabled)
        if not enabled:
            self._pending_timer.stop()
            self._pending_value = None
            self.status.setText("")
            self.combo.setToolTip(
                tr("Текущее значение ещё не получено от RX.")
                if self._confirmed_value is None
                else tr("Текущее значение получено из последнего статуса RX.")
            )
        elif self._confirmed_value is None and self._pending_value is None:
            self.status.setText("")
            self.combo.setToolTip(tr("Текущее значение ещё не получено от RX."))


class BatterySegments(QWidget):
    """Compact phone-style battery glyph for the Mini 2S ordinal gauge.

    Fill is a visual ordinal tier only. The firmware reports codes 1..7, not a
    calibrated percentage, so this control intentionally has no percent text.
    """

    # Mini 2S reports a seven-step battery code, not a measured percentage.
    # These visual fill ratios are representative points for the seven bands.
    _FILL_BY_CODE = {1: 1.00, 2: 0.85, 3: 0.70, 4: 0.55, 5: 0.35, 6: 0.15, 7: 0.05}

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._level: int | None = None
        self._charging = False
        self._state = "unknown"
        self.setFixedSize(52, 24)
        self.setToolTip(tr("Крупный индикатор батареи Mini 2S; процент приблизительный, исходный статус имеет 7 уровней."))
        self.setAccessibleName(tr("Индикатор батареи"))

    def set_state(self, level: int | None, charging: bool, state: str) -> None:
        self._level = level
        self._charging = charging
        self._state = state if level is not None else "unknown"
        self.update()

    def paintEvent(self, event) -> None:  # noqa: N802 - Qt override
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)

        colors = {
            "good": QColor("#A9EF43"),
            "medium": QColor("#F2C14E"),
            "low": QColor("#F08A45"),
            "critical": QColor("#F05D6C"),
            "unknown": QColor("#647589"),
        }
        fill_color = colors.get(self._state, colors["unknown"])
        outline = QColor("#8A9AAA") if self._level is None else QColor("#718A9B")

        # Familiar handset battery profile: rounded cell and a small terminal.
        body = QRectF(1.0, 2.0, 43.0, 19.0)
        painter.setPen(QPen(outline, 1.25))
        painter.setBrush(QColor("#172330"))
        painter.drawRoundedRect(body, 3.0, 3.0)
        terminal = QRectF(body.right() + 1.2, body.center().y() - 3.8, 4.0, 7.6)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(outline)
        painter.drawRoundedRect(terminal, 1.1, 1.1)

        ratio = self._FILL_BY_CODE.get(self._level, 0.0)
        inner = body.adjusted(2.0, 2.0, -2.0, -2.0)
        fill_width = max(0.0, inner.width() * ratio)
        if fill_width > 0.25:
            fill = QRectF(inner.left(), inner.top(), fill_width, inner.height())
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(fill_color)
            painter.drawRoundedRect(fill, 1.8, 1.8)

        if self._charging and self._level is not None:
            bolt = QPainterPath()
            cx = body.center().x()
            cy = body.center().y()
            bolt.moveTo(cx + 2.0, cy - 7.0)
            bolt.lineTo(cx - 2.8, cy + 0.5)
            bolt.lineTo(cx + 0.2, cy + 0.5)
            bolt.lineTo(cx - 1.5, cy + 7.0)
            bolt.lineTo(cx + 3.5, cy - 1.2)
            bolt.lineTo(cx + 0.7, cy - 1.2)
            bolt.closeSubpath()
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor("#163020"))
            painter.drawPath(bolt)
        painter.end()


class BatteryBar(QWidget):
    """Large phone-style battery indicator with a clearly approximate percentage.

    Firmware provides only an ordinal code from 1 to 7. The displayed value is
    an illustrative estimate for quick reading, not a calibrated measurement;
    the tooltip states that limitation and the raw code remains available.
    """

    _PERCENT_BY_CODE = {1: 100, 2: 85, 3: 70, 4: 55, 5: 35, 6: 15, 7: 5}

    _GAUGE = {
        1: ("Полный заряд", 5, "good"),
        2: ("Высокий", 4, "good"),
        3: ("Хороший", 3, "good"),
        4: ("Средний", 2, "good"),
        5: ("Низкий", 1, "medium"),
        6: ("Очень низкий", 1, "low"),
        7: ("Критический", 0, "critical"),
    }

    def __init__(self, title: str, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("BatteryBar")
        root = QHBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(9)

        self.title_label = QLabel(title)
        self.title_label.setObjectName("Muted")
        self.title_label.setVisible(bool(title))
        self.title_label.setStyleSheet("font-size: 8pt; font-weight: 600;")
        root.addWidget(self.title_label)

        self.gauge = BatterySegments()
        root.addWidget(self.gauge, 0, Qt.AlignmentFlag.AlignVCenter)

        self.value_label = QLabel("—")
        self.value_label.setObjectName("BatteryValue")
        self.value_label.setStyleSheet("font-size: 11pt; font-weight: 750; letter-spacing: 0.2px;")
        self.value_label.setMinimumWidth(1)
        root.addWidget(self.value_label)
        root.addStretch(1)

        # Retained as a compatibility/accessibility label, but not shown as a
        # separate line; charging is rendered as a bolt inside the battery.
        self.status_label = QLabel("")
        self.status_label.setObjectName("Muted")
        self.status_label.setVisible(False)
        self._level: int | None = None
        self._charging = False
        self._render()

    @property
    def level(self) -> int | None:
        """Raw device gauge code 1..7 (not a percent)."""
        return self._level

    @property
    def charging(self) -> bool:
        return self._charging

    @property
    def fill_level(self) -> int:
        """Number of original ordinal tiers (0..5), retained for compatibility."""
        if self._level is None:
            return 0
        return self._GAUGE[self._level][1]

    @property
    def percentage(self) -> int | None:
        """Representative percentage for the 7-step code, not a measured value."""
        return self._PERCENT_BY_CODE.get(self._level) if self._level is not None else None

    def set_battery(self, level: object, charging: object = False) -> None:
        parsed: int | None = None
        if level is not None and not isinstance(level, bool):
            try:
                numeric = float(level)
                integer = int(numeric)
                if numeric == integer and integer in self._GAUGE:
                    parsed = integer
            except (TypeError, ValueError, OverflowError):
                pass
        self._level = parsed
        self._charging = bool(charging) if parsed is not None else False
        self._render()

    def _render(self) -> None:
        if self._level is None:
            self.value_label.setText("—")
            self.gauge.set_state(None, False, "unknown")
            self.setToolTip(tr("Уровень заряда неизвестен"))
            self.gauge.setToolTip(tr("Уровень заряда не считан"))
            self.setAccessibleDescription(tr("Уровень заряда не считан"))
            return

        label, _tiers, state = self._GAUGE[self._level]
        percent = self._PERCENT_BY_CODE[self._level]
        # Full is an explicit device state; all lower values are approximate
        # representative points within a 7-step telemetry band.
        self.value_label.setText(f"{percent}%" if self._level == 1 else f"≈{percent}%")
        self.gauge.set_state(self._level, self._charging, state)
        charge_hint = tr(", идёт зарядка") if self._charging else ""
        tooltip = tr("Оценка заряда: {percent}% по 7-уровневому коду Mini 2S (не точное измерение). Код: {level} из 7{charging}").format(
            percent=percent, level=self._level, charging=charge_hint
        )
        self.setToolTip(tooltip)
        self.gauge.setToolTip(tooltip)
        self.setAccessibleDescription(tooltip)


class ToxicLevelMeter(QWidget):
    """Acid-glass style meter for the real 0..100 input-level telemetry."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._value: float | None = None
        self.setMinimumHeight(31)
        self.setMaximumHeight(36)
        self.setSizePolicy(self.sizePolicy().horizontalPolicy(), self.sizePolicy().verticalPolicy())
        self.setToolTip(tr("Входной уровень по телеметрии Mini 2S, 0–100%."))

    @property
    def value(self) -> float | None:
        return self._value

    def set_value(self, value: float | None) -> None:
        if value is not None and not 0 <= value <= 100:
            value = None
        self._value = value
        self.update()

    def paintEvent(self, event) -> None:  # noqa: N802 - Qt override
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        value = self._value
        label_width = 56
        track = self.rect().adjusted(1, 5, -label_width, -5)
        painter.setPen(QPen(QColor("#34495B"), 1))
        painter.setBrush(QColor("#121D28"))
        painter.drawRoundedRect(track, track.height() / 2, track.height() / 2)
        if value is not None and track.width() > 5:
            fill = track.adjusted(2, 2, -2, -2)
            fill.setWidth(max(0, int(fill.width() * value / 100.0)))
            if fill.width() > 0:
                liquid = QLinearGradient(fill.topLeft(), fill.topRight())
                liquid.setColorAt(0.0, QColor("#9BFF35"))
                liquid.setColorAt(0.45, QColor("#C8FF26"))
                liquid.setColorAt(1.0, QColor("#43E7A0"))
                painter.setPen(Qt.PenStyle.NoPen)
                painter.setBrush(liquid)
                painter.drawRoundedRect(fill, fill.height() / 2, fill.height() / 2)
                # Small fixed bubbles add a liquid/glass character without
                # animation or invented measurement data.
                bubble_color = QColor("#F1FFD0")
                painter.setBrush(bubble_color)
                for fraction, radius in ((0.18, 1.2), (0.53, 1.6), (0.81, 1.0)):
                    bx = fill.left() + fill.width() * fraction
                    by = fill.center().y() + (1.5 if fraction < 0.5 else -1.5)
                    if bx < fill.right() - 2:
                        painter.drawEllipse(int(bx), int(by), int(radius * 2), int(radius * 2))

        label_font = QFont(self.font())
        label_font.setPointSize(10)
        label_font.setWeight(QFont.Weight.Bold)
        painter.setFont(label_font)
        painter.setPen(QColor("#B9F36A" if value is not None else "#77899C"))
        value_text = f"{int(round(value))}%" if value is not None else "—%"
        painter.drawText(
            self.width() - label_width + 4,
            0,
            label_width - 5,
            self.height(),
            Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter,
            value_text,
        )
        painter.end()


class SliderRow(QWidget):
    """Gain control with an explicit Apply action and device read-back."""

    valueCommitted = Signal(int)

    def __init__(self, title: str, subtitle: str, minimum: int, maximum: int, suffix: str = "", parent=None, *, compact: bool = False) -> None:
        super().__init__(parent)
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 4 if compact else 7, 0, 5 if compact else 9)
        root.setSpacing(4 if compact else 7)

        head = QHBoxLayout()
        labels = QVBoxLayout()
        labels.setSpacing(2)
        self.title = QLabel(title)
        self.title.setStyleSheet("font-weight: 650;")
        self.subtitle = QLabel(subtitle)
        self.subtitle.setObjectName("Muted")
        self.subtitle.setWordWrap(True)
        if compact:
            self.subtitle.setMaximumHeight(18)
        labels.addWidget(self.title)
        if subtitle:
            labels.addWidget(self.subtitle)
        head.addLayout(labels, 1)

        # The spin box already displays the current/staged dB value. A second
        # status string (e.g. "0 dB · current value / waiting for status") only
        # duplicates the control and wastes vertical space in the compact TX card.
        root.addLayout(head)

        control_row = QHBoxLayout()
        control_row.setSpacing(5 if compact else 8)
        self.slider = QSlider(Qt.Orientation.Horizontal)
        self.slider.setRange(minimum, maximum)
        self.slider.setSingleStep(1)
        self.slider.setPageStep(1)
        self.slider.setMinimumWidth(54 if compact else 112)
        control_row.addWidget(self.slider, 1)

        self.value_spin = QSpinBox()
        self.value_spin.setRange(minimum, maximum)
        self.value_spin.setSingleStep(1)
        self.value_spin.setKeyboardTracking(False)
        self.value_spin.setSuffix(suffix)
        self.value_spin.setFixedWidth(66 if compact else 82)
        self.value_spin.setToolTip("Выбери точное значение усиления")
        control_row.addWidget(self.value_spin)

        self.apply_button = QPushButton("✓")
        self.apply_button.setObjectName("Primary")
        self.apply_button.setFixedSize(34 if compact else 38, 32)
        self.apply_button.setStyleSheet("font-size: 15pt; font-weight: 800; padding: 1px;")
        self.apply_button.setToolTip(tr("Отправить выбранное усиление передатчику"))
        self.apply_button.setAccessibleName(tr("Применить"))
        self.apply_button.setAccessibleDescription(tr("Отправить выбранное усиление передатчику"))
        self.apply_button.setEnabled(False)
        self.apply_button.clicked.connect(self._commit_current)
        control_row.addWidget(self.apply_button)
        root.addLayout(control_row)
        self._confirmed_value: int | None = None
        self._pending_value: int | None = None
        self._draft_dirty = False
        self._pending_timer = QTimer(self)
        self._pending_timer.setSingleShot(True)
        self._pending_timer.setInterval(6_000)
        self._pending_timer.timeout.connect(self._pending_expired)

        self.slider.valueChanged.connect(self._on_value_changed)
        self.value_spin.valueChanged.connect(self._on_spin_value_changed)

    def _sync_spin(self, value: int) -> None:
        blocker = QSignalBlocker(self.value_spin)
        self.value_spin.setValue(value)
        del blocker

    def _sync_slider(self, value: int) -> None:
        blocker = QSignalBlocker(self.slider)
        self.slider.setValue(value)
        del blocker

    def _on_value_changed(self, value: int) -> None:
        self._draft_dirty = self._confirmed_value is None or value != self._confirmed_value
        self._sync_spin(value)
        self.apply_button.setEnabled(self._draft_dirty and self._pending_value is None)

    def _on_spin_value_changed(self, value: int) -> None:
        self._sync_slider(value)
        self._on_value_changed(value)

    def _commit_current(self) -> None:
        value = self.slider.value()
        if self._pending_value is not None:
            return
        if self._confirmed_value == value:
            self._draft_dirty = False
            self.apply_button.setEnabled(False)
            return
        self._pending_value = value
        self._draft_dirty = False
        self._pending_timer.start()
        self.apply_button.setEnabled(False)
        self.valueCommitted.emit(value)

    def _pending_expired(self) -> None:
        if self._pending_value is None:
            return
        self._pending_value = None
        if self._confirmed_value is not None:
            self._sync_slider(self._confirmed_value)
            self._draft_dirty = False
        else:
            self._draft_dirty = True
        self.apply_button.setEnabled(self._draft_dirty)

    def cancel_pending(self) -> None:
        self._pending_timer.stop()
        self._pending_value = None
        self._draft_dirty = False
        if self._confirmed_value is not None:
            self._sync_slider(self._confirmed_value)
        self.apply_button.setEnabled(False)

    def set_value(self, value: object) -> None:
        if value is None:
            if self._pending_value is None and self._confirmed_value is None and not self._draft_dirty:
                self.apply_button.setEnabled(False)
            return
        try:
            parsed = int(value)
        except (TypeError, ValueError):
            return
        if not -12 <= parsed <= 12:
            return
        if self._pending_value is not None:
            if parsed != self._pending_value:
                return
            self._pending_timer.stop()
            self._pending_value = None
            self._confirmed_value = parsed
            self._draft_dirty = False
            self._sync_slider(parsed)
            self.apply_button.setEnabled(False)
            return
        self._confirmed_value = parsed
        if self._draft_dirty:
            # Keep the user's uncommitted draft while status polling continues.
            return
        self._sync_slider(parsed)
        self.apply_button.setEnabled(False)

    def set_enabled(self, enabled: bool) -> None:
        self.setEnabled(enabled)
        if not enabled:
            self.cancel_pending()
        elif self._confirmed_value is None and self._pending_value is None:
            self.apply_button.setEnabled(False)
