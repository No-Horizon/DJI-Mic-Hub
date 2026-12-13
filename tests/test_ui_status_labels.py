from dji_mic_hub.ui.status_labels import (
    noise_cancellation_label,
    voice_tone_label,
)


def test_noise_cancellation_label_formats_receiver_readback():
    assert noise_cancellation_label({"noiseCancellation": False, "noiseCancellationStrong": False}) == "Off"
    assert noise_cancellation_label({"noiseCancellation": True, "noiseCancellationStrong": False}) == "Basic"
    assert noise_cancellation_label({"noiseCancellation": True, "noiseCancellationStrong": True}) == "Strong"


def test_noise_cancellation_label_keeps_incomplete_state_unknown():
    assert noise_cancellation_label(None) == "—"
    assert noise_cancellation_label({"noiseCancellation": None, "noiseCancellationStrong": True}) == "—"
    assert noise_cancellation_label({"noiseCancellation": True, "noiseCancellationStrong": None}) == "—"
    # When cancellation is off, the strength bit is irrelevant.
    assert noise_cancellation_label({"noiseCancellation": False, "noiseCancellationStrong": None}) == "Off"


def test_voice_tone_label_uses_each_transmitters_own_readback():
    assert voice_tone_label({"voiceToneRich": False, "voiceToneBright": False}) == "Standard"
    assert voice_tone_label({"voiceToneRich": True, "voiceToneBright": False}) == "Rich"
    assert voice_tone_label({"voiceToneRich": False, "voiceToneBright": True}) == "Bright"


def test_voice_tone_label_is_unknown_until_both_flags_are_read():
    assert voice_tone_label(None) == "—"
    assert voice_tone_label({"voiceToneRich": True, "voiceToneBright": None}) == "—"
    assert voice_tone_label({"voiceToneRich": None, "voiceToneBright": False}) == "—"


def test_voice_tone_label_uses_bright_as_highest_priority_if_flags_conflict():
    assert voice_tone_label({"voiceToneRich": True, "voiceToneBright": True}) == "Bright"
