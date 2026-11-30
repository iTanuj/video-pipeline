import React, { useId } from "react";
import { cleanId } from "./util";

export type VisionKind = "none" | "blue" | "red";

/**
 * What an animal's eye makes of the scene. Children are drawn in true colours and remapped:
 * blue-adapted eyes keep only green/blue light as a blue monochrome (red things go black, a white beam becomes a blue sun);
 * a red-sensitive eye keeps only the red channel (blue things vanish, the beam turns red).
 */
export const Vision: React.FC<{ kind: VisionKind; children: React.ReactNode }> = ({ kind, children }) => {
  const id = `vz${cleanId(useId())}`;
  if (kind === "none") return <g>{children}</g>;
  const values =
    kind === "blue"
      ? "0 0.035 0.065 0 0.012  0 0.19 0.36 0 0.03  0 0.35 0.65 0 0.09  0 0 0 1 0"
      : "1 0 0 0 0  0.12 0 0 0 0  0.16 0 0 0 0  0 0 0 1 0";
  return (
    <g>
      <filter id={id} filterUnits="userSpaceOnUse" x={0} y={0} width={1080} height={1920} colorInterpolationFilters="sRGB">
        <feColorMatrix type="matrix" values={values} />
      </filter>
      <g filter={`url(#${id})`}>{children}</g>
    </g>
  );
};
