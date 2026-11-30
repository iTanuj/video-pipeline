import { useCallback, useEffect, useMemo, useRef, useState } from 'react'
import type { ReactNode } from 'react'
import type { Detail, Note, RuleReport, ScriptLine, TitleCandidate } from './api'
import { api, Unauthorized, formatSize, formatWhen, mediaUrl, updatedAgo } from './api'
import Learn from './Learn'
import Progress from './Progress'
import { usePipeline } from './usePipeline'

const GATE_ORDER = ['0_scout', '2_concept', '3_script', '5_storyboard', '8_preview']
const GATE_LABEL: Record<string, string> = {
  '0_scout': 'Topic shortlist',
  '2_concept': 'Concept',
  '3_script': 'Script',
  '5_storyboard': 'Storyboard',
  '8_preview': 'Video preview',
}
const APPROVABLE = new Set(['2_concept', '3_script', '5_storyboard'])

const STATUS_LABEL: Record<Detail['status'], string> = {
  done: 'Done',
  'in progress': 'In progress',
  shelved: 'Shelved',
}

export default function VideoPage({ slug, onUnauthorized }: { slug: string; onUnauthorized: () => void }) {
  const [data, setData] = useState<Detail | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [tab, setTab] = useState<string | null>(null)
  const [notice, setNotice] = useState<string | null>(null)
  const [notes, setNotes] = useState<Note[]>([])
  const [requesting, setRequesting] = useState(false)
  const videoRef = useRef<HTMLVideoElement>(null)

  const { pipeline, error: pipelineError, refresh: refreshPipeline } = usePipeline(slug, onUnauthorized)

  const load = useCallback(async () => {
    try {
      setData(await api.detail(slug))
      setError(null)
    } catch (cause) {
      if (cause instanceof Unauthorized) return onUnauthorized()
      setError((cause as Error).message)
    }
  }, [slug, onUnauthorized])

  const loadNotes = useCallback(async () => {
    try {
      setNotes(await api.notes(slug))
    } catch (cause) {
      if (cause instanceof Unauthorized) onUnauthorized()
    }
  }, [slug, onUnauthorized])

  useEffect(() => {
    void load()
    void loadNotes()
  }, [load, loadNotes])

  const approve = useCallback(
    async (gate: string, note: string, file?: string): Promise<boolean> => {
      setNotice(null)
      try {
        await api.approve(slug, gate, { note: note || undefined, file })
        await load()
        await refreshPipeline()
        setNotice(`Approved: ${GATE_LABEL[gate] ?? gate}.`)
        return true
      } catch (cause) {
        if (cause instanceof Unauthorized) {
          onUnauthorized()
          return false
        }
        setNotice(`Could not approve: ${(cause as Error).message}`)
        return false
      }
    },
    [slug, load, refreshPipeline, onUnauthorized],
  )

  const addNote = useCallback(
    async (anchor: string, text: string): Promise<boolean> => {
      setNotice(null)
      try {
        const row = await api.addNote(slug, anchor, text)
        setNotes((rows) => [...rows, row])
        return true
      } catch (cause) {
        if (cause instanceof Unauthorized) {
          onUnauthorized()
          return false
        }
        setNotice(`Could not save the comment: ${(cause as Error).message}`)
        return false
      }
    },
    [slug, onUnauthorized],
  )

  const requestChanges = useCallback(async () => {
    setRequesting(true)
    setNotice(null)
    try {
      await api.run(slug, {})
      setNotice('The writer is revising the script. Watch the Progress tab for the next step.')
    } catch (cause) {
      if (cause instanceof Unauthorized) return onUnauthorized()
      setNotice(`Could not start the revision: ${(cause as Error).message}`)
    } finally {
      setRequesting(false)
      await refreshPipeline()
    }
  }, [slug, onUnauthorized, refreshPipeline])

  if (error) {
    return (
      <main className="mx-auto max-w-3xl px-4 py-8">
        <p className="text-sm text-red-300">Could not load this video's files: {error}</p>
        <button onClick={() => void load()} className="mt-4 rounded-lg border border-line px-3 py-1.5 text-xs hover:border-accent">
          Try again
        </button>
      </main>
    )
  }

  if (!data) {
    return <main className="mx-auto max-w-3xl px-4 py-8 text-sm text-muted">Loading this video…</main>
  }

  const tabs = [
    'Progress',
    'Script',
    ...(data.video ? ['Check'] : []),
    'Learn',
    'Package',
    'Approvals',
    'Usage',
    'Files',
  ]
  const activeTab = tab ?? (data.legacy ? 'Script' : 'Progress')
  const canRequestChanges =
    !data.legacy &&
    pipeline !== null &&
    pipeline.stages.some((row) => row.stage === 'script' && row.status === 'waiting_gate')

  return (
    <main className="mx-auto max-w-3xl px-4 pb-16 pt-6">
      <div className="flex flex-wrap items-center gap-2">
        {data.niche && <Chip>{data.niche}</Chip>}
        {data.format && <Chip>{data.format}</Chip>}
        <Chip accent={data.status === 'done'}>{STATUS_LABEL[data.status]}</Chip>
        <span className="text-xs text-muted">Updated {updatedAgo(data.updated)}</span>
      </div>
      <h1 className="mt-3 text-2xl font-semibold leading-tight">{data.title}</h1>

      {data.video ? (
        <video
          ref={videoRef}
          controls
          preload="metadata"
          src={mediaUrl(data.video)}
          poster={data.thumbnail ? mediaUrl(data.thumbnail) : undefined}
          className={`mt-4 w-full rounded-xl border border-line bg-black ${
            data.format === 'short' ? 'mx-auto aspect-[9/16] max-w-sm' : 'aspect-video'
          }`}
        />
      ) : (
        <p className="mt-4 rounded-xl border border-line bg-panel p-4 text-sm text-muted">
          No video has been rendered for this one yet.
        </p>
      )}

      {notice && <p className="mt-4 rounded-lg border border-line bg-panel px-3 py-2 text-xs text-muted">{notice}</p>}

      <nav className="mt-6 flex gap-1 overflow-x-auto border-b border-line pb-px">
        {tabs.map((name) => (
          <button
            key={name}
            onClick={() => setTab(name)}
            className={`shrink-0 border-b-2 px-3 py-2 text-sm ${
              activeTab === name ? 'border-accent text-white' : 'border-transparent text-muted hover:text-white'
            }`}
          >
            {name}
          </button>
        ))}
      </nav>

      <div className="mt-5">
        {activeTab === 'Progress' && (
          <Progress
            slug={slug}
            detail={data}
            pipeline={pipeline}
            pipelineError={pipelineError}
            refresh={refreshPipeline}
            refreshDetail={load}
            onOpenTab={setTab}
            onUnauthorized={onUnauthorized}
          />
        )}
        {activeTab === 'Script' && (
          <ScriptTab
            detail={data}
            notes={notes}
            onAddNote={addNote}
            canRequestChanges={canRequestChanges}
            onRequestChanges={requestChanges}
            requesting={requesting}
          />
        )}
        {activeTab === 'Check' && data.video && (
          <CheckTab detail={data} notes={notes} onAddNote={addNote} />
        )}
        {activeTab === 'Learn' && (
          <Learn
            slug={slug}
            onSeek={(seconds) => {
              const player = videoRef.current
              if (!player) return
              player.currentTime = seconds
              void player.play().catch(() => undefined)
            }}
            onUnauthorized={onUnauthorized}
          />
        )}
        {activeTab === 'Package' && <PackageTab detail={data} />}
        {activeTab === 'Approvals' && <ApprovalsTab detail={data} onApprove={approve} />}
        {activeTab === 'Usage' && <UsageTab detail={data} />}
        {activeTab === 'Files' && <FilesTab detail={data} />}
      </div>

      <div className="mt-10 border-t border-line pt-5">
        {data.protected ? (
          <p className="text-xs leading-relaxed text-muted">
            {data.protected_reason ?? 'This video is kept on purpose.'}
          </p>
        ) : (
          <DeleteVideo slug={slug} title={data.title} onUnauthorized={onUnauthorized} />
        )}
      </div>
    </main>
  )
}

