import React from "react";
import { useCurrentFrame, useVideoConfig } from "remotion";
import { ReactionBubble } from "../kit/ReactionBubble";
import { Stage, camera } from "../kit/Stage";
import { useTokens } from "../kit/PaletteContext";
import { Window } from "../kit/Window";
import { easeInOut, lerp, polar, prog } from "../kit/util";
import type { DiverMood } from "../kit/Mascot";
import { ChameleonRig } from "../kit/cast/chameleon/ChameleonRig";
import { copyColor, rampColor } from "../kit/cast/chameleon/ramp";
import { KeeperFace, Swatch, hueNow, rigX, windowOf, type HueStep } from "../kit/cast/chameleon/scene";

export type ChameleonFlankProps = {
  sceneId?: string;
  /** Ramp index before the step / after it (0 green, 1 yellow, 2 orange, 3 red). */
  hueFrom?: number;
  hue?: number;
  /** Scene-local seconds the step lands. */
  hueAt?: number;
  /** Multi-step ramp: each entry lands on its own word anchor. Overrides the single-step shorthand. */
  hueSteps?: HueStep[];
  window?: string;
  /** His flank band plus the wall band one bounce behind, on a four-stop colour ruler. */
  ruler?: boolean;
  /** The undigitised minute arc (no numerals, ever). */
  arc?: boolean;
  arcAt?: number;
  /** 0 = the corner swatch is flat silver, 1 = it holds his colour. */
  swatchFlip?: number;
  keeper?: "none" | "edge" | "bubble";
  keeperMood?: DiverMood;
  zoom?: [number, number];
  /** Lateral window slide in px. */
  slide?: number;
};

type Box = { x: number; y: number; w: number; h: number };

/** Bounding box of any window shape, so the camera can frame its centre. */
const boxOf = (shape: ReturnType<typeof windowOf>): Box => {
  if (shape.kind === "circle") return { x: shape.cx - shape.r, y: shape.cy - shape.r, w: shape.r * 2, h: shape.r * 2 };
  if (shape.kind === "ellipse") return { x: shape.cx - shape.rx, y: shape.cy - shape.ry, w: shape.rx * 2, h: shape.ry * 2 };
  if (shape.kind === "rrect") return { x: shape.x, y: shape.y, w: shape.w, h: shape.h };
  return { x: 0, y: 0, w: 1080, h: 1920 };
};

type Frame = {
  /** Animal centre and scale inside the window. */
  cx: number;
  cy: number;
  scale: number;
  /** Swatch top-left, and creature rulers only (no numerals). */
  swatch: [number, number];
  /** Ruler card top-left. */
  ruler: [number, number];
  /** Minute-arc corner pivot. */
  arc: [number, number];
};

/**
 * Per-window staging. `cx/cy/scale` keep the whole animal inside its shape at the
 * scene's end zoom; the swatch, the ruler card and the arc live OUTSIDE the window
 * on the free ground, in slots chosen per shape so a widget can never land on his
 * casque, his head or his flank (the stage-6 defect). Every slot clears the caption
 * band: nothing below y 1460, nothing above y 240.
 */
const FRAME_OF: Record<string, Frame> = {
  rrect_wide: { cx: 540, cy: 880, scale: 0.9, swatch: [140, 250], ruler: [520, 240], arc: [860, 430] },
  // the macro circle leaves the right-hand third free, so the swatch sits above and
  // the ruler card below it — never touching, both outside the rising zoom
  circle_macro: { cx: 330, cy: 780, scale: 0.5, swatch: [676, 300], ruler: [700, 470], arc: [900, 1180] },
  ellipse_tall: { cx: 790, cy: 880, scale: 0.5, swatch: [90, 400], ruler: [240, 388], arc: [220, 1320] },
  rrect_left: { cx: 330, cy: 1000, scale: 0.52, swatch: [724, 600], ruler: [700, 770], arc: [820, 470] },
  circle_small: { cx: 820, cy: 700, scale: 0.5, swatch: [110, 470], ruler: [110, 640], arc: [180, 1180] },
  // band_arc is the one wide-but-short shape: he fills the left 2/3 and the minute
  // arc sweeps the free right corner INSIDE the band, so it reads as part of the
  // flank shot. The band ends at y1360, above the caption block (y1370+).
  band_arc: { cx: 470, cy: 1060, scale: 0.72, swatch: [150, 520], ruler: [320, 500], arc: [790, 1170] },
};

const STOP = 44;
const GAP = 8;
const CARD_W = 240;
const CARD_H = 4 * (STOP + GAP) - GAP + 56;

/**
 * `chameleon_flank`: the close-up family. One flank in a chosen window shape, an
 * optional colour ruler (his band, and the wall's one bounce behind it) and an
 * optional undigitised arc. The hue arrives by props and cuts on a hard frame, so
 * the wall can never disagree with the narration (W7).
 *
 * Layout: the window holds ONLY the animal. The swatch, the ruler card and the arc
 * are drawn unclipped on the ground in the shape's own free margin, so no widget
 * can cover the head and none can be cut by a circular rim.
 */
