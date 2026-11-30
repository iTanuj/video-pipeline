// Base drawings for the body scenes: the blood channel in section, and two
// channels side by side. Each plate is the artwork only. Templates put the
// moving substances (grain, salt, drops) and the camera on top.
import React, { useId } from "react";
import { ANATOMY } from "../cast/shark";
import { mix } from "../cast/shark/path";
import { cleanId, rnd } from "../util";
import { BrownWater, WallBand } from "./Body";
import { Cell, Salt, Silt, Urea } from "./Substances";
import { RIVER } from "./tone";

// ------------------------------------------------------------------ the channel
/** Frame rows of the channel section: water, wall, blood, floor. */
export const CHANNEL = { water: 250, top: 470, bottom: 880 } as const;

export type GrainKind = "urea" | "salt" | "cell";
export type Grain = { x: number; y: number; s: number; kind: GrainKind };

/** The blood's cargo, laid out once so every framing reads the same body:
 *  salt in the wall-side band, cells between, urea in the deep band. Marks are
 *  large enough to read from the wide shot: this is the subject, not texture. */
export const CHANNEL_GRAINS: readonly Grain[] = Array.from({ length: 108 }, (_, i) => {
  const k = i % 8;
  const kind: GrainKind = k < 3 ? "salt" : k < 5 ? "cell" : "urea";
  const x = -140 + rnd("ch-gx", i) * 2200;
  const y =
    kind === "salt"
      ? CHANNEL.top + 34 + rnd("ch-gy", i) * 106
      : kind === "cell"
        ? CHANNEL.top + 156 + rnd("ch-gy", i) * 120
        : CHANNEL.top + 286 + rnd("ch-gy", i) * 116;
  const s = kind === "salt" ? 34 + rnd("ch-gs", i) * 12 : kind === "urea" ? 36 + rnd("ch-gs", i) * 14 : 56 + rnd("ch-gs", i) * 30;
  return { x, y, s, kind };
});

/** One grain mark, chosen by substance shape, never redrawn. */
export const GrainMark: React.FC<{ g: Grain; opacity?: number; dx?: number; dy?: number; rot?: number; scale?: number }> = ({
  g,
  opacity = 1,
  dx = 0,
  dy = 0,
  rot = 0,
  scale = 1,
}) => {
  if (g.kind === "salt") return <Salt x={g.x + dx} y={g.y + dy} s={g.s * scale} deg={rot} opacity={opacity} />;
  if (g.kind === "cell") return <Cell x={g.x + dx} y={g.y + dy} rx={g.s * scale} deg={rot} />;
  return <Urea x={g.x + dx} y={g.y + dy} r={(g.s * scale) / 2} opacity={opacity} />;
};

/** The channel in section: river above, body wall, the blood channel, the floor. */
export const ChannelPlate: React.FC<{
  t?: number;
  fill: string;
  press?: number;
  /** A flat tint over the river band only: the water changes, the blood does not. */
  river?: { tint: string; opacity: number } | null;
  /** Extra silt streaks in the river band, for water that visibly moves. */
  silt?: { n: number; speed: number } | null;
  children?: React.ReactNode;
}> = ({ t = 0, fill, press = 0, river = null, silt = null, children }) => (
  <g>
    <BrownWater t={t} seed="chan-water" />
    {river ? <rect x={-240} y={-240} width={2400} height={CHANNEL.top + 240} fill={river.tint} opacity={river.opacity} /> : null}
    {silt ? <Silt n={silt.n} seed="chan-silt" t={t} speed={silt.speed} y0={-80} y1={CHANNEL.top} opacity={0.5} /> : null}
    <WallBand y={CHANNEL.water} h={CHANNEL.top - CHANNEL.water} />
    <path
      d={`M -240 ${CHANNEL.top} C 420 ${CHANNEL.top + 24 * press} 900 ${CHANNEL.top + 32 * press} 2160 ${CHANNEL.top + 16 * press} L 2160 ${CHANNEL.top + 30} L -240 ${CHANNEL.top + 30} Z`}
      fill={mix(RIVER.mudDark, ANATOMY.cavity, 0.45)}
      opacity={0.9}
    />
    <rect x={-240} y={CHANNEL.top + 26} width={2400} height={CHANNEL.bottom - CHANNEL.top - 26} fill={fill} />
    <rect x={-240} y={CHANNEL.top + 26} width={2400} height={8} fill={ANATOMY.channelDeep} />
    <rect x={-240} y={CHANNEL.top + 34} width={2400} height={7} fill={mix(fill, ANATOMY.cell, 0.18)} opacity={0.8} />
    <rect x={-240} y={CHANNEL.bottom - 12} width={2400} height={12} fill={ANATOMY.channelDeep} />
    <WallBand y={CHANNEL.bottom} h={1080 - CHANNEL.bottom + 200} skin={false} belly="top" muscle={4} />
    {children}
  </g>
);

// --------------------------------------------------------------------- the pair
/** Two channels side by side, split by one continuous wall. */
export const PairPlate: React.FC<{
  t?: number;
  fill: string;
  reveal: number;
  /** Water streaks inside the river half only, for water that visibly moves. */
  silt?: { n: number; speed: number } | null;
  children?: React.ReactNode;
}> = ({ t = 0, fill, reveal, silt = null, children }) => {
  const id = cleanId(useId());
  return (
    <g>
      <rect x={-240} y={-200} width={2400} height={1480} fill={ANATOMY.cavityDeep} />
      <WallBand y={-200} h={240} skin={false} belly="bottom" muscle={2} />
      <rect x={-240} y={-200} width={1120} height={1480} fill={fill} />
      <rect x={-240} y={-200} width={1120} height={10} fill={ANATOMY.channelDeep} />
      <rect x={-240} y={880} width={1120} height={12} fill={ANATOMY.channelDeep} />
      <rect x={-240} y={892} width={1120} height={7} fill={mix(fill, ANATOMY.cell, 0.2)} opacity={0.7} />
      <WallBand y={880} h={400} skin={false} belly="top" muscle={3} />
      <rect x={880} y={-200} width={120} height={1480} fill={ANATOMY.flesh} />
      <rect x={880} y={-200} width={16} height={1480} fill={ANATOMY.bellyShade} />
      <rect x={986} y={-200} width={16} height={1480} fill={ANATOMY.belly} />
      <rect x={1002} y={-200} width={5} height={1480} fill={ANATOMY.fleshShade} opacity={0.6} />
      <clipPath id={`pr${id}`}>
        <rect x={1000} y={-200} width={1200} height={Math.max(0, reveal * 1480)} />
      </clipPath>
      <g clipPath={`url(#pr${id})`}>
        <BrownWater t={t} seed="pair-water" />
      </g>
      {silt ? (
        <g>
          <clipPath id={`ps${id}`}>
            <rect x={1002} y={-200} width={1200} height={Math.max(0, reveal * 1480)} />
          </clipPath>
          <g clipPath={`url(#ps${id})`}>
            <Silt n={silt.n} seed="pair-silt" t={t} speed={silt.speed} y0={-120} y1={1060} opacity={0.34} />
          </g>
        </g>
      ) : null}
      {children}
    </g>
  );
};
