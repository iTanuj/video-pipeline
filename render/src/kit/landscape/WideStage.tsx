import React from "react";
import { AbsoluteFill } from "remotion";
import { Grain } from "../Grain";
import { useTokens } from "../PaletteContext";

/**
 * Landscape (1920x1080) stage: the same flat-canvas + static-grain contract as
 * `Stage.tsx`, at the wide frame size. `Stage` stays portrait for the Shorts
 * pipeline; landscape plates mount this instead.
 */
export const WIDE = {
  w: 1920,
  h: 1080,
  /** Captions own the bottom 170 px of the wide frame. */
  captionBand: { top: 910, bottom: 1080 },
  /** Nothing a viewer must read sits below this line. */
  subjectFloor: 880,
  /** Content inset: no subject crosses it. */
  safe: { top: 60, bottom: 170, left: 96, right: 96 },
} as const;

export const WideStage: React.FC<{ bg?: string; grain?: number; children: React.ReactNode }> = ({ bg, grain = 0.05, children }) => {
  const c = useTokens();
  return (
    <AbsoluteFill style={{ backgroundColor: bg ?? c.abyss }}>
      <svg width={WIDE.w} height={WIDE.h} viewBox={`0 0 ${WIDE.w} ${WIDE.h}`} style={{ position: "absolute", inset: 0 }}>
        {children}
      </svg>
      <Grain opacity={grain} />
    </AbsoluteFill>
  );
};
