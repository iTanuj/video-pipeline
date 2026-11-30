import React from "react";
import { useCurrentFrame, useVideoConfig } from "remotion";
import { Beam } from "../kit/Beam";
import { EyePair } from "../kit/Creatures";
import { Diver, type DiverMood, diverLens } from "../kit/Mascot";
import { Stage } from "../kit/Stage";
import { tokens } from "../kit/tokens";
import { easePop, lerp, polar, prog } from "../kit/util";

export type EndCardProps = {
  sceneId: string;
  /** How many of 5 stars are filled. */
  stars?: number;
  headline?: string;
  /** Seconds (scene-local) at which the headline wipes in. */
  headlineAt?: number;
  /** Scene-local seconds of the click that turns the flashlight OFF; the frame cuts to black 3 frames later (loops into the opening click). */
  offAt?: number;
  mood?: DiverMood;
};

const starPath = (cx: number, cy: number, r: number): string => {
  const pts: string[] = [];
  for (let i = 0; i < 10; i++) {
    const [x, y] = polar(cx, cy, i % 2 === 0 ? r : r * 0.45, i * 36);
    pts.push(`${x.toFixed(1)} ${y.toFixed(1)}`);
  }
  return `M ${pts.join(" L ")} Z`;
};

/** A review card hanging in the black water. One star is filled; the reviewer's glowing eye peers from behind it. */
export const EndCard: React.FC<EndCardProps> = ({ stars = 1, headline = "Too bright.", headlineAt = 1.5, offAt, mood = "sheepish" }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const c = tokens.color;
  const swing = Math.sin(frame * 0.12) * (1.8 + 3.2 * Math.exp(-frame / 40));
  const shake = frame >= 14 && frame < 24 ? Math.sin(frame * 2.3) * 9 * (1 - (frame - 14) / 10) : 0;
  const cardIn = prog(frame, 0, 14, easePop);
  const hl = prog(frame, Math.round(headlineAt * fps), Math.round(headlineAt * fps) + 14);
  const starPop = (i: number) => prog(frame, 14 + i * 5, 26 + i * 5, easePop);
  const slam = prog(frame, 14, 30, easePop);
  const lens = diverLens(540, 1360, 1.45);
  const beamOn = 1 - prog(frame, Math.round(1.1 * fps), Math.round(1.1 * fps) + 6);
  const fOff = offAt === undefined ? 1e9 : Math.round(offAt * fps);
  const lampOn = frame < fOff;
  const black = frame >= fOff + 3;
  const cw = 960;
  const ch = 740;
  const cx = 540;
  const cy = 560;
  return (
    <Stage>
      <g transform={`translate(${shake} ${lerp(-420, 0, cardIn)})`}>
        <g transform={`rotate(${swing} ${cx} 90)`}>
          <line x1={cx - 250} y1={90} x2={cx - 250} y2={cy - ch / 2 + 14} stroke={c.snowDim} strokeWidth={6} />
          <line x1={cx + 250} y1={90} x2={cx + 250} y2={cy - ch / 2 + 14} stroke={c.snowDim} strokeWidth={6} />
          <rect x={cx - cw / 2 + 14} y={cy - ch / 2 + 16} width={cw} height={ch} rx={tokens.radius.card + 8} fill={c.cardShade} />
          <rect x={cx - cw / 2} y={cy - ch / 2} width={cw} height={ch} rx={tokens.radius.card + 8} fill={c.cardPaper} />
          <circle cx={cx - cw / 2 + 120} cy={cy - ch / 2 + 120} r={74} fill={c.deep} />
          <EyePair x={cx - cw / 2 + 120} y={cy - ch / 2 + 120} size={19} color={c.bioLight} />
          <rect x={cx - cw / 2 + 235} y={cy - ch / 2 + 86} width={380} height={30} rx={15} fill={c.cardShade} />
          <rect x={cx - cw / 2 + 235} y={cy - ch / 2 + 134} width={250} height={22} rx={11} fill={c.cardShade} />
          {[0, 1, 2, 3, 4].map((i) => {
            const filled = i < stars;
            const x = cx - 310 + i * 155;
            const sy = cy - 20;
            const sc = starPop(i) * (filled ? 1 + 0.42 * slam : 1);
            return (
              <g key={i} transform={`translate(${x} ${sy}) scale(${sc}) translate(${-x} ${-sy})`}>
                <path d={starPath(x, sy, 78)} fill={filled ? c.sun : c.cardShade} stroke={filled ? c.sunShade : "#D9C3A0"} strokeWidth={6} strokeLinejoin="round" />
              </g>
            );
          })}
          <clipPath id="hl">
            <rect x={cx - cw / 2} y={cy + 60} width={cw * hl} height={260} />
          </clipPath>
          <text x={cx} y={cy + 235} textAnchor="middle" fontFamily={tokens.font.family} fontSize={170} fill={c.cardInk} clipPath="url(#hl)">
            {headline}
          </text>
        </g>
      </g>
      <Beam x={lens[0]} y={lens[1]} aim={0} spread={10} range={420} intensity={0.9 * beamOn} />
      <Diver x={540} y={1360} scale={1.45} mood={frame >= fOff - 8 ? "calm" : mood} look={[0, frame >= fOff - 8 ? 0.2 : -0.8]} holdLight lamp={lampOn || frame < fOff + 2} />
      {frame >= fOff && frame < fOff + 3 ? <circle cx={lens[0]} cy={lens[1] + 17} r={70} fill={c.beamCore} opacity={0.5} /> : null}
      {black ? <rect x={0} y={0} width={1080} height={1920} fill="#000000" /> : null}
    </Stage>
  );
};
