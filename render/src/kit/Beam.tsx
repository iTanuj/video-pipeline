import React from "react";
import { useTokens } from "./PaletteContext";
import { polar, sectorPath } from "./util";

export type BeamProps = {
  /** Lens position. */
  x: number;
  y: number;
  /** Degrees clockwise from straight up. */
  aim?: number;
  /** Half-angle of the outer cone, degrees. */
  spread?: number;
  /** Reach of the outer cone in px; the beam ends in a flat arc ("range ring"), not a gradient. */
  range?: number;
  /** Warm (flashlight) or red (filtered). */
  mode?: "white" | "red";
  /** 0..1 overall strength. */
  intensity?: number;
  /** Draw dashed outlines only: the beam exists but is not seen by the viewer-animal. */
  ghost?: boolean;
};

/** Outer sector path, reused by the snow layer to light flakes inside the cone. */
export const beamOuterPath = ({ x, y, aim = 0, spread = 20, range = 1250 }: BeamProps): string =>
  sectorPath(x, y, range, aim, spread);

/** Three nested flat cone steps plus a two-ring lens glow. No gradients. */
export const Beam: React.FC<BeamProps> = (p) => {
  const { x, y, aim = 0, spread = 20, range = 1250, mode = "white", intensity = 1, ghost = false } = p;
  const c = useTokens();
  const mid = mode === "white" ? "#FFE7A0" : c.red;
  const core = mode === "white" ? c.beamCore : "#FF8A98";
  const hot = mode === "white" ? c.beamCore : "#FFC0C8";
  const steps = [
    { r: range, h: spread, o: mode === "red" ? 0.22 : 0.2, line: true },
    { r: range * 0.8, h: spread * 0.7, o: mode === "red" ? 0.3 : 0.38, line: false },
    { r: range * 0.58, h: spread * 0.4, o: mode === "red" ? 0.45 : 0.75, line: false },
  ];
  const [lx, ly] = polar(x, y, 8, aim);
  return (
    <g opacity={intensity}>
      {steps.map((s, i) =>
        ghost ? (
          <path
            key={i}
            d={sectorPath(x, y, s.r, aim, s.h)}
            fill="none"
            stroke="#9A2A40"
            strokeWidth={5}
            strokeDasharray="14 18"
            strokeLinecap="round"
            opacity={0.9}
          />
        ) : (
          <path key={i} d={sectorPath(x, y, s.r, aim, s.h)} fill={i === 2 ? hot : mid} opacity={s.o} stroke={s.line ? mid : "none"} strokeWidth={s.line ? 3 : 0} strokeOpacity={0.7} />
        ),
      )}
      {ghost ? null : (
        <>
          <circle cx={lx} cy={ly} r={150} fill={mid} opacity={0.1} />
          <circle cx={lx} cy={ly} r={104} fill={mid} opacity={0.2} />
          <circle cx={lx} cy={ly} r={64} fill={mid} opacity={0.4} />
          <circle cx={lx} cy={ly} r={34} fill={core} />
        </>
      )}
    </g>
  );
};
