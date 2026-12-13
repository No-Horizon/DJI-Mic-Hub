"""State decoder for the DJI Mic Mini 2S V2 heartbeat protocol."""

from __future__ import annotations

from copy import deepcopy
import time
from typing import Any

from .rules import RULES, FieldRule, rule_applies

ONE_HOT_TO_INDEX = {0x01: 0, 0x02: 1, 0x04: 2, 0x08: 3}
TX_STALE_AFTER_SECONDS = 5.0


def _empty_node(rule_name: str) -> dict[str, Any]:
    return {key: None for key in RULES[rule_name]}


def empty_state() -> dict[str, Any]:
    return {
        "rx": _empty_node("rx"),
        "tx": None,
        "tx1": None,
        "tx2": None,
        "tx3": None,
        "tx4": None,
        "connected": False,
        "model": "DJI Mic Mini 2S",
        "protocolVersion": 2,
    }


def _read_node(
    state: dict[str, Any],
    node: str,
    data: bytes,
    frame_type: int,
    base: int,
) -> None:
    rule_set = RULES["txi" if node in ("tx1", "tx2", "tx3", "tx4") else node]
    target = state.get(node)
    if target is None:
        target = _empty_node("txi" if node.startswith("tx") and node != "tx" else node)
        state[node] = target
    product_name = (
        state.get("rx", {}).get("deviceName")
        if node in ("rx", "tx")
        else target.get("deviceName")
    )
    for key, rule in rule_set.items():
        if rule.frame_type != frame_type:
            continue
        if not rule_applies(rule, product_name):
            continue
        position = base + rule.offset
        # All fixed-size readers are checked conservatively. Variable strings
        # validate their own length prefix before slicing.
        try:
            value = rule.reader(data, position)
        except (IndexError, ValueError, OverflowError):
            continue
        target[key] = value


def _scan(data: bytes) -> dict[str, Any]:
    result: dict[str, Any] = {
        "type": data[3] if len(data) >= 4 else None,
        "rx": None,
        "tx1": None,
        "tx2": None,
        "tx3": None,
        "tx4": None,
    }
    frame_type = result["type"]
    if frame_type == 0x01 and len(data) >= 45:
        result["rx"] = 0
        offset = 45 + data[44]
        while offset + 42 <= len(data):
            unit = data[offset + 1]
            index = ONE_HOT_TO_INDEX.get(unit)
            if data[offset] == 0x01 and index is not None:
                result[f"tx{index + 1}"] = offset
            name_len = data[offset + 41]
            next_offset = offset + 42 + name_len
            if next_offset <= offset:
                break
            offset = next_offset
        return result

    if frame_type == 0x03 and len(data) >= 41:
        result["rx"] = 0
        for offset in range(41, max(41, len(data) - 31), 32):
            if offset + 1 >= len(data):
                break
            unit = data[offset + 1]
            index = ONE_HOT_TO_INDEX.get(unit)
            if data[offset] == 0x02 and index is not None:
                result[f"tx{index + 1}"] = offset
        return result

    if frame_type == 0x05 and len(data) >= 10:
        for offset in range(3, max(3, len(data) - 6), 7):
            if offset + 1 >= len(data):
                break
            unit = data[offset + 1]
            index = ONE_HOT_TO_INDEX.get(unit)
            if data[offset] == 0x05 and index is not None:
                result[f"tx{index + 1}"] = offset
    return result


def _read_ascii(data: bytes) -> str:
    return data.split(b"\0", 1)[0].decode("utf-8", "replace").strip()


def _read_firmware_reversed(data: bytes) -> str:
    return ".".join(f"{byte:02d}" for byte in reversed(data))


def _decode_identity(state: dict[str, Any], frame: bytes) -> bool:
    data = frame[11:-2]
    if len(data) < 45 or data[3] != 0x01:
        return False
    rx_name_len = data[44]
    rx_name_end = 45 + rx_name_len
    if rx_name_end > len(data):
        return False

    _read_node(state, "rx", data, 0x01, 0)
    rx = state["rx"]
    # The helper reads product identity fields from the same positional block;
    # use the source offsets directly to avoid depending on an absent TX state.
    rx["firmwareVersion"] = _read_firmware_reversed(data[9:13])
    rx["serialNumber"] = _read_ascii(data[13:27])
    rx["addressSuffix"] = _read_ascii(data[33:39])
    rx["deviceName"] = _read_ascii(data[45:rx_name_end])

    seen = [False] * 4
    offset = rx_name_end
    while offset + 42 <= len(data):
        name_len = data[offset + 41]
        record_end = offset + 42 + name_len
        if record_end > len(data):
            break
        unit = data[offset + 1]
        index = ONE_HOT_TO_INDEX.get(unit)
        if data[offset] == 0x01 and index is not None:
            node = f"tx{index + 1}"
            if state.get(node) is None:
                state[node] = _empty_node("txi")
            tx = state[node]
            tx["firmwareVersion"] = _read_firmware_reversed(data[offset + 6 : offset + 10])
            tx["serialNumber"] = _read_ascii(data[offset + 10 : offset + 24])
            tx["addressSuffix"] = _read_ascii(data[offset + 30 : offset + 36])
            tx["deviceName"] = _read_ascii(data[offset + 42 : record_end])
            seen[index] = True
        offset = record_end
    for index, present in enumerate(seen):
        if not present:
            state[f"tx{index + 1}"] = None
    state["connected"] = True
    return True


