import React from "react";
import { useCurrentFrame, useVideoConfig } from "remotion";
import { ReactionBubble } from "../kit/ReactionBubble";
import { Stage } from "../kit/Stage";
import { useTokens } from "../kit/PaletteContext";
import { easeOut, prog } from "../kit/util";
import type { DiverMood } from "../kit/Mascot";
import { ChameleonRig, RIG_CX } from "../kit/cast/chameleon/ChameleonRig";
import { Gauge } from "../kit/cast/chameleon/Gauge";
import { copyColor, rampColor } from "../kit/cast/chameleon/ramp";

export type MirrorSplitProps = {
  sceneId?: string;
  split?: "vertical" | "diagonal" | "diagonal_glass";
  left?: "wall" | "near";
  hue?: number;
  bright?: number;
  /** Which c-n shade the returned copy uses (1 = exactly one bounce). */
  copyStep?: number;
  /** Scene-local seconds the arrow lands; null draws no arrow at all. */
  arrowAt?: number | null;
  /**
   * Where the returning arm lands: "floor" (the bounce falls off him onto the
   * ground) or "flank" (it comes back to his own skin, leaving a one-shade-dimmer
   * patch on the flank — S05's "weaker copy" beat).
   */
  arrowTarget?: "floor" | "flank";
  /** Brightness both panels reach on the same frame; null = no flare. */
  flare?: number | null;
  gaugePinned?: boolean;
  keeper?: "none" | "bubble";
  keeperMood?: DiverMood;
  /** One-frame camera punch on landing, in px. */
  punch?: number;
};

/**
 * `mirror_split`: a hard split plate. One side is the mirror drawn as an empty
 * quad, the other is the animal. The arrow leaves the skin and comes back one
 * bounce dimmer; on the stall beat both panels step brighter on the same frame,
 * so the near and far sides can never disagree about the instant.
 *
 * The seam is placed from the animal's own footprint: he is always given a clear
 * margin on his side of the glass, so the seam can never cut through his casque or
 * his tail (the stage-6 defect). On a diagonal the seam leans away from him.
 */
