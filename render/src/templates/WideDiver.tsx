import React from "react";
import { useCurrentFrame, useVideoConfig } from "remotion";
import { Beam, beamOuterPath } from "../kit/Beam";
import { Diver, type DiverMood, diverLens } from "../kit/Mascot";
import { Label } from "../kit/Label";
import { MarineSnow } from "../kit/MarineSnow";
import { Stage } from "../kit/Stage";
import { tokens } from "../kit/tokens";
import { lerp, prog } from "../kit/util";

export type WideDiverProps = {
  sceneId: string;
  /** Big readout above the figure. */
  readout?: string;
  /** Diver scale at start and end (shrinks: the frame gets bigger, you get smaller). */
  scale?: [number, number];
  mood?: DiverMood;
  at?: [number, number];
};

/** Establishing wide: a tiny suited diver and a tiny cone in a huge black frame, with the depth readout. Scale is the emotion. */
export const WideDiver: React.FC<WideDiverProps> = ({ sceneId, readout, scale = [0.62, 0.3], mood = "calm", at = [540, 1140] }) => {
  const frame = useCurrentFrame();
  const { durationInFrames, fps } = useVideoConfig();
  const u = frame / Math.max(1, durationInFrames - 1);
  const s = lerp(scale[0], scale[1], u);
  const lens = diverLens(at[0], at[1], s);
  const beam = { x: lens[0], y: lens[1], aim: 0, spread: 13, range: 2300 * s };
  const lp = prog(frame, 4, 20);
  return (
    <Stage>
      <MarineSnow seed={sceneId} count={90} litPath={beamOuterPath(beam)} />
      <Beam {...beam} />
      {/* next-stop ring grammar: a yellow double ring marks the one small thing to look at */}
      <circle cx={at[0] + 20 * s} cy={at[1] - 90 * s} r={260 * s} fill="none" stroke={tokens.color.sun} strokeWidth={6} opacity={lp} />
      <circle cx={at[0] + 20 * s} cy={at[1] - 90 * s} r={320 * s} fill="none" stroke={tokens.color.sun} strokeWidth={4} strokeDasharray="12 16" opacity={lp} />
      <Diver x={at[0]} y={at[1]} scale={s} mood={mood} look={[0, -0.4]} holdLight />
      {readout ? (
        <>
          <rect x={tokens.safe.left} y={330} width={12} height={150} rx={6} fill={tokens.color.sun} opacity={lp} />
          <Label text={readout} x={tokens.safe.left + 44} y={470} size={150} progress={lp} />
        </>
      ) : null}
      <g data-fps={fps} />
    </Stage>
  );
};
