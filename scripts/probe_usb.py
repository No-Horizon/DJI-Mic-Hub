"""Read-only smoke test for the Mini 2S USB acquisition and DUML receive path."""

from __future__ import annotations

import sys
import time

from dji_mic_hub.protocol.mini2s import Mini2SDecoder
from dji_mic_hub.protocol.packets import take_frames
from dji_mic_hub.transport.usb_backend import ClaimedMini2S, find_supported_devices


def log(message: str) -> None:
    print(message, flush=True)


def main() -> int:
    log("DJI Mic Hub — read-only USB probe")
    devices = find_supported_devices(on_diagnostic=log)
    if not devices:
        log("FAIL: no DJI VID/PID candidate found.")
        return 2

    info = devices[0]
    log(f"Opening candidate {info.label}; no settings will be sent.")
    session = ClaimedMini2S(info.device, on_diagnostic=log)
    decoder = Mini2SDecoder()
    buffer = bytearray()
    valid_frames = 0
    decoded_updates = 0
    deadline = time.monotonic() + 8.0

    try:
        session.open()
        log("PASS: interface acquired. Reading only from endpoint 0x84 for up to 8 seconds.")
        while time.monotonic() < deadline and valid_frames < 8:
            try:
                chunk = session.read(1024, timeout=250)
            except Exception as exc:
                try:
                    import usb.core
                    if isinstance(exc, usb.core.USBTimeoutError):
                        continue
                except Exception:
                    pass
                raise
            if not chunk:
                continue
            buffer.extend(chunk)
            for frame in take_frames(buffer):
                valid_frames += 1
                payload_type = frame[14] if len(frame) > 14 else None
                snapshot = decoder.decode(frame)
                if snapshot is not None:
                    decoded_updates += 1
                log(
                    f"RX frame #{valid_frames}: {len(frame)} bytes; "
                    f"payload={('0x%02X' % payload_type) if payload_type is not None else 'unknown'}; "
                    f"decoder={'updated' if snapshot is not None else 'ignored'}."
                )
                if snapshot is not None:
                    rx = snapshot.get("rx") or {}
                    tx_names = [
                        (snapshot.get(f"tx{index}") or {}).get("deviceName")
                        for index in range(1, 5)
                    ]
                    log(f"  RX identity: {rx.get('deviceName') or 'not received yet'}")
                    log("  TX identities: " + ", ".join(name or "not identified" for name in tx_names))
                if valid_frames >= 8:
                    break
    finally:
        session.close()

    if valid_frames == 0:
        log("FAIL: USB interface opened, but no CRC-valid DUML frames were received.")
        return 3
    log(f"PASS: received {valid_frames} CRC-valid frame(s); decoder updates: {decoded_updates}.")
    log("No settings, recording commands or destructive operations were sent.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
