/**
 * The Channel tab: the numbers from the last refresh, what changed since the one
 * before, every upload, and the watch time and retention from YouTube Analytics.
 */

import { useCallback, useEffect, useMemo, useState } from 'react'
import type {
  AnalyticsCurvePoint,
  AnalyticsRetention,
  AnalyticsRow,
  ChannelAnalytics,
  ChannelPoint,
  ChannelReport,
  ChannelVideo,
} from './api'
import {
  api,
  formatClock,
  formatDay,
  formatDecimal,
  formatExact,
  plainWords,
  Unauthorized,
} from './api'

const REFRESH_TASK = 'Refresh channel numbers'
const ANALYTICS_TASK = 'Refresh YouTube analytics'
const POLL_MS = 3000
const WATCH_LIMIT_MS = 180000
const CONNECT_WAIT_MS = 300000
const FREE_DAILY_REQUESTS = 10000

function ageText(seconds: number | null): string {
  if (seconds === null) return 'never'
  if (seconds < 90) return 'just now'
  const minutes = Math.round(seconds / 60)
  if (minutes < 90) return `${minutes} min ago`
  const hours = Math.round(minutes / 60)
  if (hours < 36) return `${hours} h ago`
  return `${Math.round(hours / 24)} d ago`
}

function dayText(upload: string | null): string {
  if (!upload || !/^\d{8}$/.test(upload)) return 'unknown date'
  const date = new Date(
    `${upload.slice(0, 4)}-${upload.slice(4, 6)}-${upload.slice(6, 8)}T12:00:00`,
  )
  if (Number.isNaN(date.getTime())) return upload
  return date.toLocaleDateString(undefined, {
    day: 'numeric',
    month: 'short',
    year: 'numeric',
  })
}

function changeText(change: number | null): string | null {
  if (change === null) return null
  if (change === 0) return 'no change'
  return `${change > 0 ? '+' : ''}${change.toLocaleString()} since the last refresh`
}

function countOrHidden(value: number | null): string {
  return value === null ? 'hidden' : value.toLocaleString()
}

function perDayText(value: number | null): string {
  if (value === null) return 'hidden'
  return formatDecimal(value)
}

function videoChangeText(change: number | undefined): string {
  if (change === undefined) return ''
  if (change === 0) return 'no change'
  return change > 0 ? `+${change.toLocaleString()}` : change.toLocaleString()
}

function tabText(row: ChannelVideo): string {
  return row.tab === 'short' ? 'Short' : 'Long'
}

function medianText(row: ChannelVideo): string {
  if (row.tab !== 'short') return ''
  if (row.view_count === null) return 'not compared'
  return row.beats_median ? 'Beats median' : 'Below median'
}

function sizeText(seconds: number | null): string {
  if (seconds === null) return 'hidden'
  const minutes = Math.floor(seconds / 60)
  const rest = seconds % 60
  return minutes > 0 ? `${minutes}m ${rest}s` : `${rest}s`
}

/** One hue, no axes, only for an upload with three or more history points. */
function Sparkline({ points }: { points: ChannelPoint[] }) {
  const values = points.map((point) => point.views)
  if (values.length < 3) return null
  const min = Math.min(...values)
  const max = Math.max(...values)
  const span = max - min || 1
  const width = 88
  const height = 22
  const path = values
    .map((value, index) => {
      const x = (index / (values.length - 1)) * width
      const y = height - ((value - min) / span) * height
      return `${index === 0 ? 'M' : 'L'}${x.toFixed(1)},${y.toFixed(1)}`
    })
    .join(' ')
  const first = values[0]
  const last = values[values.length - 1]
  return (
    <svg
      viewBox={`0 0 ${width} ${height}`}
      width={width}
      height={height}
      role="img"
      aria-label={`Views went from ${first} to ${last}`}
      className="text-accent"
    >
      <title>{`First snapshot ${first.toLocaleString()}, last ${last.toLocaleString()}`}</title>
      <path
        d={path}
        fill="none"
        stroke="currentColor"
        strokeWidth="1.5"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
    </svg>
  )
}

function Thumb({ row }: { row: ChannelVideo }) {
  if (!row.thumbnail) {
    return <span className="block h-10 w-16 rounded bg-panel-2" aria-hidden="true" />
  }
  return (
    <img
      src={row.thumbnail}
      alt=""
      loading="lazy"
      referrerPolicy="no-referrer"
      className="h-10 w-16 shrink-0 rounded object-cover"
    />
  )
}

function TitleLink({ row }: { row: ChannelVideo }) {
  return (
    <a
      href={row.webpage_url}
      target="_blank"
      rel="noreferrer"
      className="line-clamp-2 text-sm hover:text-accent"
    >
      {row.title}
    </a>
  )
}

