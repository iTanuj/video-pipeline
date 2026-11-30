/** "Make a new video": topic + subject + style, and the channel lane's two rules. */

import { useEffect, useState } from 'react'
import type { ChannelShorts, StyleInfo } from './api'
import { api, formatCount, mediaUrl, Unauthorized } from './api'

const MIN_TOPIC = 5
const MIN_OVERRIDE = 10
const SHORTS_NOT_AUTOMATED =
  'Shorts are not automated in the studio yet. Until they are, make Shorts with the Shorts pipeline (render/).'

type Format = 'short' | 'long'

type MakeResult = { started: boolean; pid: number; slug: string; warnings?: string[] }

/** `POST /api/make`, with the same error shape the shared `request` helper gives. */
async function postMake(body: {
  topic: string
  style: string
  subject: string
  format: Format
  from_short?: string
  override?: string
}): Promise<MakeResult> {
  const response = await fetch('/api/make', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  })
  if (response.status === 401) throw new Unauthorized('Passcode required.')
  if (!response.ok) {
    let message = response.statusText
    try {
      const detail = (await response.json()) as { detail?: string }
      if (detail.detail) message = detail.detail
    } catch {
      // not JSON; keep the status text
    }
    throw new Error(message)
  }
  return (await response.json()) as MakeResult
}

