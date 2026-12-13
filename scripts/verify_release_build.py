from __future__ import annotations

import hashlib
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EXPECTED_RX_ARTWORK_SHA256 = "4c74d962a1f18c76873569fd14622a8ac0a5bd47e53fee53e2621990f272f287"

REQUIRED = {
    "BUILD_REVISION.txt": ["DJI Mic Hub 1.0.0", "Technical revision: R11.14", "TX battery header placement probe"],
    "dji_mic_hub/__init__.py": ['__version__ = "1.0.0"', 'APP_VERSION_DISPLAY = "1.0.0"'],
    "dji_mic_hub/ui/main_window.py": [
        'self.setWindowTitle(f"{APP_NAME} {APP_VERSION_DISPLAY}")',
        "self._pages = [OverviewPage(), RecordingPage(), ConfigurationPage()]",
        "self.recording_button", "self.config_button", "self.language_combo = DownwardComboBox()",
        "self.language_combo.setMaxVisibleItems(2)", "QShortcut(QKeySequence(Qt.Key.Key_Escape), self)",
        "def _format_sent(self, tx_index: int)",
    ],
    "dji_mic_hub/ui/pages.py": [
        "from PySide6.QtMultimedia import QAudioOutput, QMediaPlayer",
        'self.play_button = QPushButton("▶ Прослушать")',
        'self.rename_button = QPushButton("Переименовать")',
        'self.delete_button = QPushButton("Удалить")',
        "def rename_selected(self)", "def delete_selected(self)",
        "self.toggle_grid = QGridLayout()", "ToxicLevelMeter", "StorageBrowserDialog", "StorageSortItem",
        "self.table.setSortingEnabled(True)", "self.table.sortItems(0, Qt.SortOrder.AscendingOrder)",
        "ReceiverArtworkWidget", "rx_mini2s_receiver_4tx.png", "self.shared_toggles",
        "self.vibration_button = VibrationButton()",
        "shared_heading.addWidget(self.vibration_button, 0, Qt.AlignmentFlag.AlignRight",
        "self.tx_selector.addItem(f\"TX{i}\", i - 1)", "class RecordingMetricPill(QFrame):",
        "line.addWidget(self.summary_total)", "line.addWidget(self.summary_remaining)",
        "self.selector_status.setText(", '("recStop", "REC Stop Lock"',
        "def on_format_sent(self, tx_index: int)", "self._format_pulse_timer.start()",
        "def _begin_format_fade(self)", "self._format_fade_animation.start()",
        'self.format_button.setProperty("formatState", "active")', "def play_selected(self)",
        "self.layout_box.addLayout(head)",
        "head.addWidget(",
        "self.battery, 0,",
        "Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignTop",
    ],
    "dji_mic_hub/ui/theme.py": [
        "QFrame#RecordingMetricPill", "QLabel#RecordingMetricValue", 'QPushButton#Danger:hover',
        'QPushButton#Danger[formatState="active"]', "QPushButton#RecordAction", "QPushButton#ConfigAction",
        "QPushButton#BackAction", "QPushButton#SharedTxVibrationButton:hover",
        'QPushButton#SharedTxVibrationButton[vibrationState="active"]',
    ],
    "dji_mic_hub/ui/widgets.py": [
        "class DownwardComboBox(QComboBox):", "QTimer.singleShot(0, self._position_popup_below)",
        "popup.setGeometry(x, y, width, height)", "class VibrationButton(QPushButton):",
        'self.setObjectName("SharedTxVibrationButton")', "self.setFixedSize(42, 42)",
        "def cancel_pending(self)", "class RecordingButton(QPushButton):", "self._pending_timer.setInterval(6_000)",
        "self._glow.setBlurRadius(19 if active and not pending else 0)", "class ToxicLevelMeter",
        "class BinaryUnknownCheckBox(QCheckBox):", "def nextCheckState(self)",
        "self.toggle.clicked.connect(self._handle_clicked)", "self.requested.emit(value)",
        "class BatterySegments", "_FILL_BY_CODE", "_PERCENT_BY_CODE", "setFixedSize(52, 24)",
        'QColor("#163020")', 'QPushButton("✓")', "setFixedSize(34 if compact else 38, 32)",
        "self.apply_button.setEnabled(False)",
    ],
    "dji_mic_hub/protocol/rules.py": [
        '"vibration": FieldRule(0x03, 9, read_bit(0x01), 0x0004, encode_bool_1',
        '"rec": FieldRule(0x03, 9, read_bit(0x10), 0x0002',
    ],
    "dji_mic_hub/transport/worker.py": [
        "self._decoder.expire_stale(now=now)", "self.on_status(self._decoder.snapshot())",
        "on_format_sent: Callback | None = None", "self.on_format_sent(int(request.node[-1]) - 1)",
    ],
    "dji_mic_hub/transport/service.py": [
        "format_sent = Signal(int)", "on_format_sent=lambda tx_index: self.format_sent.emit(tx_index)",
    ],
    "dji_mic_hub/protocol/mini2s.py": ["TX_STALE_AFTER_SECONDS = 5.0", "def expire_stale"],
    "dji_mic_hub/storage.py": [
        "def scan_recordings", "def copy_recordings", "def rename_recording", "def delete_recordings",
        "def _validated_mutation_path", "entries.sort(key=_default_order)",
    ],
    "scripts/preflight.py": [
        "storage_dialog.rename_button is not None", "storage_dialog.delete_button is not None",
        "storage_dialog.rename_button.isEnabled() and storage_dialog.delete_button.isEnabled()",
        "isinstance(window.language_combo, DownwardComboBox)", "window.language_combo.maxVisibleItems() == 2",
        "recording_page.summary_total", "storage_dialog.table.columnCount() == 7",
        'record_requests[-1] == ("tx1", "rec", False)',
        "recording_page.tx_selector.model() is selector_model",
        'recording_page.format_button.property("formatState") == "active"', 'set_language("en")',
    ],
    "assets/RX_ARTWORK_SOURCE.txt": ["4-TX receiver", "TX1", "TX4"],
    "bootstrap.ps1": ["Technical revision: R11.14", "Checking release integrity"],
    "installer/DJI-Mic-Hub.iss": [
        '#define AppVersion "1.0.0"', "DJI-Mic-Hub-v1.0.0-Setup", "VersionInfoVersion=1.0.0.0",
    ],
    "pyproject.toml": ['version = "1.0.0"', "Development Status :: 5 - Production/Stable"],
    "assets/version_info.txt": ["filevers=(1, 0, 0, 0)", "prodvers=(1, 0, 0, 0)", "'ProductVersion', '1.0.0'"],
}

