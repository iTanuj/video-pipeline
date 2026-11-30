# niche-radar

Weekly NICHE RADAR: measures every candidate niche in `seeds.yaml` the same way and
writes a dated snapshot plus a plain-language digest, so "this niche is still early"
becomes a trend (rising breakout rate, new channels winning, low saturation) rather
than a guess.

Deterministic: YouTube search autocomplete + a yt-dlp search harvest + a channel-page
profile scrape (all through `tools/niche-scan`). No API keys, no model calls, no
personal data.

```bash
python3 tools/niche-radar/radar.py                       # all niches, full scan (~10-20 min)
python3 tools/niche-radar/radar.py --niches money-psychology,engineering-logistics
python3 tools/niche-radar/radar.py --channels-per-niche 12 --candidates-per-niche 40
python3 tools/niche-radar/radar.py --report-only         # recompute from today's caches, 1 s
python3 tools/niche-radar/radar.py --help
```

Via the console script: `studio radar --run`, `studio radar --report-only`, or plain
`studio radar` to print the newest digest table (no network).

Writes `research/niches/radar-<date>.json` (the snapshot the next week diffs against)
and `research/niches/radar-<date>.md` (the digest). The last stdout line is the .md
path. Caches land in `.cache/niche-radar/` (`expand-<date>.json`,
`harvest-<date>-<niche>.jsonl`, `channels-<date>.json`); same-day re-runs are instant.

Requires `yt-dlp`: `python3 -m pip install --user -U yt-dlp`.

## What it measures per niche

| metric | meaning |
|---|---|
| `videos`, `channels` | long-form (>= 180 s) uploads found by this niche's queries, and their channels |
| `demand`, `demand_n` | typical views of a recent **hit**: the median of the 30 most-viewed uploads aged <= 30 days among profiled channels (`demand_n` says how many videos that median is over); `null` when fewer than 5 exist. The median of every harvested upload is not demand: most of them are tiny |
| `breakout_rate` | share of recent uploads (<= 60 days, channel subs known) on channels with < 10k subs at >= 50x subs in views; `breakout_denominator` says how many uploads that share is over |
| `breakouts` | up to 8 of those videos, biggest multiple first |
| `newcomers` | channels whose oldest listed upload is <= 120 days old and that already have a breakout |
| `small_win_share` | of the 50 most-viewed recent measured videos, the share that come from channels with < 10,000 subs |
| `big_view_share` | share of the views of the niche's recent (<= 60 days) measured videos that belong to channels with >= 100,000 subs |
| `top_channel_share`, `big_channels` | how much one channel owns the harvest; how many profiled channels have >= 100k subs (a sample description, not a lifecycle input) |
| `lifecycle`, `confidence` | Emerging / Rising / Crowded / Saturated, or Unknown with `confidence: low`; rules and note below |
| `subtopics` | top 6 title bigrams among the breakouts (stopwords removed) |
| `spill`, `spill_examples` | videos dropped by the relevance gate, and the 3 biggest dropped titles |
| `unusable_queries` | queries where more than 20% of rows had no views or no channel |
| `trend` | breakout-rate delta, demand % change and newcomers delta vs the newest previous snapshot |

Videos are assigned to the niche whose query found them, so a video two niches find
counts in both, but only after the relevance gate below has accepted its title.

## Relevance gate (why off-topic videos are dropped)

YouTube search answers almost any query with the same trending videos. In the
2026-11-28 run, GTA 6 videos were 8.9% of the money-psychology harvest and 17.8% of
engineering, and every top breakout, which inflated demand, breakout rate and
newcomers for the wrong reason.

So every harvested video must pass a title gate before it can affect any metric,
before channel selection and before profiles:

- **vocabulary** = content words (lowercase, stopwords removed, simple plural folding)
  from the niche's `seeds`, its expanded autocomplete queries, and its optional
  `keywords:` list in `seeds.yaml`;
- **generic words** (`video`, `guide`, `explained`, `top`, `mistakes`, `feel`, `work`,
  ...) never enter the vocabulary, so a title matching only those is dropped;
- **off-topic words** (`OFF_TOPIC` in `radar.py`: `gta`, `gameplay`, `walkthrough`,
  `minecraft`, `roblox`, `trailer`, `mv`, `lyrics`, `reaction`, `asmr`, `unboxing`, ...;
  `official music video` is matched as a phrase) drop a title for every niche, even when
  its vocabulary matches. The exception is a niche whose own `keywords:` names that word:
  a trucking niche that lists `trailer` keeps "How a trailer hitch works";
- a video counts when its title shares **at least one** vocabulary word and carries no
  off-topic word, otherwise it is spill: counted in `spill`, never selected, never
  profiled.

The digest prints `filtered N off-topic videos (e.g. ...)` with the 3 biggest dropped
titles, so a human can check the filter instead of trusting it.

