import React from "react";
import { AbsoluteFill } from "remotion";
import { ChameleonRig, RIG_BOUNDS } from "../../kit/cast/chameleon/ChameleonRig";
import { Grain } from "../../kit/Grain";
import { PaletteProvider } from "../../kit/PaletteContext";
import { mirrorBox as c } from "../../kit/palettes/mirror-box";
import { tokens } from "../../kit/tokens";
import type { ThumbLayout, ThumbPreset } from "./types";

// "What Happens If You Put a Chameleon Inside a Mirror Box?"
// One signal-red chameleon (ramp hue 3) faces the mirror seam; behind the glass the
// same animal repeats, one `copyColor` step dimmer each bounce, receding and shrinking.
// The badge ("WHAT IF…") plus three caption lines spell the premise question
// "WHAT IF… CHAMELEON / IS IN A / MIRROR BOX?" — a question about the premise,
// not a stare-down. Each line stays under 12 characters so the type can stay
// huge and still read at the 168x94 feed size; the payoff line takes the sun.

/** Hue 3 = the ramp's red end (ramp.ts RAMP), never a hand-typed hex. */
const SIGNAL_RED = 3;
/** The rig's own bobs and blinks are noise in a still: compose the rest pose. */
const IDLE = false;

type Copy = { left: number; chestY: number; scale: number };

type Poster = {
  W: number;
  H: number;
  /** Which panel is glass, and where the seam sits (vertical x = "right", horizontal y = "top"). */
  glass: { side: "right" | "top"; seam: number };
  /** Left edge of the drawn box: the tail spiral unflipped, the snout when flipped. */
  animal: { left: number; chestY: number; scale: number; tailCurl: number };
  copies: Copy[];
  /** A reflection stares back: on the wide poster the copies face him. */
  flipCopies: boolean;
  badge: { x: number; y: number; w: number; h: number; font: number };
  text: { x: number; size: number; baselines: number[] };
  /** One word of the line takes the sun accent; a line may be accent-only. */
  lines: Array<{ text?: string; accent?: string }>;
};

const POSTERS: Record<ThumbLayout, Poster> = {
  // 16:9: he owns the left, the glass column recedes up the right edge, the caption
  // sits in the top-left corner above his crest (the pilot's brand position).
  wide: {
    W: 1280,
    H: 720,
    glass: { side: "right", seam: 768 },
    animal: { left: 236, chestY: 560, scale: 0.6, tailCurl: 0.55 },
    copies: [
      { left: 790, chestY: 500, scale: 0.34 },
      { left: 900, chestY: 336, scale: 0.255 },
      { left: 1000, chestY: 200, scale: 0.19 },
    ],
    flipCopies: true,
    badge: { x: 40, y: 34, w: 224, h: 56, font: 36 },
    text: { x: 44, size: 92, baselines: [196, 290, 384] },
    lines: [{ text: "CHAMELEON" }, { text: "IS IN A" }, { accent: "MIRROR BOX?" }],
  },
  // 9:16: the glass is the top wall of the box, copies climb away from the seam,
  // he stands in the graphite below it and the caption runs under his feet.
  tall: {
    W: 1080,
    H: 1920,
    glass: { side: "top", seam: 1050 },
    animal: { left: 5, chestY: 1260, scale: 0.92, tailCurl: 0.55 },
    copies: [
      { left: 555, chestY: 890, scale: 0.48 },
      { left: 650, chestY: 670, scale: 0.39 },
      { left: 740, chestY: 460, scale: 0.31 },
    ],
    flipCopies: false,
    badge: { x: 56, y: 140, w: 320, h: 76, font: 50 },
    text: { x: 60, size: 124, baselines: [1505, 1625, 1745] },
    lines: [{ text: "CHAMELEON" }, { text: "IS IN A" }, { accent: "MIRROR BOX?" }],
  },
};

