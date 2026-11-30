// Subject colour ramp for the chameleon-mirror-box topic, computed in code.
// Deliberately dependency-free and runtime-plain (no enums, no namespaces, no imports) so
// scripts/check_ramp.mjs can import it directly with Node's type stripping.
//
// Rules from the brief (04_brief.md "Dimming step"):
//   copy n  = round(channel * 0.875 ** n)   one scalar on all three channels: the hue never moves
//   flare   = min(255, round(channel * 1.22))  same hue, more value
// Hue and brightness are two separate parameters; brightness is never a new hue.

/** The four subject stops, in ramp order: green, yellow, orange, red. */
export const RAMP: readonly string[] = ["#4F7A55", "#E5C34A", "#E8A33D", "#C6432F"];

/** One bounce of the mirror = 0.875 per channel. */
export const DIM = 0.875;
/** The brightness step, kept separate from hue. */
export const FLARE = 1.22;

type Rgb = [number, number, number];

const parse = (hex: string): Rgb => {
  const raw = hex.replace("#", "");
  const full = raw.length === 3 ? raw.split("").map((ch) => ch + ch).join("") : raw;
  const n = parseInt(full, 16);
  return [(n >> 16) & 255, (n >> 8) & 255, n & 255];
};

const clampByte = (v: number): number => (v < 0 ? 0 : v > 255 ? 255 : Math.round(v));

const hex = ([r, g, b]: Rgb): string =>
  `#${[r, g, b].map((v) => clampByte(v).toString(16).padStart(2, "0")).join("").toUpperCase()}`;

/** Hue 0..3 as a float: linear RGB interpolation between neighbouring ramp stops, clamped. */
export const rampColor = (hue: number): string => {
  const h = hue < 0 ? 0 : hue > RAMP.length - 1 ? RAMP.length - 1 : hue;
  const i = Math.min(RAMP.length - 2, Math.floor(h));
  const t = h - i;
  const a = parse(RAMP[i] as string);
  const b = parse(RAMP[i + 1] as string);
  return hex([a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t]);
};

/** Copy `n` of a hex: every channel * 0.875 ** n, rounded. n = 0 returns the input unchanged. */
export const copyColor = (base: string, n: number): string => {
  const k = DIM ** Math.max(0, n);
  const [r, g, b] = parse(base);
  return hex([r * k, g * k, b * k]);
};

/** One brightness step up, same hue: every channel * 1.22, clamped at 255. */
export const flareColor = (base: string): string => {
  const [r, g, b] = parse(base);
  return hex([r * FLARE, g * FLARE, b * FLARE]);
};

/** Copies recede: scale s(n) = 0.86 ** n. */
export const copyScale = (n: number): number => 0.86 ** Math.max(0, n);

/** Copies step back along the wall normal: offset 2 * d * n. */
export const copyOffset = (d: number, n: number): number => 2 * d * Math.max(0, n);

/** Blend two hexes channel-wise; t = 0 gives a, t = 1 gives b. */
export const mixColor = (a: string, b: string, t: number): string => {
  const k = t < 0 ? 0 : t > 1 ? 1 : t;
  const [r1, g1, b1] = parse(a);
  const [r2, g2, b2] = parse(b);
  return hex([r1 + (r2 - r1) * k, g1 + (g2 - g1) * k, b1 + (b2 - b1) * k]);
};

/**
 * The rig's body colour: ramp stop at `hue`, blended toward its flare by `bright` (0..1,
 * a separate channel), then dimmed by `copyIndex` bounces.
 */
export const bodyColor = (hue: number, bright: number, copyIndex: number): string => {
  const base = rampColor(hue);
  const lit = bright > 0 ? mixColor(base, flareColor(base), bright) : base;
  return copyColor(lit, copyIndex);
};