A gate is a word match, not a classifier: a title that avoids the off-topic list and
shares a niche word gets through. The gate removes the ceiling; the `spill_examples`
line is how you see what is left. In the 2026-11-28 snapshot it removed 2 of the 4
breakouts: "15 Ways to Make Money in GTA 6" in money psychology and "GTA 5 Android
Port" in engineering.

`--report-only` builds the vocabulary from the queries recorded in the harvest cache, so
a recompute filters exactly what the harvest run did, whatever query cap it used.

Rows with no `channel_id` or no `views` are counted as `unusable` per query and
reported in the digest when they are more than 20% of that query's rows — a query like
"psychology of spending" that returns 549 unreadable rows out of 549 is a sampling
hole, not thin demand.

## Which channels get profiled

Every niche profiles the union of two sets, and the digest states it as
"profiled N channels (I incumbents + C candidates)":

- **incumbents**: `--channels-per-niche` channels by summed views of their harvested
  videos (default 40);
- **candidates**: up to `--candidates-per-niche` channels (default 40) ranked by their
  *single best* harvested long-form video, excluding channels already chosen, plus any
  channel whose video title was harvested under 2+ of the niche's queries (cross-query
  signal). Cross-query channels count toward the cap but are never dropped for it.

Incumbents alone select only channels that are already big, so `breakout_rate` and
`newcomers` would be 0 by construction: a breakout is a channel under 10k subs, and such
a channel never ranks by summed views. The candidate half is what catches a 2k-sub
channel with one 300k-view video.

`breakout_rate` = breakout videos / recent videos whose channel subs are known (age <=
60 days, from the channel profile), so the rate is over a real sample. Ages come from the
channel profile, so `demand`, `breakout_rate`, `newcomers` and both shares are measured
over the profiled channels of the niche, while `top_channel_share` and
`videos`/`channels` cover the whole harvest.

## Lifecycle

The label is decided in this order, and every cut is a share of views or a minimum
sample size, never a count of big channels. A count says how many channels were
sampled, not how crowded the niche is: the 2026-11-28 full scan profiled ~500 channels
per niche, so every niche cleared the old absolute cuts and 7 of 9 read "Crowded". The
same market sampled at 40 channels would have read differently.

1. **Unknown** (`confidence: low`, with the reason in `confidence_note`) when fewer than
   20 recent measured videos exist, or no profiled channel is under 10k subs. The sample
   then cannot say anything; it is not evidence of saturation.
2. **Emerging** when `small_win_share >= 0.20`, `big_view_share < 0.40` and
   `newcomers >= 3`.
3. **Saturated** when `big_view_share >= 0.80` and `small_win_share < 0.05`.
4. **Crowded** when `big_view_share >= 0.60`.
5. **Rising** otherwise.

The thresholds were not tuned to a result: on the 2026-11-28 full scan this reads one
Rising, one Emerging and seven Crowded, which is what the shares say.

Keep `--channels-per-niche`, `--candidates-per-niche`, `--window` and the seeds unchanged
between weekly runs or the trend deltas compare different samples. Shares survive a
sample-size change; the trend still compares like with like.

All cutoffs live in one `THRESHOLDS` dict at the top of `radar.py`; change a number
there, not in the metric code, so weekly numbers stay comparable.

## Seeds

`seeds.yaml` is user-editable: one entry per niche with `id`, `name`, viewer-phrased
`seeds` (queries a person would type), optional `keywords` (8-15 strong topic words for
the relevance gate, e.g. money psychology: money, spending, save, budget, debt, rich,
wealth, frugal, impulse, habit), `rpm_band`, `risk`, `style_fit` and `report_score`.
The studio UI will edit this file later. Adding a niche is one block; `--niches` limits
a run to the ids you name.

## Weekly schedule (not installed)

`launchd/com.levertheory.niche-radar.plist.template` runs `studio radar --run` every Monday at
06:00 local, with the repo as WorkingDirectory and `.work/logs/radar.log` for output.
It is a template only: `__REPO__` stands for this checkout's path, because a plist cannot
know where you cloned the repo. Install it when you want the schedule.

```bash
# generate it for this checkout, then load it:
sed "s|__REPO__|$PWD|g" tools/niche-radar/launchd/com.levertheory.niche-radar.plist.template \
  > ~/Library/LaunchAgents/com.levertheory.niche-radar.plist
launchctl load ~/Library/LaunchAgents/com.levertheory.niche-radar.plist
# stop and remove:
launchctl unload ~/Library/LaunchAgents/com.levertheory.niche-radar.plist
rm ~/Library/LaunchAgents/com.levertheory.niche-radar.plist
```

`launchctl load` runs on login and on the schedule; add `RunAtLoad` if you also want a
run at login.
