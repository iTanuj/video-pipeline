// The cold-water chapter, in side view. The river is the column the earlier
// scenes already established (S28-S33): one surface line, brown water, the bed
// under it, seen from the bank. The cold arrives as one body of blue-grey water
// entering from one side, with a soft lobed near-vertical leading edge and one
// lit seam on it. Nothing else marks it: how far it has come is the whole story,
// and the animals swim through it unchanged.
import React, { useId } from "react";
import { useCurrentFrame, useVideoConfig } from "remotion";
import { mix, SharkRig } from "../cast/shark";
import { Depth } from "./Camera";
import { BED, RiverColumn, SURFACE } from "./Scale";
import { RIVER } from "./tone";
import { cleanId, rnd } from "../util";

export const COLD = {
  /** the cold body: blue-grey, two tones, never brown */
  water: "#456A82",
  deep: "#2E4A5C",
  /** the one lit seam where it meets the river */
  edge: "#D3E6EF",
} as const;

export type ColdSetup = "front" | "lagoon_fill" | "lagoon_after" | "inlet" | "mouth" | "river";
export type ColdFront = "sliding" | "pressing" | "set" | "sharp" | "line" | "edge";
export type ColdSharks = "one" | "three" | "still" | "split" | "held" | "none";
export type ColdPlace = "river" | "lagoon" | "inlet" | "mouth";
/** How far the cold has gone: none, forming (it creeps), set (it holds). */
export type ColdIce = "none" | "forming" | "set";

export type ColdPlateProps = {
  setup?: ColdSetup;
  front?: ColdFront;
  shark?: ColdSharks;
  place?: ColdPlace;
  ice?: ColdIce;
  /** Scene-local seconds; every beat the script names. */
  frontAt?: number | null;
  holdAt?: number | null;
  yearsAt?: number | null;
  winterAt?: number | null;
  coldAt?: number | null;
  stillAt?: number | null;
  snapAt?: number | null;
  splitAt?: number | null;
  lineAt?: number | null;
  limitAt?: number | null;
  unbrokenAt?: number | null;
};

/** How far the leading edge wanders off vertical, in world px, per front kind. */
const AMP: Record<ColdFront, number> = {
  sliding: 26,
  pressing: 32,
  set: 20,
  sharp: 22,
  line: 18,
  edge: 28,
};

const clamp01 = (v: number): number => (v < 0 ? 0 : v > 1 ? 1 : v);
const span = (t: number, a: number, b: number): number => (b <= a ? (t >= b ? 1 : 0) : clamp01((t - a) / (b - a)));
const lerp = (a: number, b: number, u: number): number => a + (b - a) * u;
/** Mostly linear, softened at both ends: water moving, not water easing. */
export const glide = (t: number, a: number, b: number): number => {
  const u = span(t, a, b);
  return 0.72 * u + 0.28 * u * u * (3 - 2 * u);
};

/** The bed's top edge: the same curve the river column draws. */
const bedAt = (x: number): number => BED + Math.sin(x * 0.0031 + 0.5) * 15 + Math.sin(x * 0.0079 + 1.6) * 7;

/** The water body above the bed, as one closed path, for clipping. */
const waterClip = (bleed: number): string => {
  const pts: string[] = [`${-bleed} ${SURFACE}`, `${1920 + bleed} ${SURFACE}`];
  for (let x = 1920 + bleed; x >= -bleed; x -= 40) pts.push(`${x.toFixed(1)} ${bedAt(x).toFixed(1)}`);
  return `M ${pts.join(" L ")} Z`;
};

type ColdBodyProps = {
  /** World x of the leading edge. */
  edge: number;
  /** +1: the cold lies to the right of the edge. -1: to its left. */
  side: 1 | -1;
  /** How lobed the edge is, world px. */
  amp: number;
  bleed: number;
  /** Scene seconds: the lobes travel up the seam, so the edge is water, not a wall. */
  t: number;
};

