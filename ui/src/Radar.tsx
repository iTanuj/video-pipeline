/** Niche Radar: niche cards first (phone friendly), the map second. */

import { useCallback, useEffect, useState } from 'react'
import type { Niche, RadarIndex, RadarStatus, StyleInfo } from './api'
import { api, formatCount, formatDay, Unauthorized } from './api'
import { NICHE_STAGES, nicheStage } from './labels'
import RadarMap from './RadarMap'

const STAGE_MEANING: Record<string, string> = {
  Emerging: 'Small channels are winning and the big ones have not taken over yet.',
  Rising: 'Small channels win their share and no big channel owns the niche.',
  Unknown: 'There is not enough recent video data to tell.',
  Crowded: 'Big channels already take most of the recent views.',
  Saturated: 'Big channels take nearly all the views and small ones have stopped winning.',
}

const STAGE_CHIP: Record<string, string> = {
  Emerging: 'border-sky-400/50 bg-sky-400/15 text-sky-200',
  Rising: 'border-orange-400/50 bg-orange-400/15 text-orange-200',
  Unknown: 'border-line bg-panel-2 text-muted',
  Crowded: 'border-line bg-panel-2 text-white',
  Saturated: 'border-line bg-panel-2 text-muted',
}

const RISK_TEXT: Record<string, string> = {
  high: 'High risk: health and finance claims get a stricter fact-check',
  medium: 'Medium risk: claims get a fact-check',
  low: 'Low risk: no special rules',
}

/** The risk level in the words a non-technical reader needs. */
function riskChip(risk: string | null): string | null {
  if (!risk) return null
  return RISK_TEXT[risk.toLowerCase()] ?? `${risk} risk`
}

