import React from "react";
import { useCurrentFrame } from "remotion";

export type GlowBlob = { x: number; y: number; rx: number; ry: number; rot?: number; weight?: number };

const STEPS = ["#0A1130", "#0F1A44", "#162660", "#223A8A", "#3A58BC", "#7EA0F0", "#D6E6FF"];

/**
 * A "vision" with no picture: just brightness, drawn as flat contour steps around smeared blobs.
 * Wide soft-edged shapes stand in for a lens-less eye that cannot resolve shapes.
 */
export const GlowMap: React.FC<{ blobs: GlowBlob[]; level?: number }> = ({ blobs, level: levelIn = 1 }) => {
  const frame = useCurrentFrame();
  const level = levelIn * (1 + 0.04 * Math.sin(frame * 0.12));
  return (
  <g>
    {blobs.map((b0, i) => {
      const b = { ...b0, x: b0.x + Math.sin(frame * 0.05 + i * 2) * 14, y: b0.y + Math.cos(frame * 0.04 + i) * 10 };
      return STEPS.slice(1).map((col, k) => {
        const f = 1 - k / (STEPS.length - 1);
        const g = f * (0.55 + 0.45 * (b.weight ?? 1)) * level;
        if (g < 0.08) return null;
        return <ellipse key={`${i}-${k}`} cx={b.x} cy={b.y} rx={b.rx * g} ry={b.ry * g} fill={col} transform={`rotate(${b.rot ?? 0} ${b.x} ${b.y})`} />;
      });
    })}
  </g>
  );
};