/**
 * The cold as one body of water: two tones, a lobed near-vertical leading edge,
 * one lit seam. The lobes travel up the seam the way a real front does, which is
 * the only thing the edge does; the bed under it cools with it, so the seam runs
 * surface to floor and reads as water rather than as a sheet laid on the plate.
 */
const ColdBody: React.FC<ColdBodyProps> = ({ edge, side, amp, bleed, t }) => {
  const id = cleanId(useId());
  const far = side > 0 ? 1920 + bleed : -bleed;
  const phase = (side > 0 ? 0.7 : 2.1) - t * 0.95;
  const xl = (y: number): number =>
    edge + Math.sin(y * 0.0093 + phase) * amp + Math.sin(y * 0.0207 + phase * 1.7) * amp * 0.32;

  const bodyD = (() => {
    const pts: string[] = [`${far.toFixed(1)} ${SURFACE}`];
    for (let y = SURFACE; y <= 1010; y += 14) pts.push(`${xl(y).toFixed(1)} ${y}`);
    pts.push(`${xl(1010).toFixed(1)} 1010`, `${far.toFixed(1)} 1010`);
    return `M ${pts.join(" L ")} Z`;
  })();
  const deepD = (() => {
    const pts: string[] = [];
    for (let i = 0; i <= 48; i++) {
      const x = lerp(far, edge, i / 48);
      pts.push(`${x.toFixed(1)} ${(bedAt(x) - 196 + Math.sin(x * 0.0042 + 1.1) * 44).toFixed(1)}`);
    }
    pts.push(`${edge.toFixed(1)} 1010`, `${far.toFixed(1)} 1010`);
    return `M ${pts.join(" L ")} Z`;
  })();
  const floorD = (() => {
    const pts: string[] = [];
    for (let i = 0; i <= 32; i++) {
      const x = lerp(far, edge, i / 32);
      pts.push(`${x.toFixed(1)} ${(bedAt(x) + 2).toFixed(1)}`);
    }
    pts.push(`${edge.toFixed(1)} 1080`, `${far.toFixed(1)} 1080`);
    return `M ${pts.join(" L ")} Z`;
  })();
  const seamD = (() => {
    const pts: string[] = [];
    for (let y = SURFACE; y <= BED + 40; y += 12) pts.push(`${xl(y).toFixed(1)} ${y}`);
    return `M ${pts.join(" L ")}`;
  })();
  const surfX = Math.min(far, edge);
  const surfW = Math.abs(far - edge);

  return (
    <g>
      <clipPath id={`wc${id}`}>
        <path d={waterClip(bleed)} />
      </clipPath>
      <clipPath id={`cb${id}`}>
        <path d={bodyD} />
      </clipPath>
      <g clipPath={`url(#wc${id})`}>
        <path d={bodyD} fill={COLD.water} />
        <path d={deepD} fill={COLD.deep} />
      </g>
      {/* the floor it lies on, cooled: the seam carries down through the bed */}
      <g clipPath={`url(#cb${id})`}>
        <path d={floorD} fill={COLD.deep} opacity={0.62} />
        <path d={floorD} fill={COLD.water} opacity={0.14} />
      </g>
      {/* the seam: a soft pale band, brightest in the middle, over a cooled floor */}
      <path d={seamD} fill="none" stroke={COLD.deep} strokeWidth={54} strokeLinecap="round" opacity={0.2} />
      <path d={seamD} fill="none" stroke={COLD.edge} strokeWidth={26} strokeLinecap="round" opacity={0.14} />
      <path d={seamD} fill="none" stroke={COLD.edge} strokeWidth={11} strokeLinecap="round" opacity={0.26} />
      <path d={seamD} fill="none" stroke={COLD.edge} strokeWidth={3.6} strokeLinecap="round" opacity={0.62} />
      {/* the cold's own surface: the brown ripple ends at the seam */}
      <rect x={surfX} y={SURFACE - 2} width={surfW} height={4} fill={COLD.edge} opacity={0.3} />
      <rect x={surfX} y={SURFACE - 10} width={surfW} height={9} fill={COLD.edge} opacity={0.07} />
    </g>
  );
};

