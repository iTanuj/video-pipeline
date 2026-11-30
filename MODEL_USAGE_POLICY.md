## Relationship to the Main Production Plan

This document governs model selection, model routing,
escalation and premium usage for the project described in:

[Video Production Master Plan](./VIDEO_PRODUCTION_PLAN.md)

The master plan defines production objectives, architecture
and implementation milestones.

This document defines the model allocation and cost constraints
that must be respected throughout those milestones.

Both documents must be followed together.

# CRITICAL ARCHITECTURAL REQUIREMENT: MULTI-MODEL, COST-AWARE PRODUCTION

This is a core requirement, not an optional optimization.

I have access to multiple model providers and I DO NOT want this project to consume Claude Pro usage for routine work.

My available model sources include:

**OpenCode Go (PRIMARY cheap-model provider, updated 2026-11-23)**
- DeepSeek V4.1 Flash (`opencode-go/deepseek-v4.1-flash`): default worker
- GLM 5.3 Flash (`opencode-go/glm-5.3-flash`): fallback / independent checker
- Tier-2 `reviewer` (TEXT, user OK 2026-11-24): `opencode-go/deepseek-v4-pro` first, `opencode-go/glm-5.3` second (both verified text-only: no image input). They adjudicate from `qa_report.json` and the vision critique text.
- Tier-2 `image_reviewer` (IMAGES, user OK 2026-11-24): `opencode-go/muse-spark-1.3-contributor` (verified: reads images). Use it to look at stills, contact sheets and frames.
- GPT 6 Luna (`opencode-go/gpt-6-luna`): allowed Tier-1 option; no fixed role until a trial

**HiveAI (BACKUP provider, kept configured)**
- DeepSeek V4.1 Flash (`hiveai/deepseek-ai/deepseek-v4.1-flash-1017`)
- GLM 5.3 Flash (`hiveai/zai-org/glm-5.3-flash`)
- Use when OpenCode Go is down, over quota or rate-limited.

Provider rule: OpenCode Go (the 3 models above) primary, Hive backup; no other providers without asking the user. The user may pin a specific model for a specific job; that is a per-job decision, not a policy change.

**Free-Pi**
- Particle-1
- DeepSeek V4.1 Flash

I may have additional models available through these providers.

You must inspect my actual OpenCode configuration and discover the available provider/model identifiers. Do not invent provider IDs or assume all models support identical context sizes, tools or capabilities.

## 1. Fundamental architecture

Build a MODEL-AGNOSTIC production pipeline.

Claude must NOT be the default orchestrator or implementation model.

A cheap/free model should be the default primary orchestrator.

Claude should function as an expensive specialist that is explicitly invoked only for tasks where its additional creative or reasoning capability provides meaningful value.

The objective is to maximize:

CREATIVE QUALITY / PREMIUM MODEL USAGE

Not simply minimize token consumption at any cost.

## 2. Model tiers

Implement four tiers.

### Tier 0 — Deterministic tools

Use scripts and standard software for tasks that do not require an LLM.

Examples:
- Rendering.
- Frame extraction.
- Contact sheet creation.
- Audio analysis.
- Video metadata extraction.
- Duration calculation.
- JSON validation.
- Subtitle timing checks.
- Image dimensions.
- Linting.
- Testing.
- Caching.
- File organization.

Never spend model tokens on deterministic tasks.

### Tier 1 — Cheap/free models

These should handle the majority of production tasks.

Prioritize:
- DeepSeek V4.1 Flash.
- GLM 5.3 Flash.
- Particle-1.
- Other available free or inexpensive models.

Tasks include:
- Repository exploration.
- Research extraction.
- Script drafts.
- Headline and hook variations.
- Scene decomposition.
- Storyboard generation.
- Structured JSON generation.
- Asset prompts.
- Remotion implementation.
- Routine refactoring.
- Routine debugging.
- YouTube descriptions and metadata.

Test the available models against identical representative tasks before assigning their specialized responsibilities.

Do not automatically assume that one model is better simply because of its name.

### Tier 2 — Intermediate reasoning

Use a stronger available non-Claude model when the cheap model fails a task or when the task needs more reasoning.

Examples:
- Architectural decisions.
- Complex code debugging.
- Reviewing scene consistency.
- Comparing competing creative approaches.

