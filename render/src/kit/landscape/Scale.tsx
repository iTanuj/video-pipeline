// The river's price, drawn as water and not as a gauge. One section of the river
// from its surface down to its bed, one large animal, and the liver as the float
// inside it. Nothing hangs, nothing is tied and nothing is marked: how high the
// animal sits between bed and surface is the only measure, and how big the organ
// would have to be to hold it there is the only number.
import React, { useId } from "react";
import { useCurrentFrame } from "remotion";
import { ANATOMY, mix, SharkCutaway, SharkRig, sharkX, smooth, waveAt, type Pt } from "../cast/shark";
import { useTokens } from "../PaletteContext";
import { cleanId, rnd } from "../util";
import { Silt } from "./Substances";
import { Specks } from "./Specks";
import { RIVER } from "./tone";

/** The water line of every sink plate, in world px. */
export const SURFACE = 170;
/** The bed's nominal top edge; the drawn edge wanders around it. */
export const BED = 826;

const f1 = (n: number): string => n.toFixed(1);
const cu = (v: number): number => (v < 0 ? 0 : v > 1 ? 1 : v);
const rad = (d: number): number => (d * Math.PI) / 180;
const wrap = (v: number, m: number): number => ((v % m) + m) % m;

/** The bed's top edge; every bed layer, stone and weed blade follows it. */
const bedY = (x: number): number => BED + Math.sin(x * 0.0031 + 0.5) * 15 + Math.sin(x * 0.0079 + 1.6) * 7;

/** A polyline along the bed's top edge, shifted by `dy`. */
const edge = (bleed: number, dy: number): string => {
  const pts: string[] = [];
  for (let x = -bleed; x <= 1920 + bleed; x += 32) pts.push(`${f1(x)} ${f1(bedY(x) + dy)}`);
  return pts.join(" L ");
};

/** The bed as a closed shape, for a fill or a darker layer under it. */
const bedShape = (bleed: number, dy = 0): string =>
  `M ${edge(bleed, dy)} L ${f1(1920 + bleed)} 1240 L ${f1(-bleed)} 1240 Z`;

const STONES = [
  { x: 176, rx: 92, ry: 33 },
  { x: 486, rx: 60, ry: 23 },
  { x: 1176, rx: 74, ry: 27 },
  { x: 1524, rx: 106, ry: 37 },
  { x: 1796, rx: 72, ry: 29 },
] as const;

/** Rock that stands up off the bed, so the bottom of the frame has relief. */
const CRAGS = [
  { x: 92, r: 54 },
  { x: 640, r: 34 },
  { x: 1044, r: 44 },
  { x: 1424, r: 62 },
  { x: 1878, r: 46 },
] as const;

/** Loose pebbles resting on the edge itself. */
const PEBBLES = [
  { x: 300, r: 13 },
  { x: 372, r: 9 },
  { x: 866, r: 11 },
  { x: 906, r: 8 },
  { x: 1300, r: 12 },
  { x: 1348, r: 9 },
  { x: 1690, r: 14 },
] as const;

const WEED = [
  { x: 266, h: 154, w: 30, lean: -48 },
  { x: 322, h: 104, w: 24, lean: 22 },
  { x: 700, h: 58, w: 18, lean: 14 },
  { x: 1596, h: 140, w: 28, lean: 42 },
  { x: 1652, h: 92, w: 22, lean: -18 },
] as const;

/** One weed blade, based on the bed's own edge. */
const blade = (x: number, h: number, w: number, lean: number): string => {
  const y0 = bedY(x) + 4;
  return (
    `M ${f1(x - w / 2)} ${f1(y0)} ` +
    `C ${f1(x - w * 0.2 + lean * 0.35)} ${f1(y0 - h * 0.5)} ${f1(x + lean * 0.8)} ${f1(y0 - h * 0.82)} ${f1(x + lean)} ${f1(y0 - h)} ` +
    `C ${f1(x + lean + w * 0.5)} ${f1(y0 - h * 0.66)} ${f1(x + w * 0.45)} ${f1(y0 - h * 0.32)} ${f1(x + w / 2)} ${f1(y0)} Z`
  );
};