export default function ChannelPage({ onUnauthorized }: { onUnauthorized: () => void }) {
  const [report, setReport] = useState<ChannelReport | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)
  const [watching, setWatching] = useState(false)
  const [watchFrom, setWatchFrom] = useState('')
  const [failure, setFailure] = useState<{
    reason: string
    fix: string
  } | null>(null)
  const [notice, setNotice] = useState<string | null>(null)
  const [sort, setSort] = useState<'newest' | 'views'>('newest')
  const [loadedAt, setLoadedAt] = useState(() => Date.now())
  const [now, setNow] = useState(() => Date.now())

  const load = useCallback(async () => {
    try {
      const body = await api.channel()
      setReport(body)
      setLoadedAt(Date.now())
      setError(null)
    } catch (cause) {
      if (cause instanceof Unauthorized) {
        onUnauthorized()
        return
      }
      setError((cause as Error).message)
    }
  }, [onUnauthorized])

  useEffect(() => {
    void load()
  }, [load])

  // The cooldown counts down while the page is open.
  useEffect(() => {
    const timer = window.setInterval(() => setNow(Date.now()), 30000)
    return () => window.clearInterval(timer)
  }, [])

  // While a refresh runs, watch its task: keep the old numbers until it ends.
  useEffect(() => {
    if (!watching) return
    let alive = true
    const started = Date.now()
    const tick = async () => {
      if (Date.now() - started > WATCH_LIMIT_MS) {
        if (alive) {
          setWatching(false)
          setNotice('The refresh is taking longer than usual. Check the Tasks tab.')
        }
        return
      }
      try {
        const body = await api.tasks('all', 20)
        const task = body.tasks.find(
          (row) => row.title === REFRESH_TASK && (row.started ?? '') >= watchFrom,
        )
        if (!alive || !task || task.status === 'running') return
        setWatching(false)
        setNotice(null)
        if (task.status === 'failed') {
          setFailure(
            task.failure ?? {
              reason: 'The refresh failed.',
              fix: 'Open the Tasks tab for the reason and the fix.',
            },
          )
          return
        }
        if (task.status === 'done') {
          await load()
        }
      } catch (cause) {
        if (cause instanceof Unauthorized) onUnauthorized()
      }
    }
    const timer = window.setInterval(() => void tick(), POLL_MS)
    return () => {
      alive = false
      window.clearInterval(timer)
    }
  }, [watching, watchFrom, load, onUnauthorized])

  async function refresh() {
    setBusy(true)
    setFailure(null)
    setNotice(null)
    setWatchFrom(new Date().toISOString().replace(/\.\d+Z$/, 'Z'))
    try {
      await api.channelRefresh()
      setWatching(true)
      setNotice('Refreshing: three requests to YouTube, plus curves for new videos.')
    } catch (cause) {
      if (cause instanceof Unauthorized) {
        onUnauthorized()
        return
      }
      setError((cause as Error).message)
      void load()
    } finally {
      setBusy(false)
    }
  }

  const elapsed = Math.max(0, Math.floor((now - loadedAt) / 1000))
  const remaining = Math.max(0, (report?.next_refresh_in ?? 0) - elapsed)
  const cooling = remaining > 0
  const cooldownLabel = `Next refresh in ${Math.max(1, Math.ceil(remaining / 60))} min`
  const channel = report?.channel
  const medianChange =
    report?.short_median !== null &&
    report?.short_median !== undefined &&
    report.previous_short_median !== null
      ? Math.round(report.short_median - report.previous_short_median)
      : null
  const tiles: {
    label: string
    value: string
    change: number | null
    note?: string
  }[] = [
    {
      label: 'Subscribers',
      value: formatExact(channel?.subscribers),
      change: report?.subscriber_change ?? null,
    },
    {
      label: 'Total views',
      value: formatExact(channel?.views),
      change: report?.view_change ?? null,
      note: 'YouTube updates the channel total later than per-video counts.',
    },
    {
      label: 'Uploads',
      value: formatExact(channel?.video_count),
      change: report?.upload_change ?? null,
    },
    {
      label: 'Median Short views',
      value: formatExact(report?.short_median),
      change: medianChange,
    },
  ]

  const rows = useMemo(() => {
    const list = [...(report?.rows ?? [])]
    if (sort === 'views') {
      list.sort((a, b) => (b.view_count ?? -1) - (a.view_count ?? -1))
    } else {
      list.sort((a, b) => (b.upload_date ?? '').localeCompare(a.upload_date ?? ''))
    }
    return list
  }, [report, sort])

  return (
    <main className="mx-auto max-w-6xl px-4 py-6 sm:px-6 sm:py-8">
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <h1 className="text-2xl font-semibold">Channel</h1>
          <p className="mt-1 text-sm text-muted">
            The numbers from the last refresh, with what changed since the one before.
          </p>
        </div>
        <div className="text-right">
          <button
            onClick={() => void refresh()}
            disabled={busy || watching || cooling}
            className="rounded-lg bg-accent px-4 py-2 text-sm font-semibold text-black disabled:opacity-50"
          >
            {busy || watching ? 'Refreshing…' : cooling ? cooldownLabel : 'Refresh now'}
          </button>
          <p className="mt-1.5 text-[11px] text-muted">
            Last updated {ageText(report?.age_seconds ?? null)}
          </p>
        </div>
      </div>

      {error && (
        <div className="mt-5 rounded-xl border border-red-400/40 bg-red-400/10 p-4 text-sm">
          <p>Could not load the channel: {error}</p>
        </div>
      )}

      {failure && (
        <div className="mt-5 rounded-xl border border-red-400/40 bg-red-400/10 p-4 text-sm">
          <p className="font-semibold">{failure.reason}</p>
          <p className="mt-1 text-muted">How to fix: {failure.fix}</p>
        </div>
      )}

      {notice && (
        <p className="mt-5 rounded-lg border border-line bg-panel px-3 py-2 text-xs text-muted">
          {notice}
        </p>
      )}

      <section className="mt-6 grid grid-cols-2 gap-3 lg:grid-cols-4">
        {tiles.map((tile) => {
          const change = changeText(tile.change)
          return (
            <div key={tile.label} className="rounded-xl border border-line bg-panel p-3 sm:p-4">
              <p className="text-[11px] font-semibold uppercase tracking-wider text-muted">
                {tile.label}
              </p>
              <p className="mt-1 text-2xl font-semibold">{tile.value}</p>
              {change && <p className="mt-0.5 text-[11px] text-muted">{change}</p>}
              {tile.note && <p className="mt-1 text-[11px] text-muted">{tile.note}</p>}
            </div>
          )
        })}
      </section>

      <p className="mt-3 text-[11px] text-muted">
        Costs about 3 of your {FREE_DAILY_REQUESTS.toLocaleString()} free daily requests ·{' '}
        {report?.quota_used_today ?? 0} used today
      </p>
      {report && !report.key_present && (
        <p className="mt-1 text-[11px] text-amber-200">
          No YouTube API key in the server's environment. Add <code>export YOUTUBE_API_KEY=…</code>{' '}
          to ~/.zshrc, then restart Studio.
        </p>
      )}

      <div className="mt-8 flex flex-wrap items-center justify-between gap-2">
        <h2 className="text-lg font-semibold">Uploads</h2>
        <div className="flex gap-1 rounded-lg border border-line bg-panel p-1">
          {(
            [
              { key: 'newest', label: 'Newest' },
              { key: 'views', label: 'Most views' },
            ] as const
          ).map((option) => (
            <button
              key={option.key}
              onClick={() => setSort(option.key)}
              aria-pressed={sort === option.key}
              className={`rounded-md px-3 py-1 text-xs font-medium ${
                sort === option.key ? 'bg-accent text-black' : 'text-muted hover:text-white'
              }`}
            >
              {option.label}
            </button>
          ))}
        </div>
      </div>

      {report === null && !error && (
        <p className="mt-4 text-sm text-muted">Loading the channel numbers…</p>
      )}
      {report !== null && report.rows.length === 0 && (
        <p className="mt-4 text-sm text-muted">
          No uploads in the last snapshot yet. Press Refresh now to fetch them.
        </p>
      )}

      {/* Wide screens: a table. */}
      {rows.length > 0 && (
        <div className="mt-4 hidden overflow-x-auto rounded-xl border border-line md:block">
          <table className="w-full text-left text-xs">
            <thead className="bg-panel text-[11px] uppercase tracking-wider text-muted">
              <tr>
                <th className="px-3 py-2 font-medium">Video</th>
                <th className="px-2 py-2 font-medium">Kind</th>
                <th className="px-2 py-2 font-medium">Uploaded</th>
                <th className="px-2 py-2 text-right font-medium">Views</th>
                <th className="px-2 py-2 text-right font-medium">Per day</th>
                <th className="px-2 py-2 text-right font-medium">Change</th>
                <th className="px-2 py-2 text-right font-medium">Likes</th>
                <th className="px-2 py-2 text-right font-medium">Comments</th>
                <th className="px-2 py-2 font-medium">Median</th>
                <th className="px-2 py-2 font-medium">History</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-line bg-panel-2/40">
              {rows.map((row) => {
                const change = report?.video_changes[row.id]
                const points = report?.history[row.id] ?? []
                return (
                  <tr key={row.id} className="align-middle">
                    <td className="px-3 py-2">
                      <div className="flex items-center gap-2">
                        <Thumb row={row} />
                        <div className="min-w-0">
                          <TitleLink row={row} />
                          <p className="mt-0.5 text-[11px] text-muted">{sizeText(row.duration)}</p>
                        </div>
                      </div>
                    </td>
                    <td className="px-2 py-2 text-muted">{tabText(row)}</td>
                    <td className="whitespace-nowrap px-2 py-2 text-muted">
                      {dayText(row.upload_date)}
                    </td>
                    <td className="px-2 py-2 text-right">{formatExact(row.view_count)}</td>
                    <td className="px-2 py-2 text-right text-muted">
                      {perDayText(row.views_per_day)}
                    </td>
                    <td className="px-2 py-2 text-right text-muted">{videoChangeText(change)}</td>
                    <td className="px-2 py-2 text-right text-muted">
                      {countOrHidden(row.like_count)}
                    </td>
                    <td className="px-2 py-2 text-right text-muted">
                      {countOrHidden(row.comment_count)}
                    </td>
                    <td className="whitespace-nowrap px-2 py-2">
                      {medianText(row) && (
                        <span className={row.beats_median ? 'text-emerald-300' : 'text-muted'}>
                          {medianText(row)}
                        </span>
                      )}
                    </td>
                    <td className="px-2 py-2">
                      <Sparkline points={points} />
                    </td>
                  </tr>
                )
              })}
            </tbody>
          </table>
        </div>
      )}

      {/* Narrow screens: one card per upload. */}
      {rows.length > 0 && (
        <ul className="mt-4 space-y-2 md:hidden">
          {rows.map((row) => {
            const change = report?.video_changes[row.id]
            const points = report?.history[row.id] ?? []
            return (
              <li key={row.id} className="rounded-xl border border-line bg-panel p-3">
                <div className="flex gap-3">
                  <Thumb row={row} />
                  <div className="min-w-0 flex-1">
                    <TitleLink row={row} />
                    <p className="mt-1 text-[11px] text-muted">
                      {tabText(row)} · {dayText(row.upload_date)} · {sizeText(row.duration)}
                    </p>
                  </div>
                </div>
                <dl className="mt-2 grid grid-cols-2 gap-x-3 gap-y-1 text-[11px]">
                  <div className="flex justify-between gap-2">
                    <dt className="text-muted">Views</dt>
                    <dd>{formatExact(row.view_count)}</dd>
                  </div>
                  <div className="flex justify-between gap-2">
                    <dt className="text-muted">Per day</dt>
                    <dd>{perDayText(row.views_per_day)}</dd>
                  </div>
                  <div className="flex justify-between gap-2">
                    <dt className="text-muted">Change</dt>
                    <dd>{videoChangeText(change)}</dd>
                  </div>
                  <div className="flex justify-between gap-2">
                    <dt className="text-muted">Likes</dt>
                    <dd>{countOrHidden(row.like_count)}</dd>
                  </div>
                  <div className="flex justify-between gap-2">
                    <dt className="text-muted">Comments</dt>
                    <dd>{countOrHidden(row.comment_count)}</dd>
                  </div>
                </dl>
                <div className="mt-2 flex items-center justify-between gap-2">
                  {medianText(row) ? (
                    <span
                      className={`text-[11px] ${row.beats_median ? 'text-emerald-300' : 'text-muted'}`}
                    >
                      {medianText(row)}
                    </span>
                  ) : (
                    <span />
                  )}
                  <Sparkline points={points} />
                </div>
              </li>
            )
          })}
        </ul>
      )}

      <AnalyticsPanel videos={report?.rows ?? []} onUnauthorized={onUnauthorized} />
    </main>
  )
}

