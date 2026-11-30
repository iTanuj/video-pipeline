# niche-scan

Topic research for the pipeline: finds science/curiosity YouTube niches where small
channels are breaking out, so topic selection is driven by live demand instead of a
guess. Deterministic — all fetching and ranking happens locally (yt-dlp + channel page
scrape); no API keys and no model calls.

```bash
python3 tools/niche-scan/niche_scan.py                 # core set, ~6-8 min
python3 tools/niche-scan/niche_scan.py --set full --channels 260
python3 tools/niche-scan/niche_scan.py --report-only   # re-rank today's cache, 0.2 s
python3 tools/niche-scan/niche_scan.py --help
```

Writes `research/niche-scan-<date>.md` and prints a ~40-line digest to stdout.
Caches land in `.cache/niche-scan/`; same-day re-runs are instant.

Requires `yt-dlp`: `python3 -m pip install --user -U yt-dlp`.

The agent-facing usage guide (how to read the digest, which flags matter) lives in the
skill at `~/.agents/skills/youtube-niche-scan/SKILL.md`, which points here.
