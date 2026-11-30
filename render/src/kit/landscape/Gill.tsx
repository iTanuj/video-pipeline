// The gill plate, three camera setups on one piece of anatomy:
//   rack      inside the gill chamber: arches, each carrying a comb of filaments
//   filament  one filament: a row of thin plates with blood moving through them
//   wall      one plate cut across: river | one layer of flat cells | blood
// Same flat rules as every plate: opaque steps, no gradients, no labels. Water
// is always a pale drop with a tail, salt a pale square, blood cells pale-rimmed
// ovals with a dark nucleus (shark red cells are nucleated), so the viewer can
// carry the three shapes across the zoom.
import React, { useId } from "react";
import { useCurrentFrame } from "remotion";
import { useTokens } from "../PaletteContext";
import { ANATOMY } from "../cast/shark";
import { cleanId, rnd } from "../util";
import { Cell, Drop, Salt, Silt } from "./Substances";
import { WideStage } from "./WideStage";
import { RIVER } from "./tone";

export type GillSetup = "rack" | "filament" | "wall";

type P = [number, number];

const f1 = (n: number) => n.toFixed(1);
const wrap = (v: number, m: number) => ((v % m) + m) % m;

const quad = (a: P, b: P, c: P, t: number): P => [
  (1 - t) ** 2 * a[0] + 2 * (1 - t) * t * b[0] + t * t * c[0],
  (1 - t) ** 2 * a[1] + 2 * (1 - t) * t * b[1] + t * t * c[1],
];

/** A filled band along a quadratic curve, half-width given per t, round ends. */
const ribbon = (a: P, b: P, c: P, half: (t: number) => number, n = 18): string => {
  const left: P[] = [];
  const right: P[] = [];
  for (let i = 0; i <= n; i++) {
    const t = i / n;
    const [x, y] = quad(a, b, c, t);
    const dx = 2 * (1 - t) * (b[0] - a[0]) + 2 * t * (c[0] - b[0]);
    const dy = 2 * (1 - t) * (b[1] - a[1]) + 2 * t * (c[1] - b[1]);
    const len = Math.hypot(dx, dy) || 1;
    const h = half(t);
    left.push([x - (dy / len) * h, y + (dx / len) * h]);
    right.push([x + (dy / len) * h, y - (dx / len) * h]);
  }
  const tip = half(1);
  const root = half(0);
  const s = (p: P) => `${f1(p[0])} ${f1(p[1])}`;
  return [
    `M ${left.map(s).join(" L ")}`,
    `A ${f1(tip)} ${f1(tip)} 0 0 0 ${s(right[right.length - 1] as P)}`,
    `L ${right.reverse().map(s).join(" L ")}`,
    `A ${f1(root)} ${f1(root)} 0 0 0 ${s(left[0] as P)} Z`,
  ].join(" ");
};

// ------------------------------------------------------------------ 1. the rack

type Arch = { a: P; b: P; c: P };
const archAt = (x: number): Arch => ({ a: [x - 40, -120], b: [x + 250, 540], c: [x - 150, 1200] });

const Comb: React.FC<{ arch: Arch; t: number; far?: boolean; seed: string; life?: number }> = ({
  arch,
  t,
  far = false,
  seed,
  life = 0,
}) => {
  const c = useTokens();
  const N = 27;
  const base = far ? c.redDeep : c.red;
  const shade = far ? "#35060D" : c.redShade;
  return (
    <g>
      {Array.from({ length: N }, (_, i) => {
        const u = i / (N - 1);
        const root = quad(arch.a, arch.b, arch.c, u);
        // `life` is the current running through the chamber: the comb leans with
        // it, a little further and a little faster than the plate's own sway.
        const sway = Math.sin(t * (2.2 + 1.2 * life) + i * 0.42) * (7 + 13 * life);
        const len = 262 + 46 * Math.sin(u * Math.PI) + (rnd(seed, i) - 0.5) * 30 + 16 * life * Math.sin(t * 1.15 + i * 0.55);
        const mid: P = [root[0] + len * 0.55, root[1] + 14 + sway * 0.4];
        const tip: P = [root[0] + len, root[1] + 62 + sway];
        const half = (s: number) => 17 - 9 * s;
        return (
          <g key={i}>
            <path d={ribbon(root, mid, tip, half)} fill={shade} />
            <path d={ribbon([root[0], root[1] - 5], [mid[0], mid[1] - 5], [tip[0] - 4, tip[1] - 5], (s) => half(s) * 0.62)} fill={base} />
            {!far &&
              Array.from({ length: 9 }, (_, k) => {
                const s = 0.2 + k * 0.088;
                const [x, y] = quad(root, mid, tip, s);
                const h = half(s) - 2;
                return (
                  <path
                    key={k}
                    d={`M ${f1(x + 5)} ${f1(y - h)} L ${f1(x - 3)} ${f1(y + h * 0.35)}`}
                    stroke="#E8737A"
                    strokeWidth={4}
                    strokeLinecap="round"
                  />
                );
              })}
          </g>
        );
      })}
    </g>
  );
};