Only use this tier when it provides a meaningful improvement.

### Tier 3 — Claude

Reserve Claude for:

- Establishing the initial visual identity.
- Important creative direction decisions.
- Evaluating competing storyboards.
- Reviewing visually weak sequences.
- Resolving high-impact creative disagreements.
- Difficult architectural problems that cheaper models cannot solve.

Claude must NOT be the routine implementation agent.

### Standing escalation: film builder (user decision, 2026-11-26)

Reason: the cheap-model Remotion pipeline took about 35 h for the 4:18 shark pilot, mostly in rework rounds. An Opus run with the lemo-opuscar style library made a better-looking 1-min film in under 30 min, and lemo-opuscar's styles are tuned for Opus. The user approved this escalation for every long-form video.

- **Role:** "Film builder" = Tier 3 (Claude Opus) running the lemo-opuscar workflow (treatment, style frames, animation, render) for long-form videos only, in `productions/<slug>/film/`, in a user-approved style from `harness/style/<slug>/`.
- **Inputs it receives, never re-derives:** the approved script, narration audio and word timings, music pick, and the brief. Research, fact-check, script, voice, music, QA and packaging stay on Tier 0/1.
- **One film-builder run per video**, plus at most one correction run after the user's preview review. Anything beyond that is a normal escalation (reason recorded, user told).
- **Log every run** (tokens where exposed, wall time, purpose) in `productions/<slug>/usage.jsonl`.
- Creating a niche style or thumbnail template (once per style) is the "initial visual identity" use above; a style, once approved, is reused, never re-invented per video.
- Shorts keep the Tier 1 Remotion pipeline.
- **Script writer, pilot only (user decision 2026-11-27):** two Tier 1 (DeepSeek) script rounds on the rent pilot were factually clean but read robotic and lost the user mid-way. For the lottery pilot, one Opus run writes the script AND a narration voice guide (`knowledge/VOICE_GUIDE.md`, good/bad examples). Research, fact-check and correction passes stay Tier 1. Later scripts go back to Tier 1 with the voice guide unless the user extends this.

## 3. Model routing and OpenCode configuration

Implement explicit model assignments for agents.

Suggested agents:

| Agent | Model tier |
|---|---|
| Orchestrator | Tier 1 |
| Scout (premises) | Tier 1 |
| Researcher | Tier 1 |
| Scriptwriter | Tier 1 |
| Storyboard designer | Tier 1 |
| Asset prompt engineer | Tier 1 |
| Remotion engineer | Tier 1 |
| Technical QA | Tier 0 + Tier 1 |
| Scout reviewer (blind picture test) | Tier 2 (= the `reviewer` role) |
| Creative director | Tier 3 |
| Film builder (long-form, lemo-opuscar) | Tier 3, standing escalation 2026-11-26 (see §2) |
| Advanced reviewer | Tier 2 or Tier 3 |

Important:
- Explicitly configure the model for every subagent.
- Never allow expensive-model inheritance accidentally.
- Claude must be manually invokable or require an explicit escalation decision.
- Keep the default primary session on a cheap model.
- Maintain provider-specific model identifiers in one configuration location.
- Make switching between providers straightforward.

Before implementing configuration, inspect current OpenCode documentation and the actual installed version.

Do not assume that separate provider subscriptions and API authentication methods are interchangeable.

## 4. Escalation policy

Implement the following escalation workflow:

1. Attempt the task using the cheapest suitable model.
2. Validate the result against acceptance criteria.
3. If validation fails, provide specific feedback and allow one correction.
4. For difficult unresolved tasks, obtain an independent review from a different cheap model or Tier 2 model.
5. Escalate to Claude only when:
   - The task has meaningful creative or technical importance.
   - Cheaper approaches have failed or disagree.
   - The expected quality improvement justifies premium usage.

Claude escalation must have an explicit reason recorded in the task metadata.

Do not escalate trivial formatting or implementation errors.

Allow manual override by me.

## 5. Premium usage budget

Establish these initial operating targets:

- Zero Claude calls for deterministic operations.
- Zero Claude calls for routine code generation.
- Zero Claude calls for routine bug fixing.
- At most one consolidated Claude creative review per video by default.
- A second Claude review is allowed only when the final preview has a significant unresolved problem.
- One-time creation of the initial visual identity and creative knowledge base.