function DeleteVideo({
  slug,
  title,
  onUnauthorized,
}: {
  slug: string
  title: string
  onUnauthorized: () => void
}) {
  const [asking, setAsking] = useState(false)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<string | null>(null)

  async function remove() {
    setBusy(true)
    setError(null)
    try {
      await api.deleteVideo(slug)
      window.location.hash = '#/'
    } catch (cause) {
      if (cause instanceof Unauthorized) return onUnauthorized()
      setError((cause as Error).message)
      setBusy(false)
    }
  }

  if (!asking) {
    return (
      <button
        onClick={() => setAsking(true)}
        className="rounded-lg border border-red-400/40 px-3 py-1.5 text-xs text-red-300 hover:border-red-400 hover:bg-red-400/10"
      >
        Delete video
      </button>
    )
  }

  return (
    <div className="rounded-xl border border-red-400/40 bg-red-400/10 p-4">
      <p className="text-sm leading-relaxed">
        Delete “{title}”? It moves to Recently deleted, where you can bring it back.
      </p>
      {error && <p className="mt-2 text-xs text-red-300">{error}</p>}
      <div className="mt-3 flex flex-wrap gap-2">
        <button
          onClick={() => void remove()}
          disabled={busy}
          className="rounded-lg bg-red-400 px-3 py-1.5 text-xs font-semibold text-black disabled:opacity-50"
        >
          {busy ? 'Deleting…' : 'Delete'}
        </button>
        <button
          onClick={() => setAsking(false)}
          disabled={busy}
          className="rounded-lg border border-line px-3 py-1.5 text-xs text-muted hover:border-accent hover:text-white disabled:opacity-50"
        >
          Keep
        </button>
      </div>
    </div>
  )
}