const ArchBar: React.FC<{ arch: Arch; far?: boolean }> = ({ arch, far = false }) => {
  const { a, b, c: end } = arch;
  const d = `M ${a[0]} ${a[1]} Q ${b[0]} ${b[1]} ${end[0]} ${end[1]}`;
  return (
    <g fill="none" strokeLinecap="round">
      <path d={d} stroke={far ? "#4A302A" : ANATOMY.sheetShade} strokeWidth={far ? 52 : 70} />
      <path d={d} stroke={far ? "#6A483C" : ANATOMY.sheet} strokeWidth={far ? 30 : 42} transform="translate(-11 0)" />
    </g>
  );
};

export type GillProps = {
  /** Draw the yellow look-here rings. Template shots pass false. */
  marks?: boolean;
  /** Extend the ground rects past the frame by this many px, for camera moves. */
  bleed?: number;
  /** How many water drops the drawing sends. 0 = none (a template drives its own). */
  drops?: number;
  /** Global opacity for the drawing's own drops. 1 = normal. */
  dropsOpacity?: number;
};

const Rack: React.FC<GillProps & { t: number; flow?: number; layerLife?: number }> = ({ t, marks = true, bleed = 0, drops = 9, layerLife = 0, flow = 1 }) => {
  const c = useTokens();
  const near = [250, 800, 1350];
  const mark: P = [1112, 566];
  const bx = -bleed;
  const bw = 1920 + bleed * 2;
  const by = -bleed;
  const bh = 1080 + bleed * 2;
  return (
    <g>
      <rect x={bx} y={by} width={bw} height={bh} fill={RIVER.mudDark} />
      {/* the far side of the chamber: the next set of arches, dimmed */}
      {[-60, 500, 1050, 1620].map((x, i) => (
        <g key={x}>
          <Comb arch={archAt(x)} t={t + i} far seed={`far${i}`} life={layerLife} />
          <ArchBar arch={archAt(x)} far />
        </g>
      ))}
      <rect x={bx} y={by} width={bw} height={bh} fill={c.abyss} opacity={0.34} />
      <Silt n={60} seed="rack-back" t={t} speed={130} opacity={0.25} />

      {near.map((x, i) => (
        <g key={x}>
          <Comb arch={archAt(x)} t={t + i * 1.7} seed={`near${i}`} life={layerLife} />
          <ArchBar arch={archAt(x)} />
        </g>
      ))}

      {/* the river coming through, mouth side to slit side */}
      <Silt n={34} seed="rack-front" t={t} speed={260 * flow} opacity={0.6} />
      {Array.from({ length: drops }, (_, i) => {
        const x = wrap(i * 241 + t * 300 * flow, 2200) - 120;
        const y = 120 + rnd("rack-drop", i) * 760;
        return <Drop key={i} x={x} y={y} r={12} tail={86} deg={6} opacity={0.9} />;
      })}

      {/* look here: the filament the next shot goes into */}
      {marks ? <circle cx={mark[0]} cy={mark[1]} r={104} fill="none" stroke={c.sun} strokeWidth={9} /> : null}
    </g>
  );
};

// -------------------------------------------------------------- 2. one filament

const PLATE_W = 196;
export const PLATE_GAP = 266;
export const STEM_Y = 676;
/** The eight plate feet across the filament; index 4 is the marked one. */
export const FILAMENT_XS: readonly number[] = Array.from({ length: 8 }, (_, i) => -130 + i * PLATE_GAP);

