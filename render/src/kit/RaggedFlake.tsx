import React from "react";
import { useCurrentFrame } from "remotion";
import { useTokens } from "./PaletteContext";
import { rnd } from "./util";

export type RaggedFlakeProps = {
  x: number;
  y: number;
  r: number;
  /** Degrees. */
  rotate?: number;
  seed?: string;
  /** 0..1 how lit it is. */
  lit?: number;
};

const spiky = (seed: string, k: number, r: number, n: number, spike: number): string => {
  const pts: [number, number][] = [];
  for (let i = 0; i < n * 2; i++) {
    const a = (i / (n * 2)) * Math.PI * 2 + rnd(seed, k * 50 + i) * 0.3;
    const rr = r * (i % 2 ? 0.45 + rnd(seed, k * 50 + i + 7) * 0.25 : 0.85 + rnd(seed, k * 50 + i + 3) * spike);
    pts.push([Math.cos(a) * rr * 1.1, Math.sin(a) * rr * 0.85]);
  }
  return `M ${pts.map(([px, py]) => `${px.toFixed(1)} ${py.toFixed(1)}`).join(" L ")} Z`;
};

/**
 * Marine snow up close: a ragged, translucent clump of several overlapping jagged shards, a mesh of fine strands
 * trailing downward, and dark organic specks. Flat fills, no gradients.
 */
export const RaggedFlake: React.FC<RaggedFlakeProps> = ({ x, y, r, rotate = 0, seed = "flake", lit = 1 }) => {
  const c = useTokens();
  const f = useCurrentFrame();
  const shards = [
    { dx: 0, dy: 0, s: 1, o: 0.5 },
    { dx: r * 0.35, dy: -r * 0.2, s: 0.7, o: 0.45 },
    { dx: -r * 0.4, dy: r * 0.25, s: 0.62, o: 0.45 },
    { dx: r * 0.1, dy: r * 0.5, s: 0.5, o: 0.4 },
    { dx: -r * 0.2, dy: -r * 0.5, s: 0.45, o: 0.4 },
  ];
  return (
    <g transform={`translate(${x} ${y}) rotate(${rotate})`} opacity={0.4 + 0.6 * lit}>
      <circle r={r * 1.6} fill={c.beamMid} opacity={0.12 * lit} />
      {shards.map((sh, i) => (
        <path key={i} d={spiky(seed, i, r * sh.s, 7, 0.35)} transform={`translate(${sh.dx} ${sh.dy}) rotate(${i * 37})`} fill="#DCE8FF" opacity={sh.o} stroke="#F2F7FF" strokeWidth={2.5} strokeOpacity={0.8} strokeLinejoin="round" />
      ))}
      {Array.from({ length: 14 }, (_, i) => {
        const a = rnd(seed, 200 + i) * Math.PI * 2;
        const x0 = Math.cos(a) * r * 0.6;
        const y0 = Math.sin(a) * r * 0.5;
        const len = r * (0.7 + rnd(seed, 230 + i) * 1.1);
        return <path key={i} transform={`rotate(${Math.sin(f * 0.11 + i) * 9} ${x0} ${y0})`} d={`M ${x0} ${y0} q ${Math.cos(a + 1.1) * len * 0.5} ${Math.sin(a + 1.1) * len * 0.4 + len * 0.3} ${Math.cos(a) * len * 0.3} ${len * 0.9}`} fill="none" stroke="#C9D8F8" strokeWidth={Math.max(2, r * 0.025)} strokeLinecap="round" opacity={0.75} />;
      })}
      {Array.from({ length: 12 }, (_, i) => (
        <circle key={i} cx={(rnd(seed, 40 + i) - 0.5) * r * 1.4} cy={(rnd(seed, 60 + i) - 0.5) * r * 1.0} r={r * (0.03 + rnd(seed, 80 + i) * 0.06)} fill="#4A5C8F" opacity={0.7} />
      ))}
      {Array.from({ length: 6 }, (_, i) => (
        <circle key={i} cx={(rnd(seed, 300 + i) - 0.5) * r * 3} cy={(rnd(seed, 320 + i) - 0.3) * r * 2.6} r={r * 0.05} fill="#DCE8FF" opacity={0.8} />
      ))}
    </g>
  );
};
