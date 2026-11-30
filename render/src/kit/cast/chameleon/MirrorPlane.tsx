import React, { useId } from "react";
import { useTokens } from "../../PaletteContext";
import { cleanId } from "../../util";
import { copyColor } from "./ramp";

export type MirrorPlaneProps = {
  x: number;
  y: number;
  w: number;
  h: number;
  /** "v" = a vertical wall facing the camera (the POV walls); "h" = the plane you stand on. */
  orient?: "v" | "h";
  /** Double rim at the edge of the glass. */
  rim?: boolean;
  /** Fill is one ground step (`ground step 1`); `copyTone` 2 dims it one more bounce. */
  copyTone?: 1 | 2;
};

/**
 * One empty mirror wall: a single quad, a two-line rim and three corner ticks.
 * Deliberately has no shapes inside — the emptiness IS the joke ("what does a
 * mirror show when there is nothing behind you?"), so nothing may be drawn on it.
 */
export const MirrorPlane: React.FC<MirrorPlaneProps> = ({ x, y, w, h, orient = "v", rim = true, copyTone = 1 }) => {
  const c = useTokens();
  const id = cleanId(useId());
  const fill = copyTone === 1 ? c.trench : copyColor(c.trench, 1);
  const edge = c.tide;
  const tick = Math.min(w, h) * 0.06;

  // The plane is a plain rectangle; "h" only changes which edge carries the rim
  // emphasis and how the corner ticks read in perspective-free flat style.
  const rims =
    orient === "v" ? (
      <g>
        <line x1={x} y1={y} x2={x} y2={y + h} stroke={edge} strokeWidth={10} />
        <line x1={x + w} y1={y} x2={x + w} y2={y + h} stroke={edge} strokeWidth={10} />
        <line x1={x + 5} y1={y} x2={x + 5} y2={y + h} stroke={edge} strokeWidth={3} />
        <line x1={x + w - 5} y1={y} x2={x + w - 5} y2={y + h} stroke={edge} strokeWidth={3} />
      </g>
    ) : (
      <g>
        <line x1={x} y1={y} x2={x + w} y2={y} stroke={edge} strokeWidth={10} />
        <line x1={x} y1={y + h} x2={x + w} y2={y + h} stroke={edge} strokeWidth={10} />
        <line x1={x} y1={y + 5} x2={x + w} y2={y + 5} stroke={edge} strokeWidth={3} />
        <line x1={x} y1={y + h - 5} x2={x + w} y2={y + h - 5} stroke={edge} strokeWidth={3} />
      </g>
    );

  const ticks: [number, number][] = [
    [x + tick * 0.6, y + tick * 0.6],
    [x + w - tick * 0.6, y + tick * 0.6],
    [x + tick * 0.6, y + h - tick * 0.6],
  ];
  const dirX = (px: number): number => (px < x + w / 2 ? 1 : -1);
  const dirY = (py: number): number => (py < y + h / 2 ? 1 : -1);

  return (
    <g>
      <rect x={x} y={y} width={w} height={h} fill={fill} />
      {rim ? rims : null}
      {ticks.map(([tx, ty], i) => (
        <g key={`${id}-tick-${i}`} stroke={edge} strokeWidth={7} strokeLinecap="butt">
          <line x1={tx} y1={ty} x2={tx + tick * dirX(tx)} y2={ty} />
          <line x1={tx} y1={ty} x2={tx} y2={ty + tick * dirY(ty)} />
        </g>
      ))}
    </g>
  );
};
