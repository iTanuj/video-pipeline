import React from "react";
import { Shaded } from "../../Shaded";
import { useTokens } from "../../PaletteContext";
import { tokens } from "../../tokens";

export type BoxTopProps = {
  /** Centre of the box on the frame. */
  x: number;
  y: number;
  /** Outer box size in px (the walls sit inside this). */
  w: number;
  h: number;
  /** 0 = lid sealed, 1 = lid fully lifted off the box and out of frame. */
  open?: number;
  /** Two lines on the cream lid slab. Omitted = no slab, just the frame. */
  lidTitle?: string[];
};

/**
 * The box seen from above: a graphite floor between four mirror wall slabs, with a
 * cream lid slab on top. `open` lifts the lid up and to the right; past 0.85 it is
 * simply gone (it has left the frame), which is a hard state, never a fade. The
 * walls and floor never move, so a POV push can rely on them being identical.
 */
export const BoxTop: React.FC<BoxTopProps> = ({ x, y, w, h, open = 0, lidTitle }) => {
  const c = useTokens();
  const k = open < 0 ? 0 : open > 1 ? 1 : open;
  const wall = Math.min(w, h) * 0.11;
  const outerX = x - w / 2;
  const outerY = y - h / 2;
  const floorX = outerX + wall;
  const floorY = outerY + wall;
  const floorW = w - wall * 2;
  const floorH = h - wall * 2;

  // The lid travels up-right; at open = 1 it clears the box by more than its own size.
  const lidX = outerX + k * w * 0.9;
  const lidY = outerY - k * h * 1.2;
  const lidOn = k < 0.85;

  return (
    <g>
      {/* four mirror wall slabs, each its own quad so the seams stay crisp */}
      <Shaded d={`M ${outerX} ${outerY} L ${outerX + w} ${outerY} L ${outerX + w} ${outerY + wall} L ${outerX} ${outerY + wall} Z`} base={c.tide} shade={c.trench} dx={0} dy={-7} />
      <Shaded d={`M ${outerX} ${outerY + h - wall} L ${outerX + w} ${outerY + h - wall} L ${outerX + w} ${outerY + h} L ${outerX} ${outerY + h} Z`} base={c.tide} shade={c.trench} dx={0} dy={7} />
      <Shaded d={`M ${outerX} ${outerY + wall} L ${outerX + wall} ${outerY + wall} L ${outerX + wall} ${outerY + h - wall} L ${outerX} ${outerY + h - wall} Z`} base={c.tide} shade={c.trench} dx={-7} dy={0} />
      <Shaded d={`M ${outerX + w - wall} ${outerY + wall} L ${outerX + w} ${outerY + wall} L ${outerX + w} ${outerY + h - wall} L ${outerX + w - wall} ${outerY + h - wall} Z`} base={c.tide} shade={c.trench} dx={7} dy={0} />
      {/* graphite floor */}
      <rect x={floorX} y={floorY} width={floorW} height={floorH} fill={c.abyss} />
      {lidOn ? <Lid x={lidX} y={lidY} w={w} h={h} lines={lidTitle} /> : null}
    </g>
  );
};

/** The lid: a cream slab with a hard frame, plus the brief's only two text lines. */
const Lid: React.FC<{ x: number; y: number; w: number; h: number; lines?: string[] }> = ({ x, y, w, h, lines }) => {
  const c = useTokens();
  const text = lines ?? [];
  const size = text.length ? Math.min(h * 0.13, ((w * 0.84) / Math.max(...text.map((l) => l.length))) * 1.7) : 0;
  const lineH = size * 1.06;
  const top = y + h / 2 - (text.length * lineH) / 2 + size * 0.82;
  return (
    <g>
      <rect x={x + 8} y={y + 8} width={w} height={h} rx={26} fill={c.cardShade} />
      <rect x={x} y={y} width={w} height={h} rx={26} fill={c.cardPaper} />
      <rect x={x} y={y} width={w} height={h} rx={26} fill="none" stroke={c.cardInk} strokeWidth={10} />
      {text.map((line, i) => (
        <text
          key={i}
          x={x + w / 2}
          y={top + i * lineH}
          textAnchor="middle"
          fontFamily={tokens.font.family}
          fontSize={size}
          letterSpacing={1}
          fill={c.cardInk}
        >
          {line}
        </text>
      ))}
    </g>
  );
};
