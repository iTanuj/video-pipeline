/** The niche map: breakout rate against the share of views big channels take, one dot per niche. */

import { useEffect, useMemo, useState } from 'react'
import type { Niche } from './api'
import { formatCount } from './api'
import type { NicheGroup } from './labels'
import { nicheGroup } from './labels'

const WIDTH = 760
const HEIGHT = 420
const PAD = { left: 54, right: 22, top: 26, bottom: 46 }

type Group = NicheGroup

const COLOURS: Record<'light' | 'dark', Record<Group, string>> = {
  light: { Emerging: '#2a78d6', Rising: '#eb6834', Other: '#9aa0aa' },
  dark: { Emerging: '#3987e5', Rising: '#d95926', Other: '#5b6270' },
}

const GROUP_ORDER: Group[] = ['Emerging', 'Rising', 'Other']

function usePalette(): Record<Group, string> {
  const [dark, setDark] = useState(() =>
    typeof window.matchMedia === 'function'
      ? window.matchMedia('(prefers-color-scheme: dark)').matches
      : true,
  )
  useEffect(() => {
    if (typeof window.matchMedia !== 'function') return
    const query = window.matchMedia('(prefers-color-scheme: dark)')
    const update = (event: MediaQueryListEvent) => setDark(event.matches)
    query.addEventListener('change', update)
    return () => query.removeEventListener('change', update)
  }, [])
  return dark ? COLOURS.dark : COLOURS.light
}

type Point = {
  niche: Niche
  group: Group
  cx: number
  cy: number
  label: { x: number; y: number; width: number } | null
}

function niceMax(value: number): number {
  if (value <= 0) return 1
  const steps = [1, 2, 5, 10, 20, 25, 50, 100, 200, 500, 1000]
  const scaled = value * 1.15
  return steps.find((step) => step >= scaled) ?? Math.ceil(scaled)
}

/** Big-channel view share as a 0-100 number; an older scan without it sits at 0. */
function sharePercent(niche: Niche): number {
  const share = niche.big_view_share
  if (share == null) return 0
  return Math.max(0, Math.min(1, share)) * 100
}

function shareText(share: number | null | undefined): string {
  return share == null ? 'older scan' : `${Math.round(share * 100)}%`
}

function labelBoxCollides(
  box: { x: number; y: number; width: number },
  taken: { x: number; y: number; width: number }[],
): boolean {
  return taken.some(
    (other) =>
      box.x < other.x + other.width &&
      other.x < box.x + box.width &&
      box.y - 9 < other.y + 4 &&
      other.y - 9 < box.y + 4,
  )
}

function layout(niches: Niche[]): { points: Point[]; xMax: number; yMax: number } {
  // The x axis is a fixed 0-100% share, so a niche's place means the same thing in
  // every weekly map. A count axis grew with the sample and moved every dot at once.
  const xMax = 100
  const yMax = niceMax(Math.max(1, ...niches.map((niche) => niche.breakout_rate * 100)))
  const plotW = WIDTH - PAD.left - PAD.right
  const plotH = HEIGHT - PAD.top - PAD.bottom
  const x = (value: number) => PAD.left + (Math.min(value, xMax) / xMax) * plotW
  const y = (value: number) => PAD.top + plotH - (Math.min(value, yMax) / yMax) * plotH

  const taken: { x: number; y: number; width: number }[] = []
  const placed = [...niches].sort((a, b) => sharePercent(a) - sharePercent(b))
  const points: Point[] = placed.map((niche) => {
    const cx = x(sharePercent(niche))
    const cy = y(niche.breakout_rate * 100)
    const width = Math.max(28, niche.name.length * 5.7 + 4)
    let label: Point['label'] = null
    for (const dy of [0, -13, 13, -26, 26, -39, 39]) {
      const right = cx + 10 + width <= WIDTH - PAD.right
      const box = { x: right ? cx + 10 : cx - 10 - width, y: Math.max(14, cy + dy), width }
      if (!labelBoxCollides(box, taken)) {
        label = box
        taken.push(box)
        break
      }
    }
    return { niche, group: nicheGroup(niche.lifecycle), cx, cy, label }
  })
  return { points, xMax, yMax }
}

