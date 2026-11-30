import React from "react";
import { AbsoluteFill } from "remotion";
import { Beam } from "../kit/Beam";
import { EyePair } from "../kit/Creatures";
import { Diver } from "../kit/Mascot";
import { Grain } from "../kit/Grain";
import { tokens } from "../kit/tokens";

export type ThumbProps = {
  /** Fixed brand badge, same on every video. */
  badge: string;
  /** Caption, 2 short lines, ALL CAPS, max ~9 chars per line on the tall layout. */
  lines: [string, string];
  /** Line (or word) drawn in the accent colour. */
  accent: string;
  layout: "tall" | "wide";
};

const c = tokens.color;
// Eyes around the light: [x, y, size, colour] as fractions of the hero box.
const EYES: Array<[number, number, number, string]> = [
  [0.1, 0.18, 1.0, c.bioLight], [0.88, 0.12, 1.1, c.bioLight], [0.04, 0.55, 1.3, "#C8F59A"], [0.93, 0.5, 1.2, c.red],
  [0.2, 0.86, 1.0, c.bioLight], [0.8, 0.84, 1.25, c.bioLight],
];
// Wide layout: the caption owns the left half, so the audience sits right of x = 0.22 of the hero box.
const EYES_WIDE: Array<[number, number, number, string]> = [
  [0.3, 0.16, 1.0, c.bioLight], [0.9, 0.1, 1.1, c.bioLight], [0.97, 0.5, 1.2, c.red], [0.12, 0.86, 1.1, "#C8F59A"],
  [0.62, 0.9, 1.0, c.bioLight], [0.34, 0.56, 0.9, c.bioLight],
];

const Caption: React.FC<{ x: number; y: number; size: number; lines: [string, string]; accent: string; anchor: "middle" | "start" }> = ({ x, y, size, lines, accent, anchor }) => (
  <g fontFamily={tokens.font.family} fontSize={size} textAnchor={anchor} strokeLinejoin="round">
    {lines.map((t, i) => (
      <text key={t} x={x} y={y + i * size * 1.02} fill={t === accent ? c.sun : c.cardPaper} stroke={c.abyss} strokeWidth={size * 0.17} paintOrder="stroke fill">
        {t}
      </text>
    ))}
  </g>
);

export const Thumbnail: React.FC<ThumbProps> = ({ badge, lines, accent, layout }) => {
  const tall = layout === "tall";
  const W = tall ? 1080 : 1920;
  const H = tall ? 1920 : 1080;
  // hero box (where the light, the diver and the eyes live)
  const hx = tall ? 0 : 940;
  const hy = tall ? 760 : 0;
  const hw = tall ? 1080 : 980;
  const hh = tall ? 1160 : 1080;
  const lamp: [number, number] = tall ? [640, 1290] : [1400, 830];
  const dx = tall ? 470 : 1270;
  const dy = tall ? 1700 : 1010;
  const ds = tall ? 1.55 : 1.25;
  return (
    <AbsoluteFill style={{ backgroundColor: c.abyss }}>
      <svg width={W} height={H} viewBox={`0 0 ${W} ${H}`}>
        {/* ground: two flat steps, a vertical wash of deeper blue at the bottom */}
        <rect width={W} height={H} fill={c.abyss} />
        <circle cx={lamp[0]} cy={lamp[1]} r={Math.max(W, H) * 0.75} fill={c.trench} opacity={0.55} />
        {/* the light: hard-ring halo behind the lamp, then the beam */}
        {[1, 0.74, 0.5].map((k, i) => (
          <circle key={k} cx={lamp[0]} cy={lamp[1]} r={(tall ? 330 : 300) * k} fill={c.sun} opacity={0.07 + i * 0.08} />
        ))}
        <Beam x={lamp[0]} y={lamp[1]} aim={tall ? 0 : -6} spread={tall ? 22 : 20} range={tall ? 1050 : 1250} />
        {/* the audience */}
        {(tall ? EYES : EYES_WIDE).map(([fx, fy, s, col], i) => (
          <EyePair key={i} x={hx + fx * hw} y={hy + fy * hh} size={(tall ? 50 : 46) * s} color={col} />
        ))}
        <Diver x={dx} y={dy} scale={ds} mood="shocked" holdLight look={[0.4, -0.6]} />
        {/* badge: fixed brand element */}
        <g transform={tall ? "translate(60 175)" : "translate(80 110)"}>
          <rect width={tall ? 410 : 400} height={tall ? 96 : 92} rx={48} fill={c.sun} />
          <text x={(tall ? 410 : 400) / 2} y={tall ? 70 : 67} textAnchor="middle" fontFamily={tokens.font.family} fontSize={tall ? 66 : 64} fill={c.abyss}>
            {badge}
          </text>
        </g>
        <Caption x={tall ? 540 : 80} y={tall ? 520 : 500} size={tall ? 236 : 250} lines={lines} accent={accent} anchor={tall ? "middle" : "start"} />
      </svg>
      <Grain opacity={0.05} />
    </AbsoluteFill>
  );
};
