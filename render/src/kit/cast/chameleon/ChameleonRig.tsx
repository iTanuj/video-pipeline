import React from "react";
import { useCurrentFrame } from "remotion";
import { Shaded } from "../../Shaded";
import { useTokens } from "../../PaletteContext";
import { bodyColor, copyColor } from "./ramp";
import { idleLife } from "./life";
import { TurretEye } from "./TurretEye";

export type ChameleonRigProps = {
  /** Scene px. The rig origin is the animal's chest line, so `y` is roughly its middle. */
  x: number;
  y: number;
  /** Scale 1 = a ~875 px nose-to-tail animal. Templates typically pass 0.3-1.0. */
  scale?: number;
  /** Ramp index, 0..3 float: green, yellow, orange, red. */
  hue?: number;
  /** 0..1 brightness channel, blended toward the flare step. Never a new hue. */
  bright?: number;
  /** 0..1: 1 winds the tail into three full turns. */
  tailCurl?: number;
  /** -12..12 degrees of head turn, baked into the head geometry (never a group transform). */
  headYaw?: number;
  /** Mirror the rig about its own centre (the REVERSE side of the glass). */
  flip?: boolean;
  /** How many mirror bounces down this instance is painted (0 = the animal itself). */
  copyIndex?: number;
  /** Idle life: breathing body scale, tail curl, head bob, eye dart, skin shimmer. */
  idle?: boolean;
  /** Idle clock offset: 0 for the animal, a distinct value per copy so no two move together. */
  phase?: number;
  /** Idle amplitude against the house gain: raise it for a subject that is small in frame. */
  life?: number;
  showCrest?: boolean;
  showFlankBand?: boolean;
};

/** Rig-local drawing bounds and centre, so callers can place the animal by its middle. */
export const RIG_BOUNDS = { left: -560, right: 315, top: -252, bottom: 160 } as const;
export const RIG_CX = (RIG_BOUNDS.left + RIG_BOUNDS.right) / 2;
export const RIG_W = RIG_BOUNDS.right - RIG_BOUNDS.left;

/** Arched torso: hip at the tail root, shoulder under the head. Flat, opaque, one shape. */
const BODY =
  "M -206 24 C -218 -46 -182 -120 -122 -156 C -62 -190 24 -192 84 -164 C 134 -140 160 -96 158 -38 L 154 32 C 122 78 40 98 -40 94 C -122 90 -190 74 -206 24 Z";
/** The belly line drawn just inside the lower edge. */
const BELLY = "M -192 52 C -130 84 -34 92 44 84 C 106 78 138 56 150 34";
/** One flank band across the ribs. */
const BAND = "M -84 -164 L -22 -180 L 4 88 L -58 90 Z";

/**
 * Head in profile facing right: snout, a tall casque wedge peaking behind the eye,
 * jaw, gular pouch. The wedge is the silhouette test — a chameleon reads from the
 * peak plus the spiral tail alone.
 */
const headPath = (hx: number, hy: number): string =>
  `M ${312 + hx} ${-34 + hy} C ${300 + hx} ${-60 + hy} ${286 + hx} ${-84 + hy} ${262 + hx} ${-96 + hy} L ${186 + hx} ${-250 + hy} L ${126 + hx} ${-128 + hy} C ${132 + hx} ${-70 + hy} ${146 + hx} ${-20 + hy} ${176 + hx} ${8 + hy} C ${210 + hx} ${40 + hy} ${268 + hx} ${26 + hy} ${300 + hx} ${2 + hy} Z`;

/** Gular (throat) pouch: grows from inside the jaw and bulges down, never a floating peg. */
const gularPath = (hx: number, hy: number): string =>
  `M ${150 + hx} ${-46 + hy} C ${202 + hx} ${-24 + hy} ${238 + hx} ${18 + hy} ${232 + hx} ${56 + hy} C ${226 + hx} ${84 + hy} ${194 + hx} ${92 + hy} ${170 + hx} ${78 + hy} C ${148 + hx} ${62 + hy} ${140 + hx} ${16 + hy} ${150 + hx} ${-46 + hy} Z`;

/** The mouth: one hard line from the snout back along the jaw. */
const mouthPath = (hx: number, hy: number): string => `M ${304 + hx} ${-34 + hy} L ${200 + hx} ${-8 + hy}`;

/** One two-toed mitten foot: a slab with a notch cut into the toe end. */
const footPath = (fx: number, fy: number): string =>
  `M ${fx - 26} ${fy - 34} L ${fx + 20} ${fy - 34} Q ${fx + 30} ${fy - 8} ${fx + 34} ${fy + 24} L ${fx + 10} ${fy + 30} L ${fx} ${fy + 4} L ${fx - 10} ${fy + 30} L ${fx - 30} ${fy + 22} Q ${fx - 30} ${fy - 8} ${fx - 26} ${fy - 34} Z`;

/** Four feet hanging below the belly line so all four read in silhouette. */
const FEET: readonly [number, number][] = [
  [-180, 100],
  [-100, 122],
  [12, 124],
  [100, 102],
];

/** Nine points exactly on the arched back outline, rear to front: the crest spans these. */
const CREST_SPINE: readonly [number, number][] = [
  [-191, -79],
  [-166, -119],
  [-139, -144],
  [-108, -163],
  [-73, -176],
  [-30, -183],
  [14, -182],
  [60, -173],
  [108, -150],
];

