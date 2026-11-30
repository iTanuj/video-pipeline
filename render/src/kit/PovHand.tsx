import React from "react";
import { Shaded } from "./Shaded";
import { useTokens } from "./PaletteContext";

export type PovHandProps = {
  /** Lens position in scene coordinates. */
  x: number;
  y: number;
  aim?: number;
  /** 0..1, how far a red filter has slid over the lens. */
  filter?: number;
  /** Small hand tremor in px (deterministic, pass from the frame). */
  shake?: number;
};

/** First-person view of your own gloved hand holding the flashlight, entering from the bottom edge. */
export const PovHand: React.FC<PovHandProps> = ({ x, y, aim = 0, filter = 0, shake = 0 }) => {
  const c = useTokens();
  return (
    <g transform={`translate(${x + shake} ${y}) rotate(${aim})`}>
      {/* sleeve */}
      <path d="M -88 250 L -120 760 L 150 760 L 96 250 Z" fill={c.suitShade} />
      <path d="M -88 250 L -120 760 L -30 760 L -40 250 Z" fill={c.suit} />
      {/* cuff */}
      <rect x={-96} y={226} width={200} height={44} rx={16} fill={c.gear} />
      {/* flashlight body */}
      <Shaded d="M -46 40 L 46 40 L 46 330 Q 46 352 24 352 L -24 352 Q -46 352 -46 330 Z" base={c.gear} shade={c.gearShade} />
      <rect x={-46} y={120} width={92} height={12} fill={c.gearShade} />
      <rect x={-46} y={286} width={92} height={12} fill={c.gearShade} />
      {/* head */}
      <path d="M -70 -6 L 70 -6 L 48 52 L -48 52 Z" fill={c.gearShade} />
      <ellipse cx={0} cy={-6} rx={70} ry={20} fill={c.gear} />
      <ellipse cx={0} cy={-8} rx={54} ry={14} fill={c.beamCore} />
      {filter > 0 ? <ellipse cx={0} cy={-8} rx={54 * filter} ry={14} fill={c.red} /> : null}
      {/* glove: palm and four fingers wrapped from the left, thumb on the right */}
      <Shaded d="M -70 152 Q -70 132 -48 132 L 52 132 Q 74 132 74 152 L 74 226 Q 74 250 52 250 L -48 250 Q -70 250 -70 226 Z" base={c.suit} shade={c.suitShade} />
      {[0, 1, 2, 3].map((i) => (
        <rect key={i} x={-84} y={140 + i * 26} width={78} height={26} rx={13} fill={c.suit} stroke={c.suitShade} strokeWidth={3} />
      ))}
      <rect x={30} y={96} width={52} height={92} rx={24} fill={c.suit} stroke={c.suitShade} strokeWidth={3} transform="rotate(14 56 142)" />
    </g>
  );
};
