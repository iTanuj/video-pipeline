"""Pronunciation map: TTS hears the override, captions keep the script (row 59).

Kokoro read "Svitko" as "S. Vitko" because misaki had no entry and spelled it
out. The map changes the text sent to the engine only: the aligner, the word
timings and the captions still carry the script's own spelling.
"""

from __future__ import annotations

import numpy as np
import pytest

from studio import pronounce
from studio.pronounce import spoken_text, unknown_names
from studio.voice.base import SAMPLE_RATE
from studio.voice.kokoro import KokoroProvider
from studio.voice_cmd import _voice_hash

SVITKO = {"Svitko": {"ipa": "svˈɪtkO", "say": "SVIT-koh"}}


class FakeTTS:
    def __init__(self) -> None:
        self.calls: list[str] = []

    def generate(self, text: str, **kwargs):
        self.calls.append(text)
        audio = np.zeros(int(0.05 * SAMPLE_RATE) + 200, dtype=np.float32)
        audio[50:150] = 0.5  # a burst so the trimmer finds an onset

        class _Result:
            pass

        result = _Result()
        result.audio = audio
        return result


def fake_align(path, text):
    return [
        {"w": token, "s": round(index * 0.2, 3), "e": round(index * 0.2 + 0.18, 3)}
        for index, token in enumerate(str(text).split())
    ]


# --- 1. whole-word replacement -----------------------------------------------
def test_possessive_keeps_its_s():
    assert spoken_text("Svitko's ticket", SVITKO, "gemini") == "SVIT-koh's ticket"
    assert spoken_text("Svitko's ticket", SVITKO, "kokoro") == "[Svitko](/svˈɪtkO/)'s ticket"


def test_a_longer_word_is_a_different_word():
    assert spoken_text("Svitkovich", SVITKO, "gemini") == "Svitkovich"


def test_surrounding_punctuation_survives():
    assert spoken_text('"Svitko," she said.', SVITKO, "elevenlabs") == '"SVIT-koh," she said.'


def test_case_is_sensitive_as_specified():
    assert spoken_text("svitko", SVITKO, "gemini") == "svitko"


def test_only_whole_words_are_replaced():
    assert spoken_text("Svitko.", SVITKO, "gemini") == "SVIT-koh."


# --- 2. per-provider syntax ---------------------------------------------------
def test_kokoro_uses_misaki_link_syntax():
    assert spoken_text("Svitko", SVITKO, "kokoro") == "[Svitko](/svˈɪtkO/)"


def test_kokoro_falls_back_to_say_without_ipa():
    assert spoken_text("Svitko", {"Svitko": {"say": "SVIT-koh"}}, "kokoro") == "SVIT-koh"


def test_api_providers_use_say():
    for provider in ("gemini", "elevenlabs"):
        assert spoken_text("Svitko", SVITKO, provider) == "SVIT-koh"


def test_api_provider_leaves_an_ipa_only_entry_alone():
    assert spoken_text("Svitko", {"Svitko": {"ipa": "svˈɪtkO"}}, "gemini") == "Svitko"


def test_unknown_provider_and_empty_map_change_nothing():
    assert spoken_text("Svitko", SVITKO, "own") == "Svitko"
    assert spoken_text("Svitko", {}, "kokoro") == "Svitko"
    assert spoken_text("Svitko", None, "kokoro") == "Svitko"


def test_captions_still_read_the_script_spelling(tmp_path):
    tts = FakeTTS()
    provider = KokoroProvider(tts=tts, align=fake_align, pronunciations=SVITKO)
    result = provider.synthesize(
        [{"id": "L15", "text": "Drew Svitko bought a ticket."}], tmp_path
    )

    assert tts.calls == ["Drew [Svitko](/svˈɪtkO/) bought a ticket."]
    assert [word["w"] for word in result.words] == ["Drew", "Svitko", "bought", "a", "ticket."]


def test_kokoro_without_a_map_sends_the_script_text(tmp_path):
    tts = FakeTTS()
    KokoroProvider(tts=tts, align=fake_align).synthesize(
        [{"id": "L15", "text": "Drew Svitko bought a ticket."}], tmp_path
    )
    assert tts.calls == ["Drew Svitko bought a ticket."]


# --- 3. cache ----------------------------------------------------------------
SCRIPT = {"lines": [{"id": "L15", "text": "Drew Svitko bought a ticket.", "block": "B"}]}


def test_voice_hash_changes_when_the_map_changes():
    plain = _voice_hash(SCRIPT, "kokoro", "af_heart", {"pronunciations": {}})
    mapped = _voice_hash(SCRIPT, "kokoro", "af_heart", {"pronunciations": SVITKO})
    other = _voice_hash(
        SCRIPT, "kokoro", "af_heart", {"pronunciations": {"Svitko": {"say": "SVIT-ko"}}}
    )
    assert len({plain, mapped, other}) == 3


# --- 4. unknown names ---------------------------------------------------------
SAMPLE = {
    "voice": {"provider": "kokoro", "voice": "af_heart", "pronunciations": SVITKO},
    "lines": [
        {"id": "L01", "text": "Drew Svitko bought a ticket in Louisiana."},
        {"id": "L02", "text": "A Powerball ticket in November costs two dollars."},
        {"id": "L03", "text": "Then Powerball stretched the odds again on a Monday."},
    ],
}


def test_unknown_names_lists_the_names_misaki_cannot_say():
    assert unknown_names(SAMPLE) == ["Powerball"]


def test_unknown_names_skips_sentence_openers_and_dedupes():
    script = {"lines": [{"id": "L01", "text": "Powerball changed. Powerball changed again."}]}
    assert unknown_names(script) == []


def test_a_possessive_is_reported_as_its_base_word_once():
    script = {
        "lines": [
            {"id": "L01", "text": "A Powerball ticket and Powerball's own boss."},
        ]
    }
    assert unknown_names(script) == ["Powerball"]


def test_an_entry_clears_the_possessive_form_too():
    script = {
        "voice": {"pronunciations": {"Powerball": {"say": "POWER-ball"}}},
        "lines": [{"id": "L01", "text": "Powerball's boss said so."}],
    }
    assert unknown_names(script) == []


def test_unknown_names_without_misaki_uses_the_builtin_set(monkeypatch):
    monkeypatch.setattr(pronounce, "_lexicon_words", lambda: None)
    script = {
        "lines": [
            {"id": "L01", "text": "Drew Svitko wrote on a Monday about Louisiana and Grief."},
        ]
    }
    assert unknown_names(script) == ["Svitko", "Louisiana", "Grief"]


def test_module_entry_point_prints_the_list(tmp_path, capsys):
    (tmp_path / "03_script.json").write_text(
        '{"lines": [{"text": "A Powerball ticket."}]}', encoding="utf-8"
    )
    assert pronounce.main([str(tmp_path)]) == 0
    assert capsys.readouterr().out.strip() == "Powerball"


def test_module_entry_point_without_a_script_is_an_error(tmp_path, capsys):
    assert pronounce.main([str(tmp_path)]) == 1
    assert "no script found" in capsys.readouterr().err


@pytest.mark.parametrize("provider", ["kokoro", "gemini", "elevenlabs"])
def test_a_map_with_neither_key_is_a_no_op(provider):
    assert spoken_text("Svitko", {"Svitko": {}}, provider) == "Svitko"
