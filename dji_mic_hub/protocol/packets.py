"""DUML frame extraction and command packet construction."""

from __future__ import annotations

from datetime import datetime
from typing import Iterable

from .crc import crc8, crc16

MIN_FRAME_SIZE = 13
MAX_FRAME_SIZE = 1023


def take_frames(buffer: bytearray) -> list[bytes]:
    """Extract complete CRC-valid frames from *buffer* in place.

    Invalid bytes are skipped until a valid 0x55 header is found. Incomplete
    frames remain in the buffer for the next USB read.
    """
    frames: list[bytes] = []
    offset = 0
    size = len(buffer)
    while offset < size:
        marker = buffer.find(0x55, offset)
        if marker < 0:
            offset = size
            break
        offset = marker
        if size - offset < 4:
            break
        if crc8(buffer[offset : offset + 3]) != buffer[offset + 3]:
            offset += 1
            continue
        header = int.from_bytes(buffer[offset + 1 : offset + 3], "little")
        frame_size = header & 0x03FF
        if frame_size < MIN_FRAME_SIZE or frame_size > MAX_FRAME_SIZE:
            offset += 1
            continue
        if size - offset < frame_size:
            break
        frame = bytes(buffer[offset : offset + frame_size])
        expected = int.from_bytes(frame[-2:], "little")
        if crc16(frame[:-2]) != expected:
            offset += 1
            continue
        frames.append(frame)
        offset += frame_size

    if offset:
        del buffer[:offset]
    return frames


def build_setting_packet(seq: int, target: int, command: int, value: int) -> bytes:
    """Build the 22-byte v2 target-addressed setting command."""
    if not 0 <= target <= 0xFFFF:
        raise ValueError("target must fit into uint16")
    if not 0 <= command <= 0xFFFF:
        raise ValueError("command must fit into uint16")
    if not 0 <= value <= 0xFF:
        raise ValueError("value must fit into uint8")
    packet = bytearray(22)
    packet[0] = 0x55
    packet[1:3] = bytes((0x16, 0x04))
    packet[3] = crc8(packet[:3])
    packet[4:6] = bytes((0x02, 0x5A))
    packet[6:8] = int(seq & 0xFFFF).to_bytes(2, "little")
    packet[8:20] = bytes((
        0x40, 0x5B, 0x01, 0x02,
        target & 0xFF, (target >> 8) & 0xFF,
        0x00, 0x00,
        command & 0xFF, (command >> 8) & 0xFF,
        0x01, value,
    ))
    packet[20:22] = crc16(packet[:20]).to_bytes(2, "little")
    return bytes(packet)


def build_time_sync_packet(seq: int, when: datetime | None = None) -> bytes:
    """Build the 29-byte Mini 2S receiver clock synchronization packet."""
    when = when or datetime.now()
    packet = bytearray(29)
    packet[0] = 0x55
    packet[1:3] = bytes((0x1D, 0x04))
    packet[3] = crc8(packet[:3])
    packet[4:6] = bytes((0x02, 0x5A))
    packet[6:8] = int(seq & 0xFFFF).to_bytes(2, "little")
    packet[8:27] = bytes((
        0x40, 0x5B, 0x01, 0x02,
        0x00, 0x00, 0x00, 0x00,
        0x33, 0x00, 0x08, 0x09,
        when.year % 100, when.month, when.day,
        when.hour, when.minute, when.second, 0x00,
    ))
    packet[27:29] = crc16(packet[:27]).to_bytes(2, "little")
    return bytes(packet)


def heartbeat_dialect(frame: bytes) -> int | None:
    """Return protocol dialect (1 or 2) for supported heartbeat frames."""
    if len(frame) < 15 or frame[0] != 0x55:
        return None
    if frame[9] != 0x5B or frame[10] != 0x03:
        return None
    # The Mini 2S V2 heartbeat marker is byte 11 == 0x03.
    if frame[11] == 0x03:
        return 2
    return 1
