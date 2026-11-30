"""Offline tests for the model router: every call goes through a transport."""

from __future__ import annotations

import base64
import json
import os
from pathlib import Path

import pytest
from pydantic import ValidationError

from studio import env, llm, paths


@pytest.fixture(autouse=True)
def sandbox(tmp_path, monkeypatch):
    """Route every usage log into tmp_path so tests never write into the repo."""
    monkeypatch.setattr(paths, "PRODUCTIONS_DIR", tmp_path / "productions")
    monkeypatch.setattr(paths, "ROOT", tmp_path)
    return tmp_path


def ok_transport(spec, payload):
    return f"ok from {spec.key}", {"total_tokens": 7}


def read_log(root, slug=None) -> list[dict]:
    if slug:
        log = root / "productions" / slug / "usage.jsonl"
    else:
        log = root / ".work" / "usage.jsonl"
    if not log.exists():
        return []
    return [json.loads(line) for line in log.read_text().splitlines() if line.strip()]


# --- resolve ------------------------------------------------------------------


def test_resolve_order():
    specs = llm.resolve("orchestrator")
    assert [s.key for s in specs] == [
        "deepseek-flash-ocgo", "glm-flash-ocgo", "deepseek-flash", "glm-flash",
    ]
    assert all(s.tier == 1 for s in specs)


TIER1_ROLES = (
    "orchestrator", "scout", "researcher", "scriptwriter", "fact_checker",
    "storyboarder", "remotion_engineer", "packager", "vision_qa",
)


def test_provider_policy_opencode_go_primary_hive_backup():
    routing = llm.load_routing()
    for name in TIER1_ROLES:
        role = routing.roles[name]
        assert role.tier == 1, name
        providers = [routing.models[k].provider for k in role.models]
        assert providers[0] == "opencode-go", name
        assert providers[-1] == "hive", name
        # OpenCode Go candidates all precede the Hive backups
        assert providers == sorted(providers, key=lambda p: p != "opencode-go"), name
    allowed = {"opencode-go", "hive"}
    for key, spec in routing.models.items():
        if key == "claude-sonnet":  # tier-3 manual escalation slot
            assert spec.tier == 3
            continue
        assert spec.provider in allowed, key
    first = lambda r: routing.roles[r].models[0]
    assert first("fact_checker") != first("scriptwriter")


def test_image_reviewer_is_tier2_muse_spark_with_vision():
    routing = llm.load_routing()
    role = routing.roles["image_reviewer"]
    assert role.tier == 2 and role.models == ["muse-spark-ocgo"]
    spec = routing.models["muse-spark-ocgo"]
    assert (spec.provider, spec.id, spec.vision) == ("opencode-go", "opencode-go/muse-spark-1.3-contributor", True)


def test_reviewer_is_tier2_deepseek_pro_text_only():
    routing = llm.load_routing()
    role = routing.roles["reviewer"]
    assert role.tier == 2 and role.models == ["deepseek-pro-ocgo", "glm-pro-ocgo"]
    assert not routing.models["glm-pro-ocgo"].vision
    spec = routing.models["deepseek-pro-ocgo"]
    assert (spec.provider, spec.id, spec.tier, spec.vision) == ("opencode-go", "opencode-go/deepseek-v4-pro", 2, False)
    with pytest.raises(ValueError, match="vision"):  # images must never reach the reviewer
        llm.complete("reviewer", [{"role": "user", "content": "look"}], images=[Path("x.png")],
                     transport=ok_transport)


def hive_routing(role: str, keys: list[str]) -> llm.Routing:
    """Routing whose `role` lists only the given (Hive) keys, for openai-payload tests."""
    routing = llm.load_routing()
    routing.roles[role].models = keys
    return routing


def routing_without_vision(role: str, keys: list[str], non_vision: list[str]) -> llm.Routing:
    """Routing for `role` over `keys` where the `non_vision` keys are forced to vision=False.
    (All shipped models accept images since the 2026-11-23 diagnosis; the skip logic still needs a test.)"""
    routing = llm.load_routing()
    routing.roles[role].models = keys
    for k in non_vision:
        routing.models[k].vision = False
    return routing


def test_resolve_unknown_role_raises_keyerror():
    with pytest.raises(KeyError):
        llm.resolve("no-such-role")


# --- escalation gate ----------------------------------------------------------


def test_creative_director_without_reason_raises_and_logs_nothing(sandbox):
    with pytest.raises(llm.EscalationRequired):
        llm.complete("creative_director", [{"role": "user", "content": "review"}])
    assert read_log(sandbox) == []


def test_creative_director_with_reason_succeeds_and_logs_reason(sandbox):
    result = llm.complete(
        "creative_director",
        [{"role": "user", "content": "review"}],
        escalate_reason="Second act drags; need a consolidated creative review",
        transport=ok_transport,
    )
    assert result.model_key == "claude-sonnet"
    assert result.tier == 3
    entries = read_log(sandbox)
    assert len(entries) == 1
    assert entries[0]["ok"] is True
    assert entries[0]["escalate_reason"] == "Second act drags; need a consolidated creative review"


