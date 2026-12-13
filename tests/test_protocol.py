from __future__ import annotations

from datetime import datetime

import pytest

from dji_mic_hub.protocol.commands import (
    CommandRequest,
    build_audio_mode_packet,
    build_configuration_requests,
    build_noise_mode_requests,
    build_request_packet,
    build_voice_tone_requests,
)
from dji_mic_hub.protocol.crc import crc8, crc16
from dji_mic_hub.protocol.mini2s import Mini2SDecoder
from dji_mic_hub.protocol.packets import (
    build_setting_packet,
    build_time_sync_packet,
    heartbeat_dialect,
    take_frames,
)
from tests.helpers import make_frame, make_identity_frame, make_levels_frame, make_status_frame, make_status_frame_without_tx


def test_crc_functions_are_stable_and_deterministic():
    payload = b"DJI Mic Mini 2S"
    assert crc8(payload) == crc8(payload)
    assert crc16(payload) == crc16(payload)
    assert 0 <= crc8(payload) <= 0xFF
    assert 0 <= crc16(payload) <= 0xFFFF



def test_crc_lookup_tables_match_bitwise_reference_for_many_payloads():
    from dji_mic_hub.protocol.crc import crc8, crc16

    def reference(data: bytes, initial: int, polynomial: int, width: int) -> int:
        value = initial
        mask = (1 << width) - 1
        for byte in data:
            value ^= byte
            for _ in range(8):
                value = (value >> 1) ^ (polynomial if value & 1 else 0)
            value &= mask
        return value

    samples = [b"", b"DJI Mic Mini 2S", bytes(range(256)), bytes(reversed(range(256)))]
    for payload in samples:
        assert crc8(payload) == reference(payload, 0x77, 0x8C, 8)
        assert crc16(payload) == reference(payload, 0x3692, 0x8408, 16)

def test_setting_packet_layout_and_checksums():
    packet = build_setting_packet(0x1234, 0x0004, 0x0039, 0xFE)
    assert len(packet) == 22
    assert packet[0] == 0x55
    assert packet[3] == crc8(packet[:3])
    assert int.from_bytes(packet[-2:], "little") == crc16(packet[:-2])
    assert packet[12:14] == b"\x04\x00"
    assert packet[16:18] == b"\x39\x00"
    assert packet[19] == 0xFE


def test_time_sync_packet_layout_and_checksums():
    packet = build_time_sync_packet(1, datetime(2026, 12, 11, 12, 34, 56))
    assert len(packet) == 29
    assert packet[3] == crc8(packet[:3])
    assert int.from_bytes(packet[-2:], "little") == crc16(packet[:-2])
    assert packet[20:26] == bytes((26, 12, 11, 12, 34, 56))


def test_frame_extractor_handles_fragmented_and_concatenated_frames():
    first = make_setting_packet_for_test()
    second = build_audio_mode_packet(2, "quad")
    buffer = bytearray(b"garbage" + first[:7])
    assert take_frames(buffer) == []
    buffer.extend(first[7:] + second)
    frames = take_frames(buffer)
    assert frames == [first, second]
    assert buffer == bytearray()


def make_setting_packet_for_test() -> bytes:
    return build_setting_packet(3, 0x0001, 0x0039, 0x04)


def test_frame_extractor_discards_bad_crc_and_keeps_following_valid_frame():
    valid = make_setting_packet_for_test()
    corrupted = bytearray(valid)
    corrupted[-3] ^= 0x80
    buffer = bytearray(corrupted + valid)
    assert take_frames(buffer) == [valid]
    assert buffer == bytearray()


def test_identity_decoder_finds_four_one_hot_transmitters():
    decoder = Mini2SDecoder()
    snapshot = decoder.decode(make_identity_frame({1: "DJI Mic Mini 2S", 2: "DJI Mic Mini 2S", 3: "DJI Mic Mini 2S", 4: "DJI Mic Mini 2S"}))
    assert snapshot is not None
    assert snapshot["rx"]["deviceName"] == "DJI Mic Mini 2S"
    assert [snapshot[f"tx{i}"]["deviceName"] for i in range(1, 5)] == ["DJI Mic Mini 2S"] * 4



