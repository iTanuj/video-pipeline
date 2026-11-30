import React from "react";
import { useTokens } from "./PaletteContext";
import { polar } from "./util";

export type FlashlightDiscProps = {
  x: number;
  y: number;
  /** Radius of the lens core ring. Everything else scales from it. */
  r: number;
  /** Hard-edged wedge rays around the disc. */
  rays?: boolean;
  /** Dark silhouette of the arm and gloved hand holding it, entering from below. */
  arm?: boolean;
  /** Rotation of the ray fan in degrees (slow spin is allowed). */
  spin?: number;
  /** 0..1 how much of the rings are drawn (for growing animations). */
  level?: number;
};

/**
 * The flashlight as the animal sees it: you are looking straight down its barrel.
 * Concentric hard rings (bezel, reflector, lens, core), wedge rays, and the dark silhouette of the holding arm.
 * Drawn in true colours; the scene's Vision filter decides what the animal makes of them.
 */
/** The diver backlit: helmet, torso, tank and the raised arm holding the lamp. A plain flat silhouette with a blue rim. */
const DiverSilhouette: React.FC<{ x: number; y: number; u: number }> = ({ x, y, u }) => (
  <g fill="#070C1F" stroke="#2B4C9A" strokeWidth={Math.max(3, u * 0.04)} strokeLinejoin="round" strokeLinecap="round">
    <rect x={x - u * 4.3} y={y + u * 3.2} width={u * 3.4} height={u * 4.6} rx={u * 1.1} />
    <rect x={x - u * 4.6} y={y + u * 3.5} width={u * 0.9} height={u * 3.2} rx={u * 0.4} />
    <rect x={x - u * 3.6} y={y + u * 7.4} width={u * 1.1} height={u * 3} rx={u * 0.5} />
    <rect x={x - u * 2.1} y={y + u * 7.4} width={u * 1.1} height={u * 3} rx={u * 0.5} />
    <path d={`M ${x - u * 1.0} ${y + u * 4.2} Q ${x + u * 0.6} ${y + u * 3.2} ${x + u * 0.1} ${y + u * 1.3}`} fill="none" strokeWidth={u * 1.0} stroke="#2B4C9A" />
    <path d={`M ${x - u * 1.0} ${y + u * 4.2} Q ${x + u * 0.6} ${y + u * 3.2} ${x + u * 0.1} ${y + u * 1.3}`} fill="none" strokeWidth={u * 0.8} stroke="#070C1F" />
    <circle cx={x - u * 2.6} cy={y + u * 2.1} r={u * 1.55} />
    <ellipse cx={x - u * 2.35} cy={y + u * 2.1} rx={u * 0.95} ry={u * 0.8} fill="#0B1838" stroke="none" />
  </g>
);

export const FlashlightDisc: React.FC<FlashlightDiscProps> = ({ x, y, r, rays = true, arm = true, spin = 0, level = 1 }) => {
  const c = useTokens();
  const R = r * level;
  const wedges = 16;
  return (
    <g>
      {rays
        ? Array.from({ length: wedges }, (_, i) => {
            const a = (i / wedges) * 360 + spin;
            const [x1, y1] = polar(x, y, R * 5.2, a - 3.2);
            const [x2, y2] = polar(x, y, R * 5.2, a + 3.2);
            return <path key={i} d={`M ${x} ${y} L ${x1.toFixed(1)} ${y1.toFixed(1)} L ${x2.toFixed(1)} ${y2.toFixed(1)} Z`} fill={c.beamMid} opacity={0.34} />;
          })
        : null}
      <circle cx={x} cy={y} r={R * 3.4} fill={c.beamMid} opacity={0.1} />
      <circle cx={x} cy={y} r={R * 2.3} fill={c.beamMid} opacity={0.18} />
      <circle cx={x} cy={y} r={R * 1.6} fill={c.beamMid} opacity={0.3} />
      {arm ? <DiverSilhouette x={x} y={y} u={Math.min(R * 0.7, 170)} /> : null}
      <circle cx={x} cy={y} r={R * 1.22} fill={c.gearShade} />
      <circle cx={x} cy={y} r={R * 1.04} fill={c.gear} />
      <circle cx={x} cy={y} r={R * 0.86} fill={c.sun} />
      <circle cx={x} cy={y} r={R * 0.7} fill={c.beamMid} />
      <circle cx={x} cy={y} r={R * 0.5} fill={c.beamCore} />
      <circle cx={x} cy={y} r={R * 0.24} fill="#FFFFFF" />
    </g>
  );
};
