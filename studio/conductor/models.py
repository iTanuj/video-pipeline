"""`opencode run -m <id>` identifiers for a role, from `config/models.yaml`.

The conductor launches cheap-model workers through `scripts/oc_worker.sh`, which
speaks `opencode` model ids, not models.yaml keys: an `opencode`-kind provider
uses its spec id unchanged, the Hive backup is addressed as `hiveai/<spec id>`.
Order is the fallback order from models.yaml (OpenCode Go first, Hive last).
"""

from __future__ import annotations

from pathlib import Path

from .. import paths
from ..llm import load_routing, resolve


def opencode_ids(role: str, root: Path | None = None) -> list[str]:
    """Ordered `-m` ids for `role`. Raises for an unknown or tier-3 role."""
    base = Path(root) if root is not None else paths.ROOT
    routing = load_routing(base / "config" / "models.yaml")
    entry = routing.roles.get(role)
    if entry is None:
        raise KeyError(role)
    if entry.tier >= 3 or entry.manual_only:
        raise ValueError(
            f"role {role!r} is tier {entry.tier} (manual-only tier 3): an llm stage "
            "never uses it; use an opus stage instead"
        )
    ids: list[str] = []
    for spec in resolve(role, routing):
        if spec.tier >= 3:
            raise ValueError(f"role {role!r}: model {spec.key!r} is tier 3")
        provider = routing.providers[spec.provider]
        if provider.kind == "opencode":
            ids.append(spec.id)
        elif spec.provider == "hive":
            ids.append("hiveai/" + spec.id)
        else:
            raise ValueError(
                f"role {role!r}: model {spec.key!r} on provider {spec.provider!r} "
                "has no opencode id (only opencode- and hive-kind providers run here)"
            )
    if not ids:
        raise ValueError(f"role {role!r} resolves to no usable model")
    return ids