def test_identity_frame_temporarily_omitting_tx_preserves_last_confirmed_state():
    decoder = Mini2SDecoder()
    first = decoder.decode(make_identity_frame({1: "DJI Mic Mini 2S"}), now=100.0)
    assert first["tx1"]["deviceName"] == "DJI Mic Mini 2S"

    partial = decoder.decode(make_identity_frame({}), now=102.0)
    assert partial is not None
    assert partial["tx1"]["deviceName"] == "DJI Mic Mini 2S"

    expired = decoder.decode(make_identity_frame({}), now=105.1)
    assert expired is not None
    assert expired["tx1"] is None


def test_receiver_only_status_heartbeat_does_not_drop_recent_transmitter():
    decoder = Mini2SDecoder()
    decoder.decode(make_identity_frame({1: "DJI Mic Mini 2S"}), now=100.0)
    snapshot = decoder.decode(make_status_frame_without_tx(), now=101.5)
    assert snapshot is not None
    assert snapshot["tx1"]["deviceName"] == "DJI Mic Mini 2S"


def test_status_decoder_reads_tx_gain_and_recording_state_for_four_transmitters():
    decoder = Mini2SDecoder()
    decoder.decode(make_identity_frame({1: "DJI Mic Mini 2S", 2: "DJI Mic Mini 2S", 3: "DJI Mic Mini 2S", 4: "DJI Mic Mini 2S"}))
    snapshot = decoder.decode(make_status_frame())
    assert snapshot is not None
    assert [snapshot[f"tx{i}"]["transmitterGain"] for i in range(1, 5)] == [-2, -1, 0, 1]
    assert all(snapshot[f"tx{i}"]["rec"] is True for i in range(1, 5))
    # Mini 2S battery telemetry is an ordinal gauge, not a percentage.
    assert snapshot["rx"]["batteryLevel"] == 1
    assert [snapshot[f"tx{i}"]["batteryLevel"] for i in range(1, 5)] == [2, 2, 2, 2]
    assert all(snapshot[f"tx{i}"]["charging"] is False for i in range(1, 5))
    assert snapshot["rx"]["safetyTrack"] is True
    assert snapshot["rx"]["plugFreeExternalSpeaker"] is True
    assert snapshot["audioMode"] in ("mono", "stereo", "quad")



def test_shared_tx_settings_use_lowest_tx_address_not_wire_slot_order():
    decoder = Mini2SDecoder()
    decoder.decode(make_identity_frame({1: "DJI Mic Mini 2S", 4: "DJI Mic Mini 2S"}))
    snapshot = decoder.decode(make_status_frame((4, 1)))
    assert snapshot is not None
    # TX4 appears first on the wire, but shared settings are read from TX1.
    assert snapshot["tx"]["noiseCancellation"] is True
    assert snapshot["tx"]["noiseCancellationStrong"] is True

def test_level_decoder_updates_all_four_tx_levels():
    decoder = Mini2SDecoder()
    decoder.decode(make_identity_frame({1: "DJI Mic Mini 2S", 2: "DJI Mic Mini 2S", 3: "DJI Mic Mini 2S", 4: "DJI Mic Mini 2S"}))
    snapshot = decoder.decode(make_levels_frame())
    assert snapshot is not None
    assert [snapshot[f"tx{i}"]["inputLevel"] for i in range(1, 5)] == [20, 40, 60, 80]


def test_transmitter_addressing_uses_one_hot_ids_for_tx3_and_tx4():
    state = {"rx": {"deviceName": "DJI Mic Mini 2S"}, "tx3": {"deviceName": "DJI Mic Mini 2S"}, "tx4": {"deviceName": "DJI Mic Mini 2S"}}
    packet3 = build_request_packet(state, 1, CommandRequest("tx3", "transmitterGain", -3))
    packet4 = build_request_packet(state, 2, CommandRequest("tx4", "transmitterGain", 3))
    assert packet3[12:14] == b"\x04\x00"
    assert packet4[12:14] == b"\x08\x00"


