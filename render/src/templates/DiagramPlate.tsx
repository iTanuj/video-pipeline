import React from "react";
import { useCurrentFrame, useVideoConfig } from "remotion";
import { Stage } from "../kit/Stage";
import { useTokens } from "../kit/PaletteContext";
import { easeInOut, lerp, prog } from "../kit/util";
import { ChameleonRig } from "../kit/cast/chameleon/ChameleonRig";
import { rigX } from "../kit/cast/chameleon/scene";

export type DiagramPlateProps = {
  sceneId?: string;
  /** "contest" = two facing off; "ladder" = a crossed-out rank ladder between them. */
  kind?: "contest" | "ladder";
  hue?: number;
  /** A horizontal value band across the plate, splitting the two ranks. */
  band?: "none" | "horizontal";
  /** Scene-local seconds he steps forward; null = both hold ground. */
  stepAt?: number | null;
  /** Scene-local seconds the ladder is crossed out; null = never crossed. */
  crossAt?: number | null;
};

const PLATE = { x: 80, y: 420, w: 920, h: 980 };
const FOOT = 160;
/** The `ladder` floor: both animals stand on this one line, in the plate's lower rank. */
const FLOOR = 1320;
/** The band edge for `ladder`: the rank step the crossed-out ladder stands on. */
const BAND_Y = 960;
/**
 * `contest` is a face-off across the WHOLE frame: a 920 px plate cannot hold two full
 * bodies at a size that reads, so the field is bled to the frame edges and the pair is
 * scaled to the frame instead — both bodies whole, a 40 px margin each side, the pair
 * centred in the safe area above the caption. One scale and one floor for both, so the
 * standoff is fair.
 */
const CONTEST_S = 0.54;
const CONTEST_FLOOR = 1056;
const CONTEST_HIS = [280, 298] as [number, number];
const CONTEST_OTHER_X = 800;
/** `ladder`: both ranks on one plate, the ladder in the upper one. Same frame margin. */
const LADDER_S = 0.55;
const LADDER_HIS_X = 282;
const LADDER_COPY_X = 798;
/** The rank ladder: two rails and seven rungs, feet on the band edge, head in the upper rank. */
const RAIL_AX = 470;
const RAIL_BX = 610;
const RAIL_TOP = 440;
const RUNG_Y = [496, 560, 624, 688, 752, 816, 880];

/**
 * `diagram_plate`: the OUT diagram. The same chameleon path with no crest and no
 * flank band, so it reads as a diagram of him rather than the animal again
 * (brief: "OUT diagrams reuse the chameleon path"). `contest` sets him stepping
 * forward at the other; `ladder` puts a rank ladder above both of them and
 * crosses it out on one frame. No numerals, no labels, ever.
 *
 * Both plates are locked cameras over a flat field, so the two bodies are the only
 * movers on screen: they carry the idle life at a longer stroke than the crowded
 * beats get (and a copy shares his clock, because it is the same instant).
 *
 * Every floor is a full-width slab with square ends, so no rule can read as a
 * free-floating bar or a slider control, and each animal stands on a drawn edge.
 */
