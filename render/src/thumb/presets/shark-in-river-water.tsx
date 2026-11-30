import React from "react";
import { AbsoluteFill } from "remotion";
import { SharkRig, sharkX } from "../../kit/cast/shark";
import { Grain } from "../../kit/Grain";
import { Specks } from "../../kit/landscape/Specks";
import { RIVER } from "../../kit/landscape/tone";
import { PaletteProvider, useTokens } from "../../kit/PaletteContext";
import { river } from "../../kit/palettes/river";
import { tokens } from "../../kit/tokens";
import type { ThumbLayout, ThumbPreset } from "./types";

// "What Happens If You Put a Shark in River Water" — the premise in one frame.
// The approved SharkStyle river (Bank.tsx) cropped to a poster: dusk sky, one far
// bank with reeds, murky brown water. The bull shark is half through the surface,
// its back and dorsal clear of the murk; the hook sits on the sky, away from the
// head, so the animal and the words never fight.

/** The rig's idle bob is noise in a still: compose the rest pose. */
const SWIM = 0.62;

type HookLine = { text?: string; accent?: string };

type Poster = {
  W: number;
  H: number;
  /** The one surface line; the shark is centred on it, half in. */
  surface: number;
  /** Top of the dusk glow band, and top of the far bank strip. */
  skyLow: number;
  bankTop: number;
  /** The animal: `cx`/`cy` are its drawn middle. */
  shark: { cx: number; cy: number; scale: number };
  badge: { x: number; y: number; w: number; h: number; font: number };
  hook: { x: number; size: number; baselines: number[]; lines: HookLine[] };
  /** Reeds standing on the far bank, based at the surface. */
  reeds: Array<{ x: number; base: number; h: number; w: number; lit?: boolean }>;
  /** The near mud shelf: [x0, y0, x1, y1, x2, y2] through the bottom-left corner. */
  shelf: { d: string; edge: string };
};

const POSTERS: Record<ThumbLayout, Poster> = {
  // 16:9: badge and hook own the top band of sky, the shark owns the water below
  // with its head to the right, so the reading order is words, then animal.
  wide: {
    W: 1280,
    H: 720,
    surface: 520,
    skyLow: 400,
    bankTop: 458,
    shark: { cx: 806, cy: 517, scale: 0.9 },
    badge: { x: 40, y: 34, w: 224, h: 56, font: 36 },
    hook: { x: 44, size: 150, baselines: [230], lines: [{ text: "RIVER ", accent: "SHARK?" }] },
    reeds: [
      { x: 112, base: 520, h: 186, w: 1.05 },
      { x: 172, base: 520, h: 138, w: 0.85, lit: true },
      { x: 1244, base: 520, h: 168, w: 0.9 },
      { x: 1284, base: 520, h: 120, w: 0.75, lit: true },
    ],
    shelf: { d: "M 0 720 L 0 648 C 96 664 196 690 262 720 Z", edge: "M 0 648 C 96 664 196 690 262 720" },
  },
  // 9:16: the same two words stack in the tall sky, the shark sits lower and
  // wider across the water, reeds on both banks.
  tall: {
    W: 1080,
    H: 1920,
    surface: 1180,
    skyLow: 940,
    bankTop: 1058,
    shark: { cx: 540, cy: 1215, scale: 1.05 },
    badge: { x: 56, y: 140, w: 320, h: 76, font: 50 },
    hook: { x: 64, size: 258, baselines: [470, 742], lines: [{ text: "RIVER" }, { accent: "SHARK?" }] },
    reeds: [
      { x: 96, base: 1180, h: 250, w: 1.15 },
      { x: 168, base: 1180, h: 186, w: 0.9, lit: true },
      { x: 950, base: 1180, h: 236, w: 1.1 },
      { x: 1018, base: 1180, h: 168, w: 0.85, lit: true },
    ],
    shelf: { d: "M 0 1920 L 0 1728 C 150 1768 330 1832 470 1920 Z", edge: "M 0 1728 C 150 1768 330 1832 470 1920" },
  },
};

/** One reed: a flat blade tapering to a point, base at (x, base). */
const Reed: React.FC<{ reed: Poster["reeds"][number] }> = ({ reed: r }) => (
  <g transform={`translate(${r.x} ${r.base}) scale(${r.w} ${r.h / 166})`}>
    <path d="M -20 0 C -24 -64 -14 -124 6 -166 C 14 -110 8 -50 2 0 Z" fill={r.lit ? RIVER.grassLit : RIVER.grass} opacity={r.lit ? 0.85 : 1} />
  </g>
);