function Chip({ children, accent = false }: { children: ReactNode; accent?: boolean }) {
  return (
    <span
      className={`rounded-full border px-2 py-0.5 text-[11px] ${
        accent ? 'border-accent/50 bg-accent/15 text-accent' : 'border-line text-muted'
      }`}
    >
      {children}
    </span>
  )
}

function CopyButton({ text }: { text: string }) {
  const [copied, setCopied] = useState(false)

  async function copy() {
    try {
      if (navigator.clipboard) {
        await navigator.clipboard.writeText(text)
      } else {
        // Plain http on a LAN address has no clipboard API; fall back to a temp textarea.
        const area = document.createElement('textarea')
        area.value = text
        document.body.appendChild(area)
        area.select()
        document.execCommand('copy')
        area.remove()
      }
      setCopied(true)
      window.setTimeout(() => setCopied(false), 1500)
    } catch {
      setCopied(false)
    }
  }

  return (
    <button
      onClick={() => void copy()}
      className="rounded border border-line px-2 py-1 text-[11px] text-muted hover:border-accent hover:text-white"
    >
      {copied ? 'Copied' : 'Copy'}
    </button>
  )
}

function CommentBox({
  placeholder,
  submitLabel,
  onSubmit,
  onSaved,
  onCancel,
}: {
  placeholder: string
  submitLabel: string
  onSubmit: (text: string) => Promise<boolean>
  onSaved?: () => void
  onCancel?: () => void
}) {
  const [text, setText] = useState('')
  const [busy, setBusy] = useState(false)

  async function submit() {
    const trimmed = text.trim()
    if (!trimmed) return
    setBusy(true)
    const ok = await onSubmit(trimmed)
    setBusy(false)
    if (ok) {
      setText('')
      onSaved?.()
    }
  }

  return (
    <div className="mt-2 min-w-0 space-y-2 rounded-lg border border-line bg-panel-2 p-2">
      <textarea
        value={text}
        onChange={(event) => setText(event.target.value)}
        rows={2}
        placeholder={placeholder}
        className="w-full min-w-0 rounded border border-line bg-panel px-2 py-1.5 text-xs outline-none focus:border-accent"
      />
      <div className="flex flex-wrap gap-2">
        <button
          onClick={() => void submit()}
          disabled={busy || text.trim().length === 0}
          className="rounded bg-accent px-2 py-1 text-[11px] font-semibold text-black disabled:opacity-50"
        >
          {busy ? 'Saving…' : submitLabel}
        </button>
        {onCancel && (
          <button
            onClick={onCancel}
            className="rounded border border-line px-2 py-1 text-[11px] text-muted hover:border-accent hover:text-white"
          >
            Cancel
          </button>
        )}
      </div>
    </div>
  )
}