/** Plain names for the traffic source values the Analytics API returns. */
const TRAFFIC_NAMES: Record<string, string> = {
  SHORTS_FEED: 'Shorts feed',
  SUBSCRIBER: 'Subscriptions feed',
  RELATED_VIDEO: 'Suggested videos',
  YT_SEARCH: 'YouTube search',
  BROWSE: 'Browse features',
  YT_CHANNEL: 'Channel page',
  PLAYLIST: 'Playlists',
  EXTERNAL: 'External links',
  NOTIFICATION: 'Notifications',
  END_SCREEN: 'End screens',
  YT_OTHER_PAGE: 'Other YouTube pages',
  NO_LINK_OTHER: 'Direct or unknown',
  NO_LINK_EMBEDDED: 'Embedded player',
  ADVERTISING: 'Ads',
}

function trafficName(source: string): string {
  return TRAFFIC_NAMES[source] ?? plainWords(source.toLowerCase())
}

/** Plain names for the report groups Google did not return. */
const UNAVAILABLE_NAMES: Record<string, string> = {
  core: 'views, watch time and subscriber numbers',
  engagedViews: 'views from engaged viewers',
  shares: 'shares',
  impressions: 'impressions and click-through rate',
  trafficSources: 'traffic sources',
}

function unavailableName(group: string): string {
  return UNAVAILABLE_NAMES[group] ?? plainWords(group)
}

