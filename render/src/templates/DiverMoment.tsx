import React from "react";
import { useCurrentFrame, useVideoConfig } from "remotion";
import { Beam, beamOuterPath } from "../kit/Beam";
import { Diver, type DiverMood, diverLens } from "../kit/Mascot";
import { MarineSnow } from "../kit/MarineSnow";
import { Stage } from "../kit/Stage";
import { tokens } from "../kit/tokens";
import { easeInOut, keys, lerp, prog } from "../kit/util";

export type DiverMomentProps = {
  sceneId: string;
  /** Mood before / after the beat (kept for compatibility); `moods` overrides it with timed changes. */
  mood?: [DiverMood, DiverMood];
  /** Timed mood changes: [moodName, sceneLocalSeconds][]. */
  moods?: [DiverMood, number][];
  /** Seconds at which the red filter slides over the lens. */
  filterAt?: number;
  scale?: number;
  at?: [number, number];
};

/** Third-person reaction beat: the diver, big, with the flashlight raised; used for "you try something" moments. */
export const DiverMoment: React.FC<DiverMomentProps> = ({ sceneId, mood = ["calm", "smug"], moods = [["squint", 0], ["calm", 0.45], ["smug", 0.95]], filterAt = 0.6, scale = 1.4, at = [440, 1180] }) => {
  const frame = useCurrentFrame();
  const { fps, durationInFrames } = useVideoConfig();
  const t = frame / fps;
  const c = tokens.color;
  const f0 = Math.round(filterAt * fps);
  const filter = prog(frame, f0, f0 + 8, easeInOut);
  const red = filter > 0.5;
  const lean = keys(t, [[0, 0], [0.3, -16], [0.6, -16], [0.75, 14], [1.0, 0]]);
  const lens = diverLens(at[0], at[1] + lean, scale);
  const beam = { x: lens[0], y: lens[1], aim: 0, spread: 16, range: 1500, mode: red ? ("red" as const) : ("white" as const) };
  const settled = frame >= f0 + 8;
  const look: [number, number] = settled ? [0, 0] : [0.9, -0.9];
  const nowMood = [...moods].reverse().find(([, ts]) => t >= ts)?.[0] ?? mood[0];
  // anticipation: lean back from the glare, then a small nod when the filter clicks
  const blink = Math.max(0, 1 - Math.abs(((frame + 14) % 80) - 3) / 3) * 0.9;
  const u = frame / Math.max(1, durationInFrames - 1);
  return (
    <Stage>
      <g transform={`translate(${lerp(0, -24, u)} 0) translate(540 1100) scale(${lerp(1, 1.28, u)}) translate(-540 -1100)`}>
        <MarineSnow seed={sceneId} count={110} litPath={beamOuterPath(beam)} lit={red ? "#FFB0BA" : c.snow} />
        <Beam {...beam} />
        <Diver x={at[0]} y={at[1] + lean} scale={scale} mood={nowMood} look={look} blink={blink} holdLight />
        {/* the red filter slides across the lens */}
        <rect x={lens[0] - 38 * scale} y={lens[1] + 12 * scale - 15 * scale} width={76 * scale * filter} height={30 * scale} rx={10 * scale} fill={c.red} opacity={filter > 0 ? 1 : 0} />
        <circle cx={lens[0]} cy={lens[1] + Math.sin(t) * 0} r={0} />
      </g>
    </Stage>
  );
};
