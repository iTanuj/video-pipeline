"""The conductor: a file-backed state machine that runs pipeline stages in order.

`config/pipeline.yaml` is the stage registry, `productions/<slug>/` is the state
(conductor.json, events.jsonl, notes.jsonl, usage.jsonl), and nothing here keeps
in-memory state between calls. The Studio web UI calls the same functions.
"""

from __future__ import annotations

__all__ = ["engine", "jobs", "models", "opus", "registry", "state", "worker"]