These are initial budgets, not rigid restrictions that justify shipping poor work.

Track:
- Number of Claude invocations.
- Purpose of each invocation.
- Tokens/usage where the provider exposes them.
- Number of cheap-model attempts before escalation.
- Estimated premium usage per completed video.
- Time saved through escalation.

Warn me before exceeding the configured premium budget.

Never silently switch to Claude because a cheap provider is unavailable. Report the fallback and ask for approval when it would consume premium usage.

## 6. Persistent creative knowledge

This is especially important.

When Claude makes a valuable creative decision, save the resulting knowledge in reusable project documents.

Examples:

- STYLE_BIBLE.md
- VISUAL_PRINCIPLES.md
- MOTION_LANGUAGE.md
- STORYTELLING_RULES.md
- COMPONENT_DESIGN_GUIDE.md
- COMMON_VISUAL_MISTAKES.md

The cheap models must read and follow these documents.

Do not repeatedly ask Claude to rediscover the same visual principles.

Update these documents only when there is a meaningful improvement or a newly discovered pattern.

## 7. Minimize context consumption

Use structured files to transfer context between agents.

Do not repeatedly send entire conversation histories or repository contents.

Prefer small, focused inputs:
- Current script.
- Relevant storyboard scenes.
- Component interfaces.
- Specific visual references.
- Contact sheets.
- Concrete questions.

Keep intermediate artifacts persistent.

Agents should communicate through files with stable IDs and documented schemas wherever practical.

## 8. Quality must not be sacrificed

Do not interpret cost efficiency as accepting poor output.

A cheap model must not be allowed to approve its own bad creative work merely to save premium usage.

Use objective tests where possible, independent reviews when useful and selective human approval for subjective decisions.

The final quality of a video matters more than the number of model calls.

## 9. Model usage dashboard

Create a simple production analytics report.

For every video, track:

| Metric | Description |
|---|---|
| Total model calls | All providers |
| Cheap-model calls | Tier 1 |
| Intermediate calls | Tier 2 |
| Claude calls | Tier 3 |
| Premium usage | Wherever measurable |
| Failed attempts | By model |
| Human intervention | Minutes |
| Production time | Total elapsed working time |
| Final quality score | Against the project rubric |

Initially target at least 85% of AI tasks being handled by Tier 1 models, with deterministic tasks handled by Tier 0.

This percentage should be measured by task count, not confused with token percentage.

## 10. Revised 30-day implementation schedule

### Days 1–3: Model and project audit
- Inspect all available providers.
- Enumerate working model IDs.
- Test each model against representative tasks.
- Establish a cheap default orchestrator.
- Create a model-routing matrix.
- Measure baseline production time and usage.

### Days 4–7: Creative knowledge foundation
- Use Claude selectively to develop the visual identity.
- Create persistent creative reference documents.
- Create example storyboards.
- Test whether cheap models can follow the visual style guide.
- Avoid repeated Claude calls for rediscovering established decisions.

### Days 8–14: Component development
- Use cheap models to implement reusable Remotion components.
- Test implementations automatically.
- Escalate only difficult problems.
- Keep the system model-independent.

### Days 15–21: Automated production
- Implement the topic-to-render workflow.
- Keep orchestration and implementation on cheap models.
- Introduce controlled premium escalation.
- Implement visual quality checks.

### Days 22–30: Real-world evaluation
- Produce at least three videos.
- Compare quality with the original baseline.
- Track premium usage per video.
- Measure human intervention.
- Identify models that perform best for each task.
- Refine routing rules.

## 11. First implementation priority

Before building the video automation pipeline, create the model-routing foundation.

I want to be able to replace the default model without restructuring the project.

The production pipeline should not be coupled to Claude, DeepSeek, GLM or any single provider.

Start by inspecting my actual environment and proposing an implementation that works with the providers I already have configured.

Be honest about limitations. Do not claim a task is automated if I still need to manually move data between agents.

The ultimate goal:

A production studio where inexpensive models do the heavy lifting, deterministic tools handle mechanical work, and Claude supplies creative intelligence only when it is genuinely worth paying for.

# NOTE: even for VIDEO_PRODUCTION_PLAN, for "labor work only" sub-agents, try to use the OpenCode Go models (primary; Hive is the backup, see the provider rule above).