export default function MakeVideo({
  styles,
  stylesError,
  initialStyle,
  topicHint,
  onUnauthorized,
  onStarted,
}: {
  styles: StyleInfo[] | null
  stylesError: string | null
  initialStyle: string | null
  topicHint: string | null
  onUnauthorized: () => void
  onStarted: (slug: string) => void
}) {
  const [topic, setTopic] = useState('')
  const [subject, setSubject] = useState('')
  const [picked, setPicked] = useState<string | null>(initialStyle)
  const [format, setFormat] = useState<Format>('short')
  // null until the pipeline formats are known: a Short may not be automated at all.
  const [shortReady, setShortReady] = useState<boolean | null>(null)
  const [fromShort, setFromShort] = useState<string>('')
  const [override, setOverride] = useState('')
  const [busy, setBusy] = useState(false)
  const [message, setMessage] = useState<string | null>(null)
  const [warnings, setWarnings] = useState<string[]>([])
  const [started, setStarted] = useState<string | null>(null)
  const [channel, setChannel] = useState<ChannelShorts | null>(null)
  const [channelError, setChannelError] = useState<string | null>(null)
  const [refreshing, setRefreshing] = useState(false)

  const options = (styles ?? []).filter((row) => !row.brand && row.has_style)
  // Shorts are drawn by a style's kit; a style without one cannot make one.
  const shortOptions = options.filter((row) => row.short_ready)
  const visible = format === 'short' ? shortOptions : options
  // A prefill from the radar may name a style that is not approved here; until the list
  // has loaded we trust it, and once it has we require a real option.
  const pickedIsValid =
    picked !== null && (styles === null || visible.some((row) => row.style === picked))
  const words = subject.trim()
  const winners = channel?.shorts.filter((row) => row.beats_median) ?? []
  const subjectReady = words.length > 0
  // A long video needs the Short it expands; without channel numbers that is impossible.
  const shortAvailable = shortReady === true
  const formatReady = (format === 'short' && shortAvailable) || (format === 'long' && winners.some((row) => row.id === fromShort))
  const ready = topic.trim().length >= MIN_TOPIC && pickedIsValid && subjectReady && formatReady
  const hint = topicHint ? `From the radar: ${topicHint}` : 'For example: What if you never slept?'

  useEffect(() => {
    let alive = true
    api
      .channelShorts()
      .then((data) => alive && setChannel(data))
      .catch((cause: Error) => {
        if (cause instanceof Unauthorized) return onUnauthorized()
        if (alive) setChannelError(cause.message)
      })
    return () => {
      alive = false
    }
  }, [onUnauthorized])

  // A Short can only be chosen when `config/pipeline.yaml` has a short format.
  useEffect(() => {
    let alive = true
    fetch('/api/pipeline/formats')
      .then((response) => {
        if (response.status === 401) {
          onUnauthorized()
          return null
        }
        if (!response.ok) throw new Error(response.statusText)
        return response.json() as Promise<string[]>
      })
      .then((names) => {
        if (!alive || names === null) return
        const exists = names.some((name) => name.startsWith('short'))
        setShortReady(exists)
        if (!exists) setFormat('long')
      })
      .catch(() => {
        // Unknown formats: keep the plain default (long) and leave Short selectable.
        if (alive) setShortReady(true)
      })
    return () => {
      alive = false
    }
  }, [onUnauthorized])

  // A Short is drawn by a kit, so the crayon kit is picked for it unless another
  // Shorts-ready style is already chosen.
  useEffect(() => {
    if (format !== 'short') return
    const ready = (styles ?? []).filter((row) => !row.brand && row.has_style && row.short_ready)
    if (ready.length === 0) return
    if (picked !== null && ready.some((row) => row.style === picked)) return
    const preferred = ready.find((row) => row.style === 'wi-crayon') ?? ready[0]
    setPicked(preferred.style)
  }, [format, picked, styles])

  async function refreshChannel() {
    setRefreshing(true)
    setChannelError(null)
    try {
      await api.channelRefresh()
      setChannelError('Refreshing now. This takes a minute; reload the page when it is done.')
    } catch (cause) {
      if (cause instanceof Unauthorized) return onUnauthorized()
      setChannelError((cause as Error).message)
    } finally {
      setRefreshing(false)
    }
  }

  async function start() {
    if (!ready || picked === null) return
    setBusy(true)
    setMessage(null)
    setWarnings([])
    try {
      const result = await postMake({
        topic: topic.trim(),
        style: picked,
        subject: words,
        format,
        from_short: format === 'long' ? fromShort : undefined,
        override: override.trim() || undefined,
      })
      const notes = result.warnings ?? []
      if (notes.length > 0) {
        // The lane let it through with notes; show them instead of jumping past them.
        setWarnings(notes)
        setStarted(result.slug)
        return
      }
      onStarted(result.slug)
    } catch (cause) {
      if (cause instanceof Unauthorized) return onUnauthorized()
      setMessage((cause as Error).message)
    } finally {
      setBusy(false)
    }
  }

  return (
    <section className="rounded-xl border border-line bg-panel p-4 sm:p-5">
      <h2 className="text-lg font-semibold">Make a new video</h2>
      <p className="mt-1 text-sm text-muted">
        Write the topic, say what it is about, pick how it should look, then press Start. The
        studio researches it and writes the script, then stops and waits for you.
      </p>

      <label className="mt-4 block text-xs font-semibold uppercase tracking-wider text-muted" htmlFor="topic">
        The topic
      </label>
      <input
        id="topic"
        value={topic}
        onChange={(event) => setTopic(event.target.value)}
        maxLength={150}
        placeholder={hint}
        className="mt-2 w-full min-w-0 rounded-lg border border-line bg-panel-2 px-3 py-2 text-sm outline-none focus:border-accent"
      />
      <p className="mt-1 text-[11px] text-muted">At least {MIN_TOPIC} characters.</p>

      <label
        className="mt-4 block text-xs font-semibold uppercase tracking-wider text-muted"
        htmlFor="subject"
      >
        What is it about? (1-3 words, e.g. lottery, shark)
      </label>
      <input
        id="subject"
        value={subject}
        onChange={(event) => setSubject(event.target.value)}
        maxLength={80}
        placeholder="lottery, powerball, jackpot"
        className="mt-2 w-full min-w-0 rounded-lg border border-line bg-panel-2 px-3 py-2 text-sm outline-none focus:border-accent"
      />
      <p className="mt-1 text-[11px] text-muted">
        These words must appear in the title and on the thumbnail, so a viewer knows what the
        video is about before clicking.
      </p>

      <p className="mt-4 text-xs font-semibold uppercase tracking-wider text-muted">Format</p>
      <div className="mt-2 grid grid-cols-1 gap-2 sm:grid-cols-2">
        <button
          onClick={() => shortAvailable && setFormat('short')}
          disabled={!shortAvailable}
          aria-pressed={format === 'short'}
          className={`rounded-lg border px-3 py-2 text-left text-sm transition ${
            format === 'short'
              ? 'border-accent bg-accent/10'
              : shortAvailable
                ? 'border-line bg-panel-2 hover:border-accent/60'
                : 'border-line/60 bg-panel-2 opacity-50'
          }`}
        >
          <span className="block font-semibold">Short</span>
          <span className="mt-0.5 block text-[11px] leading-relaxed text-muted">
            {shortAvailable ? 'About 45-60 seconds. No Opus. Built from the crayon kit.' : SHORTS_NOT_AUTOMATED}
          </span>
          {shortAvailable && (
            <span className="mt-0.5 block text-[11px] leading-relaxed text-muted">
              Shorts have no music yet.
            </span>
          )}
        </button>
        <button
          onClick={() => setFormat('long')}
          aria-pressed={format === 'long'}
          className={`rounded-lg border px-3 py-2 text-left text-sm transition ${
            format === 'long' ? 'border-accent bg-accent/10' : 'border-line bg-panel-2 hover:border-accent/60'
          }`}
        >
          <span className="block font-semibold">Long version of a Short that did well</span>
          <span className="mt-0.5 block text-[11px] leading-relaxed text-muted">
            Only for a Short that beat the channel's median views.
          </span>
        </button>
      </div>

      {format === 'long' && (
        <div className="mt-3 rounded-lg border border-line bg-panel-2 p-3">
          {channelError && <p className="text-xs text-red-300">{channelError}</p>}
          {!channel && !channelError && <p className="text-xs text-muted">Loading the channel numbers…</p>}
          {channel && channel.stale && (
            <div className="mb-2 flex flex-wrap items-center justify-between gap-2">
              <p className="text-xs text-amber-200">
                The channel numbers are {channel.file_age_days ?? '?'} days old.
              </p>
              <button
                onClick={() => void refreshChannel()}
                disabled={refreshing}
                className="rounded-lg border border-line px-2.5 py-1 text-[11px] hover:border-accent disabled:opacity-50"
              >
                {refreshing ? 'Starting…' : 'Refresh channel numbers'}
              </button>
            </div>
          )}
          {channel && winners.length === 0 && (
            <p className="text-xs text-amber-200">
              No Short has beaten the median yet, so there is no Short to expand. Make a Short
              first.
            </p>
          )}
          {channel && channel.shorts.length > 0 && (
            <ul className="space-y-1.5">
              {channel.shorts.map((row) => {
                const active = fromShort === row.id
                return (
                  <li key={row.id}>
                    <button
                      onClick={() => row.beats_median && setFromShort(row.id)}
                      disabled={!row.beats_median}
                      aria-pressed={active}
                      className={`block w-full min-w-0 rounded-lg border px-2.5 py-1.5 text-left text-xs transition ${
                        active
                          ? 'border-accent bg-accent/10'
                          : row.beats_median
                            ? 'border-line hover:border-accent/60'
                            : 'border-line/60 opacity-50'
                      }`}
                    >
                      <span className="block truncate">{row.title}</span>
                      <span className="mt-0.5 block text-[11px] text-muted">
                        {formatCount(row.views)} views
                        {row.beats_median ? '' : ' · below the median, not usable'}
                      </span>
                    </button>
                  </li>
                )
              })}
            </ul>
          )}
          {channel?.median != null && (
            <p className="mt-2 text-[11px] text-muted">
              The median Short has {formatCount(channel.median)} views.
            </p>
          )}
        </div>
      )}

      <p className="mt-4 text-xs font-semibold uppercase tracking-wider text-muted">How it should look</p>
      {stylesError && <p className="mt-2 text-xs text-red-300">Could not load the styles: {stylesError}</p>}
      {!styles && !stylesError && <p className="mt-2 text-xs text-muted">Loading the styles…</p>}
      {styles && options.length === 0 && (
        <p className="mt-2 text-xs text-muted">No approved styles were found in harness/style/APPROVALS.md.</p>
      )}
      {styles && options.length > 0 && format === 'short' && shortOptions.length === 0 && (
        <p className="mt-2 text-xs text-muted">
          No approved style has a Shorts kit yet, so a Short cannot be made in this style.
        </p>
      )}
      <ul className="mt-2 grid grid-cols-1 gap-2 sm:grid-cols-2">
        {visible.map((style) => {
          const active = picked === style.style
          return (
            <li key={style.style} className="min-w-0">
              <button
                onClick={() => setPicked(style.style)}
                aria-pressed={active}
                className={`block h-full w-full min-w-0 overflow-hidden rounded-lg border text-left transition ${
                  active ? 'border-accent bg-accent/10' : 'border-line bg-panel-2 hover:border-accent/60'
                }`}
              >
                <div className="aspect-video w-full bg-panel">
                  {style.styleframe ? (
                    <img
                      src={mediaUrl(style.styleframe)}
                      alt=""
                      loading="lazy"
                      className="h-full w-full max-w-full object-cover"
                    />
                  ) : (
                    <div className="flex h-full items-center justify-center text-[11px] text-muted">
                      No preview image
                    </div>
                  )}
                </div>
                <div className="space-y-1 p-2">
                  <p className="text-sm font-semibold">{style.style}</p>
                  {style.summary_plain && (
                    <p className="text-[11px] leading-relaxed text-muted">{style.summary_plain}</p>
                  )}
                </div>
              </button>
            </li>
          )
        })}
      </ul>

      <details className="mt-4 rounded-lg border border-line bg-panel-2 px-3 py-2">
        <summary className="cursor-pointer text-xs font-semibold text-muted">
          Override the lane rule
        </summary>
        <label className="mt-2 block text-[11px] text-muted" htmlFor="override">
          Why are you breaking the rule? At least {MIN_OVERRIDE} characters; it is recorded with
          the video.
        </label>
        <input
          id="override"
          value={override}
          onChange={(event) => setOverride(event.target.value)}
          maxLength={500}
          placeholder="The lottery Short hit 1.2M off-platform, so this one does not need the median test."
          className="mt-1.5 w-full min-w-0 rounded-lg border border-line bg-panel px-3 py-2 text-sm outline-none focus:border-accent"
        />
        {override.trim().length > 0 && override.trim().length < MIN_OVERRIDE && (
          <p className="mt-1 text-[11px] text-amber-200">
            A reason needs {MIN_OVERRIDE} characters to count.
          </p>
        )}
      </details>

      {warnings.map((warning, index) => (
        <p
          key={index}
          className="mt-3 rounded-lg border border-amber-300/40 bg-amber-300/10 px-3 py-2 text-xs text-amber-100"
        >
          {warning}
        </p>
      ))}
      {message && (
        <p className="mt-3 whitespace-pre-line rounded-lg border border-red-400/40 bg-red-400/10 px-3 py-2 text-xs text-red-200">
          {message}
        </p>
      )}

      {started && (
        <button
          onClick={() => onStarted(started)}
          className="mt-3 rounded-lg border border-line px-3 py-1.5 text-xs hover:border-accent"
        >
          It started. Open the video
        </button>
      )}

      <button
        onClick={() => void start()}
        disabled={!ready || busy}
        className="mt-4 rounded-lg bg-accent px-4 py-2 text-sm font-semibold text-black disabled:opacity-50"
      >
        {busy ? 'Starting…' : 'Start'}
      </button>
    </section>
  )
}