/** One thin respiratory plate: a half-moon standing on the filament. */
const lamella = (x: number, h: number, w: number, lean: number): string =>
  `M ${x} ${STEM_Y + 30} C ${x - 6 + lean * 0.4} ${STEM_Y - h * 0.62} ${x + w * 0.12 + lean} ${STEM_Y - h} ${x + w * 0.55 + lean} ${
    STEM_Y - h
  } C ${x + w * 0.98 + lean} ${STEM_Y - h} ${x + w + lean * 0.4} ${STEM_Y - h * 0.55} ${x + w} ${STEM_Y + 30} Z`;

const cubic = (a: P, b: P, c: P, d: P, t: number): P => {
  const m = 1 - t;
  return [
    m * m * m * a[0] + 3 * m * m * t * b[0] + 3 * m * t * t * c[0] + t * t * t * d[0],
    m * m * m * a[1] + 3 * m * m * t * b[1] + 3 * m * t * t * c[1] + t * t * t * d[1],
  ];
};

/** The channel just inside a plate's rim, as evenly spaced samples (same curves as `lamella`). */
const channel = (x: number, h: number, w: number, lean: number): P[] => {
  const foot = STEM_Y + 30;
  const top = STEM_Y - h;
  const left: [P, P, P, P] = [
    [x, foot],
    [x - 6 + lean * 0.4, STEM_Y - h * 0.62],
    [x + w * 0.12 + lean, top],
    [x + w * 0.55 + lean, top],
  ];
  const right: [P, P, P, P] = [
    [x + w * 0.55 + lean, top],
    [x + w * 0.98 + lean, top],
    [x + w + lean * 0.4, STEM_Y - h * 0.55],
    [x + w, foot],
  ];
  const raw: P[] = [left, right].flatMap((seg) => Array.from({ length: 40 }, (_, i) => cubic(...seg, i / 39)));
  const run: number[] = [0];
  for (let i = 1; i < raw.length; i++) {
    const [ax, ay] = raw[i - 1] as P;
    const [bx, by] = raw[i] as P;
    run.push((run[i - 1] as number) + Math.hypot(bx - ax, by - ay));
  }
  const total = run[run.length - 1] as number;
  let j = 1;
  return Array.from({ length: 121 }, (_, k) => {
    const want = (k / 120) * total;
    while (j < raw.length - 1 && (run[j] as number) < want) j++;
    const [ax, ay] = raw[j - 1] as P;
    const [bx, by] = raw[j] as P;
    const f = (want - (run[j - 1] as number)) / Math.max(1e-6, (run[j] as number) - (run[j - 1] as number));
    return [ax + (bx - ax) * f, ay + (by - ay) * f];
  });
};

/** Blood runs up the far side of a plate and down the near side, against the water. */
const along = (pts: P[], u: number): [number, number, number] => {
  const i = Math.min(pts.length - 2, Math.max(1, Math.round(u * (pts.length - 1))));
  const [px, py] = pts[i] as P;
  const [ax, ay] = pts[i - 1] as P;
  const [bx, by] = pts[i + 1] as P;
  return [px, py, (Math.atan2(by - ay, bx - ax) * 180) / Math.PI];
};

