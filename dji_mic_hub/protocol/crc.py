"""CRC routines used by the DJI Mic Mini 2S DUML frames.

The lookup tables and initial values are kept explicit so the implementation
can be tested independently from USB hardware.
"""

from __future__ import annotations


def _build_table(poly: int) -> tuple[int, ...]:
    table: list[int] = []
    for value in range(256):
        crc = value
        for _ in range(8):
            crc = (crc >> 1) ^ (-(crc & 1) & poly)
        table.append(crc & 0xFFFF)
    return tuple(table)


_CRC8_TABLE = _build_table(0x8C)
_CRC16_TABLE = _build_table(0x8408)


def crc8(data: bytes | bytearray | memoryview) -> int:
    """Return DJI's CRC-8 (init 0x77, reflected polynomial 0x8C)."""
    value = 0x77
    for byte in data:
        value = _CRC8_TABLE[(value ^ byte) & 0xFF] & 0xFF
    return value


def crc16(data: bytes | bytearray | memoryview) -> int:
    """Return DJI's CRC-16 (init 0x3692, reflected polynomial 0x8408)."""
    value = 0x3692
    for byte in data:
        value = ((value >> 8) ^ _CRC16_TABLE[(value ^ byte) & 0xFF]) & 0xFFFF
    return value