/** 9 sawtooth triangles along the back, drawn behind the body so only the peaks show. */
const crestPath = (flick: number): string => {
  const first = CREST_SPINE[0] as [number, number];
  let d = `M ${first[0]} ${first[1]}`;
  for (let i = 1; i < CREST_SPINE.length; i++) {
    const [x, y] = CREST_SPINE[i] as [number, number];
    const h = (46 - Math.abs(i - 4) * 3.2) * flick;
    const lean = -16 - i * 1.6;
    d += ` L ${(x + lean).toFixed(1)} ${(y - h).toFixed(1)} L ${x} ${y}`;
  }
  return `${d} L ${first[0]} ${first[1]} Z`;
};

/**
 * Tapered spiral tail: a centre line winding `turns` times while its radius shrinks,
 * offset by a shrinking normal on both sides so the ribbon keeps real thickness
 * without a stroke. Built entirely from the props (curl + sway).
 */
const tailPath = (curl: number, sway: number): string => {
  const c = curl < 0 ? 0 : curl > 1 ? 1 : curl;
  const turns = 1.5 + 1.5 * c;
  const cx = -336;
  const cy = 30;
  const r0 = 200;
  const r1 = 22;
  const N = 64;
  const outer: string[] = [];
  const inner: string[] = [];
  for (let i = 0; i <= N; i++) {
    const t = i / N;
    const a = t * turns * Math.PI * 2 + (sway * Math.PI) / 180;
    const r = r0 + (r1 - r0) * t;
    const w = 28 + (7 - 28) * t;
    const co = Math.cos(a);
    const si = Math.sin(a);
    const px = cx + co * r;
    const py = cy + si * r;
    outer.push(`${(px + co * w).toFixed(1)} ${(py + si * w).toFixed(1)}`);
    inner.push(`${(px - co * w).toFixed(1)} ${(py - si * w).toFixed(1)}`);
  }
  return `M ${outer.join(" L ")} L ${inner.reverse().join(" L ")} Z`;
};

/**
 * The chameleon: one flat vector rig in profile facing right, drawn from a single
 * `<g>` with no internal group transforms, so a "copy" is literally this same
 * component rendered again with a higher `copyIndex` — same frame, same pose,
 * colour only. Body colour is the ramp stop at `hue`, blended toward the flare
 * step by `bright`, then dimmed by `copyIndex` bounces (see `ramp.ts`).
 */
export const ChameleonRig: React.FC<ChameleonRigProps> = ({
  x,
  y,
  scale = 1,
  hue = 0,
  bright = 0,
  tailCurl = 0.6,
  headYaw = 0,
  flip = false,
  copyIndex = 0,
  idle = true,
  phase = 0,
  life = 1,
  showCrest = true,
  showFlankBand = true,
}) => {
  const c = useTokens();
  const frame = useCurrentFrame();

  // idle life: one shared clock (life.ts). Every offset is a pure frame function,
  // so any two copies agree about the pose; `phase` only shifts each one's beat,
  // which is what keeps the wall copies from breathing in lockstep.
  const life0 = idle ? idleLife(frame, phase, life) : null;
  const sway = life0 ? life0.sway : 0;
  const flick = life0 ? life0.crest : 1;
  const bobX = life0 ? life0.bobX : 0;
  const bobY = life0 ? life0.bobY : 0;
  const puff = life0 ? life0.puff : 1;
  const lean = life0 ? life0.lean : 0;
  const rock = life0 ? life0.rock : 0;
  const lid = life0 ? life0.eyeLid : 0;
  const lift = life0 ? life0.feet : null;

  const body = bodyColor(hue, bright + (life0 ? life0.shimmer : 0), copyIndex);
  const shade = copyColor(body, 1);
  const hx = headYaw * 1.6 + (life0 ? life0.headDx : 0);
  const hy = life0 ? life0.headDy : 0;
  // Mirror about the rig's own centre so a flipped rig stays where it was put.
  const px = flip ? x + 2 * RIG_CX * scale : x;
  const sx = flip ? -scale : scale;
  const curl = (tailCurl < 0 ? 0 : tailCurl > 1 ? 1 : tailCurl) + (life0 ? life0.curl : 0);

  return (
    <g
      transform={`translate(${px} ${y}) translate(${bobX} ${bobY}) rotate(${lean}) scale(${sx * puff} ${scale * puff}) rotate(${rock} 0 155)`}
    >
      {showCrest ? <path d={crestPath(flick)} fill={body} strokeLinejoin="round" /> : null}
      <path d={tailPath(curl, sway)} fill={body} strokeLinejoin="round" />
      <path d={gularPath(hx, hy)} fill={shade} />
      <Shaded d={BODY} base={body} shade={shade} dx={-8} dy={-10} />
      <path d={BELLY} fill="none" stroke={shade} strokeWidth={6} strokeLinecap="round" />
      {showFlankBand ? <path d={BAND} fill={shade} /> : null}
      <Shaded d={headPath(hx, hy)} base={body} shade={shade} dx={-8} dy={-10} />
      <path d={mouthPath(hx, hy)} fill="none" stroke={shade} strokeWidth={6} strokeLinecap="round" />
      {FEET.map(([fx, fy], i) => (
        <Shaded key={`${fx}-${fy}`} d={footPath(fx, fy + (lift ? (lift[i] as number) : 0))} base={body} shade={shade} dx={-6} dy={-7} />
      ))}
      <TurretEye
        x={232 + hx}
        y={-74 + hy}
        r={30}
        az={life0 ? life0.eyeAz : 0}
        lid={lid}
        socket={shade}
        iris={c.cardPaper}
        pupil={c.cardInk}
        lidColor={shade}
      />
    </g>
  );
};
