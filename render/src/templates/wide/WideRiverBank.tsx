import React from "react";
import { useCurrentFrame, useVideoConfig } from "remotion";
import { BankContent } from "../../kit/landscape/Bank";
import { Camera, type Framing } from "../../kit/landscape/Camera";
import { RIVER } from "../../kit/landscape/tone";
import { WideStage } from "../../kit/landscape/WideStage";
import { prog } from "../../kit/util";

export type WideRiverBankProps = {
  sceneId?: string;
  /** Every setup is a camera framing over the one approved bank drawing. */
  setup?: "bank_wide" | "bank_lamp" | "bank_water" | "bank_dark";
  lamp?: "on" | "off";
  shark?: "released" | "gone";
  front?: "none" | "far";
  card?: string;
  /** Scene-local seconds. */
  enterAt?: number | null;
  seeAt?: number | null;
  standAt?: number | null;
  closeAt?: number | null;
  climbAt?: number | null;
  offAt?: number | null;
  cardAt?: number | null;
};

/** Linear, so a beat keeps its speed instead of spending it in the first third. */
const LIN = (x: number) => x;

/**
 * One table per setup. Every number here is a distance the camera or the mascot
 * actually covers across the scene: the gate measures the frame, so a beat that
 * eases to a stop a second in is a still frame for the rest of the shot.
 */
type Setup = {
  shot: Framing;
  /** World px the camera travels right, linearly, over the whole scene. */
  pan: number;
  /** World px you wade forward, and when it starts and ends. */
  wade: number;
  wadeAt: number | null;
  wadeLen: number;
  /** World px the animal swims away from your hands. */
  travel: number;
  /** Beam aim and reach, from -> to, linear over the whole scene. */
  aim: [number, number];
  reach: [number, number];
};

const SETUP: Record<NonNullable<WideRiverBankProps["setup"]>, Setup> = {
  // S02: it leaves your hands and crosses the frame; the camera follows, so the
  // crossing reads as distance covered rather than a bigger drawing. The swim is
  // long and quick enough to keep moving under the gate's subject sample.
  bank_wide: {
    shot: { cx: 860, cy: 540, zoom: 1 },
    pan: 180,
    wade: 0,
    wadeAt: null,
    wadeLen: 0,
    travel: 1560,
    aim: [104, 104],
    reach: [470, 470],
  },
  // S40: camera pinned. You wade a long way right with the lamp while the cone
  // sweeps a wide arc — from the near water under your feet out to nearly level
  // with the cold band at 1530 — so the shot is never frozen.
  bank_lamp: {
    shot: { cx: 760, cy: 520, zoom: 0.92 },
    pan: 0,
    wade: 420,
    wadeAt: 0.26,
    wadeLen: 3.6,
    travel: 0,
    aim: [132, 101],
    reach: [470, 800],
  },
  // S41: you wade forward to the spot, the cone swinging down with you and
  // steadying at its metre while the rings spread where each step landed.
  bank_water: {
    shot: { cx: 1000, cy: 565, zoom: 1.05 },
    pan: 220,
    wade: 520,
    wadeAt: 0.1,
    wadeLen: 3.5,
    travel: 0,
    aim: [120, 99],
    reach: [486, 420],
  },
  // S48: the exit. You climb out and click the lamp off; the river steps down
  // to dusk and stays readable.
  bank_dark: {
    shot: { cx: 760, cy: 470, zoom: 1.15 },
    pan: 96,
    wade: 0,
    wadeAt: null,
    wadeLen: 0,
    travel: 0,
    aim: [102.4, 102.4],
    reach: [482, 482],
  },
};

/**
 * `WideRiverBank`: the approved bank plate under a camera. The mascot stands
 * waist-deep on the shallow bed, the lamp reaches out over the water, and the
 * states the script needs (shark released, front far out, lamp out, card) all
 * come from props so the same drawing carries the opening, the search and the exit.
 */
export const WideRiverBank: React.FC<WideRiverBankProps> = ({
  setup = "bank_wide",
  lamp = "on",
  shark = "gone",
  front = "none",
  card = "",
  enterAt = null,
  standAt = null,
  closeAt = null,
  climbAt = null,
  offAt = null,
  cardAt = null,
}) => {
  const frame = useCurrentFrame();
  const { durationInFrames } = useVideoConfig();
  const last = Math.max(1, durationInFrames - 1);
  const cfg = SETUP[setup];

  const travel = shark === "released" ? cfg.travel : 0;
  // the pan runs the whole scene, start to last frame, at one speed
  const pan = prog(frame, 0, last, LIN) * cfg.pan;
  const shot = cfg.shot;
  // "stand": you wade in on that anchor, and the cone settles with you
  const wadeAt = standAt ?? cfg.wadeAt;

  const aim = cfg.aim[0] + (cfg.aim[1] - cfg.aim[0]) * prog(frame, 0, last, LIN);
  const reach = cfg.reach[0] + (cfg.reach[1] - cfg.reach[0]) * prog(frame, 0, last, LIN);
  // the framing is computed here, frame by frame, so the pan is one constant
  // speed for the whole scene instead of an eased move that dies midway
  const cam: Framing = { cx: shot.cx + pan, cy: shot.cy, zoom: shot.zoom };

  return (
    <WideStage bg={RIVER.skyHigh}>
      <Camera from={cam} bleed={420} drift={3} seed={`bank${setup}`}>
        <BankContent
          lamp={lamp}
          shark={shark === "released" ? "in" : "gone"}
          releaseAt={shark === "released" ? enterAt : null}
          armsAt={shark === "released" && enterAt !== null ? enterAt + 1.6 : climbAt}
          climbAt={climbAt === null ? null : climbAt + 0.2}
          offAt={offAt}
          ringAt={setup === "bank_water" ? closeAt : null}
          ringX={setup === "bank_water" ? 500 + cfg.wade : 1180}
          front={front}
          sharkScale={setup === "bank_wide" ? 0.74 : 0.9}
          sharkCx={setup === "bank_wide" ? 560 : 1060}
          sharkTravel={travel}
          sharkHoldY={setup === "bank_wide" ? 452 : 470}
          sharkWaterY={setup === "bank_wide" ? 516 : 530}
          dropLen={0.95}
          swimLen={3.4}
          wade={cfg.wade}
          wadeAt={wadeAt}
          wadeLen={cfg.wadeLen}
          card={card}
          cardAt={cardAt}
          cardX={setup === "bank_dark" ? 790 : 960}
          aim={aim}
          swing={Math.max(-20, Math.min(20, aim - 102.4))}
          range={reach}
          spread={7.4}
          beamBehind={setup === "bank_wide"}
          waterLife={1}
          bleed={420}
        />
      </Camera>
    </WideStage>
  );
};