export type RiverProps = { t: number; bleed: number; seed: string };

/**
 * Which half of the column to draw. `air` is the sky above the water, `water`
 * is the column, bed and silt below it; a depth-layered plate draws the two at
 * their own distances (`Depth` in `Camera.tsx`). `all` draws what the plate has
 * always drawn.
 */
export type RiverPart = "all" | "air" | "water";

// The water's own life was once drawn here as pale bands laid across the
// column: crest trains, broad silt streams and a veil of filaments. They read as
// translucent overlay, and over an animal as scratches, so they are gone. The
// water moves only where water is: the surface line, and the silt that already
// drifts through the plate.

/** The river column: one surface line, one bed with stones and weed, drifting silt. */
export const RiverColumn: React.FC<RiverProps & { flow?: number; part?: RiverPart }> = ({ t, bleed, seed, flow = 0, part = "all" }) => {
  const c = useTokens();
  const bx = -bleed;
  const bw = 1920 + bleed * 2;
  const moving = flow > 0.01;
  const air = part !== "water";
  const water = part !== "air";
  /** The water's back: three trains of ripple, running downstream. */
  const surfY = (x: number): number => SURFACE + Math.sin((x / 300 - t * 1.35) * Math.PI * 2) * 5 + Math.sin((x / 124 - t * 2.1) * Math.PI * 2) * 2.2;
  const surf = (dy: number): string => {
    const pts: string[] = [];
    for (let x = bx; x <= bx + bw; x += 24) pts.push(`${f1(x)} ${f1(surfY(x) + dy)}`);
    return `M ${pts.join(" L ")}`;
  };
  const lit =
    `M ${f1(bx)} ${SURFACE} L ${f1(bx)} ${SURFACE + 52} C 300 ${SURFACE + 70} 660 ${SURFACE + 38} 1040 ${SURFACE + 58} ` +
    `C 1400 ${SURFACE + 76} 1740 ${SURFACE + 42} ${f1(bx + bw)} ${SURFACE + 56} L ${f1(bx + bw)} ${SURFACE} Z`;
  return (
    <g>
      {air ? (
        <g>
          {/* air: dusk, with one darker band resting on the water. Drawn as its own
              plane it bleeds well under the waterline, so a plate that puts the sky
              behind the column can never open a seam between them. */}
          <rect x={bx} y={-bleed} width={bw} height={(part === "air" ? SURFACE + 260 : SURFACE) + bleed} fill={RIVER.skyHigh} />
          <rect x={bx} y={SURFACE - 78} width={bw} height={78} fill={RIVER.skyLow} opacity={0.5} />
        </g>
      ) : null}
      {water ? (
        <g>
          {/* the column */}
          <rect x={bx} y={SURFACE} width={bw} height={1240 - SURFACE} fill={c.tide} />
          <path d={lit} fill={RIVER.surface} opacity={0.32} />
          <path d={bedShape(bleed, -170)} fill={c.deep} opacity={0.42} />
          {/* weed first, stones in front of it, the bed under both */}
          {WEED.map((w) => (
            <path key={`w${w.x}`} d={blade(w.x, w.h, w.w, w.lean)} fill={RIVER.grass} opacity={0.9} />
          ))}
          <path d={bedShape(bleed)} fill={RIVER.mudDark} />
          {/* the bed edge, softened: silt settled along it, no line drawn */}
          <path d={bedShape(bleed, -30)} fill={RIVER.silt} opacity={0.07} />
          {STONES.map((s, i) => (
            <g key={`s${s.x}`}>
              <ellipse cx={s.x} cy={bedY(s.x) + 10} rx={s.rx} ry={s.ry} fill={RIVER.mud} />
              <ellipse
                cx={s.x - s.rx * 0.14}
                cy={bedY(s.x) + 1}
                rx={s.rx * 0.6}
                ry={s.ry * 0.42}
                fill={RIVER.mudLit}
                opacity={0.3 + i * 0.02}
              />
            </g>
          ))}
          {CRAGS.map((r) => (
            <g key={`c${r.x}`}>
              <ellipse cx={r.x} cy={bedY(r.x) + r.r * 0.1} rx={r.r} ry={r.r * 0.9} fill={RIVER.mud} />
              <ellipse cx={r.x + r.r * 0.1} cy={bedY(r.x) - r.r * 0.5} rx={r.r * 0.56} ry={r.r * 0.34} fill={RIVER.mudLit} opacity={0.2} />
              <ellipse cx={r.x - r.r * 0.4} cy={bedY(r.x) + r.r * 0.34} rx={r.r * 0.4} ry={r.r * 0.22} fill={c.deep} opacity={0.3} />
            </g>
          ))}
          {PEBBLES.map((p) => (
            <g key={`p${p.x}`}>
              <ellipse cx={p.x} cy={bedY(p.x) - 1} rx={p.r} ry={p.r * 0.78} fill={RIVER.mudDark} />
              <ellipse cx={p.x - p.r * 0.2} cy={bedY(p.x) - p.r * 0.36} rx={p.r * 0.56} ry={p.r * 0.28} fill={RIVER.siltDim} opacity={0.4} />
            </g>
          ))}
          <Specks n={40} seed={`${seed}bed`} x0={bx} x1={1920 + bleed} y0={BED + 20} y1={BED + 132} r0={1.6} r1={4} color={RIVER.siltDim} opacity={0.32} />
          <Specks n={26} seed={`${seed}fine`} x0={bx} x1={1920 + bleed} y0={SURFACE + 60} y1={BED - 40} r0={1} r1={2.6} color={RIVER.silt} opacity={0.16} />
          <Silt n={9} seed={`${seed}silt`} t={t} speed={20} y0={BED - 150} y1={BED - 6} opacity={0.16} />
          <Silt n={7} seed={`${seed}col`} t={t} speed={12} y0={SURFACE + 80} y1={BED - 190} opacity={0.08} />
          {/* ONE surface line: a bright line and a short lit lip, nothing above it */}
          {moving ? (
            <g>
              <path d={surf(0)} fill="none" stroke={c.snow} strokeWidth={3} strokeLinecap="round" opacity={0.3} />
              <path d={surf(-5)} fill="none" stroke={RIVER.surfaceLit} strokeWidth={9} strokeLinecap="round" opacity={0.14} />
            </g>
          ) : (
            <g>
              <rect x={bx} y={SURFACE - 2} width={bw} height={3} fill={c.snow} opacity={0.3} />
              <rect x={bx} y={SURFACE - 9} width={bw} height={9} fill={RIVER.surfaceLit} opacity={0.14} />
            </g>
          )}
        </g>
      ) : null}
    </g>
  );
};