def test_empty_reason_string_is_no_reason(sandbox):
    with pytest.raises(llm.EscalationRequired):
        llm.complete("creative_director", [{"role": "user", "content": "review"}],
                     escalate_reason="   ")
    assert read_log(sandbox) == []


# --- fallback within tier -----------------------------------------------------


def test_fallback_to_second_model_and_both_attempts_logged(sandbox):
    calls = []

    def flaky(spec, payload):
        calls.append(spec.key)
        if spec.key == "deepseek-flash-ocgo":
            raise RuntimeError("connection refused")
        return f"ok from {spec.key}", {}

    result = llm.complete("orchestrator", [{"role": "user", "content": "hi"}], transport=flaky)
    assert result.model_key == "glm-flash-ocgo"
    assert result.attempts == 2
    assert calls == ["deepseek-flash-ocgo", "glm-flash-ocgo"]
    entries = read_log(sandbox)
    assert [e["ok"] for e in entries] == [False, True]
    assert "connection refused" in (entries[0]["error"] or "")
    assert entries[0]["model_key"] == "deepseek-flash-ocgo"
    assert entries[1]["model_key"] == "glm-flash-ocgo"


def test_all_candidates_fail_raises_provider_unavailable(sandbox):
    def dead(spec, payload):
        raise RuntimeError(f"{spec.key} down")

    with pytest.raises(llm.ProviderUnavailable) as excinfo:
        llm.complete("orchestrator", [{"role": "user", "content": "hi"}], transport=dead)
    for key in ("deepseek-flash-ocgo", "glm-flash-ocgo", "deepseek-flash", "glm-flash"):
        assert key in str(excinfo.value)
    entries = read_log(sandbox)
    assert len(entries) == 4  # hive (openai-kind) with a transport gets one try
    assert all(not e["ok"] for e in entries)


def test_complete_unknown_role_raises_keyerror():
    with pytest.raises(KeyError):
        llm.complete("no-such-role", [{"role": "user", "content": "hi"}],
                     transport=ok_transport)


# --- images / vision gating ---------------------------------------------------


def test_images_with_all_non_vision_role_raises_valueerror(sandbox):
    routing = routing_without_vision("reviewer", ["deepseek-flash-ocgo", "deepseek-flash"],
                                     ["deepseek-flash-ocgo", "deepseek-flash"])  # non-vision only
    with pytest.raises(ValueError, match="vision"):
        llm.complete("reviewer", [{"role": "user", "content": "look"}],
                     images=[Path("x.png")], routing=routing, transport=ok_transport)
    assert read_log(sandbox) == []


def test_images_skip_non_vision_model(sandbox):
    seen = []
    image = sandbox / "frame.png"
    image.write_bytes(b"\x89PNG fake bytes")

    def spy(spec, payload):
        seen.append(spec.key)
        return ok_transport(spec, payload)

    # orchestrator: deepseek-flash-ocgo forced non-vision (first), glm-flash-ocgo (vision) second
    routing = routing_without_vision("orchestrator", ["deepseek-flash-ocgo", "glm-flash-ocgo"],
                                     ["deepseek-flash-ocgo"])
    result = llm.complete("orchestrator", [{"role": "user", "content": "look"}],
                          images=[image], routing=routing, transport=spy)
    assert result.model_key == "glm-flash-ocgo"
    assert seen == ["glm-flash-ocgo"]


# --- openai payload shape -----------------------------------------------------


def test_openai_payload_model_messages_and_json_mode(sandbox):
    payloads = []

    def capture(spec, payload):
        payloads.append(payload)
        return "ok", {}

    llm.complete("orchestrator", [{"role": "user", "content": "hi"}],
                 json_mode=True, max_tokens=123, temperature=0.2, transport=capture,
                 routing=hive_routing("orchestrator", ["deepseek-flash", "glm-flash"]))
    payload = payloads[0]
    assert payload["model"] == "deepseek-ai/deepseek-v4.1-flash-1017"
    assert payload["max_tokens"] == 123
    assert payload["temperature"] == 0.2
    assert payload["response_format"] == {"type": "json_object"}
    assert payload["messages"] == [{"role": "user", "content": "hi"}]


def test_images_sent_as_base64_data_urls(sandbox):
    image = sandbox / "frame.png"
    image.write_bytes(b"\x89PNG fake bytes")

    captured = []

    def capture(spec, payload):
        captured.append(payload)
        return "ok", {}

    llm.complete("vision_qa", [{"role": "user", "content": "check this frame"}],
                 images=[image], transport=capture,
                 routing=hive_routing("vision_qa", ["glm-flash"]))
    content = captured[0]["messages"][-1]["content"]
    part = content[0]
    assert part["type"] == "image_url"
    assert part["image_url"]["url"].startswith("data:image/png;base64,")
    encoded = part["image_url"]["url"].split(",", 1)[1]
    assert base64.b64decode(encoded) == b"\x89PNG fake bytes"


# --- tier-3 budget ------------------------------------------------------------