function ScriptTab({
  detail,
  notes,
  onAddNote,
  canRequestChanges,
  onRequestChanges,
  requesting,
}: {
  detail: Detail
  notes: Note[]
  onAddNote: (anchor: string, text: string) => Promise<boolean>
  canRequestChanges: boolean
  onRequestChanges: () => void
  requesting: boolean
}) {
  const [openLine, setOpenLine] = useState<string | null>(null)

  const blocks = useMemo(() => {
    const groups: { block: string; lines: ScriptLine[] }[] = []
    for (const line of detail.script?.lines ?? []) {
      const last = groups[groups.length - 1]
      if (last && last.block === line.block) last.lines.push(line)
      else groups.push({ block: line.block, lines: [line] })
    }
    return groups
  }, [detail.script])

  const byAnchor = useMemo(() => {
    const map = new Map<string, Note[]>()
    for (const note of notes) {
      const rows = map.get(note.anchor) ?? []
      rows.push(note)
      map.set(note.anchor, rows)
    }
    return map
  }, [notes])

  if (!detail.script || blocks.length === 0) {
    return <p className="text-sm text-muted">This production has no script file yet.</p>
  }

  return (
    <div className="space-y-6">
      {canRequestChanges && (
        <div className="rounded-xl border border-accent/40 bg-accent/10 p-3">
          <p className="text-xs leading-relaxed text-accent">
            Your comments go to the AI writer, which revises the script and checks the facts again.
          </p>
          <button
            onClick={onRequestChanges}
            disabled={requesting}
            className="mt-2 rounded-lg bg-accent px-3 py-1.5 text-xs font-semibold text-black disabled:opacity-50"
          >
            {requesting ? 'Asking…' : 'Request changes'}
          </button>
        </div>
      )}

      <p className="text-xs text-muted">
        {detail.script.word_count} words
        {detail.script.target_seconds ? ` · target ${Math.round(detail.script.target_seconds / 60)} min` : ''}
      </p>
      {detail.script.chapters.length > 0 && (
        <ol className="space-y-1 text-xs text-muted">
          {detail.script.chapters.map((chapter, index) => (
            <li key={index}>
              <span className="mr-1 text-white">{chapter.chapter ?? index + 1}.</span>
              {chapter.title ?? ''}
            </li>
          ))}
        </ol>
      )}
      {blocks.map((group) => (
        <section key={`${group.block}-${group.lines[0].id}`}>
          <h3 className="mb-2 font-mono text-[11px] uppercase tracking-wider text-muted">{group.block || 'lines'}</h3>
          <ul className="space-y-3">
            {group.lines.map((line) => {
              const lineNotes = byAnchor.get(line.id) ?? []
              return (
                <li key={line.id}>
                  <div className="flex items-start gap-2">
                    <span className="shrink-0 pt-0.5 font-mono text-[11px] text-muted">{line.id}</span>
                    <span className="min-w-0 flex-1 text-sm leading-relaxed">{line.text}</span>
                    <button
                      onClick={() => setOpenLine(openLine === line.id ? null : line.id)}
                      className="shrink-0 rounded border border-line px-1.5 py-0.5 text-[10px] text-muted hover:border-accent hover:text-white"
                    >
                      {lineNotes.length > 0 ? `Comment (${lineNotes.length})` : 'Comment'}
                    </button>
                  </div>
                  {openLine === line.id && (
                    <div className="ml-6">
                      <CommentBox
                        placeholder={`What should change in ${line.id}?`}
                        submitLabel="Send comment"
                        onSubmit={(text) => onAddNote(line.id, text)}
                        onSaved={() => setOpenLine(null)}
                        onCancel={() => setOpenLine(null)}
                      />
                    </div>
                  )}
                  {lineNotes.length > 0 && (
                    <div className="ml-6 mt-1 space-y-1">
                      {lineNotes.map((note) => (
                        <p
                          key={`${note.at}-${note.text}`}
                          className="rounded border border-line bg-panel-2 px-2 py-1 text-[11px] leading-relaxed text-muted"
                        >
                          <span className="text-white">Your comment:</span> {note.text}
                        </p>
                      ))}
                    </div>
                  )}
                </li>
              )
            })}
          </ul>
        </section>
      ))}
    </div>
  )
}

