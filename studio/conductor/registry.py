"""Stage registry (`config/pipeline.yaml`): what runs, in what order, with which gate.

`{slug}`, `{root}`, `{prod}`, `{style}` and `{topic}` are the only placeholders;
`expand()` is the single implementation so commands and prompts cannot drift.
"""

from __future__ import annotations

from pathlib import Path
from typing import Literal

import yaml
from pydantic import BaseModel, ConfigDict, Field

from .. import paths
from ..llm import load_routing

GATE_MODES: tuple[str, ...] = ("human", "auto", "off")
STAGE_KINDS: tuple[str, ...] = ("tier0", "llm", "opus")


class StageGate(BaseModel):
    """One stage's gate. Hash-bound names come from `studio.gates.GATE_NAMES`."""

    model_config = ConfigDict(extra="forbid")

    name: str
    mode: Literal["human", "auto", "off"] = "human"
    file: str | None = None  # production-relative; needed for explicit gates (8_preview)


class Stage(BaseModel):
    model_config = ConfigDict(extra="forbid")

    kind: Literal["tier0", "llm", "opus"]
    role: str | None = None
    prompt: str | None = None
    task: str | None = None
    reads: list[str] = Field(default_factory=list)
    writes: list[str] = Field(default_factory=list)
    accept: list[str] = Field(default_factory=list)
    run: list[str] = Field(default_factory=list)
    gate: StageGate | None = None
    budget_kind: str | None = None


class Format(BaseModel):
    model_config = ConfigDict(extra="forbid")

    stages: list[str]


class OpusConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")

    command: list[str]
    budget: dict[str, int]
    reason: str


class Pipeline(BaseModel):
    model_config = ConfigDict(extra="forbid")

    formats: dict[str, Format]
    stages: dict[str, Stage]
    opus: OpusConfig
    reviewer_role: str


def load_pipeline(root: Path | None = None) -> Pipeline:
    """Parse and validate `config/pipeline.yaml` for one repo root."""
    base = Path(root) if root is not None else paths.ROOT
    config_path = base / "config" / "pipeline.yaml"
    raw = yaml.safe_load(config_path.read_text(encoding="utf-8")) or {}
    pipeline = Pipeline(**raw)
    validate(pipeline, base)
    return pipeline


def validate(pipeline: Pipeline, root: Path | None = None) -> None:
    """Cross-check the registry against itself and `config/models.yaml`."""
    base = Path(root) if root is not None else paths.ROOT
    routing = load_routing(base / "config" / "models.yaml")

    if pipeline.reviewer_role not in routing.roles:
        raise ValueError(
            f"reviewer_role {pipeline.reviewer_role!r} is not a role in config/models.yaml"
        )
    for name, stage in pipeline.stages.items():
        if stage.kind == "llm":
            if not stage.role:
                raise ValueError(f"stage {name!r}: kind llm needs a role")
            if stage.role not in routing.roles:
                raise ValueError(
                    f"stage {name!r}: role {stage.role!r} is not in config/models.yaml "
                    f"(have: {', '.join(sorted(routing.roles))})"
                )
        if stage.kind == "opus":
            if not stage.budget_kind:
                raise ValueError(f"stage {name!r}: kind opus needs budget_kind")
            if stage.budget_kind not in pipeline.opus.budget:
                raise ValueError(
                    f"stage {name!r}: budget_kind {stage.budget_kind!r} is not in "
                    f"opus.budget ({', '.join(sorted(pipeline.opus.budget))})"
                )
        if stage.kind == "tier0" and not stage.run:
            # allowed: a gate-only stage such as music_pick, so no error here
            pass
        if stage.gate is not None and stage.gate.mode not in GATE_MODES:
            raise ValueError(
                f"stage {name!r}: gate mode {stage.gate.mode!r} not in {', '.join(GATE_MODES)}"
            )
    for format_name, format_spec in pipeline.formats.items():
        for stage_name in format_spec.stages:
            if stage_name not in pipeline.stages:
                raise ValueError(
                    f"format {format_name!r}: unknown stage {stage_name!r}"
                )


def substitutions(
    root: Path, slug: str, topic: str = "", style: str | None = None
) -> dict[str, str]:
    """The placeholder values for one production. `{prod}` is repo-root-relative."""
    return {
        "root": str(Path(root).resolve()),
        "slug": slug,
        "prod": f"productions/{slug}",
        "style": style or "",
        "topic": topic,
    }


def expand(text: str, subs: dict[str, str]) -> str:
    """Replace the `{placeholders}` in a command or prompt line."""
    for key, value in subs.items():
        text = text.replace("{" + key + "}", value)
    return text