function percentText(value: number | undefined): string {
  return value === undefined ? 'not returned' : `${formatDecimal(value)}%`
}

function countText(value: number | undefined): string {
  return value === undefined ? 'not returned' : formatExact(value)
}

function gainedText(value: number | undefined): string {
  return value === undefined ? 'not returned' : `+${formatExact(value)}`
}

function minutesText(value: number | undefined): string {
  return value === undefined ? 'not returned' : formatDecimal(value)
}

function durationText(value: number | undefined): string {
  return value === undefined ? 'not returned' : formatClock(value)
}

/** The retention curve's value at a share of the video, interpolated between points. */
function watchAt(curve: AnalyticsCurvePoint[], ratio: number): number | null {
  if (curve.length === 0) return null
  const points = [...curve].sort((a, b) => a.ratio - b.ratio)
  if (ratio <= points[0].ratio) return points[0].watch_ratio
  const lastPoint = points[points.length - 1]
  if (ratio >= lastPoint.ratio) return lastPoint.watch_ratio
  for (let index = 1; index < points.length; index += 1) {
    const before = points[index - 1]
    const after = points[index]
    if (ratio <= after.ratio) {
      const span = after.ratio - before.ratio || 1
      const share = (ratio - before.ratio) / span
      return before.watch_ratio + (after.watch_ratio - before.watch_ratio) * share
    }
  }
  return null
}

function percentAt(curve: AnalyticsCurvePoint[], ratio: number): number | null {
  const value = watchAt(curve, ratio)
  return value === null ? null : Math.round(value * 100)
}

/** Over 100 means replays (Shorts loop), so "still watching" would be wrong there. */
function watchText(percent: number | null): string {
  if (percent === null) return 'no reading'
  return percent > 100 ? `${percent}% watched (replays)` : `${percent}% still watching`
}