const MANG = mix(RIVER.grass, RIVER.mudDark, 0.7);
const MANG_LIT = mix(RIVER.grassLit, RIVER.mudDark, 0.4);
const MANG_FAR = mix(RIVER.grass, RIVER.mudDark, 0.86);

/**
 * A low mangrove horizon standing on the water: clumps of uneven height with
 * gaps between them, a lit rim on the crowns, and a dark shoreline where the
 * trunks meet the surface. Nothing taller than about 90 px, so it stays a strip.
 */
const MangroveStrip: React.FC<{ bleed: number; seed: string }> = ({ bleed, seed }) => {
  const span = 1920 + bleed * 2;
  const n = Math.ceil(span / 92) + 2;
  return (
    <g>
      {/* the near shoreline: one dark band the clumps stand on */}
      <rect x={-bleed} y={SURFACE - 7} width={span} height={12} fill={MANG_FAR} />
      {Array.from({ length: n }, (_, i) => {
        const x = -bleed + i * 92 + rnd(seed, i) * 44;
        // tall clumps and low scrub, never a regular row
        const tall = rnd(seed, i + 31) > 0.55;
        const h = tall ? 46 + rnd(seed, i + 61) * 46 : 15 + rnd(seed, i + 61) * 26;
        const w = tall ? 88 + rnd(seed, i + 121) * 66 : 66 + rnd(seed, i + 121) * 44;
        const crown = SURFACE - h;
        const lean = -8 + rnd(seed, i + 151) * 16;
        return (
          <g key={i}>
            <path
              d={
                `M ${(x - w / 2).toFixed(1)} ${SURFACE + 3} ` +
                `C ${(x - w * 0.42).toFixed(1)} ${(SURFACE - h * 0.52).toFixed(1)} ${(x - w * 0.26 + lean).toFixed(1)} ${(crown + 12).toFixed(1)} ${(x + lean * 0.5).toFixed(1)} ${crown.toFixed(1)} ` +
                `C ${(x + w * 0.2 + lean).toFixed(1)} ${(crown + 4).toFixed(1)} ${(x + w * 0.44).toFixed(1)} ${(SURFACE - h * 0.46).toFixed(1)} ${(x + w / 2).toFixed(1)} ${SURFACE + 3} Z`
              }
              fill={MANG}
            />
            <path
              d={
                `M ${(x - w * 0.3).toFixed(1)} ${(SURFACE - h * 0.3).toFixed(1)} ` +
                `C ${(x - w * 0.2 + lean * 0.6).toFixed(1)} ${(crown + 16).toFixed(1)} ${(x - w * 0.04 + lean).toFixed(1)} ${(crown + 2).toFixed(1)} ${(x + lean * 0.5 + 4).toFixed(1)} ${(crown + 5).toFixed(1)}`
              }
              fill="none"
              stroke={MANG_LIT}
              strokeWidth={2.6}
              strokeLinecap="round"
              opacity={0.34}
            />
            {/* one trunk into the water, and its reflection broken by the line */}
            <path
              d={`M ${(x + w * 0.05).toFixed(1)} ${SURFACE + 3} L ${(x + lean * 0.3).toFixed(1)} ${(SURFACE - h * 0.34).toFixed(1)}`}
              stroke={MANG}
              strokeWidth={4.4}
              strokeLinecap="round"
            />
          </g>
        );
      })}
    </g>
  );
};

type SharkShot = {
  /** World x of the animal's own middle. */
  x: number;
  y: number;
  /** 1 = the rig's ~945 px nose-to-tail. */
  scale: number;
  swim?: number;
  /** 0 = river colour, 1 = one full step paler. */
  pale?: number;
  /** Degrees nose-down, about the tail base. */
  tilt?: number;
  /** +1 nose right, -1 nose left. In between, the animal is turning: it foreshortens. */
  face?: number;
  /** 0..1 how much the trunk gives with the stroke: a swimming body, not a cut-out. */
  body?: number;
};