/** Place a rig by the left edge of its drawn box; the box is the same flipped or not. */
const rigX = (left: number, scale: number): number => left - RIG_BOUNDS.left * scale;

const Glass: React.FC<{ poster: Poster }> = ({ poster }) => {
  const { W, H, glass } = poster;
  if (glass.side === "right") {
    return (
      <g>
        <rect x={glass.seam} y={0} width={W - glass.seam} height={H} fill={c.trench} />
        <line x1={glass.seam + 18} y1={0} x2={glass.seam + 18} y2={H} stroke={c.tide} strokeWidth={6} />
        <line x1={glass.seam} y1={0} x2={glass.seam} y2={H} stroke={c.cardPaper} strokeWidth={22} opacity={0.14} />
        <line x1={glass.seam} y1={0} x2={glass.seam} y2={H} stroke={c.cardPaper} strokeWidth={8} />
      </g>
    );
  }
  return (
    <g>
      <rect x={0} y={0} width={W} height={glass.seam} fill={c.trench} />
      <line x1={0} y1={glass.seam - 18} x2={W} y2={glass.seam - 18} stroke={c.tide} strokeWidth={6} />
      <line x1={0} y1={glass.seam} x2={W} y2={glass.seam} stroke={c.cardPaper} strokeWidth={26} opacity={0.14} />
      <line x1={0} y1={glass.seam} x2={W} y2={glass.seam} stroke={c.cardPaper} strokeWidth={9} />
    </g>
  );
};

const Badge: React.FC<{ box: Poster["badge"]; text: string }> = ({ box, text }) => (
  <g transform={`translate(${box.x} ${box.y})`}>
    <rect width={box.w} height={box.h} rx={box.h / 2} fill={c.sun} />
    <text x={box.w / 2} y={box.h * 0.72} textAnchor="middle" fontFamily={tokens.font.family} fontSize={box.font} fill={c.abyss}>
      {text}
    </text>
  </g>
);

const Caption: React.FC<{ poster: Poster }> = ({ poster }) => {
  const { x, size, baselines } = poster.text;
  return (
    <g fontFamily={tokens.font.family} fontSize={size} strokeLinejoin="round">
      {poster.lines.map((line, i) => (
        <text key={i} x={x} y={baselines[i]} fill={c.cardPaper} stroke={c.abyss} strokeWidth={size * 0.16} paintOrder="stroke fill">
          {line.text}
          {line.accent ? <tspan fill={c.sun}>{line.accent}</tspan> : null}
        </text>
      ))}
    </g>
  );
};

export const chameleonMirrorBox: ThumbPreset = ({ layout }) => {
  const p = POSTERS[layout];
  const { animal } = p;
  return (
    <AbsoluteFill style={{ backgroundColor: c.abyss }}>
      <PaletteProvider palette="mirror-box">
        <svg width={p.W} height={p.H} viewBox={`0 0 ${p.W} ${p.H}`}>
          <rect width={p.W} height={p.H} fill={c.abyss} />
          <Glass poster={p} />
          {/* behind the glass: the same pose, one bounce dimmer and one step smaller */}
          {p.copies.map((k, i) => (
            <ChameleonRig
              key={`copy-${i}`}
              x={rigX(k.left, k.scale)}
              y={k.chestY}
              scale={k.scale}
              hue={SIGNAL_RED}
              tailCurl={animal.tailCurl}
              headYaw={4}
              flip={p.flipCopies}
              copyIndex={i + 1}
              idle={IDLE}
            />
          ))}
          <ChameleonRig
            x={rigX(animal.left, animal.scale)}
            y={animal.chestY}
            scale={animal.scale}
            hue={SIGNAL_RED}
            tailCurl={animal.tailCurl}
            headYaw={4}
            idle={IDLE}
          />
          <Badge box={p.badge} text="WHAT IF…" />
          <Caption poster={p} />
        </svg>
        <Grain opacity={0.05} />
      </PaletteProvider>
    </AbsoluteFill>
  );
};
