import React from "react";
import { useTokens } from "../../PaletteContext";
import { polar } from "../../util";
import { copyColor } from "./ramp";

export type TurretEyeProps = {
  /** Centre of the eye socket in scene px (or rig-local px inside ChameleonRig). */
  x: number;
  y: number;
  /** Socket radius. */
  r?: number;
  /** Gaze, degrees clockwise from straight up. Each eye aims on its own. */
  az?: number;
  /** 0 open .. 1 shut: a lid sliver hinged at -22 degrees thickens over the eye. */
  lid?: number;
  /** Socket (outer) tone. Defaults to the palette subject shade. */
  socket?: string;
  /** Iris tone. Defaults to the palette's paper. */
  iris?: string;
  /** Pupil tone. Defaults to the palette ink. */
  pupil?: string;
  /** Lid sliver tone. Defaults to the socket tone. */
  lidColor?: string;
};

/**
 * One chameleon turret eye: socket disc, iris disc, pupil disc and a lid sliver.
 * `az` is per-eye so the two turrets can aim apart (the film never claims how it
 * sees, only where it points).
 */
export const TurretEye: React.FC<TurretEyeProps> = ({
  x,
  y,
  r = 20,
  az = 0,
  lid = 0,
  socket,
  iris,
  pupil,
  lidColor,
}) => {
  const c = useTokens();
  const socketTone = socket ?? c.fishShade;
  const irisTone = iris ?? c.cardPaper;
  const pupilTone = pupil ?? c.cardInk;
  const lidTone = lidColor ?? socketTone;
  const [px, py] = polar(x, y, r * 0.38, az);

  // The lid is a crescent band centred on -22 degrees; `lid` grows it inward.
  const a0 = -97;
  const a1 = 23;
  const inner = r - Math.max(0, Math.min(1, lid)) * r * 0.78;
  const [ox0, oy0] = polar(x, y, r, a0);
  const [ox1, oy1] = polar(x, y, r, a1);
  const [ix1, iy1] = polar(x, y, inner, a1);
  const [ix0, iy0] = polar(x, y, inner, a0);
  const lidPath = `M ${ox0.toFixed(1)} ${oy0.toFixed(1)} A ${r} ${r} 0 0 1 ${ox1.toFixed(1)} ${oy1.toFixed(1)} L ${ix1.toFixed(1)} ${iy1.toFixed(1)} A ${inner} ${inner} 0 0 0 ${ix0.toFixed(1)} ${iy0.toFixed(1)} Z`;

  return (
    <g>
      <circle cx={x} cy={y} r={r} fill={socketTone} />
      <circle cx={x} cy={y} r={r * 0.66} fill={irisTone} />
      <circle cx={px} cy={py} r={r * 0.34} fill={pupilTone} />
      {lid > 0.02 ? <path d={lidPath} fill={lidTone} /> : null}
    </g>
  );
};

/** The rig's own socket tone for a given body colour: always one copy step down. */
export const eyeSocketFor = (body: string): string => copyColor(body, 1);
