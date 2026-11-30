import React from "react";
import { useCurrentFrame, useVideoConfig } from "remotion";
import { Camera, mixFraming, type Framing } from "../../kit/landscape/Camera";
import { ColdPlate, glide, type ColdPlateProps, type ColdSetup } from "../../kit/landscape/Cold";
import { RIVER } from "../../kit/landscape/tone";
import { WideStage } from "../../kit/landscape/WideStage";
import { easeInOut, prog } from "../../kit/util";

export type WideColdWaterProps = ColdPlateProps & { sceneId?: string };

/**
 * Where each shot starts and where it arrives.
 *
 * One river section, watched from the bank. The lens moves less than the water
 * does, so the fronts and the animals travel through frame rather than being
 * carried with it: a shot is pinned unless the scene needs a push, and no two
 * consecutive scenes sit at the same distance.
 */
const FROM: Record<ColdSetup, Framing> = {
  front: { cx: 880, cy: 520, zoom: 0.97 },
  lagoon_fill: { cx: 1210, cy: 512, zoom: 1.02 },
  lagoon_after: { cx: 950, cy: 506, zoom: 1.3 },
  inlet: { cx: 1180, cy: 520, zoom: 1.0 },
  mouth: { cx: 900, cy: 512, zoom: 1.34 },
  river: { cx: 1180, cy: 528, zoom: 1.0 },
};

const TO: Record<ColdSetup, Framing> = {
  front: { cx: 1010, cy: 516, zoom: 1.44 },
  lagoon_fill: { cx: 735, cy: 516, zoom: 1.06 },
  lagoon_after: { cx: 946, cy: 510, zoom: 1.42 },
  inlet: { cx: 760, cy: 516, zoom: 1.08 },
  mouth: { cx: 870, cy: 510, zoom: 0.97 },
  river: { cx: 880, cy: 524, zoom: 1.08 },
};

/**
 * `WideColdWater`: the cold chapter in side view. One river column, one cold
 * body of water entering from one side, and the animals swimming in what is
 * left of the brown. Every setup is that section under a different lens.
 */
export const WideColdWater: React.FC<WideColdWaterProps> = (props) => {
  const setup = props.setup ?? "front";
  const frame = useCurrentFrame();
  const { fps, durationInFrames } = useVideoConfig();
  const nf = (s: number) => Math.round(s * fps);
  const dur = Math.max(1, durationInFrames) / fps;
  const t = frame / fps;

  // near-linear, so the lens keeps its speed through the middle of the shot
  // instead of hanging at both ends, which the stillness gate counts as dead air
  let cam = mixFraming(FROM[setup], TO[setup], glide(t, 0, dur));

  if (setup === "river" && props.coldAt != null) {
    // S39: on "Cold" the blue takes the frame, and the lens leans into it a
    // little so the step reads as water arriving rather than as a wipe
    const step = prog(frame, nf(props.coldAt), nf(props.coldAt + 1.1), easeInOut);
    cam = mixFraming(cam, { cx: cam.cx + 34, cy: cam.cy + 26, zoom: cam.zoom * 1.07 }, step);
  }

  return (
    <WideStage bg={RIVER.skyHigh}>
      <Camera from={cam} bleed={240} drift={4} seed={`cold${setup}`}>
        <ColdPlate {...props} setup={setup} />
      </Camera>
    </WideStage>
  );
};
