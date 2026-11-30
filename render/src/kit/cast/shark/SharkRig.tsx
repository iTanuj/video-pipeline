import React, { useId } from "react";
import { useCurrentFrame } from "remotion";
import { Shaded } from "../../Shaded";
import { useTokens } from "../../PaletteContext";
import { cleanId } from "../../util";
import { mix, smooth, warp, waveAt, type Pt } from "./path";
import {
  ANAL_PTS,
  BACK_PTS,
  BELLY_PTS,
  BODY_PTS,
  DORSAL1_PTS,
  DORSAL2_PTS,
  EYE,
  GILL_XS,
  MOUTH,
  PECTORAL_PTS,
  PELVIC_PTS,
  SHARK_BOUNDS,
  SHARK_CX,
  SHARK_H,
  SHARK_W,
  gillPath,
  sharkX,
} from "./shapes";
import { ANATOMY } from "./tone";

export type SharkRigProps = {
  /** Scene px. The rig is centred on its own drawn middle, so this is the animal's middle. */
  x: number;
  y: number;
  /** 1 = a ~945 px nose-to-tail bull shark. */
  scale?: number;
  /** Mirror the animal about its own centre. */
  flip?: boolean;
  /** Swim amplitude 0..1; the wave is a pure function of the frame, so stills are stable. */
  swim?: number;
  /** Lit by the lamp: full body colour and a lit rim. Off: dimmed toward the water. */
  lit?: boolean;
  /** 0..1 the cold draining the colour out: one tone paler, nothing else. */
  pale?: number;
  /**
   * 0..1 a whole-body undulation over the tail wave: the trunk and head give with
   * the stroke instead of holding still. 0 keeps the approved plate untouched.
   */
  body?: number;
};

export { SHARK_BOUNDS, SHARK_CX, SHARK_H, SHARK_W, sharkX };

/** What a body turns when the cold takes the warmth out of it. */
const COLD_GREY = "#9DA9AA";

/** The body outline at a given swim state, shared with `SharkCutaway`. */
export const bodyAt = (t: number, amp: number, body = 0): string => smooth(warpRig(BODY_PTS, t, amp, body));

/**
 * The trunk's own give on top of the tail wave: one slow bend along the whole
 * animal, so the snout and the caudal swing against each other and every point
 * between them trails a little behind its neighbour. At 0 nothing moves, which
 * keeps every approved plate that does not ask for it exactly as it was.
 */
export const trunkAt = (x: number, t: number, body: number): number => {
  if (body <= 0) return 0;
  const u = Math.max(0, Math.min(1, (460 - x) / 900));
  const shape = 0.72 + 0.28 * Math.sin(u * Math.PI);
  return Math.sin(t * 2.15 - u * 2.6) * 42 * body * shape;
};

/** Tail wave + trunk bend, applied to every point of a shape. */
const warpRig = (pts: readonly Pt[], t: number, amp: number, body: number): Pt[] =>
  body <= 0 ? warp(pts, t, amp) : pts.map(([x, y]) => [x, y + waveAt(x, t, amp) + trunkAt(x, t, body)] as Pt);

/**
 * The bull shark: one flat vector rig in profile facing right, built from smooth
 * cubic outlines (see `shapes.ts`). The body, peduncle and both caudal lobes are a
 * single path, so the tail grows out of the animal instead of being glued on.
 * Reads from the silhouette alone: stocky body deepest under the first dorsal,
 * short blunt snout, broad triangular first dorsal, small second dorsal, long
 * pectorals drawn in front of the belly, heterocercal tail, five short gill slits,
 * a small eye and one clipped cream countershade. No gradients, filters or images.
 */
