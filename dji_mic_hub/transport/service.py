"""Qt signal bridge for the background USB worker."""

from __future__ import annotations

from PySide6.QtCore import QObject, Signal

from .worker import DeviceWorker
from ..protocol.commands import CommandRequest
from ..i18n import tr


class DeviceService(QObject):
    connection_changed = Signal(bool, str)
    status_changed = Signal(dict)
    log_received = Signal(str)
    devices_changed = Signal(list)
    format_sent = Signal(int)

    def __init__(self, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self._worker: DeviceWorker | None = None

    def start(self, preferred_id: str | None = None) -> None:
        if self._worker is not None and self._worker.is_alive():
            return
        self._worker = DeviceWorker(
            on_connection=lambda connected, message: self.connection_changed.emit(connected, message),
            on_status=lambda state: self.status_changed.emit(state),
            on_log=lambda line: self.log_received.emit(tr(line)),
            on_devices=lambda devices: self.devices_changed.emit(devices),
            preferred_id=preferred_id,
            on_format_sent=lambda tx_index: self.format_sent.emit(tx_index),
        )
        self._worker.start()

    def reconnect(self, preferred_id: str | None = None) -> None:
        worker = self._worker
        if worker is not None and worker.is_alive():
            worker.request_reconnect(preferred_id)
            return
        self._worker = None
        self.start(preferred_id)

    def stop(self) -> None:
        worker = self._worker
        if worker is not None:
            worker.stop()
            worker.join(timeout=3.0)
            if worker.is_alive():
                self.log_received.emit(
                    tr("USB-поток ещё завершает чтение; повторный запуск не будет создан параллельно.")
                )
            else:
                self._worker = None

    def send(self, node: str, key: str, value: object, description: str = "") -> None:
        if self._worker is None or not self._worker.is_alive():
            self.log_received.emit(tr("Команда не отправлена: USB-подключение отсутствует."))
            return
        self._worker.send(CommandRequest(node, key, value, description))

    def send_audio_mode(self, mode: str) -> None:
        if self._worker is None or not self._worker.is_alive():
            self.log_received.emit(tr("Команда не отправлена: USB-подключение отсутствует."))
            return
        self._worker.send(("__audio_mode__", mode))

    def send_voice_tone(self, tx_index: int, tone: str) -> None:
        if self._worker is None or not self._worker.is_alive():
            self.log_received.emit(tr("Команда не отправлена: USB-подключение отсутствует."))
            return
        from ..protocol.commands import build_voice_tone_requests
        for request in build_voice_tone_requests(tx_index, tone):
            self._worker.send(request)

    def send_noise_mode(self, mode: str) -> None:
        if self._worker is None or not self._worker.is_alive():
            self.log_received.emit(tr("Команда не отправлена: USB-подключение отсутствует."))
            return
        from ..protocol.commands import build_noise_mode_requests
        for request in build_noise_mode_requests(mode):
            self._worker.send(request)

    def apply_config(self, requests) -> None:
        if self._worker is None or not self._worker.is_alive():
            self.log_received.emit(tr("Конфигурация не применена: USB-подключение отсутствует."))
            return
        for request in requests:
            self._worker.send(request)