export default function Radar({
  onUnauthorized,
  onMake,
}: {
  onUnauthorized: () => void
  onMake: (style: string | null, topic: string) => void
}) {
  const [data, setData] = useState<RadarIndex | null>(null)
  const [styles, setStyles] = useState<StyleInfo[]>([])
  const [status, setStatus] = useState<RadarStatus | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [notice, setNotice] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)

  const load = useCallback(async () => {
    try {
      setData(await api.radar())
      setError(null)
    } catch (cause) {
      if (cause instanceof Unauthorized) return onUnauthorized()
      setError((cause as Error).message)
    }
  }, [onUnauthorized])

  useEffect(() => {
    void load()
    api
      .styles()
      .then(setStyles)
      .catch((cause: Error) => {
        if (cause instanceof Unauthorized) onUnauthorized()
      })
    api
      .radarStatus()
      .then(setStatus)
      .catch((cause: Error) => {
        if (cause instanceof Unauthorized) onUnauthorized()
      })
  }, [load, onUnauthorized])

  // While a scan runs: a fresh status and log tail every 5 s, then the new snapshot.
  useEffect(() => {
    if (!status?.running) return
    const timer = window.setInterval(() => {
      api
        .radarStatus()
        .then((next) => {
          setStatus(next)
          if (!next.running) void load()
        })
        .catch((cause: Error) => {
          if (cause instanceof Unauthorized) return onUnauthorized()
          setStatus((current) => (current ? { ...current, running: false } : current))
        })
    }, 5000)
    return () => window.clearInterval(timer)
  }, [status?.running, load, onUnauthorized])

  async function scanNow() {
    setBusy(true)
    setNotice(null)
    try {
      await api.radarScan()
      setStatus(await api.radarStatus())
    } catch (cause) {
      if (cause instanceof Unauthorized) return onUnauthorized()
      setNotice((cause as Error).message)
      try {
        setStatus(await api.radarStatus())
      } catch {
        // The 409 already told the story; the status panel can stay as it was.
      }
    } finally {
      setBusy(false)
    }
  }

  const approved = new Set(styles.filter((row) => !row.brand && row.has_style).map((row) => row.style))
  const snapshot = data?.snapshot ?? null
  const niches = [...(snapshot?.niches ?? [])].sort(
    (a, b) =>
      NICHE_STAGES.indexOf(nicheStage(a.lifecycle)) - NICHE_STAGES.indexOf(nicheStage(b.lifecycle)) ||
      b.breakout_rate - a.breakout_rate,
  )
  const running = status?.running ?? false

  return (
    <main className="mx-auto max-w-6xl px-4 py-6 sm:px-6 sm:py-8">
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <h1 className="text-2xl font-semibold">Niche Radar</h1>
          <p className="mt-1 text-sm text-muted">
            {snapshot
              ? `Measured from YouTube on ${formatDay(snapshot.date)}.`
              : 'No measurement yet. A scan fills this page.'}
          </p>
        </div>
        <button
          onClick={() => void scanNow()}
          disabled={running || busy}
          className="rounded-lg bg-accent px-4 py-2 text-sm font-semibold text-black disabled:opacity-50"
        >
          {running ? 'Scanning…' : busy ? 'Starting…' : 'Scan YouTube now'}
        </button>
      </div>

      <p className="mt-4 rounded-xl border border-line bg-panel px-4 py-3 text-sm text-muted">
        Early niches are where small, new channels are getting big views and the big channels have
        not moved in yet.
      </p>

      {notice && (
        <p className="mt-3 rounded-lg border border-red-400/40 bg-red-400/10 px-3 py-2 text-sm text-red-200">
          {notice}
        </p>
      )}

      {running && (
        <section className="mt-4 rounded-xl border border-sky-400/40 bg-sky-400/5 p-4">
          <p className="text-sm font-semibold text-sky-200">
            Scanning… this takes 10–20 minutes. You can leave this page.
          </p>
          <p className="mt-1 text-xs text-muted">The latest lines from the scan:</p>
          <pre className="mt-2 max-h-48 overflow-auto whitespace-pre-wrap rounded-lg bg-ink p-3 text-[11px] leading-relaxed text-muted">
            {status?.log_tail.length ? status.log_tail.join('\n') : 'Starting…'}
          </pre>
        </section>
      )}

      {error && (
        <div className="mt-4 rounded-xl border border-red-400/40 bg-red-400/10 p-4 text-sm">
          <p>Could not load the radar: {error}</p>
          <button
            onClick={() => void load()}
            className="mt-3 rounded-lg border border-line px-3 py-1.5 text-xs hover:border-accent"
          >
            Try again
          </button>
        </div>
      )}

      {!data && !error && <p className="mt-8 text-sm text-muted">Loading the radar…</p>}

      {data && !snapshot && !running && (
        <section className="mt-6 rounded-xl border border-line bg-panel p-5">
          <h2 className="text-lg font-semibold">No scan yet</h2>
          <p className="mt-2 max-w-2xl text-sm text-muted">
            A scan looks up what people search for in each niche, measures how the recent videos
            there are doing, and counts how many big channels already own the space. It writes a
            snapshot you can compare against the next one. It takes 10–20 minutes, needs no
            passwords, and costs nothing.
          </p>
          <p className="mt-2 text-sm text-muted">
            Press “Scan YouTube now” to get the first snapshot.
          </p>
        </section>
      )}

      {snapshot && niches.length === 0 && (
        <p className="mt-8 text-sm text-muted">The last scan found no niches to show.</p>
      )}

      {niches.length > 0 && (
        <ul className="mt-6 grid grid-cols-1 gap-4 lg:grid-cols-2">
          {niches.map((niche) => (
            <li key={niche.id} className="min-w-0">
              <NicheCard niche={niche} approved={approved} onMake={onMake} />
            </li>
          ))}
        </ul>
      )}

      {niches.length > 0 && <RadarMap niches={niches} />}
    </main>
  )
}

