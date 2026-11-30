// Shared body anatomy for the cut-away scenes: the approved animal with its rear
// organs drawn properly, the walls and water around an opened flank, and the
// organ shapes the close-ups need. Geometry only; every moving mark (grain, salt,
// drops) is a kit substance placed by the template.
import React, { useId } from "react";
import { useCurrentFrame } from "remotion";
import { ANATOMY, bodyAt, SharkCutaway, type SharkOrgan } from "../cast/shark";
import { mix, smooth, waveAt, type Pt } from "../cast/shark/path";
import { useTokens } from "../PaletteContext";
import { cleanId, lerp } from "../util";
import { Specks } from "./Specks";
import { Silt } from "./Substances";
import { RIVER } from "./tone";

/** Where the approved cut-away sits on the wide stage, and its scale. */
export const CUT = { x: 960, y: 540, s: 1.55 } as const;

/** A point in the cut-away's own coordinates, on the wide stage. */
export const cut = (x: number, y: number): readonly [number, number] => [CUT.x + x * CUT.s, CUT.y + y * CUT.s];

/** The swim wave's y offset at a stage x, in stage pixels. Cargo drawn on the stage
 *  (drops leaving a duct) uses this so it rides the same wave as the organs. */
export const swimAt = (x: number, t: number, amp = 0.45): number => waveAt((x - CUT.x) / CUT.s, t, amp) * CUT.s;

/** The blood channel's centreline, in the cut-away's own units, as a function of x. */
export const channelY = (x: number): number => 30 + 13 * Math.sin((x - 10) / 92);

/** Where the liver's pipe opens into the channel, in the cut-away's own units. */
export const LIVER_MOUTH = { x: 16, y: 50 } as const;

/** A grain leaving the liver: inside the organ, through its pipe, into the channel.
 *  k runs 0..1 along the whole path; lane 0..1 is how far along the channel it settles. */
export const liverGrain = (k: number, lane: number): readonly [number, number] => {
  const mx = LIVER_MOUTH.x;
  const my = LIVER_MOUTH.y - 5;
  const tx = mx - 44 - 132 * lane;
  const ty = channelY(tx);
  if (k < 0.32) {
    const u = k / 0.32;
    return [lerp(74, mx, u), lerp(38, my, u)];
  }
  const u = (k - 0.32) / 0.68;
  return [lerp(mx, tx, u), lerp(my, ty, u)];
};

/** Centre of each rear organ, in the cut-away's own units. */
export const REAR_CORE = {
  kidney: { x: -112, y: -6 },
  gland: { x: -208, y: -36 },
} as const;

/** The river outside an opened animal: surface, depth, silt. Flat fills only. */
export const RiverBack: React.FC<{ t?: number; sea?: boolean; silt?: { n: number; speed: number } | null }> = ({
  t = 0,
  sea = false,
  silt = null,
}) => {
  const c = useTokens();
  const top = sea ? mix(c.bio, c.bioDark, 0.35) : c.deep;
  const still = sea ? c.bioDark : c.tide;
  return (
    <g>
      <rect x={-240} y={-200} width={2400} height={1480} fill={sea ? mix(c.bioDark, c.abyss, 0.5) : c.trench} />
      <rect x={-240} y={-200} width={2400} height={196} fill={top} />
      <rect x={-240} y={-200} width={2400} height={44} fill={sea ? mix(c.bio, c.bioLight, 0.3) : RIVER.skyHigh} />
      <rect x={-240} y={-156} width={2400} height={8} fill={RIVER.surfaceLit} />
      <rect x={-240} y={-148} width={2400} height={5} fill={RIVER.surface} />
      <path d="M 250 44 L 940 44 L 1240 1240 L 420 1240 Z" fill={still} opacity={0.12} />
      <Specks n={64} seed="body-water" x0={-120} x1={2040} y0={30} y1={1080} r0={1.4} r1={4.4} color={sea ? c.bioLight : RIVER.siltDim} opacity={0.35} />
      <Specks n={10} seed="body-stones" x0={-120} x1={2040} y0={120} y1={1000} r0={5} r1={12} color={still} opacity={0.5} />
      <Silt n={silt ? silt.n : 20} seed="body-flow" t={t} speed={silt ? silt.speed : 24} y0={50} y1={980} opacity={silt ? (sea ? 0.14 : 0.3) : sea ? 0.1 : 0.22} />
    </g>
  );
};