def test_voice_tone_expands_to_two_tx_settings():
    requests = build_voice_tone_requests(2, "bright")
    assert [(r.node, r.key, r.value) for r in requests] == [
        ("tx3", "voiceToneRich", False),
        ("tx3", "voiceToneBright", True),
    ]


def test_noise_mode_expands_to_two_broadcast_settings():
    requests = build_noise_mode_requests("strong")
    assert len(requests) == 2
    assert all(item.node == "tx" for item in requests)
    assert [item.value for item in requests] == [True, True]


def test_audio_mode_variants():
    assert build_audio_mode_packet(1, "mono")[19] == 0
    assert build_audio_mode_packet(1, "stereo")[19] == 2
    assert build_audio_mode_packet(1, "quad")[19] == 4
    with pytest.raises(ValueError):
        build_audio_mode_packet(1, "5ch")


def test_json_import_maps_rx_tx_and_four_individual_nodes():
    requests = build_configuration_requests({
        "rx": {"stereo": True, "safetyTrack": True},
        "tx": {"lowCut": True},
        "tx1": {"transmitterGain": -3},
        "tx4": {"transmitterGain": 5},
    })
    assert len(requests) == 5
    assert requests[0] == ("__audio_mode__", "stereo")
    assert requests[-1] == CommandRequest("tx4", "transmitterGain", 5)


def test_json_import_rejects_destructive_format_operation():
    with pytest.raises(ValueError, match="formatting memory"):
        build_configuration_requests({"tx2": {"formatRecordings": True}})



def test_mini2s_internal_recording_start_and_stop_are_tx_addressed():
    state = {
        "rx": {"deviceName": "DJI Mic Mini 2S"},
        "tx1": {"deviceName": "DJI Mic Mini 2S"},
        "tx2": {"deviceName": "DJI Mic Mini 2S"},
    }
    start = build_request_packet(state, 1, CommandRequest("tx1", "rec", True))
    stop = build_request_packet(state, 2, CommandRequest("tx2", "rec", False))
    lock = build_request_packet(state, 3, CommandRequest("tx2", "recStop", True))
    assert start[12:14] == b"\x01\x00"
    assert int.from_bytes(start[16:18], "little") == 0x0002
    assert start[19] == 1
    assert stop[12:14] == b"\x02\x00"
    assert int.from_bytes(stop[16:18], "little") == 0x0002
    assert stop[19] == 0
    assert lock[12:14] == b"\x02\x00"
    assert int.from_bytes(lock[16:18], "little") == 0x000B
    assert lock[19] == 1

def test_format_command_requires_connected_mini2s_transmitter():
    rx_only = {"rx": {"deviceName": "DJI Mic Mini 2S"}}
    with pytest.raises(ValueError, match="one transmitter"):
        build_request_packet(rx_only, 1, CommandRequest("rx", "format-recordings", "format"))
    with pytest.raises(ValueError, match="connected Mini 2S transmitter"):
        build_request_packet(rx_only, 1, CommandRequest("tx4", "format-recordings", "format"))

    state = {
        "rx": {"deviceName": "DJI Mic Mini 2S"},
        "tx4": {"deviceName": "DJI Mic Mini 2S"},
    }
    packet = build_request_packet(state, 1, CommandRequest("tx4", "format-recordings", "format"))
    assert packet[12:14] == b"\x08\x00"
    assert packet[16:18] == b"\x07\x00"


def test_setting_commands_reject_unconfirmed_device_identity():
    state = {
        "rx": {"deviceName": "DJI Mic 3"},
        "tx1": {"deviceName": "DJI Mic 3"},
    }
    with pytest.raises(ValueError, match="identity is confirmed"):
        build_request_packet(state, 1, CommandRequest("tx1", "transmitterGain", -3))


def test_gain_encoder_rejects_out_of_range_and_fractional_values():
    from dji_mic_hub.protocol.rules import encode_gain_1db

    assert encode_gain_1db(-12) == 0xF4
    assert encode_gain_1db(12) == 0x0C
    assert encode_gain_1db(-13) is None
    assert encode_gain_1db(13) is None
    assert encode_gain_1db(1.5) is None


