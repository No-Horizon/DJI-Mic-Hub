"""Main PySide6 window and application/service wiring."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path
import os
from typing import Any

from PySide6.QtCore import Qt, QTimer, QUrl
from PySide6.QtGui import QColor, QCloseEvent, QDesktopServices, QFont, QIcon, QPalette, QPixmap, QKeySequence, QShortcut
from PySide6.QtWidgets import (
    QApplication,
    QComboBox,
    QFrame,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QStackedWidget,
    QMenu,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from .. import APP_GITHUB_URL, APP_NAME, APP_PUBLISHER, APP_VERSION_DISPLAY, APP_YOUTUBE_URL
from ..resources import asset_path
from ..platform_paths import application_log_path
from ..i18n import get_language, load_saved_language, save_language, tr, translate_widget_tree
from ..protocol.mini2s import empty_state
from ..transport.service import DeviceService
from .pages import (
    ConfigurationPage,
    OverviewPage,
    RecordingPage,
)
from .theme import DARK_QSS, LIGHT_QSS
from .widgets import DownwardComboBox


class MainWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        load_saved_language()
        self._ui_language = get_language()
        self._connection_message = "Поиск приёмника…"
        self._preferred_device_after_rebuild: str | None = None
        self.setWindowTitle(f"{APP_NAME} {APP_VERSION_DISPLAY}")
        self.setWindowIcon(QIcon(str(asset_path("dji_mic_hub.png"))))
        self.setMinimumSize(1120, 760)
        self.resize(1440, 940)
        self._dark_theme = True
        self._last_state: dict[str, Any] = empty_state()
        self._connected = False
        self._log_path = application_log_path(APP_NAME)
        # Preserve log history from the previous Windows product name on first launch.
        if os.name == "nt":
            local_app_data = Path(
                os.environ.get("LOCALAPPDATA", str(Path.home() / "AppData" / "Local"))
            )
            legacy_log = local_app_data / "DJI Mic Control" / "logs" / "app.log"
            if not self._log_path.exists() and legacy_log.is_file():
                try:
                    self._log_path.parent.mkdir(parents=True, exist_ok=True)
                    import shutil
                    shutil.copy2(legacy_log, self._log_path)
                except OSError:
                    pass
        self._disconnect_clear_timer = QTimer(self)
        self._disconnect_clear_timer.setSingleShot(True)
        self._disconnect_clear_timer.setInterval(30_000)
        self._disconnect_clear_timer.timeout.connect(self._clear_stale_state)
        self._pending_ui_state: dict[str, Any] | None = None
        self._state_refresh_timer = QTimer(self)
        self._state_refresh_timer.setSingleShot(True)
        self._state_refresh_timer.setInterval(100)
        self._state_refresh_timer.timeout.connect(self._render_pending_state)
        self._service = DeviceService(self)
        self._pages: list[QWidget] = []
        self._build_ui()
        self._escape_shortcut = QShortcut(QKeySequence(Qt.Key.Key_Escape), self)
        self._escape_shortcut.setContext(Qt.ShortcutContext.WindowShortcut)
        self._escape_shortcut.activated.connect(self._go_back)
        self._connect_signals()
        self._apply_theme()
        self._update_state(self._last_state)
        self._apply_ui_language()
        self._service.start()
        self._log(tr("Файл журнала: {path}").format(path=self._log_path))
        self.statusBar().showMessage(tr("Запущен поиск DJI Mic Mini 2S"))

    def _build_ui(self) -> None:
        root = QWidget()
        root.setObjectName("Root")
        self.setCentralWidget(root)
        outer = QVBoxLayout(root)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)

        main_area = QWidget()
        main_layout = QVBoxLayout(main_area)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        self.header = QFrame()
        self.header.setObjectName("Header")
        header_layout = QHBoxLayout(self.header)
        header_layout.setContentsMargins(20, 10, 20, 10)
        header_layout.setSpacing(9)

        # Brand area is compact; there is no vertical navigation sidebar.
        brand_mark = QLabel()
        brand_mark.setObjectName("BrandMark")
        brand_mark.setAlignment(Qt.AlignmentFlag.AlignCenter)
        brand_mark.setFixedSize(36, 36)
        brand_mark.setPixmap(QPixmap(str(asset_path("dji_mic_hub.png"))).scaled(
            36, 36, Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.SmoothTransformation,
        ))
        header_layout.addWidget(brand_mark)
        brand_copy = QVBoxLayout()
        brand_copy.setSpacing(0)
        self.brand = QLabel(APP_NAME.upper())
        self.brand.setObjectName("Brand")
        self.brand_version = QLabel(APP_VERSION_DISPLAY)
        self.brand_version.setObjectName("VersionTag")
        brand_copy.addWidget(self.brand)
        brand_copy.addWidget(self.brand_version)
        header_layout.addLayout(brand_copy)

        self.back_button = QPushButton("←  Назад")
        self.back_button.setObjectName("BackAction")
        self.back_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.back_button.clicked.connect(self._go_back)
        self.back_button.hide()
        header_layout.addWidget(self.back_button)

        header_layout.addSpacing(8)
        self.recording_button = QPushButton("●  Внутренняя запись")
        self.recording_button.setObjectName("RecordAction")
        self.recording_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.recording_button.setToolTip(tr("Открыть управление внутренней записью и памятью передатчиков"))
        self.recording_button.clicked.connect(lambda: self._select_page(1))
        header_layout.addWidget(self.recording_button)
        self.config_button = QPushButton("⚙  Конфигурация и журнал")
        self.config_button.setObjectName("ConfigAction")
        self.config_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.config_button.clicked.connect(lambda: self._select_page(2))
        header_layout.addWidget(self.config_button)

        header_layout.addStretch(1)
        self.connection_dot = QLabel("●")
        self.connection_dot.setObjectName("OfflineDot")
        self.connection_text = QLabel("Поиск RX…")
        self.connection_text.setObjectName("ConnectionBadgeOffline")
        self.connection_text.setMaximumWidth(156)
        self.connection_text.setToolTip(tr(self._connection_message))
        header_layout.addWidget(self.connection_dot)
        header_layout.addWidget(self.connection_text)

        self.device_combo = QComboBox()
        self.device_combo.setMinimumWidth(150)
        self.device_combo.addItem("Автоматический выбор", "")
        self.device_combo.setToolTip("Если подключено несколько совместимых USB-устройств, выберите нужное и переподключитесь.")
        header_layout.addWidget(self.device_combo)
        self.reconnect_button = QPushButton("↻")
        self.reconnect_button.setObjectName("HeaderIconAction")
        self.reconnect_button.setFixedWidth(40)
        self.reconnect_button.setToolTip(tr("Переподключить"))
        self.reconnect_button.clicked.connect(self._reconnect)
        header_layout.addWidget(self.reconnect_button)

        self.language_combo = DownwardComboBox()
        self.language_combo.setObjectName("LanguageSelector")
        self.language_combo.addItem("Русский", "ru")
        self.language_combo.addItem("English", "en")
        self.language_combo.setMaxVisibleItems(2)
        self.language_combo.setToolTip(tr("Язык интерфейса"))
        self.language_combo.setCurrentIndex(0 if get_language() == "ru" else 1)
        self.language_combo.currentIndexChanged.connect(self._language_changed)
        header_layout.addWidget(self.language_combo)
        self.theme_button = QPushButton("☼")
        self.theme_button.setObjectName("HeaderIconAction")
        self.theme_button.setFixedWidth(40)
        self.theme_button.setToolTip("Переключить светлую / тёмную тему")
        self.theme_button.clicked.connect(self._toggle_theme)
        header_layout.addWidget(self.theme_button)

        author_separator = QFrame()
        author_separator.setObjectName("HeaderSeparator")
        author_separator.setFixedSize(1, 24)
        header_layout.addWidget(author_separator)
        self.author_menu = QMenu(self)
        self.author_menu.setObjectName("AuthorMenu")
        github_action = self.author_menu.addAction("GitHub ↗")
        github_action.triggered.connect(lambda checked=False: QDesktopServices.openUrl(QUrl(APP_GITHUB_URL)))
        youtube_action = self.author_menu.addAction("YouTube ↗")
        youtube_action.triggered.connect(lambda checked=False: QDesktopServices.openUrl(QUrl(APP_YOUTUBE_URL)))
        self.author_button = QToolButton()
        self.author_button.setObjectName("AuthorButton")
        self.author_button.setText(f"©{APP_PUBLISHER}")
        self.author_button.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextOnly)
        self.author_button.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
        self.author_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.author_button.setToolTip("Автор проекта и ссылки")
        self.author_button.setMenu(self.author_menu)
        header_layout.addWidget(self.author_button)

        self.stack = QStackedWidget()
        self._pages = [OverviewPage(), RecordingPage(), ConfigurationPage()]
        for page in self._pages:
            self.stack.addWidget(page)

        main_layout.addWidget(self.header)
        main_layout.addWidget(self.stack, 1)
        outer.addWidget(main_area, 1)
        self._select_page(0)

    def _connect_signals(self) -> None:
        # Long-lived service signals are connected once. Page-specific signals
        # are reconnected after a language-driven UI rebuild.
        self._service.connection_changed.connect(self._connection_changed)
        self._service.status_changed.connect(self._update_state)
        self._service.log_received.connect(self._log)
        self._service.devices_changed.connect(self._devices_changed)
        self._service.format_sent.connect(self._format_sent)
        self._connect_page_signals()

    def _connect_page_signals(self) -> None:
        overview = self._pages[0]
        recording = self._pages[1]
        config = self._pages[2]
        assert isinstance(overview, OverviewPage)
        assert isinstance(recording, RecordingPage)
        assert isinstance(config, ConfigurationPage)

        overview.setting_requested.connect(self._send_setting)
        overview.voice_tone_requested.connect(self._send_voice_tone)
        overview.noise_mode_requested.connect(self._send_noise_mode)
        recording.setting_requested.connect(self._send_setting)
        recording.format_requested.connect(self._format_tx)
        config.apply_requested.connect(self._apply_config)

    def _select_page(self, index: int) -> None:
        index = max(0, min(index, len(self._pages) - 1))
        self.stack.setCurrentIndex(index)
        is_home = index == 0
        self.recording_button.setVisible(is_home)
        self.config_button.setVisible(is_home)
        self.back_button.setVisible(not is_home)
        setter = getattr(self._pages[index], "set_state", None)
        if callable(setter):
            setter(self._last_state)
        self._apply_ui_language()

    def _go_back(self) -> None:
        if self.stack.currentIndex() != 0:
            self._select_page(0)

    def _apply_theme(self) -> None:
        """Apply both QSS and a complete Qt palette so native viewports never stay white."""
        app = QApplication.instance()
        palette = QPalette()
        if self._dark_theme:
            colors = {
                QPalette.ColorRole.Window: "#10151D",
                QPalette.ColorRole.WindowText: "#E8EEF6",
                QPalette.ColorRole.Base: "#101923",
                QPalette.ColorRole.AlternateBase: "#182230",
                QPalette.ColorRole.ToolTipBase: "#243348",
                QPalette.ColorRole.ToolTipText: "#F2F7FC",
                QPalette.ColorRole.Text: "#E8EEF6",
                QPalette.ColorRole.Button: "#223247",
                QPalette.ColorRole.ButtonText: "#E8EEF6",
                QPalette.ColorRole.BrightText: "#FF7B83",
                QPalette.ColorRole.Highlight: "#287EA9",
                QPalette.ColorRole.HighlightedText: "#FFFFFF",
                QPalette.ColorRole.PlaceholderText: "#71859C",
                QPalette.ColorRole.Mid: "#34465B",
                QPalette.ColorRole.Dark: "#0C1118",
                QPalette.ColorRole.Light: "#3A4C60",
            }
        else:
            colors = {
                QPalette.ColorRole.Window: "#F2F5F8",
                QPalette.ColorRole.WindowText: "#1C2A3A",
                QPalette.ColorRole.Base: "#FFFFFF",
                QPalette.ColorRole.AlternateBase: "#F5F8FA",
                QPalette.ColorRole.ToolTipBase: "#FFFFFF",
                QPalette.ColorRole.ToolTipText: "#20364A",
                QPalette.ColorRole.Text: "#1C2A3A",
                QPalette.ColorRole.Button: "#EAF0F5",
                QPalette.ColorRole.ButtonText: "#20364A",
                QPalette.ColorRole.BrightText: "#C43D49",
                QPalette.ColorRole.Highlight: "#167BAA",
                QPalette.ColorRole.HighlightedText: "#FFFFFF",
                QPalette.ColorRole.PlaceholderText: "#77899B",
                QPalette.ColorRole.Mid: "#D3DEE8",
                QPalette.ColorRole.Dark: "#C4D1DD",
                QPalette.ColorRole.Light: "#FFFFFF",
            }
        for role, value in colors.items():
            palette.setColor(role, QColor(value))
        if app is not None:
            app.setPalette(palette)
        self.setPalette(palette)
        self.setAutoFillBackground(True)
        if self.centralWidget() is not None:
            self.centralWidget().setPalette(palette)
            self.centralWidget().setAutoFillBackground(True)
        self.setStyleSheet(DARK_QSS if self._dark_theme else LIGHT_QSS)
        self.theme_button.setText("☼" if self._dark_theme else "☾")

    def _toggle_theme(self) -> None:
        self._dark_theme = not self._dark_theme
        self._apply_theme()

    def _reconnect(self) -> None:
        preferred = self.device_combo.currentData() or None
        self._service.reconnect(preferred)
        self.statusBar().showMessage(tr("Запрошено безопасное переподключение USB…"), 5000)

    def _devices_changed(self, devices: list[dict[str, Any]]) -> None:
        current = self.device_combo.currentData()
        preferred = self._preferred_device_after_rebuild
        self.device_combo.blockSignals(True)
        self.device_combo.clear()
        self.device_combo.addItem(tr("Автоматический выбор"), "")
        for device in devices:
            self.device_combo.addItem(device.get("label", device["id"]), device["id"])

        # A language rebuild may happen before the USB worker has repopulated
        # the combo. Restore the selected receiver on the first scan that sees it.
        target = preferred or current
        index = self.device_combo.findData(target)
        if index >= 0:
            self.device_combo.setCurrentIndex(index)
            if preferred and target == preferred:
                self._preferred_device_after_rebuild = None
        self.device_combo.blockSignals(False)

    def _connection_changed(self, connected: bool, message: str) -> None:
        self._connected = connected
        self._connection_message = message
        self.connection_text.setText(tr("RX подключён") if connected else tr("Поиск RX…"))
        self.connection_text.setToolTip(tr(message))
        self.connection_text.setObjectName("ConnectionBadge" if connected else "ConnectionBadgeOffline")
        self.connection_text.style().unpolish(self.connection_text)
        self.connection_text.style().polish(self.connection_text)
        if connected:
            self._disconnect_clear_timer.stop()
        else:
            # Audio-mode changes and receiver-side options can briefly restart
            # the USB composite device. Keep the last confirmed state visible
            # during the reconnect grace period instead of instantly blanking
            # every TX card and making the device look as if it disappeared.
            # Repeated "not found" scans must not restart this timer forever.
            if not self._disconnect_clear_timer.isActive():
                self._disconnect_clear_timer.start()
        self.connection_dot.setObjectName("OnlineDot" if connected else "OfflineDot")
        self.connection_dot.style().unpolish(self.connection_dot)
        self.connection_dot.style().polish(self.connection_dot)
        self.reconnect_button.setEnabled(True)

    def _clear_stale_state(self) -> None:
        if self._connected:
            return
        self._update_state(empty_state())

    def _update_state(self, state: dict[str, Any]) -> None:
        # USB snapshots can arrive more often than a human can perceive.
        # Keep the latest one and coalesce UI work to at most 10 refreshes/sec.
        self._last_state = state
        self._pending_ui_state = state
        if not self._state_refresh_timer.isActive():
            self._state_refresh_timer.start()

    def _render_pending_state(self) -> None:
        state = self._pending_ui_state or self._last_state
        self._pending_ui_state = None
        page = self.stack.currentWidget()
        setter = getattr(page, "set_state", None)
        if callable(setter):
            setter(state)
        self._apply_ui_language()

    def _language_changed(self, index: int) -> None:
        selected = self.language_combo.itemData(index)
        if selected not in ("ru", "en") or selected == get_language():
            return

        self._ui_language = save_language(str(selected))
        current_page = self.stack.currentIndex()
        preferred_device = self.device_combo.currentData()
        config = self._pages[2]
        recording_page = self._pages[1]
        assert isinstance(config, ConfigurationPage)
        editor_text = config.editor.toPlainText()
        log_text = config.log_view.toPlainText()
        selected_tx = getattr(recording_page, "selected_tx", 0)
        self._preferred_device_after_rebuild = preferred_device

        self._state_refresh_timer.stop()
        self._pending_ui_state = None
        old_central = self.takeCentralWidget()
        self._pages = []
        if old_central is not None:
            old_central.deleteLater()

        self._build_ui()
        self._connect_page_signals()
        config = self._pages[2]
        assert isinstance(config, ConfigurationPage)
        config.editor.setPlainText(editor_text)
        config.log_view.setPlainText(log_text)
        recording_page = self._pages[1]
        recording_page.selected_tx = selected_tx

        self.connection_text.setText(tr(self._connection_message))
        self._connection_changed(self._connected, self._connection_message)
        self._apply_theme()
        self._select_page(current_page)
        self._update_state(self._last_state)
        self.statusBar().showMessage(tr("Язык интерфейса изменён"), 3000)

    def _apply_ui_language(self) -> None:
        root = self.centralWidget()
        if root is not None:
            translate_widget_tree(root)
        for action in self.author_menu.actions():
            raw = action.property("_dji_source_text")
            if raw is None or action.text() != action.property("_dji_last_text"):
                raw = action.text()
                action.setProperty("_dji_source_text", raw)
            translated = tr(str(raw))
            action.setText(translated)
            action.setProperty("_dji_last_text", translated)

    def _send_setting(self, node: str, key: str, value: object) -> None:
        if key == "__audio_mode__":
            self._service.send_audio_mode(str(value))
            return
        if node == "rx" and key == "plugFreeExternalSpeaker":
            answer = QMessageBox.question(
                self,
                "Plug-Free External Speaker",
                tr("Изменение этой настройки может перезапустить приёмник и на короткое время прервать USB-соединение. Продолжить?"),
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No,
            )
            if answer != QMessageBox.StandardButton.Yes:
                self._cancel_pending_control(node, key)
                self._update_state(self._last_state)
                return
        self._service.send(node, key, value)

    def _cancel_pending_control(self, node: str, key: str) -> None:
        overview = self._pages[0]
        if isinstance(overview, OverviewPage):
            if node == "rx" and key in overview.rx_toggles:
                overview.rx_toggles[key].cancel_pending()
            elif node == "tx" and key in overview.shared_toggles:
                overview.shared_toggles[key].cancel_pending()
            elif node == "tx" and key == "vibration":
                overview.vibration_button.cancel_pending()
            elif node.startswith("tx") and node[2:].isdigit():
                index = int(node[2:]) - 1
                if 0 <= index < len(overview.tx_cards) and key == "transmitterGain":
                    overview.tx_cards[index].gain.cancel_pending()
        self._update_state(self._last_state)

    def _send_voice_tone(self, tx_index: int, tone: str) -> None:
        self._service.send_voice_tone(tx_index, tone)

    def _send_noise_mode(self, mode: str) -> None:
        self._service.send_noise_mode(mode)

    def _format_sent(self, tx_index: int) -> None:
        recording = self._pages[1]
        if isinstance(recording, RecordingPage):
            recording.on_format_sent(tx_index)

    def _format_tx(self, tx_index: int) -> None:
        tx_name = f"TX{tx_index + 1}"
        answer = QMessageBox.warning(
            self,
            tr("Форматирование внутренней памяти"),
            tr("ВНИМАНИЕ: будут безвозвратно удалены все записи во внутренней памяти {tx_name}.\n\nПродолжить?").format(tx_name=tx_name),
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if answer == QMessageBox.StandardButton.Yes:
            self._service.send(
                f"tx{tx_index + 1}", "format-recordings", "format",
                tr("Форматирование {tx_name}").format(tx_name=tx_name),
            )

    def _apply_config(self, requests: list[Any]) -> None:
        includes_plug_free = any(
            getattr(item, "node", None) == "rx"
            and getattr(item, "key", None) == "plugFreeExternalSpeaker"
            for item in requests
        )
        warning = (
            "\n\n" + tr("ВНИМАНИЕ: Plug-Free может перезапустить приёмник и прервать USB-соединение.")
            if includes_plug_free else ""
        )
        answer = QMessageBox.question(
            self,
            tr("Применить конфигурацию"),
            tr("Будет отправлено команд: {count}. Устройство может перезапустить отдельные функции.{warning} Продолжить?").format(
                count=len(requests), warning=warning
            ),
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if answer == QMessageBox.StandardButton.Yes:
            self._service.apply_config(requests)

    def _log(self, line: str) -> None:
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        rendered = f"[{timestamp}] {line}"
        config = self._pages[2]
        if isinstance(config, ConfigurationPage):
            config.add_log(rendered)

        # Keep a rolling local log so connection/command issues can be diagnosed
        # without asking the user for screenshots. No USB serial number is queried.
        try:
            self._log_path.parent.mkdir(parents=True, exist_ok=True)
            if self._log_path.exists() and self._log_path.stat().st_size > 2_000_000:
                backup = self._log_path.with_suffix(".log.1")
                if backup.exists():
                    backup.unlink()
                self._log_path.replace(backup)
            with self._log_path.open("a", encoding="utf-8") as handle:
                handle.write(rendered + "\n")
        except OSError:
            pass

    def closeEvent(self, event: QCloseEvent) -> None:  # noqa: N802 - Qt API
        self._service.stop()
        event.accept()
