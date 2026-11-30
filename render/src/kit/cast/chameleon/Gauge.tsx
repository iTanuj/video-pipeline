import React from "react";
import { useTokens } from "../../PaletteContext";

export type GaugeProps = {
  /** Centre of the gauge face in scene px. */
  x: number;
  y: number;
  /** Face width / height. A tall gauge: the needle travels bottom to top. */
  w?: number;
  h?: number;
  /** 0..1 needle position: 0 at the bottom of the rail, 1 at the top. */
  value?: number;
  /** Held at the top of its travel: no climb, no tremor. */
  pinned?: boolean;
  /** Needle tone. Defaults to the palette accent. */
  color?: string;
  /** Height of the pinned cap, in px. Defaults to the thin tick the needle uses. */
  pin?: number;
  /** Small ticks along the rail (no numerals, ever). 0 = none. */
  tick?: number;
};

/**
 * A gauge that measures nothing in numbers: paper face, ink rail, one accent
 * needle. The brief forbids digits on screen and forbids a stated percentage, so
 * there is no scale text here at all — position is the whole reading. `pinned`
 * holds the needle at the top of travel; everything else is a pure function of
 * `value`, which templates drive from their own frame maths.
 */
export const Gauge: React.FC<GaugeProps> = ({ x, y, w = 120, h = 520, value = 0, pinned = false, color, pin, tick = 0 }) => {
  const c = useTokens();
  const needle = color ?? c.sun;
  const k = pinned ? 1 : value < 0 ? 0 : value > 1 ? 1 : value;

  const left = x - w / 2;
  const top = y - h / 2;
  const pad = Math.min(w, h) * 0.14;
  const railX = left + pad;
  const railW = w - pad * 2;
  const railTop = top + pad;
  const railBottom = top + h - pad;
  const travel = railBottom - railTop;
  const needleY = railBottom - travel * k;
  const needleH = Math.max(10, h * 0.022);
  const ticks: React.ReactNode[] = [];
  const n = Math.max(0, Math.round(tick));
  for (let i = 0; i < n; i++) {
    const ty = railBottom - (travel * (i + 0.5)) / n;
    ticks.push(<line key={i} x1={railX - pad * 0.5} y1={ty} x2={railX} y2={ty} stroke={c.cardInk} strokeWidth={4} opacity={0.5} />);
  }

  return (
    <g>
      {/* paper face, one-step shade on the right edge */}
      <rect x={left + 6} y={top + 6} width={w} height={h} rx={w * 0.28} fill={c.cardShade} />
      <rect x={left} y={top} width={w} height={h} rx={w * 0.28} fill={c.cardPaper} />
      {/* ink rail: the empty track the needle rides */}
      <rect x={railX} y={railTop} width={railW} height={travel} rx={railW / 2} fill="none" stroke={c.cardInk} strokeWidth={Math.max(5, w * 0.055)} />
      {ticks}
      {/* needle: one accent bar across the rail, plus its hard cap line */}
      <rect x={railX - pad * 0.45} y={needleY - needleH / 2} width={railW + pad * 0.9} height={needleH} rx={needleH / 2} fill={needle} />
      {pinned ? <rect x={railX - pad * 0.3} y={railTop - needleH * 0.2} width={railW + pad * 0.6} height={pin ?? Math.max(6, needleH * 0.5)} fill={needle} /> : null}
    </g>
  );
};