/**
 * One animal of the chapter, drawn by the approved side rig. `face` past zero
 * presents the other flank, so a turn is one mirror at the instant the body is
 * edge-on: no second drawing, and the box never jumps.
 */
const ColdShark: React.FC<SharkShot> = ({ x, y, scale, swim = 0.42, pale = 0, tilt = 0, face = 1, body = 0 }) => {
  const f = Math.sign(face) * Math.max(Math.abs(face), 0.12);
  const px = x - 372 * scale;
  const py = y + 10 * scale;
  return (
    <g transform={`rotate(${tilt.toFixed(2)} ${px.toFixed(1)} ${py.toFixed(1)})`}>
      <g transform={`translate(${(x * (1 - f)).toFixed(1)} 0) scale(${f.toFixed(3)} 1)`}>
        <SharkRig x={x} y={y} scale={scale} swim={swim} pale={pale} body={body} />
      </g>
    </g>
  );
};

type SceneProps = {
  t: number;
  edge: number;
  side: 1 | -1;
  amp: number;
  seed: string;
  mangrove?: boolean;
  bleed: number;
  children?: React.ReactNode;
};

/** River, then the horizon that stands on it, then the cold, then the animals. */
const Scene: React.FC<SceneProps> = ({ t, edge, side, amp, seed, mangrove = false, bleed, children }) => (
  <g>
    <RiverColumn t={t} bleed={bleed} seed={seed} flow={1} />
    {mangrove ? <MangroveStrip bleed={bleed} seed={`${seed}m`} /> : null}
    <ColdBody edge={edge} side={side} amp={amp} bleed={bleed} t={t} />
    {children}
  </g>
);

const BLEED = 340;
/** Bleed for the planes of the depth-staged plate: near layers must outrun the frame. */
const FAR = 620;

/**
 * S34: one young animal, big in frame, cruising the brown. The cold slides in
 * from the right on "river" and stops dead on "fresh", well short of the path;
 * on "years" the animal turns and keeps cruising the water it was already in.
 */
const Front: React.FC<{ p: ColdPlateProps; t: number }> = ({ p, t }) => {
  const years = p.yearsAt ?? 6.88;
  const turn = span(t, years, years + 0.85);
  const back = Math.max(0, t - years - 0.85);
  return (
    <Scene
      t={t}
      edge={p.frontAt != null && p.holdAt != null ? lerp(2090, 1410, glide(t, p.frontAt, p.holdAt)) : 1410}
      side={1}
      amp={AMP[p.front ?? "sliding"]}
      seed="front"
      bleed={BLEED}
    >
      <ColdShark
        x={t <= years ? lerp(-280, 960, glide(t, 0, years)) : 960 - back * 150}
        y={470 + Math.sin(Math.PI * turn) * 26 + 13 * Math.sin(t * 1.9)}
        scale={0.656}
        swim={1}
        body={1}
        tilt={-9 * Math.sin(Math.PI * turn) + 4.5 * Math.sin(t * 1.9 + 0.9)}
        face={Math.cos(Math.PI * turn)}
      />
    </Scene>
  );
};

/**
 * S35: the lagoon, same section, mangrove standing on the water. Two animals at
 * different depths, and the cold sweeping in from the right until it has the
 * whole frame and passes over them.
 */
const LagoonFill: React.FC<{ p: ColdPlateProps; t: number; dur: number }> = ({ p, t, dur }) => {
  const u = clamp01(t / dur);
  return (
    <Scene
      t={t}
      edge={lerp(2090, -430, glide(t, p.winterAt ?? 0.24, dur * 0.99))}
      side={1}
      amp={AMP[p.front ?? "pressing"]}
      seed="fill"
      mangrove
      bleed={BLEED}
    >
      <ColdShark x={lerp(1500, 560, u)} y={470 + 22 * Math.sin(t * 2.3 + 0.4)} scale={0.507} swim={1} body={1} tilt={6 * Math.sin(t * 2.3)} face={-1} />
      <ColdShark x={lerp(1220, 380, u)} y={690 + 26 * Math.sin(t * 2.1 + 2.2)} scale={0.507} swim={1} body={1} tilt={6.5 * Math.sin(t * 2.1 + 1)} face={-1} />
    </Scene>
  );
};

