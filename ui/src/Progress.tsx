/** The Progress tab: what the conductor is doing, what it waits on, and the buttons. */

import { useCallback, useEffect, useState } from 'react'
import type { Detail, MusicTrack, Pipeline, PipelineStage, RunBody } from './api'
import { api, mediaUrl, Unauthorized } from './api'
import { STATUS_DOT, STATUS_TEXT, STATUS_WORD, stageLabel } from './labels'

type Props = {
  slug: string
  detail: Detail
  pipeline: Pipeline | null
  pipelineError: string | null
  refresh: () => Promise<void>
  refreshDetail: () => Promise<void>
  onOpenTab: (tab: string) => void
  onUnauthorized: () => void
}

/** What the user is being asked to look at before approving a step. */
const REVIEW_HINT: Record<string, string> = {
  script: 'Read the script, then approve it or add a comment under the lines you want changed.',
  film: 'Watch the film, then approve it.',
  music_pick: 'Listen to the tracks and pick the one you want.',
  package: 'Check the title, description and thumbnails, then approve them.',
}

export default function Progress(props: Props) {
  const {
    slug,
    detail,
    pipeline,
    pipelineError,
    refresh,
    refreshDetail,
    onOpenTab,
    onUnauthorized,
  } = props
  const [notice, setNotice] = useState<string | null>(null)
  const [busy, setBusy] = useState<string | null>(null)
  const [logOpen, setLogOpen] = useState(false)
  const [logLines, setLogLines] = useState<string[]>([])

  const loadLog = useCallback(async () => {
    try {
      setLogLines((await api.log(slug)).lines)
    } catch (cause) {
      if (cause instanceof Unauthorized) onUnauthorized()
    }
  }, [slug, onUnauthorized])

  useEffect(() => {
    if (logOpen) void loadLog()
  }, [logOpen, loadLog, pipeline])

  const act = useCallback(
    async (label: string, message: string | null, action: () => Promise<void>) => {
      setBusy(label)
      setNotice(null)
      try {
        await action()
        if (message) setNotice(message)
      } catch (cause) {
        if (cause instanceof Unauthorized) return onUnauthorized()
        setNotice((cause as Error).message)
      } finally {
        setBusy(null)
        await refresh()
        if (logOpen) void loadLog()
      }
    },
    [onUnauthorized, refresh, logOpen, loadLog],
  )

  const run = (body: RunBody) =>
    act('run', 'Started. This page follows along by itself.', async () => {
      await api.run(slug, body)
    })

  const approve = (stage: string, note: string) =>
    act('approve', `Approved: ${stageLabel(stage)}.`, async () => {
      await api.approveStage(slug, stage, note)
      await refreshDetail()
    })

  const pickTrack = (trackId: string) =>
    act('music', 'Music picked.', async () => {
      await api.pickMusic(slug, trackId)
      await refreshDetail()
    })

  const noteThenRun = (text: string) =>
    act('note', 'Sent your note. Starting again…', async () => {
      await api.addNote(slug, 'general', text)
      await api.run(slug, {})
    })

  if (!pipeline) {
    if (pipelineError) {
      return (
        <div className="rounded-xl border border-red-400/40 bg-red-400/10 p-3 text-sm">
          <p>Could not read the steps: {pipelineError}</p>
          <button
            onClick={() => void refresh()}
            className="mt-2 rounded-lg border border-line px-3 py-1.5 text-xs hover:border-accent"
          >
            Try again
          </button>
        </div>
      )
    }
    return <p className="text-sm text-muted">Loading the steps…</p>
  }

  const next = pipeline.stages.find((row) => row.status !== 'done')
  const disabled = busy !== null
  const canContinue =
    !pipeline.legacy &&
    !pipeline.running &&
    next !== undefined &&
    next.status === 'pending' &&
    next.stage !== 'film'

  const actions = { busy, disabled, onRun: run, onApprove: approve, onNoteThenRun: noteThenRun, onPickTrack: pickTrack }

  return (
    <div className="space-y-4">
      {pipeline.legacy && (
        <p className="rounded-lg border border-line bg-panel px-3 py-2 text-xs leading-relaxed text-muted">
          Made before the app: conductor steps are shown from its files. This video's steps are
          run from the command line.
        </p>
      )}

      {notice && (
        <p className="rounded-lg border border-line bg-panel px-3 py-2 text-xs leading-relaxed">
          {notice}
        </p>
      )}

      {!pipeline.legacy && (
        <div className="flex flex-wrap items-center gap-3">
          <button
            onClick={() => run({})}
            disabled={!canContinue || disabled}
            className="rounded-lg bg-accent px-3 py-2 text-sm font-semibold text-black disabled:opacity-50"
          >
            {pipeline.running || busy === 'run' ? 'Working…' : 'Continue'}
          </button>
          <span className="text-xs text-muted">
            {pipeline.running
              ? 'The studio is working. You can leave this page open.'
              : canContinue
                ? 'Runs the next step and stops when it needs you.'
                : 'Nothing to run right now.'}
          </span>
        </div>
      )}

      <ol className="space-y-2">
        {pipeline.stages.map((stage) => (
          <li key={stage.stage} className="min-w-0 rounded-xl border border-line bg-panel p-3">
            <div className="flex items-start justify-between gap-3">
              <div className="flex min-w-0 items-start gap-2">
                <span className={`mt-1.5 h-2 w-2 shrink-0 rounded-full ${STATUS_DOT[stage.status]}`} />
                <div className="min-w-0">
                  <p className={`text-sm font-semibold ${stage.status === 'pending' ? 'text-muted' : 'text-white'}`}>
                    {stageLabel(stage.stage)}
                  </p>
                  {stage.status === 'waiting_gate' && (
                    <p className="mt-1 text-xs leading-relaxed text-muted">
                      {REVIEW_HINT[stage.stage] ?? 'Review this step, then approve it.'}
                    </p>
                  )}
                </div>
              </div>
              <span className={`shrink-0 text-xs ${STATUS_TEXT[stage.status]}`}>
                {STATUS_WORD[stage.status]}
              </span>
            </div>

            <StageBody
              stage={stage}
              detail={detail}
              budget={pipeline.budget}
              actions={actions}
              onOpenTab={onOpenTab}
              onRun={run}
            />
          </li>
        ))}
      </ol>

      <details
        className="rounded-xl border border-line bg-panel"
        onToggle={(event) => setLogOpen(event.currentTarget.open)}
      >
        <summary className="cursor-pointer px-3 py-2 text-xs font-semibold text-muted">
          What the AI is doing
        </summary>
        <pre className="max-h-64 overflow-auto whitespace-pre-wrap break-words border-t border-line px-3 py-2 font-mono text-[11px] leading-relaxed text-muted">
          {logLines.length > 0 ? logLines.join('\n') : 'Nothing has been logged for this video yet.'}
        </pre>
      </details>
    </div>
  )
}