export const DiagramPlate: React.FC<DiagramPlateProps> = ({ kind = "contest", hue = 3, band = "none", stepAt = null, crossAt = null }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const c = useTokens();

  const fStep = stepAt === null ? 0 : Math.round(stepAt * fps);
  const step = stepAt === null ? 0 : prog(frame, fStep, fStep + 14, easeInOut);

  const fCross = crossAt === null ? 0 : Math.round(crossAt * fps);
  // the brief crosses the ladder out ON ONE FRAME: a hard stop, never a draw-on that
  // would leave a yellow Λ standing over the rungs halfway through the beat
  const cross = crossAt === null || frame < fCross ? 0 : 1;

  const contest = kind === "contest";
  // one floor for both of them, facing each other with a clear nose gap: he steps
  // forward toward the other, the other holds its ground
  const S = contest ? CONTEST_S : LADDER_S;
  const floorY = contest ? CONTEST_FLOOR : FLOOR;
  const hisCx = contest ? lerp(CONTEST_HIS[0], CONTEST_HIS[1], step) : LADDER_HIS_X;
  const copyCx = contest ? CONTEST_OTHER_X : LADDER_COPY_X;
  const hisCy = floorY - FOOT * S;
  const copyCy = floorY - FOOT * S;

  const ruleX = PLATE.x + 40;
  const ruleW = PLATE.w - 80;

  return (
    <Stage>
      {contest ? (
        <g>
          {/* the rank field, bled to the frame edges: no card, no rim */}
          <rect x={0} y={0} width={1080} height={CONTEST_FLOOR} fill={c.trench} />
          <rect x={0} y={CONTEST_FLOOR - 5} width={1080} height={11} fill={c.muted} opacity={0.45} />
        </g>
      ) : (
        <g>
          {/* the plate: one value step off the ground, no rim, no card */}
          <rect x={PLATE.x + 10} y={PLATE.y + 12} width={PLATE.w} height={PLATE.h} rx={28} fill={c.abyss} />
          <rect x={PLATE.x} y={PLATE.y} width={PLATE.w} height={PLATE.h} rx={28} fill={c.trench} />

          {/* the rank step: one hard rule across the plate, and the line the ladder's
              feet land on, so the upper rank reads as a place and not as empty ground */}
          {band === "horizontal" ? <rect x={ruleX} y={BAND_Y - 5} width={ruleW} height={10} fill={c.tide} /> : null}

          {/* the floor: full plate width, square ends, exactly under both sets of feet */}
          <rect x={ruleX} y={FLOOR - 5} width={ruleW} height={11} fill={c.muted} opacity={0.45} />
        </g>
      )}

      {/* him: the brighter one, crest and band off so this is a diagram, not the animal */}
      <ChameleonRig
        x={rigX(hisCx, S)}
        y={hisCy}
        scale={S}
        hue={hue}
        bright={kind === "contest" ? 0.55 : 0}
        tailCurl={0.5}
        headYaw={6}
        showCrest={false}
        showFlankBand={false}
        life={1.25}
      />

      {/* the other one: facing him, one bounce dimmer, holding the same instant — a
          reflected copy shares the animal's clock, never a phase of its own */}
      <ChameleonRig
        x={rigX(copyCx, S)}
        y={copyCy}
        scale={S}
        hue={hue}
        copyIndex={1}
        flip
        tailCurl={0.5}
        headYaw={6}
        showCrest={false}
        showFlankBand={false}
        life={1.25}
      />

      {/* the rank ladder: two rails and seven rungs standing free in the upper rank,
          then one accent cross over the ladder only — never over either animal */}
      {contest ? null : (
        <g>
          <line x1={RAIL_AX} y1={RAIL_TOP} x2={RAIL_AX} y2={BAND_Y} stroke={c.muted} strokeWidth={24} strokeLinecap="square" opacity={0.6} />
          <line x1={RAIL_BX} y1={RAIL_TOP} x2={RAIL_BX} y2={BAND_Y} stroke={c.muted} strokeWidth={24} strokeLinecap="square" opacity={0.6} />
          {RUNG_Y.map((y, i) => (
            <line key={i} x1={RAIL_AX} y1={y} x2={RAIL_BX} y2={y} stroke={c.muted} strokeWidth={19} strokeLinecap="round" opacity={0.6} />
          ))}
          {cross > 0 ? (
            <g stroke={c.sun} strokeWidth={24} strokeLinecap="square" fill="none">
              <line x1={RAIL_AX - 22} y1={BAND_Y} x2={RAIL_BX + 22} y2={RAIL_TOP} />
              <line x1={RAIL_BX + 22} y1={BAND_Y} x2={RAIL_AX - 22} y2={RAIL_TOP} />
            </g>
          ) : null}
        </g>
      )}

      {/* no trail marks: the step forward is the animal's own move plus his brighter
          value, so the beat reads without inventing a diagram glyph around him */}
    </Stage>
  );
};
