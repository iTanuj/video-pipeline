/**
 * The Tasks tab: every script, AI worker and video build, with why it failed.
 *
 * Live updates ride the `/api/tasks/stream` SSE; when the stream cannot connect the
 * page falls back to polling every 5 s, so it also works behind a proxy that buffers.
 */

import { useCallback, useEffect, useMemo, useState } from 'react'
import type { TaskRow, TaskStep } from './api'
import { api, Unauthorized } from './api'

const POLL_MS = 5000
/** Steps a running task shows before the "Show all" button. */
const LIVE_STEPS = 6

/** A worker step also carries the command it ran; `api.ts` may not know that yet. */
type ReadableStep = TaskStep & { command?: string | null }

const FILTERS = [
  { key: 'all', label: 'All' },
  { key: 'running', label: 'Running' },
  { key: 'failed', label: 'Failed' },
] as const

type Filter = (typeof FILTERS)[number]['key']

const KIND_WORD: Record<string, string> = {
  script: 'Script',
  worker: 'AI worker',
  conductor: 'Video build',
  agent: 'AI agent',
}

const STATUS_WORD: Record<string, string> = {
  running: 'Running',
  done: 'Done',
  failed: 'Failed',
  stale: 'Stopped',
}

const STATUS_DOT: Record<string, string> = {
  running: 'bg-sky-300 animate-pulse',
  done: 'bg-emerald-400',
  failed: 'bg-red-300',
  stale: 'bg-amber-300',
}

const STEP_WORD: Record<string, string> = {
  running: 'Running',
  done: 'Done',
  failed: 'Failed',
  stale: 'Stopped',
}

function dotClass(status: string): string {
  return STATUS_DOT[status] ?? 'bg-muted'
}

function word(status: string): string {
  return STATUS_WORD[status] ?? 'Unknown'
}

/** Seconds from `started` to `ended`, or to now while the task is still running. */
function elapsedSeconds(start?: string | null, end?: string | null): number | null {
  if (!start) return null
  const from = new Date(start).getTime()
  const to = end ? new Date(end).getTime() : Date.now()
  if (Number.isNaN(from) || Number.isNaN(to)) return null
  return Math.max(0, (to - from) / 1000)
}

function duration(seconds: number | null): string {
  if (seconds === null) return ''
  if (seconds < 60) return `${Math.round(seconds)}s`
  const minutes = Math.floor(seconds / 60)
  if (minutes < 60) return `${minutes}m ${Math.round(seconds % 60)}s`
  return `${Math.floor(minutes / 60)}h ${minutes % 60}m`
}

function metaText(value: unknown): string {
  if (value === null || value === undefined) return ''
  return typeof value === 'string' ? value : String(value)
}

