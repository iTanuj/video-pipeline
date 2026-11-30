"""Gemini TTS provider, offline: httpx is faked and whisper is never loaded.

The provider exists mostly to be frugal with a tiny daily request cap, so the
tests care about what it sends, how many times it sends it, what it caches, and
that a spent quota stops it dead instead of falling back to another provider.
"""

from __future__ import annotations

import base64
import io
import json

import numpy as np
import pytest
import soundfile as sf

from studio import cli
from studio.voice import gemini
from studio.voice.base import SAMPLE_RATE, read_audio
from studio.voice.gemini import (
    DEFAULT_STYLE,
    REQUEST_TIMEOUT_SECONDS,
    GeminiError,
    GeminiProvider,
    GeminiQuotaError,
    plan_requests,
)
from studio.voice import get_provider

KEY = "test-key-abc"

SEGMENTS = [
    {"id": "L01", "text": "The ticket sat in your pocket.", "block": "A"},
    {"id": "L02", "text": "Twenty years, unclaimed.", "block": "A"},
    {"id": "L03", "text": "Then the machine changed.", "block": "B"},
]

SIX_SEGMENTS = [
    {"id": "L01", "text": "alpha beta gamma.", "block": "A"},
    {"id": "L02", "text": "delta epsilon.", "block": "A"},
    {"id": "L03", "text": "zeta eta theta.", "block": "B"},
    {"id": "L04", "text": "iota kappa.", "block": "B"},
    {"id": "L05", "text": "lambda mu nu.", "block": "C"},
    {"id": "L06", "text": "xi omicron.", "block": "C"},
]


@pytest.fixture(autouse=True)
def api_key(monkeypatch):
    monkeypatch.setenv("GOOGLE_AI_STUDIO_API_KEY", KEY)
    return KEY


@pytest.fixture(autouse=True)
def silent_aligner(monkeypatch):
    """Never load faster-whisper: an empty transcript is a legal alignment."""

    def _align(path, text=None):
        return []

    monkeypatch.setattr(gemini, "align_words", _align)


class FakeResponse:
    def __init__(self, status_code: int = 200, payload: dict | None = None, text: str = "") -> None:
        self.status_code = status_code
        self._payload = payload if payload is not None else {}
        self.text = text or json.dumps(self._payload)

    def json(self) -> dict:
        return self._payload


def wav_bytes(seconds: float = 1.0) -> bytes:
    buffer = io.BytesIO()
    sf.write(buffer, tone(seconds), SAMPLE_RATE, format="WAV", subtype="PCM_16")
    return buffer.getvalue()


def tone(seconds: float = 1.0) -> np.ndarray:
    times = np.arange(int(round(seconds * SAMPLE_RATE))) / SAMPLE_RATE
    return (0.3 * np.sin(2 * np.pi * 220.0 * times)).astype(np.float32)


def pcm_bytes(seconds: float = 1.0) -> bytes:
    return (tone(seconds) * 32767).astype("<i2").tobytes()


def payload(data: bytes, mime: str) -> dict:
    return {
        "candidates": [
            {
                "content": {
                    "parts": [
                        {"inlineData": {"mimeType": mime, "data": base64.b64encode(data).decode()}}
                    ]
                }
            }
        ]
    }


def pcm_payload(seconds: float = 1.0) -> dict:
    return payload(pcm_bytes(seconds), "audio/L16;codec=pcm;rate=24000")


def install_post(monkeypatch, responses: list) -> list[dict]:
    """Fake `httpx.post`; the last response repeats when the queue runs dry."""
    calls: list[dict] = []
    queue = list(responses)

    def fake_post(url, headers=None, json=None, timeout=None):
        calls.append({"url": url, "headers": headers, "json": json, "timeout": timeout})
        item = queue.pop(0) if len(queue) > 1 else queue[0]
        if isinstance(item, Exception):
            raise item
        return item

    monkeypatch.setattr(gemini.httpx, "post", fake_post)
    return calls


def sent_text(call: dict) -> str:
    """The prompt text of one call, minus the style prefix."""
    text = call["json"]["contents"][0]["parts"][0]["text"]
    prefix = f"{DEFAULT_STYLE}\n\n"
    assert text.startswith(prefix)
    return text[len(prefix):]


# --- 1. request shape -------------------------------------------------------
def test_request_has_model_voice_modality_and_style(tmp_path, monkeypatch):
    calls = install_post(monkeypatch, [FakeResponse(payload=pcm_payload())])
    GeminiProvider(voice="Puck", model="gemini-3.8-flash-tts").synthesize(SEGMENTS, tmp_path)

    assert len(calls) == 1
    call = calls[0]
    assert call["url"] == (
        "https://generativelanguage.googleapis.com/v1beta/models/"
        "gemini-3.8-flash-tts:generateContent"
    )
    assert call["headers"] == {"x-goog-api-key": KEY}
    assert call["timeout"] == REQUEST_TIMEOUT_SECONDS

    body = call["json"]
    config = body["generationConfig"]
    assert config["responseModalities"] == ["AUDIO"]
    assert config["speechConfig"]["voiceConfig"]["prebuiltVoiceConfig"]["voiceName"] == "Puck"

    prompt = body["contents"][0]["parts"][0]["text"]
    assert prompt.startswith(DEFAULT_STYLE + "\n\n")
    assert "The ticket sat in your pocket. Twenty years, unclaimed." in prompt


