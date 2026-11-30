import { useEffect, useState } from 'react'
import type { PipelineStage, Production, Stage, Status, StyleInfo, TrashItem } from './api'
import { api, formatSize, formatWhen, mediaUrl, Unauthorized, updatedAgo } from './api'
import MakeVideo from './MakeVideo'
import { stageLabel } from './labels'

const STATUS_STYLE: Record<Status, string> = {
  done: 'border-accent/50 bg-accent/15 text-accent',
  'in progress': 'border-line bg-panel-2 text-white',
  shelved: 'border-line bg-transparent text-muted',
}

const STATUS_LABEL: Record<Status, string> = {
  done: 'Done',
  'in progress': 'In progress',
  shelved: 'Shelved',
}

type NeedsYou = { slug: string; title: string; stages: PipelineStage[] }

export default function Home({
  prefill,
  onUnauthorized,
}: {
  prefill: { style: string | null; topic: string | null } | null
  onUnauthorized: () => void
}) {
  const [rows, setRows] = useState<Production[] | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [attempt, setAttempt] = useState(0)
  const [styles, setStyles] = useState<StyleInfo[] | null>(null)
  const [stylesError, setStylesError] = useState<string | null>(null)
  const [needs, setNeeds] = useState<NeedsYou[]>([])
  const [phoneUrl, setPhoneUrl] = useState<string | null>(null)
  const [trash, setTrash] = useState<TrashItem[] | null>(null)

  useEffect(() => {
    let alive = true
    setError(null)
    api
      .list()
      .then((data) => alive && setRows(data))
      .catch((cause: Error) => {
        if (cause instanceof Unauthorized) return onUnauthorized()
        if (alive) setError(cause.message)
      })
    api
      .styles()
      .then((data) => alive && setStyles(data))
      .catch((cause: Error) => {
        if (cause instanceof Unauthorized) return onUnauthorized()
        if (alive) setStylesError(cause.message)
      })
    api
      .connectInfo()
      .then((info) => alive && setPhoneUrl(info.lan ? info.phone_url : null))
      .catch(() => undefined)
    api
      .trash()
      .then((data) => alive && setTrash(data))
      .catch((cause: Error) => {
        if (cause instanceof Unauthorized) return onUnauthorized()
        if (alive) setTrash([])
      })
    return () => {
      alive = false
    }
  }, [attempt, onUnauthorized])

  // Only videos the conductor made can wait on a step; older ones are reported, not run.
  useEffect(() => {
    if (!rows) return
    let alive = true
    const targets = rows.filter((row) => !row.legacy)
    void Promise.all(
      targets.map(async (row): Promise<NeedsYou | null> => {
        try {
          const pipeline = await api.pipeline(row.slug)
          const waiting = pipeline.stages.filter(
            (stage) => stage.status === 'waiting_gate' || stage.status === 'needs_you',
          )
          return waiting.length > 0 ? { slug: row.slug, title: row.title, stages: waiting } : null
        } catch {
          return null
        }
      }),
    ).then((found) => {
      if (!alive) return
      setNeeds(found.filter((row): row is NeedsYou => row !== null))
    })
    return () => {
      alive = false
    }
  }, [rows])

  return (
    <main className="mx-auto max-w-6xl px-4 py-6 sm:px-6 sm:py-8">
      <h1 className="text-2xl font-semibold">Your videos</h1>
      <p className="mt-1 text-sm text-muted">
        Everything the studio has made on this computer. Start a new one, or follow the one that
        needs you.
      </p>

      {phoneUrl && (
        <div className="mt-4 rounded-xl border border-line bg-panel px-4 py-3">
          <p className="text-[11px] font-semibold uppercase tracking-wider text-muted">Open on your phone</p>
          <a href={phoneUrl} className="mt-1 block break-all font-mono text-sm text-accent hover:underline">
            {phoneUrl}
          </a>
          <p className="mt-1 text-xs text-muted">
            Same Wi-Fi, then enter the passcode shown in the Studio window.
          </p>
        </div>
      )}

      <div className="mt-6">
        <MakeVideo
          key={`${prefill?.style ?? ''}:${prefill?.topic ?? ''}`}
          styles={styles}
          stylesError={stylesError}
          initialStyle={prefill?.style ?? null}
          topicHint={prefill?.topic ?? null}
          onUnauthorized={onUnauthorized}
          onStarted={(slug) => {
            window.location.hash = `#/p/${encodeURIComponent(slug)}`
          }}
        />
      </div>

      {needs.length > 0 && (
        <section className="mt-6">
          <h2 className="text-xs font-semibold uppercase tracking-wider text-amber-300">Needs you</h2>
          <ul className="mt-2 grid grid-cols-1 gap-2 sm:grid-cols-2">
            {needs.map((row) => (
              <li key={row.slug} className="min-w-0">
                <a
                  href={`#/p/${encodeURIComponent(row.slug)}`}
                  className="block min-w-0 rounded-lg border border-amber-300/40 bg-amber-300/10 px-3 py-2 hover:border-amber-300"
                >
                  <p className="truncate text-sm font-semibold">{row.title}</p>
                  <p className="mt-0.5 text-[11px] leading-relaxed text-muted">
                    {row.stages.map((stage) => stageLabel(stage.stage)).join(' · ')}
                  </p>
                </a>
              </li>
            ))}
          </ul>
        </section>
      )}

      {error && (
        <div className="mt-6 rounded-xl border border-red-400/40 bg-red-400/10 p-4 text-sm">
          <p>Could not load your videos: {error}</p>
          <button onClick={() => setAttempt((n) => n + 1)} className="mt-3 rounded-lg border border-line px-3 py-1.5 text-xs hover:border-accent">
            Try again
          </button>
        </div>
      )}

      {!rows && !error && <p className="mt-8 text-sm text-muted">Loading your videos…</p>}

      {rows && rows.length === 0 && (
        <p className="mt-8 text-sm text-muted">There are no videos yet. Start one above.</p>
      )}

      {rows && rows.length > 0 && (
        <ul className="mt-6 grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {rows.map((row) => (
            <li key={row.slug} className="min-w-0">
              <a
                href={`#/p/${encodeURIComponent(row.slug)}`}
                className="block min-w-0 overflow-hidden rounded-xl border border-line bg-panel transition hover:border-accent/60 hover:bg-panel-2 focus:border-accent focus:outline-none"
              >
                <div className="aspect-video w-full min-w-0 bg-panel-2">
                  {row.thumbnail ? (
                    <img src={mediaUrl(row.thumbnail)} alt="" loading="lazy" className="h-full w-full max-w-full object-cover" />
                  ) : (
                    <div className="flex h-full items-center justify-center text-xs text-muted">No thumbnail yet</div>
                  )}
                </div>
                <div className="space-y-3 p-4">
                  <div className="flex flex-wrap items-center gap-2">
                    {row.format && (
                      <span className="rounded-full border border-line px-2 py-0.5 text-[11px] uppercase tracking-wide text-muted">
                        {row.format}
                      </span>
                    )}
                    {row.niche && (
                      <span className="rounded-full border border-line px-2 py-0.5 text-[11px] text-muted">{row.niche}</span>
                    )}
                    <span className={`rounded-full border px-2 py-0.5 text-[11px] ${STATUS_STYLE[row.status]}`}>
                      {STATUS_LABEL[row.status]}
                    </span>
                  </div>
                  <h2 className="text-base font-semibold leading-snug">{row.title}</h2>
                  <StageDots stages={row.stages} />
                  <p className="text-xs text-muted">Updated {updatedAgo(row.updated)}</p>
                </div>
              </a>
            </li>
          ))}
        </ul>
      )}

      {trash && trash.length > 0 && (
        <RecentlyDeleted
          items={trash}
          onChanged={() => setAttempt((n) => n + 1)}
          onUnauthorized={onUnauthorized}
        />
      )}
    </main>
  )
}