def _restore_tx_identity(
    state: dict[str, Any],
    node: str,
    identity: dict[str, Any] | None,
) -> None:
    if identity:
        target = state.get(node)
        if target is None:
            target = _empty_node("txi")
            state[node] = target
        for key in ("deviceName", "firmwareVersion", "serialNumber", "addressSuffix"):
            if identity.get(key) is not None:
                target[key] = identity[key]


def _decode_status(
    state: dict[str, Any],
    data: bytes,
    tx_last_seen: list[float | None],
    tx_identity_cache: list[dict[str, Any] | None],
    now: float,
) -> bool:
    if len(data) < 41:
        return False
    scan = _scan(data)
    _read_node(state, "rx", data, 0x03, 0)

    tx_offsets: list[int | None] = []
    for index in range(4):
        node = f"tx{index + 1}"
        base = scan[node]
        tx_offsets.append(base)
        if base is None:
            # Mini 2S may send receiver-only heartbeats between TX status slots.
            # Do not mark the transmitter offline after an arbitrary number of
            # packets: retain its last confirmed state for a bounded grace period.
            last_seen = tx_last_seen[index]
            if last_seen is not None and now - last_seen >= TX_STALE_AFTER_SECONDS:
                state[node] = None
        else:
            tx_last_seen[index] = now
            if state.get(node) is None:
                state[node] = _empty_node("txi")
            _restore_tx_identity(state, node, tx_identity_cache[index])
            _read_node(state, node, data, 0x03, base)

    present = [offset for offset in tx_offsets if offset is not None]
    if present:
        # Shared TX controls use the lowest-address connected transmitter.
        first = next(offset for offset in tx_offsets if offset is not None)
        _read_node(state, "tx", data, 0x03, first)
    elif not any(state.get(f"tx{i}") is not None for i in range(1, 5)):
        state["tx"] = None

    # Preserve an unknown mode until the RX status bits have actually been read.
    rx = state.get("rx") or {}
    quad = rx.get("quadraphonic")
    stereo = rx.get("stereo")
    if quad is True:
        state["audioMode"] = "quad"
    elif stereo is True:
        state["audioMode"] = "stereo"
    elif quad is False and stereo is False:
        state["audioMode"] = "mono"
    else:
        state["audioMode"] = None

    state["connected"] = True
    return True


def _decode_levels(
    state: dict[str, Any],
    data: bytes,
    tx_last_seen: list[float | None],
    tx_identity_cache: list[dict[str, Any] | None],
    now: float,
) -> bool:
    if len(data) < 10:
        return False
    scan = _scan(data)
    matched = False
    for index in range(4):
        base = scan[f"tx{index + 1}"]
        if base is None:
            continue
        node = f"tx{index + 1}"
        if state.get(node) is None:
            state[node] = _empty_node("txi")
        # A level push is positive evidence that this transmitter is active.
        # Restore its last identity metadata if a partial status heartbeat
        # temporarily removed its state slot.
        _restore_tx_identity(state, node, tx_identity_cache[index])
        tx_last_seen[index] = now
        _read_node(state, node, data, 0x05, base)
        matched = True
    if matched:
        state["connected"] = True
    return matched


