/** One live `/pipeline` subscription per video page: SSE first, polling if it fails. */

import { useCallback, useEffect, useState } from 'react'
import type { Pipeline } from './api'
import { api, Unauthorized } from './api'

const POLL_MS = 5000

export function usePipeline(slug: string, onUnauthorized: () => void) {
  const [pipeline, setPipeline] = useState<Pipeline | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [live, setLive] = useState(true)

  const refresh = useCallback(async () => {
    try {
      setPipeline(await api.pipeline(slug))
      setError(null)
    } catch (cause) {
      if (cause instanceof Unauthorized) return onUnauthorized()
      setError((cause as Error).message)
    }
  }, [slug, onUnauthorized])

  useEffect(() => {
    void refresh()
  }, [refresh])

  useEffect(() => {
    let source: EventSource | null = null
    let timer: number | null = null
    let closed = false

    const startPolling = () => {
      if (closed || timer !== null) return
      setLive(false)
      timer = window.setInterval(() => void refresh(), POLL_MS)
    }

    try {
      source = new EventSource(api.stream(slug))
      source.addEventListener('update', (event) => {
        try {
          setPipeline(JSON.parse((event as MessageEvent<string>).data) as Pipeline)
          setError(null)
        } catch {
          // a half-written frame; the next one will be whole
        }
      })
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
  }, [slug, refresh])

  return { pipeline, error, live, refresh }
}
