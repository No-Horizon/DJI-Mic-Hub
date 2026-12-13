"""High-level conversion from UI/config settings to DUML packets."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from .packets import build_setting_packet, build_time_sync_packet
from .rules import NODE_ADDRESSES, RULES, rule_applies


@dataclass(frozen=True, slots=True)
class CommandRequest:
    node: str
    key: str
    value: object
    description: str = ""


FORMAT_COMMAND = 0x0007


def _node_product_name(state: dict[str, Any], node: str) -> str | None:
    if node in ("rx", "tx"):
        return state.get("rx", {}).get("deviceName")
    return (state.get(node) or {}).get("deviceName")


def build_request_packet(
    state: dict[str, Any], seq: int, request: CommandRequest
) -> bytes:
    if request.node not in NODE_ADDRESSES:
        raise ValueError(f"unknown device node: {request.node}")
    if _node_product_name(state, "rx") != "DJI Mic Mini 2S":
        raise ValueError("commands are allowed only after DJI Mic Mini 2S identity is confirmed")

    if request.key == "format-recordings":
        if request.node not in ("tx1", "tx2", "tx3", "tx4"):
            raise ValueError("format-recordings must target one transmitter")
        if _node_product_name(state, "rx") != "DJI Mic Mini 2S":
            raise ValueError("format-recordings is allowed only for a confirmed DJI Mic Mini 2S receiver")
        if _node_product_name(state, request.node) != "DJI Mic Mini 2S":
            raise ValueError("format-recordings must target a connected Mini 2S transmitter")
        wire_value = 0x01 if request.value in (True, "format", "erase") else None
        command_id = FORMAT_COMMAND
    else:
        rule_node = "txi" if request.node.startswith("tx") and request.node != "tx" else request.node
        rule = RULES.get(rule_node, {}).get(request.key)
        if rule is None or not rule.writable:
            raise ValueError(f"setting is not writable: {request.node}.{request.key}")
        if not rule_applies(rule, _node_product_name(state, request.node), for_write=True):
            raise ValueError(f"setting is not applicable to this device: {request.key}")
        wire_value = rule.encoder(request.value) if rule.encoder else None
        command_id = rule.command

    if wire_value is None:
        raise ValueError(f"invalid value for {request.node}.{request.key}: {request.value!r}")
    return build_setting_packet(seq, NODE_ADDRESSES[request.node], int(command_id), int(wire_value))


def build_audio_mode_packet(seq: int, mode: str) -> bytes:
    values = {"mono": 0x00, "stereo": 0x02, "quad": 0x04, "4ch": 0x04}
    try:
        value = values[mode.strip().lower()]
    except KeyError as exc:
        raise ValueError(f"unsupported audio mode: {mode}") from exc
    return build_setting_packet(seq, 0x0000, 0x0008, value)


def build_voice_tone_requests(tx_index: int, tone: str) -> list[CommandRequest]:
    if tx_index not in range(4):
        raise ValueError("TX index must be 0..3")
    tone = tone.lower()
    if tone not in ("standard", "rich", "bright"):
        raise ValueError("voice tone must be standard, rich or bright")
    node = f"tx{tx_index + 1}"
    return [
        CommandRequest(node, "voiceToneRich", tone == "rich", f"{node}: Voice Tone {tone}"),
        CommandRequest(node, "voiceToneBright", tone == "bright", f"{node}: Voice Tone {tone}"),
    ]


def build_noise_mode_requests(mode: str) -> list[CommandRequest]:
    mode = mode.lower()
    if mode not in ("off", "basic", "strong"):
        raise ValueError("noise cancellation must be off, basic or strong")
    enabled = mode != "off"
    strong = mode == "strong"
    return [
        CommandRequest("tx", "noiseCancellation", enabled, f"Noise cancellation: {mode}"),
        CommandRequest("tx", "noiseCancellationStrong", strong, f"Noise cancellation strength: {mode}"),
    ]


def build_configuration_requests(config: dict[str, Any]) -> list[CommandRequest | tuple[str, str]]:
    """Translate the dji-mic-mo JSON shape into ordered setting requests.

    Special tuple ``("__audio_mode__", mode)`` is emitted for a single
    receiver channel-mode command. The destructive format operation is
    intentionally not accepted in bulk JSON import.
    """
    if not isinstance(config, dict):
        raise ValueError("configuration root must be a JSON object")
    requests: list[CommandRequest | tuple[str, str]] = []
    rx = config.get("rx")
    if isinstance(rx, dict):
        if "quadraphonic" in rx and rx.get("quadraphonic") is True:
            requests.append(("__audio_mode__", "quad"))
        elif "stereo" in rx:
            requests.append(("__audio_mode__", "stereo" if rx.get("stereo") else "mono"))
        for key in ("safetyTrack", "clippingControl", "autoOff", "receiverOnOffWithCamera", "plugFreeExternalSpeaker"):
            if key in rx:
                requests.append(CommandRequest("rx", key, rx[key]))
    tx_global = config.get("tx")
    if isinstance(tx_global, dict):
        for key in RULES["tx"]:
            if key in tx_global:
                requests.append(CommandRequest("tx", key, tx_global[key]))
    for index in range(1, 5):
        node = f"tx{index}"
        values = config.get(node)
        if not isinstance(values, dict):
            continue
        if "format-recordings" in values or "formatRecordings" in values:
            raise ValueError("formatting memory is not allowed in JSON import; use the protected Format action")
        for key in RULES["txi"]:
            if key in values and RULES["txi"][key].writable:
                requests.append(CommandRequest(node, key, values[key]))
    return requests
