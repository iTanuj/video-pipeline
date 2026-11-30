import React from "react";
import { useCurrentFrame, useVideoConfig } from "remotion";
import { Beam, beamOuterPath } from "../kit/Beam";
import { EyePair } from "../kit/Creatures";
import { Label } from "../kit/Label";
import { MarineSnow } from "../kit/MarineSnow";
import { PovHand } from "../kit/PovHand";
import { RaggedFlake } from "../kit/RaggedFlake";
import { Stage, camera } from "../kit/Stage";
import { tokens } from "../kit/tokens";
import { easeInOut, easePop, keys, lerp, polar, prog, rnd } from "../kit/util";

export type PovEye = { x: number; y: number; size: number; at: number; color?: string; tilt?: number };

export type PovBeamProps = {
  sceneId: string;
  /** Beam colour: plain flashlight or red-filtered. */
  mode?: "white" | "red";
  /** Seconds at which the red filter flips OFF (red to white wipe). Only for mode "red". */
  filterOffAt?: number;
  lens?: [number, number];
  /** Aim at scene start and end, degrees from straight up; or keyframes [[sec, deg], ...]. */
  aim?: [number, number];
  aimKeys?: [number, number][];
  spread?: number;
  range?: number;
  snowCount?: number;
  snowSeed?: string;
  /** Marine-snow fall speed in px per second. */
  snowSpeed?: number;
  /** Slow push-in: zoom at scene start and end; or keyframes [[sec, zoom], ...]. */
  zoom?: [number, number];
  zoomKeys?: [number, number][];
  zoomAbout?: [number, number];
  /** A giant lit flake on the beam axis at `dist` px from the lens; it drifts, sinks and tumbles. */
  macro?: { dist: number; r: number; driftPerSecond?: number; spin?: number; sink?: number };
  /** Big label that wipes in at `at` seconds, anchored at x,y. */
  label?: { text: string; at: number; x: number; y: number; size?: number };
  /** Depth readout that ticks from `from` to `to` over `over` seconds (top left). */
  readout?: { unit: string; from: number; to: number; over: number };
  eyes?: PovEye[];
  tremor?: number;
  /** Eyelids open at the start (a POV that follows a creature view). */
  blinkIn?: boolean;
};

/** First-person beam shot: your hand and flashlight, marine snow lit only inside the cone. Every move is a keyed camera or aim move. */
export const PovBeam: React.FC<PovBeamProps> = ({
  sceneId,
  mode = "white",
  filterOffAt,
  lens = [620, 1240],
  aim = [0, 0],
  aimKeys,
  spread = 17,
  range = 1250,
  snowCount = 120,
  snowSeed = "snow",
  snowSpeed = 26,
  zoom = [1, 1.04],
  zoomKeys,
  zoomAbout = [540, 1000],
  macro,
  label,
  readout,
  eyes = [],
  tremor = 2,
  blinkIn = false,
}) => {
  const frame = useCurrentFrame();
  const { fps, durationInFrames } = useVideoConfig();
  const t = frame / fps;
  const u = frame / Math.max(1, durationInFrames - 1);
  const a = aimKeys ? keys(t, aimKeys) : lerp(aim[0], aim[1], easeInOut(u));
  const z = zoomKeys ? keys(t, zoomKeys) : lerp(zoom[0], zoom[1], u);
  const filter = filterOffAt !== undefined ? 1 - prog(frame, Math.round(filterOffAt * fps), Math.round(filterOffAt * fps) + 7, easeInOut) : mode === "red" ? 1 : 0;
  const redNow = filter > 0.5;
  const beam = { x: lens[0], y: lens[1], aim: a, spread, range, mode: redNow ? ("red" as const) : ("white" as const) };
  const snow = { seed: snowSeed, count: snowCount, speed: snowSpeed };
  const shake = Math.sin(t * 9 + rnd(sceneId, 1) * 6) * tremor;
  const lp = label ? prog(frame, Math.round(label.at * fps), Math.round(label.at * fps) + 14) : 0;
  const flake = macro ? polar(lens[0], lens[1], macro.dist - t * (macro.driftPerSecond ?? 14), a) : null;
  const mr = macro?.r ?? 0;
  const c = tokens.color;
  const rd = readout ? lerp(readout.from, readout.to, prog(frame, 0, Math.round(readout.over * fps), (x) => 1 - Math.pow(1 - x, 3))) : 0;
  const lid = blinkIn ? 1 - prog(frame, 0, 7, easeInOut) : 0;
  const swingOff = macro && aimKeys ? Math.abs(a - (aimKeys[0] as [number, number])[1]) : 0;

  return (
    <Stage>
      <g transform={camera(z, zoomAbout[0], zoomAbout[1])}>
        <MarineSnow {...snow} litPath={beamOuterPath(beam)} lit={redNow ? "#FFB0BA" : c.snow} />
        <Beam {...beam} />
        {flake ? (
          <g>
            <RaggedFlake x={flake[0]} y={flake[1] + (macro?.sink ?? 0) * t} r={mr} rotate={(macro?.spin ?? 0) * t} seed={sceneId} lit={Math.max(0.15, 1 - swingOff / 30)} />
            <g opacity={lp}>
              <circle cx={flake[0]} cy={flake[1] + (macro?.sink ?? 0) * t} r={(mr + 50) * (1.4 - 0.4 * lp)} fill="none" stroke={c.sun} strokeWidth={7} />
              <circle cx={flake[0]} cy={flake[1] + (macro?.sink ?? 0) * t} r={(mr + 84) * (1.4 - 0.4 * lp)} fill="none" stroke={c.sun} strokeWidth={4} strokeDasharray="14 16" />
            </g>
          </g>
        ) : null}
        {eyes.map((e, i) => (
          <EyePair key={i} x={e.x + Math.sin(t * 1.4 + i) * 7} y={e.y + Math.cos(t * 1.1 + i * 2) * 8} size={e.size} color={e.color} tilt={(e.tilt ?? 0) + Math.sin(t * 1.7 + i) * 4} open={prog(frame, Math.round(e.at * fps), Math.round(e.at * fps) + 8, easePop) * (1 - 0.92 * Math.max(0, 1 - Math.abs(((frame + i * 23) % 64) - 3) / 3))} />
        ))}
        <PovHand x={lens[0]} y={lens[1]} aim={a} filter={filter} shake={shake} />
      </g>
      {readout ? (
        <g>
          <rect x={tokens.safe.left} y={tokens.safe.top + 6} width={12} height={150} rx={6} fill={c.sun} />
          <text x={tokens.safe.left + 40} y={tokens.safe.top + 130} fontFamily={tokens.font.family} fontSize={124} fill={c.beamCore} letterSpacing={1}>
            {Math.round(rd).toLocaleString("en-US")}
            <tspan fontSize={64} fill={c.sun} dx={14}>
              {readout.unit}
            </tspan>
          </text>
        </g>
      ) : null}
      {label ? <Label text={label.text} x={label.x} y={label.y} size={label.size ?? 88} progress={lp} /> : null}
      {blinkIn ? (
        <g>
          <rect x={0} y={0} width={1080} height={960 * lid} fill="#000" />
          <rect x={0} y={1920 - 960 * lid} width={1080} height={960 * lid} fill="#000" />
        </g>
      ) : null}
    </Stage>
  );
};
