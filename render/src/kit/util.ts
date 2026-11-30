import { Easing, interpolate, random } from "remotion";

/** Deterministic random in [0,1) from a string seed and an index. Never Math.random. */
export const rnd = (seed: string | number, i: number): number => random(`${seed}-${i}`);

/** Soft expo-out, the default entry ease. */
export const easeOut = Easing.bezier(0.16, 1, 0.3, 1);
/** Out with one small overshoot, for "locks" and pops. */
export const easePop = Easing.out(Easing.back(1.7));
export const easeInOut = Easing.inOut(Easing.cubic);

/** Clamped 0..1 progress of `frame` between frames a and b. */
export const prog = (frame: number, a: number, b: number, easing: (t: number) => number = easeOut): number =>
  interpolate(frame, [a, b], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp", easing });

export const lerp = (a: number, b: number, t: number): number => a + (b - a) * t;

/** Point at distance r from (cx,cy) at `deg` degrees clockwise from straight up. */
export const polar = (cx: number, cy: number, r: number, deg: number): [number, number] => {
  const a = ((deg - 90) * Math.PI) / 180;
  return [cx + r * Math.cos(a), cy + r * Math.sin(a)];
};

/** SVG path of a pie slice (a beam range) pointing `aim` degrees from straight up, half-angle `half`. */
export const sectorPath = (cx: number, cy: number, r: number, aim: number, half: number): string => {
  const [x1, y1] = polar(cx, cy, r, aim - half);
  const [x2, y2] = polar(cx, cy, r, aim + half);
  return `M ${cx} ${cy} L ${x1.toFixed(1)} ${y1.toFixed(1)} A ${r} ${r} 0 0 1 ${x2.toFixed(1)} ${y2.toFixed(1)} Z`;
};

/** Strip characters that break url(#id) references. */
export const cleanId = (id: string): string => id.replace(/[^a-zA-Z0-9_-]/g, "");

/** Piecewise keyframes [[seconds, value], ...] eased between each pair (default ease in-out). */
export const keys = (t: number, pairs: [number, number][], easing: (x: number) => number = easeInOut): number => {
  const first = pairs[0] as [number, number];
  const last = pairs[pairs.length - 1] as [number, number];
  if (t <= first[0]) return first[1];
  if (t >= last[0]) return last[1];
  for (let i = 0; i < pairs.length - 1; i++) {
    const a = pairs[i] as [number, number];
    const b = pairs[i + 1] as [number, number];
    if (t >= a[0] && t <= b[0]) return a[1] + (b[1] - a[1]) * easing((t - a[0]) / Math.max(1e-6, b[0] - a[0]));
  }
  return last[1];
};
