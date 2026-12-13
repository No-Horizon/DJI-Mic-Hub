"""Reliable single-owner USB worker for the DJI Mic Mini 2S V2 protocol.

The worker deliberately sends at most one DUML command per read-loop cycle,
matching the upstream dji-mic-mo queue discipline. It never writes settings
until the receiver identity has been confirmed as DJI Mic Mini 2S.
"""

from __future__ import annotations

import queue
import threading
import time
from dataclasses import dataclass
from datetime import datetime
from typing import Any, Callable

from .usb_backend import ClaimedMini2S, find_supported_devices
from ..protocol.commands import CommandRequest, build_request_packet
from ..protocol.mini2s import Mini2SDecoder
from ..protocol.packets import build_time_sync_packet, take_frames

Callback = Callable[..., None]
IDENTITY = "DJI Mic Mini 2S"
COMMAND_GAP_SECONDS = 0.200
COMMAND_CONFIRM_SECONDS = 15.0
MAX_CONSECUTIVE_READ_ERRORS = 40
MAX_CONSECUTIVE_PIPE_RECOVERIES = 3
NO_DECODED_TELEMETRY_RECONNECT_SECONDS = 60.0
MAX_QUEUED_COMMANDS = 64


@dataclass(slots=True)
class PendingConfirmation:
    request: CommandRequest | tuple[str, str]
    description: str
    sent_at: float


