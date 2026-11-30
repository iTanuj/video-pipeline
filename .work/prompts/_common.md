# Worker rules (read first)

You are a coding worker in /Users/tanuj/Projects/video-pipeline-v2. Read AGENTS.md, config/models.yaml and AUDIT.md for context. Do NOT read the two long policy docs unless your task says so.

- Work ONLY inside /Users/tanuj/Projects/video-pipeline-v2. Never modify ~/Projects/video-pipeline (read-only reference) or any global config.
- Never print, log or commit secret values. Read API keys from environment variables only.
- Do not invent dependencies beyond those your task lists. Pin exact versions where the task says.
- Keep code small, typed and readable. No placeholder TODO stubs: everything you write must run.
- Finish by running the verification commands in your task and pasting their final output in your last message, followed by a short list of files created/changed. If a verification fails and you cannot fix it, say so plainly.
- Never build a filesystem path from request or user input (an upload filename, a slug, a query value) without validating it; save uploads under fixed names. (An upload once saved under the client filename, so "../x.csv" could escape.)
- Stop a server you started with `kill $!` (the PID you saved). NEVER use pgrep -f / pkill -f: your own opencode process has the task text in its command line, so a pattern match kills you. (A worker ended itself this way during a smoke test.)

Repeatable operations are scripts that report into `studio.tasks` (see `studio/tasks.py`). When one fails, read `.venv/bin/python -m studio.tasks why latest-failed`, fix the root cause, run it again. Never hide or retry past an error you have not understood.