def _seed_tier3(root, slug, count):
    log_dir = root / "productions" / slug
    log_dir.mkdir(parents=True, exist_ok=True)
    lines = [
        json.dumps({
            "ts": "2026-11-23T00:00:0" + str(i), "role": "creative_director",
            "model_key": "claude-sonnet", "model_id": "opencode/claude-sonnet-5-5",
            "tier": 3, "ok": True, "error": None, "seconds": 1.0,
            "usage": {}, "escalate_reason": "seeded entry",
        })
        for i in range(count)
    ]
    (log_dir / "usage.jsonl").write_text("\n".join(lines) + "\n")


def test_budget_hard_warn_exceeded_raises_budgetexceeded(sandbox):
    _seed_tier3(sandbox, "demo", 2)  # claude_calls_hard_warn == 2
    with pytest.raises(llm.BudgetExceeded):
        llm.complete(
            "creative_director", [{"role": "user", "content": "review"}],
            production="demo", escalate_reason="one more review",
            transport=ok_transport,
        )


def test_budget_at_per_video_limit_warns_but_continues(sandbox, capsys):
    _seed_tier3(sandbox, "demo", 1)  # claude_calls_per_video == 1
    result = llm.complete(
        "creative_director", [{"role": "user", "content": "review"}],
        production="demo", escalate_reason="unresolved framing problem",
        transport=ok_transport,
    )
    assert result.model_key == "claude-sonnet"
    captured = capsys.readouterr()
    assert "warning" in captured.err.lower()


# --- load_routing validation --------------------------------------------------


def test_load_routing_rejects_role_with_cross_tier_model(tmp_path):
    config = tmp_path / "models.yaml"
    config.write_text(
        """
providers:
  hive: {kind: openai, base_url: https://example.test/api, api_key_env: TEST_KEY}
models:
  m1: {provider: hive, id: org/m1, tier: 1, vision: false}
  m2: {provider: hive, id: org/m2, tier: 2, vision: false}
roles:
  mixed: {tier: 1, models: [m1, m2]}
budget: {claude_calls_per_video: 1, claude_calls_hard_warn: 2}
""",
        encoding="utf-8",
    )
    with pytest.raises(ValueError, match="tier"):
        llm.load_routing(config)


def test_load_routing_real_config_is_valid():
    routing = llm.load_routing()
    assert set(routing.roles) >= {"orchestrator", "reviewer", "creative_director"}
    assert routing.models["claude-sonnet"].tier == 3


def test_role_models_missing_entry_fails_validation(tmp_path):
    config = tmp_path / "models.yaml"
    config.write_text(
        """
providers:
  hive: {kind: openai, base_url: https://example.test/api, api_key_env: TEST_KEY}
models:
  m1: {provider: hive, id: org/m1, tier: 1, vision: false}
roles:
  broken: {tier: 1, models: [m1, ghost]}
budget: {}
""",
        encoding="utf-8",
    )
    with pytest.raises(ValueError, match="ghost"):
        llm.load_routing(config)


# --- opencode prompt construction (offline) -----------------------------------


def test_opencode_messages_become_role_headed_prompt():
    prompt = llm._opencode_prompt([
        {"role": "system", "content": "Be terse."},
        {"role": "user", "content": [{"type": "text", "text": "Do the thing."}]},
    ])
    assert "[SYSTEM]\nBe terse." in prompt
    assert "[USER]\nDo the thing." in prompt


def test_opencode_payload_shape(sandbox):
    captured = []

    def capture(spec, payload):
        captured.append(payload)
        return "ok", {}

    llm.complete("orchestrator", [{"role": "user", "content": "review this"}],
                 max_tokens=50, transport=capture)
    payload = captured[0]
    assert payload["max_tokens"] == 50
    assert "[USER]" in payload["prompt"]
    assert payload["images"] == []


def test_opencode_json_event_stream_parsing():
    stdout = (
        '{"type":"assistant","text":"partial"}\n'
        '{"type":"assistant","text":"final answer"}\n'
    )
    assert llm._opencode_text(stdout) == "final answer"


def test_opencode_non_json_stdout_falls_back_to_raw():
    assert llm._opencode_text("plain text output") == "plain text output"


# --- pydantic guard -----------------------------------------------------------


def test_model_spec_rejects_unknown_fields():
    with pytest.raises(ValidationError):
        llm.ModelSpec(key="x", provider="hive", id="org/x", tier=1, bogus=1)


# --- usage log location -------------------------------------------------------


def test_log_goes_to_production_dir_when_set(sandbox):
    llm.complete("orchestrator", [{"role": "user", "content": "hi"}],
                 production="demo", transport=ok_transport)
    assert (sandbox / "productions" / "demo" / "usage.jsonl").exists()
    assert read_log(sandbox, "demo")[0]["role"] == "orchestrator"


def test_log_goes_to_work_dir_when_no_production(sandbox):
    llm.complete("orchestrator", [{"role": "user", "content": "hi"}], transport=ok_transport)
    entries = read_log(sandbox)
    assert len(entries) == 1
    assert set(entries[0]) == {
        "ts", "role", "model_key", "model_id", "tier", "ok",
        "error", "seconds", "usage", "escalate_reason",
    }