def test_plan_requests_never_splits_a_block_and_respects_max_chars():
    requests = plan_requests(SIX_SEGMENTS, max_chars=62)
    assert len(requests) == 2
    assert requests[0] == [
        "alpha beta gamma. delta epsilon.",
        "zeta eta theta. iota kappa.",
    ]
    assert requests[1] == ["lambda mu nu. xi omicron."]


def test_single_block_longer_than_max_chars_gets_its_own_request():
    requests = plan_requests(SIX_SEGMENTS, max_chars=5)
    assert requests == [
        ["alpha beta gamma. delta epsilon."],
        ["zeta eta theta. iota kappa."],
        ["lambda mu nu. xi omicron."],
    ]


# --- 2. response decoding ---------------------------------------------------
@pytest.mark.parametrize(
    "make_payload",
    [
        pcm_payload,
        lambda seconds=1.0: payload(wav_bytes(seconds), "audio/wav"),
    ],
    ids=["raw-pcm", "riff-wav"],
)
def test_audio_decodes_to_the_expected_length(tmp_path, monkeypatch, make_payload):
    install_post(monkeypatch, [FakeResponse(payload=make_payload(1.0))])
    result = GeminiProvider().synthesize(SEGMENTS, tmp_path)

    audio, rate = read_audio(result.wav)
    assert rate == SAMPLE_RATE
    # One 1.0 s request, trimmed to its audible edges, then one join pause.
    assert len(audio) / rate == pytest.approx(1.4, abs=0.05)
    assert result.duration == pytest.approx(len(audio) / rate, abs=0.01)


def test_raw_pcm_at_a_lower_rate_is_resampled_to_master(tmp_path, monkeypatch):
    data = payload(pcm_bytes(1.0), "audio/L16;codec=pcm;rate=16000")
    install_post(monkeypatch, [FakeResponse(payload=data)])
    assert GeminiProvider().synthesize(SEGMENTS, tmp_path).duration > 0


def test_missing_audio_in_response_is_an_error(tmp_path, monkeypatch):
    install_post(monkeypatch, [FakeResponse(payload={"candidates": []})])
    with pytest.raises(GeminiError, match="no audio"):
        GeminiProvider().synthesize(SEGMENTS, tmp_path)


# --- 3. batching ------------------------------------------------------------
def test_six_segments_in_three_blocks_become_two_requests(tmp_path, monkeypatch):
    calls = install_post(monkeypatch, [FakeResponse(payload=pcm_payload(0.5))])
    GeminiProvider(max_chars=62).synthesize(SIX_SEGMENTS, tmp_path)

    assert len(calls) == 2
    first, second = (sent_text(call) for call in calls)
    assert "alpha beta gamma. delta epsilon." in first
    assert "zeta eta theta. iota kappa." in first
    assert "lambda" not in first
    assert second == "lambda mu nu. xi omicron."
    assert "alpha" not in second


# --- 4. cache ---------------------------------------------------------------
def test_second_run_is_fully_cached_and_style_change_sends_again(tmp_path, monkeypatch):
    calls = install_post(monkeypatch, [FakeResponse(payload=pcm_payload(0.5))])

    GeminiProvider().synthesize(SEGMENTS, tmp_path)
    assert len(calls) == 1

    GeminiProvider().synthesize(SEGMENTS, tmp_path)  # fresh instance, same cache dir
    assert len(calls) == 1
    assert sorted(path.suffix for path in (tmp_path / ".gemini_cache").iterdir()) == [".wav"]

    GeminiProvider(style="Bright, brisk, clipped newsreader.").synthesize(SEGMENTS, tmp_path)
    assert len(calls) == 2


def test_explicit_cache_dir_is_used(tmp_path, monkeypatch):
    calls = install_post(monkeypatch, [FakeResponse(payload=pcm_payload(0.5))])
    cache = tmp_path / "elsewhere"
    GeminiProvider(cache_dir=cache).synthesize(SEGMENTS, tmp_path / "out")
    GeminiProvider(cache_dir=cache).synthesize(SEGMENTS, tmp_path / "out2")
    assert len(calls) == 1
    assert len(list(cache.glob("*.wav"))) == 1


# --- 5. quota and retries ---------------------------------------------------
def test_429_is_a_quota_error_with_no_retry(tmp_path, monkeypatch):
    calls = install_post(monkeypatch, [FakeResponse(status_code=429, text="quota")])
    with pytest.raises(GeminiQuotaError, match="daily quota"):
        GeminiProvider().synthesize(SEGMENTS, tmp_path)
    assert len(calls) == 1


