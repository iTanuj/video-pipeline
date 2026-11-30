/** Styles: what each approved look is, whether it changed, and which niches it serves. */

import { useEffect, useState } from 'react'
import type { StyleInfo } from './api'
import { api, formatDay, mediaUrl, plainWords, Unauthorized } from './api'

function statusChip(row: StyleInfo): { text: string; className: string } {
  if (row.brand) {
    return { text: 'Brand kit, not a video style', className: 'border-line bg-panel-2 text-muted' }
  }
  if (row.approved_unchanged === true) {
    return {
      text: 'Approved, unchanged',
      className: 'border-emerald-400/50 bg-emerald-400/10 text-emerald-200',
    }
  }
  if (row.approved_unchanged === false) {
    return {
      text: 'Changed since approval: needs your approval again',
      className: 'border-amber-300/50 bg-amber-300/10 text-amber-200',
    }
  }
  return { text: 'No style notes yet', className: 'border-line bg-panel-2 text-muted' }
}

export default function Styles({ onUnauthorized }: { onUnauthorized: () => void }) {
  const [rows, setRows] = useState<StyleInfo[] | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [attempt, setAttempt] = useState(0)

  useEffect(() => {
    let alive = true
    setError(null)
    api
      .styles()
      .then((data) => alive && setRows(data))
      .catch((cause: Error) => {
        if (cause instanceof Unauthorized) return onUnauthorized()
        if (alive) setError(cause.message)
      })
    return () => {
      alive = false
    }
  }, [attempt, onUnauthorized])

  return (
    <main className="mx-auto max-w-6xl px-4 py-6 sm:px-6 sm:py-8">
      <h1 className="text-2xl font-semibold">Styles</h1>
      <p className="mt-1 text-sm text-muted">
        The looks you have approved. A video picks one of these before it starts.
      </p>

      {error && (
        <div className="mt-6 rounded-xl border border-red-400/40 bg-red-400/10 p-4 text-sm">
          <p>Could not load the styles: {error}</p>
          <button
            onClick={() => setAttempt((n) => n + 1)}
            className="mt-3 rounded-lg border border-line px-3 py-1.5 text-xs hover:border-accent"
          >
            Try again
          </button>
        </div>
      )}

      {!rows && !error && <p className="mt-8 text-sm text-muted">Loading the styles…</p>}

      {rows && rows.length === 0 && (
        <p className="mt-8 text-sm text-muted">No styles have been approved yet.</p>
      )}

      {rows && rows.length > 0 && (
        <ul className="mt-6 grid grid-cols-1 gap-4 lg:grid-cols-2">
          {rows.map((row) => {
            const chip = statusChip(row)
            return (
              <li key={row.style} className="min-w-0">
                <article className="flex h-full min-w-0 flex-col overflow-hidden rounded-xl border border-line bg-panel">
                  <div className="aspect-video w-full bg-panel-2">
                    {row.styleframe ? (
                      <img
                        src={mediaUrl(row.styleframe)}
                        alt=""
                        loading="lazy"
                        className="h-full w-full max-w-full object-cover"
                      />
                    ) : (
                      <div className="flex h-full items-center justify-center text-xs text-muted">
                        {row.brand ? 'Brand kit, no styleframe' : 'No preview image'}
                      </div>
                    )}
                  </div>

                  <div className="flex flex-1 flex-col gap-3 p-4">
                    <div className="flex flex-wrap items-center gap-2">
                      <h2 className="mr-auto text-lg font-semibold">{row.style}</h2>
                      <span className={`rounded-full border px-2.5 py-0.5 text-[11px] ${chip.className}`}>
                        {chip.text}
                      </span>
                    </div>

                    <p className="text-sm leading-relaxed text-muted">
                      {row.summary_plain || (row.brand ? row.note : 'No plain summary yet.')}
                    </p>

                    <p className="text-xs text-muted">Approved {formatDay(row.at)}</p>

                    {row.demo && (
                      <video
                        controls
                        preload="metadata"
                        src={mediaUrl(row.demo)}
                        className="w-full rounded-lg border border-line bg-ink"
                      />
                    )}

                    <div className="flex flex-wrap items-center gap-1.5">
                      {row.niches.length > 0 ? (
                        row.niches.map((niche) => (
                          <span
                            key={niche}
                            className="rounded-full border border-line px-2 py-0.5 text-[11px] text-muted"
                          >
                            {plainWords(niche)}
                          </span>
                        ))
                      ) : (
                        <span className="text-[11px] text-muted">No niche uses this yet.</span>
                      )}
                    </div>
                  </div>
                </article>
              </li>
            )
          })}
        </ul>
      )}
    </main>
  )
}