def test_heartbeat_dialect_recognizes_v2_frame():
    frame = make_identity_frame({1: "TX1"})
    assert heartbeat_dialect(frame) == 2


def test_take_frames_does_not_consume_incomplete_frame():
    frame = make_setting_packet_for_test()
    buffer = bytearray(frame[:10])
    assert take_frames(buffer) == []
    assert buffer == frame[:10]


def test_usb_backend_requires_bulk_endpoints_for_mini2s():
    from types import SimpleNamespace
    from dji_mic_hub.transport.usb_backend import (
        ENDPOINT_IN, ENDPOINT_OUT, validate_bulk_endpoints,
    )

    endpoints = [
        SimpleNamespace(bEndpointAddress=ENDPOINT_IN, bmAttributes=0x02),
        SimpleNamespace(bEndpointAddress=ENDPOINT_OUT, bmAttributes=0x02),
    ]
    types = validate_bulk_endpoints(endpoints)
    assert types[ENDPOINT_IN] == 0x02
    assert types[ENDPOINT_OUT] == 0x02

    endpoints[0].bmAttributes = 0x03  # Interrupt, not bulk.
    with pytest.raises(RuntimeError, match="not USB Bulk"):
        validate_bulk_endpoints(endpoints)

    with pytest.raises(RuntimeError, match="not found"):
        validate_bulk_endpoints(endpoints[1:])


def test_worker_holds_commands_until_exact_min2s_identity_is_confirmed():
    from dji_mic_hub.transport.worker import DeviceWorker

    sent: list[bytes] = []

    class FakeSession:
        def write(self, packet: bytes) -> int:
            sent.append(packet)
            return len(packet)

    messages: list[str] = []
    worker = DeviceWorker(
        on_connection=lambda *_: None,
        on_status=lambda *_: None,
        on_log=messages.append,
        on_devices=lambda *_: None,
    )
    worker._decoder.state["rx"]["deviceName"] = "DJI Mic 3"
    worker._decoder.state["tx1"] = {"deviceName": "DJI Mic 3", "transmitterGain": 0}
    worker.send(CommandRequest("tx1", "transmitterGain", -3))
    worker._confirmed_identity = False
    worker._send_one_queued_command(FakeSession(), 100.0)
    assert sent == []
    assert worker.command_queue.qsize() == 1

    worker._decoder.state["rx"]["deviceName"] = "DJI Mic Mini 2S"
    worker._decoder.state["tx1"] = {"deviceName": "DJI Mic Mini 2S", "transmitterGain": 0}
    worker._confirmed_identity = True
    worker._send_one_queued_command(FakeSession(), 100.0)
    assert [len(packet) for packet in sent] == [29]  # clock sync is first
    assert worker.command_queue.qsize() == 1
    worker._send_one_queued_command(FakeSession(), 100.02)
    assert len(sent) == 1  # command gap enforced
    worker._send_one_queued_command(FakeSession(), 100.21)
    assert [len(packet) for packet in sent] == [29, 22]
    assert worker.command_queue.empty()
    assert len(worker._pending_confirmations) == 1
    assert any("синхронизация даты/времени" in line for line in messages)


def test_worker_preserves_safe_commands_and_discards_only_destructive_ones():
    from dji_mic_hub.transport.worker import DeviceWorker

    messages: list[str] = []
    worker = DeviceWorker(
        on_connection=lambda *_: None,
        on_status=lambda *_: None,
        on_log=messages.append,
        on_devices=lambda *_: None,
    )
    safe = CommandRequest("tx1", "transmitterGain", -3)
    dangerous = CommandRequest("tx1", "format-recordings", "format")
    worker.send(safe)
    worker.send(dangerous)
    worker._discard_destructive_commands("test disconnect")
    assert worker.command_queue.qsize() == 1
    assert worker.command_queue.get_nowait() == safe
    assert any("форматирования" in line for line in messages)


