/** Typed shapes returned by the dashboard API, plus a tiny fetch wrapper. */

export class Unauthorized extends Error {}

export type Stage = { key: string; label: string; done: boolean }
export type Status = 'done' | 'in progress' | 'shelved'

export type Production = {
  slug: string
  title: string
  niche: string | null
  format: 'long' | 'short' | null
  status: Status
  stages: Stage[]
  video: string | null
  thumbnail: string | null
  updated: string
  size_bytes: number
  /** Set in config/protected_productions.yaml: the app may not delete it. */
  protected: boolean
  protected_reason: string | null
  legacy: boolean
}

export type TrashItem = {
  id: string
  slug: string
  title: string
  deleted_at: string
  size_bytes: number
}

export type GateRow = {
  gate: string
  file: string
  sha256: string
  decided_by: string
  at: string
  note: string
}

export type GateIssue = {
  kind: string
  gate: string
  file: string
  message: string
}

export type ScriptLine = { id: string; text: string; block: string }
export type Chapter = { chapter?: string; title?: string; point?: string }

export type TitleCandidate = { title?: string } | string

export type Package = {
  post_me: string
  description: string
  tags: string
  titles: TitleCandidate[]
  thumbnails: string[]
  captions: string | null
}

export type VideoFile = { path: string; size: number; mtime: string }

export type Usage = {
  calls: number
  by_tier: Record<string, number>
  opus_runs: Record<string, unknown>[]
}

export type Detail = Production & {
  gates: Record<string, GateRow>
  gate_issues: GateIssue[]
  script: {
    title: string | null
    target_seconds: number | null
    word_count: number
    chapters: Chapter[]
    lines: ScriptLine[]
  } | null
  package: Package | null
  videos: VideoFile[]
  usage: Usage
  files: string[]
}

export type PipelineStatus =
  'done' | 'pending' | 'running' | 'needs_you' | 'waiting_gate' | 'failed'

export type PipelineStage = {
  stage: string
  kind: string
  status: PipelineStatus
  detail: string
}

export type PipelineEvent = {
  at: string
  stage: string
  event: string
  attempt: number | string | null
  model: string | null
  detail: string
}

export type Pipeline = {
  legacy: boolean
  running: boolean
  stages: PipelineStage[]
  budget: { used: Record<string, number>; limits: Record<string, number> }
  events: PipelineEvent[]
}

export type Note = { at: string; anchor: string; text: string; by: string }

export type StyleInfo = {
  style: string
  approved_by: string
  at: string
  style_sha256: string
  styleframe_sha256: string
  note: string
  brand: boolean
  styleframe: string | null
  demo: string | null
  summary: string
  summary_plain: string
  approved_unchanged: boolean | null
  niches: string[]
  has_style: boolean
  /** True when the style has a Shorts kit (`kit/render.sh`). */
  short_ready: boolean
}

export type Breakout = {
  id: string
  title: string
  channel: string
  subs: number
  views: number
  multiple: number
  age_days: number | null
}

export type NicheTrend = {
  breakout_rate_delta: number
  demand_delta_pct: number | null
  newcomers_delta: number
}

export type Niche = {
  id: string
  name: string
  lifecycle: string
  confidence: string
  breakout_rate: number
  breakout_denominator: number
  newcomers: number
  big_channels: number
  demand: number | null
  demand_n?: number
  /** Share of recent views held by channels at 100k+ subs. Absent in older scans. */
  big_view_share?: number | null
  /** Share of the 50 most-watched recent videos from channels under 10k subs. */
  small_win_share?: number | null
  videos: number
  channels: number
  profiled_channels: number
  top_channel_share: number
  breakouts: Breakout[]
  subtopics: string[]
  risk: string | null
  style_fit: string | null
  report_score: number | null
  trend: NicheTrend | null
  history: string
  sample: { incumbents: number; candidates: number }
}

export type RadarSnapshot = { date: string; window: string; niches: Niche[] }
export type RadarIndex = { dates: string[]; snapshot: RadarSnapshot | null }
export type RadarStatus = { running: boolean; log_tail: string[] }

export type ModelCosts = {
  calls: number
  failures: number
  tokens_in: number
  tokens_out: number
}
export type OpusRun = {
  job: string
  production: string
  wall_s: number | null
  tokens: number | null
  reason: string
}

export type Costs = {
  days: number
  window_start: string
  total_calls: number
  calls_by_tier: Record<string, number>
  tier1_share: number
  opus_runs: OpusRun[]
  by_model: Record<string, ModelCosts>
  by_production: Record<string, { calls: number; tier3: number }>
}

export type RetentionPoint = { t: number; retention: number }

export type RetentionLine = {
  id: string
  title: string
  text: string
  start: number
  end: number
  start_pct: number | null
  end_pct: number | null
  drop_pct: number | null
  drop_per_s: number | null
}