const FilamentShot: React.FC<GillProps & { t: number; plateSalt?: boolean; dropGaps?: boolean }> = ({
  t,
  marks = true,
  bleed = 0,
  drops = 8,
  plateSalt = false,
  dropGaps = false,
  dropsOpacity = 1,
}) => {
  const c = useTokens();
  const id = cleanId(useId());
  const xs = FILAMENT_XS;
  const marked = 4;
  const height = (i: number) => 452 + (rnd("lam-h", i) - 0.5) * 66;
  return (
    <g>
      <rect x={-bleed} y={-bleed} width={1920 + bleed * 2} height={1080 + bleed * 2} fill={RIVER.mud} />
      <rect x={-bleed} y={-bleed} width={1920 + bleed * 2} height={150 + bleed} fill={RIVER.mudLit} opacity={0.22} />
      <Silt n={52} seed="fil-back" t={t} speed={110} opacity={0.26} />

      {/* the plates behind the filament, hanging down into the dark */}
      {xs.map((x, i) => (
        <g key={`b${x}`} transform={`translate(${x + 140} ${STEM_Y + 120 + 0.55 * (STEM_Y + 30)}) scale(1 -0.55)`}>
          <path d={lamella(0, height(i + 11) * 0.9, PLATE_W, 20)} fill={c.redDeep} />
          <path d={lamella(18, height(i + 11) * 0.9 - 26, PLATE_W - 40, 20)} fill="#3A060D" />
        </g>
      ))}

      {/* the row of plates behind: same shape, one step darker, half a gap along */}
      {xs.map((x, i) => (
        <g key={`m${x}`}>
          <path d={lamella(x + 133, height(i + 5) + 74, PLATE_W - 28, 34)} fill="#7A3E38" />
          <path d={lamella(x + 147, height(i + 5) + 52, PLATE_W - 56, 34)} fill={c.redDeep} />
        </g>
      ))}

      {/* front plates */}
      {xs.map((x, i) => {
        const h = height(i);
        const lean = 26 + Math.sin(t * 1.6 + i) * 6;
        const outer = lamella(x, h, PLATE_W, lean);
        const inner = lamella(x + 17, h - 19, PLATE_W - 34, lean);
        const path = channel(x + 44, h - 54, PLATE_W - 88, lean);
        return (
          <g key={`p${x}`}>
            {/* the thickness of the plate */}
            <path d={outer} transform="translate(22 8)" fill={ANATOMY.sheetShade} />
            <path d={outer} fill={ANATOMY.sheet} />
            <clipPath id={`in${i}${id}`}>
              <path d={inner} />
            </clipPath>
            <path d={inner} fill={c.red} />
            <g clipPath={`url(#in${i}${id})`}>
              <path d={lamella(x + 58, h - 100, PLATE_W - 116, lean)} fill={c.redShade} />
              {Array.from({ length: 14 }, (_, k) => {
                const u = wrap(k / 14 - t * 0.12 + i * 0.031, 1);
                const [px, py, deg] = along(path, u);
                return <Cell key={k} x={px} y={py} rx={22} deg={deg} />;
              })}
              {plateSalt
                ? Array.from({ length: 14 }, (_, k) => {
                    const u = (k + 0.5) / 14;
                    const [px, py] = along(path, u);
                    const towards = Math.sign(x + PLATE_W / 2 - px) || 1;
                    return (
                      <Salt
                        key={`s${k}`}
                        x={px + towards * (16 + (k % 3) * 6)}
                        y={py + (k % 2 === 0 ? -8 : 8)}
                        s={10 + rnd("psalt", k + i * 31) * 4}
                        deg={rnd("psalt-a", k + i * 7) * 70}
                      />
                    );
                  })
                : null}
            </g>
          </g>
        );
      })}

      {/* the filament itself, cut along: one blood vessel feeding every plate */}
      <rect x={-40 - bleed} y={STEM_Y} width={2000 + bleed * 2} height={150} rx={30} fill={ANATOMY.gillTissueShade} />
      <rect x={-40 - bleed} y={STEM_Y} width={2000 + bleed * 2} height={118} rx={30} fill={ANATOMY.gillTissue} />
      <rect x={-40 - bleed} y={STEM_Y + 34} width={2000 + bleed * 2} height={74} fill={c.redShade} />
      <rect x={-40 - bleed} y={STEM_Y + 34} width={2000 + bleed * 2} height={14} fill={c.redDeep} />
      {Array.from({ length: 30 }, (_, i) => {
        const x = 2020 - wrap(i * 70 + t * 150, 2100);
        return <Cell key={i} x={x} y={STEM_Y + 76 + (rnd("vessel", i) - 0.5) * 22} rx={27} deg={(rnd("vessel-a", i) - 0.5) * 34} />;
      })}

      {/* river between and past the plates */}
      <Silt n={22} seed="fil-front" t={t} speed={280} y0={60} y1={600} opacity={0.6} />
      {Array.from({ length: drops }, (_, i) => {
        const x = wrap(i * 283 + t * 260, 2200) - 120;
        return <Drop key={i} x={x} y={70 + rnd("fil-drop", i) * 150} r={14} tail={90} opacity={0.95 * dropsOpacity} />
      })}
      {/* and some of it going in: in the brown gaps between the plates */}
      {drops > 0
        ? xs.slice(1, 7).map((x, i) => {
            const u = wrap(t * 0.55 + i * 0.37, 1);
            const y = 330 + (i % 3) * 78 + u * 22;
            return dropGaps ? (
              <Drop key={x} x={x + PLATE_W + 58 + u * 4} y={y} r={11} tail={56} deg={6} opacity={dropsOpacity} />
            ) : (
              <Drop key={x} x={x - 62 + u * 108} y={y} r={13} tail={54} deg={14} opacity={dropsOpacity} />
            );
          })
        : null}

      {/* look here: the plate the next shot cuts across */}
      {marks ? (
        <ellipse
          cx={(xs[marked] as number) + 58}
          cy={400}
          rx={64}
          ry={92}
          fill="none"
          stroke={c.sun}
          strokeWidth={9}
        />
      ) : null}
    </g>
  );
};

