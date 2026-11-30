// Pure geometry for the shark rig: no React, no colours, no frame reads.
// Every shape is a closed cubic path through hand-placed points, so the animal
// stays smooth at any scale and the swim wave is just a per-frame warp of those
// same points (never a group transform on a stack of polygons).

export type Pt = readonly [number, number];

const at = (pts: readonly Pt[], i: number, closed: boolean): Pt => {
  const n = pts.length;
  if (closed) return pts[((i % n) + n) % n] as Pt;
  return pts[Math.min(n - 1, Math.max(0, i))] as Pt;
};

/** Catmull-Rom through `pts`, emitted as cubic Beziers. Closed by default. */
export const smooth = (pts: readonly Pt[], closed = true): string => {
  const n = pts.length;
  if (n < 2) return "";
  const segs = closed ? n : n - 1;
  const first = pts[0] as Pt;
  let d = `M ${first[0].toFixed(1)} ${first[1].toFixed(1)}`;
  for (let i = 0; i < segs; i++) {
    const p0 = at(pts, i - 1, closed);
    const p1 = at(pts, i, closed);
    const p2 = at(pts, i + 1, closed);
    const p3 = at(pts, i + 2, closed);
    const c1x = p1[0] + (p2[0] - p0[0]) / 6;
    const c1y = p1[1] + (p2[1] - p0[1]) / 6;
    const c2x = p2[0] - (p3[0] - p1[0]) / 6;
    const c2y = p2[1] - (p3[1] - p1[1]) / 6;
    d += ` C ${c1x.toFixed(1)} ${c1y.toFixed(1)} ${c2x.toFixed(1)} ${c2y.toFixed(1)} ${p2[0].toFixed(1)} ${p2[1].toFixed(1)}`;
  }
  return closed ? `${d} Z` : d;
};

export const clamp = (v: number, a: number, b: number): number => (v < a ? a : v > b ? b : v);

/**
 * Swim wave: the head (u < 0.35 along nose -> tail) is rigid, the rest bends
 * harder the closer it gets to the tail. `t` is seconds, `amp` 0..1.
 */
export const waveAt = (x: number, t: number, amp: number): number => {
  if (amp <= 0) return 0;
  const u = clamp((460 - x) / 900, 0, 1);
  const w = u < 0.32 ? 0 : ((u - 0.32) / 0.68) ** 2;
  return Math.sin(t * 2.4 - u * 3.4) * 30 * amp * w;
};

/** Apply the wave to every point of a shape. */
export const warp = (pts: readonly Pt[], t: number, amp: number): Pt[] =>
  pts.map(([x, y]) => [x, y + waveAt(x, t, amp)] as Pt);

/** Mix two hex colours, `k` = weight of `b` (0..1). Used for one-step tones only. */
export const mix = (a: string, b: string, k: number): string => {
  const pa = parseInt(a.slice(1), 16);
  const pb = parseInt(b.slice(1), 16);
  const ch = (sh: number): number => {
    const va = (pa >> sh) & 255;
    const vb = (pb >> sh) & 255;
    return Math.round(va + (vb - va) * clamp(k, 0, 1));
  };
  return `#${((ch(16) << 16) | (ch(8) << 8) | ch(0)).toString(16).padStart(6, "0")}`;
};
