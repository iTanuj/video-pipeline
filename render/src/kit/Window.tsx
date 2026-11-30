import React, { useId } from "react";
import { useTokens } from "./PaletteContext";
import { cleanId } from "./util";

export type WindowShape =
  | { kind: "circle"; cx: number; cy: number; r: number }
  | { kind: "ellipse"; cx: number; cy: number; rx: number; ry: number }
  | { kind: "rrect"; x: number; y: number; w: number; h: number; rx: number }
  | { kind: "full" };

const shapeEl = (s: WindowShape, grow = 0, transform?: string): React.ReactNode => {
  switch (s.kind) {
    case "circle":
      return <circle cx={s.cx} cy={s.cy} r={s.r + grow} transform={transform} />;
    case "ellipse":
      return <ellipse cx={s.cx} cy={s.cy} rx={s.rx + grow} ry={s.ry + grow} transform={transform} />;
    case "rrect":
      return <rect x={s.x - grow} y={s.y - grow} width={s.w + 2 * grow} height={s.h + 2 * grow} rx={s.rx + grow} transform={transform} />;
    default:
      return <rect x={0} y={0} width={1080} height={1920} transform={transform} />;
  }
};

export type WindowProps = {
  shape: WindowShape;
  ground: string;
  rim?: "blue" | "red" | "none";
  /** 0..1 eyelid: 1 is fully open, 0 closed (vertical squash about the window centre). Used for the blink that says "this is an eye". */
  open?: number;
  /** Layer drawn inside the window (clipped). */
  children: React.ReactNode;
  /** Layer drawn over the window and its rim, unclipped (foreground that crosses the edge). */
  foreground?: React.ReactNode;
};

/** An animal's field of view: any shape, a double hard rim, ground fill; "full" is full-bleed with no rim. */
export const Window: React.FC<WindowProps> = ({ shape, ground, rim = "blue", open = 1, children, foreground }) => {
  const id = `wn${cleanId(useId())}`;
  const c = useTokens();
  const [a, b] = rim === "red" ? [c.redShade, c.redDeep] : [c.tide, c.bioDark];
  const showRim = shape.kind !== "full" && rim !== "none";
  const cy = shape.kind === "circle" || shape.kind === "ellipse" ? shape.cy : shape.kind === "rrect" ? shape.y + shape.h / 2 : 960;
  const squash = `translate(0 ${cy}) scale(1 ${Math.max(0.02, open)}) translate(0 ${-cy})`;
  return (
    <g>
      <clipPath id={id}>{shapeEl(shape, 0, squash)}</clipPath>
      <g clipPath={`url(#${id})`}>
        <rect x={0} y={0} width={1080} height={1920} fill={ground} />
        {children}
      </g>
      {showRim ? (
        <g fill="none">
          <g stroke={a} strokeWidth={22}>
            {shapeEl(shape, 10, squash)}
          </g>
          <g stroke={b} strokeWidth={8} opacity={0.8}>
            {shapeEl(shape, 36, squash)}
          </g>
        </g>
      ) : null}
      {foreground}
    </g>
  );
};
