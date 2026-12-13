from pathlib import Path
import hashlib

from dji_mic_hub import (
    APP_AUTHOR, APP_GITHUB_URL, APP_NAME, APP_PUBLISHER, APP_RIGHTS_HOLDER, APP_VERSION_DISPLAY, APP_YOUTUBE_URL, __version__
)
from dji_mic_hub.resources import asset_path


def test_product_brand_and_version_are_consistent():
    assert APP_NAME == "DJI Mic Hub"
    assert APP_VERSION_DISPLAY == "1.0.0"
    assert __version__ == "1.0.0"
    assert APP_AUTHOR == "Vladimir Sergeyevich Litovchenko"
    assert APP_PUBLISHER == "No horizon"
    assert APP_RIGHTS_HOLDER == "Vladimir Sergeyevich Litovchenko"


def test_author_links_are_exact_and_menu_order_is_preserved():
    assert APP_GITHUB_URL == "https://github.com/No-Horizon/DJI-Mic-Hub"
    assert APP_YOUTUBE_URL == "https://www.youtube.com/@No_horizon"
    source = (Path(__file__).resolve().parents[1] / "dji_mic_hub" / "ui" / "main_window.py").read_text(encoding="utf-8")
    assert source.index('addAction("GitHub ↗")') < source.index('addAction("YouTube ↗")')
    assert 'setText(f"©{APP_PUBLISHER}")' in source
    assert "QDesktopServices.openUrl(QUrl(APP_GITHUB_URL))" in source
    assert "QDesktopServices.openUrl(QUrl(APP_YOUTUBE_URL))" in source


def test_application_icon_assets_exist_and_are_nonempty():
    for name in ("dji_mic_hub.svg", "dji_mic_hub.png", "dji_mic_hub.ico", "version_info.txt", "tx_mini2s_render.png"):
        path = asset_path(name)
        assert path.is_file() and path.stat().st_size > 100


def test_receiver_artwork_is_the_exact_owner_supplied_four_transmitter_image():
    root = Path(__file__).resolve().parents[1]
    image = root / "assets" / "rx_mini2s_receiver_4tx.png"
    assert image.is_file()
    payload = image.read_bytes()
    assert payload[:8] == b"\x89PNG\r\n\x1a\n"
    assert hashlib.sha256(payload).hexdigest() == "4c74d962a1f18c76873569fd14622a8ac0a5bd47e53fee53e2621990f272f287"
    assert not (root / "scripts" / "fetch_receiver_artwork.ps1").exists()
    pages = (root / "dji_mic_hub" / "ui" / "pages.py").read_text(encoding="utf-8-sig")
    widgets = (root / "dji_mic_hub" / "ui" / "widgets.py").read_text(encoding="utf-8-sig")
    assert "ReceiverArtworkWidget(asset_path(\"rx_mini2s_receiver_4tx.png\"))" in pages
    assert "self.rx_image.set_connected_slots(connected_slots)" in pages
    assert "LED_CENTERS_BY_TX" in widgets
    # Four LED windows are mapped in receiver slot order, not left-to-right order.
    assert "TX1 — rightmost window" in widgets
    assert "TX4 — leftmost window" in widgets


def test_bottom_signal_history_graph_is_removed():
    root = Path(__file__).resolve().parents[1]
    pages = (root / "dji_mic_hub" / "ui" / "pages.py").read_text(encoding="utf-8")
    widgets = (root / "dji_mic_hub" / "ui" / "widgets.py").read_text(encoding="utf-8")
    assert "SignalHistoryMeter" not in pages
    assert "monitor_toggle" not in pages
    assert "Мониторинг сигнала" not in pages
    assert "class SignalHistoryMeter" not in widgets


def test_r9_offline_timeout_and_phone_battery_are_included():
    root = Path(__file__).resolve().parents[1]
    decoder = (root / "dji_mic_hub" / "protocol" / "mini2s.py").read_text(encoding="utf-8-sig")
    worker = (root / "dji_mic_hub" / "transport" / "worker.py").read_text(encoding="utf-8-sig")
    widgets = (root / "dji_mic_hub" / "ui" / "widgets.py").read_text(encoding="utf-8-sig")
    pages = (root / "dji_mic_hub" / "ui" / "pages.py").read_text(encoding="utf-8-sig")
    assert "TX_STALE_AFTER_SECONDS = 5.0" in decoder
    assert "def expire_stale" in decoder
    assert "self._decoder.expire_stale(now=now)" in worker
    assert "self.on_status(self._decoder.snapshot())" in worker
    assert "_FILL_BY_CODE" in widgets
    assert "setFixedSize(52, 24)" in widgets
    assert "_PERCENT_BY_CODE" in widgets and "not a calibrated measurement" in widgets
    assert 'self.connection.setObjectName("Success")' in pages
    assert 'self.connection.setObjectName("Muted")' in pages


def test_r9_timeout_resets_rx_leds_and_tx_card_battery_state():
    root = Path(__file__).resolve().parents[1]
    worker = (root / "dji_mic_hub" / "transport" / "worker.py").read_text(encoding="utf-8-sig")
    pages = (root / "dji_mic_hub" / "ui" / "pages.py").read_text(encoding="utf-8-sig")
    widgets = (root / "dji_mic_hub" / "ui" / "widgets.py").read_text(encoding="utf-8-sig")
    assert "expired_snapshot = self._decoder.expire_stale(now=now)" in worker
    assert "self.on_status(expired_snapshot)" in worker
    assert "self.on_status(self._decoder.snapshot())" in worker
    assert "self.rx_image.set_connected_slots(connected_slots)" in pages
    assert "self.battery.set_battery(None)" in pages
    assert "self.setFixedSize(52, 24)" in widgets


def test_transmitter_cards_insert_their_header_without_changing_receiver_widgets():
    root = Path(__file__).resolve().parents[1]
    pages = (root / "dji_mic_hub" / "ui" / "pages.py").read_text(encoding="utf-8-sig")
    card = pages[pages.index("class TransmitterControlCard(Card):"):pages.index("class TransmittersPage(ScrollPage):")]
    assert "self.product_image = QLabel()" in card
    assert "self.name = QLabel(f\"TX{index + 1}\")" in card
    assert "self.connection = QLabel(" in card
    assert "self.layout_box.addLayout(head)" in card
    assert card.index("self.layout_box.addLayout(head)") < card.index("self.identity = MutedLabel")