/** Water an organ floats in for a close-up: flat river (or sea) water, no sky. */
export const BrownWater: React.FC<{ t?: number; seed?: string; surface?: boolean; sea?: boolean }> = ({
  t = 0,
  seed = "brown",
  surface = false,
  sea = false,
}) => {
  const c = useTokens();
  const back = sea ? mix(c.bioDark, c.abyss, 0.5) : RIVER.mudDark;
  const front = sea ? mix(c.bio, c.bioDark, 0.4) : RIVER.mud;
  return (
    <g>
      <rect x={-240} y={-200} width={2400} height={1480} fill={back} />
      <rect x={-240} y={100} width={2400} height={1060} fill={front} />
      <rect x={-240} y={100} width={2400} height={6} fill={sea ? mix(c.bio, c.bioLight, 0.35) : RIVER.mudLit} />
      {surface ? (
        <g>
          <rect x={-240} y={-200} width={2400} height={44} fill={sea ? mix(c.bio, c.bioLight, 0.3) : RIVER.skyHigh} />
          <rect x={-240} y={-156} width={2400} height={8} fill={RIVER.surfaceLit} />
        </g>
      ) : null}
      <Specks n={70} seed={seed} x0={-120} x1={2040} y0={60} y1={1140} r0={2} r1={5.5} color={sea ? c.bioLight : RIVER.siltDim} opacity={0.4} />
      {[190, 420, 660, 880, 1060].map((y, i) => (
        <path
          key={i}
          d={`M -240 ${y} C 260 ${y - 24} 700 ${y + 20} 1160 ${y - 6} C 1540 ${y - 24} 1860 ${y + 12} 2160 ${y - 8}`}
          fill="none"
          stroke={sea ? mix(c.bio, c.bioDark, 0.5) : mix(RIVER.mudLit, RIVER.mud, 0.5)}
          strokeWidth={i % 2 === 0 ? 9 : 6}
          strokeLinecap="round"
          opacity={0.32}
        />
      ))}
      <Specks n={14} seed={`${seed}-stones`} x0={-120} x1={2040} y0={80} y1={1080} r0={8} r1={18} color={sea ? mix(c.bio, c.abyss, 0.35) : mix(RIVER.mudLit, c.tide, 0.45)} opacity={0.7} />
      <Specks n={9} seed={`${seed}-stonecap`} x0={-120} x1={2040} y0={80} y1={1080} r0={12} r1={30} color={sea ? mix(c.bio, c.abyss, 0.55) : mix(RIVER.mudLit, RIVER.mudDark, 0.4)} opacity={0.5} />
      <Silt n={16} seed={`${seed}-flow`} t={t} speed={28} y0={80} y1={1060} opacity={sea ? 0.12 : 0.3} />
    </g>
  );
};

/** A body wall band: pale tissue, cream belly edge, and a few long muscle
 *  curves — a section through an animal, not a plank. */
