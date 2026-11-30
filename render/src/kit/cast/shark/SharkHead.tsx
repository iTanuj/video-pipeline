import React, { useId } from "react";
import { cleanId } from "../../util";
import { SharkRig } from "./SharkRig";

export type SharkHeadProps = {
  /** Centre of the head-study disc, scene px. */
  x: number;
  y: number;
  /** 1 = a 428 px disc. */
  scale?: number;
  /** Mirror the animal (and therefore the crop) about the disc centre. */
  flip?: boolean;
  /** Disc radius at scale 1. */
  radius?: number;
};

/** Bounds of the head study at scale 1 (the disc, not the animal). */
export const HEAD_BOUNDS = { left: -214, right: 214, top: -214, bottom: 214 } as const;

/** Rig-space centre of the crop: last gill behind, snout tip ahead. */
const FOCUS_X = 348;
const FOCUS_Y = -32;
/** Rig px shown across the disc; 236 covers snout (470) to last gill (236). */
const SPAN = 228;

/**
 * The head study is a crop of `SharkRig`, not a second drawing: the same body
 * path, the same eye, the same closed mouth. It cannot drift from the animal on
 * the plate. The disc clips the crop, so no edge is ever drawn by hand.
 */
export const SharkHead: React.FC<SharkHeadProps> = ({ x, y, scale = 1, flip = false, radius = 214 }) => {
  const id = cleanId(useId());
  const r = radius * scale;
  const k = ((2 * r * 0.94) / SPAN) * (flip ? -1 : 1);
  return (
    <g>
      <clipPath id={`hd${id}`}>
        <circle cx={x} cy={y} r={r} />
      </clipPath>
      <g clipPath={`url(#hd${id})`}>
        <g transform={`translate(${x} ${y}) scale(${k} ${Math.abs(k)}) translate(${-FOCUS_X} ${-FOCUS_Y})`}>
          <SharkRig x={0} y={0} swim={0} lit />
        </g>
      </g>
    </g>
  );
};
