import React from "react";
import { useCurrentFrame, useVideoConfig } from "remotion";
import { ReactionBubble } from "../kit/ReactionBubble";
import { Stage, camera } from "../kit/Stage";
import { useTokens } from "../kit/PaletteContext";
import { easeInOut, easeOut, easePop, lerp, prog } from "../kit/util";
import type { DiverMood } from "../kit/Mascot";
import { BoxTop } from "../kit/cast/chameleon/BoxTop";
import { ChameleonRig, RIG_CX, RIG_W } from "../kit/cast/chameleon/ChameleonRig";
import { copyScale } from "../kit/cast/chameleon/ramp";
import { KeeperFace, Swatch, rigX } from "../kit/cast/chameleon/scene";

export type BoxTopdownProps = {
  sceneId?: string;
  /** Ramp index of the animal and of every copy: 0 green, 1 yellow, 2 orange, 3 red. */
  hue?: number;
  /** Brightness channel, separate from hue (0..1 blended toward the flare step). */
  bright?: number;
  /** Wall copies, each one bounce dimmer and one step further off. Capped at 5. */
  copies?: number;
  /** Box height as a fraction of the frame height; the four top-down beats differ by this. */
  boxHeight?: number;
  overlay?: "swatch" | "copies" | "ring" | "none";
  /** Scene-local seconds the overlay lands. */
  overlayAt?: number;
  keeper?: "none" | "lid" | "over" | "off" | "bubble";
  keeperMood?: DiverMood;
  /** Subject scale about the whole pull-away. */
  scale?: [number, number];
  /** Scene-local seconds the pull-away starts. */
  pullAt?: number;
  /** Camera push about the subject. */
  zoom?: [number, number];
  /** Scene-local seconds the keeper clicks the box off (only read by keeper "off"). */
  offAt?: number;
};

/** Wall slots in reading order: the copies stand against the four mirror walls. */
const SLOTS: readonly { x: number; y: number; flip: boolean }[] = [
  { x: 0.87, y: 0.24, flip: true },
  { x: 0.13, y: 0.26, flip: false },
  { x: 0.5, y: 0.84, flip: true },
  { x: 0.88, y: 0.62, flip: false },
  { x: 0.12, y: 0.6, flip: true },
];

/**
 * `box_topdown`: the POV looking straight down into the box. A graphite floor
 * between four mirror walls, the animal small in the middle, the wall copies one
 * bounce dimmer each, and one overlay (the expected-silver swatch, the ring, the
 * copies). Box height is a prop so the four top-down beats never read as one shot.
 */
