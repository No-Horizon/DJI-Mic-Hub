"""Data-driven decoder and command rules for DJI Mic Mini 2S.

The offsets and wire command identifiers follow the public dji-mic-mo Python
CLI reference and are cross-checked against the stable 1.1.3 protocol model.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable

Reader = Callable[[bytes, int], object]
Encoder = Callable[[object], int | None]


def read_version(buf: bytes, off: int) -> str:
    return ".".join(f"{b:02d}" for b in reversed(buf[off : off + 4]))


def read_fixed_string(size: int) -> Reader:
    def _read(buf: bytes, off: int) -> str:
        return buf[off : off + size].split(b"\0", 1)[0].decode("utf-8", "replace").strip()
    return _read


def read_variable_string(buf: bytes, off: int) -> str:
    if off <= 0:
        return ""
    length = buf[off - 1]
    return buf[off : off + length].split(b"\0", 1)[0].decode("utf-8", "replace").strip()


def read_f16(buf: bytes, off: int) -> float:
    return int.from_bytes(buf[off : off + 2], "little") / 10.0


def read_i8(buf: bytes, off: int) -> int:
    value = buf[off]
    return value - 256 if value >= 128 else value


def read_u8(buf: bytes, off: int) -> int:
    return buf[off]


def read_bits(shift: int, mask: int) -> Reader:
    return lambda buf, off: (buf[off] >> shift) & mask


def read_bit(mask: int) -> Reader:
    return lambda buf, off: bool(buf[off] & mask)


def encode_bool_1(value: object) -> int | None:
    if value is True:
        return 1
    if value is False:
        return 0
    return None


def encode_bool_2(value: object) -> int | None:
    if value is True:
        return 2
    if value is False:
        return 0
    return None


def encode_bool_4(value: object) -> int | None:
    if value is True:
        return 4
    if value is False:
        return 0
    return None


def encode_gain_1db(value: object) -> int | None:
    if isinstance(value, bool):
        return None
    try:
        numeric = int(value)
    except (TypeError, ValueError):
        return None
    if numeric != value or not -12 <= numeric <= 12:
        return None
    return numeric & 0xFF


def encode_format(value: object) -> int | None:
    return 0x01 if value in (True, "format", "erase") else None


@dataclass(frozen=True, slots=True)
class FieldRule:
    frame_type: int
    offset: int
    reader: Reader
    command: int | None = None
    encoder: Encoder | None = None
    device_filter: str | None = None

    @property
    def writable(self) -> bool:
        return self.command is not None and self.encoder is not None


RULES: dict[str, dict[str, FieldRule]] = {
    "rx": {
        "firmwareVersion": FieldRule(0x01, 9, read_version),
        "serialNumber": FieldRule(0x01, 13, read_fixed_string(14)),
        "addressSuffix": FieldRule(0x01, 33, read_fixed_string(6)),
        "deviceName": FieldRule(0x01, 45, read_variable_string),
        "batteryLevel": FieldRule(0x03, 10, read_bits(5, 0x07), device_filter="!DJI Mic Mini 2"),
        "charging": FieldRule(0x03, 10, read_bit(0x10), device_filter="!DJI Mic Mini 2"),
        "stereo": FieldRule(0x03, 10, read_bit(0x04), 0x0008, encode_bool_2),
        "quadraphonic": FieldRule(0x03, 10, read_bit(0x08), 0x0008, encode_bool_4, "DJI Mic Mini 2S"),
        "safetyTrack": FieldRule(0x03, 37, read_bit(0x40), 0x0021, encode_bool_1),
        "clippingControl": FieldRule(0x03, 37, read_bit(0x10), 0x001E, encode_bool_1),
        "autoOff": FieldRule(0x03, 10, read_bit(0x01), 0x0010, encode_bool_1, "!DJI Mic Mini 2"),
        "receiverOnOffWithCamera": FieldRule(0x03, 9, read_bit(0x80), 0x0020, encode_bool_1, "!DJI Mic Mini 2"),
        "plugFreeExternalSpeaker": FieldRule(0x03, 37, read_bit(0x02), 0x0023, encode_bool_1),
    },
    "tx": {
        "noiseCancellation": FieldRule(0x03, 7, read_bit(0x01), 0x0038, encode_bool_1, "-DJI Mic Mini 2"),
        "noiseCancellationStrong": FieldRule(0x03, 6, read_bit(0x20), 0x0037, encode_bool_1, "-DJI Mic Mini 2"),
        "noiseCancellationViaButton": FieldRule(0x03, 6, read_bit(0x80), 0x000F, encode_bool_1, "!DJI Mic Mini 2"),
        "lowCut": FieldRule(0x03, 9, read_bit(0x20), 0x0003, encode_bool_1),
        "clippingControl": FieldRule(0x03, 8, read_bit(0x04), 0x0024, encode_bool_1),
        "loudnessBalance": FieldRule(0x03, 11, read_bit(0x80), 0x002C, encode_bool_2),
        "autoOff": FieldRule(0x03, 6, read_bit(0x10), 0x0010, encode_bool_1),
        "micLedOff": FieldRule(0x03, 6, read_bit(0x02), 0x000A, encode_bool_2),
        # On the tested Mini 2S USB receiver session, vibration read-back and
        # effect are mirrored across the connected transmitter group.
        "vibration": FieldRule(0x03, 9, read_bit(0x01), 0x0004, encode_bool_1, "DJI Mic Mini 2S"),
    },
    "txi": {
        "firmwareVersion": FieldRule(0x01, 6, read_version),
        "serialNumber": FieldRule(0x01, 10, read_fixed_string(14)),
        "addressSuffix": FieldRule(0x01, 30, read_fixed_string(6)),
        "deviceName": FieldRule(0x01, 42, read_variable_string),
        "batteryLevel": FieldRule(0x03, 7, read_bits(2, 0x07)),
        "charging": FieldRule(0x03, 7, read_bit(0x02)),
        "inputLevel": FieldRule(0x05, 6, read_u8),
        "recordingTimeTotal": FieldRule(0x03, 14, read_f16, device_filter="DJI Mic Mini 2S"),
        "recordingTimeRemaining": FieldRule(0x03, 16, read_f16, device_filter="DJI Mic Mini 2S"),
        "rec": FieldRule(0x03, 9, read_bit(0x10), 0x0002, encode_bool_1, "DJI Mic Mini 2S"),
        "transmitterGain": FieldRule(0x03, 13, read_i8, 0x0039, encode_gain_1db, "DJI Mic Mini 2S"),
        "voiceToneRich": FieldRule(0x03, 9, read_bit(0x40), 0x0029, encode_bool_1, "!DJI Mic Mini"),
        "voiceToneBright": FieldRule(0x03, 9, read_bit(0x80), 0x0029, encode_bool_2, "!DJI Mic Mini"),
        "fileOptionEditedFile": FieldRule(0x03, 31, read_bit(0x80), 0x003D, encode_bool_2, "DJI Mic Mini 2S"),
        "float32Recording": FieldRule(0x03, 9, read_bit(0x08), 0x000C, encode_bool_1, "DJI Mic Mini 2S"),
        "startupAutoRecording1": FieldRule(0x03, 8, read_bit(0x80), 0x002E, encode_bool_1, "DJI Mic Mini 2S"),
        "startupAutoRecording2s": FieldRule(0x03, 31, read_bit(0x10), 0x003E, encode_bool_1, "DJI Mic Mini 2S"),
        "autoRecordingWithReceiver": FieldRule(0x03, 31, read_bit(0x20), 0x003E, encode_bool_2, "DJI Mic Mini 2S"),
        "lowPowerAutoRecording": FieldRule(0x03, 11, read_bit(0x10), 0x002B, encode_bool_1, "DJI Mic Mini 2S"),
        "loopRecording": FieldRule(0x03, 11, read_bit(0x08), 0x002A, encode_bool_1, "DJI Mic Mini 2S"),
        "recStop": FieldRule(0x03, 11, read_bit(0x20), 0x000B, encode_bool_1, "DJI Mic Mini 2S"),
        # Keep individual read-back for telemetry; Mini 2S RX exposes this as
        # one mirrored group setting in the tested USB mode.
        "vibration": FieldRule(0x03, 9, read_bit(0x01)),
    },
}

NODE_ADDRESSES = {"rx": 0x0000, "tx": 0xFFFF, "tx1": 0x0001, "tx2": 0x0002, "tx3": 0x0004, "tx4": 0x0008}


def rule_applies(rule: FieldRule, device_name: str | None, *, for_write: bool = False) -> bool:
    """Check optional product-name guards used by the reference protocol."""
    name_filter = rule.device_filter
    if name_filter is None:
        return True
    if device_name is None:
        return False
    if name_filter.startswith(("!", "-")):
        return device_name != name_filter[1:]
    if name_filter.startswith("+"):
        return device_name == name_filter[1:]
    return device_name == name_filter
