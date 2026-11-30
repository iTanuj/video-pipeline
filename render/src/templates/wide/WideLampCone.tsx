import React from "react";
import { useCurrentFrame, useVideoConfig } from "remotion";
import { LampDrawing } from "../../kit/landscape/Lamp";
import { RIVER } from "../../kit/landscape/tone";
import { WideStage } from "../../kit/landscape/WideStage";
import { prog } from "../../kit/util";

export type WideLampConeProps = {
  sceneId?: string;
  /** The full cone, or the split plate where the lamp's half is measured against the fin's. */
  setup?: "cone_sweep" | "split_lamp";
  /** How far the lamp reaches: never further than its metre. */
  reach?: "meter" | "near";
  /** Whether the beam sweeps the water or the frame is split. */
  beam?: "steady" | "split";
  /** Where the fin is. It is never inside the cone. */
  fin?: "none" | "far";
  /** Scene-local seconds; null means the beat is absent. */
  metreAt?: number | null;
  sweepAt?: number | null;
  finAt?: number | null;
  plainAt?: number | null;
  blankAt?: number | null;
};

/** Linear, so a beat keeps its speed instead of spending it in the first third. */
const LIN = (x: number) => x;

type Setup = {
  /** Pinned framing of the drawn plate: a centre, at zoom 1. */
  shot: { cx: number; cy: number };
  /** Beam aim at the start of the sweep and at its far end, in degrees past straight across. */
  aim: [number, number];
  /** Beam reach before it draws in, and at its one metre. */
  range: [number, number];
  /** The fin: where its root starts and ends in world px, and its blade height. */
  fin: { x0: number; x1: number; height: number };
};

/** Blade height: tall enough to carry the right of the frame, short enough to be a fin. */
const FIN_H = 210;
/**
 * The fin's root never goes left of this. The blade reaches 40 px left of its
 * root at this height, so the fin stays right of x = 750 in the 1920 frame, clear
 * of the character, in both framings.
 */
const FIN_MIN_ROOT = 800;

const SETUP: Record<NonNullable<WideLampConeProps["setup"]>, Setup> = {
  // S42: camera pinned at (820, 520). The cone draws in to its metre, then sweeps
  // right across the water while you stand still at the left. The fin comes in
  // off the right edge at "follows" and is still well in frame at the cut.
  cone_sweep: {
    shot: { cx: 820, cy: 520 },
    // The cone is only 6.5 degrees wide and both aims are well past straight
    // across (90), so every part of it leaves the lens above the film and drives
    // down into the water; its far end is 150 px under the line, short of the fin.
    aim: [124, 104],
    range: [780, 470],
    // The plate is drawn 140 px right of frame centre, so these roots land at
    // screen 1920 (the nose is already breaking the right edge) and 1400 at the
    // cut: it enters on its anchor and is still crossing when the scene ends.
    fin: { x0: 1780, x1: 1140, height: FIN_H },
  },
  // S46: camera pinned at (960, 520). The fin cuts the right half of the film for
  // the whole scene while the cone on the left gives nothing back and dims.
  split_lamp: {
    shot: { cx: 960, cy: 520 },
    aim: [126, 106],
    range: [620, 460],
    fin: { x0: 920, x1: 1700, height: FIN_H },
  },
};

/**
 * `WideLampCone`: you at the left with the lamp, and the water it cannot reach.
 * The cone ends about halfway across; past that end the frame is only brown.
 * Both setups pin the camera: the frame is one fixed window, so the crossing
 * reads as distance covered instead of a pan.
 * S42 draws the cone in to its metre, then sweeps it right while a fin enters
 * from the right edge and swims left, still in frame at the scene's last frame.
 * S46 is wider: the fin cuts the film across the right half for the whole scene
 * while the lamp's half dims one step. Neither shot puts the animal inside the light.
 */
export const WideLampCone: React.FC<WideLampConeProps> = ({
  setup = "cone_sweep",
  fin = "far",
  metreAt = null,
  sweepAt = null,
  finAt = null,
  plainAt = null,
  blankAt = null,
}) => {
  const frame = useCurrentFrame();
  const { fps, durationInFrames } = useVideoConfig();
  const t = frame / fps;
  const dur = durationInFrames / fps;
  const last = Math.max(1, durationInFrames - 1);
  const cfg = SETUP[setup];

  // The cone draws in, then sweeps from its anchor to the end of the scene. The
  // draw-in is stretched to land exactly on the sweep's anchor, so the beam is
  // never holding still between its two beats.
  const shortenEnd = metreAt === null ? 0 : Math.max(1, Math.round((sweepAt ?? metreAt + 1.1) * fps));
  const shorten = metreAt === null ? null : prog(frame, 0, shortenEnd, LIN);
  const sweep = prog(frame, 0, last, LIN);

  const range = shorten === null ? cfg.range[0] : cfg.range[0] + (cfg.range[1] - cfg.range[0]) * shorten;
  const aim = cfg.aim[0] + (cfg.aim[1] - cfg.aim[0]) * sweep;

  // The fin: S42 enters it half a second before the narration says "follows" and
  // keeps it on screen to the cut; S46 has it on screen from the first frame to
  // the last. It runs at one constant speed and never leaves the frame.
  const finStart = finAt === null ? 0 : Math.max(0, Math.min(finAt - 0.5, dur - 2.0));
  const finRun =
    fin === "none"
      ? null
      : {
          x0: Math.max(FIN_MIN_ROOT, cfg.fin.x0),
          x1: Math.max(FIN_MIN_ROOT, cfg.fin.x1),
          at: finStart,
          len: Math.max(0.4, dur - finStart),
          height: cfg.fin.height,
          cut: 1,
        };

  // "blank to your lamp": the cone gives nothing back, one step down
  const blank = blankAt === null ? 0 : prog(frame, Math.round(blankAt * fps), Math.round((blankAt + 1.1) * fps), LIN);
  // "plain to its skin": the pores light along the flank
  const pores = plainAt === null ? 0 : prog(frame, Math.round(plainAt * fps), Math.round((plainAt + 1.1) * fps), LIN);

  // pinned: one fixed window on the plate, no pan and no zoom
  const tx = 960 - cfg.shot.cx;
  const ty = 540 - cfg.shot.cy;

  return (
    <WideStage bg={RIVER.mudDark}>
      <g transform={`translate(${tx} ${ty})`}>
        <LampDrawing t={t} bleed={560} range={range} aim={aim} blank={blank} shark={null} fin={finRun} pores={pores} breathe={1} flow={1} />
      </g>
    </WideStage>
  );
};
