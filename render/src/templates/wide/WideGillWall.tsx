import React, { useId } from "react";
import { useCurrentFrame, useVideoConfig } from "remotion";
import { Camera, mixFraming, type Framing } from "../../kit/landscape/Camera";
import { GillDrawing, wallAt, wallLine, WALL_HALF, type GillSetup } from "../../kit/landscape/Gill";
import { Cell, Drop, Salt, Silt } from "../../kit/landscape/Substances";
import { RIVER } from "../../kit/landscape/tone";
import { WideStage } from "../../kit/landscape/WideStage";
import { useTokens } from "../../kit/PaletteContext";
import { tokens } from "../../kit/tokens";
import { cleanId, easeInOut, easeOut, prog } from "../../kit/util";

export type WideGillWallProps = {
  sceneId?: string;
  /** Which of the three approved drawings, and how it is framed. */
  setup?: "rack" | "filament" | "wall" | "wall_blood" | "wall_press" | "wall_sea" | "wall_seam" | "wall_sheet";
  /** The opening title, drawn across the top band of the rack. */
  title?: string;
  /** What is on the river side of the layer. */
  water?: "river" | "sea";
  /** How much water is crossing: none, a thread, a column, pressed, packed solid. */
  band?: "off" | "thin" | "steady" | "press" | "solid";
  /** Salt squares on the blood face. */
  salt?: "none" | "packed" | "thin";
  /** Whether the layer and the blood move. */
  state?: "open" | "held" | "solid";
  /** Scene-local seconds. */
  crossAt?: number | null;
  sheetAt?: number | null;
  otherAt?: number | null;
  bandAt?: number | null;
  holdAt?: number | null;
  outAt?: number | null;
  floodAt?: number | null;
  pressAt?: number | null;
  directionAt?: number | null;
  sizeAt?: number | null;
  pushAt?: number | null;
  thinAt?: number | null;
  bareAt?: number | null;
  nonAt?: number | null;
  throughAt?: number | null;
  turnAt?: number | null;
};

const BASE: Record<NonNullable<WideGillWallProps["setup"]>, GillSetup> = {
  rack: "rack",
  filament: "filament",
  wall: "wall",
  wall_blood: "wall",
  wall_press: "wall",
  wall_sea: "wall",
  wall_seam: "wall",
  wall_sheet: "wall",
};

/** The framings named in the storyboard's needs_new. */
const SHOT: Record<NonNullable<WideGillWallProps["setup"]>, Framing> = {
  rack: { cx: 960, cy: 540, zoom: 1 },
  filament: { cx: 899, cy: 540, zoom: 0.93 },
  wall: { cx: 960, cy: 540, zoom: 1 },
  wall_blood: { cx: 1220, cy: 540, zoom: 2.2 },
  wall_press: { cx: 960, cy: 460, zoom: 1.7 },
  wall_sea: { cx: 960, cy: 500, zoom: 0.95 },
  wall_seam: { cx: 960, cy: 757, zoom: 3.8 },
  wall_sheet: { cx: 960, cy: 540, zoom: 3.2 },
};

const BAND_N = { off: 0, thin: 2, steady: 6, press: 9, solid: 5 } as const;

/**
 * How hard each shot asks the drawing to move. `flow` speeds the blood's own
 * circulation, `life` is how alive the layer itself is, `river` is the drift of
 * the water on the near face. All three are 1/0/1 on the approved plates, so a
 * shot that does not ask for them gets the plate exactly as drawn.
 */
const LIFE: Record<NonNullable<WideGillWallProps["setup"]>, { flow: number; life: number; river: number }> = {
  rack: { flow: 1.35, life: 1, river: 1 },
  filament: { flow: 1, life: 0, river: 1 },
  wall: { flow: 2.6, life: 1, river: 1.7 },
  wall_blood: { flow: 3.2, life: 0.6, river: 1.7 },
  wall_press: { flow: 2.8, life: 0.8, river: 1.7 },
  wall_sea: { flow: 3.2, life: 0.3, river: 1 },
  wall_seam: { flow: 3.2, life: 1, river: 2.2 },
  wall_sheet: { flow: 3.4, life: 1, river: 1.7 },
};