function curveText(curve: AnalyticsCurvePoint[], duration: number): string {
  const hookRatio = duration > 0 ? Math.min(1, 3 / duration) : 0.05
  const hook = percentAt(curve, hookRatio)
  const hookText =
    hook === null
      ? 'no reading at the 3-second mark'
      : hook > 100
        ? `${hook}% at the 3-second mark`
        : `${hook}% still watching at the 3-second mark`
  const half = percentAt(curve, 0.5)
  const end = percentAt(curve, 1)
  return `${hookText} · ${half === null ? 'no reading' : `${half}%`} at halfway · ${
    end === null ? 'no reading' : `${end}%`
  } at the end`
}

/** The watch time and retention panel: sign-in, per-video numbers, curves, traffic. */
function AnalyticsPanel({
  videos,
  onUnauthorized,
}: {
  videos: ChannelVideo[]
  onUnauthorized: () => void
}) {
  const [data, setData] = useState<ChannelAnalytics | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [notice, setNotice] = useState<string | null>(null)
  const [failure, setFailure] = useState<{
    reason: string
    fix: string
  } | null>(null)
  const [busy, setBusy] = useState(false)
  const [watching, setWatching] = useState(false)
  const [watchFrom, setWatchFrom] = useState('')
  const [waiting, setWaiting] = useState(false)
  const [confirming, setConfirming] = useState(false)
  const [open, setOpen] = useState<string | null>(null)
  const [loadedAt, setLoadedAt] = useState(() => Date.now())
  const [now, setNow] = useState(() => Date.now())

  const load = useCallback(async () => {
    try {
      const body = await api.channelAnalytics()
      setData(body)
      setLoadedAt(Date.now())
      setError(null)
    } catch (cause) {
      if (cause instanceof Unauthorized) {
        onUnauthorized()
        return
      }
      setError((cause as Error).message)
    }
  }, [onUnauthorized])

  useEffect(() => {
    void load()
  }, [load])

  useEffect(() => {
    const timer = window.setInterval(() => setNow(Date.now()), 30000)
    return () => window.clearInterval(timer)
  }, [])

  // While a refresh runs, watch its task: the old numbers stay until it ends.
  useEffect(() => {
    if (!watching) return
    let alive = true
    const started = Date.now()
    const tick = async () => {
      if (Date.now() - started > WATCH_LIMIT_MS) {
        if (alive) {
          setWatching(false)
          setNotice('The analytics refresh is taking longer than usual. Check the Tasks tab.')
        }
        return
      }
      try {
        const body = await api.tasks('all', 20)
        const task = body.tasks.find(
          (row) => row.title === ANALYTICS_TASK && (row.started ?? '') >= watchFrom,
        )
        if (!alive || !task || task.status === 'running') return
        setWatching(false)
        setNotice(null)
        if (task.status === 'failed') {
          setFailure(
            task.failure ?? {
              reason: 'The analytics refresh failed.',
              fix: 'Open the Tasks tab for the reason and the fix.',
            },
          )
          return
        }
        if (task.status === 'done') await load()
      } catch (cause) {
        if (cause instanceof Unauthorized) onUnauthorized()
      }
    }
    const timer = window.setInterval(() => void tick(), POLL_MS)
    return () => {
      alive = false
      window.clearInterval(timer)
    }
  }, [watching, watchFrom, load, onUnauthorized])

  // After Connect the browser signs in on this Mac; poll until the token lands.
  useEffect(() => {
    if (!waiting) return
    let alive = true
    const started = Date.now()
    const tick = async () => {
      if (Date.now() - started > CONNECT_WAIT_MS) {
        if (alive) {
          setWaiting(false)
          setNotice('Google sign-in did not finish. Press Connect YouTube Analytics to try again.')
        }
        return
      }
      try {
        const body = await api.channelAnalytics()
        if (!alive) return
        setData(body)
        if (body.connected) {
          setWaiting(false)
          setNotice(null)
        }
      } catch (cause) {
        if (cause instanceof Unauthorized) onUnauthorized()
      }
    }
    const timer = window.setInterval(() => void tick(), POLL_MS)
    return () => {
      alive = false
      window.clearInterval(timer)
    }
  }, [waiting, onUnauthorized])

  async function connect() {
    setBusy(true)
    setFailure(null)
    setError(null)
    setNotice(null)
    try {
      await api.analyticsConnect()
      setWaiting(true)
      setNotice(
        'Finish signing in to Google in the browser that just opened, then this panel fills in.',
      )
    } catch (cause) {
      if (cause instanceof Unauthorized) {
        onUnauthorized()
        return
      }
      setError((cause as Error).message)
      void load()
    } finally {
      setBusy(false)
      void load()
    }
  }

  async function refresh() {
    setBusy(true)
    setFailure(null)
    setNotice(null)
    setWatchFrom(new Date().toISOString().replace(/\.\d+Z$/, 'Z'))
    try {
      await api.analyticsRefresh()
      setWatching(true)
      setNotice('Refreshing: read-only reports from YouTube Analytics.')
    } catch (cause) {
      if (cause instanceof Unauthorized) {
        onUnauthorized()
        return
      }
      setError((cause as Error).message)
      void load()
    } finally {
      setBusy(false)
    }
  }

  async function disconnect() {
    setBusy(true)
    setFailure(null)
    setNotice(null)
    try {
      await api.analyticsDisconnect()
      setConfirming(false)
      setNotice('Disconnected. The saved token is gone; the numbers below stay.')
      await load()
    } catch (cause) {
      if (cause instanceof Unauthorized) {
        onUnauthorized()
        return
      }
      setError((cause as Error).message)
    } finally {
      setBusy(false)
    }
  }

  const elapsed = Math.max(0, Math.floor((now - loadedAt) / 1000))
  const remaining = Math.max(0, (data?.next_refresh_in ?? 0) - elapsed)
  const cooling = remaining > 0
  const cooldownLabel = `Next refresh in ${Math.max(1, Math.ceil(remaining / 60))} min`
  const byId = useMemo(() => {
    const map = new Map<string, ChannelVideo>()
    for (const video of videos) map.set(video.id, video)
    return map
  }, [videos])
  const rows = useMemo(() => {
    const list = [...(data?.rows ?? [])]
    list.sort((a, b) => (b.views ?? -1) - (a.views ?? -1))
    return list
  }, [data])
  const traffic = data?.traffic ?? []
  const topTraffic = traffic.reduce((most, row) => Math.max(most, row.views), 0)
  const through = data?.data_through
    ? /^\d{4}-\d{2}-\d{2}$/.test(data.data_through)
      ? formatDay(data.data_through)
      : data.data_through
    : 'nothing yet'

  const connectLabel =
    data?.connect_running || waiting ? 'Sign-in is open…' : 'Connect YouTube Analytics'

  return (
    <section className="mt-10 rounded-xl border border-line bg-panel p-4 sm:p-5">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <h2 className="text-lg font-semibold">Watch time and retention</h2>
          <p className="mt-1 text-sm text-muted">
            {data?.connected
              ? `Data up to ${through} (Google is about 2 days behind).`
              : 'How long people watch, where they stop, and where the views came from.'}
          </p>
        </div>
        {data?.connected && (
          <div className="flex flex-wrap items-center gap-2">
            <button
              onClick={() => void refresh()}
              disabled={busy || watching || cooling}
              className="rounded-lg bg-accent px-3 py-1.5 text-xs font-semibold text-black disabled:opacity-50"
            >
              {watching ? 'Refreshing…' : cooling ? cooldownLabel : 'Refresh analytics'}
            </button>
            {confirming ? (
              <span className="flex items-center gap-2 text-xs">
                <span className="text-muted">Disconnect YouTube Analytics?</span>
                <button
                  onClick={() => void disconnect()}
                  disabled={busy}
                  className="rounded border border-red-400/50 px-2 py-1 text-red-300 disabled:opacity-50"
                >
                  Yes, disconnect
                </button>
                <button
                  onClick={() => setConfirming(false)}
                  className="rounded border border-line px-2 py-1 text-muted hover:text-white"
                >
                  Cancel
                </button>
              </span>
            ) : (
              <button
                onClick={() => setConfirming(true)}
                disabled={busy}
                className="rounded-lg border border-line px-3 py-1.5 text-xs text-muted hover:border-accent hover:text-white disabled:opacity-50"
              >
                Disconnect
              </button>
            )}
          </div>
        )}
      </div>

      {error && (
        <div className="mt-4 rounded-xl border border-red-400/40 bg-red-400/10 p-3 text-sm">
          <p>{error}</p>
        </div>
      )}

      {failure && (
        <div className="mt-4 rounded-xl border border-red-400/40 bg-red-400/10 p-3 text-sm">
          <p className="font-semibold">{failure.reason}</p>
          <p className="mt-1 text-muted">How to fix: {failure.fix}</p>
        </div>
      )}

      {notice && (
        <p className="mt-4 rounded-lg border border-line bg-panel-2 px-3 py-2 text-xs text-muted">
          {notice}
        </p>
      )}

      {data === null && !error && <p className="mt-4 text-sm text-muted">Loading the analytics…</p>}

      {data !== null && !data.client_secret_present && (
        <div className="mt-4">
          <p className="text-sm">
            One setup, on this Mac. Each step is a page in Google Cloud or the Studio.
          </p>
          <ol className="mt-3 space-y-2 text-sm">
            {[
              'In Google Cloud, create an OAuth client of type Desktop app.',
              'Add yourself as a test user on the consent screen. Or publish the consent screen, so sign-in does not expire after 7 days.',
              'Enable both YouTube Data API v3 and YouTube Analytics API for the project.',
              'Download the client secret file and put it at ~/.config/levertheory/client_secret.json on this Mac.',
            ].map((step, index) => (
              <li key={index} className="flex gap-3">
                <span className="mt-0.5 flex h-5 w-5 shrink-0 items-center justify-center rounded-full border border-line text-[11px] text-muted">
                  {index + 1}
                </span>
                <span className="text-muted">{step}</span>
              </li>
            ))}
          </ol>
          <p className="mt-3 text-xs text-muted">
            Studio reads only: it can see the numbers and never upload, edit or delete anything.
          </p>
          <button
            onClick={() => void load()}
            className="mt-3 rounded-lg border border-line px-3 py-1.5 text-xs text-muted hover:border-accent hover:text-white"
          >
            I have added the file
          </button>
        </div>
      )}

      {data !== null && data.client_secret_present && !data.connected && (
        <div className="mt-4">
          <p className="text-sm text-muted">
            The client secret file is in place. The sign-in opens a Google page in your browser, on
            this Mac. Nothing is uploaded.
          </p>
          <button
            onClick={() => void connect()}
            disabled={busy || data.connect_running || waiting}
            className="mt-3 rounded-lg bg-accent px-3 py-1.5 text-xs font-semibold text-black disabled:opacity-50"
          >
            {connectLabel}
          </button>
        </div>
      )}

      {data !== null && data.connected && (
        <>
          {rows.length === 0 ? (
            <p className="mt-4 text-sm text-muted">
              Connected. Press Refresh analytics to read the first numbers.
            </p>
          ) : (
            <div className="mt-4 overflow-x-auto rounded-xl border border-line">
              <table className="w-full text-left text-xs">
                <thead className="bg-panel-2 text-[11px] uppercase tracking-wider text-muted">
                  <tr>
                    <th className="px-3 py-2 font-medium">Video</th>
                    <th className="px-2 py-2 text-right font-medium">Average viewed</th>
                    <th className="px-2 py-2 text-right font-medium">Average view duration</th>
                    <th className="px-2 py-2 text-right font-medium">Watch minutes</th>
                    <th className="px-2 py-2 text-right font-medium">Subscribers gained</th>
                    <th className="px-2 py-2 text-right font-medium">Views</th>
                    <th className="w-8 px-2 py-2" />
                  </tr>
                </thead>
                <tbody className="divide-y divide-line">
                  {rows.map((row) => {
                    const video = byId.get(row.video_id)
                    const isOpen = open === row.video_id
                    const curve = data.retention[row.video_id]
                    return (
                      <AnalyticsVideoRow
                        key={row.video_id}
                        row={row}
                        title={video?.title ?? row.video_id}
                        duration={video?.duration ?? null}
                        retention={curve}
                        open={isOpen}
                        onToggle={() => setOpen(isOpen ? null : row.video_id)}
                      />
                    )
                  })}
                </tbody>
              </table>
            </div>
          )}

          {traffic.length > 0 && (
            <div className="mt-6">
              <h3 className="text-[11px] font-semibold uppercase tracking-wider text-muted">
                Where the views came from
              </h3>
              <ul className="mt-2 space-y-2">
                {traffic.map((row) => {
                  const share = topTraffic > 0 ? Math.max(2, (row.views / topTraffic) * 100) : 0
                  return (
                    <li key={row.source} className="text-xs">
                      <div className="flex items-baseline justify-between gap-3">
                        <span>{trafficName(row.source)}</span>
                        <span className="text-muted">
                          {formatExact(row.views)} views · {formatDecimal(row.minutes)} min
                        </span>
                      </div>
                      <div className="mt-1 h-1.5 rounded-full bg-panel-2">
                        <div
                          className="h-1.5 rounded-full bg-accent"
                          style={{ width: `${share}%` }}
                        />
                      </div>
                    </li>
                  )
                })}
              </ul>
            </div>
          )}

          {data.unavailable.length > 0 && (
            <div className="mt-6 rounded-lg border border-line bg-panel-2 px-3 py-2 text-xs text-muted">
              <p className="font-semibold text-white">
                Not available from Google's API (see YouTube Studio)
              </p>
              <ul className="mt-1 list-disc pl-4">
                {data.unavailable.map((group) => (
                  <li key={group}>{unavailableName(group)}</li>
                ))}
              </ul>
            </div>
          )}

          <p className="mt-4 text-[11px] text-muted">
            Average view duration is the mean time a viewer watched. Watch minutes count every
            viewer, so they grow with the number of views.
          </p>
        </>
      )}
    </section>
  )
}