export const WallBand: React.FC<{ y: number; h: number; skin?: boolean; belly?: "top" | "bottom"; muscle?: number }> = ({
  y,
  h,
  skin = true,
  belly = "top",
  muscle = 3,
}) => {
  const edge = skin ? ANATOMY.belly : ANATOMY.gillTissueShade;
  const deep = belly === "top" ? y + h - 3 : y + 3;
  const inner = belly === "top" ? y + 18 : y + h - 22;
  return (
    <g>
      <rect x={-240} y={y} width={2400} height={h} fill={mix(ANATOMY.gillTissue, ANATOMY.belly, 0.26)} />
      <rect
        x={-240}
        y={belly === "top" ? y + h * 0.34 : y}
        width={2400}
        height={h * 0.66}
        fill={mix(ANATOMY.gillTissue, ANATOMY.fleshShade, 0.14)}
      />
      <Specks
        n={Math.max(8, Math.round(h * 0.22))}
        seed={`wb-${Math.round(y)}-${Math.round(h)}`}
        x0={-120}
        x1={2040}
        y0={y + 10}
        y1={y + h - 12}
        r0={3}
        r1={9}
        color={mix(ANATOMY.fleshShade, ANATOMY.gillTissue, 0.45)}
        opacity={0.3}
      />
      {Array.from({ length: Math.max(0, muscle) }, (_, i) => {
        const my = y + 24 + (i * Math.max(1, h - 48)) / Math.max(1, muscle);
        return (
          <path
            key={i}
            d={`M -240 ${my} C -60 ${my - 7} 180 ${my + 6} 420 ${my - 2} C 660 ${my - 9} 900 ${my + 4} 1140 ${my} C 1380 ${my - 6} 1620 ${my + 5} 1860 ${my - 1} L 2160 ${my}`}
            fill="none"
            stroke={ANATOMY.fleshShade}
            strokeWidth={Math.max(2.5, h * 0.018)}
            opacity={0.35}
            strokeLinecap="round"
          />
        );
      })}
      <rect x={-240} y={belly === "top" ? y : y + h - 18} width={2400} height={18} fill={edge} />
      <rect x={-240} y={inner} width={2400} height={3} fill={ANATOMY.fleshShade} opacity={0.55} />
      <rect x={-240} y={deep} width={2400} height={3} fill={ANATOMY.fleshShade} opacity={0.8} />
    </g>
  );
};

/** A flat kidney: one bean with a hilum notch where its tube leaves, and thick
 *  inner plates — not thin stripes. No ticks, labels or numbers. */
const BEAN: readonly Pt[] = [
  [-0.5, 0.02],
  [-0.46, -0.22],
  [-0.36, -0.32],
  [-0.26, -0.28],
  [-0.16, -0.42],
  [-0.02, -0.48],
  [0.12, -0.42],
  [0.22, -0.46],
  [0.36, -0.36],
  [0.47, -0.2],
  [0.5, 0.02],
  [0.44, 0.26],
  [0.22, 0.34],
  [-0.02, 0.3],
  [-0.26, 0.38],
  [-0.46, 0.26],
];
export const kidneyPath = (w: number, h: number): string => smooth(BEAN.map(([px, py]) => [px * w, py * h] as Pt));

export const KidneyOrgan: React.FC<{
  x: number;
  y: number;
  w: number;
  h: number;
  rot?: number;
  ridges?: number;
  /** Where the tube leaves, as a fraction of w and h. */
  hilum?: readonly [number, number];
  tone?: string;
  shade?: string;
  opacity?: number;
}> = ({ x, y, w, h, rot = 0, ridges = 3, tone = mix(ANATOMY.kidney, ANATOMY.cavity, 0.25), opacity = 1 }) => {
  const id = cleanId(useId());
  const d = kidneyPath(w, h);
  const plate = Math.max(0, Math.min(4, ridges));
  const rib = mix(tone, ANATOMY.cavity, 0.42);
  const lit = mix(tone, ANATOMY.sheet, 0.5);
  const rim = mix(tone, ANATOMY.cavityDeep, 0.35);
  return (
    <g transform={`translate(${x} ${y}) rotate(${rot})`} opacity={opacity}>
      {/* one stepped shadow under the lower edge: the organ sits on the tissue */}
      <path d={d} fill={mix(ANATOMY.cavity, "#000000", 0.25)} transform="translate(3 5)" opacity={0.5} />
      <path d={d} fill={tone} stroke={rim} strokeWidth={3} />
      <clipPath id={`kd${id}`}>
        <path d={d} />
      </clipPath>
      <g clipPath={`url(#kd${id})`}>
        <path
          d={`M ${-w * 0.4} ${-h * 0.24} Q ${-w * 0.08} ${-h * 0.42} ${w * 0.38} ${-h * 0.2}`}
          fill="none"
          stroke={lit}
          strokeWidth={Math.max(4, h * 0.08)}
          strokeLinecap="round"
        />
        {/* two soft inner folds, not stripes */}
        {Array.from({ length: plate - 1 }, (_, i) => {
          const px = (-0.16 + 0.3 * i) * w;
          return (
            <path
              key={i}
              d={`M ${px} ${-h * 0.3} Q ${px + w * 0.06} 0 ${px - w * 0.02} ${h * 0.3}`}
              fill="none"
              stroke={rib}
              strokeWidth={Math.max(4, h * 0.055)}
              strokeLinecap="round"
              opacity={0.75}
            />
          );
        })}
      </g>
    </g>
  );
};

