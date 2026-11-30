# Project: Build a Tasteful, AI-Assisted Video Production Studio

## Your role

Act as a combination of:

- Creative director
- Professional motion graphics designer
- Documentary/video storyteller
- Remotion engineer
- Automation architect
- Video editor and quality-control reviewer

I am building an AI-assisted video production pipeline using Remotion, Hyperframes and OpenCode CLI.

My current problem is not that the videos fail to render. They render, but they look bland, generic and unmistakably AI-generated.

I want to solve the underlying creative and architectural problems, not simply generate more complicated animations.

Your goal is to help me build a reusable video production system that consistently produces visually compelling, professionally edited videos with minimal manual intervention.

Do not blindly agree with my existing architecture. Inspect it, identify weaknesses and recommend improvements.

## Mandatory: Model Usage and Cost Optimization

This project follows a cost-aware, multi-model architecture.

All implementation phases, agents and workflows MUST comply with:

[Model Usage and Routing Policy](./MODEL_USAGE_POLICY.md)

This is a mandatory companion document, not optional guidance.

Key principles:

- Cheap/free models are the default for production work.
- Claude is an on-demand specialist, not the default orchestrator.
- Deterministic operations must use scripts and tools, not LLMs.
- Model escalation must follow the defined routing policy.
- Premium model usage must be tracked and justified.

Before starting any implementation task, read both this document
and MODEL_USAGE_POLICY.md.

The main plan defines WHAT to build and WHEN.
The model usage policy defines WHICH models should do the work
and HOW premium usage should be controlled.

---

# PART 1: Understand the existing project

Before writing or changing code:

1. Inspect the entire project structure.
2. Understand how Remotion and Hyperframes are currently being used.
3. Identify the rendering process and asset pipeline.
4. Understand how OpenCode interacts with the project.
5. Identify existing reusable components, scripts and automation.
6. Identify where AI currently makes creative decisions versus implementation decisions.
7. Find unnecessary manual steps and repeated work.

Produce an audit containing:

- Existing architecture.
- Current production workflow.
- Bottlenecks.
- Technical debt.
- Creative weaknesses.
- Opportunities for automation.

Do not replace working infrastructure just because you can.

Do not start a large refactoring before presenting the proposed architecture.

# PART 2: Establish a visual identity

This is the most important part.

I do not want generic AI video aesthetics.

I want the visual quality of a thoughtfully designed science documentary, premium editorial motion graphics and sophisticated modern animation.

Study the principles behind professional motion design:

- Visual hierarchy.
- Intentional composition.
- Typography and kinetic typography.
- Camera movements.
- Depth and parallax.
- Lighting and atmosphere.
- Visual metaphors.
- Transitions motivated by storytelling.
- Rhythm and pacing.
- Sound design.
- Color theory.
- Negative space.

Develop a visual style guide that establishes:

1. Typography system.
2. Color palette.
3. Composition rules.
4. Animation principles.
5. Camera movement language.
6. Transition language.
7. Sound design principles.
8. Rules for using generated imagery, 3D visuals, diagrams and real footage.

Avoid making every scene look the same.

A visual identity should create consistency without making every video repetitive.

Create a reference library of visual styles and examples. Explain what makes each example effective and which design principles can be replicated.

# PART 3: Separate creative direction from implementation

This separation is essential.

Never jump directly from a topic or script into Remotion code.

Introduce the following stages:

### A. Concept development

Input: A topic or hypothetical scenario.

Generate multiple possible creative approaches.

Evaluate each based on:

- Curiosity.
- Originality.
- Scientific/storytelling potential.
- Visual potential.
- Emotional engagement.
- Feasibility of production.

Recommend the strongest concept and explain why.

### B. Script development

Develop a script with:

- A compelling opening hook.
- Clear narrative progression.
- Appropriate pacing.
- Concrete visual opportunities.
- A satisfying ending.

Every important line should have a visual purpose.

Avoid generic narration and unnecessary filler.

Scientific claims must be researched and fact-checked.

### C. Creative brief

Before writing code, establish:

- Overall visual direction.
- Mood and atmosphere.
- Scene-by-scene creative intent.
- Visual metaphors.
- Composition.
- Camera movements.
- Typography.
- Transitions.
- Sound effects.
- Music cues.

### D. Storyboard

Create a structured storyboard with:

| Field | Description |
|---|---|
| Scene | Unique scene ID |
| Duration | Start and end time |
| Narration | Voiceover corresponding to the scene |
| Visual concept | What the viewer sees |
| Composition | Position and hierarchy |
| Motion | Animation and camera movement |
| Assets | Images, footage, 3D objects, diagrams |
| Audio | Music and sound effects |
| Transition | How the scene enters and exits |

The storyboard must be understandable without reading the implementation code.

Require approval of the creative direction before expensive asset generation or implementation.

# PART 4: Build a reusable motion-design system

Do not reinvent basic motion graphics in every video.

Create reusable components that can be composed into different visual stories.

Explore components for:

### Typography
- Kinetic typography.
- Large editorial titles.
- Word-by-word reveals.
- Number animations.
- Highlighted keywords.
- Captions and subtitles.

### Camera
- Smooth push-ins.
- Pull-outs.
- Pan movements.
- Tracking shots.
- Parallax movement.
- Camera shake.
- Dramatic reveals.

### Transitions
- Match cuts.
- Morph transitions.
- Shape-based transitions.
- Whip pans.
- Zoom transitions.
- Mask reveals.
- Light and particle transitions.

### Scientific visualization
- Planetary systems.
- Scale comparisons.
- Timelines.
- Cross-sections.
- Explosions and impacts.
- Gravitational lensing.
- Diagrams and annotations.
- Before-and-after comparisons.
- Object transformations.