/** One video's analytics line, with its curve underneath when the row is open. */
function AnalyticsVideoRow({
  row,
  title,
  duration,
  retention,
  open,
  onToggle,
}: {
  row: AnalyticsRow
  title: string
  duration: number | null
  retention: AnalyticsRetention | undefined
  open: boolean
  onToggle: () => void
}) {
  const curve = retention?.curve ?? []
  return (
    <>
      <tr className="bg-panel align-middle">
        <td className="px-3 py-2">
          <button onClick={onToggle} className="line-clamp-2 text-left text-sm hover:text-accent">
            {title}
          </button>
        </td>
        <td className="px-2 py-2 text-right">{percentText(row.averageViewPercentage)}</td>
        <td className="px-2 py-2 text-right text-muted">{durationText(row.averageViewDuration)}</td>
        <td className="px-2 py-2 text-right text-muted">
          {minutesText(row.estimatedMinutesWatched)}
        </td>
        <td className="px-2 py-2 text-right text-muted">{gainedText(row.subscribersGained)}</td>
        <td className="px-2 py-2 text-right text-muted">{countText(row.views)}</td>
        <td className="px-2 py-2 text-right">
          <button
            onClick={onToggle}
            aria-expanded={open}
            aria-label={open ? 'Hide the retention curve' : 'Show the retention curve'}
            className="text-muted hover:text-white"
          >
            {open ? '−' : '+'}
          </button>
        </td>
      </tr>
      {open && (
        <tr className="bg-panel-2/40">
          <td colSpan={7} className="px-3 py-3">
            {curve.length === 0 ? (
              <p className="text-xs text-muted">
                No retention curve for this video yet. A refresh reads the curves of the ten most
                recent uploads; YouTube only has them after a few days of views.
              </p>
            ) : (
              <div>
                <RetentionCurve curve={curve} />
                <p className="mt-1 text-[11px] text-muted">{curveText(curve, duration ?? 0)}</p>
              </div>
            )}
          </td>
        </tr>
      )}
    </>
  )
}