export const SharkRig: React.FC<SharkRigProps> = ({ x, y, scale = 1, flip = false, swim = 0.55, lit = true, pale = 0, body = 0 }) => {
  const c = useTokens();
  const frame = useCurrentFrame();
  const t = frame / 30;
  const amp = Math.max(0, Math.min(1, swim));
  const bod = Math.max(0, Math.min(1, body));
  const id = cleanId(useId());

  // the cold drains the warmth out of a body rather than lighting it up: one
  // step toward a flat grey, apex and all, so the animal still reads as itself
  const p = Math.max(0, Math.min(1, pale));
  const base = mix(lit ? c.fish : mix(c.fish, c.tide, 0.4), COLD_GREY, 0.5 * p);
  const shade = mix(lit ? c.fishShade : mix(c.fishShade, c.trench, 0.45), mix(COLD_GREY, c.abyss, 0.3), 0.5 * p);
  const belly = mix(lit ? ANATOMY.belly : mix(ANATOMY.belly, c.tide, 0.5), mix(COLD_GREY, c.snow, 0.45), 0.35 * p);
  const slit = lit ? c.trench : c.abyss;

  const bodyD = bodyAt(t, amp, bod);
  const bellyLine = smooth(warpRig(BELLY_PTS, t, amp, bod), false);
  const bellyShape = `${bellyLine} L -332 46 L 440 460 Z`;
  const px = flip ? x + 2 * SHARK_CX * scale : x;
  const sx = flip ? -scale : scale;
  // the head's own give: the trunk bend at the nose, so the eye, the mouth and
  // the gills ride whatever the body under them is doing
  const hy = trunkAt(EYE.x, t, bod);

  return (
    <g transform={`translate(${px} ${y}) scale(${sx} ${scale})`}>
      <clipPath id={`skb${id}`}>
        <path d={bodyD} />
      </clipPath>

      {/* fins behind the body: their roots sit inside it, only the blades show */}
      <Shaded d={smooth(warpRig(DORSAL1_PTS, t, amp, bod))} base={base} shade={shade} dx={-10} dy={-12} />
      <path d={smooth(warpRig(DORSAL2_PTS, t, amp, bod))} fill={shade} />
      <path d={smooth(warpRig(ANAL_PTS, t, amp, bod))} fill={shade} />
      <path d={smooth(warpRig(PELVIC_PTS, t, amp, bod))} fill={shade} />

      {/* body, peduncle and caudal: one shape, one shade step */}
      <Shaded d={bodyD} base={base} shade={shade} dx={-9} dy={-12} />

      {/* one cream countershade, clipped to the silhouette, no seam line */}
      <g clipPath={`url(#skb${id})`}>
        <path d={bellyShape} fill={belly} />
        {lit ? (
          <path d={smooth(warpRig(BACK_PTS, t, amp, bod), false)} fill="none" stroke={c.fishRim} strokeWidth={4} opacity={0.3} />
        ) : null}
      </g>

      {/* five short gill slits, slanting aft, all ahead of the pectoral */}
      {GILL_XS.map((gx) => (
        <path
          key={gx}
          d={gillPath(gx)}
          transform={`translate(0 ${trunkAt(gx, t, bod).toFixed(2)})`}
          fill="none"
          stroke={slit}
          strokeWidth={8}
          strokeLinecap="round"
          opacity={0.85}
        />
      ))}

      {/* small eye with one catchlight, then the closed mouth line */}
      <circle cx={EYE.x} cy={EYE.y + hy} r={EYE.r} fill={slit} />
      <circle cx={EYE.x - 3} cy={EYE.y - 3.4 + hy} r={3.2} fill={c.snow} />
      <path d={MOUTH} transform={`translate(0 ${trunkAt(416, t, bod).toFixed(2)})`} fill="none" stroke={slit} strokeWidth={6} strokeLinecap="round" />

      {/* pectoral last: attached at the flank and in front of the belly */}
      <Shaded
        d={smooth(warpRig(PECTORAL_PTS, t, amp, bod))}
        base={shade}
        shade={mix(shade, c.abyss, 0.4)}
        dx={-8}
        dy={-10}
      />
    </g>
  );
};