class DeviceWorker(threading.Thread):
    """Own the claimed USB interface for its entire lifetime."""

    def __init__(
        self,
        *,
        on_connection: Callback,
        on_status: Callback,
        on_log: Callback,
        on_devices: Callback,
        preferred_id: str | None = None,
        on_format_sent: Callback | None = None,
    ) -> None:
        super().__init__(name="DJI-Mic-USB", daemon=True)
        self.on_connection = on_connection
        self.on_status = on_status
        self.on_log = on_log
        self.on_devices = on_devices
        self.on_format_sent = on_format_sent or (lambda tx_index: None)
        self.preferred_id = preferred_id
        self.stop_event = threading.Event()
        self.reconnect_event = threading.Event()
        self.command_queue: queue.Queue[CommandRequest | tuple[str, str]] = queue.Queue()
        self._command_lock = threading.Lock()
        self._decoder = Mini2SDecoder()
        self._seq = 0
        self._sync_time_before_next_config = True
        self._session: ClaimedMini2S | None = None
        self._rejected_ids: set[str] = set()
        self._frame_counts: dict[int, int] = {}
        self._confirmed_identity = False
        self._last_command_at = 0.0
        self._pending_confirmations: list[PendingConfirmation] = []
        self._last_decoded_telemetry_at = 0.0
        self._consecutive_read_errors = 0
        self._consecutive_pipe_recoveries = 0
        self._status_frame_seen = False
        self._last_reported_status: dict[tuple[str, str], object] = {}

    def stop(self) -> None:
        self.stop_event.set()

    def request_reconnect(self, preferred_id: str | None = None) -> None:
        """Ask this worker to close its session and rescan without a second owner."""
        self.preferred_id = preferred_id
        self.reconnect_event.set()

    def send(self, request: CommandRequest | tuple[str, str]) -> None:
        """Queue one operation, coalescing unsent changes to the same setting."""
        replaced = False
        with self._command_lock:
            kept: list[CommandRequest | tuple[str, str]] = []
            while True:
                try:
                    old = self.command_queue.get_nowait()
                except queue.Empty:
                    break
                same_setting = (
                    isinstance(request, CommandRequest)
                    and isinstance(old, CommandRequest)
                    and old.node == request.node
                    and old.key == request.key
                )
                same_mode = (
                    isinstance(request, tuple)
                    and isinstance(old, tuple)
                    and request[:1] == ("__audio_mode__",)
                    and old[:1] == ("__audio_mode__",)
                )
                if same_setting or same_mode:
                    replaced = True
                else:
                    kept.append(old)
            for old in kept:
                self.command_queue.put(old)
            if self.command_queue.qsize() >= MAX_QUEUED_COMMANDS:
                queue_full = True
            else:
                queue_full = False
                self.command_queue.put(request)
        if queue_full:
            self.on_log(
                f"Команда не поставлена в очередь: достигнут предел {MAX_QUEUED_COMMANDS}. "
                "Дождись обработки предыдущих изменений."
            )
            return
        if replaced:
            self.on_log(f"Очередь: заменено устаревшее значение на новое — {self._describe_request(request)}.")
        else:
            self.on_log(f"В очереди: {self._describe_request(request)}.")

    def run(self) -> None:
        self.on_log("USB: поиск DJI Mic Mini 2S...")
        retry_delay = 0.8
        while not self.stop_event.is_set():
            if self.reconnect_event.is_set():
                self.reconnect_event.clear()
                retry_delay = 0.2
                self.on_log("USB: выполняется повторный поиск по запросу пользователя.")
            try:
                devices = [
                    device
                    for device in find_supported_devices(on_diagnostic=self.on_log)
                    if device.stable_id not in self._rejected_ids
                ]
                self.on_devices([{"id": d.stable_id, "label": d.label} for d in devices])
                if not devices:
                    self.on_connection(False, "Приёмник не найден · повторный поиск…")
                    self.reconnect_event.wait(1.0)
                    continue

                selected = next(
                    (d for d in devices if d.stable_id == self.preferred_id),
                    devices[0],
                )
                if len(devices) > 1:
                    self.on_log(
                        f"Обнаружено устройств: {len(devices)}. Выбрано {selected.stable_id}."
                    )
                self._run_device(selected)
                retry_delay = 0.8
                if self.reconnect_event.is_set():
                    self.reconnect_event.clear()
                    retry_delay = 0.2
            except Exception as exc:
                self.on_log(f"USB session ended: {type(exc).__name__}: {exc}")
                self.on_connection(False, "Связь прервана · выполняется переподключение…")
                self.reconnect_event.wait(retry_delay)
                retry_delay = min(3.0, retry_delay * 1.5)

        self.on_connection(False, "Отключено")
        self.on_log("USB: фоновый поток остановлен.")

    def _run_device(self, info: Any) -> None:
        session = ClaimedMini2S(info.device, on_diagnostic=self.on_log)
        self._session = session
        buffer = bytearray()
        self._decoder.reset()
        self._seq = 0
        self._sync_time_before_next_config = True
        self._frame_counts = {}
        self._confirmed_identity = False
        self._last_command_at = 0.0
        self._pending_confirmations.clear()
        self._last_decoded_telemetry_at = time.monotonic()
        self._consecutive_read_errors = 0
        self._status_frame_seen = False
        self._last_reported_status.clear()

        try:
            session.open()
            self.on_connection(False, "USB открыт · проверяем модель приёмника…")
            self.on_log(
                f"USB session acquired: interface 4 / alternate 1; "
                f"bulk IN 0x84, OUT 0x04 ({info.stable_id})."
            )

            while not self.stop_event.is_set() and not self.reconnect_event.is_set():
                # When commands are waiting, use a short read timeout so they
                # are processed promptly. Still send no more than one packet
                # per iteration, as the upstream CLI does.
                # Match the upstream streaming rhythm: shorter reads while a
                # command is pending, normal polling otherwise. This keeps the
                # USB event loop responsive without spinning aggressively.
                read_timeout = 10 if not self.command_queue.empty() else 100
                chunk = b""
                try:
                    chunk = session.read(1024, timeout=read_timeout)
                    self._consecutive_read_errors = 0
                    if chunk:
                        self._consecutive_pipe_recoveries = 0
                except Exception as exc:
                    if self._is_timeout(exc):
                        pass
                    elif self._usb_error_code(exc) == -9:
                        if self._try_recover_read_error(session, exc):
                            self._consecutive_read_errors = 0
                            self._consecutive_pipe_recoveries += 1
                            if self._consecutive_pipe_recoveries >= MAX_CONSECUTIVE_PIPE_RECOVERIES:
                                raise RuntimeError(
                                    "Bulk IN 0x84 repeatedly stalled after endpoint recovery; "
                                    "reopening the Mini 2S session."
                                ) from exc
                        else:
                            raise RuntimeError(
                                "Bulk IN 0x84 remained stalled; endpoint recovery failed, "
                                "reopening the Mini 2S session."
                            ) from exc
                    else:
                        self._consecutive_read_errors += 1
                        self.on_log(
                            f"USB read error {self._consecutive_read_errors}/"
                            f"{MAX_CONSECUTIVE_READ_ERRORS}: {type(exc).__name__}: {exc}"
                        )
                        if self._consecutive_read_errors >= MAX_CONSECUTIVE_READ_ERRORS:
                            raise RuntimeError(
                                "Repeated USB IN errors; reopening the Mini 2S session."
                            ) from exc

                if chunk:
                    buffer.extend(chunk)
                    # A malformed or endlessly incomplete stream must not let
                    # the parser buffer grow without bound.
                    if len(buffer) > 16_384:
                        self.on_log("USB RX buffer exceeded 16 KiB; discarded unsynchronised bytes.")
                        del buffer[:-2048]
                    frames = take_frames(buffer)
                    for frame in frames:
                        frame_type = frame[14] if len(frame) > 14 else -1
                        self._frame_counts[frame_type] = self._frame_counts.get(frame_type, 0) + 1
                        snapshot = self._decoder.decode(frame)
                        if snapshot is None:
                            # A CRC-correct packet of an unknown/unhandled type
                            # is not proof that Mini 2S telemetry is alive.
                            continue
                        self._last_decoded_telemetry_at = time.monotonic()

                        receiver_name = (snapshot.get("rx") or {}).get("deviceName")
                        if receiver_name and receiver_name != IDENTITY:
                            self.on_log(
                                f"USB identity rejected: device reports '{receiver_name}', "
                                "not DJI Mic Mini 2S. No settings were sent."
                            )
                            self._rejected_ids.add(info.stable_id)
                            self._discard_all_commands("неподдерживаемая модель")
                            raise RuntimeError(f"Unsupported model identity: {receiver_name}")

                        if receiver_name == IDENTITY:
                            if not self._confirmed_identity:
                                self._confirmed_identity = True
                                self.on_connection(True, "DJI Mic Mini 2S подключён")
                                self.on_log("Device identity confirmed: DJI Mic Mini 2S.")
                            if frame_type == 0x03 and not self._status_frame_seen:
                                self._status_frame_seen = True
                                tx_summary = []
                                for index in range(1, 5):
                                    tx = snapshot.get(f"tx{index}") or {}
                                    if tx.get("deviceName") == IDENTITY:
                                        gain = tx.get("transmitterGain")
                                        tx_summary.append(
                                            f"TX{index}: gain=" + (f"{gain:+d} dB" if isinstance(gain, int) else "not reported")
                                        )
                                self.on_log(
                                    "Mini 2S status frame 0x03 received; read-back source for settings: "
                                    + ("; ".join(tx_summary) if tx_summary else "no TX status slots in this frame")
                                )
                            self.on_status(snapshot)
                            if frame_type == 0x03:
                                self._log_status_readback(snapshot)
                                self._confirm_pending(snapshot)
                        elif self._confirmed_identity:
                            # Level frames update TX input meters; identity is
                            # already known from the receiver's 0x01 frame.
                            self.on_status(snapshot)

                now = time.monotonic()
                expired_snapshot = self._decoder.expire_stale(now=now)
                if expired_snapshot is not None:
                    active_slots = [
                        f"TX{index}"
                        for index in range(1, 5)
                        if expired_snapshot.get(f"tx{index}") is not None
                    ]
                    self.on_status(expired_snapshot)
                    self.on_log(
                        "TX presence timeout: stale slots cleared; still active: "
                        + (", ".join(active_slots) if active_slots else "none")
                    )
                self._expire_pending_confirmations(now)

                if (
                    self._confirmed_identity
                    and now - self._last_decoded_telemetry_at > NO_DECODED_TELEMETRY_RECONNECT_SECONDS
                ):
                    raise RuntimeError(
                        "No decodable Mini 2S telemetry frames for "
                        f"{NO_DECODED_TELEMETRY_RECONNECT_SECONDS:.0f} seconds; reopening session."
                    )

                self._send_one_queued_command(session, now)

            if self.reconnect_event.is_set():
                self.on_connection(False, "Переподключение USB…")
            elif not self._confirmed_identity:
                self.on_connection(False, "Отключено до подтверждения модели")
        finally:
            session.close()
            self._session = None
            self._restore_unconfirmed_commands()
            self._expire_pending_confirmations(time.monotonic(), force=True)
            # Keep non-destructive queued setting changes for the next exact
            # Mini 2S session. Never replay a destructive format request.
            self._discard_destructive_commands("USB-сеанс завершён")
            self._decoder.reset()
            # Clear Overview cards and all four on-image RX LEDs immediately
            # when the receiver USB session ends, before the next scan/connect.
            self.on_status(self._decoder.snapshot())
            if not self.stop_event.is_set():
                self.on_log("USB: сеанс завершён; повторный поиск устройства.")

    @staticmethod
    def _is_timeout(exc: Exception) -> bool:
        try:
            import usb.core
            return isinstance(exc, usb.core.USBTimeoutError)
        except Exception:
            return "timed out" in str(exc).lower() or "timeout" in str(exc).lower()

    @staticmethod
    def _usb_error_code(exc: Exception) -> int | None:
        code = getattr(exc, "backend_error_code", None)
        if code is None:
            code = getattr(exc, "errno", None)
        try:
            return int(code) if code is not None else None
        except (TypeError, ValueError):
            return None

    def _try_recover_read_error(self, session: ClaimedMini2S, exc: Exception) -> bool:
        """Clear a transient bulk-IN halt; return True if recovery succeeded."""
        if self._usb_error_code(exc) != -9:  # LIBUSB_ERROR_PIPE only
            return False
        try:
            session.clear_halt(0x84)
            self.on_log("USB: сброшен stall Bulk IN 0x84; чтение продолжено без перезапуска RX.")
            return True
        except Exception as clear_exc:
            self.on_log(f"USB: не удалось очистить stall IN 0x84: {clear_exc}")
            return False

    def _write_with_pipe_recovery(self, session: ClaimedMini2S, packet: bytes) -> int:
        """Retry one OUT transfer only after clearing a confirmed PIPE halt."""
        try:
            return session.write(packet)
        except Exception as first_exc:
            if self._usb_error_code(first_exc) != -9:
                raise
            self.on_log("USB: stall на Bulk OUT 0x04; очищаю endpoint и повторяю пакет один раз.")
            session.clear_halt(0x04)
            try:
                written = session.write(packet)
            except Exception as retry_exc:
                raise RuntimeError(
                    f"Bulk OUT 0x04 всё ещё не работает после clear_halt: "
                    f"{type(retry_exc).__name__}: {retry_exc}"
                ) from retry_exc
            self.on_log("USB: Bulk OUT 0x04 восстановлен; повторная передача завершена.")
            return written

    def _restore_unconfirmed_commands(self) -> None:
        if not self._pending_confirmations:
            return
        restored: list[CommandRequest | tuple[str, str]] = []
        for item in self._pending_confirmations:
            request = item.request
            if isinstance(request, CommandRequest) and request.key == "format-recordings":
                continue
            restored.append(request)
        self._pending_confirmations.clear()
        if not restored:
            return
        with self._command_lock:
            existing: list[CommandRequest | tuple[str, str]] = []
            while True:
                try:
                    existing.append(self.command_queue.get_nowait())
                except queue.Empty:
                    break
            existing_keys = {
                (item.node, item.key) for item in existing if isinstance(item, CommandRequest)
            }
            priority: list[CommandRequest | tuple[str, str]] = []
            for request in restored:
                key = (request.node, request.key) if isinstance(request, CommandRequest) else None
                if key is not None and key in existing_keys:
                    continue
                if isinstance(request, tuple) and any(
                    isinstance(item, tuple) and item[:1] == request[:1] for item in existing
                ):
                    continue
                priority.append(request)
                if key is not None:
                    existing_keys.add(key)
            for request in priority + existing:
                self.command_queue.put(request)
        self.on_log(
            f"USB: сохранено для повторной отправки настроек без подтверждения: {len(restored)}. "
            "Команды форматирования никогда не повторяются автоматически."
        )

    def _discard_all_commands(self, reason: str) -> None:
        discarded = 0
        with self._command_lock:
            while True:
                try:
                    self.command_queue.get_nowait()
                    discarded += 1
                except queue.Empty:
                    break
        if discarded:
            self.on_log(f"Отменено команд: {discarded} ({reason}).")

    def _discard_destructive_commands(self, reason: str) -> None:
        kept: list[CommandRequest | tuple[str, str]] = []
        discarded = 0
        with self._command_lock:
            while True:
                try:
                    request = self.command_queue.get_nowait()
                except queue.Empty:
                    break
                if isinstance(request, CommandRequest) and request.key == "format-recordings":
                    discarded += 1
                else:
                    kept.append(request)
            for request in kept:
                self.command_queue.put(request)
        if discarded:
            self.on_log(
                f"Отменено опасных команд форматирования: {discarded} ({reason}); "
                "они не будут автоматически повторяться."
            )

    def _current_value(self, state: dict[str, Any], request: CommandRequest | tuple[str, str]) -> object:
        if isinstance(request, tuple) and request and request[0] == "__audio_mode__":
            return state.get("audioMode")
        if not isinstance(request, CommandRequest):
            return None
        return (state.get(request.node) or {}).get(request.key)

    def _request_value_matches(self, state: dict[str, Any], request: CommandRequest | tuple[str, str]) -> bool:
        current = self._current_value(state, request)
        if isinstance(request, tuple) and request and request[0] == "__audio_mode__":
            return current == request[1]
        if isinstance(request, CommandRequest):
            return current is not None and current == request.value
        return False

    def _add_pending_confirmation(
        self, request: CommandRequest | tuple[str, str], description: str, now: float
    ) -> None:
        def same_key(item: PendingConfirmation) -> bool:
            old = item.request
            if isinstance(request, CommandRequest) and isinstance(old, CommandRequest):
                return (old.node, old.key) == (request.node, request.key)
            return (
                isinstance(request, tuple)
                and isinstance(old, tuple)
                and request[:1] == old[:1] == ("__audio_mode__",)
            )

        previous = [item for item in self._pending_confirmations if same_key(item)]
        if previous:
            self._pending_confirmations = [
                item for item in self._pending_confirmations if not same_key(item)
            ]
            self.on_log(
                f"Подтверждение обновлено: для {description} ожидается последнее выбранное значение."
            )
        self._pending_confirmations.append(PendingConfirmation(request, description, now))

    def _log_status_readback(self, state: dict[str, Any]) -> None:
        """Log only meaningful status changes, especially gain read-back."""
        for index in range(1, 5):
            node = f"tx{index}"
            tx = state.get(node) or {}
            if tx.get("deviceName") != IDENTITY:
                continue
            watched = {
                "transmitterGain": tx.get("transmitterGain"),
                "batteryLevel": tx.get("batteryLevel"),
                "charging": tx.get("charging"),
                "rec": tx.get("rec"),
                "float32Recording": tx.get("float32Recording"),
            }
            for key, value in watched.items():
                if value is None:
                    continue
                cache_key = (node, key)
                previous = self._last_reported_status.get(cache_key, object())
                if previous != value:
                    self._last_reported_status[cache_key] = value
                    if key == "transmitterGain":
                        rendered = f"{value:+d} dB" if isinstance(value, int) else str(value)
                        self.on_log(f"СТАТУС УСТРОЙСТВА: {node} · усиление подтверждено чтением: {rendered}.")
                    else:
                        self.on_log(f"Статус {node}: {key} = {value}.")

        rx = state.get("rx") or {}
        for key in (
            "batteryLevel", "charging", "safetyTrack", "clippingControl",
            "autoOff", "receiverOnOffWithCamera", "plugFreeExternalSpeaker",
        ):
            value = rx.get(key)
            if value is None:
                continue
            cache_key = ("rx", key)
            previous = self._last_reported_status.get(cache_key, object())
            if previous != value:
                self._last_reported_status[cache_key] = value
                self.on_log(f"Статус RX: {key} = {value}.")

    def _confirm_pending(self, state: dict[str, Any]) -> None:
        remaining: list[PendingConfirmation] = []
        for item in self._pending_confirmations:
            if self._request_value_matches(state, item.request):
                self.on_log(f"ПОДТВЕРЖДЕНО устройством: {item.description}.")
            else:
                remaining.append(item)
        self._pending_confirmations = remaining

    def _expire_pending_confirmations(self, now: float, *, force: bool = False) -> None:
        remaining: list[PendingConfirmation] = []
        for item in self._pending_confirmations:
            if force or now - item.sent_at >= COMMAND_CONFIRM_SECONDS:
                self.on_log(
                    f"НЕ ПОДТВЕРЖДЕНО: {item.description}. "
                    "Команда была отправлена, но новое значение не пришло в статусе Mini 2S."
                )
            else:
                remaining.append(item)
        self._pending_confirmations = remaining

    def _send_one_queued_command(self, session: ClaimedMini2S, now: float) -> None:
        if not self._confirmed_identity or self.command_queue.empty():
            return
        if now - self._last_command_at < COMMAND_GAP_SECONDS:
            return

        if self._sync_time_before_next_config:
            packet = build_time_sync_packet(self._seq, datetime.now())
            written = self._write_with_pipe_recovery(session, packet)
            if written != len(packet):
                raise RuntimeError(f"Short write for clock sync: {written}/{len(packet)} bytes")
            self._seq = (self._seq + 1) & 0xFFFF
            self._sync_time_before_next_config = False
            self._last_command_at = now
            self.on_log("Отправлена синхронизация даты/времени; настройки пойдут по одной команде.")
            return

        with self._command_lock:
            try:
                request = self.command_queue.get_nowait()
            except queue.Empty:
                return

        state = self._decoder.snapshot()
        if isinstance(request, CommandRequest) and request.key == "format-recordings":
            # Destructive actions must be requested only while the intended TX
            # is positively present in the latest identity/status snapshot.
            target = state.get(request.node) or {}
            if target.get("deviceName") != IDENTITY:
                self.on_log(f"Форматирование отклонено: {request.node} больше не подтверждён как Mini 2S.")
                return
        elif isinstance(request, CommandRequest) and request.node in ("tx", "tx1", "tx2", "tx3", "tx4"):
            if request.node == "tx":
                targets = [state.get(f"tx{i}") or {} for i in range(1, 5)]
                if not any(item.get("deviceName") == IDENTITY for item in targets):
                    with self._command_lock:
                        self.command_queue.put(request)
                    return
            else:
                target = state.get(request.node) or {}
                if target.get("deviceName") != IDENTITY:
                    # A status heartbeat may omit a TX slot briefly. Hold the
                    # request until the next status instead of dropping it.
                    with self._command_lock:
                        self.command_queue.put(request)
                    return
        if self._request_value_matches(state, request):
            self.on_log(f"Без изменений: {self._describe_request(request)} уже имеет нужное значение.")
            return

        try:
            if isinstance(request, tuple) and request and request[0] == "__audio_mode__":
                from ..protocol.commands import build_audio_mode_packet
                packet = build_audio_mode_packet(self._seq, request[1])
            else:
                assert isinstance(request, CommandRequest)
                packet = build_request_packet(state, self._seq, request)
        except (AssertionError, KeyError, TypeError, ValueError) as exc:
            self.on_log(f"Команда отклонена локально ({request!r}): {exc}")
            return

        try:
            written = self._write_with_pipe_recovery(session, packet)
        except Exception as exc:
            # A failed write is uncertain. Requeue only non-destructive changes;
            # the session will be reopened and identity checked before retry.
            if not (isinstance(request, CommandRequest) and request.key == "format-recordings"):
                with self._command_lock:
                    self.command_queue.put(request)
            self.on_log(f"USB OUT ошибка для {self._describe_request(request)}: {type(exc).__name__}: {exc}")
            raise
        if written != len(packet):
            if not (isinstance(request, CommandRequest) and request.key == "format-recordings"):
                with self._command_lock:
                    self.command_queue.put(request)
            raise RuntimeError(f"Short USB write: {written}/{len(packet)} bytes")

        self._seq = (self._seq + 1) & 0xFFFF
        self._last_command_at = now
        description = self._describe_request(request)
        if isinstance(request, CommandRequest):
            if request.key == "format-recordings" and request.node.startswith("tx"):
                self.on_format_sent(int(request.node[-1]) - 1)
            target = int.from_bytes(packet[12:14], "little")
            command_id = int.from_bytes(packet[16:18], "little")
            wire_value = packet[19]
            self.on_log(
                f"ОТПРАВЛЕНО: {description}; target=0x{target:04X}; "
                f"command=0x{command_id:04X}; value=0x{wire_value:02X}; "
                f"{written} байт. Ожидается чтение значения из статуса 0x03."
            )
        else:
            self.on_log(
                f"ОТПРАВЛЕНО: {description} ({written} байт); "
                "ожидается подтверждение в статусном пакете 0x03."
            )
        if not (isinstance(request, CommandRequest) and request.key == "format-recordings"):
            self._add_pending_confirmation(request, description, now)

    @staticmethod
    def _describe_request(request: CommandRequest | tuple[str, str]) -> str:
        if isinstance(request, tuple) and request and request[0] == "__audio_mode__":
            return f"Режим каналов: {request[1]}"
        if isinstance(request, CommandRequest):
            return request.description or f"{request.node}.{request.key} = {request.value}"
        return repr(request)