function RecentlyDeleted({
  items,
  onChanged,
  onUnauthorized,
}: {
  items: TrashItem[]
  onChanged: () => void
  onUnauthorized: () => void
}) {
  return (
    <details className="mt-8 rounded-xl border border-line bg-panel">
      <summary className="cursor-pointer px-4 py-3 text-sm text-muted">
        Recently deleted ({items.length})
      </summary>
      <ul className="divide-y divide-line border-t border-line">
        {items.map((item) => (
          <TrashRow key={item.id} item={item} onChanged={onChanged} onUnauthorized={onUnauthorized} />
        ))}
      </ul>
    </details>
  )
}

function TrashRow({
  item,
  onChanged,
  onUnauthorized,
}: {
  item: TrashItem
  onChanged: () => void
  onUnauthorized: () => void
}) {
  const [asking, setAsking] = useState(false)
  const [typed, setTyped] = useState('')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<string | null>(null)

  async function restore() {
    setBusy(true)
    setError(null)
    try {
      await api.restoreVideo(item.id)
      onChanged()
    } catch (cause) {
      if (cause instanceof Unauthorized) return onUnauthorized()
      setError((cause as Error).message)
      setBusy(false)
    }
  }

  async function purge() {
    setBusy(true)
    setError(null)
    try {
      await api.purgeVideo(item.id, typed.trim())
      onChanged()
    } catch (cause) {
      if (cause instanceof Unauthorized) return onUnauthorized()
      setError((cause as Error).message)
      setBusy(false)
    }
  }

  return (
    <li className="min-w-0 px-4 py-3">
      <div className="flex flex-wrap items-start justify-between gap-x-4 gap-y-2">
        <div className="min-w-0">
          <p className="break-words text-sm font-medium">{item.title}</p>
          <p className="mt-0.5 text-xs text-muted">
            Deleted {formatWhen(item.deleted_at)} · {formatSize(item.size_bytes)}
          </p>
        </div>
        <div className="flex flex-wrap gap-2">
          <button
            onClick={() => void restore()}
            disabled={busy}
            className="rounded-lg border border-line px-3 py-1.5 text-xs hover:border-accent disabled:opacity-50"
          >
            Restore
          </button>
          <button
            onClick={() => setAsking((open) => !open)}
            disabled={busy}
            className="rounded-lg border border-red-400/40 px-3 py-1.5 text-xs text-red-300 hover:border-red-400 disabled:opacity-50"
          >
            Delete forever
          </button>
        </div>
      </div>

      {asking && (
        <div className="mt-3 rounded-lg border border-red-400/40 bg-red-400/10 p-3">
          <p className="text-xs leading-relaxed">
            This cannot be undone. It frees {formatSize(item.size_bytes)}. Type{' '}
            <span className="font-mono text-white">{item.slug}</span> to confirm.
          </p>
          <div className="mt-2 flex flex-col gap-2 sm:flex-row">
            <input
              value={typed}
              onChange={(event) => setTyped(event.target.value)}
              placeholder={item.slug}
              autoComplete="off"
              className="min-w-0 flex-1 rounded-lg border border-line bg-panel px-2 py-1.5 font-mono text-xs outline-none focus:border-accent"
            />
            <button
              onClick={() => void purge()}
              disabled={busy || typed.trim() !== item.slug}
              className="rounded-lg bg-red-400 px-3 py-1.5 text-xs font-semibold text-black disabled:opacity-40"
            >
              {busy ? 'Deleting…' : 'Delete forever'}
            </button>
          </div>
          {error && <p className="mt-2 text-xs text-red-300">{error}</p>}
        </div>
      )}

      {!asking && error && <p className="mt-2 text-xs text-red-300">{error}</p>}
    </li>
  )
}

function StageDots({ stages }: { stages: Stage[] }) {
  const [active, setActive] = useState<string | null>(null)
  return (
    <div className="flex items-center gap-2 pt-1">
      {stages.map((stage) => (
        <span
          key={stage.key}
          tabIndex={0}
          role="img"
          aria-label={`${stage.label}: ${stage.done ? 'done' : 'not done yet'}`}
          onClick={(event) => {
            event.preventDefault()
            event.stopPropagation()
            setActive((current) => (current === stage.key ? null : stage.key))
          }}
          className="stage relative flex h-4 w-3.5 cursor-pointer items-center justify-center outline-none"
        >
          <span className={`h-2.5 w-2.5 rounded-full ${stage.done ? 'bg-accent' : 'border border-line'}`} />
          <span
            className={`stage-label pointer-events-none absolute -top-7 left-1/2 z-10 -translate-x-1/2 whitespace-nowrap rounded border border-line bg-panel-2 px-1.5 py-0.5 text-[10px] text-white ${
              active === stage.key ? 'opacity-100' : ''
            }`}
          >
            {stage.label}
          </span>
        </span>
      ))}
    </div>
  )
}
