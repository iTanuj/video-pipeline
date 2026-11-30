"""Model router (MODEL_USAGE_POLICY.md §3/§5, backed by config/models.yaml).

`complete()` routes a role to its ordered candidate models, enforces tier
discipline (fallbacks never leave the role's tier), gates tier-3 calls behind
an escalation reason and a per-production budget, and appends one JSON log
line per attempt to the production's usage log.
"""

from __future__ import annotations

import base64
import json
import os
import subprocess
import sys
import time
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Literal

import httpx
import yaml
from pydantic import BaseModel, ConfigDict, Field

from . import env, paths

OPENAI_TIMEOUT = 300.0  # seconds, per router spec
OPENCODE_TIMEOUT = 600.0  # seconds

_RETRYABLE_STATUS = {429, *range(500, 600)}
_IMAGE_MIME = {
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".webp": "image/webp",
    ".gif": "image/gif",
}


class EscalationRequired(Exception):
    """The role is manual-only / tier 3 and no escalate_reason was given."""


class BudgetExceeded(Exception):
    """The production already spent its tier-3 hard-warning budget."""


class ProviderUnavailable(Exception):
    """Every candidate model for the role failed."""


class _TransientError(Exception):
    """HTTP 429/5xx or a timeout — worth one retry."""


class Provider(BaseModel):
    kind: Literal["openai", "opencode"]
    base_url: str | None = None
    api_key_env: str | None = None


class ModelSpec(BaseModel):
    model_config = ConfigDict(extra="forbid")

    key: str
    provider: str
    id: str
    tier: int
    vision: bool = False


class Role(BaseModel):
    name: str
    tier: int
    models: list[str]
    manual_only: bool = False


class Budget(BaseModel):
    claude_calls_per_video: int = 1
    claude_calls_hard_warn: int = 2


class Routing(BaseModel):
    providers: dict[str, Provider]
    models: dict[str, ModelSpec]
    roles: dict[str, Role]
    budget: Budget = Field(default_factory=Budget)


Transport = Callable[["ModelSpec", dict], tuple[str, dict]]


@dataclass
class LLMResult:
    text: str
    model_key: str  # key in models.yaml, e.g. "deepseek-flash"
    model_id: str
    tier: int
    usage: dict  # provider usage dict or {}
    attempts: int
    seconds: float


def load_routing(path: Path | None = None) -> Routing:
    """Parse config/models.yaml into a validated Routing."""
    config_path = Path(path) if path is not None else paths.CONFIG_DIR / "models.yaml"
    raw = yaml.safe_load(config_path.read_text(encoding="utf-8")) or {}
    routing = Routing(
        providers={
            name: Provider(**spec) for name, spec in (raw.get("providers") or {}).items()
        },
        models={
            key: ModelSpec(key=key, **spec) for key, spec in (raw.get("models") or {}).items()
        },
        roles={
            name: Role(name=name, **spec) for name, spec in (raw.get("roles") or {}).items()
        },
        budget=Budget(**(raw.get("budget") or {})),
    )
    _validate_routing(routing)
    return routing


def _validate_routing(routing: Routing) -> None:
    for name, provider in routing.providers.items():
        if provider.kind == "openai" and not (provider.base_url and provider.api_key_env):
            raise ValueError(f"provider {name!r}: kind openai needs base_url and api_key_env")
    for key, spec in routing.models.items():
        if spec.provider not in routing.providers:
            raise ValueError(f"model {key!r}: unknown provider {spec.provider!r}")
    for name, role in routing.roles.items():
        if not role.models:
            raise ValueError(f"role {name!r}: lists no models")
        for model_key in role.models:
            spec = routing.models.get(model_key)
            if spec is None:
                raise ValueError(f"role {name!r}: unknown model {model_key!r}")
            if spec.tier != role.tier:
                raise ValueError(
                    f"role {name!r} is tier {role.tier} but lists model {model_key!r} "
                    f"of tier {spec.tier}: fallbacks never leave the role's tier"
                )


