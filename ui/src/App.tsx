import { useCallback, useEffect, useState } from 'react'
import type { FormEvent } from 'react'
import Home from './Home'
import VideoPage from './VideoPage'
import Radar from './Radar'
import Styles from './Styles'
import CostsPage from './Costs'
import TasksPage from './Tasks'
import ChannelPage from './Channel'
import { api, Unauthorized } from './api'

type Prefill = { style: string | null; topic: string | null }

type Route =
  | { name: 'home'; prefill: Prefill | null }
  | { name: 'video'; slug: string }
  | { name: 'radar' }
  | { name: 'styles' }
  | { name: 'costs' }
  | { name: 'tasks' }
  | { name: 'channel' }

function readRoute(): Route {
  const raw = window.location.hash.replace(/^#/, '')
  const [path, query = ''] = raw.split('?')
  const params = new URLSearchParams(query)
  const video = path.match(/^\/p\/([^/]+)\/?$/)
  if (video) return { name: 'video', slug: decodeURIComponent(video[1]) }
  if (/^\/radar\/?$/.test(path)) return { name: 'radar' }
  if (/^\/styles\/?$/.test(path)) return { name: 'styles' }
  if (/^\/costs\/?$/.test(path)) return { name: 'costs' }
  if (/^\/tasks\/?$/.test(path)) return { name: 'tasks' }
  if (/^\/channel\/?$/.test(path)) return { name: 'channel' }
  const style = params.get('style')
  const topic = params.get('topic')
  return { name: 'home', prefill: style || topic ? { style, topic } : null }
}

const NAV: { href: string; label: string; names: Route['name'][] }[] = [
  { href: '#/', label: 'Videos', names: ['home', 'video'] },
  { href: '#/channel', label: 'Channel', names: ['channel'] },
  { href: '#/radar', label: 'Niche Radar', names: ['radar'] },
  { href: '#/styles', label: 'Styles', names: ['styles'] },
  { href: '#/costs', label: 'Costs', names: ['costs'] },
  { href: '#/tasks', label: 'Tasks', names: ['tasks'] },
]

export default function App() {
  const [route, setRoute] = useState<Route>(() => readRoute())
  const [hashKey, setHashKey] = useState(() => window.location.hash)
  const [needsLogin, setNeedsLogin] = useState(false)
  const [generation, setGeneration] = useState(0)
  const [runningTasks, setRunningTasks] = useState(0)

  useEffect(() => {
    const onHash = () => {
      setRoute(readRoute())
      setHashKey(window.location.hash)
    }
    window.addEventListener('hashchange', onHash)
    return () => window.removeEventListener('hashchange', onHash)
  }, [])

  const onUnauthorized = useCallback(() => setNeedsLogin(true), [])

  // Small count next to "Tasks": one cheap poll, enough for a badge.
  useEffect(() => {
    if (needsLogin) return
    let alive = true
    const load = async () => {
      try {
        const body = await api.tasks('running', 200)
        if (alive) {
          setRunningTasks(body.tasks.filter((row) => row.status === 'running').length)
        }
      } catch (cause) {
        if (cause instanceof Unauthorized) onUnauthorized()
      }
    }
    void load()
    const timer = window.setInterval(() => void load(), 15000)
    return () => {
      alive = false
      window.clearInterval(timer)
    }
  }, [needsLogin, onUnauthorized, hashKey])

  const makeInNiche = useCallback((style: string | null, topic: string) => {
    const params = new URLSearchParams()
    if (style) params.set('style', style)
    if (topic) params.set('topic', topic)
    window.location.hash = `#/?${params.toString()}`
  }, [])

  const pageKey = `${hashKey}:${generation}`

  return (
    <div className="min-h-screen bg-ink text-white">
      <header className="border-b border-line">
        <div className="mx-auto flex max-w-6xl flex-wrap items-center justify-between gap-x-6 gap-y-2 px-4 py-3 sm:px-6">
          <a href="#/" className="flex items-center gap-2 text-sm font-semibold tracking-wide">
            <span className="inline-block h-2.5 w-2.5 rounded-sm bg-accent" />
            Lever Theory Studio
          </a>
          <nav aria-label="Pages" className="flex flex-wrap items-center gap-1">
            {NAV.map((item) => {
              const current = item.names.includes(route.name)
              return (
                <a
                  key={item.href}
                  href={item.href}
                  aria-current={current ? 'page' : undefined}
                  className={`rounded-lg px-3 py-1.5 text-xs font-medium ${
                    current ? 'bg-panel-2 text-white' : 'text-muted hover:text-white'
                  }`}
                >
                  {item.label}
                  {item.href === '#/tasks' && runningTasks > 0 && (
                    <span
                      aria-label={`${runningTasks} running`}
                      className="ml-1.5 rounded-full bg-accent px-1.5 py-0.5 text-[10px] font-semibold text-black"
                    >
                      {runningTasks}
                    </span>
                  )}
                </a>
              )
            })}
          </nav>
        </div>
      </header>

      {needsLogin ? (
        <Login
          onDone={() => {
            setNeedsLogin(false)
            setGeneration((n) => n + 1)
          }}
        />
      ) : route.name === 'video' ? (
        <VideoPage key={pageKey} slug={route.slug} onUnauthorized={onUnauthorized} />
      ) : route.name === 'channel' ? (
        <ChannelPage key={pageKey} onUnauthorized={onUnauthorized} />
      ) : route.name === 'radar' ? (
        <Radar key={pageKey} onUnauthorized={onUnauthorized} onMake={makeInNiche} />
      ) : route.name === 'styles' ? (
        <Styles key={pageKey} onUnauthorized={onUnauthorized} />
      ) : route.name === 'costs' ? (
        <CostsPage key={pageKey} onUnauthorized={onUnauthorized} />
      ) : route.name === 'tasks' ? (
        <TasksPage key={pageKey} onUnauthorized={onUnauthorized} />
      ) : (
        <Home key={pageKey} prefill={route.prefill} onUnauthorized={onUnauthorized} />
      )}
    </div>
  )
}

function Login({ onDone }: { onDone: () => void }) {
  const [passcode, setPasscode] = useState('')
  const [error, setError] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)

  async function submit(event: FormEvent) {
    event.preventDefault()
    setBusy(true)
    setError(null)
    try {
      await api.login(passcode)
      onDone()
    } catch (cause) {
      setError(cause instanceof Unauthorized ? 'That passcode did not work.' : `Could not sign in: ${(cause as Error).message}`)
    } finally {
      setBusy(false)
    }
  }

  return (
    <main className="mx-auto max-w-sm px-4 py-16">
      <h1 className="text-xl font-semibold">Enter the passcode</h1>
      <p className="mt-2 text-sm text-muted">
        This dashboard is shared on your network, so it asks for the passcode you set when starting it.
      </p>
      <form onSubmit={submit} className="mt-6 space-y-3">
        <input
          type="password"
          value={passcode}
          onChange={(event) => setPasscode(event.target.value)}
          autoFocus
          placeholder="Passcode"
          className="w-full rounded-lg border border-line bg-panel px-3 py-2 text-sm outline-none focus:border-accent"
        />
        <button
          type="submit"
          disabled={busy || !passcode}
          className="w-full rounded-lg bg-accent px-3 py-2 text-sm font-semibold text-black disabled:opacity-50"
        >
          {busy ? 'Checking…' : 'Open studio'}
        </button>
        {error && <p className="text-sm text-red-300">{error}</p>}
      </form>
    </main>
  )
}
