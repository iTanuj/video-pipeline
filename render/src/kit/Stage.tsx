import React from "react";
import { AbsoluteFill } from "remotion";
import { Grain } from "./Grain";
import { useTokens } from "./PaletteContext";
import { tokens } from "./tokens";

/** Full-frame 1080x1920 SVG canvas on the abyss ground, with static grain on top. */
export const Stage: React.FC<{ bg?: string; grain?: number; shake?: [number, number]; children: React.ReactNode }> = ({ bg, grain = 0.06, shake = [0, 0], children }) => {
  const c = useTokens();
  return (
    <AbsoluteFill style={{ backgroundColor: bg ?? c.abyss }}>
      <svg width={tokens.w} height={tokens.h} viewBox={`0 0 ${tokens.w} ${tokens.h}`} style={{ position: "absolute", inset: 0 }}>
        <g transform={`translate(${shake[0]} ${shake[1]})`}>{children}</g>
      </svg>
      <Grain opacity={grain} />
    </AbsoluteFill>
  );
};

/** Camera as an SVG transform: zoom `z` about (ox,oy) after shifting by (tx,ty). */
export const camera = (z: number, ox = 540, oy = 900, tx = 0, ty = 0): string =>
  `translate(${tx} ${ty}) translate(${ox} ${oy}) scale(${z}) translate(${-ox} ${-oy})`;