export type ClosedSharkProps = {
  /** World position of the animal's own middle. */
  cx: number;
  cy: number;
  scale: number;
  /** 0..1 fast tail: above zero, two offset tails are drawn either side of the real one. */
  beat?: number;
  /** Tail wave fed to the rig. */
  swim?: number;
  /** Degrees nose-down, about the tail base. */
  tilt?: number;
  /** 0..1 silt shoved down off the tail. */
  burst?: number;
  /** 0..1 the trunk giving with the stroke, over the tail wave (see `SharkRig`). */
  body?: number;
};

/** The closed animal: one rig, one beat, and the silt its tail throws down. */
export const ClosedShark: React.FC<ClosedSharkProps> = ({ cx, cy, scale, beat = 0, swim = 0.5, tilt = 0, burst = 0, body = 0 }) => {
  const id = cleanId(useId());
  const px = cx - 372 * scale;
  const py = cy + 10 * scale;
  const tail = (deg: number, o: number): React.ReactNode => (
    <g transform={`rotate(${f1(deg)} ${f1(px)} ${f1(py)})`} opacity={o}>
      <g clipPath={`url(#tl${id})`}>
        <SharkRig x={sharkX(cx, scale)} y={cy} scale={scale} swim={swim} body={body} />
      </g>
    </g>
  );
  return (
    <g>
      <clipPath id={`tl${id}`}>
        <rect x={f1(px - 250 * scale)} y={f1(py - 320 * scale)} width={f1(370 * scale)} height={f1(640 * scale)} />
      </clipPath>
      <g transform={`rotate(${f1(tilt)} ${f1(px)} ${f1(py)})`}>
        {beat > 0.02 ? tail(beat * 6, 0.24) : null}
        {beat > 0.02 ? tail(-beat * 4.5, 0.14) : null}
        <SharkRig x={sharkX(cx, scale)} y={cy} scale={scale} swim={swim} body={body} />
      </g>
      {/* the effort leaves the tail: short puffs of silt kicked down and back */}
      {burst > 0.02 ? (
        <g stroke={RIVER.silt} strokeLinecap="round" fill="none">
          {Array.from({ length: 6 }, (_, i) => {
            const a = 150 + i * 13 + rnd("fan", i) * 7;
            const r0 = (56 + rnd("fan", i + 9) * 54) * scale;
            const len = (26 + rnd("fan", i + 20) * 22) * cu(burst);
            const ax = px + Math.cos(rad(a)) * r0;
            const ay = py + Math.sin(rad(a)) * r0;
            const bx2 = px + Math.cos(rad(a)) * (r0 + len * scale);
            const by2 = py + Math.sin(rad(a)) * (r0 + len * scale);
            return (
              <path
                key={i}
                d={`M ${f1(ax)} ${f1(ay)} L ${f1(bx2)} ${f1(by2)}`}
                strokeWidth={7.2 - i * 0.5}
                opacity={0.24 * cu(burst)}
              />
            );
          })}
        </g>
      ) : null}
      <Specks
        n={12}
        seed="tailburst"
        x0={px - 190 * scale}
        x1={px + 40 * scale}
        y0={py + 40 * scale}
        y1={py + 200 * scale}
        r0={1.4}
        r1={3.4}
        color={RIVER.silt}
        opacity={0.3 * cu(burst)}
      />
    </g>
  );
};

