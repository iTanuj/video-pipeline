import { useCallback, useEffect, useMemo, useRef, useState } from 'react'
import type { DragEvent, MouseEvent } from 'react'
import type { ChannelAnalytics, ChannelReport, Retention, RetentionPoint } from './api'
import { api, Unauthorized } from './api'

const CSV_MAX = 2 * 1024 * 1024

function clock(seconds: number): string {
  const whole = Math.max(0, Math.round(seconds))
  return `${Math.floor(whole / 60)}:${String(whole % 60).padStart(2, '0')}`
}

export default function Learn({
  slug,
  onSeek,
  onUnauthorized,
}: {
  slug: string
  onSeek: (seconds: number) => void
  onUnauthorized: () => void
}) {
  const [row, setRow] = useState<Retention | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [notice, setNotice] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)
  const [dragging, setDragging] = useState(false)
  const [added, setAdded] = useState<Set<number>>(new Set())
  const [analytics, setAnalytics] = useState<ChannelAnalytics | null>(null)
  const [channel, setChannel] = useState<ChannelReport | null>(null)
  const [picked, setPicked] = useState('')
  const [fetching, setFetching] = useState(false)

  useEffect(() => {
    let alive = true
    api
      .retention(slug)
      .then((data) => alive && setRow(data))
      .catch((cause: Error) => {
        if (cause instanceof Unauthorized) return onUnauthorized()
        if (alive) setError(cause.message)
      })
    return () => {
      alive = false
    }
  }, [slug, onUnauthorized])

  // The YouTube picker only appears when analytics is connected; failures stay quiet.
  useEffect(() => {
    let alive = true
    api
      .channelAnalytics()
      .then((data) => alive && setAnalytics(data))
      .catch((cause: Error) => {
        if (cause instanceof Unauthorized) return onUnauthorized()
      })
    return () => {
      alive = false
    }
  }, [onUnauthorized])

  useEffect(() => {
    if (!analytics?.connected) return
    let alive = true
    api
      .channel()
      .then((data) => alive && setChannel(data))
      .catch((cause: Error) => {
        if (cause instanceof Unauthorized) return onUnauthorized()
      })
    return () => {
      alive = false
    }
  }, [analytics?.connected, onUnauthorized])

  const options = useMemo(() => {
    const titles = new Map((channel?.rows ?? []).map((video) => [video.id, video.title]))
    const list = (analytics?.rows ?? []).map((line) => ({
      id: line.video_id,
      title: titles.get(line.video_id) ?? line.video_id,
      ready: (analytics?.retention[line.video_id]?.points ?? 0) > 0,
      views: line.views ?? 0,
    }))
    list.sort((a, b) => Number(b.ready) - Number(a.ready) || b.views - a.views)
    return list
  }, [analytics, channel])

  const selected = picked || options[0]?.id || ''

  const fromYouTube = useCallback(
    async (videoId: string) => {
      setNotice(null)
      setError(null)
      setFetching(true)
      try {
        const analysis = await api.retentionFromApi(slug, videoId)
        setRow(analysis)
        setAdded(new Set())
        setNotice(`Read ${analysis.points.length} points from YouTube's retention curve.`)
      } catch (cause) {
        if (cause instanceof Unauthorized) return onUnauthorized()
        setError((cause as Error).message)
      } finally {
        setFetching(false)
      }
    },
    [slug, onUnauthorized],
  )

  const upload = useCallback(
    async (file: File) => {
      setNotice(null)
      setError(null)
      if (!file.name.toLowerCase().endsWith('.csv')) {
        setError('That is not a .csv file. Export the report from YouTube Studio as CSV.')
        return
      }
      if (file.size > CSV_MAX) {
        setError('That file is bigger than 2 MB. Export a shorter date range.')
        return
      }
      setBusy(true)
      try {
        const analysis = await api.uploadRetention(slug, file)
        setRow(analysis)
        setAdded(new Set())
        setNotice(`Read ${analysis.points.length} points from ${file.name}.`)
      } catch (cause) {
        if (cause instanceof Unauthorized) return onUnauthorized()
        setError((cause as Error).message)
      } finally {
        setBusy(false)
      }
    },
    [slug, onUnauthorized],
  )

  const onDrop = (event: DragEvent<HTMLLabelElement>) => {
    event.preventDefault()
    setDragging(false)
    const file = event.dataTransfer.files[0]
    if (file) void upload(file)
  }

  const saveLesson = useCallback(
    async (index: number, text: string) => {
      setNotice(null)
      try {
        await api.addLesson(slug, text)
        setAdded((rows) => new Set(rows).add(index))
        setNotice('Added to the lessons inbox.')
      } catch (cause) {
        if (cause instanceof Unauthorized) return onUnauthorized()
        setError((cause as Error).message)
      }
    },
    [slug, onUnauthorized],
  )

  return (
    <div className="space-y-6">
      <div className="grid gap-3 sm:grid-cols-2">
        <label
          onDragOver={(event) => {
            event.preventDefault()
            setDragging(true)
          }}
          onDragLeave={() => setDragging(false)}
          onDrop={onDrop}
          className={`block cursor-pointer rounded-xl border border-dashed px-4 py-6 text-center text-sm ${
            dragging ? 'border-accent bg-accent/10 text-white' : 'border-line bg-panel text-muted'
          }`}
        >
          <input
            type="file"
            accept=".csv,text/csv"
            className="sr-only"
            onChange={(event) => {
              const file = event.target.files?.[0]
              if (file) void upload(file)
              event.target.value = ''
            }}
          />
          <p className="font-medium text-white">
            {busy ? 'Reading the report…' : 'Drop the retention CSV here'}
          </p>
          <p className="mt-1 text-xs leading-relaxed">
            Export the audience retention report from YouTube Studio as CSV and drop it here, or
            click to choose the file.
          </p>
        </label>

        {analytics?.connected && (
          <div className="rounded-xl border border-line bg-panel px-4 py-4 text-sm">
            <p className="font-medium text-white">Get retention from YouTube</p>
            <p className="mt-1 text-xs leading-relaxed text-muted">
              Google keeps the curve of every upload. Pick a video; the numbers come from the last
              analytics refresh on the Channel tab.
            </p>
            <select
              value={selected}
              onChange={(event) => setPicked(event.target.value)}
              className="mt-2 w-full rounded-lg border border-line bg-panel-2 px-2 py-1.5 text-xs"
            >
              {options.length === 0 && <option value="">No videos yet</option>}
              {options.map((option) => (
                <option key={option.id} value={option.id}>
                  {option.title}
                  {option.ready ? ' · curve ready' : ''}
                </option>
              ))}
            </select>
            <button
              onClick={() => void fromYouTube(selected)}
              disabled={fetching || selected === ''}
              className="mt-2 rounded-lg bg-accent px-3 py-1.5 text-xs font-semibold text-black disabled:opacity-50"
            >
              {fetching ? 'Reading…' : 'Use this video'}
            </button>
          </div>
        )}
      </div>

      {notice && (
        <p className="rounded-lg border border-line bg-panel px-3 py-2 text-xs text-muted">
          {notice}
        </p>
      )}
      {error && (
        <p className="rounded-lg border border-line bg-panel px-3 py-2 text-xs text-red-300">
          {error}
        </p>
      )}

      {row === null ? (
        <p className="text-sm text-muted">No retention report for this video yet.</p>
      ) : (
        <>
          <section className="grid grid-cols-2 gap-3 sm:grid-cols-3">
            <div className="rounded-xl border border-line bg-panel p-3">
              <p className="text-[11px] uppercase tracking-wider text-muted">
                Still watching at 30 s
              </p>
              <p className="mt-1 text-2xl font-semibold">
                {row.hook_hold === null ? '—' : `${row.hook_hold.toFixed(1)}%`}
              </p>
            </div>
            <div className="rounded-xl border border-line bg-panel p-3">
              <p className="text-[11px] uppercase tracking-wider text-muted">Video length</p>
              <p className="mt-1 text-2xl font-semibold">{clock(row.duration)}</p>
            </div>
            <div className="col-span-2 rounded-xl border border-line bg-panel p-3 sm:col-span-1">
              <p className="text-[11px] uppercase tracking-wider text-muted">Report</p>
              <p className="mt-1 truncate text-xs text-muted">{row.file}</p>
              <p className="text-xs text-muted">
                {row.uploaded_at.replace('T', ' ').replace('Z', ' UTC')}
              </p>
            </div>
          </section>

          <section>
            <SectionTitle>Audience retention</SectionTitle>
            <RetentionChart analysis={row} />
          </section>

          <section>
            <SectionTitle>Biggest drops</SectionTitle>
            {row.drops.length === 0 ? (
              <p className="mt-2 text-sm text-muted">No line loses viewers faster than the rest.</p>
            ) : (
              <ol className="mt-2 space-y-2">
                {row.drops.map((drop, index) => (
                  <li key={`${drop.line}-${index}`}>
                    <button
                      onClick={() => onSeek(drop.start)}
                      className="w-full rounded-lg border border-line bg-panel px-3 py-2 text-left text-xs hover:border-accent"
                    >
                      <span className="flex flex-wrap items-baseline justify-between gap-2">
                        <span className="font-mono text-[11px] text-muted">
                          {clock(drop.start)} · {drop.line}
                        </span>
                        <span className="font-semibold text-white">
                          −{drop.drop_pct.toFixed(1)}% in {clock(drop.end - drop.start)}
                        </span>
                      </span>
                      <span className="mt-1 block leading-relaxed text-muted">{drop.text}</span>
                    </button>
                  </li>
                ))}
              </ol>
            )}
          </section>

          <section>
            <SectionTitle>What to look at</SectionTitle>
            <p className="mt-1 text-xs text-muted">
              These are candidates, not conclusions. You decide what the video actually did.
            </p>
            <ul className="mt-2 space-y-2">
              {row.proposals.map((text, index) => (
                <li key={index} className="rounded-lg border border-line bg-panel px-3 py-2">
                  <p className="text-xs leading-relaxed text-muted">{text}</p>
                  <button
                    onClick={() => void saveLesson(index, text)}
                    disabled={added.has(index)}
                    className="mt-2 rounded border border-line px-2 py-1 text-[11px] text-muted hover:border-accent hover:text-white disabled:opacity-50"
                  >
                    {added.has(index) ? 'Added to lessons' : 'Add to lessons'}
                  </button>
                </li>
              ))}
            </ul>
          </section>
        </>
      )}
    </div>
  )
}