const Badge: React.FC<{ box: Poster["badge"] }> = ({ box }) => {
  const c = useTokens();
  return (
    <g transform={`translate(${box.x} ${box.y})`}>
      <rect width={box.w} height={box.h} rx={box.h / 2} fill={c.sun} />
      <text x={box.w / 2} y={box.h * 0.72} textAnchor="middle" fontFamily={tokens.font.family} fontSize={box.font} fill={c.abyss}>
        WHAT IF…
      </text>
    </g>
  );
};

const Hook: React.FC<{ poster: Poster }> = ({ poster }) => {
  const c = useTokens();
  const { x, size, baselines, lines } = poster.hook;
  return (
    <g fontFamily={tokens.font.family} fontSize={size} strokeLinejoin="round">
      {lines.map((line, i) => (
        <text key={i} x={x} y={baselines[i]} fill={c.cardPaper} stroke={c.abyss} strokeWidth={size * 0.17} paintOrder="stroke fill">
          {line.text}
          {line.accent ? <tspan fill={c.sun}>{line.accent}</tspan> : null}
        </text>
      ))}
    </g>
  );
};

export const sharkInRiverWater: ThumbPreset = ({ layout }) => (
  <AbsoluteFill style={{ backgroundColor: river.abyss }}>
    <PaletteProvider palette="river">
      <Poster layout={layout} />
    </PaletteProvider>
  </AbsoluteFill>
);

/** Drawn inside the provider: every colour below is the river palette's. */
const Poster: React.FC<{ layout: ThumbLayout }> = ({ layout }) => {
  const c = useTokens();
  const p = POSTERS[layout];
  const { W, H, surface, shark } = p;
  const sx = sharkX(shark.cx, shark.scale);
  /** Water reads murkier with depth: one step under the line, one below that. */
  const murkLine = surface + (H - surface) * 0.45;

  return (
    <>
      <svg width={W} height={H} viewBox={`0 0 ${W} ${H}`}>
        <rect width={W} height={H} fill={c.abyss} />

        {/* dusk sky: two flat steps, no gradient */}
        <rect width={W} height={p.skyLow} fill={RIVER.skyHigh} />
        <rect y={p.skyLow} width={W} height={p.bankTop - p.skyLow} fill={RIVER.skyLow} opacity={0.75} />

        {/* the far bank: one flat strip, one lit top edge */}
        <rect y={p.bankTop} width={W} height={surface - p.bankTop} fill={RIVER.farBank} />
        <rect y={p.bankTop} width={W} height={5} fill={RIVER.farBankLit} />

        {/* reeds on the bank, behind the animal */}
        {p.reeds.map((r, i) => (
          <Reed key={i} reed={r} />
        ))}

        {/* the river: silty near the surface, deep below */}
        <rect y={surface} width={W} height={murkLine - surface} fill={RIVER.surface} />
        <rect y={murkLine} width={W} height={H - murkLine} fill={c.deep} />
        <Specks n={46} seed={`thumb-silt-${layout}`} x0={0} x1={W} y0={surface + 10} y1={H - 8} r0={1.5} r1={4} color={RIVER.siltDim} opacity={0.4} />

        {/* the animal: centred on the line, so the back, dorsal and head break it */}
        <SharkRig x={sx} y={shark.cy} scale={shark.scale} swim={SWIM} lit />

        {/* the water column in front of the body: murky near the line, darker below */}
        <rect y={surface} width={W} height={murkLine - surface} fill={RIVER.surface} opacity={0.72} />
        <rect y={murkLine} width={W} height={H - murkLine} fill={c.deep} opacity={0.8} />

        {/* ONE surface line, and the ripple the body makes in it */}
        <rect y={surface - 1} width={W} height={2} fill={c.snow} opacity={0.3} />
        <rect y={surface - 7} width={W} height={7} fill={RIVER.surfaceLit} opacity={0.12} />
        <ellipse cx={shark.cx} cy={surface} rx={shark.scale * 250} ry={9} fill="none" stroke={c.snow} strokeWidth={3} opacity={0.26} />

        {/* the near bank in the foreground */}
        <path d={p.shelf.d} fill={RIVER.mudDark} />
        <path d={p.shelf.edge} fill="none" stroke={RIVER.mudLit} strokeWidth={5} opacity={0.3} />

        <Badge box={p.badge} />
        <Hook poster={p} />
      </svg>
      <Grain opacity={0.05} />
    </>
  );
};