function clock(seconds: number): string {
  const safe = Number.isFinite(seconds) ? Math.max(0, seconds) : 0
  const minutes = Math.floor(safe / 60)
  const rest = safe - minutes * 60
  return `${minutes}:${rest.toFixed(1).padStart(4, '0')}`
}

function CheckTab({
  detail,
  notes,
  onAddNote,
}: {
  detail: Detail
  notes: Note[]
  onAddNote: (anchor: string, text: string) => Promise<boolean>
}) {
  const player = useRef<HTMLVideoElement | null>(null)
  const [moment, setMoment] = useState<number | null>(null)
  const timed = notes.filter((note) => note.anchor.startsWith('t='))

  if (!detail.video) {
    return <p className="text-sm text-muted">There is no video to check yet.</p>
  }

  return (
    <div className="space-y-4">
      <video
        ref={player}
        controls
        preload="metadata"
        src={mediaUrl(detail.video)}
        poster={detail.thumbnail ? mediaUrl(detail.thumbnail) : undefined}
        className={`w-full rounded-xl border border-line bg-black ${
          detail.format === 'short' ? 'mx-auto aspect-[9/16] max-w-sm' : 'aspect-video'
        }`}
      />
      <div className="flex flex-wrap items-center gap-2">
        <button
          onClick={() => {
            const video = player.current
            if (!video) return
            video.pause()
            setMoment(Math.round(video.currentTime * 10) / 10)
          }}
          className="rounded-lg border border-line bg-panel px-3 py-1.5 text-xs hover:border-accent"
        >
          Comment at this moment
        </button>
        <span className="text-xs text-muted">
          {moment === null ? 'Pause the video where something should change.' : `Paused at ${clock(moment)}`}
        </span>
      </div>

      {moment !== null && (
        <CommentBox
          placeholder="What should change at this moment?"
          submitLabel="Save comment"
          onSubmit={(text) => onAddNote(`t=${moment.toFixed(1)}`, text)}
          onSaved={() => setMoment(null)}
          onCancel={() => setMoment(null)}
        />
      )}

      <section>
        <SectionTitle>Comments on the video</SectionTitle>
        {timed.length === 0 ? (
          <p className="mt-2 text-sm text-muted">No comments yet.</p>
        ) : (
          <ul className="mt-2 space-y-2">
            {[...timed]
              .sort((a, b) => Number(a.anchor.slice(2)) - Number(b.anchor.slice(2)))
              .map((note) => {
                const seconds = Number(note.anchor.slice(2))
                return (
                  <li key={`${note.at}-${note.text}`} className="rounded-lg border border-line bg-panel p-3">
                    <button
                      onClick={() => {
                        const video = player.current
                        if (!video) return
                        video.currentTime = seconds
                        void video.play()
                      }}
                      className="font-mono text-[11px] text-accent hover:underline"
                    >
                      {clock(seconds)}
                    </button>
                    <p className="mt-1 text-xs leading-relaxed">{note.text}</p>
                  </li>
                )
              })}
          </ul>
        )}
      </section>
    </div>
  )
}

function titleOf(candidate: TitleCandidate): string {
  return typeof candidate === 'string' ? candidate : (candidate.title ?? '')
}

const RULE_TONE: Record<string, string> = {
  PASS: 'text-muted',
  WARN: 'text-amber-200',
  FAIL: 'text-red-200',
  SKIP: 'text-muted',
  OVERRIDDEN: 'text-amber-200',
}