// ------------------------------------------------------------------ 3. the wall

export const wallX = (y: number): number => 900 + 62 * Math.sin((y / 1080) * Math.PI * 1.15 + 0.2);
export const WALL_HALF = 88;

/** Bulge of the layer when the water is pressed against it: 0 outside the mid band. */
const bowAt = (y: number, bow: number): number =>
  bow * Math.max(0, Math.sin(Math.PI * Math.min(1, Math.max(0, (y - 120) / 840))));

/** The wall's x at y, including any press bulge. */
export const wallAt = (y: number, bow = 0): number => wallX(y) + bowAt(y, bow);

export const wallLine = (off: number, bow = 0): string => {
  const pts: string[] = [];
  for (let i = 0; i <= 48; i++) {
    const y = -60 + (i / 48) * 1200;
    pts.push(`${f1(wallAt(y, bow) + off)} ${f1(y)}`);
  }
  return pts.join(" L ");
};

const wallBand = (from: number, to: number, bow = 0): string => {
  const back = wallLine(to, bow).split(" L ").reverse().join(" L ");
  return `M ${wallLine(from, bow)} L ${back} Z`;
};

export type WallProps = GillProps & {
  /** Salt on the blood face: packed, thin, or none at all. */
  salt?: "packed" | "thin" | "none";
  /** Speed of the blood-cell drift; 0 = the layer holds still. */
  motion?: number;
  /** 0..1: how much of the cell layer is drawn, top to bottom. */
  reveal?: number;
  /** 0..1: how far the blood face has filled in, from the layer outward. */
  cellsReveal?: number;
  /** Pack the blood face right up to the layer at every frame, cells wrapping behind it. */
  packBlood?: boolean;
  /** px the layer bulges toward the blood. */
  bow?: number;
  /** px width of the seam between two cells; the reach pushes it thin. */
  seam?: number;
  /** Draw blood cells at one near size and one far size, not a random spread. */
  cellEven?: boolean;
  /** px size range of the blood salt squares (min, max). */
  saltSizes?: readonly [number, number];
  /** How many salt squares the river carries. */
  riverSalt?: number;
  /** Draw the river as one flat brown, without the darker far overlay. */
  riverEven?: boolean;
  /** Pack pale salt squares inside each filament plate (the filament shot only). */
  plateSalt?: boolean;
  /** px each seam end is pulled back from the layer edge, so no cap pokes out. */
  seamInset?: number;
  /** Max degrees a blood salt square is tilted; 90 = the original random spin. */
  saltTilt?: number;
  /** Keep the filament's entering drops inside the brown gaps between plates. */
  dropGaps?: boolean;
  /** Extra speed multiplier on the blood circulation; 1 = the plate's own pace. */
  flow?: number;
  /** 0..1: how alive the layer itself is — edge undulation, nuclei, seams. 0 = the plate as approved. */
  layerLife?: number;
  /** Speed multiplier on the river's own drift; 1 = the plate's own pace. */
  riverFlow?: number;
};