FORBIDDEN = {
    "dji_mic_hub/ui/pages.py": ["self.tx_selector.clear()", "self.tx_selector.setItemText(index, label)"],
    "dji_mic_hub/ui/widgets.py": ['self.requested.emit("recStop" if stopping else "rec", True)'],
    "dji_mic_hub/transport/worker.py": ['request.key == "recStop" and request.value is True'],
    "dji_mic_hub/ui/main_window.py": ["self.sidebar", "self._nav_buttons", "page_hint", "APP_BUILD_LABEL", "R11.13", "R11.14"],
}


def main() -> int:
    failures: list[str] = []
    print("DJI Mic Hub 1.0.0 — TX battery header probe integrity check (technical revision R11.14)")
    print(f"Project root: {ROOT}")

    for rel, markers in REQUIRED.items():
        path = ROOT / rel
        if not path.is_file():
            failures.append(f"missing: {rel}")
            continue
        content = path.read_text(encoding="utf-8-sig", errors="replace")
        for marker in markers:
            if marker not in content:
                failures.append(f"{rel}: expected marker not found: {marker}")

    # Verify that every product-facing version field is exactly 1.0.0.
    init_text = (ROOT / "dji_mic_hub/__init__.py").read_text(encoding="utf-8-sig")
    if '__version__ = "1.0.0"' not in init_text or 'APP_VERSION_DISPLAY = "1.0.0"' not in init_text:
        failures.append("application package/display version must both be 1.0.0")
    main_window = (ROOT / "dji_mic_hub/ui/main_window.py").read_text(encoding="utf-8-sig")
    if "APP_BUILD_LABEL" in main_window or "R11.13" in main_window or "R11.14" in main_window:
        failures.append("internal engineering revision must not be shown as part of the application version")

    pages_path = ROOT / "dji_mic_hub/ui/pages.py"
    pages = pages_path.read_text(encoding="utf-8-sig") if pages_path.is_file() else ""
    if "from PySide6.QtCore import Qt, Signal, QSignalBlocker, QThread, QUrl, QTimer, QPropertyAnimation" not in pages:
        failures.append("pages.py: QtCore must provide QUrl and QTimer")
    if "from PySide6.QtGui import QDesktopServices, QPixmap, QColor" not in pages:
        failures.append("pages.py: QtGui QPixmap/QColor imports are missing")
    if "from PySide6.QtWidgets" not in pages or "QGraphicsDropShadowEffect" not in pages:
        failures.append("pages.py: format glow effect import is missing")
    if "self.tx_selector.clear()" in pages or "self.tx_selector.setItemText(index, label)" in pages:
        failures.append("RecordingPage must preserve its four selector rows during status refresh")
    if pages.count("self.vibration_button = VibrationButton()") != 2:
        failures.append("standalone shared-vibration icon must exist in both shared-TX headers")
    if "self.vibration_button.set_vibration_state(shared.get(\"vibration\"), active_count > 0)" not in pages:
        failures.append("overview must update the standalone shared-vibration icon from RX read-back")
    tx_card = pages[pages.index("class TransmitterControlCard(Card):"):pages.index("class TransmittersPage(ScrollPage):")]
    if "self.layout_box.addLayout(head)" not in tx_card:
        failures.append("TX product image/name/connection header is created but not inserted into the TX card")
    if tx_card.index("self.layout_box.addLayout(head)") > tx_card.index("self.identity = MutedLabel"):
        failures.append("TX card header must appear before the transmitter identity fields")
    if "head.addWidget(" not in tx_card or "self.battery, 0," not in tx_card:
        failures.append("TX battery gauge and percentage must be inserted into the card header")
    if "Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignTop" not in tx_card:
        failures.append("TX battery gauge must be right/top aligned in its header")
    if "self.layout_box.addWidget(self.battery)" in tx_card:
        failures.append("TX battery must not occupy a separate row below the header")
    if "def _begin_format_fade(self)" not in pages or "self._format_fade_animation.start()" not in pages:
        failures.append("format glow fade-out animation is missing")
    if "self.tx_shared_panel.hide()" in pages or "tx_shared_button" in pages:
        failures.append("shared TX settings must remain always visible")
    if "Дополнительные общие параметры" in pages or "self.tx_shared_header" in pages:
        failures.append("obsolete shared TX subheading remains")

    if "self.language_combo = DownwardComboBox()" not in main_window:
        failures.append("language selector must use the downward-anchored combo box")
    widgets_source = (ROOT / "dji_mic_hub/ui/widgets.py").read_text(encoding="utf-8-sig")
    if "QTimer.singleShot(0, self._position_popup_below)" not in widgets_source or "popup.setGeometry(x, y, width, height)" not in widgets_source:
        failures.append("language popup must be explicitly positioned below the selector")
    recording_source = pages[pages.index("class RecordingPage(ScrollPage):"):pages.index("class ConfigurationPage(ScrollPage):")]
    if "class RecordingMetricPill(QFrame):" not in pages or "line.addWidget(self.summary_total)" not in recording_source or "line.addWidget(self.summary_remaining)" not in recording_source:
        failures.append("Recording TX selector must use compact inline capacity metrics")
    if "metrics = QHBoxLayout()" in recording_source or 'MetricCard("Общая ёмкость"' in recording_source:
        failures.append("oversized stacked recording metric cards are still present")

    rules = (ROOT / "dji_mic_hub/protocol/rules.py").read_text(encoding="utf-8-sig")
    tx_shared = rules[rules.index('    "tx": {'):rules.index('    "txi": {')]
    tx_individual = rules[rules.index('    "txi": {'):rules.index("\n}\n\nNODE_ADDRESSES")]
    if '"vibration": FieldRule(0x03, 9, read_bit(0x01), 0x0004, encode_bool_1' not in tx_shared:
        failures.append("shared group vibration command rule is missing")
    if '"vibration": FieldRule(0x03, 9, read_bit(0x01))' not in tx_individual:
        failures.append("per-slot vibration read-back rule is missing")

    widgets = (ROOT / "dji_mic_hub/ui/widgets.py").read_text(encoding="utf-8-sig")
    record_start = widgets.index("class RecordingButton(QPushButton):")
    record_end = widgets.index("class ToggleRow(QWidget):")
    record = widgets[record_start:record_end]
    if 'self.requested.emit("rec", target)' not in record:
        failures.append("REC must send rec=True to start and rec=False to stop")
    if "self._pending_timer.setInterval(6_000)" not in record:
        failures.append("REC pending state must have a bounded timeout")
    if '"recStop" if stopping' in record:
        failures.append("recStop must not be used as the stop-recording action")

    worker = (ROOT / "dji_mic_hub/transport/worker.py").read_text(encoding="utf-8-sig")
    if 'request.key == "recStop" and request.value is True' in worker:
        failures.append("obsolete recStop-as-action confirmation logic remains")
    if "self.on_format_sent(int(request.node[-1]) - 1)" not in worker:
        failures.append("format activity callback must fire only after a successful USB write")

    # The application version must not drift in docs, workflows, installers or package metadata.
    product_files = [
        "README.md", "README_RU.md", "CHANGELOG.md", "BUILD_REVISION.txt",
        "pyproject.toml", "dji_mic_hub/__init__.py", "assets/version_info.txt",
        "installer/DJI-Mic-Hub.iss", ".github/workflows/release-windows.yml",
        "docs/RELEASE_NOTES_1.0.0_EN.md", "docs/RELEASE_NOTES_1.0.0_RU.md",
        "docs/RELEASE_DESCRIPTION_1.0.0.md",
    ]
    old_app_version = re.compile(r"(?<!\d)1\.0\.[12](?!\d)")
    text_suffixes = {".md", ".txt", ".py", ".ps1", ".iss", ".toml", ".yml", ".yaml", ".json", ".ini", ".cfg"}
    ignored_parts = {".git", ".pytest_cache", "__pycache__", ".venv", "build", "dist", "Release"}
    scanned_paths = set()
    for path in ROOT.rglob("*"):
        if not path.is_file() or path.suffix.lower() not in text_suffixes:
            continue
        if any(part in ignored_parts for part in path.parts):
            continue
        try:
            text = path.read_text(encoding="utf-8-sig", errors="replace")
        except OSError:
            continue
        scanned_paths.add(path)
        if old_app_version.search(text):
            failures.append(f"{path.relative_to(ROOT)}: contains an obsolete product version reference")
    for rel in product_files:
        path = ROOT / rel
        if not path.is_file():
            failures.append(f"missing release identity document: {rel}")
        elif path not in scanned_paths:
            failures.append(f"release identity document was not included in the repository scan: {rel}")

    for rel, markers in FORBIDDEN.items():
        path = ROOT / rel
        if not path.is_file():
            continue
        content = path.read_text(encoding="utf-8-sig", errors="replace")
        for marker in markers:
            if marker in content:
                failures.append(f"{rel}: forbidden legacy marker remains: {marker}")

    rx_image = ROOT / "assets/rx_mini2s_receiver_4tx.png"
    if not rx_image.is_file():
        failures.append("owner-provided 4-TX RX artwork is missing")
    else:
        data = rx_image.read_bytes()
        if data[:8] != b"\x89PNG\r\n\x1a\n":
            failures.append("4-TX receiver artwork is not a valid PNG")
        elif hashlib.sha256(data).hexdigest() != EXPECTED_RX_ARTWORK_SHA256:
            failures.append("4-TX receiver image hash differs from the owner-provided image")

    for rel in ("assets/tx_mini2s_render.png", "assets/dji_mic_hub.png", "assets/dji_mic_hub.ico"):
        if not (ROOT / rel).is_file():
            failures.append(f"missing asset: {rel}")

    if failures:
        print("RELEASE CHECK FAILED:")
        for failure in failures:
            print(f" - {failure}")
        return 1

    digest = hashlib.sha256(rx_image.read_bytes()).hexdigest()
    print(f"Owner-provided DJI Mic Mini 2S 4-TX RX PNG: OK ({rx_image.stat().st_size:,} bytes; SHA256 {digest})")
    print("TX card header insertion and upper-right battery placement, four-slot layout, shared TX vibration, rec=False stop, REC Stop Lock, storage safety, compact recording metrics and release metadata: OK")
    print("RELEASE CHECK PASSED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