/** "Title you will actually post": check a changed title before posting it. */
function TitleCheck({ slug }: { slug: string }) {
  const [subject, setSubject] = useState('')
  const [savedSubject, setSavedSubject] = useState('')
  const [title, setTitle] = useState('')
  const [thumbText, setThumbText] = useState('')
  const [busy, setBusy] = useState(false)
  const [report, setReport] = useState<RuleReport | null>(null)
  const [message, setMessage] = useState<string | null>(null)

  // Videos made before the lane asked for a subject have none saved yet.
  useEffect(() => {
    let alive = true
    api
      .subject(slug)
      .then((body) => {
        if (!alive) return
        const joined = body.subject_terms.join(', ')
        setSubject(joined)
        setSavedSubject(joined)
      })
      .catch(() => undefined)
    return () => {
      alive = false
    }
  }, [slug])

  async function check() {
    setBusy(true)
    setMessage(null)
    try {
      const wanted = subject.trim()
      if (wanted && wanted !== savedSubject) {
        const saved = await api.saveSubject(slug, wanted)
        setSubject(saved.subject_terms.join(', '))
        setSavedSubject(saved.subject_terms.join(', '))
      }
      setReport(await api.checkPackaging(slug, { title, thumb_text: thumbText }))
    } catch (cause) {
      setMessage((cause as Error).message)
    } finally {
      setBusy(false)
    }
  }

  return (
    <section className="rounded-xl border border-line bg-panel p-3">
      <SectionTitle>Title you will actually post</SectionTitle>
      <p className="mt-1 text-xs text-muted">
        If you change the title before posting, check it here first.
      </p>
      <label
        className="mt-3 block text-[11px] font-semibold uppercase tracking-wider text-muted"
        htmlFor="post-subject"
      >
        What is it about? (1-3 words, e.g. lottery, shark)
      </label>
      <input
        id="post-subject"
        value={subject}
        onChange={(event) => setSubject(event.target.value)}
        maxLength={200}
        placeholder="lottery, powerball"
        className="mt-1 w-full min-w-0 rounded-lg border border-line bg-panel-2 px-3 py-2 text-sm outline-none focus:border-accent"
      />
      <label className="mt-3 block text-[11px] font-semibold uppercase tracking-wider text-muted" htmlFor="post-title">
        Title
      </label>
      <input
        id="post-title"
        value={title}
        onChange={(event) => setTitle(event.target.value)}
        maxLength={120}
        placeholder="The title as it will appear on YouTube"
        className="mt-1 w-full min-w-0 rounded-lg border border-line bg-panel-2 px-3 py-2 text-sm outline-none focus:border-accent"
      />
      <label
        className="mt-3 block text-[11px] font-semibold uppercase tracking-wider text-muted"
        htmlFor="post-thumb-text"
      >
        Thumbnail text
      </label>
      <input
        id="post-thumb-text"
        value={thumbText}
        onChange={(event) => setThumbText(event.target.value)}
        maxLength={200}
        placeholder="The words on the thumbnail, if you changed them"
        className="mt-1 w-full min-w-0 rounded-lg border border-line bg-panel-2 px-3 py-2 text-sm outline-none focus:border-accent"
      />
      <button
        onClick={() => void check()}
        disabled={busy}
        className="mt-3 rounded-lg border border-line px-3 py-1.5 text-xs hover:border-accent disabled:opacity-50"
      >
        {busy ? 'Checking…' : 'Check'}
      </button>
      {message && <p className="mt-2 text-xs text-red-300">{message}</p>}
      {report && (
        <div className="mt-3 space-y-1.5">
          <p className="text-xs font-semibold">
            {report.verdict === 'FAIL' ? 'This would be hard to find.' : `Verdict: ${report.verdict}`}
          </p>
          <ul className="space-y-1">
            {report.results.map((row) => (
              <li key={row.rule} className={`text-xs leading-relaxed ${RULE_TONE[row.status] ?? 'text-muted'}`}>
                <span className="font-semibold">{row.rule} {row.status}:</span> {row.message}
              </li>
            ))}
          </ul>
        </div>
      )}
    </section>
  )
}

