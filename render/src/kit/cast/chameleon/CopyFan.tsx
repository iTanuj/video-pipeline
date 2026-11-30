import React from "react";
import { ChameleonRig } from "./ChameleonRig";
import { copyOffset, copyScale } from "./ramp";

export type CopyFanProps = {
  /** Scene px, where the animal itself stands (copy 0 is not drawn here: copies start at 1). */
  x: number;
  y: number;
  hue: number;
  bright?: number;
  /** How many copies stand along the wall. Capped at `maxCopies`. */
  copies?: number;
  /** Distance between neighbours in px (copy k sits 2 * d * k out). */
  d?: number;
  /** Direction the wall recedes: 1 outward/right, -1 the other way. */
  recede?: 1 | -1;
  /** 0..1: how far the fan is deployed along the wall. 1 = fully out (the default). */
  pull?: number;
  /** Hard cap. The brief caps the fan at 5 or the far copies read as holes. */
  maxCopies?: number;
  scale?: number;
  tailCurl?: number;
  headYaw?: number;
};

/**
 * The crowd that never argues back: n instances of ONE `ChameleonRig`, all on the
 * same frame and the same pose, each one scale `0.86^k` and offset `2dk` along the
 * wall normal, filled `c_k` (one bounce dimmer per step). Nothing here animates on
 * its own — every copy inherits the rig's single idle phase, so no two frames can
 * disagree about where the animal's tail was.
 */
export const CopyFan: React.FC<CopyFanProps> = ({
  x,
  y,
  hue,
  bright = 0,
  copies = 3,
  d = 300,
  recede = 1,
  pull = 0,
  maxCopies = 5,
  scale = 1,
  tailCurl = 0.6,
  headYaw = 0,
}) => {
  const n = Math.max(0, Math.min(maxCopies, Math.round(copies)));
  const k = pull < 0 ? 0 : pull > 1 ? 1 : pull;
  const items: React.ReactNode[] = [];
  for (let i = 1; i <= n; i++) {
    // Each copy is the same drawing at a smaller scale; the offset is measured in
    // the animal's own scale so a full fan fits the wall at any camera size.
    const depth = copyOffset(d, i) * k * recede;
    items.push(
      <ChameleonRig
        key={`copy-${i}`}
        x={x + depth}
        y={y}
        scale={scale * copyScale(i)}
        hue={hue}
        bright={bright}
        tailCurl={tailCurl}
        headYaw={headYaw}
        copyIndex={i}
        showCrest
        showFlankBand
      />,
    );
  }
  return <g>{items}</g>;
};
