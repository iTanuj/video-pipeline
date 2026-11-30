import React, { useId } from "react";
import { cleanId } from "./util";

export type ShadedProps = {
  /** SVG path data. */
  d: string;
  base: string;
  shade: string;
  /** Offset of the lit layer toward the light (default up-left), giving one crescent of shade. */
  dx?: number;
  dy?: number;
  stroke?: string;
  strokeWidth?: number;
};

/** One shade step, drawn as the style seed describes: shade colour first, then the base colour shifted toward the light and clipped to the shape. */
export const Shaded: React.FC<ShadedProps> = ({ d, base, shade, dx = -8, dy = -10, stroke, strokeWidth }) => {
  const id = cleanId(useId());
  return (
    <g>
      <path d={d} fill={shade} stroke={stroke} strokeWidth={strokeWidth} strokeLinejoin="round" />
      <clipPath id={`sh${id}`}>
        <path d={d} />
      </clipPath>
      <g clipPath={`url(#sh${id})`}>
        <path d={d} fill={base} transform={`translate(${dx} ${dy})`} />
      </g>
    </g>
  );
};