def resolve(role: str, routing: Routing | None = None) -> list[ModelSpec]:
    """Ordered candidate models for a role. Raises KeyError for an unknown role."""
    routing = load_routing() if routing is None else routing
    entry = routing.roles.get(role)
    if entry is None:
        raise KeyError(role)
    return [routing.models[key] for key in entry.models]


def complete(
    role: str,
    messages: list[dict],
    *,
    production: str | None = None,
    escalate_reason: str | None = None,
    json_mode: bool = False,
    images: list[Path] | None = None,
    max_tokens: int = 8000,
    temperature: float = 0.7,
    routing: Routing | None = None,
    transport: Transport | None = None,
) -> LLMResult:
    """Run `role` on its first working candidate model.

    `transport` (spec, payload) -> (text, usage) replaces the real
    network/subprocess call; tests inject it to stay offline. The payload is
    the OpenAI chat-completions body for openai-kind providers and
    `{"prompt", "images", "max_tokens", "temperature", "json_mode"}` for
    opencode-kind ones.
    """
    started = time.perf_counter()
    routing = load_routing() if routing is None else routing
    role_spec = routing.roles.get(role)
    if role_spec is None:
        raise KeyError(role)

    has_reason = isinstance(escalate_reason, str) and bool(escalate_reason.strip())
    if (role_spec.manual_only or role_spec.tier >= 3) and not has_reason:
        raise EscalationRequired(
            f"role {role!r} is manual-only tier {role_spec.tier}; pass escalate_reason"
        )

    log_path = _log_path(production)
    if role_spec.tier >= 3 and production:
        prior = _count_tier(log_path, 3)
        if prior >= routing.budget.claude_calls_hard_warn:
            raise BudgetExceeded(
                f"production {production!r} already has {prior} tier-3 calls; "
                f"hard warning at {routing.budget.claude_calls_hard_warn}"
            )
        if prior >= routing.budget.claude_calls_per_video:
            print(
                f"warning: production {production!r} already used {prior} of "
                f"{routing.budget.claude_calls_per_video} tier-3 calls; continuing",
                file=sys.stderr,
            )

    # Candidates never leave the role's tier (also validated in load_routing).
    candidates = [spec for spec in resolve(role, routing) if spec.tier == role_spec.tier]
    if images:
        candidates = [spec for spec in candidates if spec.vision]
        if not candidates:
            raise ValueError(f"role {role!r}: no vision-capable model for the given images")

    failures: list[str] = []
    attempts = 0
    for spec in candidates:
        provider = routing.providers[spec.provider]
        tries = 2 if (transport is None and provider.kind == "openai") else 1
        for _ in range(tries):
            attempts += 1
            attempt_started = time.perf_counter()
            try:
                text, usage = _attempt(
                    spec,
                    provider,
                    messages,
                    images=images,
                    json_mode=json_mode,
                    max_tokens=max_tokens,
                    temperature=temperature,
                    transport=transport,
                )
            except Exception as exc:  # any failure is logged, then the next candidate runs
                seconds = time.perf_counter() - attempt_started
                error = f"{type(exc).__name__}: {exc}".strip()[:300]
                _append_log(
                    _log_entry(
                        role=role, spec=spec, ok=False, error=error,
                        seconds=seconds, usage={}, escalate_reason=escalate_reason,
                    ),
                    production,
                )
                failures.append(f"{spec.key}: {error}")
                if not isinstance(exc, _TransientError):
                    break  # not worth retrying this model
                continue  # one retry for HTTP 429/5xx/timeouts
            _append_log(
                _log_entry(
                    role=role, spec=spec, ok=True, error=None,
                    seconds=time.perf_counter() - attempt_started,
                    usage=usage, escalate_reason=escalate_reason,
                ),
                production,
            )
            return LLMResult(
                text=text,
                model_key=spec.key,
                model_id=spec.id,
                tier=spec.tier,
                usage=usage,
                attempts=attempts,
                seconds=time.perf_counter() - started,
            )
    raise ProviderUnavailable(
        f"all {len(candidates)} candidate(s) for role {role!r} failed: " + "; ".join(failures)
    )