def test_real_probe_frame_decodes_as_tx1_level_push():
    # Captured read-only from the user's Mini 2S endpoint 0x84:
    # 55 17 04 38 5A 02 27 BC 00 5B 03 03 07 00 05 01 00 00 00 01 00 14 8F
    raw = bytes.fromhex(
        "55 17 04 38 5A 02 27 BC 00 5B 03 03 07 00 05 01 00 00 00 01 00 14 8F"
    )
    buffer = bytearray(raw)
    frames = take_frames(buffer)
    assert frames == [raw]
    assert buffer == bytearray()

    state = Mini2SDecoder().decode(frames[0])
    assert state is not None
    assert state["connected"] is True
    assert state["tx1"] is not None
    assert state["tx1"]["inputLevel"] == 0
    # This first packet is a level push, not the receiver identity packet.
    assert state["rx"]["deviceName"] is None


def test_worker_sends_only_one_protocol_packet_per_usb_cycle_and_throttles_commands():
    from dji_mic_hub.transport.worker import DeviceWorker

    sent: list[bytes] = []

    class FakeSession:
        def write(self, packet: bytes) -> int:
            sent.append(packet)
            return len(packet)

    messages: list[str] = []
    worker = DeviceWorker(
        on_connection=lambda *_: None,
        on_status=lambda *_: None,
        on_log=messages.append,
        on_devices=lambda *_: None,
    )
    worker._confirmed_identity = True
    worker._decoder.state["rx"]["deviceName"] = "DJI Mic Mini 2S"
    worker._decoder.state["tx1"] = {
        "deviceName": "DJI Mic Mini 2S",
        "transmitterGain": 0,
    }
    worker.send(CommandRequest("tx1", "transmitterGain", -3))
    worker.send(CommandRequest("tx1", "transmitterGain", -4))

    now = 100.0
    worker._send_one_queued_command(FakeSession(), now)
    assert len(sent) == 1 and len(sent[0]) == 29  # clock sync only
    assert worker.command_queue.qsize() == 1  # latest unsent gain replaces stale value

    worker._send_one_queued_command(FakeSession(), now + 0.01)
    assert len(sent) == 1  # command gap enforced

    worker._send_one_queued_command(FakeSession(), now + 0.21)
    assert len(sent) == 2 and len(sent[1]) == 22
    assert worker.command_queue.empty()
    assert len(worker._pending_confirmations) == 1
    assert sent[1][19] == ((-4) & 0xFF)

    worker._decoder.state["tx1"]["transmitterGain"] = -4
    worker._confirm_pending(worker._decoder.snapshot())
    assert worker._pending_confirmations == []
    assert any("ПОДТВЕРЖДЕНО" in line for line in messages)


def test_worker_does_not_send_settings_before_receiver_identity():
    from dji_mic_hub.transport.worker import DeviceWorker

    sent: list[bytes] = []

    class FakeSession:
        def write(self, packet: bytes) -> int:
            sent.append(packet)
            return len(packet)

    worker = DeviceWorker(
        on_connection=lambda *_: None,
        on_status=lambda *_: None,
        on_log=lambda *_: None,
        on_devices=lambda *_: None,
    )
    worker.send(CommandRequest("tx1", "transmitterGain", -3))
    worker._send_one_queued_command(FakeSession(), 100.0)
    assert sent == []
    assert worker.command_queue.qsize() == 1


def test_worker_preserves_safe_queued_settings_but_drops_format_command():
    from dji_mic_hub.transport.worker import DeviceWorker

    worker = DeviceWorker(
        on_connection=lambda *_: None,
        on_status=lambda *_: None,
        on_log=lambda *_: None,
        on_devices=lambda *_: None,
    )
    safe = CommandRequest("tx1", "transmitterGain", -3)
    dangerous = CommandRequest("tx1", "format-recordings", "format")
    worker.send(safe)
    worker.send(dangerous)
    worker._discard_destructive_commands("test")
    assert worker.command_queue.qsize() == 1
    assert worker.command_queue.get_nowait() == safe