type Actions = {
  busy: string | null
  disabled: boolean
  onRun: (body: RunBody) => void
  onApprove: (stage: string, note: string) => void
  onNoteThenRun: (text: string) => void
  onPickTrack: (trackId: string) => void
}

function StageBody({
  stage,
  detail,
  budget,
  actions,
  onOpenTab,
  onRun,
}: {
  stage: PipelineStage
  detail: Detail
  budget: Pipeline['budget']
  actions: Actions
  onOpenTab: (tab: string) => void
  onRun: (body: RunBody) => void
}) {
  if (stage.status === 'needs_you') {
    return <NeedsYou stage={stage} actions={actions} />
  }
  if (stage.status === 'waiting_gate') {
    return <WaitingGate stage={stage} detail={detail} actions={actions} onOpenTab={onOpenTab} />
  }
  if (stage.stage === 'film' && stage.status === 'pending' && !detail.legacy) {
    return <FilmPanel budget={budget} actions={actions} onRun={onRun} />
  }
  if (stage.stage === 'music_pick' && stage.status === 'pending' && !detail.legacy) {
    return <MusicPicker disabled={actions.disabled} onPick={actions.onPickTrack} />
  }
  if (stage.status === 'running' && stage.detail) {
    return <p className="mt-2 font-mono text-[11px] text-muted">{stage.detail}</p>
  }
  return null
}

function WaitingGate({
  stage,
  detail,
  actions,
  onOpenTab,
}: {
  stage: PipelineStage
  detail: Detail
  actions: Actions
  onOpenTab: (tab: string) => void
}) {
  const [note, setNote] = useState('')

  return (
    <div className="mt-3 space-y-3">
      {stage.stage === 'script' && (
        <button
          onClick={() => onOpenTab('Script')}
          className="rounded-lg border border-line px-3 py-1.5 text-xs hover:border-accent"
        >
          Open the script
        </button>
      )}
      {stage.stage === 'package' && (
        <button
          onClick={() => onOpenTab('Package')}
          className="rounded-lg border border-line px-3 py-1.5 text-xs hover:border-accent"
        >
          Open the package
        </button>
      )}
      {stage.stage === 'film' && detail.video && (
        <video
          controls
          preload="metadata"
          src={mediaUrl(detail.video)}
          className="aspect-video w-full max-w-full rounded-lg border border-line bg-black"
        />
      )}
      {stage.stage === 'music_pick' && (
        <MusicPicker disabled={actions.disabled} onPick={actions.onPickTrack} />
      )}

      {!detail.legacy && (
        <div className="flex flex-col gap-2 sm:flex-row">
          <input
            value={note}
            onChange={(event) => setNote(event.target.value)}
            placeholder="Optional note for the record"
            className="min-w-0 flex-1 rounded-lg border border-line bg-panel-2 px-3 py-2 text-xs outline-none focus:border-accent"
          />
          <button
            onClick={() => {
              actions.onApprove(stage.stage, note)
              setNote('')
            }}
            disabled={actions.disabled}
            className="rounded-lg bg-accent px-3 py-2 text-xs font-semibold text-black disabled:opacity-50"
          >
            {actions.busy === 'approve' ? 'Approving…' : 'Approve'}
          </button>
        </div>
      )}
    </div>
  )
}