const WallShot: React.FC<WallProps & { t: number }> = ({
  t,
  bleed = 0,
  drops = 11,
  salt = "packed",
  motion = 1,
  reveal = 1,
  cellsReveal = 1,
  packBlood = false,
  bow = 0,
  seam = 9,
  cellEven = false,
  saltSizes = [13, 26],
  riverSalt = 3,
  riverEven = false,
  seamInset = 0,
  saltTilt = 90,
  flow = 1,
  layerLife = 0,
  riverFlow = 1,
}) => {
  const c = useTokens();
  const id = cleanId(useId());
  const nSalt = salt === "packed" ? 74 : salt === "thin" ? 22 : 0;
  const left = -60 - bleed;
  const top = -bleed;
  const bottom = 1140 + bleed;
  // circulation: the state sets the pace, `flow` is how hard the shot asks for it
  const circ = (0.25 + 0.75 * motion) * flow;
  const life = layerLife;

  /** One edge of the layer, undulating with the blood behind it. */
  const edgeWave = (y: number, ph: number): number => life * 7 * Math.sin(y / 96 - t * 5.2 + ph);
  const waveLine = (off: number, ph: number): string => {
    const pts: string[] = [];
    for (let i = 0; i <= 48; i++) {
      const y = -60 + (i / 48) * 1200;
      pts.push(`${f1(wallAt(y, bow) + off + edgeWave(y, ph))} ${f1(y)}`);
    }
    return pts.join(" L ");
  };
  const waveBand = (from: number, to: number, ph: number): string => {
    const back = waveLine(to, ph).split(" L ").reverse().join(" L ");
    return `M ${waveLine(from, ph)} L ${back} Z`;
  };

  const layer = (
    <g>
      <path d={life > 0 ? waveBand(-WALL_HALF, WALL_HALF + 22, 0.9) : wallBand(-WALL_HALF, WALL_HALF + 22, bow)} fill={ANATOMY.sheetShade} />
      <path d={life > 0 ? waveBand(-WALL_HALF, WALL_HALF - 8, 0) : wallBand(-WALL_HALF, WALL_HALF - 8, bow)} fill={ANATOMY.sheet} />
      <path d={`M ${life > 0 ? waveLine(-WALL_HALF + 12, 1.7) : wallLine(-WALL_HALF + 12, bow)}`} fill="none" stroke="#F4E2D2" strokeWidth={12} />
      {Array.from({ length: 6 }, (_, i) => {
        const y = 40 + i * 205;
        const x = wallAt(y, bow);
        const tilt = (Math.atan2(wallAt(y + 20, bow) - wallAt(y - 20, bow), 40) * -180) / Math.PI;
        const yj = y + 104;
        const xj = wallAt(yj, bow);
        // the nucleus drifts a little on its cell, the seam bows with the blood
        const ndx = life * 4 * Math.sin(t * 0.9 + i * 1.7);
        const ndy = life * 9 * Math.sin(t * 1.25 + i * 0.9);
        const sw = life * 10 * Math.sin(t * 1.05 + i * 1.6);
        return (
          <g key={i}>
            {/* nucleus of each flat cell */}
            <g transform={`translate(${f1(x - 6 + ndx)} ${y + ndy}) rotate(${f1(tilt)})`}>
              <ellipse rx={27} ry={58} fill={ANATOMY.sheetShade} />
              <ellipse cx={-4} cy={-4} rx={18} ry={45} fill={ANATOMY.gillTissueShade} />
            </g>
            {/* the overlapping seam between two cells */}
            <path
              d={`M ${f1(xj - WALL_HALF + seamInset)} ${yj - 34} C ${f1(xj - 30)} ${yj - 26 + sw} ${f1(xj + 20)} ${yj + 22 + sw} ${f1(xj + WALL_HALF - seamInset)} ${yj + 32}`}
              fill="none"
              stroke={ANATOMY.sheetShade}
              strokeWidth={seam}
              strokeLinecap={seamInset > 0 ? "butt" : "round"}
            />
          </g>
        );
      })}
    </g>
  );

  const bloodX = wallAt(540, bow) + 40 + cellsReveal * 1300;

  const blood = (
    <g>
      {Array.from({ length: 26 }, (_, i) => (
        <Cell
          key={i}
          x={packBlood ? 640 + rnd("wfar", i * 3) * 1360 : 1040 + rnd("wfar", i * 3) * 940}
          y={wrap(rnd("wfar", i * 3 + 1) * 1200 - t * 26 * circ, 1200) - 60}
          rx={cellEven ? 66 + rnd("wfar", i * 3 + 2) * 10 : 56 + rnd("wfar", i * 3 + 2) * 20}
          deg={(rnd("wfar-a", i) - 0.5) * 120}
          far
        />
      ))}
      {[
        [1150, 190, 112, -62],
        [1500, 120, 104, 24],
        [1790, 330, 118, -34],
        [1395, 420, 96, -78],
        [1130, 640, 108, -52],
        [1620, 620, 122, 12],
        [1355, 835, 112, 36],
        [1840, 860, 100, -66],
        [1100, 970, 94, -40],
        [1630, 1010, 96, 18],
      ].map(([x, y, r, a], i) => (
        <Cell
          key={i}
          x={x as number}
          y={wrap((y as number) - t * 48 * circ + 110, 1260) - 110}
          rx={cellEven ? 100 + (((r as number) - 94) / 28) * 12 : (r as number)}
          deg={(a as number) + Math.sin(t * 1.3 * motion + i) * 5}
        />
      ))}
      {Array.from({ length: nSalt }, (_, i) => (
        <Salt
          key={i}
          x={packBlood ? 700 + rnd("wsalt", i * 3) * 1300 : 1050 + rnd("wsalt", i * 3) * 850}
          y={wrap(rnd("wsalt", i * 3 + 1) * 1100 - t * 36 * circ, 1100) - 10}
          s={(saltSizes[0] as number) + rnd("wsalt", i * 3 + 2) * ((saltSizes[1] as number) - (saltSizes[0] as number))}
          deg={saltTilt >= 90 ? rnd("wsalt-a", i) * 90 + t * 12 * circ : (rnd("wsalt-a", i) * 2 - 1) * saltTilt}
        />
      ))}
    </g>
  );

  return (
    <g>
      {/* blood side: packed to the layer at every frame when the shot asks for it */}
      <rect x={-bleed} y={top} width={1920 + bleed * 2} height={1080 + bleed * 2} fill={c.redShade} />
      {packBlood || cellsReveal >= 1 ? (
        blood
      ) : (
        <g clipPath={`url(#wb${id})`}>
          <clipPath id={`wb${id}`}>
            <rect x={bloodX} y={top - 200} width={2600} height={1500} />
          </clipPath>
          {blood}
        </g>
      )}

      {/* river side: everything left of the wall */}
      <path d={`M ${left} ${top} L ${wallLine(0, bow)} L ${left} ${bottom} Z`} fill={RIVER.mud} />
      <path d={`M ${left} ${top} L ${wallLine(-330, bow)} L ${left} ${bottom} Z`} fill={RIVER.mudDark} opacity={riverEven ? 0.08 : 0.55} />
      <g transform="rotate(90 960 540)">
        {/* the river slides down along the wall */}
        <Silt n={40} seed="wall-silt" t={t} speed={150 * riverFlow} y0={1160} y1={1900} opacity={0.45} />
      </g>
      {/* the river carries a little salt, very little */}
      {[
        [190, 250],
        [520, 700],
        [330, 930],
      ]
        .slice(0, Math.max(0, Math.min(3, riverSalt)))
        .map(([x, y], i) => (
          <Salt key={i} x={x as number} y={wrap((y as number) + t * 60 * riverFlow, 1100)} s={20} deg={24 + i * 31} opacity={0.85} />
        ))}

      {/* the wall: one continuous layer of flat cells, no opening anywhere */}
      {reveal >= 1 ? (
        layer
      ) : (
        <g clipPath={`url(#wr${id})`}>
          <clipPath id={`wr${id}`}>
            <rect x={-bleed} y={-60} width={1920 + bleed * 2} height={Math.max(0.01, reveal * 1200)} />
          </clipPath>
          {layer}
        </g>
      )}

      {/* water crossing: it goes straight through, one way */}
      {Array.from({ length: drops }, (_, i) => {
        const u = wrap(t * 0.34 + i * 0.618, 1);
        const lane = 150 + ((i * 5) % 11) * 70;
        const x = 470 + u * 860;
        const y = lane + u * 46 - 23;
        const inside = Math.abs(x - wallAt(y, bow)) < WALL_HALF + 20;
        return <Drop key={i} x={x} y={y} r={inside ? 19 : 25} tail={inside ? 96 : 132} deg={3} />;
      })}
    </g>
  );
};

export type GillDrawingProps = WallProps & {
  setup: GillSetup;
  /** Seconds into the scene; drives every motion. */
  t: number;
};

/** The three gill drawings as bare SVG content, so a template can put them in a camera. */
export const GillDrawing: React.FC<GillDrawingProps> = ({ setup, t, ...rest }) => {
  if (setup === "rack") return <Rack t={t} {...rest} />;
  if (setup === "filament") return <FilamentShot t={t} {...rest} />;
  return <WallShot t={t} {...rest} />;
};

export const GillPlate: React.FC<{ setup: GillSetup }> = ({ setup }) => {
  const t = useCurrentFrame() / 30;
  const c = useTokens();
  const bg = setup === "rack" ? RIVER.mudDark : setup === "filament" ? RIVER.mud : c.redShade;
  return (
    <WideStage bg={bg}>
      <GillDrawing setup={setup} t={t} />
    </WideStage>
  );
};