function NicheCard({
  niche,
  approved,
  onMake,
}: {
  niche: Niche
  approved: Set<string>
  onMake: (style: string | null, topic: string) => void
}) {
  const stage = nicheStage(niche.lifecycle)
  const styleFit = niche.style_fit && approved.has(niche.style_fit) ? niche.style_fit : null
  const risk = riskChip(niche.risk)
  const top = (niche.breakouts ?? []).slice(0, 3)
  const demand = niche.demand == null ? null : formatCount(niche.demand)
  const smallWin = niche.small_win_share
  const bigView = niche.big_view_share
  const shares = smallWin != null && bigView != null ? {
    small: Math.round(smallWin * 100),
    big: Math.round(bigView * 100),
  } : null

  return (
    <article className="flex h-full min-w-0 flex-col rounded-xl border border-line bg-panel p-4">
      <div className="flex flex-wrap items-center gap-2">
        <h2 className="mr-auto text-lg font-semibold">{niche.name}</h2>
        <span className={`rounded-full border px-2.5 py-0.5 text-[11px] ${STAGE_CHIP[stage]}`}>
          {stage}
        </span>
      </div>

      <p className="mt-1 text-xs text-muted">{STAGE_MEANING[stage]}</p>

      <p className="mt-3 text-sm">
        {demand
          ? `Typical views for a recent hit: ${demand}.`
          : 'Typical views for a recent hit: not enough data yet.'}
      </p>

      {shares ? (
        <p className="mt-2 text-sm leading-relaxed">
          Of the 50 most-watched recent videos, {shares.small}% came from channels under 10,000
          subscribers; channels over 100,000 take {shares.big}% of views; {niche.newcomers} new{' '}
          {niche.newcomers === 1 ? 'channel is' : 'channels are'} already winning.
        </p>
      ) : (
        <p className="mt-2 rounded-lg border border-line bg-panel-2 px-3 py-2 text-xs text-muted">
          Older scan: it did not measure the channel-size splits. The next scan fills them in.
        </p>
      )}

      {niche.confidence === 'low' && (
        <p className="mt-2 rounded-lg border border-amber-300/40 bg-amber-300/10 px-3 py-2 text-xs text-amber-200">
          Low confidence: the scan saw too few recent videos or no channel under 10k subscribers, so
          the stage is a guess. Treat it as unknown until the next scan.
        </p>
      )}

      <div className="mt-3 flex flex-wrap items-center gap-2 text-[11px]">
        {risk && (
          <span className="rounded-full border border-line bg-panel-2 px-2 py-0.5 text-muted">
            {risk}
          </span>
        )}
        <span className="rounded-full border border-line bg-panel-2 px-2 py-0.5 text-muted">
          {styleFit ? `Style: ${styleFit}` : 'Style: needs a new style'}
        </span>
      </div>

      <p className="mt-2 text-xs text-muted">{trendText(niche)}</p>

      {top.length > 0 && (
        <>
          <p className="mt-4 text-xs font-semibold uppercase tracking-wider text-muted">
            Videos winning right now
          </p>
          <ul className="mt-2 space-y-2">
            {top.map((row) => (
              <li key={row.id} className="min-w-0">
                <a
                  href={`https://www.youtube.com/watch?v=${encodeURIComponent(row.id)}`}
                  target="_blank"
                  rel="noreferrer"
                  className="flex min-w-0 gap-3 rounded-lg border border-line bg-panel-2 p-2 hover:border-accent/60"
                >
                  <img
                    src={`https://i.ytimg.com/vi/${encodeURIComponent(row.id)}/mqdefault.jpg`}
                    alt=""
                    loading="lazy"
                    width={96}
                    height={54}
                    className="h-14 w-24 shrink-0 rounded object-cover"
                  />
                  <span className="min-w-0">
                    <span className="block truncate text-xs font-medium">{row.title}</span>
                    <span className="mt-0.5 block truncate text-[11px] text-muted">
                      {row.channel} · ×{Math.round(row.multiple)} subs ·{' '}
                      {formatCount(row.views)} views
                    </span>
                  </span>
                </a>
              </li>
            ))}
          </ul>
        </>
      )}

      {(niche.subtopics ?? []).length > 0 && (
        <div className="mt-3 flex flex-wrap gap-1.5">
          {(niche.subtopics ?? []).map((topic) => (
            <span
              key={topic}
              className="rounded-full border border-line px-2 py-0.5 text-[11px] text-muted"
            >
              {topic}
            </span>
          ))}
        </div>
      )}

      <button
        onClick={() => onMake(styleFit, top[0]?.title ?? niche.name)}
        className="mt-4 self-start rounded-lg border border-accent/60 bg-accent/10 px-3 py-1.5 text-sm font-semibold text-accent hover:bg-accent/20"
      >
        Make a video in this niche
      </button>
    </article>
  )
}

function trendText(niche: Niche): string {
  const trend = niche.trend
  if (!trend) return 'First scan, no trend yet.'
  const delta = trend.breakout_rate_delta
  const arrow = delta >= 0.005 ? '↑ rising' : delta <= -0.005 ? '↓ falling' : '→ flat'
  const parts = [`Breakouts ${arrow}`]
  if (trend.demand_delta_pct !== null) {
    const sign = trend.demand_delta_pct > 0 ? '+' : ''
    parts.push(`demand ${sign}${trend.demand_delta_pct}%`)
  }
  const newcomers = trend.newcomers_delta
  parts.push(`new channels ${newcomers > 0 ? '+' : ''}${newcomers}`)
  return `Since the last scan: ${parts.join(' · ')}.`
}
