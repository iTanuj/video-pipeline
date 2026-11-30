// Deterministic field of small specks: air motes, silt dust, bank grit. Never
// Math.random; the same seed always gives the same field so stills are stable.
import React from "react";
import { rnd } from "../util";

export const Specks: React.FC<{
  n: number;
  seed: string;
  x0: number;
  x1: number;
  y0: number;
  y1: number;
  r0: number;
  r1: number;
  color: string;
  opacity?: number;
}> = ({ n, seed, x0, x1, y0, y1, r0, r1, color, opacity = 1 }) => (
  <g>
    {Array.from({ length: n }, (_, i) => (
      <circle
        key={i}
        cx={x0 + rnd(seed, i * 3) * (x1 - x0)}
        cy={y0 + rnd(seed, i * 3 + 1) * (y1 - y0)}
        r={r0 + rnd(seed, i * 3 + 2) * (r1 - r0)}
        fill={color}
        opacity={opacity}
      />
    ))}
  </g>
);