def test_503_is_retried_once(tmp_path, monkeypatch):
    calls = install_post(
        monkeypatch,
        [FakeResponse(status_code=503, text="unavailable"), FakeResponse(payload=pcm_payload(0.5))],
    )
    result = GeminiProvider().synthesize(SEGMENTS, tmp_path)
    assert len(calls) == 2
    assert result.duration > 0


def test_500_twice_gives_up_with_one_retry(tmp_path, monkeypatch):
    calls = install_post(monkeypatch, [FakeResponse(status_code=500, text="boom")])
    with pytest.raises(GeminiError, match=r"gemini tts failed \(500\)"):
        GeminiProvider().synthesize(SEGMENTS, tmp_path)
    assert len(calls) == 2


def test_quota_error_is_a_runtime_error_for_the_cli(tmp_path, monkeypatch):
    install_post(monkeypatch, [FakeResponse(status_code=429, text="quota")])
    with pytest.raises(RuntimeError, match="Use --provider kokoro"):
        GeminiProvider().synthesize(SEGMENTS, tmp_path)


# --- 6. the key never leaks -------------------------------------------------
@pytest.mark.parametrize(
    "response",
    [
        FakeResponse(status_code=429, text="quota"),
        FakeResponse(status_code=500, text="internal error"),
        FakeResponse(payload={"candidates": []}),
    ],
    ids=["429", "500", "no-audio"],
)
def test_key_never_appears_in_errors_or_output(tmp_path, monkeypatch, capsys, response):
    sentinel = "sentinel-key-123"
    monkeypatch.setenv("GOOGLE_AI_STUDIO_API_KEY", sentinel)
    install_post(monkeypatch, [response])

    with pytest.raises(GeminiError) as excinfo:
        GeminiProvider().synthesize(SEGMENTS, tmp_path)

    captured = capsys.readouterr()
    assert sentinel not in str(excinfo.value)
    assert sentinel not in captured.out
    assert sentinel not in captured.err


def test_successful_run_does_not_print_the_key(tmp_path, monkeypatch, capsys):
    sentinel = "sentinel-key-123"
    monkeypatch.setenv("GOOGLE_AI_STUDIO_API_KEY", sentinel)
    install_post(monkeypatch, [FakeResponse(payload=pcm_payload(0.5))])
    GeminiProvider().synthesize(SEGMENTS, tmp_path)

    captured = capsys.readouterr()
    assert sentinel not in captured.out + captured.err
    assert "gemini: request 1/1" in captured.out


# --- 7. missing key ---------------------------------------------------------
def test_missing_key_fails_before_any_http_call(tmp_path, monkeypatch):
    monkeypatch.delenv("GOOGLE_AI_STUDIO_API_KEY", raising=False)
    calls = install_post(monkeypatch, [FakeResponse(payload=pcm_payload(0.5))])

    with pytest.raises(GeminiError, match="GOOGLE_AI_STUDIO_API_KEY is not set"):
        GeminiProvider().synthesize(SEGMENTS, tmp_path)
    assert calls == []


# --- 8. registration --------------------------------------------------------
def test_get_provider_builds_a_gemini_provider():
    provider = get_provider("gemini", voice="Kore")
    assert isinstance(provider, GeminiProvider)
    assert provider.name == "gemini"
    assert provider.voice == "Kore"


def test_cli_voice_help_lists_gemini(capsys):
    with pytest.raises(SystemExit) as excinfo:
        cli.main(["voice", "--help"])
    assert excinfo.value.code == 0
    assert "gemini" in capsys.readouterr().out


# --- 9. timing --------------------------------------------------------------
def fake_aligner(segments: list[dict]):
    tokens = [token for segment in segments for token in str(segment["text"]).split()]

    def _align(path, text=None):
        return [
            {"w": token, "s": round(index * 0.25, 3), "e": round(index * 0.25 + 0.2, 3)}
            for index, token in enumerate(tokens)
        ]

    return _align


def test_alignment_fills_words_and_segment_times(tmp_path, monkeypatch):
    install_post(monkeypatch, [FakeResponse(payload=pcm_payload(0.5))])
    monkeypatch.setattr(gemini, "align_words", fake_aligner(SEGMENTS))

    result = GeminiProvider().synthesize(SEGMENTS, tmp_path)

    assert set(result.segment_times) == {segment["id"] for segment in SEGMENTS}
    assert [word["w"] for word in result.words] == [
        token for segment in SEGMENTS for token in str(segment["text"]).split()
    ]
    starts = [word["s"] for word in result.words]
    assert starts == sorted(starts)
    assert all(word["e"] >= word["s"] for word in result.words)
    assert result.raw_words


def test_blocks_are_reported_per_script_block(tmp_path, monkeypatch):
    install_post(monkeypatch, [FakeResponse(payload=pcm_payload(0.5))])
    monkeypatch.setattr(gemini, "align_words", fake_aligner(SEGMENTS))

    result = GeminiProvider().synthesize(SEGMENTS, tmp_path)

    assert [block["id"] for block in result.blocks] == ["A", "B"]
    assert result.blocks[0]["start"] == 0.0
    for earlier, later in zip(result.blocks, result.blocks[1:]):
        assert later["start"] >= earlier["end"]
