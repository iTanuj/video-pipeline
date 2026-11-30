import React, { useId } from "react";
import { Mascot, type DiverMood } from "../../Mascot";
import { useTokens } from "../../PaletteContext";
import { cleanId } from "../../util";
import type { WindowShape } from "../../Window";
import { RIG_CX } from "./ChameleonRig";
import { rampColor } from "./ramp";

// Shared scene furniture for the stage-6b templates: the ramp clock, the window
// table, the corner swatch and the keeper (a face at the lid, or a backlit
// silhouette). Nothing here draws the chameleon, a copy, a gauge or a box — those
// are the 6a pieces and are imported, never re-drawn.

/** One ramp step: lands at `at` scene-local seconds, hard frame, no interpolation. */
export type HueStep = { at: number; from: number; to: number };

/**
 * The ramp index at scene time `t`. Colour changes are CUTS on the spoken word
 * (brief: "colour changes are hue→hue on a hard frame"), so this never blends
 * between two stops — it returns the settled stop for the moment.
 */
export const hueNow = (t: number, from = 0, to = 0, at = 0, steps: HueStep[] = []): number => {
  if (steps.length === 0) return t >= at ? to : from;
  let v = steps[0]!.from;
  for (const s of steps) if (t >= s.at) v = s.to;
  return v;
};

/** Window names used by the storyboard, mapped to the kit's window shapes (brief: windows table). */
export const WINDOWS: Record<string, WindowShape> = {
  rrect_wide: { kind: "rrect", x: 60, y: 500, w: 960, h: 760, rx: 90 },
  circle_macro: { kind: "circle", cx: 330, cy: 780, r: 300 },
  ellipse_tall: { kind: "ellipse", cx: 790, cy: 880, rx: 240, ry: 640 },
  // h ends at 1360 so the rim clears the LOW caption block (top 1370)
  rrect_left: { kind: "rrect", x: 60, y: 620, w: 580, h: 740, rx: 70 },
  circle_small: { kind: "circle", cx: 820, cy: 700, r: 240 },
  // the brief's band 900-1500 ran through the LOW caption block (y1370-1560), so the
  // band is lifted to end at 1360 and the caption reads on clean ground below it
  band_arc: { kind: "rrect", x: 60, y: 800, w: 960, h: 560, rx: 46 },
  rrect_portrait: { kind: "rrect", x: 90, y: 420, w: 900, h: 1080, rx: 80 },
  // a WIDE low ellipse, high enough that a 1.3 push still ends above the LOW caption
  // block (y1370): bottom = 900 + 300*1.3 = 1290. Distinct from the two circles.
  ellipse_low: { kind: "ellipse", cx: 540, cy: 900, rx: 420, ry: 300 },
  rrect_narrow: { kind: "rrect", x: 300, y: 300, w: 480, h: 1260, rx: 60 },
  full: { kind: "full" },
};

/** Place a rig by its drawn centre x (the rig's own origin is off-centre). */
export const rigX = (centreX: number, scale = 1): number => centreX - RIG_CX * scale;

/** Unknown window names fall back to the wide rrect: a prop typo must never crash a scene. */
export const windowOf = (name?: string): WindowShape => WINDOWS[name ?? ""] ?? (WINDOWS.rrect_wide as WindowShape);

/** The keeper's face, bareheaded and prop-less (brief: "Mascot, prop none, bareheaded"). */
export const KeeperFace: React.FC<{ x: number; y: number; scale?: number; mood?: DiverMood; look?: [number, number] }> = ({
  x,
  y,
  scale = 0.5,
  mood = "calm",
  look = [0, -0.35],
}) => <Mascot x={x} y={y} scale={scale} mood={mood} look={look} holdLight={false} prop={{ kind: "none" }} outfit={{ helmet: null, accessory: "none" }} />;

/**
 * The keeper on the REVERSE side: a backlit silhouette at the far rim. The brief
 * forbids face detail and a bubble there, so this is the coat block plus the disc
 * head from the thumbnail test, one value, with a hard rim line toward the light.
 */
export const KeeperSilhouette: React.FC<{ x: number; y: number; scale?: number }> = ({ x, y, scale = 1 }) => {
  const c = useTokens();
  // A pictogram bust, one flat value. The head disc OVERLAPS the shoulder slab (no
  // neck gap, no bun knob): a head floating above a narrow neck reads as a door
  // knocker, and a flared skirt reads as a mushroom. Wide square shoulders + a head
  // one third their width is the read that survives at 0.42.
  return (
    <g transform={`translate(${x} ${y}) scale(${scale})`}>
      <path d="M -132 10 L -132 -118 Q -132 -160 -84 -164 L 84 -164 Q 132 -160 132 -118 L 132 10 Z" fill={c.suitShade} />
      <circle cx={0} cy={-212} r={62} fill={c.suitShade} />
      {/* one hard rim line down the lit side, never a cap over the head */}
      <path d="M 132 -112 L 132 6" fill="none" stroke={c.beamMid} strokeWidth={8} opacity={0.3} strokeLinecap="round" />
      <path d="M 46 -178 A 62 62 0 0 1 46 -246" fill="none" stroke={c.beamMid} strokeWidth={7} opacity={0.26} strokeLinecap="round" />
    </g>
  );
};

/**
 * The corner swatch: the flat silver everyone expects, wiped over with his own
 * ramp colour. `k` is how much of the flip has happened (0 = still silver,
 * 1 = his colour); the templates animate it, the palette does the rest.
 */
export const Swatch: React.FC<{ x: number; y: number; size?: number; k?: number; hue?: number }> = ({ x, y, size = 148, k = 0, hue = 0 }) => {
  const c = useTokens();
  const id = cleanId(useId());
  const kk = k < 0 ? 0 : k > 1 ? 1 : k;
  return (
    <g>
      <rect x={x + 6} y={y + 6} width={size} height={size} rx={24} fill={c.tide} />
      <rect x={x} y={y} width={size} height={size} rx={24} fill={c.muted} />
      <clipPath id={`sw${id}`}>
        <rect x={x} y={y + size * (1 - kk)} width={size} height={Math.max(0.01, size * kk)} />
      </clipPath>
      <g clipPath={`url(#sw${id})`}>
        <rect x={x} y={y} width={size} height={size} rx={24} fill={rampColor(hue)} />
      </g>
      <rect x={x} y={y} width={size} height={size} rx={24} fill="none" stroke={c.cardInk} strokeWidth={6} opacity={0.4} />
    </g>
  );
};