export default function RadarMap({ niches }: { niches: Niche[] }) {
  const palette = usePalette()
  const [active, setActive] = useState<string | null>(null)
  const [asTable, setAsTable] = useState(false)
  const { points, xMax, yMax } = useMemo(() => layout(niches), [niches])
  const current = points.find((point) => point.niche.id === active) ?? null
  const older = niches.some((niche) => niche.big_view_share == null)

  if (niches.length === 0) return null

  const plotW = WIDTH - PAD.left - PAD.right
  const plotH = HEIGHT - PAD.top - PAD.bottom
  const yTicks = [0, 0.25, 0.5, 0.75, 1].map((part) => ({
    value: yMax * part,
    y: PAD.top + plotH - part * plotH,
  }))
  const xTicks = [0, 0.5, 1].map((part) => ({
    value: Math.round(xMax * part),
    x: PAD.left + part * plotW,
  }))

  return (
    <section className="mt-8 rounded-xl border border-line bg-panel p-4 sm:p-5">
      <div className="flex flex-wrap items-baseline justify-between gap-2">
        <div>
          <h2 className="text-lg font-semibold">The map</h2>
          <p className="mt-1 text-sm text-muted">
            Each dot is a niche. Dots high and to the left are the best places to start.
          </p>
        </div>
        <button
          onClick={() => setAsTable((value) => !value)}
          className="rounded-lg border border-line px-3 py-1.5 text-xs hover:border-accent"
          aria-pressed={asTable}
        >
          {asTable ? 'Show as chart' : 'Show as table'}
        </button>
      </div>

      {asTable ? (
        <div className="mt-4 overflow-x-auto">
          <table className="w-full min-w-[560px] text-left text-sm">
            <thead className="text-[11px] uppercase tracking-wide text-muted">
              <tr>
                <th className="py-2 pr-3 font-medium">Niche</th>
                <th className="py-2 pr-3 font-medium">Stage</th>
                <th className="py-2 pr-3 font-medium">Breakout rate</th>
                <th className="py-2 pr-3 font-medium">Big-channel view share</th>
                <th className="py-2 pr-3 font-medium">Small-channel wins</th>
                <th className="py-2 pr-3 font-medium">New channels</th>
                <th className="py-2 font-medium">Demand</th>
              </tr>
            </thead>
            <tbody>
              {[...niches]
                .sort((a, b) => b.breakout_rate - a.breakout_rate)
                .map((niche) => (
                  <tr key={niche.id} className="border-t border-line">
                    <td className="py-2 pr-3">{niche.name}</td>
                    <td className="py-2 pr-3 text-muted">{niche.lifecycle}</td>
                    <td className="py-2 pr-3">{Math.round(niche.breakout_rate * 100)}%</td>
                    <td className="py-2 pr-3">{shareText(niche.big_view_share)}</td>
                    <td className="py-2 pr-3">{shareText(niche.small_win_share)}</td>
                    <td className="py-2 pr-3">{niche.newcomers}</td>
                    <td className="py-2">{formatCount(niche.demand)}</td>
                  </tr>
                ))}
            </tbody>
          </table>
        </div>
      ) : (
        <>
          <div className="relative mt-3 w-full">
            <svg
              viewBox={`0 0 ${WIDTH} ${HEIGHT}`}
              role="img"
              aria-label="Breakout rate against the share of views big channels take, for each niche"
              className="h-auto w-full"
            >
              {yTicks.map((tick) => (
                <g key={tick.y}>
                  <line
                    x1={PAD.left}
                    x2={WIDTH - PAD.right}
                    y1={tick.y}
                    y2={tick.y}
                    stroke="currentColor"
                    strokeOpacity={0.12}
                    strokeWidth={1}
                  />
                  <text
                    x={PAD.left - 10}
                    y={tick.y + 4}
                    textAnchor="end"
                    fontSize={11}
                    fill="currentColor"
                    fillOpacity={0.55}
                  >
                    {Math.round(tick.value)}%
                  </text>
                </g>
              ))}
              <line
                x1={PAD.left}
                x2={WIDTH - PAD.right}
                y1={PAD.top + plotH}
                y2={PAD.top + plotH}
                stroke="currentColor"
                strokeOpacity={0.25}
                strokeWidth={2}
              />
              {xTicks.map((tick) => (
                <text
                  key={tick.x}
                  x={tick.x}
                  y={PAD.top + plotH + 20}
                  textAnchor="middle"
                  fontSize={11}
                  fill="currentColor"
                  fillOpacity={0.55}
                >
                  {tick.value}%
                </text>
              ))}
              <text
                x={PAD.left + plotW / 2}
                y={HEIGHT - 8}
                textAnchor="middle"
                fontSize={11}
                fill="currentColor"
                fillOpacity={0.55}
              >
                Big-channel view share (views taken by 100k+ subscriber channels)
              </text>

              {GROUP_ORDER.slice()
                .reverse()
                .flatMap((group) =>
                  points
                    .filter((point) => point.group === group)
                    .map((point) => (
                      <g
                        key={point.niche.id}
                        tabIndex={0}
                        role="button"
                        aria-label={`${point.niche.name}, ${point.niche.lifecycle}`}
                        onMouseEnter={() => setActive(point.niche.id)}
                        onMouseLeave={() => setActive((id) => (id === point.niche.id ? null : id))}
                        onFocus={() => setActive(point.niche.id)}
                        onBlur={() => setActive((id) => (id === point.niche.id ? null : id))}
                        onClick={() =>
                          setActive((id) => (id === point.niche.id ? null : point.niche.id))
                        }
                        className="cursor-pointer outline-none"
                      >
                        <title>
                          {`${point.niche.name} — ${point.niche.lifecycle}. ` +
                            `${Math.round(point.niche.breakout_rate * 100)}% breakout rate, ` +
                            `big channels take ${shareText(point.niche.big_view_share)} of views, ` +
                            `small channels win ${shareText(point.niche.small_win_share)}, ` +
                            `${point.niche.newcomers} new channels, demand ${formatCount(point.niche.demand)}.`}
                        </title>
                        <circle cx={point.cx} cy={point.cy} r={16} fill="transparent" />
                        <circle
                          cx={point.cx}
                          cy={point.cy}
                          r={6}
                          fill={palette[point.group]}
                          stroke="var(--color-panel)"
                          strokeWidth={2}
                        />
                        {point.label && (
                          <text
                            x={point.label.x}
                            y={point.label.y + 4}
                            fontSize={11}
                            fill="currentColor"
                            fillOpacity={0.8}
                          >
                            {point.niche.name}
                          </text>
                        )}
                      </g>
                    )),
                )}
            </svg>

            {current && (
              <div
                className="pointer-events-none absolute z-10 w-56 rounded-lg border border-line bg-panel-2 p-3 text-xs shadow-lg"
                style={{
                  left: `${(current.cx / WIDTH) * 100}%`,
                  top: `${(current.cy / HEIGHT) * 100}%`,
                  transform: 'translate(-50%, -115%)',
                }}
              >
                <p className="text-sm font-semibold">{current.niche.name}</p>
                <p className="mt-0.5 text-muted">{current.niche.lifecycle}</p>
                <dl className="mt-2 space-y-0.5 text-muted">
                  <div className="flex justify-between gap-2">
                    <dt>Breakout rate</dt>
                    <dd className="text-white">{Math.round(current.niche.breakout_rate * 100)}%</dd>
                  </div>
                  <div className="flex justify-between gap-2">
                    <dt>Big-channel view share</dt>
                    <dd className="text-white">{shareText(current.niche.big_view_share)}</dd>
                  </div>
                  <div className="flex justify-between gap-2">
                    <dt>Small-channel wins</dt>
                    <dd className="text-white">{shareText(current.niche.small_win_share)}</dd>
                  </div>
                  <div className="flex justify-between gap-2">
                    <dt>New channels</dt>
                    <dd className="text-white">{current.niche.newcomers}</dd>
                  </div>
                  <div className="flex justify-between gap-2">
                    <dt>Demand</dt>
                    <dd className="text-white">{formatCount(current.niche.demand)}</dd>
                  </div>
                </dl>
              </div>
            )}
          </div>
        </>
      )}

      {older && (
        <p className="mt-3 rounded-lg border border-line bg-panel-2 px-3 py-2 text-xs text-muted">
          Older scan: it did not measure the channel-size shares, so those dots sit at 0%. The next
          scan fills them in.
        </p>
      )}

      <div className="mt-3 flex flex-wrap items-center gap-4 text-xs text-muted">
        {GROUP_ORDER.map((group) => (
          <span key={group} className="flex items-center gap-1.5">
            <span
              className="inline-block h-3 w-3 rounded-full border-2 border-panel"
              style={{ backgroundColor: palette[group] }}
            />
            {group === 'Other' ? 'Other stages (Crowded, Saturated, Unknown)' : group}
          </span>
        ))}
      </div>
    </section>
  )
}