def check_model(spec: ModelSpec, routing: Routing | None = None) -> tuple[bool, float, str]:
    """Ping one openai-kind model with a tiny prompt. Returns (ok, seconds, error)."""
    routing = load_routing() if routing is None else routing
    provider = routing.providers[spec.provider]
    if provider.kind != "openai":
        return False, 0.0, f"opencode-kind model; check with `opencode run -m {spec.id}`"
    payload = {
        "model": spec.id,
        "messages": [{"role": "user", "content": "Reply with exactly: OK"}],
        "max_tokens": 20,
        "temperature": 0.0,
    }
    started = time.perf_counter()
    try:
        _openai_request(provider, payload)
    except Exception as exc:  # reported, not raised
        return False, time.perf_counter() - started, f"{type(exc).__name__}: {exc}".strip()[:200]
    return True, time.perf_counter() - started, ""


# --- openai-kind providers ----------------------------------------------------


def _openai_payload(
    spec: ModelSpec,
    messages: list[dict],
    *,
    images: list[Path] | None,
    json_mode: bool,
    max_tokens: int,
    temperature: float,
) -> dict:
    body_messages = list(messages)
    if images:
        body_messages.append({"role": "user", "content": [_image_part(p) for p in images]})
    payload: dict[str, Any] = {
        "model": spec.id,
        "messages": body_messages,
        "max_tokens": max_tokens,
        "temperature": temperature,
    }
    if json_mode:
        payload["response_format"] = {"type": "json_object"}
    return payload


def _image_part(path: Path) -> dict:
    path = Path(path)
    mime = _IMAGE_MIME.get(path.suffix.lower(), "image/png")
    data = base64.b64encode(path.read_bytes()).decode("ascii")
    return {"type": "image_url", "image_url": {"url": f"data:{mime};base64,{data}"}}


def _openai_request(provider: Provider, payload: dict) -> tuple[str, dict]:
    env.load_env()  # the bearer key comes from the environment, never from code
    api_key = os.environ.get(provider.api_key_env or "")
    if not api_key:
        raise RuntimeError(f"missing API key in env {provider.api_key_env!r}")
    url = f"{(provider.base_url or '').rstrip('/')}/chat/completions"
    headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}
    try:
        response = httpx.post(url, headers=headers, json=payload, timeout=OPENAI_TIMEOUT)
    except httpx.TimeoutException as exc:
        raise _TransientError(f"timeout after {OPENAI_TIMEOUT:.0f}s") from exc
    if response.status_code in _RETRYABLE_STATUS:
        raise _TransientError(f"HTTP {response.status_code}")
    response.raise_for_status()
    data = response.json()
    try:
        text = data["choices"][0]["message"]["content"] or ""
    except (KeyError, IndexError, TypeError) as exc:
        # This gateway sometimes wraps a real failure in HTTP 200, e.g.
        # {"status_code": 500, "message": "Internal Server Error"}. Treat a
        # 5xx inside a 200 as transient so the router retries / falls back.
        body_status = data.get("status_code")
        if isinstance(body_status, int) and 500 <= body_status < 600:
            raise _TransientError(f"gateway 200 wrapping status {body_status}") from exc
        raise RuntimeError(f"unexpected response shape: keys={sorted(data)}") from exc
    return text, dict(data.get("usage") or {})


# --- opencode-kind providers --------------------------------------------------


def _opencode_prompt(messages: list[dict]) -> str:
    sections = []
    for message in messages:
        role_name = str(message.get("role", "user")).upper()
        sections.append(f"[{role_name}]\n{_message_text(message.get('content'))}")
    return "\n\n".join(sections)


def _message_text(content: Any) -> str:
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts = []
        for part in content:
            if isinstance(part, dict) and isinstance(part.get("text"), str):
                parts.append(part["text"])
            elif isinstance(part, str):
                parts.append(part)
        return "\n".join(parts)
    return "" if content is None else str(content)