/**
 * S36: the same water, colder and framed closer. Three animals, well apart, stop
 * one after another on "killed" and each goes one step paler. The hold after
 * that is the point of the scene, so nothing else in the frame moves.
 */
const LagoonAfter: React.FC<{ p: ColdPlateProps; t: number }> = ({ p, t }) => {
  const at = p.stillAt ?? 0.6;
  const trio = [
    { x: 505, y: 372, scale: 0.381, d: 0 },
    { x: 990, y: 578, scale: 0.423, d: 0.2 },
    { x: 1455, y: 344, scale: 0.465, d: 0.42 },
  ];
  return (
    <Scene t={t} edge={-980} side={1} amp={AMP[p.front ?? "set"]} seed="after" mangrove bleed={BLEED}>
      {trio.map((s) => (
        <ColdShark
          key={s.x}
          x={s.x + 10 * Math.min(t, at + s.d)}
          y={s.y}
          scale={s.scale}
          swim={0.66 * (1 - span(t, at + s.d, at + s.d + 0.9))}
          body={0.7 * (1 - span(t, at + s.d, at + s.d + 0.9))}
          pale={0.75 * span(t, at + s.d, at + s.d + 0.8)}
        />
      ))}
    </Scene>
  );
};

/**
 * S37: the estuary. The cold cuts in from the left on "snap"; on "displaced" the
 * two on the seaward side run out to the right and the one that stays slows as
 * the cold reaches it.
 */
const Inlet: React.FC<{ p: ColdPlateProps; t: number; dur: number }> = ({ p, t, dur }) => {
  const split = p.splitAt ?? 2.66;
  return (
    <Scene
      t={t}
      edge={lerp(-160, 1220, glide(t, p.snapAt ?? 0.5, dur * 0.97))}
      side={-1}
      amp={AMP[p.front ?? "sharp"]}
      seed="inlet"
      mangrove
      bleed={BLEED}
    >
      <ColdShark x={lerp(1130, 2190, span(t, split + 0.3, split + 2.2))} y={366 + 20 * Math.sin(t * 2.2 + 1)} scale={0.444} swim={1} body={1} tilt={5.5 * Math.sin(t * 2.2)} face={1} />
      <ColdShark x={lerp(1590, 2190, span(t, split + 0.12, split + 1.85))} y={478 + 24 * Math.sin(t * 2 + 2.6)} scale={0.444} swim={1} body={1} tilt={6 * Math.sin(t * 2 + 1.4)} face={1} />
      <ColdShark
        x={lerp(800, 640, clamp01(t / dur))}
        y={648 + 20 * Math.sin(t * 2.1 + 0.7)}
        scale={0.444}
        swim={1}
        body={1}
        tilt={2 + 5.5 * Math.sin(t * 2.1)}
        face={1}
      />
    </Scene>
  );
};

/**
 * S38: the mouth, the cold already upriver on the right. One animal comes the
 * length of the frame toward it, reaches the seam on "limit", turns away and
 * hangs just short of it, still swimming. It never enters the blue.
 */
const Mouth: React.FC<{ p: ColdPlateProps; t: number; dur: number }> = ({ p, t, dur }) => {
  const limit = p.limitAt ?? 4.26;
  const turn = span(t, limit, limit + 1.0);
  return (
    <Scene t={t} edge={1408} side={1} amp={AMP[p.front ?? "line"]} seed="mouth" bleed={BLEED}>
      <ColdShark
        x={lerp(-120, 1120, glide(t, 0, limit)) - 400 * span(t, limit + 0.5, dur)}
        y={470 + 26 * Math.sin(Math.PI * turn) + 10 * Math.sin(t * 1.8)}
        scale={0.5926}
        swim={1}
        body={1}
        tilt={-4 * Math.sin(Math.PI * turn) + 3.5 * Math.sin(t * 1.8 + 1.2)}
        face={Math.cos(Math.PI * turn)}
      />
    </Scene>
  );
};