// ------------------------------------------------------------------ the organ

/** The approved liver, in the cut-away's own units (bbox x 34..202, y -40..60). */
const LIVER: readonly Pt[] = [
  [202, -4],
  [200, -24],
  [186, -36],
  [164, -40],
  [138, -38],
  [110, -30],
  [84, -18],
  [60, -2],
  [44, 16],
  [34, 34],
  [40, 50],
  [60, 58],
  [92, 60],
  [126, 56],
  [158, 48],
  [184, 34],
  [198, 14],
];
/** The liver's own centre, in the same units. */
const LX = 118;
const LY = 10;
/** Its upper edge, where the accent light sits. */
const LIVER_RIM = "M 202 -4 C 202 -28 180 -40 150 -38 C 118 -34 86 -16 62 4 C 46 18 36 36 40 48";

export type OpenSharkProps = {
  cx: number;
  cy: number;
  scale: number;
  /** 0..1 the gold ring on the organ. */
  lit?: number;
  /** 0..1 the organ's colour going one step paler. */
  pale?: number;
  /** Linear size of the pale outline, relative to the real liver; 1 = no outline. */
  ghostScale?: number;
  /** 0..1 fleck density: 1 = dense, 0 = thin. */
  flecks?: number;
  /** Scene seconds; with `work` the animal gives with the water instead of hanging still. */
  t?: number;
  /** 0..1 the animal working: the trunk flexes, the body breathes, blood moves. */
  work?: number;
  /** 0..1 how hard it swims: the same wave the closed rig runs, through the opened body. */
  swim?: number;
};