/** The rectal gland: one compact pale mass with a lobed left edge and a short
 *  outlet at its right. One fill, one shade step, two clefts — no labels. */
const GLAND_PTS: readonly Pt[] = [
  [0.46, -0.28],
  [0.26, -0.4],
  [0.02, -0.44],
  [-0.18, -0.38],
  [-0.34, -0.34],
  [-0.38, -0.2],
  [-0.3, -0.1],
  [-0.4, 0.02],
  [-0.32, 0.14],
  [-0.38, 0.28],
  [-0.24, 0.36],
  [-0.02, 0.4],
  [0.2, 0.42],
  [0.36, 0.32],
  [0.46, 0.1],
];
export const GlandOrgan: React.FC<{
  x: number;
  y: number;
  w: number;
  h: number;
  rot?: number;
  tone?: string;
  shade?: string;
  opacity?: number;
}> = ({ x, y, w, h, rot = 0, tone = mix(ANATOMY.gland, ANATOMY.belly, 0.42), shade = mix(ANATOMY.glandShade, ANATOMY.fleshShade, 0.3), opacity = 1 }) => {
  const d = smooth(GLAND_PTS.map(([px, py]) => [px * w, py * h] as Pt));
  const lit = mix(tone, "#FFFDF6", 0.3);
  const at = (pts: readonly (readonly [number, number])[]): Pt[] => pts.map(([px, py]) => [px * w, py * h] as Pt);
  // three rounded lobes of unequal size: the overlapping rims are what make it
  // read as a gland rather than a smooth pad.
  const lobes: readonly (readonly [number, number, number, number])[] = [
    [0.12, 0.04, 0.36, 0.4],
    [-0.14, -0.18, 0.26, 0.23],
    [-0.12, 0.24, 0.24, 0.21],
  ];
  return (
    <g transform={`translate(${x} ${y}) rotate(${rot})`} opacity={opacity}>
      <path d={d} fill={tone} stroke={shade} strokeWidth={6} strokeLinejoin="round" />
      {lobes.map(([cx, cy, rx, ry], i) => (
        <g key={i}>
          <ellipse cx={cx * w} cy={cy * h} rx={rx * w} ry={ry * h} fill={tone} stroke={mix(tone, shade, 0.42)} strokeWidth={2} opacity={0.99} />
        </g>
      ))}
      <path
        d={smooth(at([[-0.3, -0.24], [-0.1, -0.36], [0.14, -0.34], [0.34, -0.26]]), false)}
        fill="none"
        stroke={lit}
        strokeWidth={Math.max(5, h * 0.05)}
        strokeLinecap="round"
        opacity={0.5}
      />
      <path d={smooth(at([[0.22, 0.18], [0.34, 0.24], [0.42, 0.34]]), false)} fill="none" stroke={shade} strokeWidth={5} opacity={0.4} strokeLinecap="round" />
    </g>
  );
};

/** The one vent: a slit cut into the belly surface, no raised rim. */
export const VentMouth: React.FC<{ x: number; y: number; r?: number }> = ({ x, y, r = 9 }) => (
  <g transform={`translate(${x} ${y})`}>
    <path d={`M ${-r * 1.7} 0 Q 0 ${r * 0.22} ${r * 1.7} 0`} fill="none" stroke={ANATOMY.cavityDeep} strokeWidth={r * 0.34} strokeLinecap="round" />
  </g>
);