def test_status_decoder_keeps_tx_online_during_transient_receiver_only_heartbeats():
    decoder = Mini2SDecoder()
    decoder.decode(make_identity_frame({1: "DJI Mic Mini 2S"}), now=10.0)
    assert decoder.snapshot()["tx1"] is not None

    # Several receiver-only frames within the debounce window must not flicker.
    for observed_at in (10.5, 11.0, 12.0, 13.5):
        decoder.decode(make_status_frame_without_tx(), now=observed_at)
        assert decoder.snapshot()["tx1"] is not None

    # Sustained receiver-only telemetry clears the slot after five seconds.
    decoder.decode(make_status_frame_without_tx(), now=15.1)
    assert decoder.snapshot()["tx1"] is None


def test_worker_tick_expiry_clears_tx_without_waiting_for_another_usb_frame():
    decoder = Mini2SDecoder()
    decoder.decode(make_identity_frame({1: "DJI Mic Mini 2S", 2: "DJI Mic Mini 2S"}), now=100.0)

    # TX1 remains active; TX2 has no telemetry from this point forward.
    decoder.decode(make_status_frame((1,)), now=104.0)
    assert decoder.snapshot()["tx1"] is not None
    assert decoder.snapshot()["tx2"] is not None  # short debounce, no flicker

    expired = decoder.expire_stale(now=105.2)
    assert expired is not None
    assert expired["tx1"] is not None
    assert expired["tx2"] is None

    all_expired = decoder.expire_stale(now=110.0)
    assert all_expired is not None
    assert all_expired["tx1"] is None and all_expired["tx2"] is None
    assert all_expired["tx"] is None
    assert decoder.expire_stale(now=111.0) is None  # no duplicate update after slots were cleared


def test_stale_expiry_clears_shared_tx_state_when_last_transmitter_goes_offline():
    decoder = Mini2SDecoder()
    decoder.decode(make_identity_frame({1: "DJI Mic Mini 2S"}), now=10.0)
    decoder.decode(make_status_frame((1,)), now=10.2)
    assert decoder.snapshot()["tx"] is not None

    expired = decoder.expire_stale(now=15.3)
    assert expired is not None
    assert expired["tx1"] is None
    assert expired["tx"] is None


def test_level_push_restores_cached_tx_identity_after_tx_stale_timeout():
    decoder = Mini2SDecoder()
    decoder.decode(make_identity_frame({1: "DJI Mic Mini 2S"}), now=10.0)
    assert decoder.snapshot()["tx1"]["deviceName"] == "DJI Mic Mini 2S"

    decoder.decode(make_status_frame_without_tx(), now=15.1)
    assert decoder.snapshot()["tx1"] is None

    # A later level push is positive activity evidence and restores the last
    # confirmed identity instead of creating an anonymous/offline TX card.
    snapshot = decoder.decode(make_levels_frame((1,)), now=15.5)
    assert snapshot is not None
    assert snapshot["tx1"]["deviceName"] == "DJI Mic Mini 2S"
    assert snapshot["tx1"]["inputLevel"] == 20



def test_transmitter_gain_command_uses_command_0x39_and_signed_db_value_for_each_tx():
    state = {
        "rx": {"deviceName": "DJI Mic Mini 2S"},
        **{f"tx{i}": {"deviceName": "DJI Mic Mini 2S"} for i in range(1, 5)},
    }
    expected_targets = {"tx1": 0x0001, "tx2": 0x0002, "tx3": 0x0004, "tx4": 0x0008}
    for node, target in expected_targets.items():
        packet = build_request_packet(state, 7, CommandRequest(node, "transmitterGain", -3))
        assert int.from_bytes(packet[12:14], "little") == target
        assert int.from_bytes(packet[16:18], "little") == 0x0039
        assert packet[19] == 0xFD
        assert int.from_bytes(packet[-2:], "little") == crc16(packet[:-2])


def test_transmitter_gain_command_requires_exactly_confirmed_tx_identity():
    state = {
        "rx": {"deviceName": "DJI Mic Mini 2S"},
        "tx1": {"deviceName": "DJI Mic 3"},
    }
    with pytest.raises(ValueError, match="not applicable"):
        build_request_packet(state, 1, CommandRequest("tx1", "transmitterGain", -3))