export type RetentionChapter = Omit<RetentionLine, 'id'> & { chapter: string }

export type RetentionDrop = {
  line: string
  text: string
  start: number
  end: number
  drop_pct: number
  drop_per_s: number
}

export type Retention = {
  slug: string
  uploaded_at: string
  file: string
  duration: number
  hook_hold: number | null
  points: RetentionPoint[]
  lines: RetentionLine[]
  chapters: RetentionChapter[]
  drops: RetentionDrop[]
  proposals: string[]
}

export type ConnectInfo = { lan: boolean; phone_url: string | null }

export type MusicTrack = {
  id: string
  title: string
  artist: string
  licence: string
  mood: string
  duration_seconds: number | null
  audio: string
  credit_line: string
}

/** One recorded failure: what went wrong, a stable code, and how to fix it. */
export type TaskFailure = {
  reason: string
  code: string
  detail: string
  fix: string
}

/** One recorded step of a task (a phase, one shell command, one conductor stage). */
export type TaskStep = {
  name: string
  status: string
  started?: string | null
  ended?: string | null
  detail?: string | null
  failure?: TaskFailure | null
}

/** One row of the task registry, or one video build derived from its production. */
export type TaskRow = {
  id: string
  kind: string
  title: string
  status: string
  started?: string | null
  ended?: string | null
  log?: string | null
  meta: Record<string, unknown>
  steps: TaskStep[]
  failure?: TaskFailure | null
}

export type RunBody = {
  confirm_opus?: boolean
  reason?: string | null
  until?: string | null
}

/** One Short from the channel numbers, with the median comparison already decided. */
export type ChannelShort = {
  id: string
  title: string
  views: number
  beats_median: boolean
}

export type ChannelShorts = {
  median: number | null
  file_age_days: number | null
  stale: boolean
  shorts: ChannelShort[]
}

/** One upload from the last channel snapshot. */
export type ChannelVideo = {
  id: string
  tab: string
  title: string
  upload_date: string | null
  duration: number | null
  view_count: number | null
  like_count: number | null
  comment_count: number | null
  thumbnail: string | null
  webpage_url: string
  days_since_upload: number | null
  views_per_day: number | null
  /** True only for a Short above the channel's median Short views. */
  beats_median: boolean
}

export type ChannelPoint = { at: string | null; views: number }

/** One ratio/watch-ratio pair from a cached retention curve (both 0-1). */
export type AnalyticsCurvePoint = { ratio: number; watch_ratio: number }

export type AnalyticsRetention = {
  at: string | null
  empty: boolean
  points: number
  curve: AnalyticsCurvePoint[]
}

/** One video's row from the last analytics refresh. A metric Google did not return is absent. */
export type AnalyticsRow = {
  video_id: string
  views?: number
  estimatedMinutesWatched?: number
  averageViewDuration?: number
  averageViewPercentage?: number
  subscribersGained?: number
  subscribersLost?: number
  likes?: number
  comments?: number
}

export type AnalyticsTraffic = {
  source: string
  views: number
  minutes: number
}

/** `GET /api/channel/analytics`: status booleans, the numbers and the curves. Never a token. */
export type ChannelAnalytics = {
  connected: boolean
  client_secret_present: boolean
  scopes: string[]
  token_age: number | null
  latest_at: string | null
  data_through: string | null
  next_refresh_in: number
  videos: number
  traffic_sources: number
  unavailable: string[]
  metrics: string[]
  rows: AnalyticsRow[]
  traffic: AnalyticsTraffic[]
  retention: Record<string, AnalyticsRetention>
  connect_running: boolean
  refresh_running: boolean
}

/** `GET /api/channel`: the last snapshot plus everything the Channel tab shows. */
export type ChannelReport = {
  snapshot: string | null
  at: string | null
  age_seconds: number | null
  next_refresh_in: number
  quota_used_today: number
  videos: number
  video_changes: Record<string, number>
  subscriber_change: number | null
  view_change: number | null
  upload_change: number | null
  channel: {
    id: string
    title: string
    subscribers: number | null
    views: number | null
    video_count: number | null
  }
  short_median: number | null
  previous_short_median: number | null
  history: Record<string, ChannelPoint[]>
  rows: ChannelVideo[]
  key_present: boolean
}

export type RuleRow = { rule: string; status: string; message: string }
export type RuleReport = { verdict: string; results: RuleRow[] }
export type SubjectTerms = { subject_terms: string[] }

export type MakeBody = {
  topic: string
  style: string
  subject?: string
  from_short?: string
  override?: string
}

