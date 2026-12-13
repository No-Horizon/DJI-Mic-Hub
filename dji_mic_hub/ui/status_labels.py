"""Pure formatters for transmitter status shown in the UI."""

from __future__ import annotations

from typing import Any


def noise_cancellation_label(shared_tx_state: dict[str, Any] | None) -> str:
    """Return the confirmed receiver-reported, group-wide NC mode."""
    shared = shared_tx_state or {}
    enabled = shared.get("noiseCancellation")
    strong = shared.get("noiseCancellationStrong")

    if not isinstance(enabled, bool):
        return "—"
    if not enabled:
        return "Off"
    if not isinstance(strong, bool):
        return "—"
    return "Strong" if strong else "Basic"


def voice_tone_label(tx_state: dict[str, Any] | None) -> str:
    """Return the tone read back from this specific transmitter's status."""
    tx = tx_state or {}
    rich = tx.get("voiceToneRich")
    bright = tx.get("voiceToneBright")
    if not isinstance(rich, bool) or not isinstance(bright, bool):
        return "—"
    if bright:
        return "Bright"
    if rich:
        return "Rich"
    return "Standard"