export default function TasksPage({ onUnauthorized }: { onUnauthorized: () => void }) {
  const [tasks, setTasks] = useState<TaskRow[] | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [filter, setFilter] = useState<Filter>('all')
  const [now, setNow] = useState(() => Date.now())

  const refresh = useCallback(async () => {
    try {
      const body = await api.tasks('all', 200)
      setTasks(body.tasks)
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
    void refresh()
  }, [refresh])

  // Re-render once a second so "Running · 2m 14s" keeps counting.
  useEffect(() => {
    const timer = window.setInterval(() => setNow(Date.now()), 1000)
    return () => window.clearInterval(timer)
  }, [])

  useEffect(() => {
    let source: EventSource | null = null
    let timer: number | null = null
    let closed = false

    const startPolling = () => {
      if (closed || timer !== null) return
      timer = window.setInterval(() => void refresh(), POLL_MS)
    }

    try {
      source = new EventSource(api.tasksStream())
      source.addEventListener('tick', () => void refresh())
      source.onerror = () => {
        source?.close()
        source = null
        startPolling()
      }
    } catch {
      startPolling()
    }

    return () => {
      closed = true
      source?.close()
      if (timer !== null) window.clearInterval(timer)
    }
  }, [refresh])

  const all = tasks ?? []
  const visible = useMemo(
    () => (filter === 'all' ? all : all.filter((row) => row.status === filter)),
    [all, filter],
  )
  const running = visible.filter((row) => row.status === 'running')
  const recent = visible.filter((row) => row.status !== 'running')

  return (
    <main className="mx-auto max-w-6xl px-4 py-6 sm:px-6 sm:py-8">
      <div className="flex flex-wrap items-baseline justify-between gap-2">
        <h1 className="text-xl font-semibold">Tasks</h1>
        <p className="text-xs text-muted">Scripts, AI workers and video builds report here.</p>
      </div>

      <div className="mt-4 flex flex-wrap gap-2">
        {FILTERS.map((item) => (
          <button
            key={item.key}
            type="button"
            onClick={() => setFilter(item.key)}
            aria-pressed={filter === item.key}
            className={`rounded-lg border px-3 py-1.5 text-xs font-medium ${
              filter === item.key
                ? 'border-accent bg-accent text-black'
                : 'border-line bg-panel text-muted hover:text-white'
            }`}
          >
            {item.label}
          </button>
        ))}
      </div>

      {error && (
        <p className="mt-4 rounded-lg border border-red-400/40 bg-red-400/10 p-3 text-sm text-red-200">
          Could not load tasks: {error}
        </p>
      )}

      {tasks === null ? (
        error ? null : <p className="mt-6 text-sm text-muted">Loading tasks…</p>
      ) : visible.length === 0 ? (
        <p className="mt-6 rounded-xl border border-line bg-panel p-4 text-sm text-muted">
          {emptyWords(filter)}
        </p>
      ) : (
        <div className="mt-6 space-y-6">
          {running.length > 0 && (
            <section>
              <h2 className="text-xs font-semibold uppercase tracking-wide text-muted">
                Running now
              </h2>
              <ul className="mt-2 space-y-2">
                {running.map((task) => (
                  <TaskCard key={task.id} task={task} now={now} />
                ))}
              </ul>
            </section>
          )}
          {recent.length > 0 && (
            <section>
              <h2 className="text-xs font-semibold uppercase tracking-wide text-muted">
                Recent
              </h2>
              <ul className="mt-2 space-y-2">
                {recent.map((task) => (
                  <TaskCard key={task.id} task={task} now={now} />
                ))}
              </ul>
            </section>
          )}
        </div>
      )}
    </main>
  )
}

function emptyWords(filter: Filter): string {
  if (filter === 'running') return 'Nothing is running right now.'
  if (filter === 'failed') return 'Nothing has failed. That is a good sign.'
  return 'Nothing has run yet. Start a video, a niche scan, a voice job or an AI worker and it will appear here.'
}

function TaskCard({ task, now }: { task: TaskRow; now: number }) {
  // Only a running task opens itself; a finished one starts as one calm line.
  const [open, setOpen] = useState(task.status === 'running')
  const [showAll, setShowAll] = useState(false)
  const [details, setDetails] = useState(false)
  const [copied, setCopied] = useState(false)

  const running = task.status === 'running'
  const elapsed = elapsedSeconds(
    task.started,
    running ? new Date(now).toISOString() : task.ended,
  )
  const model = metaText(task.meta?.model)
  const failure = task.failure
  const steps: ReadableStep[] = task.steps ?? []
  const capped = running && !showAll && steps.length > LIVE_STEPS
  const shownSteps = capped ? steps.slice(-LIVE_STEPS) : steps

  async function copyFailure() {
    if (!failure) return
    const text = [failure.reason, `How to fix: ${failure.fix}`, failure.detail]
      .filter(Boolean)
      .join('\n\n')
    try {
      await navigator.clipboard.writeText(text)
      setCopied(true)
      window.setTimeout(() => setCopied(false), 1500)
    } catch {
      // The clipboard can be blocked; the details box still shows the text.
    }
  }

  return (
    <li className="min-w-0 rounded-xl border border-line bg-panel p-3 sm:p-4">
      <button
        type="button"
        onClick={() => setOpen((value) => !value)}
        aria-expanded={open}
        className="flex w-full min-w-0 items-start gap-2 text-left"
      >
        <span className={`mt-1.5 h-2 w-2 shrink-0 rounded-full ${dotClass(task.status)}`} />
        <span className="min-w-0 flex-1">
          <span className="block break-words text-sm font-semibold">{task.title || task.id}</span>
          <span className="mt-0.5 block text-[11px] text-muted">
            {KIND_WORD[task.kind] ?? task.kind}
            {model ? ` · ${model}` : ''}
            {elapsed !== null ? ` · ${duration(elapsed)}` : ''}
          </span>
          {steps.length > 0 && (
            <span className="mt-1 block text-[11px] text-muted">
              {open ? 'Hide steps' : `Show ${steps.length} ${steps.length === 1 ? 'step' : 'steps'}`}
            </span>
          )}
        </span>
        <span
          className={`shrink-0 text-right text-xs font-medium ${
            task.status === 'failed' ? 'text-red-300' : 'text-muted'
          }`}
        >
          {word(task.status)}
          {running && elapsed !== null ? ` · ${duration(elapsed)}` : ''}
        </span>
      </button>

      {failure && (
        <div className="mt-3 rounded-lg border border-red-400/40 bg-red-400/10 p-3">
          <p className="break-words text-xs leading-relaxed text-red-100">{failure.reason}</p>
          <p className="mt-1 break-words text-xs leading-relaxed text-red-100">
            <span className="font-semibold">How to fix: </span>
            {failure.fix}
          </p>
          <div className="mt-2 flex flex-wrap gap-2">
            <button
              type="button"
              onClick={() => setDetails((value) => !value)}
              className="rounded-lg border border-line bg-panel px-2.5 py-1 text-[11px] text-muted hover:text-white"
            >
              {details ? 'Hide details' : 'Show details'}
            </button>
            <button
              type="button"
              onClick={() => void copyFailure()}
              className="rounded-lg border border-line bg-panel px-2.5 py-1 text-[11px] text-muted hover:text-white"
            >
              {copied ? 'Copied' : 'Copy'}
            </button>
          </div>
          {details && (
            <pre className="mt-2 max-h-60 overflow-auto whitespace-pre-wrap break-words rounded-lg border border-line bg-ink p-2 font-mono text-[11px] leading-relaxed text-muted">
              {failure.detail || 'No more detail was recorded.'}
            </pre>
          )}
        </div>
      )}

      {open &&
        (steps.length === 0 ? (
          <p className="mt-3 border-t border-line pt-3 text-xs text-muted">
            No steps were recorded for this task.
          </p>
        ) : (
          <>
            <ol className="mt-3 space-y-1 border-t border-line pt-3">
              {shownSteps.map((step, index) => (
                <StepRow key={`${step.name}:${index}`} step={step} />
              ))}
            </ol>
            {capped && (
              <button
                type="button"
                onClick={() => setShowAll(true)}
                className="mt-2 rounded-lg border border-line bg-panel px-2.5 py-1 text-[11px] text-muted hover:text-white"
              >
                Show all {steps.length} steps
              </button>
            )}
          </>
        ))}
    </li>
  )
}

function StepRow({ step }: { step: ReadableStep }) {
  // A failed step shows its command and output at once; the rest stay closed.
  const [open, setOpen] = useState(step.status === 'failed')
  const running = step.status === 'running'
  const elapsed = elapsedSeconds(step.started, running ? null : step.ended)
  const failure = step.failure
  const command = step.command ?? ''
  const output = failure?.detail || step.detail

  return (
    <li className="min-w-0">
      <button
        type="button"
        onClick={() => setOpen((value) => !value)}
        aria-expanded={open}
        className="flex w-full min-w-0 items-baseline gap-2 rounded-lg px-1 py-1 text-left hover:bg-panel-2"
      >
        <span className={`h-2 w-2 shrink-0 self-center rounded-full ${dotClass(step.status)}`} />
        <span className="min-w-0 flex-1 break-words text-[12px] leading-snug">{step.name}</span>
        <span
          className={`shrink-0 text-right text-[11px] ${
            step.status === 'failed' ? 'text-red-300' : 'text-muted'
          }`}
        >
          {STEP_WORD[step.status] ?? step.status}
          {elapsed !== null ? ` · ${duration(elapsed)}` : ''}
        </span>
      </button>

      {open && (command || output) && (
        <pre className="mt-1 ml-4 max-h-48 overflow-auto whitespace-pre-wrap break-words rounded-lg border border-line bg-ink p-2 font-mono text-[11px] leading-relaxed text-muted">
          {command ? `$ ${command}` : ''}
          {command && output ? '\n\n' : ''}
          {output || 'No output was recorded.'}
        </pre>
      )}

      {open && failure && (
        <p className="mt-1 ml-4 break-words text-[11px] leading-relaxed text-red-200">
          <span className="font-semibold">How to fix: </span>
          {failure.fix}
        </p>
      )}
    </li>
  )
}
