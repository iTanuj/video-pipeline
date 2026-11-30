import React from "react";
import { useCurrentFrame, useVideoConfig } from "remotion";
import { ReactionBubble } from "../kit/ReactionBubble";
import { Stage, camera } from "../kit/Stage";
import { useTokens } from "../kit/PaletteContext";
import { easeInOut, easePop, lerp, prog } from "../kit/util";
import type { DiverMood } from "../kit/Mascot";
import { ChameleonRig, RIG_CX } from "../kit/cast/chameleon/ChameleonRig";
import { copyScale } from "../kit/cast/chameleon/ramp";
import { KeeperFace } from "../kit/cast/chameleon/scene";

export type CopyFanProps = {
  sceneId?: string;
  hue?: number;
  bright?: number;
  /** How many copies stand against the walls. Capped at 5 (the brief caps the fan). */
  copies?: number;
  /** Scene-local seconds every copy lands on the same frame. */
  bloomAt?: number;
  /** Fan out toward the corners, each step further off and smaller. */
  recede?: boolean;
  /** How far the fan is deployed at scene start and end. */
  pull?: [number, number];
  keeper?: "none" | "bubble";
  keeperMood?: DiverMood;
  /**
   * Where the keeper reads from. "corner" is the old cut-in bubble at the upper
   * right; "lid" puts his face pressed at the top edge of the box, looking down at
   * the crowd, with the bubble beside it (S07: he is outside, against the lid).
   */
  keeperAt?: "corner" | "lid";
};

/** Receding fan slots, in reading order: three walls first, then the two nearer corners. */
const SLOTS: readonly { x: number; y: number; flip: boolean }[] = [
  { x: 0.82, y: 0.26, flip: true },
  { x: 0.5, y: 0.2, flip: false },
  { x: 0.16, y: 0.28, flip: false },
  { x: 0.84, y: 0.66, flip: true },
  { x: 0.14, y: 0.7, flip: false },
];

/**
 * The bloom fan is laid out in absolute centres, not fractions: his rig is ~500px
 * wide at copy scale, so three copies across one row would collide. Two sit on the
 * far wall with a clear gap and the third drops into the gap between them and him.
 */
const LANDED: readonly { x: number; y: number; flip: boolean }[] = [
  { x: 300, y: 570, flip: true },
  { x: 782, y: 600, flip: false },
  { x: 606, y: 862, flip: true },
  { x: 208, y: 906, flip: false },
  { x: 892, y: 880, flip: true },
];

/**
 * `copy_fan`: the crowd that never argues back. n instances of ONE `ChameleonRig`,
 * all landed on one frame, each one bounce dimmer and one step smaller, plus the
 * animal himself full strength in front. `recede` turns it into the end-of-film
 * fan where each copy is a step further off toward the corners.
 */
export const CopyFan: React.FC<CopyFanProps> = ({
  hue = 0,
  bright = 0,
  copies = 3,
  bloomAt = 0,
  recede = false,
  pull = [1, 1],
  keeper = "none",
  keeperMood = "calm",
  keeperAt = "corner",
}) => {
  const frame = useCurrentFrame();
  const { fps, durationInFrames } = useVideoConfig();
  const c = useTokens();
  const u = frame / Math.max(1, durationInFrames - 1);

  const n = Math.max(0, Math.min(5, Math.round(copies)));
  const f0 = Math.round(bloomAt * fps);
  // Every copy arrives on the same frame: one clock for the whole crowd (brief:
  // "every copy must be a <use> of one <g> on the same frame"). Only the idle
  // phases are staggered, which the brief asks for by name.
  const bloom = prog(frame, f0, f0 + 7, easePop);
  const deploy = lerp(pull[0] as number, pull[1] as number, easeInOut(u));

  const baseCx = 540;
  const baseCy = recede ? 800 : 1060;
  const s = recede ? 0.5 : 0.56;
  const spread = deploy * 1.24;

  return (
    <Stage>
      <g transform={camera(1, 540, 900)}>
        {/* the copies: staggered breath phases so no two ever move together */}
        {Array.from({ length: n }, (_, i) => {
          const k = i + 1;
          const on = prog(frame, f0 + i, f0 + i + 7, easePop);
          if (on <= 0.01) return null;
          const slot = recede ? SLOTS[i]! : LANDED[i]!;
          const cs = s * copyScale(k) * (recede ? 0.94 : 1.02);
          const x = recede ? baseCx + (slot.x - 0.5) * 940 * spread : slot.x;
          const y = recede ? baseCy + (slot.y - 0.45) * 1180 * spread : slot.y;
          return <ChameleonRig key={`copy-${k}`} x={x - RIG_CX * cs} y={y} scale={cs * Math.min(1, on)} hue={hue} bright={bright} copyIndex={k} flip={slot.flip} tailCurl={0.62} headYaw={0} phase={k * 0.37} />;
        })}

        {/* him: full strength, front and centre, the only one with his own hue undimmed */}
        <ChameleonRig x={baseCx - RIG_CX * s} y={baseCy + 150} scale={s} hue={hue} bright={bright} tailCurl={0.58} headYaw={4} />

        {/* the bloom ring, gone the moment the copies are up */}
        {bloom > 0 && bloom < 1 ? (
          <circle cx={baseCx} cy={baseCy + 40} r={lerp(120, 640, bloom)} fill="none" stroke={c.beamMid} strokeWidth={18 * (1 - bloom)} opacity={0.65 * (1 - bloom)} />
        ) : null}
      </g>
      {keeper === "bubble" ? (
        <g>
          {/* "lid": the keeper is outside the box with his face pressed to the top
              edge, so the bubble belongs beside him at the edge, not floating in the
              corner of the room (S07). The beat still is taken BEAT_MARGIN after
              `bloomAt`, so the bubble has to be up BEFORE the bloom, not after it,
              or the still misses it. */}
          {keeperAt === "lid" ? <KeeperFace x={648} y={252} scale={0.62} mood={keeperMood} look={[0.2, 0.8]} /> : null}
          <ReactionBubble
            x={keeperAt === "lid" ? 400 : 856}
            y={330}
            size={220}
            mood={keeperMood}
            at={Math.max(0.2, bloomAt - 0.35)}
            dur={Math.max(0.9, durationInFrames / fps - 0.8)}
            tail="right"
          />
        </g>
      ) : null}
    </Stage>
  );
};