def _opencode_call(spec: ModelSpec, prompt: str, images: list[Path] | None) -> tuple[str, dict]:
    command = ["opencode", "run", "--archived", "--format", "json", "-m", spec.id]
    for image in images or []:
        command += ["-f", str(image)]
    command.append(prompt)
    try:
        proc = subprocess.run(command, capture_output=True, text=True, timeout=OPENCODE_TIMEOUT)
    except subprocess.TimeoutExpired as exc:
        raise RuntimeError(f"opencode run timed out after {OPENCODE_TIMEOUT:.0f}s") from exc
    if proc.returncode != 0:
        raise RuntimeError(f"opencode run exited {proc.returncode}: {_brief(proc.stderr)}")
    return _opencode_text(proc.stdout), {}


def _collect_text(node: Any, out: list[str]) -> None:
    if isinstance(node, dict):
        for key, value in node.items():
            if key == "text" and isinstance(value, str) and value.strip():
                out.append(value)
            else:
                _collect_text(value, out)
    elif isinstance(node, list):
        for item in node:
            _collect_text(item, out)


def _opencode_text(stdout: str) -> str:
    """Final assistant text from the NDJSON event stream; raw stdout otherwise."""
    stripped = stdout.strip()
    chunks = [line.strip() for line in stdout.splitlines() if line.strip()]
    if stripped[:1] in ("{", "["):
        chunks.append(stripped)  # tolerate a single JSON document, not just NDJSON
    texts: list[str] = []
    for chunk in chunks:
        try:
            event = json.loads(chunk)
        except json.JSONDecodeError:
            continue
        _collect_text(event, texts)
    if texts:
        return texts[-1]
    return stripped


# --- usage log ----------------------------------------------------------------


def _log_path(production: str | None) -> Path:
    if production:
        return paths.PRODUCTIONS_DIR / production / "usage.jsonl"
    return paths.ROOT / ".work" / "usage.jsonl"


def _count_tier(log_path: Path, tier: int) -> int:
    if not log_path.exists():
        return 0
    count = 0
    for line in log_path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            entry = json.loads(line)
        except json.JSONDecodeError:
            continue
        if isinstance(entry, dict) and entry.get("tier") == tier:
            count += 1
    return count


def _log_entry(
    *,
    role: str,
    spec: ModelSpec,
    ok: bool,
    error: str | None,
    seconds: float,
    usage: dict,
    escalate_reason: str | None,
) -> dict:
    return {
        "ts": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "role": role,
        "model_key": spec.key,
        "model_id": spec.id,
        "tier": spec.tier,
        "ok": ok,
        "error": error,
        "seconds": round(seconds, 3),
        "usage": usage,
        "escalate_reason": escalate_reason,
    }


def _append_log(entry: dict, production: str | None) -> None:
    log_path = _log_path(production)
    log_path.parent.mkdir(parents=True, exist_ok=True)
    with log_path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(entry, ensure_ascii=False) + "\n")


# --- dispatch -----------------------------------------------------------------


def _attempt(
    spec: ModelSpec,
    provider: Provider,
    messages: list[dict],
    *,
    images: list[Path] | None,
    json_mode: bool,
    max_tokens: int,
    temperature: float,
    transport: Transport | None,
) -> tuple[str, dict]:
    if provider.kind == "openai":
        payload = _openai_payload(
            spec, messages, images=images, json_mode=json_mode,
            max_tokens=max_tokens, temperature=temperature,
        )
        if transport is not None:
            return transport(spec, payload)
        return _openai_request(provider, payload)
    prompt = _opencode_prompt(messages)
    if transport is not None:
        return transport(spec, {
            "prompt": prompt,
            "images": [str(image) for image in (images or [])],
            "max_tokens": max_tokens,
            "temperature": temperature,
            "json_mode": json_mode,
        })
    return _opencode_call(spec, prompt, images)


def _brief(text: str | None, limit: int = 200) -> str:
    return " ".join((text or "").split())[:limit]