/**
 * The opened animal: the approved cut-away, with the liver the only organ it
 * points at. The pale ghost that grows from the organ is the same shape, the
 * same centre and the same lobes, so the real liver stays inside it, unchanged,
 * all the way out: the pale organ is a liver that size, never a loop around one.
 */
export const OpenShark: React.FC<OpenSharkProps> = ({ cx, cy, scale, lit = 1, pale = 0, ghostScale = 1, flecks = 1, t = 0, work = 0, swim = 0 }) => {
  const c = useTokens();
  const id = cleanId(useId());
  const x = cx + LX * scale;
  const y = cy + LY * scale;
  const w = cu(work);
  const amp = cu(swim);
  const breath = Math.sin(t * 1.85);
  const flex = Math.sin(t * 2.05 + 0.5);
  const base = mix(ANATOMY.liverLit, ANATOMY.cell, 0.55 * cu(pale));
  const shade = mix(ANATOMY.liverShade, ANATOMY.cell, 0.35 * cu(pale));
  const at = (k: number): string => `translate(${f1(x)} ${f1(y)}) scale(${k}) translate(${-LX} ${-LY})`;
  const gk = scale * Math.max(1, ghostScale);
  const n = Math.round(3 + 12 * cu(flecks));
  // the cutaway runs its wave off the frame, in its own units; the liver sits in
  // the rigid front third, so it follows that wave by its own centre and never
  // slides against the wall it belongs to
  const tt = useCurrentFrame() / 30;
  const ride = waveAt(LX, tt, amp) * scale;
  // the body gives with the water: a shallow flex at the middle, a breath
  // across the rib wall, and the blood running the channel the whole time
  const hold =
    w > 0.01
      ? `rotate(${(2.2 * w * flex).toFixed(3)} ${f1(cx)} ${f1(cy)}) translate(0 ${(14 * w * flex).toFixed(2)})`
      : undefined;
  return (
    <g transform={hold}>
      <g transform={`translate(0 ${(2.6 * w * breath).toFixed(2)})`}>
        {/* blood is the channel's own grain, carried along the channel: it is
            never drawn outside the band and never enlarged */}
        <SharkCutaway x={cx} y={cy} scale={scale} highlight={null} legacyRear={false} swim={amp} />
      </g>
      {/* the organ it cannot grow to: the same lobed silhouette, filled pale with
          one shade edge, so "a liver this big" reads from the shape. It rides a
          little higher as it grows so it clears the back as well as the belly,
          and the shift goes to nothing as it lands back on the organ. */}
      {ghostScale > 1.02 ? (
        <g transform={`translate(0 ${f1(ride)}) ${at(gk)} translate(0 ${(-11 * (ghostScale - 1)).toFixed(2)})`}>
          <path d={smooth(LIVER)} fill={mix(ANATOMY.liverLit, ANATOMY.cell, 0.58)} opacity={0.26} />
          <clipPath id={`gh${id}`}>
            <path d={smooth(LIVER)} />
          </clipPath>
          {/* one shade edge along its upper rim, exactly as the real organ is
              drawn, so the pale shape carries the liver's own modelling */}
          <g clipPath={`url(#gh${id})`}>
            <path d={LIVER_RIM} fill="none" stroke={mix(ANATOMY.liverShade, ANATOMY.cell, 0.38)} strokeWidth={8} strokeLinecap="round" opacity={0.5} />
          </g>
          <path
            d={smooth(LIVER)}
            fill="none"
            stroke={mix(ANATOMY.liverShade, ANATOMY.cell, 0.6)}
            strokeWidth={4.5 / gk}
            strokeLinejoin="round"
            opacity={0.9}
          />
        </g>
      ) : null}
      <g transform={`translate(0 ${f1(ride)}) ${at(scale)} translate(${f1(LX)} ${f1(LY)}) scale(${(1 + 0.02 * w * Math.sin(t * 2.1)).toFixed(4)}) translate(${-LX} ${-LY})`}>
        {ghostScale > 1.02 ? null : (
          <path d="M 54 42 C 40 48 26 50 10 51" fill="none" stroke={ANATOMY.fleshShade} strokeWidth={13} strokeLinecap="round" />
        )}
        <path d={smooth(LIVER)} fill={base} stroke={shade} strokeWidth={3} strokeLinejoin="round" />
        <path d={LIVER_RIM} fill="none" stroke={shade} strokeWidth={7} opacity={0.75} strokeLinecap="round" />
        <clipPath id={`lv${id}`}>
          <path d={smooth(LIVER)} />
        </clipPath>
        <g clipPath={`url(#lv${id})`} fill={ANATOMY.cell} opacity={0.8}>
          {Array.from({ length: n }, (_, i) => {
            const a = rnd("liver-fleck", i * 2) * Math.PI * 2;
            const r = 0.3 + 0.62 * rnd("liver-fleck", i * 2 + 1);
            return <circle key={i} cx={f1(LX + Math.cos(a) * 56 * r)} cy={f1(LY + Math.sin(a) * 30 * r)} r={f1(2.6 + rnd("liver-fleck", i * 2 + 2) * 1.8)} />;
          })}
        </g>
        {lit > 0.02 ? <path d={smooth(LIVER)} fill="none" stroke={c.sun} strokeWidth={6} strokeLinejoin="round" opacity={cu(lit)} /> : null}
      </g>
    </g>
  );
};