export const MirrorSplit: React.FC<MirrorSplitProps> = ({
  split = "vertical",
  left = "wall",
  hue = 0,
  bright = 0,
  copyStep = 1,
  arrowAt = null,
  arrowTarget = "floor",
  flare = null,
  gaugePinned = false,
  keeper = "none",
  keeperMood = "calm",
  punch = 0,
}) => {
  const frame = useCurrentFrame();
  const { fps, durationInFrames } = useVideoConfig();
  const c = useTokens();

  const diag = split !== "vertical";
  const glass = split === "diagonal_glass";
  const animalLeft = left === "near";

  // The landing beat: the arrow's arrival, or the flare, whichever the scene passes.
  const beatAt = arrowAt ?? flare;
  const f0 = beatAt === null ? 0 : Math.round(beatAt * fps);
  const land = beatAt === null ? 0 : prog(frame, f0, f0 + 6, easeOut);
  const kick = beatAt === null ? 0 : Math.max(0, Math.min(1, 1 - (frame - f0) / 10));
  const px = Math.sin(frame * 3.1) * punch * kick;

  // Both panels step up on the SAME frame (brief L19: "flares on the same frame").
  const fk = flare === null ? 0 : prog(frame, Math.round(flare * fps), Math.round(flare * fps) + 5, easeOut);
  const litBright = Math.min(1, bright + (1 - bright) * fk);
  const body = rampColor(hue);
  const copyBody = copyColor(body, copyStep);

  // The rig is ~875 px wide at scale 1, so the split is laid out from his footprint:
  // he takes the smaller scale, his centre is pushed away from the seam, and the
  // seam is then placed in the remaining margin with room to spare. The scale leaves
  // room for his full idle stroke: a swaying animal that clips the frame edge reads
  // as a framing error, not as life.
  const s = diag ? 0.55 : 0.5;
  const aCx = diag ? (animalLeft ? 275 : 775) : animalLeft ? 258 : 805;
  const aCy = 860;

  // seam geometry: vertical is a straight line; diagonal leans 120px over the frame
  const SEAM_TOP = 110;
  const SEAM_BOT = 1810;
  const lean = 120;
  const seamTopX = diag ? (animalLeft ? 760 : 320) : 540;
  const seamBotX = diag ? seamTopX - lean : 540;
  /** Seam x at a given y, so the arrow can land exactly on the glass. */
  const seamAt = (y: number): number => seamTopX + ((y - SEAM_TOP) / (SEAM_BOT - SEAM_TOP)) * (seamBotX - seamTopX);

  // the returned copy stands past the seam, below his feet, so the silhouettes
  // never merge into one blob (C5) and the near copy never brightens above him.
  // On a diagonal the seam leans, so the copy is pushed further out and pulled a
  // step smaller: its whole footprint (tail included) stays on the far side of
  // the glass instead of being cut by it (the stage-6 defect).
  const copyS = diag ? s * 0.6 : s * 0.72;
  const copyCx = animalLeft ? aCx + (diag ? 610 : 470) : aCx - (diag ? 610 : 470);
  const copyCy = aCy + 300;

  // the arrow: out of his flank to the glass, then back — either to the ground
  // (the copy falls off him) or to his own flank, one shade down (S05)
  const ax = aCx + (animalLeft ? 150 : -150) * s;
  const ay = aCy - 60;
  const bendY = 1010;
  const bendX = seamAt(bendY) + (animalLeft ? -26 : 26);
  const onFlank = arrowTarget === "flank";
  // On the flank the head has to land on bare skin: his tail spiral sits at the rear of
  // the body, so an arrow aimed at the body's edge disappears into the spiral. Aim one
  // body-length forward and a little high, where the flank band is empty.
  const tipX = onFlank ? aCx + (animalLeft ? -60 : 60) : bendX + (animalLeft ? -150 : 150);
  const tipY = onFlank ? aCy - 60 : bendY + 150;
  // the head points along the arm it arrives on, so a return to the flank does not
  // leave a floor-arrow head aimed at nothing
  const tipDeg = (Math.atan2(tipY - bendY, tipX - bendX) * 180) / Math.PI;

  // The gauge keeps its own berth at the TOP of the empty panel: he fills the lower
  // half of his side, so the top corner is the only slot clear of casque and tail.
  const gaugeX = animalLeft ? 150 : 930;
  const gaugeY = 400;
  const gaugeW = 130;
  const gaugeH = 400;

  // The plane half of the frame, as a path: straight for a vertical split, leaning
  // for a diagonal. The animal's half is the trench step on the other side.
  const planePath = diag
    ? `M ${seamTopX} ${SEAM_TOP} L 0 ${SEAM_TOP} L 0 ${SEAM_BOT} L ${seamBotX} ${SEAM_BOT} Z`
    : `M 0 0 L 540 0 L 540 1920 L 0 1920 Z`;
  const airPath = diag
    ? `M ${seamTopX} ${SEAM_TOP} L 1080 ${SEAM_TOP} L 1080 ${SEAM_BOT} L ${seamBotX} ${SEAM_BOT} Z`
    : `M 540 0 L 1080 0 L 1080 1920 L 540 1920 Z`;

  return (
    <Stage>
      <g transform={`translate(${px} 0)`}>
        {/* the plane (empty graphite, no shapes at all) and the air on his side */}
        <rect x={0} y={0} width={1080} height={1920} fill={c.abyss} />
        <path d={airPath} fill={c.trench} />
        <path d={planePath} fill={c.abyss} />
        <line
          x1={seamTopX}
          y1={SEAM_TOP}
          x2={seamBotX}
          y2={SEAM_BOT}
          stroke={c.tide}
          strokeWidth={glass ? 16 : 10}
          strokeLinecap="round"
        />
        {/* one lit lip along the seam: enough to read as an edge, never a glow */}
        <line
          x1={seamTopX - (glass ? 18 : 1)}
          y1={SEAM_TOP}
          x2={seamBotX - (glass ? 18 : 1)}
          y2={SEAM_BOT}
          stroke={c.beamMid}
          strokeWidth={glass ? 6 : 3}
          opacity={glass ? 0.45 : 0.3}
          strokeLinecap="round"
        />

        {/* the animal: the one rig, his own hue, flaring with the beat. He is the whole
            picture on this plate — no second body, no widget, two flat halves — so his
            idle is driven at a longer stroke than the crowded beats get. */}
        <ChameleonRig x={aCx - RIG_CX * s} y={aCy} scale={s} hue={hue} bright={litBright} tailCurl={0.6} headYaw={animalLeft ? 7 : -7} life={2} />

        {/* the returned copy: same rig, exactly `copyStep` bounces down, never flaring */}
        {flare !== null ? (
          <g opacity={prog(frame, Math.round(flare * fps), Math.round(flare * fps) + 4)}>
            <ChameleonRig
              x={copyCx - RIG_CX * copyS}
              y={copyCy}
              scale={copyS}
              hue={hue}
              bright={bright}
              copyIndex={copyStep}
              tailCurl={0.6}
              headYaw={animalLeft ? -7 : 7}
              showFlankBand={false}
              life={2}
            />
          </g>
        ) : null}

        {/* the arrow: one thin line out of the skin, one line back to the flank, dimmer.
            Nothing is drawn until the arrow actually leaves: a zero-length dash with a
            round cap paints a dot on the ground, which reads as grit on the plate. */}
        {arrowAt !== null && land > 0.001 ? (
          <g>
            <path d={`M ${ax} ${ay} L ${bendX} ${bendY}`} fill="none" stroke={copyBody} strokeWidth={13} strokeLinecap="round" pathLength={1} strokeDasharray={`${land} 1`} />
            <path
              d={`M ${bendX} ${bendY} L ${tipX} ${tipY}`}
              fill="none"
              stroke={copyColor(body, copyStep + 1)}
              strokeWidth={13}
              strokeLinecap="round"
              pathLength={1}
              strokeDasharray={`${Math.max(0, (land - 0.55) / 0.45)} 1`}
            />
            {land > 0.97 ? (
              onFlank ? (
                <path
                  d={`M ${tipX} ${tipY} l -54 -20 l 4 40 Z`}
                  fill={copyColor(body, copyStep + 1)}
                  stroke={c.abyss}
                  strokeWidth={5}
                  transform={`rotate(${tipDeg} ${tipX} ${tipY})`}
                />
              ) : (
                <path
                  d={`M ${tipX} ${tipY} l ${animalLeft ? 30 : -30} -8 l ${animalLeft ? -8 : 8} 32 Z`}
                  fill={copyColor(body, copyStep + 1)}
                />
              )
            ) : null}
            {/* where it lands: on the ground the bounce leaves one dimmer patch of his
                own colour, so the returning arm ends on something instead of in mid-air;
                on his flank it leaves the same patch on the skin — the copy is weaker
                where it touched him */}
            {land > 0.9 ? (
              onFlank ? (
                <ellipse
                  cx={tipX}
                  cy={tipY + 30}
                  rx={48}
                  ry={26}
                  fill={copyColor(body, copyStep + 2)}
                  opacity={Math.min(1, (land - 0.9) / 0.1)}
                />
              ) : (
                <g opacity={Math.min(1, (land - 0.9) / 0.1)}>
                  <line x1={0} y1={tipY + 24} x2={1080} y2={tipY + 24} stroke={c.tide} strokeWidth={9} opacity={0.6} />
                  <ellipse cx={tipX} cy={tipY + 16} rx={72} ry={17} fill={copyColor(body, copyStep + 1)} />
                </g>
              )
            ) : null}
            {land > 0.45 && land < 0.95 ? <circle cx={bendX} cy={bendY} r={22 * (1 - Math.abs(land - 0.7) * 3)} fill={c.beamMid} /> : null}
          </g>
        ) : null}

        {/* the gauge on the stall beat, in its own berth: pinned at the top of travel */}
        {gaugePinned || flare !== null ? <Gauge x={gaugeX} y={gaugeY} w={gaugeW} h={gaugeH} pinned={gaugePinned} value={fk} tick={5} /> : null}
      </g>
      {keeper === "bubble" ? (
        <ReactionBubble x={856} y={330} size={220} mood={keeperMood} at={0.35} dur={Math.max(0.9, durationInFrames / fps - 0.75)} tail="right" />
      ) : null}
    </Stage>
  );
};