async function request<T>(url: string, init?: RequestInit): Promise<T> {
  const response = await fetch(url, init)
  if (response.status === 401) throw new Unauthorized('Passcode required.')
  if (!response.ok) {
    let message = response.statusText
    try {
      const body = (await response.json()) as { detail?: string }
      if (body.detail) message = body.detail
    } catch {
      // not JSON; keep the status text
    }
    throw new Error(message)
  }
  return (await response.json()) as T
}

export const api = {
  list: () => request<Production[]>('/api/productions'),
  detail: (slug: string) => request<Detail>(`/api/productions/${encodeURIComponent(slug)}`),
  pipeline: (slug: string) =>
    request<Pipeline>(`/api/productions/${encodeURIComponent(slug)}/pipeline`),
  run: (slug: string, body: RunBody) =>
    request<{ started: boolean; pid: number }>(
      `/api/productions/${encodeURIComponent(slug)}/run`,
      post(body),
    ),
  make: (body: MakeBody) =>
    request<{
      started: boolean
      pid: number
      slug: string
      warnings?: string[]
    }>('/api/make', post(body)),
  channelShorts: () => request<ChannelShorts>('/api/channel/shorts'),
  channelStats: () => request<{ started: boolean; pid: number }>('/api/channel/stats', post({})),
  channel: () => request<ChannelReport>('/api/channel'),
  channelRefresh: () =>
    request<{ started: boolean; pid: number }>('/api/channel/refresh', post({})),
  channelAnalytics: () => request<ChannelAnalytics>('/api/channel/analytics'),
  analyticsConnect: () =>
    request<{ started: boolean; pid: number }>('/api/channel/analytics/connect', post({})),
  analyticsRefresh: () =>
    request<{ started: boolean; pid: number }>('/api/channel/analytics/refresh', post({})),
  analyticsDisconnect: () =>
    request<{ connected: boolean; was_connected: boolean }>(
      '/api/channel/analytics/disconnect',
      post({}),
    ),
  retentionFromApi: (slug: string, videoId: string) =>
    request<Retention>(
      `/api/productions/${encodeURIComponent(slug)}/learn/from-api`,
      post({ video_id: videoId }),
    ),
  checkPackaging: (slug: string, body: { title: string; thumb_text: string }) =>
    request<RuleReport>(`/api/productions/${encodeURIComponent(slug)}/check-packaging`, post(body)),
  subject: (slug: string) =>
    request<SubjectTerms>(`/api/productions/${encodeURIComponent(slug)}/subject`),
  saveSubject: (slug: string, subject: string) =>
    request<SubjectTerms>(`/api/productions/${encodeURIComponent(slug)}/subject`, {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ subject }),
    }),
  approveStage: (slug: string, stage: string, note: string) =>
    request<{ gate: string; hash_bound: boolean }>(
      `/api/productions/${encodeURIComponent(slug)}/stages/${encodeURIComponent(stage)}/approve`,
      post({ note }),
    ),
  notes: (slug: string) => request<Note[]>(`/api/productions/${encodeURIComponent(slug)}/notes`),
  addNote: (slug: string, anchor: string, text: string) =>
    request<Note>(`/api/productions/${encodeURIComponent(slug)}/notes`, post({ anchor, text })),
  log: (slug: string, lines = 80) =>
    request<{ lines: string[] }>(`/api/productions/${encodeURIComponent(slug)}/log?lines=${lines}`),
  styles: () => request<StyleInfo[]>('/api/styles'),
  radar: () => request<RadarIndex>('/api/radar'),
  radarDay: (day: string) => request<RadarSnapshot>(`/api/radar/${encodeURIComponent(day)}`),
  radarStatus: () => request<RadarStatus>('/api/radar/status'),
  radarScan: () => request<{ started: boolean; pid: number }>('/api/radar/scan', post({})),
  costs: (days: number) => request<Costs>(`/api/costs?days=${days}`),
  tasks: (status: 'all' | 'running' | 'failed' = 'all', limit = 100) =>
    request<{ tasks: TaskRow[] }>(`/api/tasks?status=${status}&limit=${limit}`),
  task: (id: string) => request<TaskRow>(`/api/tasks/${encodeURIComponent(id)}`),
  tasksStream: () => '/api/tasks/stream',
  connectInfo: () => request<ConnectInfo>('/api/connect-info'),
  retention: (slug: string) =>
    request<Retention | null>(`/api/productions/${encodeURIComponent(slug)}/retention`),
  uploadRetention: (slug: string, file: File) => {
    const body = new FormData()
    body.append('file', file)
    return request<Retention>(`/api/productions/${encodeURIComponent(slug)}/retention`, {
      method: 'POST',
      body,
    })
  },
  addLesson: (slug: string, text: string) =>
    request<{
      ok: boolean
      row: { at: string; slug: string; text: string; by: string }
    }>(`/api/productions/${encodeURIComponent(slug)}/lessons`, post({ text })),
  music: () => request<MusicTrack[]>('/api/music'),
  pickMusic: (slug: string, trackId: string) =>
    request<{ ok: boolean; approved: boolean }>(
      `/api/productions/${encodeURIComponent(slug)}/music`,
      post({ track_id: trackId }),
    ),
  stream: (slug: string) => `/api/stream/${encodeURIComponent(slug)}`,
  approve: (slug: string, gate: string, body: { file?: string; note?: string }) =>
    request<GateRow>(`/api/productions/${encodeURIComponent(slug)}/gates/${gate}`, post(body)),
  deleteVideo: (slug: string) =>
    request<TrashItem>(`/api/productions/${encodeURIComponent(slug)}`, {
      method: 'DELETE',
    }),
  trash: () => request<TrashItem[]>('/api/trash'),
  restoreVideo: (id: string) =>
    request<{ id: string; slug: string; restored: boolean }>(
      `/api/trash/${encodeURIComponent(id)}/restore`,
      post({}),
    ),
  purgeVideo: (id: string, confirm: string) =>
    request<{ id: string; slug: string; removed: boolean }>(
      `/api/trash/${encodeURIComponent(id)}`,
      {
        method: 'DELETE',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ confirm }),
      },
    ),
  login: (passcode: string) => request<{ ok: boolean }>('/api/login', post({ passcode })),
}

