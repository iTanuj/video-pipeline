/** Costs: how much the cheap models are doing, what Opus ran, and where the calls went. */

import { useEffect, useState } from 'react'
import type { Costs } from './api'
import { api, formatCount, plainWords, Unauthorized } from './api'

const WINDOWS = [7, 30, 90]
const TARGET = 0.85
const TIER_LABEL: Record<string, string> = {
  '0': 'Free, deterministic steps',
  '1': 'Cheap models',
  '2': 'Review models',
  '3': 'Opus',
  '?': 'Not recorded',
}

function videoName(slug: string): string {
  return slug === 'studio' ? 'Studio jobs (no video)' : plainWords(slug)
}

export default function CostsPage({ onUnauthorized }: { onUnauthorized: () => void }) {
  const [days, setDays] = useState(30)
  const [data, setData] = useState<Costs | null>(null)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    let alive = true
    setError(null)
    api
      .costs(days)
      .then((body) => alive && setData(body))
      .catch((cause: Error) => {
        if (cause instanceof Unauthorized) return onUnauthorized()
        if (alive) setError(cause.message)
      })
    return () => {
      alive = false
    }
  }, [days, onUnauthorized])

  const models = data
    ? Object.entries(data.by_model).sort((a, b) => b[1].calls - a[1].calls)
    : []
  const videos = data
    ? Object.entries(data.by_production).sort((a, b) => b[1].calls - a[1].calls)
    : []
  const share = data ? Math.round(data.tier1_share * 1000) / 10 : 0
  const onTarget = (data?.tier1_share ?? 0) >= TARGET

  return (
    <main className="mx-auto max-w-6xl px-4 py-6 sm:px-6 sm:py-8">
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <h1 className="text-2xl font-semibold">Costs</h1>
          <p className="mt-1 text-sm text-muted">
            How many AI tasks ran, who did them, and when Opus was used.
          </p>
        </div>
        <div className="flex gap-1 rounded-lg border border-line bg-panel p-1">
          {WINDOWS.map((option) => (
            <button
              key={option}
              onClick={() => setDays(option)}
              aria-pressed={days === option}
              className={`rounded-md px-3 py-1.5 text-xs font-medium ${
                days === option ? 'bg-accent text-black' : 'text-muted hover:text-white'
              }`}
            >
              {option} days
            </button>
          ))}
        </div>
      </div>

      {error && (
        <div className="mt-6 rounded-xl border border-red-400/40 bg-red-400/10 p-4 text-sm">
          <p>Could not load the costs: {error}</p>
        </div>
      )}

      {!data && !error && <p className="mt-8 text-sm text-muted">Loading the costs…</p>}

      {data && (
        <>
          <section className="mt-6 grid grid-cols-1 gap-4 sm:grid-cols-3">
            <div className="rounded-xl border border-line bg-panel p-4">
              <p className="text-xs uppercase tracking-wide text-muted">AI tasks</p>
              <p className="mt-2 text-3xl font-semibold">{formatCount(data.total_calls)}</p>
              <p className="mt-1 text-xs text-muted">In the last {data.days} days.</p>
            </div>
            <div
              className={`rounded-xl border bg-panel p-4 ${
                onTarget ? 'border-emerald-400/40' : 'border-red-400/40'
              }`}
            >
              <p className="text-xs uppercase tracking-wide text-muted">Done by cheap models</p>
              <p
                className={`mt-2 text-3xl font-semibold ${
                  onTarget ? 'text-emerald-300' : 'text-red-300'
                }`}
              >
                {share}%
              </p>
              <p className={`mt-1 text-xs ${onTarget ? 'text-emerald-300' : 'text-red-300'}`}>
                {onTarget ? 'on target' : 'below target'} · target 85%
              </p>
            </div>
            <div className="rounded-xl border border-line bg-panel p-4">
              <p className="text-xs uppercase tracking-wide text-muted">Opus film runs</p>
              <p className="mt-2 text-3xl font-semibold">{data.opus_runs.length}</p>
              <p className="mt-1 text-xs text-muted">Premium passes in the window.</p>
            </div>
          </section>

          <section className="mt-6 rounded-xl border border-line bg-panel p-4 sm:p-5">
            <h2 className="text-lg font-semibold">Tasks by kind</h2>
            <ul className="mt-3 grid grid-cols-2 gap-2 sm:grid-cols-5">
              {Object.entries(data.calls_by_tier).map(([tier, calls]) => (
                <li key={tier} className="rounded-lg border border-line bg-panel-2 px-3 py-2">
                  <p className="text-[11px] text-muted">{TIER_LABEL[tier] ?? `Tier ${tier}`}</p>
                  <p className="mt-1 text-lg font-semibold">{calls}</p>
                </li>
              ))}
            </ul>
          </section>

          <section className="mt-6 rounded-xl border border-line bg-panel p-4 sm:p-5">
            <h2 className="text-lg font-semibold">By model</h2>
            {models.length === 0 ? (
              <p className="mt-2 text-sm text-muted">No model calls in this window.</p>
            ) : (
              <div className="mt-3 overflow-x-auto">
                <table className="w-full min-w-[520px] text-left text-sm">
                  <thead className="text-[11px] uppercase tracking-wide text-muted">
                    <tr>
                      <th className="py-2 pr-3 font-medium">Model</th>
                      <th className="py-2 pr-3 font-medium">Calls</th>
                      <th className="py-2 pr-3 font-medium">Failures</th>
                      <th className="py-2 font-medium">Tokens in / out</th>
                    </tr>
                  </thead>
                  <tbody>
                    {models.map(([model, row]) => (
                      <tr key={model} className="border-t border-line">
                        <td className="py-2 pr-3">{model}</td>
                        <td className="py-2 pr-3">{row.calls}</td>
                        <td className={`py-2 pr-3 ${row.failures > 0 ? 'text-red-300' : 'text-muted'}`}>
                          {row.failures}
                        </td>
                        <td className="py-2 text-muted">
                          {formatCount(row.tokens_in)} / {formatCount(row.tokens_out)}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </section>

          <section className="mt-6 rounded-xl border border-line bg-panel p-4 sm:p-5">
            <h2 className="text-lg font-semibold">Opus runs</h2>
            {data.opus_runs.length === 0 ? (
              <p className="mt-2 text-sm text-muted">Opus was not used in this window.</p>
            ) : (
              <ul className="mt-3 space-y-2">
                {data.opus_runs.map((run) => (
                  <li
                    key={`${run.production}:${run.job}`}
                    className="rounded-lg border border-line bg-panel-2 p-3"
                  >
                    <div className="flex flex-wrap items-baseline gap-2">
                      <p className="mr-auto text-sm font-semibold">{videoName(run.production)}</p>
                      <span className="text-xs text-muted">
                        {run.wall_s === null ? 'time not measured' : `${Math.round(run.wall_s / 60)} min`}
                      </span>
                      {run.tokens !== null && (
                        <span className="text-xs text-muted">{formatCount(run.tokens)} tokens</span>
                      )}
                    </div>
                    {run.reason && <p className="mt-1 text-xs text-muted">{run.reason}</p>}
                  </li>
                ))}
              </ul>
            )}
          </section>

          <section className="mt-6 rounded-xl border border-line bg-panel p-4 sm:p-5">
            <h2 className="text-lg font-semibold">By video</h2>
            {videos.length === 0 ? (
              <p className="mt-2 text-sm text-muted">No calls in this window.</p>
            ) : (
              <div className="mt-3 overflow-x-auto">
                <table className="w-full min-w-[420px] text-left text-sm">
                  <thead className="text-[11px] uppercase tracking-wide text-muted">
                    <tr>
                      <th className="py-2 pr-3 font-medium">Video</th>
                      <th className="py-2 pr-3 font-medium">Calls</th>
                      <th className="py-2 font-medium">Opus calls</th>
                    </tr>
                  </thead>
                  <tbody>
                    {videos.map(([slug, row]) => (
                      <tr key={slug} className="border-t border-line">
                        <td className="py-2 pr-3">{videoName(slug)}</td>
                        <td className="py-2 pr-3">{row.calls}</td>
                        <td className="py-2 text-muted">{row.tier3}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </section>
        </>
      )}
    </main>
  )
}
