# Project-wide Instructions

Before performing any work in this repository:

1. Read VIDEO_PRODUCTION_PLAN.md.
2. Read MODEL_USAGE_POLICY.md.
3. Follow both documents throughout the task.

MODEL_USAGE_POLICY.md is mandatory for every agent,
including subagents.

Never default to Claude for routine work.

Always follow the configured model-routing and escalation policy.
Do not silently escalate to premium models.

When spawning subagents, ensure they inherit or explicitly
load these project instructions.

Long-form films are built by one Opus "film builder" run per video
with the lemo-opuscar style library (standing user-approved escalation,
2026-11-26; see MODEL_USAGE_POLICY.md §2). Everything else stays on
cheap models. Plan: research/multi-niche-plan.md.