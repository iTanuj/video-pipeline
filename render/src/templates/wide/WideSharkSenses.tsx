import React from "react";
import { useCurrentFrame, useVideoConfig } from "remotion";
import { Camera, mixFraming, type Framing } from "../../kit/landscape/Camera";
import { SensesPlate, type SensesPlateProps, type SensesSetup } from "../../kit/landscape/Senses";
import { RIVER } from "../../kit/landscape/tone";
import { WideStage } from "../../kit/landscape/WideStage";
import { prog } from "../../kit/util";

export type WideSharkSensesProps = SensesPlateProps & { sceneId?: string };

/** The framings named in the storyboard's needs_new. */
const SHOT: Record<SensesSetup, Framing> = {
  line: { cx: 960, cy: 540, zoom: 1 },
  pores: { cx: 1590, cy: 560, zoom: 2.25 },
  eyes: { cx: 960, cy: 520, zoom: 1 },
  fin: { cx: 960, cy: 500, zoom: 1 },
};

/**
 * `WideSharkSenses`: the lateral line, the head pores, the eyes and the fin.
 * Three base drawings (side, heads, fin) under the camera; pores, field lines
 * and the splash are states of those drawings, never a second composition.
 */
export const WideSharkSenses: React.FC<WideSharkSensesProps> = (props) => {
  const setup = props.setup ?? "line";
  const frame = useCurrentFrame();
  const { fps, durationInFrames } = useVideoConfig();
  const dur = durationInFrames / fps;

  // The side view and the fin are already composed edge to edge, so their push
  // is capped where the artwork still has margin at the end of the shot.
  const shot = SHOT[setup];
  // The fin shot has to keep changing for its whole length, and a fin crossing a
  // still plate changes very little of a still frame. A camera that keeps pushing
  // in does: every edge in the picture moves outward on every frame, so nothing
  // in the shot is ever the same picture twice.
  const PUSH: Record<SensesSetup, number> = { line: 1.3, pores: 1.16, eyes: 1.4, fin: 1.06 };
  const to: Framing = { ...shot, zoom: shot.zoom * PUSH[setup] };

  // The snout shot keeps its original camera exactly: the framing is mixed by
  // hand each frame and handed to the camera as a fixed `from`, which is what
  // that shot was tuned against.
  if (setup === "pores") {
    const push = prog(frame, 0, Math.round(dur * fps));
    return (
      <WideStage bg={RIVER.mudDark}>
        <Camera from={mixFraming(shot, to, push)} at={0} dur={Math.max(1, dur)} bleed={340} drift={5} seed={`senses${setup}`}>
          <SensesPlate {...props} setup={setup} />
        </Camera>
      </WideStage>
    );
  }

  return (
    <WideStage bg={RIVER.mudDark}>
      <Camera from={shot} to={to} at={0} dur={Math.max(1, dur)} bleed={340} drift={setup === "line" || setup === "fin" ? 4 : 5} seed={`senses${setup}`}>
        <SensesPlate {...props} setup={setup} />
      </Camera>
    </WideStage>
  );
};