/** A duct you can see inside: wall, dark bore, and a flared opening at the mouth. */
export const Tube: React.FC<{
  d: string;
  w: number;
  bore?: number;
  mouth?: readonly [number, number];
  tone?: string;
  opacity?: number;
  /** A thin light line along the top of the wall; off for ducts inside the body. */
  lit?: boolean;
}> = ({ d, w, bore = 8, mouth, tone = ANATOMY.kidneyShade, opacity = 1, lit = true }) => {
  return (
    <g opacity={opacity}>
      <path d={d} fill="none" stroke={tone} strokeWidth={w} strokeLinecap="round" />
      {w - bore > 2 ? <path d={d} fill="none" stroke={mix(tone, ANATOMY.cavityDeep, 0.62)} strokeWidth={w - bore} strokeLinecap="round" /> : null}
      {lit ? (
        <path d={d} fill="none" stroke={mix(tone, ANATOMY.sheet, 0.35)} strokeWidth={Math.max(1.5, w * 0.12)} strokeLinecap="round" opacity={0.55} />
      ) : null}
      {mouth ? (
        <g transform={`translate(${mouth[0]} ${mouth[1]})`}>
          {/* a flat flared opening: the duct ends, it does not grow a knob */}
          <ellipse rx={w * 0.56} ry={w * 0.3} fill={tone} />
          {bore > 0 ? (
            <g>
              <ellipse rx={w * 0.38} ry={w * 0.19} fill={mix(tone, ANATOMY.cavity, 0.5)} />
              <ellipse rx={Math.max(2, bore * 0.5)} ry={Math.max(1.5, bore * 0.26)} fill={ANATOMY.cavityDeep} />
            </g>
          ) : null}
          <ellipse rx={w * 0.56} ry={w * 0.3} fill="none" stroke={mix(tone, ANATOMY.sheet, 0.25)} strokeWidth={2} opacity={0.5} />
        </g>
      ) : null}
    </g>
  );
};

// ------------------------------------------------------------------ a duct
const cubicAt = (p: readonly [Pt, Pt, Pt, Pt], k: number): Pt => {
  const u = 1 - k;
  const a = u * u * u;
  const b = 3 * u * u * k;
  const c = 3 * u * k * k;
  const d = k * k * k;
  return [a * p[0][0] + b * p[1][0] + c * p[2][0] + d * p[3][0], a * p[0][1] + b * p[1][1] + c * p[2][1] + d * p[3][1]];
};

/** A duct with a tapering wall and a visible bore: a filled body, not a wire. */
export const Duct: React.FC<{
  pts: readonly [Pt, Pt, Pt, Pt];
  /** Width at the organ, width at the far end. */
  w0: number;
  w1: number;
  /** Bore width at the organ; it narrows to 0.7 of this at the far end. */
  bore: number;
  tone?: string;
  opacity?: number;
}> = ({ pts, w0, w1, bore, tone = ANATOMY.kidneyShade, opacity = 1 }) => {
  const n = 14;
  const wallL: Pt[] = [];
  const wallR: Pt[] = [];
  const boreL: Pt[] = [];
  const boreR: Pt[] = [];
  for (let i = 0; i <= n; i += 1) {
    const k = i / n;
    const p = cubicAt(pts, k);
    const q = cubicAt(pts, Math.min(1, k + 0.02));
    const r = cubicAt(pts, Math.max(0, k - 0.02));
    const dx = q[0] - r[0];
    const dy = q[1] - r[1];
    const len = Math.hypot(dx, dy) || 1;
    const nx = -dy / len;
    const ny = dx / len;
    const hw = (w0 + (w1 - w0) * k) / 2;
    const hb = (bore + (bore * 0.7 - bore) * k) / 2;
    wallL.push([p[0] + nx * hw, p[1] + ny * hw]);
    wallR.push([p[0] - nx * hw, p[1] - ny * hw]);
    boreL.push([p[0] + nx * hb, p[1] + ny * hb]);
    boreR.push([p[0] - nx * hb, p[1] - ny * hb]);
  }
  const poly = (a: Pt[], b: Pt[]): string =>
    `M ${a.map((p) => `${p[0]} ${p[1]}`).join(" L ")} L ${b
      .slice()
      .reverse()
      .map((p) => `${p[0]} ${p[1]}`)
      .join(" L ")} Z`;
  return (
    <g opacity={opacity}>
      <path d={poly(wallL, wallR)} fill={tone} stroke={mix(tone, ANATOMY.cavityDeep, 0.45)} strokeWidth={2} />
      <path d={poly(boreL, boreR)} fill={mix(tone, ANATOMY.cavityDeep, 0.62)} />
    </g>
  );
};

