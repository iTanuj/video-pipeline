"""The voice timing cache must follow the provider settings, not just the text."""

from studio.voice.kokoro import KokoroProvider
from studio.voice_cmd import _voice_hash

SCRIPT = {"lines": [{"id": "L01", "text": "Water gets in.", "block": "A1"}]}


def test_different_speed_gives_a_different_hash():
    slow = _voice_hash(SCRIPT, "kokoro", "af_heart", {"speed": 0.9})
    normal = _voice_hash(SCRIPT, "kokoro", "af_heart", {"speed": 1.0})
    assert slow != normal


def test_same_settings_give_the_same_hash():
    a = _voice_hash(SCRIPT, "kokoro", "af_heart", {"speed": 0.9, "mode": "paragraph"})
    b = _voice_hash(SCRIPT, "kokoro", "af_heart", {"speed": 0.9, "mode": "paragraph"})
    assert a == b


def test_pause_before_beats_the_previous_blocks_pause_after():
    provider = KokoroProvider()
    segments = [
        {"id": "a", "text": "one.", "block": "A", "pause_after": 0.65},
        {"id": "b", "text": "two.", "block": "B", "pause_before": 1.1},
    ]
    gap = provider._gap_after([[0], [1]], 0, segments, ["one.", "two."])
    assert gap == 1.1