/**
 * `WideGillWall`: the three approved gill drawings (rack, filament, wall) under a
 * camera, plus the states the river script needs: water crossing the layer, salt
 * packed on the blood face, and a layer that opens or holds. Substance shapes are
 * the kit's, never redrawn here.
 */
export const WideGillWall: React.FC<WideGillWallProps> = ({
  setup = "rack",
  title = "",
  water = "river",
  band = "off",
  salt = "packed",
  state = "open",
  crossAt = null,
  sheetAt = null,
  otherAt = null,
  bandAt = null,
  holdAt = null,
  outAt = null,
  floodAt = null,
  pressAt = null,
  directionAt = null,
  sizeAt = null,
  pushAt = null,
  thinAt = null,
  bareAt = null,
  nonAt = null,
  throughAt = null,
  turnAt = null,
}) => {
  const frame = useCurrentFrame();
  const { fps, durationInFrames } = useVideoConfig();
  const c = useTokens();
  const t = frame / fps;
  const dur = durationInFrames / fps;

  /** 0..1 eased from a scene-local second, for as long as `len`. */
  const beat = (at: number | null, len: number): number => (at === null ? 0 : prog(frame, Math.round(at * fps), Math.round((at + len) * fps), easeOut));

  const base = BASE[setup];
  const open = state === "open" ? 1 : state === "held" ? 0.3 : 0;
  const uid = cleanId(useId());

  // ---------------------------------------------------------------- framing
  const shot = SHOT[setup];
  const pushEnd = Math.max(0.2, dur - 0.3);
  let cam: Framing = mixFraming(shot, { ...shot, zoom: shot.zoom * 1.055 }, prog(frame, 0, pushEnd, easeInOut));
  if (setup === "wall_sheet") {
    // Close, but always low enough that three or four of the approved cells read
    // whole: the layer is drawn once, by `GillDrawing`, and nothing re-draws it.
    const pan = prog(frame, bareAt ?? 0, nonAt ?? dur - 0.3, easeInOut);
    cam = {
      cx: 940,
      cy: 560 + 120 * pan - 14 * beat(nonAt, 0.4) + 10 * beat(throughAt, 0.9),
      zoom: 1.3 + 0.08 * prog(frame, bareAt ?? 0, dur - 0.2, easeInOut) + 0.05 * beat(throughAt, 0.8),
    };
  }
  if (setup === "wall_seam") cam = { ...cam, zoom: cam.zoom + 0.3 * beat(thinAt, 0.8) };
  if (setup === "wall_press") cam = { ...cam, zoom: cam.zoom + 0.1 * beat(pressAt, 0.6) };
  if (setup === "filament" && pushAt !== null) {
    // the storyboard marks the push, but the whole filament must read first:
    // hold the drawing, then move in over the last second of the scene.
    const pushStart = Math.max(pushAt, dur - 1.1);
    cam = mixFraming(cam, { cx: 1032, cy: 560, zoom: 3 }, beat(pushStart, 1));
  }
  if (turnAt !== null) cam = mixFraming(cam, { cx: 1130, cy: 560, zoom: 3 }, beat(turnAt, 1.7));

  // one drop size per framing: the drawn head + tail always measures about
  // 120 px on screen, whatever the zoom.
  const dropZoom = setup === "wall_seam" ? 4.2 : setup === "wall_sheet" ? 1.4 : shot.zoom * 1.055;
  const dr = 20 / dropZoom;
  const dtail = 100 / dropZoom;

  // the layer is drawn top to bottom over its own beat, and the red face is
  // already packed behind it: the drawing names itself, nothing drains away
  const reveal = base === "wall" ? (sheetAt === null ? 1 : prog(frame, Math.round(sheetAt * fps), Math.round((sheetAt + 2.4) * fps), easeInOut)) : 1;
  const cellsReveal = base === "wall" ? (otherAt === null ? 1 : prog(frame, Math.round(otherAt * fps), Math.round((otherAt + 1.4) * fps), easeInOut)) : 1;
  const bow = 22 * beat(pressAt, 0.45);
  const seam = 9 - 6 * beat(thinAt, 0.7);
  const slate = water === "sea" || setup === "wall_sea" || setup === "wall_press";
  // once the camera pushes into the plate edge, its drops are behind the lens:
  // fade them out so none gets sliced by the frame.
  const dropFade = setup === "filament" && pushAt !== null ? 1 - beat(Math.max(pushAt, dur - 1.1), 0.6) : 1;

  const gill = (
    <GillDrawing
      setup={base}
      t={t}
      marks={false}
      bleed={160}
      drops={base === "filament" ? 8 : base === "rack" ? 7 : 0}
      salt={base === "wall" ? salt : "none"}
      motion={open}
      reveal={reveal}
      cellsReveal={cellsReveal}
      packBlood={base === "wall"}
      bow={bow}
      seam={seam}
      cellEven={base === "wall"}
      saltSizes={[15, 18]}
      saltTilt={15}
      riverSalt={salt === "packed" ? 2 : salt === "thin" ? 1 : 0}
      riverEven={base === "wall" && !slate}
      plateSalt={base === "filament"}
      dropGaps={base === "filament"}
      dropsOpacity={dropFade}
      seamInset={setup === "wall_sheet" ? 12 : 0}
      flow={LIFE[setup].flow}
      layerLife={LIFE[setup].life}
      riverFlow={LIFE[setup].river}
    />
  );

  // A hair of registration slip: the blood face settles a step lower than the
  // slate face (S06's "the red is drawn a hair lower").
  const slip = 15 * beat(outAt, 0.45);

  // ------------------------------------------------------- the water crossing
  // a filament frame has its own small drops between the plates; the fillet
  // never carries the wall's large crossing stream
  const n =
    base === "filament" ? 0 : setup === "wall_seam" ? 3 : setup === "wall_sea" ? 0 : band === "off" ? 3 : BAND_N[band];
  const press = beat(pressAt, 0.5);
  const hold = holdAt === null ? 1 : 1 - 0.7 * beat(holdAt, 0.5);
  /** Fade a looping drop at both ends of its run, so nothing pops or is sliced. */
  const fadeOf = (u: number, k = 16): number => Math.max(0, Math.min(1, u * k, (1 - u) * k));
  const laneOf = (i: number): number => 200 + (i * 650) / Math.max(1, n - 1);
  const drops = Array.from({ length: n }, (_, i) => {
    const y = setup === "wall_press" ? 215 + (i * 490) / Math.max(1, n - 1) : laneOf(i);
    const drift = Math.sin(t * 1.3 + i) * 4 * hold;
    // the tight seam: three drops pressed on the near face, running down it with
    // the river. Nothing crosses this face — the water only leans and slides by.
    if (setup === "wall_seam") {
      const run = ((t * 58 + i * 0.34) % 1 + 1) % 1;
      const ys = 430 + run * 540;
      const fade = fadeOf(run, 10);
      return <Drop key={i} x={wallAt(ys) - WALL_HALF - dr + drift} y={ys + drift} r={dr} tail={dtail} deg={2} opacity={0.95 * fade} />;
    }
    if (band === "thin") {
      const u = (((t * 0.16 + i * 0.5) % 1) + 1) % 1;
      const x = wallAt(y) - WALL_HALF - 260 + u * (WALL_HALF * 2 + 440);
      return <Drop key={i} x={x} y={y + drift} r={dr} tail={dtail} deg={3} opacity={0.95} />;
    }
    // pressed water marches through the layer: slow before the anchor, then a
    // fast stream that visibly arrives in the blood
    if (band === "press") {
      const speed = 0.14 + 0.5 * press;
      const u = (((t * speed + i / Math.max(1, n)) % 1) + 1) % 1;
      const x = wallAt(y) - WALL_HALF - 260 + u * (WALL_HALF * 2 + 472);
      // fade at both ends of the run: no drop pops in or gets sliced by the frame
      const fade = Math.min(1, u * 18, (1 - u) * 18);
      return <Drop key={i} x={x} y={y + Math.sin(i * 1.9) * 9} r={dr} tail={dtail} deg={2} opacity={0.95 * fade} />;
    }
    // solid: the water is held on the near face and runs down it. Nothing goes in.
    if (band === "solid") {
      const run = ((t * 0.42 + i / Math.max(1, n)) % 1 + 1) % 1;
      const ys = 120 + run * 960;
      const x = wallAt(ys) - WALL_HALF - dr - 6 + drift;
      return <Drop key={i} x={x} y={ys} r={dr} tail={dtail} deg={2} opacity={0.95 * fadeOf(run, 8)} />;
    }
    // off: the river presses upstream and sinks back before the face is reached
    if (band === "off") {
      const u = ((t * 0.3 + i / Math.max(1, n)) % 1 + 1) % 1;
      const x = wallAt(y) - WALL_HALF - 470 + u * 470;
      return <Drop key={i} x={x} y={y + drift + u * 30} r={dr} tail={dtail} deg={2} opacity={0.95 * fadeOf(u, 9)} />;
    }
    // steady: the column arrives at bandAt, holds its six lanes, and keeps
    // crossing for as long as the two sides differ
    const startAt = i === 0 ? 0.15 : (bandAt ?? 0) + (i - 1) * 0.07;
    const arrive = prog(frame, Math.round(startAt * fps), Math.round((startAt + 1.1) * fps), easeOut);
    const run = ((t * 0.26 + i / Math.max(1, n)) % 1 + 1) % 1;
    const settled = wallAt(y) - WALL_HALF - dr + Math.sin(t * 1.15 + i * 2.1) * 5 * hold;
    const x = settled + arrive * (-260 + run * (WALL_HALF * 2 + 520));
    return (
      <Drop
        key={i}
        x={x}
        y={y + Math.sin(i * 1.9) * 9}
        r={dr}
        tail={dtail}
        deg={2}
        opacity={0.95 * fadeOf(run, 9)}
      />
    );
  });

  // --------------------------------------------------------- salt on the blood
  const shiftAt = crossAt === null ? 0 : beat(crossAt, 0.4) * (1 - beat(crossAt + 0.55, 0.7));

  // salt squares beside the crossing shift aside, then close (S04)
  const pushAside =
    shiftAt > 0 && base === "wall" ? (
      <g>
        {[
          [wallAt(470) + 46, 470, 19, 12],
          [wallAt(540) + 52, 540, 18, -20],
          [wallAt(610) + 44, 610, 20, 30],
        ].map(([x, y, s, a], i) => (
          <Salt key={i} x={(x as number) + (i === 1 ? 0 : 34 * shiftAt)} y={y as number} s={s as number} deg={a as number} />
        ))}
      </g>
    ) : null;

  // ------------------------------------------------------- the sea's slate face
  const drain = setup === "wall_press" && water === "river" ? floodAt : null;
  const floorY = drain === null ? 1180 : 1180 - 1560 * prog(frame, Math.round(drain * fps), Math.round((drain + 0.55) * fps), easeInOut);
  // the face outline follows the layer, drawn from above the frame so no corner
  // of the path can cut a diagonal across a pulled-back framing
  const facePath = (off: number): string => {
    const pts: string[] = [];
    for (let y = -340; y < floorY; y += 40) pts.push(`${(wallAt(y) + off).toFixed(1)} ${y}`);
    pts.push(`${(wallAt(floorY) + off).toFixed(1)} ${floorY.toFixed(0)}`);
    return `M -360 -340 L ${pts.join(" L ")} L -360 ${floorY.toFixed(0)} Z`;
  };
  const faceBand = (y0: number, y1: number, off: number): string => {
    const pts: string[] = [`${(wallAt(y0) + off).toFixed(1)} ${y0}`];
    for (let y = y0 + 40; y < y1; y += 40) pts.push(`${(wallAt(y) + off).toFixed(1)} ${y}`);
    pts.push(`${(wallAt(y1) + off).toFixed(1)} ${y1.toFixed(0)}`);
    return `M -360 ${y0} L ${pts.join(" L ")} L -360 ${y1.toFixed(0)} Z`;
  };
  const seaFace =
    slate && floorY > -340 ? (
      <g>
        <rect x={-360} y={-340} width={wallAt(0) + 366} height={360} fill={c.bioDark} />
        <path d={facePath(-4)} fill={c.bio} />
        <path d={facePath(-344)} fill={c.bioDark} />
        <path d={faceBand(880, floorY, -4)} fill={c.bioDark} opacity={0.45} />
        {/* the sea's surface: one lit edge with one shade step under it */}
        <rect x={-360} y={20} width={wallAt(20) + 360} height={9} fill={c.bioLight} opacity={0.85} />
        <rect x={-360} y={29} width={wallAt(29) + 360} height={4} fill={c.bioDark} opacity={0.55} />
        <path d={`M -360 ${(floorY - 30).toFixed(0)} L ${(wallAt(floorY - 30) - 6).toFixed(1)} ${(floorY - 30).toFixed(0)} L ${(wallAt(floorY) - 6).toFixed(1)} ${floorY.toFixed(0)} L -360 ${floorY.toFixed(0)} Z`} fill={c.bioLight} opacity={0.22} />
      </g>
    ) : null;

  // S06: water works its way outward through the layer and stops at the far edge
  const outDrop =
    setup === "wall_sea" && outAt !== null
      ? (() => {
          const p = prog(frame, Math.round(outAt * fps), Math.round((outAt + 1.7) * fps), easeInOut);
          return <Drop x={wallAt(540) + WALL_HALF + 120 - 900 * p} y={540} r={dr} tail={dtail} deg={180} />;
        })()
      : null;

  // the river's own drift, so the water side is never a flat field. Clipped to
  // the river: silt must never drift over the blood face.
  const riverSilt =
    base === "wall" && (!slate || floorY < -300) ? (
      <g clipPath={`url(#gwr${uid})`}>
        <clipPath id={`gwr${uid}`}>
          <path d={`M -400 -80 L ${wallLine(0, bow)} L -400 1200 Z`} />
        </clipPath>
        <g transform="rotate(90 960 540)">
          <Silt n={100} seed="gw-river" t={t} speed={150} y0={-470} y1={320} opacity={0.5} />
        </g>
      </g>
    ) : null;

  // ------------------------------------------ the one crossing of the close-up
  const through =
    throughAt === null
      ? null
      : (() => {
          const p = beat(throughAt, 0.55);
          const q = prog(frame, Math.round((throughAt + 0.45) * fps), Math.round((throughAt + 1) * fps), easeInOut);
          return (
            <g>
              {p > 0 && p < 1 ? <Drop x={740 + 420 * p} y={620} r={dr} tail={dtail} deg={2} /> : null}
              {q > 0 && q < 1 ? <Cell x={760 + 380 * q} y={700} rx={44} deg={8} /> : null}
            </g>
          );
        })();

  // ------------------------------------------------------ the quick water band
  const quick =
    base === "filament" && directionAt !== null ? (
      <g>
        {Array.from({ length: 4 }, (_, i) => {
          const u = prog(frame, Math.round((directionAt + i * 0.07) * fps), Math.round((directionAt + 0.7 + i * 0.07) * fps), easeInOut);
          if (u <= 0 || u >= 1) return null;
          return <Drop key={i} x={120 + u * 2000} y={280 + i * 130} r={13} tail={78} deg={2} opacity={dropFade} />;
        })}
        {Array.from({ length: 5 }, (_, i) => {
          const slow = pushAt === null ? 1 : 1 - 0.8 * beat(pushAt, 0.9);
          const spread = sizeAt === null ? 1 : prog(frame, Math.round(sizeAt * fps), Math.round((sizeAt + 0.8) * fps), easeInOut);
          const x = 700 + i * 110 + spread * (220 + i * 350 - (700 + i * 110)) + Math.sin(t * 0.6 + i) * 14 + slow * 26 * t;
          return <Drop key={`s${i}`} x={x} y={640 + Math.sin(t * 0.9 + i * 2) * 40} r={13} tail={78} deg={4} opacity={0.9 * dropFade} />;
        })}
      </g>
    ) : null;

  // S01: one drop already on its way through the middle comb, soaking in as the
  // tissue takes it, with the next one following so the water never stops arriving.
  const rackDrop =
    setup === "rack" && crossAt !== null ? (
      <g>
        {[0, 1].map((i) => {
          const s = crossAt + i * 0.62;
          const a = prog(frame, Math.round((s - 0.55) * fps), Math.round(s * fps), easeOut);
          const soak = prog(frame, Math.round(s * fps), Math.round((s + 0.5) * fps), easeInOut);
          if (a <= 0 || soak >= 1) return null;
          return (
            <Drop
              key={i}
              x={600 + 500 * a}
              y={440 + 40 * a + 6 * i}
              r={16 * (1 - 0.75 * soak)}
              tail={84 * (1 - 0.9 * soak)}
              deg={4}
              opacity={1 - 0.75 * soak}
            />
          );
        })}
      </g>
    ) : null;

  const titleLines = title
    ? (() => {
        const words = title.trim().split(/\s+/);
        let cut = 1;
        let best = Infinity;
        for (let i = 1; i < words.length; i++) {
          const diff = Math.abs(words.slice(0, i).join(" ").length - words.slice(i).join(" ").length);
          if (diff < best) {
            best = diff;
            cut = i;
          }
        }
        return [words.slice(0, cut).join(" "), words.slice(cut).join(" ")];
      })()
    : [];
  const titleOpacity = title
    ? prog(frame, 0, 6) * (1 - prog(frame, Math.max(0, durationInFrames - 10), durationInFrames))
    : 0;

  return (
    <WideStage bg={base === "rack" ? RIVER.mudDark : base === "filament" ? RIVER.mud : c.redShade}>
      <Camera from={cam} bleed={160} drift={setup === "wall_seam" ? 2 : 5} seed={`gw${setup}`}>
        <g transform={`translate(0 ${slip.toFixed(1)})`}>{gill}</g>
        {/* S11: the strip left behind the camera reads as out-of-focus blood */}
        {turnAt !== null ? (
          <path d={`M -400 -80 L ${wallLine(40, bow)} L -400 1160 Z`} fill={c.redShade} opacity={0.32 * beat(turnAt, 1.2)} />
        ) : null}
        {seaFace}
        {riverSilt}
        {drops}
        {outDrop}
        {through}
        {quick}
        {rackDrop}
        {pushAside}
      </Camera>
      {titleOpacity > 0 && titleLines.length > 0 ? (
        <g opacity={titleOpacity}>
          {titleLines.map((line, i) => (
            <text
              key={i}
              x={96}
              y={164 + i * 86}
              fontFamily={tokens.font.family}
              fontSize={70}
              fill={c.snow}
              stroke={c.abyss}
              strokeWidth={9}
              strokeLinejoin="round"
              paintOrder="stroke"
            >
              {line}
            </text>
          ))}
        </g>
      ) : null}
    </WideStage>
  );
};