/** The retention curve as one-hue inline SVG: 0-100% of the video, up to the curve's own peak. */
function RetentionCurve({ curve }: { curve: AnalyticsCurvePoint[] }) {
  const [active, setActive] = useState<number | null>(null)
  const points = useMemo(() => [...curve].sort((a, b) => a.ratio - b.ratio), [curve])
  const width = 420
  const height = 158
  const pad = { top: 10, right: 10, bottom: 34, left: 34 }
  const plotW = width - pad.left - pad.right
  const plotH = height - pad.top - pad.bottom
  // Shorts loop, so a real curve starts above 100%. The top is the peak rounded up to the
  // next 25%, never below 100%, so nothing is ever clipped into a flat line at the top.
  const peak = points.reduce((high, point) => Math.max(high, point.watch_ratio), 0)
  const top = Math.max(100, Math.ceil((peak * 100) / 25) * 25)
  const xAt = (ratio: number) => pad.left + Math.min(Math.max(ratio, 0), 1) * plotW
  const yAt = (value: number) =>
    pad.top + (1 - Math.min(Math.max(value * 100, 0), top) / top) * plotH
  const xTicks = [0, 0.25, 0.5, 0.75, 1]
  const yTicks: number[] = []
  for (let tick = 0; tick <= top; tick += 25) yTicks.push(tick)
  const overHundred = top > 100

  function pick(event: { clientX: number; currentTarget: SVGSVGElement }) {
    if (points.length === 0) return
    const rect = event.currentTarget.getBoundingClientRect()
    if (rect.width === 0) return
    const x = ((event.clientX - rect.left) / rect.width) * width
    const ratio = (x - pad.left) / plotW
    if (ratio < 0 || ratio > 1) {
      setActive(null)
      return
    }
    let nearest = 0
    points.forEach((point, index) => {
      if (Math.abs(point.ratio - ratio) < Math.abs(points[nearest].ratio - ratio)) nearest = index
    })
    setActive(nearest)
  }

  const shown = active === null ? null : points[active]
  const line = points
    .map((point) => `${xAt(point.ratio).toFixed(1)},${yAt(point.watch_ratio).toFixed(1)}`)
    .join(' ')

  return (
    <div className="w-full max-w-md">
      <svg
        viewBox={`0 0 ${width} ${height}`}
        role="img"
        aria-label={`Retention curve: ${curveText(points, 0)}`}
        className="block w-full touch-none"
        onPointerMove={pick}
        onPointerDown={pick}
        onPointerLeave={() => setActive(null)}
      >
        {yTicks.map((tick) => {
          const hundred = tick === 100
          return (
            <g key={tick}>
              <line
                x1={pad.left}
                x2={pad.left + plotW}
                y1={yAt(tick / 100)}
                y2={yAt(tick / 100)}
                stroke={hundred ? '#3d434d' : '#2a2e35'}
                strokeWidth={hundred ? 1.5 : 1}
              />
              <text
                x={pad.left - 5}
                y={yAt(tick / 100) + 3}
                textAnchor="end"
                fontSize={9}
                fill={hundred ? '#c9ced6' : '#9aa0aa'}
              >
                {tick}%
              </text>
            </g>
          )
        })}
        {xTicks.map((tick, index) => (
          <text
            key={tick}
            x={xAt(tick)}
            y={height - 12}
            textAnchor={index === 0 ? 'start' : index === xTicks.length - 1 ? 'end' : 'middle'}
            fontSize={9}
            fill="#9aa0aa"
          >
            {Math.round(tick * 100)}%
          </text>
        ))}
        <text x={pad.left} y={height - 2} fontSize={8} fill="#6b7280">
          Through the video
        </text>
        <polyline
          points={line}
          fill="none"
          stroke="#ffb454"
          strokeWidth={2}
          strokeLinejoin="round"
          strokeLinecap="round"
        />
        {shown && (
          <g>
            <line
              x1={xAt(shown.ratio)}
              x2={xAt(shown.ratio)}
              y1={pad.top}
              y2={pad.top + plotH}
              stroke="#9aa0aa"
              strokeWidth={1}
              strokeDasharray="3 3"
            />
            <circle cx={xAt(shown.ratio)} cy={yAt(shown.watch_ratio)} r={3} fill="#ffb454" />
          </g>
        )}
      </svg>
      <p className="mt-1 h-4 text-[11px] text-muted">
        {shown
          ? `${Math.round(shown.ratio * 100)}% of the video · ${watchText(
              Math.round(shown.watch_ratio * 100),
            )}`
          : 'Hover or tap the curve for the value at a point.'}
      </p>
      {overHundred && (
        <p className="mt-0.5 text-[11px] text-muted">Above 100% means people replayed that part.</p>
      )}
    </div>
  )
}