class Mini2SDecoder:
    """Incremental state decoder for identity, status and level frames."""

    def __init__(self) -> None:
        self.state = empty_state()
        self._tx_last_seen: list[float | None] = [None, None, None, None]
        self._tx_identity_cache: list[dict[str, Any] | None] = [None, None, None, None]

    def reset(self) -> None:
        self.state = empty_state()
        self._tx_last_seen = [None, None, None, None]
        self._tx_identity_cache = [None, None, None, None]

    def decode(self, frame: bytes, *, now: float | None = None) -> dict[str, Any] | None:
        if len(frame) < 15 or frame[0] != 0x55:
            return None
        if frame[9] != 0x5B or frame[10] != 0x03:
            return None
        data = frame[11:-2]
        if len(data) < 4:
            return None
        frame_type = data[3]
        observed_at = time.monotonic() if now is None else float(now)
        if frame_type == 0x01:
            # Identity frames are authoritative when they contain a TX, but a
            # receiver can briefly emit a partial identity list while the radio
            # link is settling. Preserve the last complete TX state for a
            # bounded grace period instead of instantly blanking its card.
            previous_tx = [
                deepcopy(self.state.get(f"tx{index + 1}"))
                for index in range(4)
            ]
            changed = _decode_identity(self.state, frame)
            if changed:
                for index in range(4):
                    node_name = f"tx{index + 1}"
                    node = self.state.get(node_name)
                    if node is not None:
                        self._tx_identity_cache[index] = {
                            key: node.get(key)
                            for key in ("deviceName", "firmwareVersion", "serialNumber", "addressSuffix")
                        }
                        self._tx_last_seen[index] = observed_at
                    else:
                        last_seen = self._tx_last_seen[index]
                        cached = self._tx_identity_cache[index]
                        age = observed_at - last_seen if last_seen is not None else float("inf")
                        if cached and previous_tx[index] and age < TX_STALE_AFTER_SECONDS:
                            self.state[node_name] = previous_tx[index]
                        else:
                            self._tx_identity_cache[index] = None
                            self._tx_last_seen[index] = None
        elif frame_type == 0x03:
            changed = _decode_status(
                self.state, data, self._tx_last_seen, self._tx_identity_cache, observed_at
            )
            if changed:
                # Explicit Mini 2S receiver flags are decoded from status slots.
                if len(frame) >= 54:
                    rx_flags = frame[21]
                    self.state["rx"]["batteryLevel"] = (rx_flags >> 5) & 0x07
                    self.state["rx"]["charging"] = bool(rx_flags & 0x10)
                    self.state["rx"]["autoOff"] = bool(rx_flags & 0x01)
                    self.state["rx"]["receiverOnOffWithCamera"] = bool(frame[20] & 0x80)
                    rx_extra = frame[48] if len(frame) > 48 else 0
                    self.state["rx"]["safetyTrack"] = bool(rx_extra & 0x40)
                    self.state["rx"]["plugFreeExternalSpeaker"] = bool(rx_extra & 0x02)
                    self.state["rx"]["clippingControl"] = bool(rx_extra & 0x10)
                self._decode_shared_tx_extras(frame)
        elif frame_type == 0x05:
            changed = _decode_levels(
                self.state, data, self._tx_last_seen, self._tx_identity_cache, observed_at
            )
        else:
            changed = False
        return deepcopy(self.state) if changed else None

    def _decode_shared_tx_extras(self, frame: bytes) -> None:
        if len(frame) < 54:
            return
        data = frame[11:-2]
        scan = _scan(data)
        # The reference implementation reads shared TX settings from the
        # lowest-address connected transmitter (TX1 before TX2, etc.), even
        # if status slots arrive in a different wire order.
        first_payload_offset = next(
            (scan[f"tx{index + 1}"] for index in range(4) if scan[f"tx{index + 1}"] is not None),
            None,
        )
        if first_payload_offset is None:
            # Receiver-only status frames do not necessarily mean every TX
            # vanished. Preserve the last confirmed shared TX settings until
            # the presence debounce in _decode_status expires.
            return
        base = 11 + first_payload_offset
        if base + 12 >= len(frame):
            return
        flags = frame[base + 6]
        flags2 = frame[base + 7]
        shared = self.state.get("tx") or _empty_node("tx")
        shared["noiseCancellationStrong"] = bool(flags & 0x20)
        shared["noiseCancellation"] = bool(flags2 & 0x01)
        shared["noiseCancellationViaButton"] = bool(flags & 0x80)
        shared["autoOff"] = bool(flags & 0x10)
        shared["micLedOff"] = bool(flags & 0x02)
        shared["lowCut"] = bool(frame[base + 9] & 0x20)
        shared["clippingControl"] = bool(frame[base + 8] & 0x04)
        shared["loudnessBalance"] = bool(frame[base + 11] & 0x80)
        self.state["tx"] = shared

    def expire_stale(self, *, now: float | None = None) -> dict[str, Any] | None:
        """Clear TX slots whose telemetry has been absent for the debounce window.

        The worker calls this on every USB read cycle, including cycles with no
        incoming bytes. This makes the on-receiver LEDs and the UI go dark even
        when a powered-off transmitter stops sending frames altogether.
        Cached identity is deliberately retained: a later level/status push can
        restore a previously verified TX identity without weakening command
        identity checks.
        """
        observed_at = time.monotonic() if now is None else float(now)
        changed = False
        for index, last_seen in enumerate(self._tx_last_seen):
            node = f"tx{index + 1}"
            if (
                last_seen is not None
                and self.state.get(node) is not None
                and observed_at - last_seen >= TX_STALE_AFTER_SECONDS
            ):
                self.state[node] = None
                changed = True

        if changed and not any(self.state.get(f"tx{index}") is not None for index in range(1, 5)):
            self.state["tx"] = None
        return deepcopy(self.state) if changed else None

    def snapshot(self) -> dict[str, Any]:
        return deepcopy(self.state)