function SectionTitle({ children }: { children: string }) {
  return (
    <h2 className="text-[11px] font-semibold uppercase tracking-wider text-muted">{children}</h2>
  )
}

type Hover = {
  x: number
  t: number
  retention: number
  line: string | null
  text: string
}

function RetentionChart({ analysis }: { analysis: Retention }) {
  const box = useRef<HTMLDivElement>(null)
  const [width, setWidth] = useState(640)
  const [hover, setHover] = useState<Hover | null>(null)

  useEffect(() => {
    const element = box.current
    if (!element) return
    const measure = () => setWidth(Math.max(260, element.clientWidth))
    measure()
    const observer = new ResizeObserver(measure)
    observer.observe(element)
    return () => observer.disconnect()
  }, [])

  const points: RetentionPoint[] = analysis.points
  const last = points.length > 0 ? points[points.length - 1].t : 1
  const duration = analysis.duration > 0 ? analysis.duration : last || 1
  const height = 230
  const pad = { top: 16, right: 14, bottom: 28, left: 36 }
  const plotW = Math.max(80, width - pad.left - pad.right)
  const plotH = height - pad.top - pad.bottom
  const xAt = (t: number) => pad.left + (Math.min(Math.max(t, 0), duration) / duration) * plotW
  const yAt = (pct: number) => pad.top + (1 - Math.min(Math.max(pct, 0), 100) / 100) * plotH
  const xTicks = [0, 0.25, 0.5, 0.75, 1].map((share) => share * duration)
  const yTicks = [0, 25, 50, 75, 100]

  function move(event: MouseEvent<SVGSVGElement>) {
    if (points.length === 0) return
    const rect = event.currentTarget.getBoundingClientRect()
    const px = event.clientX - rect.left
    const t = ((px - pad.left) / plotW) * duration
    if (t < 0 || t > duration) {
      setHover(null)
      return
    }
    let nearest = points[0]
    for (const point of points) if (Math.abs(point.t - t) < Math.abs(nearest.t - t)) nearest = point
    const speaking = analysis.lines.find((line) => nearest.t >= line.start && nearest.t <= line.end)
    setHover({
      x: xAt(nearest.t),
      t: nearest.t,
      retention: nearest.retention,
      line: speaking ? speaking.id : null,
      text: speaking ? speaking.text : '',
    })
  }

  if (points.length === 0) {
    return <p className="mt-2 text-sm text-muted">This report has no curve to draw.</p>
  }

  return (
    <div ref={box} className="relative mt-2 w-full">
      <svg
        width={width}
        height={height}
        role="img"
        aria-label={`Audience retention over ${clock(duration)}`}
        onMouseMove={move}
        onMouseLeave={() => setHover(null)}
        className="block w-full touch-none"
      >
        {yTicks.map((tick) => (
          <g key={tick}>
            <line
              x1={pad.left}
              x2={pad.left + plotW}
              y1={yAt(tick)}
              y2={yAt(tick)}
              stroke="#2a2e35"
              strokeWidth={1}
            />
            <text x={pad.left - 6} y={yAt(tick) + 3} textAnchor="end" fontSize={10} fill="#9aa0aa">
              {tick}%
            </text>
          </g>
        ))}
        {xTicks.map((tick, index) => (
          <text
            key={index}
            x={xAt(tick)}
            y={height - 8}
            textAnchor={index === 0 ? 'start' : index === xTicks.length - 1 ? 'end' : 'middle'}
            fontSize={10}
            fill="#9aa0aa"
          >
            {clock(tick)}
          </text>
        ))}
        {analysis.chapters.map((chapter) => (
          <g key={chapter.chapter}>
            <line
              x1={xAt(chapter.start)}
              x2={xAt(chapter.start)}
              y1={pad.top}
              y2={pad.top + plotH}
              stroke="#2a2e35"
              strokeWidth={1}
            />
            <text x={xAt(chapter.start) + 3} y={pad.top - 5} fontSize={9} fill="#6b7280">
              {chapter.chapter}
            </text>
          </g>
        ))}
        <polyline
          points={points.map((point) => `${xAt(point.t)},${yAt(point.retention)}`).join(' ')}
          fill="none"
          stroke="#ffb454"
          strokeWidth={2}
          strokeLinejoin="round"
          strokeLinecap="round"
        />
        {hover && (
          <g>
            <line
              x1={hover.x}
              x2={hover.x}
              y1={pad.top}
              y2={pad.top + plotH}
              stroke="#9aa0aa"
              strokeWidth={1}
              strokeDasharray="3 3"
            />
            <circle cx={hover.x} cy={yAt(hover.retention)} r={3} fill="#ffb454" />
          </g>
        )}
      </svg>
      {hover && (
        <div
          className="pointer-events-none absolute top-1 w-40 rounded-lg border border-line bg-panel-2 px-2 py-1.5 text-[11px] leading-snug"
          style={{
            left: Math.min(Math.max(0, hover.x + 10), Math.max(0, width - 168)),
          }}
        >
          <p className="font-mono text-white">
            {clock(hover.t)} · {hover.retention.toFixed(1)}%
          </p>
          <p className="mt-1 text-muted">
            {hover.line ? `${hover.line}: ` : ''}
            {hover.text || 'No line here.'}
          </p>
        </div>
      )}
    </div>
  )
}