function PackageTab({ detail }: { detail: Detail }) {
  const pkg = detail.package
  if (!pkg) return <p className="text-sm text-muted">This production has no package folder yet.</p>

  return (
    <div className="space-y-6">
      <TitleCheck slug={detail.slug} />

      {detail.video && (
        <div className="flex flex-wrap gap-2">
          <a
            href={mediaUrl(detail.video)}
            download
            className="rounded-lg border border-line bg-panel px-3 py-1.5 text-xs hover:border-accent"
          >
            Download the video
          </a>
          {pkg.captions && (
            <a
              href={mediaUrl(pkg.captions)}
              download
              className="rounded-lg border border-line bg-panel px-3 py-1.5 text-xs hover:border-accent"
            >
              Download captions (.srt)
            </a>
          )}
        </div>
      )}

      <section>
        <SectionTitle>Title options</SectionTitle>
        {pkg.titles.length === 0 && <p className="text-sm text-muted">No title candidates were made.</p>}
        <ul className="space-y-2">
          {pkg.titles.map((candidate, index) => {
            const title = titleOf(candidate)
            return (
              <li key={index} className="flex items-center justify-between gap-3 rounded-lg border border-line bg-panel px-3 py-2">
                <span className="text-sm">{title}</span>
                <CopyButton text={title} />
              </li>
            )
          })}
        </ul>
      </section>

      <section>
        <div className="mb-2 flex items-center justify-between">
          <SectionTitle>Description</SectionTitle>
          <CopyButton text={pkg.description} />
        </div>
        <pre className="whitespace-pre-wrap break-words rounded-lg border border-line bg-panel p-3 text-sm leading-relaxed">
          {pkg.description || 'No description yet.'}
        </pre>
      </section>

      <section>
        <div className="mb-2 flex items-center justify-between">
          <SectionTitle>Tags</SectionTitle>
          <CopyButton text={pkg.tags} />
        </div>
        <pre className="whitespace-pre-wrap break-words rounded-lg border border-line bg-panel p-3 text-sm">{pkg.tags || 'No tags yet.'}</pre>
      </section>

      <section>
        <SectionTitle>Thumbnails</SectionTitle>
        {pkg.thumbnails.length === 0 ? (
          <p className="text-sm text-muted">No thumbnails yet.</p>
        ) : (
          <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
            {pkg.thumbnails.map((thumb) => (
              <a
                key={thumb}
                href={mediaUrl(thumb)}
                target="_blank"
                rel="noreferrer"
                className="block min-w-0 overflow-hidden rounded-lg border border-line"
              >
                <img src={mediaUrl(thumb)} alt="" loading="lazy" className="w-full max-w-full bg-panel" />
              </a>
            ))}
          </div>
        )}
      </section>
    </div>
  )
}

function SectionTitle({ children }: { children: ReactNode }) {
  return <h2 className="text-xs font-semibold uppercase tracking-wider text-muted">{children}</h2>
}

function ApprovalsTab({ detail, onApprove }: { detail: Detail; onApprove: (gate: string, note: string, file?: string) => Promise<boolean> }) {
  const gates = GATE_ORDER.filter((gate) => gate in detail.gates || APPROVABLE.has(gate) || gate === '8_preview')

  return (
    <div className="space-y-5">
      {detail.gate_issues.length > 0 && (
        <div className="space-y-2">
          {detail.gate_issues.map((issue, index) => (
            <p
              key={`${issue.gate}-${index}`}
              className="rounded-lg border border-accent/40 bg-accent/10 px-3 py-2 text-xs leading-relaxed text-accent"
            >
              {issue.message}
            </p>
          ))}
        </div>
      )}

      <div className="space-y-3">
        {gates.map((gate) => (
          <GateCard
            key={gate}
            gate={gate}
            label={GATE_LABEL[gate] ?? gate}
            row={detail.gates[gate] ?? null}
            videos={detail.videos}
            canApprove={APPROVABLE.has(gate) || gate === '8_preview'}
            onApprove={onApprove}
          />
        ))}
      </div>
    </div>
  )
}

