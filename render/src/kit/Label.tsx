import React from "react";
import { useTokens } from "./PaletteContext";
import { tokens } from "./tokens";

export type LabelProps = {
  /** Small caps tag above the main line. */
  tag?: string;
  text: string;
  x: number;
  y: number;
  /** 0..1 left-to-right wipe progress. */
  progress?: number;
  size?: number;
  color?: string;
  tagColor?: string;
  anchor?: "start" | "middle" | "end";
  /** Optional leader line to a point: sun-coloured, round-capped. */
  leaderTo?: [number, number];
};

/** Flat-style label: tag above, one display line below, wiped in left to right (never faded). */
export const Label: React.FC<LabelProps> = ({
  tag,
  text,
  x,
  y,
  progress = 1,
  size = 72,
  color,
  tagColor,
  anchor = "start",
  leaderTo,
}) => {
  const c = useTokens();
  const ink = color ?? c.beamCore;
  const tagInk = tagColor ?? c.sun;
  const w = 1000;
  const x0 = anchor === "start" ? x : anchor === "middle" ? x - w / 2 : x - w;
  return (
    <g>
      {leaderTo ? (
        <line
          x1={x}
          y1={y + 18}
          x2={x + (leaderTo[0] - x) * progress}
          y2={y + 18 + (leaderTo[1] - y - 18) * progress}
          stroke={c.sun}
          strokeWidth={4}
          strokeLinecap="round"
        />
      ) : null}
      <clipPath id={`lbl-${text.replace(/\W/g, "")}`}>
        <rect x={x0} y={y - size * 1.9} width={w * progress} height={size * 2.6} />
      </clipPath>
      <g clipPath={`url(#lbl-${text.replace(/\W/g, "")})`}>
        {tag ? (
          <text
            x={x}
            y={y - size * 0.95}
            textAnchor={anchor}
            fontFamily={tokens.font.labelFamily}
            fontWeight={tokens.font.weightLabel}
            fontSize={Math.round(size * 0.36)}
            letterSpacing={Math.round(size * 0.07)}
            fill={tagInk}
          >
            {tag}
          </text>
        ) : null}
        <text
          x={x}
          y={y}
          textAnchor={anchor}
          fontFamily={tokens.font.family}
          fontSize={size}
          fill={ink}
          letterSpacing={1}
        >
          {text}
        </text>
      </g>
    </g>
  );
};