// ------------------------------------------------------------------- the swim

export type ChargeProps = {
  t: number;
  bleed: number;
  cx: number;
  cy: number;
  scale: number;
  /** 0..1 the animal's speed: the streaks lengthen and brighten. */
  speed: number;
};

/** The bill paid in swimming: fast tail, a wake off the caudal, silt rushing past. */
export const ChargeShark: React.FC<ChargeProps> = ({ t, bleed, cx, cy, scale, speed }) => {
  const c = useTokens();
  const s = cu(speed);
  const tx = cx - 496 * scale;
  const ty = cy - 6 * scale;
  return (
    <g>
      {/* the water going past the animal: short silt dashes, left to right */}
      {Array.from({ length: 30 }, (_, i) => {
        const y0 = 320 + rnd("speed", i * 3) * 460;
        const len = (26 + rnd("speed", i * 3 + 1) * 58) * (0.5 + 0.6 * s);
        const x0 = wrap(rnd("speed", i * 3 + 2) * 2300 - t * (130 + 240 * s), 2300) - bleed - 120;
        return (
          <path
            key={i}
            d={`M ${f1(x0)} ${f1(y0)} L ${f1(x0 + len)} ${f1(y0)}`}
            stroke={i % 6 === 0 ? c.snowDim : RIVER.silt}
            strokeWidth={2.4 + rnd("speed", i * 3 + 2) * 1.8}
            strokeLinecap="round"
            opacity={0.1 + 0.18 * s}
            fill="none"
          />
        );
      })}
      <ClosedShark cx={cx} cy={cy} scale={scale} beat={0.5 + 0.5 * s} swim={0.62 + 0.3 * s} body={0.9} tilt={-2} />
      {/* the wake: broken arcs off the caudal, each one shorter than the last */}
      <g fill="none" stroke={RIVER.silt} strokeLinecap="round">
        {[0, 1, 2].map((i) => {
          const d = (i - 1) * 30 * scale;
          const x0 = tx - (2 + i * 20) * scale;
          return (
            <path
              key={i}
              d={`M ${f1(x0)} ${f1(ty + d * 0.9)} Q ${f1(x0 - 22 * scale)} ${f1(ty + d * 1.35)} ${f1(x0 - 32 * scale)} ${f1(ty + d * 1.9)}`}
              strokeWidth={9.5 - i * 1.6}
              opacity={(0.2 + 0.14 * s) * (1 - Math.abs(i - 1.5) * 0.16)}
            />
          );
        })}
      </g>
    </g>
  );
};