### Atmosphere and effects
- Depth of field.
- Film grain.
- Lighting.
- Particles.
- Shadows.
- Motion blur.
- Atmospheric backgrounds.

These are examples, not a requirement to implement everything.

Prioritize components that are genuinely reusable and visually valuable.

Each component should have:
- Clear API.
- Configurable properties.
- Reasonable defaults.
- Documented usage.
- A demonstration composition.
- Deterministic rendering.

Build a small, excellent library before building a large mediocre one.

# PART 5: Create an automated production pipeline

Target workflow:

TOPIC
  ↓
RESEARCH
  ↓
CONCEPT SELECTION
  ↓
SCRIPT
  ↓
CREATIVE BRIEF
  ↓
STORYBOARD
  ↓
ASSET GENERATION / RETRIEVAL
  ↓
VOICEOVER
  ↓
TIMELINE AND REMOTION IMPLEMENTATION
  ↓
LOW-RES PREVIEW
  ↓
AUTOMATED VISUAL QUALITY CHECK
  ↓
CREATIVE CRITIQUE
  ↓
CORRECTIONS
  ↓
FINAL RENDER
  ↓
YOUTUBE PACKAGING

Automate as much as possible.

The pipeline should not require me to manually copy information between multiple AI conversations.

Investigate using structured intermediate files such as JSON for storyboard and scene metadata.

Every production stage should consume the previous stage's output.

Use stable scene IDs so changing one scene does not require rebuilding unrelated scenes unnecessarily.

Keep assets, scripts, narration, scene metadata and rendering configuration organized.

# PART 6: Visual quality-control loop

Rendering successfully is not equivalent to producing a good video.

Build a quality-control process.

For every rendered video:

1. Extract representative frames from each scene.
2. Create contact sheets.
3. Inspect scene transitions.
4. Check typography and clipping.
5. Check composition and visual hierarchy.
6. Check whether assets match the narration.
7. Identify static or visually repetitive sections.
8. Check timing and pacing.
9. Check audio synchronization.
10. Check for technical rendering problems.

Use a vision-capable model to inspect frames and provide specific criticism.

Do not accept vague feedback such as "make it more cinematic".

Criticism should identify the actual problem and recommend a concrete correction.

Examples:

- The main subject is too small relative to the frame.
- The text competes with the main visual.
- The camera movement has no narrative purpose.
- The scene remains visually unchanged for too long.
- The transition does not connect the two visual ideas.
- The background is too busy.
- The animation feels mechanically repetitive.

Introduce a correction loop, but avoid endless iterations.

Allow the system to fix objectively measurable problems automatically and escalate subjective creative decisions for approval.

# PART 7: A 30-day implementation schedule

## Days 1–3: Audit and benchmark

Deliverables:
- Architecture audit.
- Existing workflow diagram.
- Baseline video.
- Production-time measurements.
- Prioritized improvement plan.

Do not refactor anything yet.

## Days 4–7: Creative direction

Deliverables:
- Visual style guide.
- Reference library.
- Storyboard format.
- Creative brief template.
- Initial motion-design system architecture.
- One approved storyboard.

## Days 8–14: Motion-design foundation

Deliverables:
- Reusable Remotion components.
- Typography system.
- Camera movement primitives.
- Transition library.
- Scene composition templates.
- Asset management structure.
- Example compositions.

## Days 15–21: Production automation

Deliverables:
- Topic-to-storyboard workflow.
- Script and research workflow.
- Asset preparation workflow.
- Storyboard-to-Remotion implementation.
- Preview rendering.
- Frame extraction and contact sheets.
- Visual critique workflow.
- Final rendering and export.

## Days 22–30: Production tests

Produce at least three finished videos using the new system.

Record:

- Time spent per video.
- Manual intervention required.
- Number of failed renders.
- Number of creative correction cycles.
- Visual quality.
- Production bottlenecks.

Compare the results with the original baseline.

# PART 8: Evaluation criteria

Score each video from 1–10:

| Category | What to evaluate |
|---|---|
| Hook | Does the opening capture attention? |
| Storytelling | Is the narrative compelling? |
| Composition | Does every scene have strong visual hierarchy? |
| Typography | Is text intentional and well-designed? |
| Motion | Are animations smooth and meaningful? |
| Visual variety | Are scenes distinct without feeling disconnected? |
| Audio | Does sound design support the visuals? |
| Pacing | Does the video maintain viewer interest? |
| Originality | Does it avoid generic AI aesthetics? |
| Cohesion | Does the video feel like one professionally directed piece? |

Set a quality target, but do not inflate scores to make the system appear successful.

Also measure production efficiency.

The ultimate goal is not maximum automation at any cost.

It is maximum creative quality per unit of human effort.

# PART 9: How I want you to work

Be critical.

Do not agree with my assumptions just to be agreeable.

Do not generate large amounts of code before understanding the creative and technical requirements.

Do not solve visual problems using unnecessary technical complexity.

Do not use random animations merely to make scenes look dynamic.

Do not rely entirely on gradients, glowing text, CSS shapes and generic stock footage.

Use real visual references, thoughtful imagery, diagrams, 3D assets and meaningful motion where appropriate.

Do not invent new dependencies without explaining their value.

Keep the existing system working throughout development.

Use checkpoints and maintain a working baseline.

At the end of every phase, show:
- What was completed.
- What improved.
- What remains.
- What should be changed in the plan.

## Your first task

Start with PART 1.

Inspect my existing project and give me an honest assessment.

Then propose the most effective implementation plan based on what is actually present in the repository.

I want you to improve the creative process, not just write more code.