/** S39's far shore: one flat ridge behind the water, with its one lit edge. */
const FarShore: React.FC<{ bleed: number }> = ({ bleed }) => {
  const top: string[] = [];
  for (let x = -bleed; x <= 1920 + bleed; x += 48) {
    const y = SURFACE - 86 + Math.sin(x * 0.0023 + 0.8) * 22 + Math.sin(x * 0.0061 + 2.2) * 9;
    top.push(`${x.toFixed(1)} ${y.toFixed(1)}`);
  }
  return (
    <g>
      <path d={`M ${top.join(" L ")} L ${1920 + bleed} ${SURFACE + 8} L ${-bleed} ${SURFACE + 8} Z`} fill={RIVER.farBank} />
      <path d={`M ${top.join(" L ")}`} fill="none" stroke={RIVER.farBankLit} strokeWidth={3} opacity={0.5} />
    </g>
  );
};

const REED = mix(RIVER.mudDark, RIVER.grass, 0.22);
const REED_LIT = mix(RIVER.grass, RIVER.grassLit, 0.45);

/** Foreground reeds: five clumps off the bottom corners, broad lance blades on a low mound. */
const CLUMPS = [
  { x: 30, h: 250, w: 132, lean: -34 },
  { x: 1424, h: 206, w: 112, lean: -24 },
  { x: 1600, h: 272, w: 136, lean: 26 },
  { x: 1768, h: 186, w: 98, lean: -14 },
  { x: 1906, h: 232, w: 120, lean: 16 },
] as const;

/** One blade: a lance shape, widest a third of the way up, tapering to a point. */
const reedBlade = (x0: number, h: number, bw: number, lean: number): string => {
  const tipX = x0 + lean;
  const tipY = 1092 - h;
  const midY = tipY + h * 0.62;
  return (
    `M ${(x0 - bw).toFixed(1)} 1092 ` +
    `C ${(x0 - bw * 1.25).toFixed(1)} ${(midY + h * 0.05).toFixed(1)} ${(tipX - bw * 0.8).toFixed(1)} ${(tipY + h * 0.26).toFixed(1)} ${tipX.toFixed(1)} ${tipY.toFixed(1)} ` +
    `C ${(tipX + bw * 0.82).toFixed(1)} ${(tipY + h * 0.3).toFixed(1)} ${(x0 + bw * 1.3).toFixed(1)} ${(midY + h * 0.04).toFixed(1)} ${(x0 + bw).toFixed(1)} 1092 Z`
  );
};

const Reeds: React.FC = () => (
  <g>
    {CLUMPS.map((c, i) => (
      <g key={i}>
        <ellipse cx={c.x} cy={1094} rx={c.w * 0.9} ry={c.h * 0.2} fill={REED} />
        {[-1, -0.42, 0.18, 0.72].map((s, j) => {
          const x0 = c.x + s * c.w * 0.36;
          const h = c.h * (0.62 + 0.38 * (1 - Math.abs(s) * 0.66));
          const bw = c.w * (0.2 + 0.1 * (1 - Math.abs(s)));
          const lean = c.lean * (1 + s * 0.3) + s * c.w * 0.62;
          return <path key={j} d={reedBlade(x0, h, bw, lean)} fill={REED} />;
        })}
        {/* one lit rim on the outer blade: the near edge catching the dusk */}
        <path
          d={`M ${(c.x - c.w * 0.36).toFixed(1)} 1092 C ${(c.x - c.w * 0.6).toFixed(1)} ${(1092 - c.h * 0.42).toFixed(1)} ${(c.x + c.lean - c.w * 0.3).toFixed(1)} ${(1092 - c.h * 0.82).toFixed(1)} ${(c.x + c.lean - c.w * 0.36 * 0.62).toFixed(1)} ${(1092 - c.h * 0.96).toFixed(1)}`}
          fill="none"
          stroke={REED_LIT}
          strokeWidth={6}
          strokeLinecap="round"
          opacity={0.18}
        />
      </g>
    ))}
  </g>
);

