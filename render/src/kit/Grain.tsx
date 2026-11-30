import React, { useId } from "react";
import { cleanId } from "./util";

/** Static (never animated) grain, so flat fields do not shimmer. */
export const Grain: React.FC<{ opacity?: number }> = ({ opacity = 0.07 }) => {
  const id = cleanId(useId());
  return (
    <svg
      width="100%"
      height="100%"
      style={{ position: "absolute", inset: 0, mixBlendMode: "soft-light", pointerEvents: "none" }}
    >
      <filter id={`gr${id}`}>
        <feTurbulence type="fractalNoise" baseFrequency="0.9" numOctaves="2" seed="7" />
        <feColorMatrix type="saturate" values="0" />
      </filter>
      <rect width="100%" height="100%" filter={`url(#gr${id})`} opacity={opacity * 4} />
    </svg>
  );
};