// ------------------------------------------------------------------ rear organs
// The approved cut-away's two plain kidney strips and tiny gland were its weak
// point. This pass draws two flat kidneys with hilums, the pale lobed gland, and
// both tubes running to the one vent. All coordinates are the cut-away's own.
const KIDNEY_A = { x: -118, y: -46, w: 104, h: 32, rot: -7, hilum: [0.46, 0.14] } as const;
const KIDNEY_B = { x: -114, y: -6, w: 92, h: 28, rot: 5, hilum: [0.46, 0.2] } as const;
const GLAND = { x: -208, y: -36, w: 58, h: 32, rot: 0 } as const;
/** Both outlets run to the one vent: the kidney's tube across the cavity, the
 *  gland's duct down its own short run. Control points are the drawing's units. */
const KIDNEY_C = [
  [-80, 4],
  [-116, 24],
  [-146, 34],
  [-168, 38],
] as const;
const GLAND_C = [
  [-184, -18],
  [-184, 16],
  [-178, 30],
  [-168, 38],
] as const;
export const VENT_LOCAL = { x: -168, y: 38 } as const;

const cubic = (
  p: readonly [
    readonly [number, number],
    readonly [number, number],
    readonly [number, number],
    readonly [number, number],
  ],
  k: number,
): readonly [number, number] => {
  const u = 1 - k;
  const a = u * u * u;
  const b = 3 * u * u * k;
  const c = 3 * u * k * k;
  const d = k * k * k;
  return [a * p[0][0] + b * p[1][0] + c * p[2][0] + d * p[3][0], a * p[0][1] + b * p[1][1] + c * p[2][1] + d * p[3][1]];
};

/** A point inside one of the two rear outlets, in the cut-away's own units, k = 0 at the organ. */
export const ductLocal = (which: "kidney" | "gland", k: number): readonly [number, number] =>
  cubic(which === "kidney" ? KIDNEY_C : GLAND_C, k);

/** A point inside one of the two rear outlets, in stage pixels, k = 0 at the organ. */
export const ductPoint = (which: "kidney" | "gland", k: number): readonly [number, number] => {
  const pt = ductLocal(which, k);
  return cut(pt[0], pt[1]);
};

export type RearOrgansProps = {
  /** Kidney tube width in the cut-away's units. */
  kidneyW?: number;
  /** Gland duct width. */
  glandW?: number;
  /** 0 = duct shut (no bore), 1 = open. */
  glandOpen?: number;
  /** 0 = pale gland, 1 = faded into the body's own shade. */
  glandDim?: number;
  kidneyTone?: string;
  /** The swim wave's y offset at a given x: the organs ride the body wall. */
  wave?: (x: number) => number;
};