function post(body: unknown): RequestInit {
  return {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  }
}

/** `/media/<path>` with each segment encoded, so spaces and `#` survive. */
export function mediaUrl(rel: string): string {
  return '/media/' + rel.split('/').map(encodeURIComponent).join('/')
}

export function updatedAgo(iso: string): string {
  const then = new Date(iso).getTime()
  if (Number.isNaN(then)) return 'unknown'
  const seconds = Math.max(0, Math.round((Date.now() - then) / 1000))
  if (seconds < 90) return 'just now'
  const minutes = Math.round(seconds / 60)
  if (minutes < 90) return `${minutes} min ago`
  const hours = Math.round(minutes / 60)
  if (hours < 36) return `${hours} h ago`
  return `${Math.round(hours / 24)} d ago`
}

export function formatWhen(iso: string): string {
  const date = new Date(iso)
  return Number.isNaN(date.getTime()) ? iso : date.toLocaleString()
}

export function formatSize(bytes: number): string {
  if (bytes < 1024 * 1024) return `${Math.max(1, Math.round(bytes / 1024))} KB`
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`
}

/** A big count in plain words: 4829512 -> "4.8M", 12600 -> "13k". */
export function formatCount(value: number | null | undefined): string {
  if (value === null || value === undefined || !Number.isFinite(value)) return '—'
  if (value >= 1_000_000) return `${(value / 1_000_000).toFixed(value >= 10_000_000 ? 0 : 1)}M`
  if (value >= 1_000) return `${Math.round(value / 1_000)}k`
  return `${Math.round(value)}`
}

/** An exact count with thousands separators: 4157 -> "4,157". */
export function formatExact(value: number | null | undefined): string {
  if (value === null || value === undefined || !Number.isFinite(value)) return '—'
  return Math.round(value).toLocaleString('en-US')
}

/** A number with at most one decimal and thousands separators: 310.5 -> "310.5". */
export function formatDecimal(value: number | null | undefined): string {
  if (value === null || value === undefined || !Number.isFinite(value)) return '—'
  return value.toLocaleString('en-US', { maximumFractionDigits: 1 })
}

/** Seconds as a clock reading: 42 -> "0:42", 3725 -> "1:02:05". */
export function formatClock(seconds: number | null | undefined): string {
  if (seconds === null || seconds === undefined || !Number.isFinite(seconds)) return '—'
  const whole = Math.max(0, Math.round(seconds))
  const hours = Math.floor(whole / 3600)
  const minutes = Math.floor((whole % 3600) / 60)
  const rest = String(whole % 60).padStart(2, '0')
  if (hours > 0) return `${hours}:${String(minutes).padStart(2, '0')}:${rest}`
  return `${minutes}:${rest}`
}

/** A date as a person reads it: "2026-11-28" -> "28 November 2026". */
export function formatDay(iso: string): string {
  const date = new Date(`${iso}T12:00:00`)
  if (Number.isNaN(date.getTime())) return iso
  return date.toLocaleDateString(undefined, {
    day: 'numeric',
    month: 'long',
    year: 'numeric',
  })
}

/** A slug as words: "money-psychology" -> "Money psychology". */
export function plainWords(slug: string): string {
  const words = slug.replace(/[-_]+/g, ' ').trim()
  return words ? words.charAt(0).toUpperCase() + words.slice(1) : slug
}
