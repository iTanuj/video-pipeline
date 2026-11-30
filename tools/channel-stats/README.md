# channel-stats

Pulls the public numbers of one YouTube channel and writes them to
`research/channel-audit/public/`, so the long-form rule can ask "did the Short this
expands beat the channel's median?" with real numbers instead of a guess.

```bash
.venv/bin/studio channel-stats                       # the API when YOUTUBE_API_KEY is set
.venv/bin/studio channel-stats --force               # ignore the 15-minute cooldown
.venv/bin/studio channel-stats --no-api              # the old yt-dlp pull
.venv/bin/studio channel-stats --api                 # force the API path
.venv/bin/studio channel-stats --channel https://www.youtube.com/@SomeChannel
python3 tools/channel-stats/pull.py --no-thumbs      # numbers only
```

The API path is three requests (`tools/channel-stats/yt_api.py`): `channels.list`,
`playlistItems.list` and `videos.list`, one quota unit each, cached by ETag. It reads
the key from `YOUTUBE_API_KEY`, sends it in the `X-goog-api-key` header (never a URL,
never a file), refuses HTTP redirects so the key cannot follow one, and honours
`YT_API_BASE` only for a loopback host (127.0.0.1, localhost, ::1). A refresh is
refused inside a 15-minute cooldown unless `--force`.

`Studio.command` loads `YOUTUBE_API_KEY` and `GOOGLE_AI_STUDIO_API_KEY` from
`~/.zshrc` when Finder starts it without a shell profile: only the exact
`export NAME=value` lines, one `grep` each, never `source`, never echoed.

The `--no-api` path (and any machine without a key) uses `pull.py`: `yt-dlp` plus an
optional thumbnail download. Requires `yt-dlp` (`python3 -m pip install --user -U
yt-dlp`). No API key, no login, no cookies; only the thumbnails are downloaded, never
video or audio.

## Files it writes

| file | what |
|---|---|
| `videos.json` | one row per upload, oldest first: id, tab, title, upload_date, duration, view_count, like_count, comment_count, description, tags, thumbnail, webpage_url, days_since_upload, views_per_day |
| `videos.csv` | the same minus description and tags |
| `thumbs/<upload_date>_<id>.jpg` | each best thumbnail; the name comes from the data, never the title |
| `channel.json` | channel title, `channel_follower_count`, description, url |

The API path also keeps `research/channel-audit/api/`: `cache.json` (channel id, ETag
cached bodies, last success), `quota.json` (units per Pacific day, 30 days),
`snapshots/<stamp>.json` (the newest 400, for the Channel tab's changes and
sparklines).

`tab` is `short`, `long` or `stream`, from the `/shorts`, `/videos` and `/streams`
pages. `days_since_upload` and `views_per_day` are computed at pull time, so a stale
file says so plainly: `studio channel-stats` refreshes them, and `check_lane.py`
refuses a file older than `lane.long_form.stats_max_age_days`.

Steps 1-5 of `.work/prompts/audit_public_pull.md`; the local-match and notes steps are
not part of this tool.

Tests never touch the network: they put a fake `yt-dlp` on `PATH` and inject the
thumbnail fetch.

## watch time and retention (`yt_analytics.py`)

`yt_api.py` reads only public numbers. Watch time, retention curves and traffic sources
live behind a Google sign-in, so `yt_analytics.py` asks for two read-only scopes
(`yt-analytics.readonly`, `youtube.readonly`) through an OAuth client of type Desktop
app. It never asks for anything that could upload, edit or delete.

One setup, on the Mac that runs Studio:

1. In Google Cloud, create an OAuth client of type Desktop app.
2. Add yourself as a test user on the consent screen, or publish it (an unpublished
   app's sign-in expires after 7 days).
3. Enable YouTube Data API v3 and YouTube Analytics API.
4. Save the downloaded file at `~/.config/levertheory/client_secret.json`.

```bash
.venv/bin/studio yt-auth                # open the Google sign-in and save the token
.venv/bin/studio yt-auth --status       # connected or not, never the token
.venv/bin/studio yt-auth --disconnect   # delete the saved token
.venv/bin/studio channel-analytics      # refresh the numbers (6-hour cooldown)
.venv/bin/studio channel-analytics --force
.venv/bin/studio channel-analytics --probe   # which metrics this channel may read
```

The token is written `0600` at `~/.config/levertheory/yt_token.json`. `YT_OAUTH_DIR`
moves both files for tests; `YT_OAUTH_BASE`, `YT_ANALYTICS_BASE` and `YT_DATA_BASE` are
honoured only for a loopback host.

A refresh is three `reports.query` requests plus one retention query per video with no
fresh cached curve: per-video metrics, traffic sources, and views per day for the last
14 days (the newest day in that answer becomes `data_through`). Retention curves are
cached for 7 days, so most refreshes are the three channel requests alone. The first
refresh also probes, which is a handful of extra one-row queries.

A probe treats a 5xx as "unknown", not "unavailable": it retries once, then records
`"available": null` and tries retention on up to two other videos. Only a 4xx that
calls the metric unknown or unsupported marks a group unavailable. A refresh that
fetches at least one non-empty curve sets retention back to available.

| file | what |
|---|---|
| `research/channel-audit/analytics/latest.json` | `data_through` (the newest day Google returned), per-video metrics, traffic sources, which report groups Google refused (`unavailable`) |
| `research/channel-audit/analytics/retention/<id>.json` | one cached audience retention curve |
| `research/channel-audit/analytics/daily/` | one copy per day, the newest 100 |
| `research/channel-audit/analytics/capabilities.json` | the last probe's answer |

The Channel tab reads `latest.json` through `GET /api/channel/analytics`; the Learn tab
feeds a curve into the same import as an uploaded CSV through
`POST /api/productions/<slug>/learn/from-api`. Both are read-only, and neither ever
returns the token, the client secret or the client id.
