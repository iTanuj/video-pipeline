import React, { useId } from "react";
import { useCurrentFrame, useVideoConfig } from "remotion";
import { useTokens } from "./PaletteContext";
import { cleanId, rnd } from "./util";

export type SnowProps = {
  seed?: string;
  count?: number;
  /** Fall speed in px per second at depth 1. */
  speed?: number;
  /** If given, flakes inside this path are drawn bright and the rest nearly black. */
  litPath?: string;
  /** Bounds the flakes live in. */
  width?: number;
  height?: number;
  /** Index of one flake to ring in sun yellow (returns via flakePos for label placement). */
  highlight?: number;
  /** 0..1 reveal of the highlight ring. */
  highlightProgress?: number;
  /** Bright / dim colours. */
  lit?: string;
  dim?: string;
};

type Flake = { x0: number; y0: number; depth: number; phase: number; big: boolean; r: number };

const makeFlakes = (seed: string, count: number, w: number, h: number): Flake[] =>
  Array.from({ length: count }, (_, i) => {
    const depth = 0.25 + rnd(seed, i * 5 + 2) * 0.75;
    const big = rnd(seed, i * 5 + 4) > 0.86;
    return {
      x0: rnd(seed, i * 5) * w,
      y0: rnd(seed, i * 5 + 1) * h,
      depth,
      phase: rnd(seed, i * 5 + 3) * Math.PI * 2,
      big,
      r: (big ? 9 : 2.5) + depth * (big ? 9 : 5),
    };
  });

/** Position of flake i at time t seconds (so labels and rings can follow it). */
export const flakePos = (
  i: number,
  t: number,
  { seed = "snow", count = 120, speed = 26, width = 1080, height = 1920 }: SnowProps,
): [number, number, number] => {
  const f = makeFlakes(seed, count, width, height)[i] as Flake;
  const y = (((f.y0 + t * speed * f.depth) % (height + 80)) + (height + 80)) % (height + 80) - 40;
  const x = f.x0 + Math.sin(t * 0.55 + f.phase) * (10 + f.depth * 16);
  return [x, y, f.r];
};

const FlakeShape: React.FC<{ f: Flake; x: number; y: number; fill: string }> = ({ f, x, y, fill }) =>
  f.big ? (
    <g>
      <circle cx={x} cy={y} r={f.r} fill={fill} />
      <circle cx={x + f.r * 0.9} cy={y - f.r * 0.4} r={f.r * 0.62} fill={fill} />
      <circle cx={x - f.r * 0.8} cy={y + f.r * 0.5} r={f.r * 0.5} fill={fill} />
      <circle cx={x + f.r * 0.2} cy={y + f.r * 0.9} r={f.r * 0.4} fill={fill} />
    </g>
  ) : (
    <circle cx={x} cy={y} r={f.r} fill={fill} />
  );

/** Deterministic drifting flakes. Pure function of the frame. */
export const MarineSnow: React.FC<SnowProps> = (props) => {
  const { seed = "snow", count = 90, width = 1080, height = 1920, litPath, highlight, highlightProgress = 1 } = props;
  const c = useTokens();
  const lit = props.lit ?? c.snow;
  const dim = props.dim ?? c.snowDim;
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const t = frame / fps;
  const id = cleanId(useId());
  const flakes = makeFlakes(seed, count, width, height);
  const pos = flakes.map((_, i) => flakePos(i, t, props));
  const hl = highlight !== undefined ? pos[highlight] : undefined;

  return (
    <g>
      <g opacity={litPath ? 0.22 : 0.9}>
        {flakes.map((f, i) => (
          <FlakeShape key={i} f={f} x={(pos[i] as number[])[0] as number} y={(pos[i] as number[])[1] as number} fill={dim} />
        ))}
      </g>
      {litPath ? (
        <>
          <clipPath id={`sn${id}`}>
            <path d={litPath} />
          </clipPath>
          <g clipPath={`url(#sn${id})`}>
            {flakes.map((f, i) => (
              <circle key={`h${i}`} cx={(pos[i] as number[])[0] as number} cy={(pos[i] as number[])[1] as number} r={f.r * 2.4} fill={c.beamMid} opacity={0.22} />
            ))}
            {flakes.map((f, i) => (
              <FlakeShape key={i} f={f} x={(pos[i] as number[])[0] as number} y={(pos[i] as number[])[1] as number} fill={lit} />
            ))}
          </g>
        </>
      ) : null}
      {hl ? (
        <g opacity={highlightProgress}>
          <circle cx={hl[0]} cy={hl[1]} r={(hl[2] + 22) * (1.6 - 0.6 * highlightProgress)} fill="none" stroke={c.sun} strokeWidth={5} />
          <circle
            cx={hl[0]}
            cy={hl[1]}
            r={(hl[2] + 44) * (1.6 - 0.6 * highlightProgress)}
            fill="none"
            stroke={c.sun}
            strokeWidth={3}
            strokeDasharray="10 12"
          />
        </g>
      ) : null}
    </g>
  );
};

/** Find a large flake that sits inside `box` at time t, so a label can point at it. Falls back to the first big flake. */
export const pickFlake = (
  props: SnowProps,
  t: number,
  box: { x0: number; y0: number; x1: number; y1: number },
): number => {
  const { seed = "snow", count = 120, width = 1080, height = 1920 } = props;
  const flakes = makeFlakes(seed, count, width, height);
  const cx = (box.x0 + box.x1) / 2;
  const cy = (box.y0 + box.y1) / 2;
  let best = 0;
  let bestD = Infinity;
  for (let i = 0; i < flakes.length; i++) {
    if (!(flakes[i] as Flake).big) continue;
    const [x, y] = flakePos(i, t, props);
    const d = Math.hypot(x - cx, y - cy);
    if (d < bestD) {
      bestD = d;
      best = i;
    }
  }
  return best;
};