function GateCard({
  gate,
  label,
  row,
  videos,
  canApprove,
  onApprove,
}: {
  gate: string
  label: string
  row: Detail['gates'][string] | null
  videos: Detail['videos']
  canApprove: boolean
  onApprove: (gate: string, note: string, file?: string) => Promise<boolean>
}) {
  const [note, setNote] = useState('')
  const [file, setFile] = useState(videos[0]?.path ?? '')
  const [busy, setBusy] = useState(false)

  async function submit() {
    setBusy(true)
    const ok = await onApprove(gate, note, gate === '8_preview' ? file : undefined)
    if (ok) setNote('')
    setBusy(false)
  }

  return (
    <div className="rounded-xl border border-line bg-panel p-4">
      <div className="flex flex-wrap items-baseline justify-between gap-2">
        <p className="text-sm font-semibold">
          {label} <span className="ml-1 font-mono text-[11px] text-muted">{gate}</span>
        </p>
        <p className="text-xs text-muted">
          {row ? `Approved by ${row.decided_by} · ${formatWhen(row.at)}` : 'Not approved yet'}
        </p>
      </div>
      {row?.note && <p className="mt-2 text-xs leading-relaxed text-muted">{row.note}</p>}

      {canApprove && (
        <div className="mt-3 space-y-2">
          {gate === '8_preview' && (
            <>
              {videos.length === 0 ? (
                <p className="text-xs text-muted">There are no videos to approve yet.</p>
              ) : (
                <select
                  value={file}
                  onChange={(event) => setFile(event.target.value)}
                  className="w-full rounded-lg border border-line bg-panel-2 px-3 py-2 text-xs outline-none focus:border-accent"
                >
                  {videos.map((video) => (
                    <option key={video.path} value={video.path}>
                      {video.path.split('/').pop()} · {formatSize(video.size)}
                    </option>
                  ))}
                </select>
              )}
            </>
          )}
          <div className="flex flex-col gap-2 sm:flex-row">
            <input
              value={note}
              onChange={(event) => setNote(event.target.value)}
              placeholder="Optional note"
              className="min-w-0 flex-1 rounded-lg border border-line bg-panel-2 px-3 py-2 text-xs outline-none focus:border-accent"
            />
            <button
              onClick={() => void submit()}
              disabled={busy || (gate === '8_preview' && !file)}
              className="rounded-lg bg-accent px-3 py-2 text-xs font-semibold text-black disabled:opacity-50"
            >
              {busy ? 'Approving…' : 'Approve'}
            </button>
          </div>
        </div>
      )}
    </div>
  )
}

function UsageTab({ detail }: { detail: Detail }) {
  const tiers = Object.entries(detail.usage.by_tier).sort(([a], [b]) => a.localeCompare(b))
  return (
    <div className="space-y-6">
      <p className="text-sm text-muted">{detail.usage.calls} model calls recorded for this video.</p>
      <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
        {tiers.map(([tier, count]) => (
          <div key={tier} className="rounded-xl border border-line bg-panel p-3">
            <p className="text-[11px] uppercase tracking-wider text-muted">Tier {tier}</p>
            <p className="mt-1 text-xl font-semibold">{count}</p>
          </div>
        ))}
      </div>

      <section>
        <SectionTitle>Opus runs</SectionTitle>
        {detail.usage.opus_runs.length === 0 ? (
          <p className="mt-2 text-sm text-muted">No Opus runs were recorded.</p>
        ) : (
          <ul className="mt-2 space-y-2">
            {detail.usage.opus_runs.map((run, index) => (
              <li key={index} className="rounded-lg border border-line bg-panel px-3 py-2 text-xs">
                <p className="text-white">{String(run.job ?? run.purpose ?? 'Opus run')}</p>
                <p className="mt-1 text-muted">
                  {run.at ? formatWhen(String(run.at)) : 'unknown time'}
                  {run.wall_s !== undefined && ` · ${Math.round(Number(run.wall_s) / 60)} min`}
                  {run.tokens !== undefined && ` · ${String(run.tokens)} tokens`}
                </p>
              </li>
            ))}
          </ul>
        )}
      </section>
    </div>
  )
}

function FilesTab({ detail }: { detail: Detail }) {
  return (
    <ul className="space-y-1 font-mono text-xs text-muted">
      {detail.files.map((name) => (
        <li key={name} className="rounded border border-line bg-panel px-3 py-1.5">
          {name}
        </li>
      ))}
    </ul>
  )
}