export const BoxTopdown: React.FC<BoxTopdownProps> = ({
  hue = 0,
  bright = 0,
  copies = 0,
  boxHeight = 0.55,
  overlay = "none",
  overlayAt = 0,
  keeper = "none",
  keeperMood = "calm",
  scale = [1, 1],
  pullAt = 0,
  zoom = [1, 1],
  offAt = 1.2,
}) => {
  const frame = useCurrentFrame();
  const { fps, durationInFrames } = useVideoConfig();
  const c = useTokens();
  const u = frame / Math.max(1, durationInFrames - 1);

  // The box is centred in the safe content band: its top can never rise into the
  // Shorts UI dead zone (y160) and its bottom can never reach the LOW caption block
  // (y1370). Height still comes from `boxHeight`, so the four top-down beats differ.
  const w = 1080;
  const boxY = 850;
  const h = Math.min(1040, Math.max(700, Math.round(520 + boxHeight * 460)));
  const wall = Math.min(w, h) * 0.11;
  const floorX = 0 + wall;
  const floorY = boxY - h / 2 + wall;
  const floorW = w - wall * 2;
  const floorH = h - wall * 2;

  const n = Math.max(0, Math.min(5, Math.round(copies)));
  // The pull finishes inside its own scene: a pull that outlives the scene never lands.
  const pullA = Math.round(pullAt * fps);
  const sPull = lerp(scale[0] as number, scale[1] as number, prog(frame, pullA, Math.max(pullA + 1, durationInFrames - 1), easeInOut));
  // The rig is ~875 px wide at scale 1 and the floor is 1080 minus two walls, so the
  // animal and the wall copies are sized from the floor, never from the frame: no copy
  // may bleed over a wall slab.
  //
  // Three readings of one box, so the four top-down beats never look alike:
  //  - alone (`swatch`): no copies, he IS the picture, so he is sized to the floor.
  //  - ringed (the loneliness beat): he starts big and pulls back, but never below
  //    READ_FLOOR - 0.46 puts his 875 px rig at 402 px, the last size that reads on a
  //    phone. A ring around a speck frames nothing.
  //  - group (the copies beats): he stays small and the wall copies carry the frame.
  const READ_FLOOR = 0.46;
  const fit = floorW / RIG_W;
  const ringed = overlay === "ring";
  const alone = overlay === "swatch" && n === 0;
  const cap = ringed ? Math.min(0.62, fit * 0.7) : alone ? Math.min(0.72, fit * 0.78) : Math.min(0.5, fit * 0.34);
  const base = ringed ? Math.max(READ_FLOOR, Math.min(cap, sPull)) : cap * sPull;
  // half his drawn width: the ring beat measures its highlight from him, not from the box
  const hw = (RIG_W * base) / 2;
  const z = lerp(zoom[0] as number, zoom[1] as number, easeInOut(u));

  const overlayF = Math.round(overlayAt * fps);  const overlayK = prog(frame, overlayF, overlayF + 8, easePop);
  const swFlash = prog(frame, overlayF, overlayF + 10, easeOut);
  const copiesOn = overlay === "copies" ? overlayK : 1;
  const ax = 540;
  // his bounds run top -252 / bottom +160, so +46*scale centres him; the ring beat sits
  // a hair lower so the near-wall copies are not crowded onto his nose
  const ay = ringed ? boxY + 58 : alone ? boxY + 46 * base : boxY + 40;
  // the ring hugs his whole drawn width and sits on the middle of the animal as drawn
  // (his bounds run -252..+160, so his visual middle is 46*base above his anchor), never
  // on the anchor point: a ring centred on Y lets the body drift high inside it
  const ringCy = ay - 46 * base;
  const ringR = Math.min(hw * 1.16 + 10, Math.min(ringCy - floorY, floorY + floorH - ringCy) - 40);

  // keeper "off": three frames to black at `offAt`, then hold black (house ending)
  const f0 = Math.round(offAt * fps);
  const black = keeper === "off" ? prog(frame, f0, f0 + 3, (x) => x) : 0;

  // A top-down view can only show the keeper's FACE, and any full figure peering over
  // the far wall would push his head into the Shorts UI dead zone above y160 (the box
  // top already sits at y266). So "over" / "off" show him as a reaction bubble at the
  // lid, which is the brief's other sanctioned keeper read; "lid" gets the face pressed
  // to the sealed lid, drawn after the box so the lid hides his feet.

  return (
    <Stage>
      <g transform={camera(z, ax, ay)}>
        <BoxTop x={540} y={boxY} w={w} h={h} open={keeper === "lid" ? 0 : 1} />

        {/* overlay: the loneliness ring (L21). It is a pool of light on the floor: drawn
            before the copies so the wall reflections occlude it like a real floor mark,
            and sized from him, so it frames his whole body and never a speck. */}
        {ringed ? (
          <g opacity={overlayK}>
            <circle cx={ax} cy={ringCy} r={ringR} fill={c.beamMid} opacity={0.06} />
            <circle cx={ax} cy={ringCy} r={ringR} fill="none" stroke={c.beamMid} strokeWidth={14} />
            <circle cx={ax} cy={ringCy} r={ringR + 34} fill="none" stroke={c.beamMid} strokeWidth={5} opacity={0.55} />
          </g>
        ) : null}

        {/* wall copies, each the same rig one bounce dimmer and one step further off */}
        {n > 0
          ? SLOTS.slice(0, n).map((slot, i) => {
            const k = i + 1;
            // the ring beat is a portrait of him, so its copies stay small
            const cs = base * copyScale(k) * (ringed ? 0.7 : 1.15);
            // keep every copy wholly on the graphite floor: a tail spiral bleeding over a
            // mirror wall reads as a decal, not a reflection
            const half = 445 * cs;
            const x = Math.min(floorX + floorW - half, Math.max(floorX + half, floorX + floorW * slot.x));
            const y = floorY + floorH * slot.y;
            return <ChameleonRig key={`copy-${k}`} x={x - RIG_CX * cs} y={y} scale={cs} hue={hue} bright={bright} copyIndex={k} flip={slot.flip} tailCurl={0.62} headYaw={0} phase={k * 0.37} />;
          })
          : null}

        {/* the animal itself: one rig, his own hue, never dimmed */}
        <ChameleonRig x={rigX(ax, base)} y={ay} scale={base} hue={hue} bright={bright} tailCurl={0.62} headYaw={5} />

        {/* overlay: the flat silver swatch everyone expects (L02). It is in the frame for
            the whole beat - "you'd expect silver" needs the silver visible, not a reveal
            at the cut - and flashes a "look here" ring when the word lands. */}
        {overlay === "swatch" ? (
          <g>
            <Swatch x={floorX + 52} y={floorY + 20} size={148} k={0} hue={hue} />
            {frame >= overlayF && swFlash < 1 ? (
              <circle cx={floorX + 52 + 74} cy={floorY + 20 + 74} r={lerp(112, 244, swFlash)} fill="none" stroke={c.beamMid} strokeWidth={10 * (1 - swFlash)} opacity={0.8} />
            ) : null}
          </g>
        ) : null}

        {/* overlay: the copies arriving on one frame, all lit (L17, L24) */}
        {overlay === "copies" && copiesOn < 1 ? (
          <g opacity={1 - copiesOn}>
            <circle cx={ax} cy={ay} r={lerp(200, 520, copiesOn)} fill="none" stroke={c.beamMid} strokeWidth={16 * (1 - copiesOn)} opacity={0.7} />
          </g>
        ) : null}

        {/* the keeper pressed to the lid (drawn after the box so the lid hides his feet) */}
        {keeper === "lid" ? <KeeperFace x={540} y={boxY - h / 2 - 40} scale={0.52} mood={keeperMood} look={[0, 0.8]} /> : null}
      </g>
      {keeper === "bubble" || keeper === "over" || keeper === "off" ? (
        <ReactionBubble x={856} y={330} size={220} mood={keeperMood} at={keeper === "off" ? 0 : 0.35} dur={Math.max(0.9, durationInFrames / fps - 0.75)} tail="right" />
      ) : null}
      {black > 0 ? <rect x={0} y={0} width={1080} height={1920} fill="#000000" opacity={black} /> : null}
    </Stage>
  );
};
