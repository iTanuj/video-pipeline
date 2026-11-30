// One shape per substance, unchanged across every plate and every scale:
//   WATER is a pale drop with a tail; SALT a pale square with one shaded half;
//   UREA a round grain with one shade step; a BLOOD CELL a rimmed oval with a
//   dark nucleus; SILT the river's drifting streaks.
// Nothing else ever stands in for a substance. Shapes moved here from Gill.tsx
// unchanged so every landscape plate shares the same five marks.
import React from "react";
import { useTokens } from "../PaletteContext";
import { ANATOMY } from "../cast/shark";
import { rnd } from "../util";
import { RIVER } from "./tone";

const f1 = (n: number) => n.toFixed(1);
const wrap = (v: number, m: number) => ((v % m) + m) % m;

/** Water: a round head with a tapered tail, travelling along `deg` (0 = right). */
export const Drop: React.FC<{ x: number; y: number; r: number; tail: number; deg?: number; opacity?: number }> = ({
  x,
  y,
  r,
  tail,
  deg = 0,
  opacity = 1,
}) => {
  const c = useTokens();
  const d = `M ${-tail} 0 Q ${-tail * 0.35} ${-r * 0.35} 0 ${-r} A ${r} ${r} 0 0 1 0 ${r} Q ${-tail * 0.35} ${r * 0.35} ${-tail} 0 Z`;
  return (
    <g transform={`translate(${f1(x)} ${f1(y)}) rotate(${f1(deg)})`} opacity={opacity}>
      <path d={d} transform="translate(0 6)" fill={RIVER.mudDark} opacity={0.55} />
      <path d={d} fill={c.beamCore} />
      <circle cx={r * 0.25} cy={-r * 0.32} r={r * 0.26} fill="#FFFFFF" />
    </g>
  );
};

/** Silt streaks carried by the river, left to right. */
export const Silt: React.FC<{ n: number; seed: string; t: number; speed: number; y0?: number; y1?: number; opacity?: number }> = ({
  n,
  seed,
  t,
  speed,
  y0 = 0,
  y1 = 1080,
  opacity = 0.4,
}) => (
  <g opacity={opacity}>
    {Array.from({ length: n }, (_, i) => {
      const len = 10 + rnd(seed, i * 4 + 2) * 46;
      const x = wrap(rnd(seed, i * 4) * 2100 + t * speed * (0.6 + rnd(seed, i * 4 + 3)), 2100) - 90;
      const y = y0 + rnd(seed, i * 4 + 1) * (y1 - y0);
      const h = 3 + rnd(seed, i * 4 + 3) * 4;
      return <rect key={i} x={x} y={y} width={len} height={h} rx={h / 2} fill={RIVER.silt} />;
    })}
  </g>
);

/** Salt: a pale square with one shaded half. */
export const Salt: React.FC<{ x: number; y: number; s: number; deg: number; opacity?: number }> = ({ x, y, s, deg, opacity = 1 }) => (
  <g transform={`translate(${f1(x)} ${f1(y)}) rotate(${f1(deg)})`} opacity={opacity}>
    <rect x={-s / 2} y={-s / 2} width={s} height={s} rx={2} fill={ANATOMY.cell} />
    <path d={`M ${s / 2} ${-s / 2} L ${s / 2} ${s / 2} L ${-s / 2} ${s / 2} Z`} fill={ANATOMY.sheetShade} />
  </g>
);

/** Urea: a round grain, one shade step on its lower half. */
export const Urea: React.FC<{ x: number; y: number; r: number; opacity?: number }> = ({ x, y, r, opacity = 1 }) => (
  <g transform={`translate(${f1(x)} ${f1(y)})`} opacity={opacity}>
    <circle r={r} fill={ANATOMY.cell} />
    <path d={`M ${f1(-r)} 0 A ${f1(r)} ${f1(r)} 0 0 0 ${f1(r)} 0 Z`} fill={ANATOMY.sheetShade} />
  </g>
);

/** A nucleated red cell seen side on: rim, body, one shade step, nucleus. */
export const Cell: React.FC<{ x: number; y: number; rx: number; deg: number; far?: boolean }> = ({ x, y, rx, deg, far = false }) => {
  const c = useTokens();
  const ry = rx * 0.64;
  return (
    <g transform={`translate(${f1(x)} ${f1(y)}) rotate(${f1(deg)})`}>
      <ellipse rx={rx} ry={ry} fill={far ? c.redDeep : "#E0606A"} />
      <ellipse cx={rx * 0.05} cy={ry * 0.1} rx={rx * 0.88} ry={ry * 0.84} fill={far ? "#650F1B" : c.red} />
      <ellipse cx={-rx * 0.04} cy={0} rx={rx * 0.4} ry={ry * 0.42} fill={far ? c.redGround : c.redDeep} />
    </g>
  );
};