export const ChameleonFlank: React.FC<ChameleonFlankProps> = ({
  hueFrom = 0,
  hue = 0,
  hueAt = 0,
  hueSteps = [],
  window: windowName = "rrect_wide",
  ruler = false,
  arc = false,
  arcAt = 0,
  swatchFlip = 0,
  keeper = "none",
  keeperMood = "calm",
  zoom = [1, 1],
  slide = 0,
}) => {
  const frame = useCurrentFrame();
  const { fps, durationInFrames } = useVideoConfig();
  const c = useTokens();
  const t = frame / fps;
  const u = frame / Math.max(1, durationInFrames - 1);

  const shape = windowOf(windowName);
  const box = boxOf(shape);
  const f = FRAME_OF[windowName] ?? (FRAME_OF.rrect_wide as Frame);
  const h = hueNow(t, hueFrom, hue, hueAt, hueSteps);
  const z = lerp(zoom[0] as number, zoom[1] as number, easeInOut(u));

  // `slide` is the window's lateral move (L09: "slide 40 px right"), so it runs as a
  // move across the first 60% of the scene and lands — a static offset would just be
  // a different still. The flank keeps its own idle life inside ChameleonRig.
  const slideK = prog(frame, 0, Math.max(1, Math.round(durationInFrames * 0.6)), easeInOut);
  const slideX = slide * slideK;
  const arcStart = Math.round(Math.max(0, arcAt) * fps);
  // the minute arc is a measurement being taken, so it sweeps through the beat on a
  // half-cosine: even, slow-ended, and never a straight line (M1)
  const arcSpan = Math.max(26, Math.round(durationInFrames * 0.92));
  const arcK = arc ? prog(frame, arcStart, arcStart + arcSpan, (x) => (1 - Math.cos(Math.PI * x)) / 2) : 0;
  const flipK = swatchFlip < 0 ? 0 : swatchFlip > 1 ? 1 : swatchFlip;

  const body = rampColor(h);
  const wallBody = copyColor(rampColor(h), 1);

  // `slide` is the window's lateral move: applied exactly once, on the outer group.
  const [swX, swY] = f.swatch;
  const [rulerX, rulerY] = f.ruler;
  const [arcX, arcY] = f.arc;
  const stopY = (i: number): number => rulerY + 28 + i * (STOP + GAP);
  // the cursor eases onto each new stop instead of jumping: the skin still cuts on
  // the word, the instrument's reading settles over ~9 frames
  const laggedHue = (back: number): number => hueNow(t - back / fps, hueFrom, hue, hueAt, hueSteps);
  const cursorHue = (4 * laggedHue(0) + 3 * laggedHue(3) + 2 * laggedHue(6) + laggedHue(9)) / 10;
  const cursorY = stopY(cursorHue) + STOP / 2 + Math.sin(frame * 0.19) * 2.5;

  // The minute dial (L11) is one quarter sweep that starts and is still running at the
  // cut, drawn on a paper face with an ink ring: the same instrument language as the
  // ruler card and the gauges, so the corner is a live object and never a loose wire
  // floating on empty ground (the brief's "arc r120 at (860,1230)").
  const DIAL_W = 320;
  const DIAL_H = 230;
  const RING_R = 88;
  const dialX = arcX - 90;
  const dialY = arcY - 55;
  const dialCx = dialX + DIAL_W / 2;
  const dialCy = dialY + DIAL_H / 2;
  const ringPt = (t: number): [number, number] => polar(dialCx, dialCy, RING_R, t * 90);
  const ringPath = (t0: number, t1: number): string => {
    const [x0, y0] = ringPt(t0);
    const [x1, y1] = ringPt(t1);
    return `M ${x0} ${y0} A ${RING_R} ${RING_R} 0 0 1 ${x1} ${y1}`;
  };
  // the head of the measurement: an arrowhead riding the leading edge of the fill
  const headPath = ((): string => {
    const [ax, ay] = polar(dialCx, dialCy, RING_R + 22, arcK * 90);
    const [bx, by] = polar(dialCx, dialCy, RING_R - 22, arcK * 90 - 8.5);
    const [dx, dy] = polar(dialCx, dialCy, RING_R - 22, arcK * 90 + 8.5);
    return `M ${ax.toFixed(1)} ${ay.toFixed(1)} L ${bx.toFixed(1)} ${by.toFixed(1)} L ${dx.toFixed(1)} ${dy.toFixed(1)} Z`;
  })();

  // The widgets and the dial are free props on the ground plane, so they drift on the
  // same idle clock as the animal: a locked camera still has layers that move, and a
  // card pinned to the frame reads as part of the background.
  const floatWidget = Math.sin(frame * 0.17) * 9 + Math.sin(frame * 0.36 + 1.4) * 4;
  const floatDial = Math.sin(frame * 0.19 + 0.8) * 11 + Math.sin(frame * 0.41 + 2.0) * 4;

  return (
    <Stage>
      <g transform={`translate(${slideX} 0)`}>
        <g transform={`translate(0 ${floatWidget})`}>
        {/* the expected-silver swatch (L03): silver in, his colour out */}
        <Swatch x={swX} y={swY} size={132} k={flipK} hue={h} />
        {flipK > 0 && flipK < 1 ? <rect x={swX - 14} y={swY - 14} width={160} height={160} rx={30} fill="none" stroke={c.sun} strokeWidth={7} opacity={1 - flipK} /> : null}

        {/* the colour ruler (L08-L11): a small instrument card. A vertical rail, four
            ramp stops beside it, and a two-bar cursor (his band, the wall's band one
            bounce behind) that slides up the rail. No numerals, ever. */}
        {ruler ? (
          <g>
            <rect x={rulerX + 8} y={rulerY + 8} width={CARD_W} height={CARD_H} rx={22} fill={c.cardShade} />
            <rect x={rulerX} y={rulerY} width={CARD_W} height={CARD_H} rx={22} fill={c.cardPaper} />
            <rect x={rulerX} y={rulerY} width={CARD_W} height={CARD_H} rx={22} fill="none" stroke={c.cardInk} strokeWidth={5} opacity={0.32} />
            {/* rail */}
            <rect x={rulerX + 40} y={rulerY + 26} width={6} height={4 * (STOP + GAP) - GAP} rx={3} fill={c.tide} />
            {/* the four ramp stops show where on the ramp he currently sits */}
            {[0, 1, 2, 3].map((i) => (
              <g key={i}>
                <rect x={rulerX + 158} y={stopY(i)} width={STOP} height={STOP} rx={8} fill={rampColor(i)} />
                <rect x={rulerX + 158} y={stopY(i)} width={STOP} height={STOP} rx={8} fill="none" stroke={c.cardInk} strokeWidth={4} opacity={0.4} />
              </g>
            ))}
            {/* the cursor: his band full strength with the wall's one bounce behind it,
                a single connected block straddling the rail so it reads as one reading */}
            <rect x={rulerX + 30} y={cursorY - 21} width={122} height={44} rx={10} fill={c.cardShade} />
            <rect x={rulerX + 36} y={cursorY - 16} width={110} height={14} rx={7} fill={body} />
            <rect x={rulerX + 36} y={cursorY + 3} width={92} height={10} rx={5} fill={wallBody} />
          </g>
        ) : null}
        </g>

        {/* the minute arc (L11): one short sweep, no digits. Drawn with the window so it
            sits in the flank shot's own corner, never floating on empty ground */}
        <g transform={camera(z, box.x + box.w / 2, box.y + box.h / 2)}>
          <Window
            shape={shape}
            ground={c.abyss}
            rim="blue"
            foreground={keeper === "edge" ? <KeeperFace x={box.x + box.w - 104} y={box.y + 34} scale={0.44} mood={keeperMood} look={[-0.3, 0.5]} /> : null}
          >
            {/* the flank: the same rig the whole film uses, one hue from props */}
            <ChameleonRig x={rigX(f.cx, f.scale)} y={f.cy} scale={f.scale} hue={h} tailCurl={0.62} headYaw={4} />
          </Window>

          {/* the minute dial (L11) rides the same camera inside the band's free corner */}
          {arc ? (
            <g transform={`translate(0 ${floatDial})`}>
              <rect x={dialX + 8} y={dialY + 8} width={DIAL_W} height={DIAL_H} rx={24} fill={c.cardShade} />
              <rect x={dialX} y={dialY} width={DIAL_W} height={DIAL_H} rx={24} fill={c.cardPaper} />
              <rect x={dialX} y={dialY} width={DIAL_W} height={DIAL_H} rx={24} fill="none" stroke={c.cardInk} strokeWidth={5} opacity={0.32} />
              <circle cx={dialCx} cy={dialCy} r={RING_R} fill="none" stroke={c.tide} strokeWidth={26} />
              {arcK > 0.02 ? (
                <g>
                  <path d={ringPath(0, arcK)} fill="none" stroke={body} strokeWidth={26} strokeLinecap="round" />
                  <path d={headPath} fill={body} />
                </g>
              ) : null}
              <circle cx={dialCx} cy={dialCy} r={13} fill={c.tide} />
              <circle cx={dialCx} cy={dialCy} r={6} fill={body} />
            </g>
          ) : null}
        </g>
      </g>
      {keeper === "bubble" ? <ReactionBubble x={856} y={330} size={220} mood={keeperMood} at={0.3} dur={Math.max(0.9, durationInFrames / fps - 0.7)} tail="right" /> : null}
    </Stage>
  );
};
