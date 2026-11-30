import React from "react";
import { useCurrentFrame, useVideoConfig } from "remotion";
import { Beam } from "../kit/Beam";
import { EyePair } from "../kit/Creatures";
import { Diver, type DiverMood, diverLens } from "../kit/Mascot";
import { Stage } from "../kit/Stage";
import { tokens } from "../kit/tokens";
import { easeInOut, easePop, lerp, polar, prog, rnd } from "../kit/util";

export type EyesRevealProps = {
  sceneId: string;
  /** Starting zoom on the hero eye; pulls back to 1. */
  zoomFrom?: number;
  /** Seconds the pull-back takes. */
  pullSeconds?: number;
  /** Mood at the start / after the pull-back lands. */
  mood?: [DiverMood, DiverMood];
  rings?: number;
  seed?: string;
};

const DIVER: [number, number] = [540, 1150];
const SCALE = 1.05;

type Eye = { x: number; y: number; size: number; color: string; tilt: number; at: number };

const buildEyes = (seed: string, rings: number): Eye[] => {
  const out: Eye[] = [];
  const colors = [tokens.color.bioLight, tokens.color.bioLight, tokens.color.bio, "#C8F59A", tokens.color.red];
  for (let r = 0; r < rings; r++) {
    const radius = 440 + r * 210;
    const count = 9 + r * 3;
    for (let i = 0; i < count; i++) {
      const ang = (i / count) * 360 + rnd(seed, r * 40 + i) * 24;
      const [x, y] = polar(DIVER[0], DIVER[1] - 160, radius * (0.9 + rnd(seed, r * 40 + i + 500) * 0.25), ang);
      if (x < 40 || x > 1040 || y < 170 || y > 1500) continue;
      const k = rnd(seed, r * 40 + i + 900);
      out.push({
        x,
        y,
        size: 16 + (3 - r) * 7 + rnd(seed, r * 40 + i + 300) * 10,
        color: colors[Math.floor(k * colors.length)] as string,
        tilt: (rnd(seed, r * 40 + i + 700) - 0.5) * 30,
        at: r * 8 + i * 1.5,
      });
    }
  }
  return out;
};

/** Pull-back from one huge eye to the whole ring of watchers around the tiny diver. */
export const EyesReveal: React.FC<EyesRevealProps> = ({ sceneId, zoomFrom = 6.5, pullSeconds = 1.9, mood = ["worried", "shocked"], rings = 4, seed = "eyes" }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const pullF = Math.round(pullSeconds * fps);
  const p = prog(frame, 0, pullF, easeInOut);
  const z = lerp(zoomFrom, 1, p);
  const hero = { x: 270, y: 820 };
  const tx = (540 - hero.x) * (1 - p);
  const ty = (900 - hero.y) * (1 - p);
  const eyes = buildEyes(seed, rings);
  const lens = diverLens(DIVER[0], DIVER[1], SCALE);
  const landed = frame >= pullF - 6;
  const m = landed ? mood[1] : mood[0];
  const blink = Math.max(0, 1 - Math.abs(((frame + 20) % 90) - 3) / 3) * 0.9;

  return (
    <Stage>
      <g transform={`translate(${tx} ${ty}) translate(${hero.x} ${hero.y}) scale(${z}) translate(${-hero.x} ${-hero.y})`}>
        <Beam x={lens[0]} y={lens[1]} aim={0} spread={14} range={900} />
        {eyes.map((e, i) => (
          <EyePair key={i} x={e.x} y={e.y} size={e.size} color={e.color} tilt={e.tilt} open={prog(frame, Math.round(e.at), Math.round(e.at) + 10, easePop) * (1 - 0.9 * Math.max(0, 1 - Math.abs(((frame + i * 17) % 70) - 3) / 3) * (i % 3 === 0 ? 1 : 0))} />
        ))}
        {/* the hero eye: the same pair that fills the frame at the start; its iris holds a tiny star reflection */}
        <g>
          <EyePair x={hero.x} y={hero.y} size={46} color={tokens.color.bioLight} open={1} />
          <circle cx={hero.x - 44 + 14} cy={hero.y - 14} r={7} fill={tokens.color.beamCore} opacity={1 - p} />
          <circle cx={hero.x + 44 + 14} cy={hero.y - 14} r={7} fill={tokens.color.beamCore} opacity={1 - p} />
        </g>
        <Diver x={DIVER[0]} y={DIVER[1]} scale={SCALE} mood={m} look={[-0.6, -0.3]} blink={blink} holdLight />
      </g>
      <g data-scene={sceneId} />
    </Stage>
  );
};