export const RearOrgans: React.FC<RearOrgansProps> = ({
  kidneyW = 16,
  glandW = 18,
  glandOpen = 1,
  glandDim = 0,
  kidneyTone = mix(ANATOMY.kidney, ANATOMY.cavity, 0.42),
  wave,
}) => {
  const dy = (x: number): number => wave?.(x) ?? 0;
  const ride = (pts: readonly [Pt, Pt, Pt, Pt]): readonly [Pt, Pt, Pt, Pt] =>
    wave
      ? ([0, 1, 2, 3].map((i) => {
          const p = pts[i] ?? pts[0];
          return [p[0], p[1] + dy(p[0])] as Pt;
        }) as unknown as readonly [Pt, Pt, Pt, Pt])
      : pts;
  return (
    <g>
      <g transform={`translate(0 ${dy(KIDNEY_A.x)})`}>
        <KidneyOrgan {...KIDNEY_A} ridges={2} tone={kidneyTone} />
      </g>
      <g transform={`translate(0 ${dy(KIDNEY_B.x)})`}>
        <KidneyOrgan {...KIDNEY_B} ridges={2} tone={kidneyTone} />
      </g>
      <g transform={`translate(0 ${dy(GLAND.x)})`}>
        <GlandOrgan
          {...GLAND}
          tone={glandDim > 0 ? mix(ANATOMY.gland, ANATOMY.cavity, glandDim) : mix(ANATOMY.gland, ANATOMY.belly, 0.42)}
          shade={glandDim > 0 ? mix(ANATOMY.glandShade, ANATOMY.cavity, glandDim) : ANATOMY.glandShade}
        />
      </g>
      <Duct pts={ride(KIDNEY_C)} w0={kidneyW} w1={kidneyW * 0.82} bore={kidneyW * 0.42} tone={mix(ANATOMY.kidneyShade, ANATOMY.cavity, 0.3)} />
      <Duct
        pts={ride(GLAND_C)}
        w0={glandW}
        w1={glandW * (0.62 + 0.3 * glandOpen)}
        bore={9 * glandOpen}
        tone={mix(ANATOMY.glandShade, ANATOMY.cavity, 0.15)}
      />
      <g transform={`translate(0 ${dy(VENT_LOCAL.x)})`}>
        <VentMouth x={VENT_LOCAL.x} y={VENT_LOCAL.y} r={11} />
      </g>
    </g>
  );
};

// ------------------------------------------------------------------- the animal
export type CutawayProps = {
  t?: number;
  /** One flat colour laid over the blood channel (hides the approved grain). */
  channelFill?: string;
  /** Extra width of the blood channel in the cut-away's own units. 0 keeps the approved outline. */
  channelWiden?: number;
  /** Content clipped inside the blood channel, in the cut-away's own units. */
  channelLayer?: React.ReactNode;
  /** Rear organ detail; null keeps the approved drawing untouched. */
  rear?: RearOrgansProps | null;
  /** Content drawn over the organs, in the cut-away's own units, clipped to the body. */
  layer?: React.ReactNode;
  accent?: SharkOrgan | null;
  sea?: boolean;
  /** Swim wave amplitude 0..1: the animal, its cavity and its organs move together. */
  swim?: number;
  /** Blood moving through the channel, in the drawing's units per second. */
  flow?: number;
  /** Seconds for that flow to run down to rest. 0 keeps it steady. */
  slow?: number;
  /** Extra water streaks behind the animal, for water that visibly moves. */
  silt?: { n: number; speed: number } | null;
  /** Water drawn after the river and before the animal, so the animal stays solid. */
  outside?: React.ReactNode;
};

export const Cutaway: React.FC<CutawayProps> = ({
  t = 0,
  channelFill,
  channelWiden,
  channelLayer,
  rear = {},
  layer,
  accent = null,
  sea = false,
  swim = 0,
  flow = 0,
  slow = 0,
  silt = null,
  outside = null,
}) => {
  const tt = useCurrentFrame() / 30;
  const amp = Math.max(0, Math.min(1, swim));
  const wave = amp > 0 ? (x: number) => waveAt(x, tt, amp) : undefined;
  const rearLayer = rear === null ? null : <RearOrgans {...rear} wave={wave} />;
  return (
    <g>
      <RiverBack t={t} sea={sea} silt={silt} />
      {outside}
      <SharkCutaway
        x={CUT.x}
        y={CUT.y}
        scale={CUT.s}
        highlight={accent}
        channelFill={channelFill}
        channelWiden={channelWiden}
        channelLayer={channelLayer}
        layer={rearLayer || layer ? <>{rearLayer}{layer}</> : undefined}
        legacyRear={rear === null}
        swim={amp}
        flow={flow}
        slow={slow}
      />
    </g>
  );
};

/** The cut-away's silhouette, for clipping detail drawn in its own units. */
export const cutawayBody = bodyAt(0, 0);

/** The river's water changing colour, laid under the animal so no fin is ever
 *  washed: the body and its fins paint over it, only the water behind changes. */
export const OutsideTint: React.FC<{ color: string; opacity: number }> = ({ color, opacity }) =>
  opacity <= 0.002 ? null : <rect x={-2400} y={-1600} width={4800} height={3200} fill={color} opacity={opacity} />;
