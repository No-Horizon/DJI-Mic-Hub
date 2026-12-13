from __future__ import annotations

from dji_mic_hub.protocol.crc import crc8, crc16


def make_frame(data: bytes) -> bytes:
    size = 11 + len(data) + 2
    frame = bytearray(size)
    frame[0] = 0x55
    frame[1:3] = bytes((size & 0xFF, 0x04 | ((size >> 8) & 0x03)))
    frame[3] = crc8(frame[:3])
    frame[4:6] = b"\x02\x5A"
    frame[8] = 0x40
    frame[9] = 0x5B
    frame[10] = 0x03
    frame[11:11 + len(data)] = data
    frame[-2:] = crc16(frame[:-2]).to_bytes(2, "little")
    return bytes(frame)


def make_identity_frame(tx_names: dict[int, str] | None = None) -> bytes:
    if tx_names is None:
        tx_names = {1: "DJI Mic Mini 2S Transmitter"}
    data = bytearray(45)
    data[0] = 0x03  # V2 heartbeat marker
    data[3] = 0x01
    data[9:13] = bytes((1, 2, 3, 4))
    data[13:27] = b"RX-SERIAL-0001"[:14]
    data[33:39] = b"A1B2C3"
    rx_name = b"DJI Mic Mini 2S"
    data[44] = len(rx_name)
    data.extend(rx_name)
    for number, name in tx_names.items():
        encoded = name.encode("utf-8")
        record = bytearray(42 + len(encoded))
        record[0] = 0x01
        record[1] = {1: 0x01, 2: 0x02, 3: 0x04, 4: 0x08}[number]
        record[6:10] = bytes((5, 6, 7, 8))
        record[10:24] = f"TX{number}-SERIAL".encode().ljust(14, b"\0")
        record[30:36] = f"T{number}A2B".encode()[:6].ljust(6, b"\0")
        record[41] = len(encoded)
        record[42:] = encoded
        data.extend(record)
    return make_frame(bytes(data))


def make_status_frame(tx_numbers: tuple[int, ...] = (1, 2, 3, 4)) -> bytes:
    data = bytearray(41 + 32 * len(tx_numbers))
    data[3] = 0x03
    data[9] = 0x80  # receiver follows camera
    data[10] = (1 << 5) | 0x01  # RX battery gauge and Auto Off
    data[37] = 0x40 | 0x10 | 0x02  # Safety Track, clipping, Plug-Free
    for pos, number in enumerate(tx_numbers):
        base = 41 + pos * 32
        data[base] = 0x02
        data[base + 1] = {1: 0x01, 2: 0x02, 3: 0x04, 4: 0x08}[number]
        data[base + 6] = 0x20 if number == 1 else 0x00  # strong NC on the lowest-address TX
        data[base + 7] = (2 << 2) | (0x01 if number == 1 else 0x00)  # battery gauge 2, NC enabled on TX1
        data[base + 9] = 0x10 | 0x08  # REC and 32-bit float
        data[base + 11] = 0x10 | 0x08  # low power auto record, loop recording
        data[base + 13] = (number - 3) & 0xFF  # signed dB: -2, -1, 0, +1
        data[base + 14:base + 16] = (3600).to_bytes(2, "little")
        data[base + 16:base + 18] = (1800).to_bytes(2, "little")
        data[base + 31] = 0x10 | 0x20  # startup auto recording 2S + with RX
    return make_frame(bytes(data))


def make_status_frame_without_tx() -> bytes:
    """Make a valid receiver-only 0x03 heartbeat with no TX slots."""
    data = bytearray(41)
    data[3] = 0x03
    data[9] = 0x80  # receiver follows camera
    data[10] = (1 << 5) | 0x01
    data[37] = 0x40 | 0x10 | 0x02
    return make_frame(bytes(data))


def make_levels_frame(tx_numbers: tuple[int, ...] = (1, 2, 3, 4)) -> bytes:
    data = bytearray(3 + 7 * len(tx_numbers))
    data[3] = 0x05
    for pos, number in enumerate(tx_numbers):
        base = 3 + pos * 7
        data[base] = 0x05
        data[base + 1] = {1: 0x01, 2: 0x02, 3: 0x04, 4: 0x08}[number]
        data[base + 6] = number * 20
    return make_frame(bytes(data))