function NeedsYou({ stage, actions }: { stage: PipelineStage; actions: Actions }) {
  const [note, setNote] = useState('')

  return (
    <div className="mt-3 space-y-3">
      <pre className="max-h-56 overflow-auto whitespace-pre-wrap break-words rounded-lg border border-red-400/40 bg-red-400/10 p-2 text-[11px] leading-relaxed text-red-100">
        {stage.detail || 'The AI stopped here and needs a decision.'}
      </pre>
      <button
        onClick={() => actions.onRun({})}
        disabled={actions.disabled}
        className="rounded-lg border border-line bg-panel-2 px-3 py-1.5 text-xs hover:border-accent disabled:opacity-50"
      >
        Try again
      </button>
      <div className="space-y-2">
        <textarea
          value={note}
          onChange={(event) => setNote(event.target.value)}
          rows={2}
          placeholder="Add a note for the AI"
          className="w-full min-w-0 rounded-lg border border-line bg-panel-2 px-3 py-2 text-xs outline-none focus:border-accent"
        />
        <button
          onClick={() => {
            actions.onNoteThenRun(note)
            setNote('')
          }}
          disabled={actions.disabled || note.trim().length === 0}
          className="rounded-lg bg-accent px-3 py-2 text-xs font-semibold text-black disabled:opacity-50"
        >
          {actions.busy === 'note' ? 'Sending…' : 'Add a note for the AI'}
        </button>
      </div>
    </div>
  )
}

function FilmPanel({
  budget,
  actions,
  onRun,
}: {
  budget: Pipeline['budget']
  actions: Actions
  onRun: (body: RunBody) => void
}) {
  const [reason, setReason] = useState('')
  const usedFilm = budget.used.film ?? 0
  const limitFilm = budget.limits.film ?? 1
  const usedCorrection = budget.used.film_correction ?? 0
  const limitCorrection = budget.limits.film_correction ?? 1
  const spent = usedFilm >= limitFilm

  return (
    <div className="mt-3 space-y-3 rounded-lg border border-accent/40 bg-accent/10 p-3">
      <p className="text-xs leading-relaxed text-accent">
        Building the film uses Claude Opus (your Claude plan): about 50 minutes and about 420k
        tokens. Film runs used: {usedFilm} of {limitFilm}; correction runs used: {usedCorrection} of{' '}
        {limitCorrection}.
      </p>
      {!spent ? (
        <button
          onClick={() => onRun({ confirm_opus: true })}
          disabled={actions.disabled}
          className="rounded-lg bg-accent px-3 py-2 text-xs font-semibold text-black disabled:opacity-50"
        >
          {actions.busy === 'run' ? 'Starting…' : 'Build the film'}
        </button>
      ) : (
        <div className="space-y-2">
          <p className="text-xs leading-relaxed text-muted">
            The film run for this video is used up. If another one is needed, say why.
          </p>
          <textarea
            value={reason}
            onChange={(event) => setReason(event.target.value)}
            rows={2}
            placeholder="Why is another run needed?"
            className="w-full min-w-0 rounded-lg border border-line bg-panel-2 px-3 py-2 text-xs outline-none focus:border-accent"
          />
          <button
            onClick={() => {
              onRun({ confirm_opus: true, reason: reason.trim() })
              setReason('')
            }}
            disabled={actions.disabled || reason.trim().length === 0}
            className="rounded-lg bg-accent px-3 py-2 text-xs font-semibold text-black disabled:opacity-50"
          >
            {actions.busy === 'run' ? 'Starting…' : 'Ask for an extra run'}
          </button>
        </div>
      )}
    </div>
  )
}

function MusicPicker({ disabled, onPick }: { disabled: boolean; onPick: (trackId: string) => void }) {
  const [tracks, setTracks] = useState<MusicTrack[] | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [chosen, setChosen] = useState<string | null>(null)

  useEffect(() => {
    let alive = true
    api
      .music()
      .then((rows) => alive && setTracks(rows))
      .catch((cause: Error) => alive && setError(cause.message))
    return () => {
      alive = false
    }
  }, [])

  if (error) return <p className="text-xs text-red-300">Could not list the music: {error}</p>
  if (!tracks) return <p className="text-xs text-muted">Loading the music…</p>
  if (tracks.length === 0) return <p className="text-xs text-muted">The music library is empty.</p>

  return (
    <ul className="space-y-2">
      {tracks.map((track) => (
        <li key={track.id} className="min-w-0 rounded-lg border border-line bg-panel-2 p-3">
          <p className="text-sm font-semibold">{track.title}</p>
          <p className="mt-0.5 text-[11px] leading-relaxed text-muted">{track.mood}</p>
          <p className="text-[11px] text-muted">{track.licence}</p>
          <audio controls preload="none" src={mediaUrl(track.audio)} className="mt-2 w-full max-w-full" />
          <button
            onClick={() => {
              setChosen(track.id)
              onPick(track.id)
            }}
            disabled={disabled}
            className="mt-2 rounded-lg border border-line px-3 py-1.5 text-xs hover:border-accent disabled:opacity-50"
          >
            {chosen === track.id ? 'Picked' : 'Use this track'}
          </button>
        </li>
      ))}
    </ul>
  )
}