/** A few large, slow silt flecks held in the near water, so the shallow edge is deep. */
const NEAR_SILT = [
  { x: -360, y: 318, r: 13, s: 22 },
  { x: -80, y: 596, r: 9, s: 17 },
  { x: 210, y: 742, r: 15, s: 26 },
  { x: 620, y: 402, r: 10, s: 19 },
  { x: 980, y: 690, r: 12, s: 24 },
  { x: 1320, y: 336, r: 9, s: 16 },
  { x: 1620, y: 620, r: 14, s: 21 },
] as const;

const NearSilt: React.FC<{ t: number }> = ({ t }) => (
  <g>
    {NEAR_SILT.map((p, i) => (
      <circle key={i} cx={p.x + t * p.s} cy={p.y} r={p.r} fill={RIVER.siltDim} opacity={0.12} />
    ))}
  </g>
);

/**
 * S39: the river alone, staged in depth. The sky and its far shore sit furthest
 * back and travel least; the water column and the cold front ride at mid depth;
 * the brown water's own animals sit on the plate; the reeds and the big silt
 * flecks nearest the lens travel most, so a slow lateral lens move reads as a
 * place with a near and a far side instead of one sliding picture. The brown
 * runs unbroken until "Cold", when the blue sweeps in from the right and both
 * animals turn back downstream away from it.
 */
const River: React.FC<{ p: ColdPlateProps; t: number }> = ({ p, t }) => {
  const cold = p.coldAt ?? 3.94;
  const lead = clamp01(t / cold);
  const back = Math.max(0, t - cold);
  const turn = span(t, cold, cold + 0.7);

  // both animals cruise upriver while the brown holds, then turn downstream away from it
  const ax = t <= cold ? lerp(500, 900, lead) : 900 - 250 * back;
  const bx = t <= cold ? lerp(360, 700, lead) : 700 - 210 * back;

  return (
    <g>
      <Depth k={0.55}>
        <RiverColumn t={t} bleed={FAR} seed="river" part="air" />
        <FarShore bleed={FAR} />
      </Depth>
      <Depth k={0.85}>
        <RiverColumn t={t} bleed={FAR} seed="river" flow={1} part="water" />
        <ColdBody
          edge={lerp(2020, 1880, glide(t, 0.4, cold)) - 1000 * glide(t, cold, cold + 1.3)}
          side={1}
          amp={AMP[p.front ?? "edge"]}
          bleed={FAR}
          t={t}
        />
        <ColdShark
          x={bx}
          y={330 + 12 * Math.sin(t * 1.7 + 0.6)}
          scale={0.4}
          swim={0.9}
          body={0.5}
          tilt={4 * Math.sin(t * 1.7)}
          face={Math.cos(Math.PI * turn)}
        />
      </Depth>
      <ColdShark
        x={ax}
        y={556 + 14 * Math.sin(t * 1.9)}
        scale={0.55}
        swim={1}
        body={0.6}
        tilt={3.5 * Math.sin(t * 1.9 + 0.9) - 5 * Math.sin(Math.PI * turn)}
        face={Math.cos(Math.PI * turn)}
      />
      <Depth k={1.35}>
        <Reeds />
      </Depth>
      <Depth k={1.45}>
        <NearSilt t={t} />
      </Depth>
    </g>
  );
};

export const ColdPlate: React.FC<ColdPlateProps> = (props) => {
  const frame = useCurrentFrame();
  const { fps, durationInFrames } = useVideoConfig();
  const t = frame / fps;
  const dur = Math.max(1, durationInFrames) / fps;
  switch (props.setup ?? "front") {
    case "lagoon_fill":
      return <LagoonFill p={props} t={t} dur={dur} />;
    case "lagoon_after":
      return <LagoonAfter p={props} t={t} />;
    case "inlet":
      return <Inlet p={props} t={t} dur={dur} />;
    case "mouth":
      return <Mouth p={props} t={t} dur={dur} />;
    case "river":
      return <River p={props} t={t} />;
    default:
      return <Front p={props} t={t} />;
  }
};
