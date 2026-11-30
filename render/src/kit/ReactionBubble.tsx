import React, { useId } from "react";
import { useCurrentFrame, useVideoConfig } from "remotion";
import { Mascot, type DiverMood } from "./Mascot";
import { useTokens } from "./PaletteContext";
import { cleanId, easePop, prog } from "./util";

export type ReactionBubbleProps = {
  /** Centre of the bubble in scene px. */
  x: number;
  y: number;
  /** Diameter in px. */
  size?: number;
  mood: DiverMood;
  /** Scene-local seconds the bubble pops in and how long it stays. */
  at: number;
  dur?: number;
  /** Which way the little speech tail points. */
  tail?: "left" | "right";
};

/**
 * A reusable cut-in: the diver's visor face in a round bubble that pops in with an expression and pops out again.
 * Used when the diver is off screen but the audience should see how they take it.
 */
export const ReactionBubble: React.FC<ReactionBubbleProps> = ({ x, y, size = 250, mood, at, dur = 1.0, tail = "left" }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const id = cleanId(useId());
  const f0 = Math.round(at * fps);
  const f1 = f0 + Math.round(dur * fps);
  const inK = prog(frame, f0, f0 + 7, easePop);
  const outK = 1 - prog(frame, f1 - 5, f1);
  const k = Math.min(inK, outK);
  if (k <= 0.01) return null;
  const r = size / 2;
  const s = (r * 0.92) / 108; // helmet r 90 + rim
  const c = useTokens();
  return (
    <g transform={`translate(${x} ${y}) scale(${k})`}>
      <path d={tail === "left" ? `M ${-r * 0.55} ${r * 0.7} L ${-r * 1.0} ${r * 1.15} L ${-r * 0.2} ${r * 0.92} Z` : `M ${r * 0.55} ${r * 0.7} L ${r * 1.0} ${r * 1.15} L ${r * 0.2} ${r * 0.92} Z`} fill={c.sun} />
      <circle r={r + 12} fill={c.sun} />
      <circle r={r + 2} fill="#0B1230" />
      <clipPath id={`rb${id}`}>
        <circle r={r} />
      </clipPath>
      <g clipPath={`url(#rb${id})`}>
        <rect x={-r} y={-r} width={size} height={size} fill={c.deep} />
        <g transform={`translate(0 ${r * 0.12}) scale(${s}) translate(0 150)`}>
          <Mascot x={0} y={0} scale={1} mood={mood} holdLight={false} look={[0, -0.2]} />
        </g>
      </g>
    </g>
  );
};