def test_worker_logs_exact_gain_command_and_adds_readback_confirmation():
    from dji_mic_hub.transport.worker import DeviceWorker

    messages = []
    sent = []

    class FakeSession:
        def write(self, packet: bytes) -> int:
            sent.append(packet)
            return len(packet)

    worker = DeviceWorker(
        on_connection=lambda *_: None, on_status=lambda *_: None,
        on_log=messages.append, on_devices=lambda *_: None,
    )
    worker._decoder.state["rx"]["deviceName"] = "DJI Mic Mini 2S"
    worker._decoder.state["tx2"] = {"deviceName": "DJI Mic Mini 2S", "transmitterGain": 0}
    worker._confirmed_identity = True
    worker._sync_time_before_next_config = False
    worker.send(CommandRequest("tx2", "transmitterGain", -4, "TX2 gain -4 dB"))
    worker._send_one_queued_command(FakeSession(), 100.0)
    assert len(sent) == 1
    assert int.from_bytes(sent[0][12:14], "little") == 0x0002
    assert int.from_bytes(sent[0][16:18], "little") == 0x0039
    assert sent[0][19] == 0xFC
    assert any("command=0x0039" in line and "value=0xFC" in line for line in messages)
    assert len(worker._pending_confirmations) == 1


def test_worker_recovers_stalled_out_endpoint_and_retries_once():
    from dji_mic_hub.transport.worker import DeviceWorker

    messages = []
    class FakeUsbPipeError(Exception):
        backend_error_code = -9

    class FakeSession:
        def __init__(self):
            self.clear_calls = []
            self.write_calls = 0
        def write(self, packet: bytes) -> int:
            self.write_calls += 1
            if self.write_calls == 1:
                raise FakeUsbPipeError("PIPE")
            return len(packet)
        def clear_halt(self, endpoint: int) -> None:
            self.clear_calls.append(endpoint)

    worker = DeviceWorker(
        on_connection=lambda *_: None, on_status=lambda *_: None,
        on_log=messages.append, on_devices=lambda *_: None,
    )
    session = FakeSession()
    packet = build_setting_packet(1, 1, 0x0039, 0xFD)
    written = worker._write_with_pipe_recovery(session, packet)
    assert written == len(packet)
    assert session.clear_calls == [0x04]
    assert session.write_calls == 2
    assert any("Bulk OUT 0x04 восстановлен" in line for line in messages)


def test_worker_reconnect_request_is_cooperative_and_does_not_spawn_thread():
    from dji_mic_hub.transport.worker import DeviceWorker

    worker = DeviceWorker(
        on_connection=lambda *_: None,
        on_status=lambda *_: None,
        on_log=lambda *_: None,
        on_devices=lambda *_: None,
    )
    assert not worker.is_alive()
    worker.request_reconnect("1:17")
    assert worker.reconnect_event.is_set()
    assert worker.preferred_id == "1:17"
    assert not worker.is_alive()


def test_record_stop_confirmation_uses_rec_false_readback():
    from dji_mic_hub.transport.worker import DeviceWorker

    worker = DeviceWorker(
        on_connection=lambda *args: None,
        on_status=lambda *args: None,
        on_log=lambda *args: None,
        on_devices=lambda *args: None,
    )
    request = CommandRequest("tx1", "rec", False)
    assert worker._request_value_matches({"tx1": {"rec": True}}, request) is False
    assert worker._request_value_matches({"tx1": {"rec": False}}, request) is True


def test_vibration_is_written_as_a_shared_group_setting_only():
    state = {
        "rx": {"deviceName": "DJI Mic Mini 2S"},
        "tx1": {"deviceName": "DJI Mic Mini 2S"},
        "tx2": {"deviceName": "DJI Mic Mini 2S"},
    }
    packet = build_request_packet(state, 1, CommandRequest("tx", "vibration", True))
    assert packet[12:14] == b"\xff\xff"
    assert int.from_bytes(packet[16:18], "little") == 0x0004
    assert packet[19] == 1
    with pytest.raises(ValueError, match="not writable"):
        build_request_packet(state, 2, CommandRequest("tx2", "vibration", True))
