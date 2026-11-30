// The lamp, and what it cannot reach. One side view at night: the surface a
// third down, the river below it, the bed at the bottom. You hold the lamp at
// the left — arm in a suit sleeve, gloved hand on the casing — and its cone is a
// hard-edged stepped beam that stops about halfway across. The silt inside it is
// lit; past its end there is only brown, and whatever moves out there moves
// unseen.
import React, { useId } from "react";
import { SharkRig, mix, sharkX } from "../cast/shark";
import { Mascot } from "../Mascot";
import { useTokens } from "../PaletteContext";
import { cleanId, rnd, sectorPath } from "../util";
import { Specks } from "./Specks";
import { Silt } from "./Substances";
import { RIVER } from "./tone";

/** The water line of the lamp plate, in world px. */
export const LAMP_SURFACE = 360;
/** The bed's nominal top edge. */
const BED = 826;

const f1 = (n: number): string => n.toFixed(1);
const cu = (v: number): number => (v < 0 ? 0 : v > 1 ? 1 : v);
const rad = (d: number): number => (d * Math.PI) / 180;

// ------------------------------------------------------------------- your hand

const MX = 172;
/** The mascot's own origin sits this far above the line, as it does on the bank. */
const MY = 302;
const MS = 0.85;
/** The lamp's lens in the mascot's own units: the approved bank arm, unchanged. */
const LENS_LOCAL: readonly [number, number] = [226, 30];
/** Where the lamp's lens sits on the stage: the beam starts exactly here, just above the surface. */
export const LENS: readonly [number, number] = [MX + LENS_LOCAL[0] * MS, MY + LENS_LOCAL[1] * MS];

/** How many steps the cone is cut into along its length. */
const BEAM_STEPS = 5;

/**
 * One step of the cone: the slice between two distances along its axis. The
 * silhouette is the plain cone; the steps are in how bright each slice is.
 */
const coneBand = (lx: number, ly: number, a0: number, a1: number, aim: number, half: number): string => {
  const ux = Math.sin(rad(aim));
  const uy = -Math.cos(rad(aim));
  const px = Math.cos(rad(aim));
  const py = Math.sin(rad(aim));
  const t = Math.tan(rad(half));
  const p = (d: number, s: number): string => `${f1(lx + ux * d + px * s)} ${f1(ly + uy * d + py * s)}`;
  return `M ${p(a0, a0 * t)} L ${p(a1, a1 * t)} L ${p(a1, -a1 * t)} L ${p(a0, -a0 * t)} Z`;
};

/** A row of small pores along the flank, in the rig's own units, head to tail. */
const PORE_ROW: readonly (readonly [number, number])[] = [
  [300, -6],
  [242, -14],
  [184, -20],
  [126, -24],
  [68, -26],
  [10, -26],
  [-48, -24],
  [-106, -20],
  [-164, -14],
];

const STONES = [
  { x: 372, rx: 62, ry: 24 },
  { x: 812, rx: 88, ry: 30 },
  { x: 1268, rx: 66, ry: 25 },
  { x: 1652, rx: 96, ry: 34 },
] as const;

/** Rock standing up off the bed, so the bottom of the frame has relief. */
const CRAGS = [
  { x: 196, r: 46 },
  { x: 700, r: 32 },
  { x: 1136, r: 40 },
  { x: 1480, r: 56 },
  { x: 1840, r: 44 },
] as const;

/** Loose pebbles on the edge itself. */
const PEBBLES = [
  { x: 300, r: 11 },
  { x: 922, r: 9 },
  { x: 1388, r: 12 },
  { x: 1730, r: 10 },
] as const;

const bedY = (x: number): number => BED + Math.sin(x * 0.0034 + 1.1) * 13 + Math.sin(x * 0.0082) * 6;

const edge = (bleed: number, dy: number): string => {
  const pts: string[] = [];
  for (let x = -bleed; x <= 1920 + bleed; x += 32) pts.push(`${f1(x)} ${f1(bedY(x) + dy)}`);
  return pts.join(" L ");
};

const bedShape = (bleed: number, dy = 0): string =>
  `M ${edge(bleed, dy)} L ${f1(1920 + bleed)} 1240 L ${f1(-bleed)} 1240 Z`;

export type LampShark = { cx: number; cy: number; scale: number };

/** A dorsal fin crossing the water, in world px. */
export type LampFin = {
  /** World x of the fin's root at the start and at the end of its run. */
  x0: number;
  x1: number;
  /** Scene-local seconds the run starts and how long it takes. */
  at: number;
  len: number;
  /** Blade height above the surface line, px. Set from the narration, not the crop. */
  height: number;
  /** 0..1 how sharp its cut through the film reads. */
  cut: number;
};

/** Silt crossing the beam, carried by the same current that crosses the shot. */
const BeamMotes: React.FC<{ t: number; x0: number; x1: number; y0: number; y1: number; n: number }> = ({ t, x0, x1, y0, y1, n }) => {
  const W = x1 - x0;
  const H = y1 - y0;
  return (
    <g>
      {Array.from({ length: n }, (_, i) => {
        const r = (k: number): number => rnd("bmote", i * 5 + k);
        const sp = 150 + r(0) * 190;
        const k = (r(1) + (t * sp) / W) % 1;
        const fade = Math.min(1, k / 0.08, (1 - k) / 0.08);
        const x = x0 + k * W;
        const y = y0 + ((r(2) * H + t * sp * 0.16) % H);
        return <circle key={i} cx={f1(x)} cy={f1(y)} r={f1(2.2 + r(3) * 3.4)} fill="#FFFFFF" opacity={fade * (0.25 + 0.45 * r(4))} />;
      })}
    </g>
  );
};

export type LampProps = {
  t: number;
  bleed: number;
  /** Distance from the lens to the end of the beam, world px. */
  range: number;
  /** Beam aim, degrees clockwise from straight up (90 = straight across). */
  aim: number;
  /** 0..1 the light giving nothing back: the beam settles one step down. */
  blank: number;
  /** The animal out past the reach, or null. */
  shark: LampShark | null;
  /** A fin crossing the film out past the reach, or null. */
  fin?: LampFin | null;
  /** 0..1 the pores along the flank lighting in sequence. */
  pores: number;
  /** 0..1 you breathing: the whole hand, lamp and beam lift and settle with it. */
  breathe?: number;
  /** 0..1 how much water is moving through the shot. */
  flow?: number;
};

/**
 * The blade of the fin, as a function of its height: the fin plate's own swept
 * dorsal (S47), narrowed so the base is 0.44 of the height. Coordinates are the
 * plate's, with y=0 on the water line and the tip at y=-246.
 */
const FIN_BASE_LEFT = -62;
const FIN_BASE_RIGHT = 66;
const FIN_APEX = 44;
const FIN_TALL = 246;
/** The plate's outline is 128 px wide at its base; squeeze it to 0.44 of height. */
const FIN_SQUEEZE = 0.82;

/** Where the film sits at a world x, at scene-local t. One water line, shared. */
const surfaceY = (x: number, t: number): number =>
  LAMP_SURFACE + Math.sin((x / 300 - t * 1.3) * Math.PI * 2) * 9 + Math.sin((x / 118 - t * 2.0) * Math.PI * 2) * 3.5;

/**
 * A dorsal fin crossing the film past the end of the cone. It is the fin plate's
 * own blade — a narrow swept dorsal, dark against the night, with a pale
 * leading-edge rim — and its base is cut on the water line, so nothing of the
 * blade shows under the film. A little foam where it breaks and a short V behind
 * it are all it leaves: the travel reads from the blade, not from a skirt.
 */
const FinCrossing: React.FC<{ fin: LampFin; t: number }> = ({ fin, t }) => {
  const c = useTokens();
  const u = (t - fin.at) / Math.max(1e-3, fin.len);
  if (u < 0 || u > 1) return null;
  // constant speed: a fin that eases in and out reads as a drift, not a crossing
  const x = fin.x0 + (fin.x1 - fin.x0) * u;
  const h = fin.height;
  const k = h / FIN_TALL;
  // the blade faces the way it swims: its nose (the -v base corner) is the
  // leading corner, so the drawing is mirrored when it travels right
  const dir = Math.sign(fin.x1 - fin.x0) || -1;
  const px = (v: number): number => x - dir * v * FIN_SQUEEZE * k;
  const py = (v: number): number => v * k;
  /** A point on the blade's base: it follows the film instead of cutting it flat. */
  const base = (v: number): string => `${f1(px(v))} ${f1(surfaceY(px(v), t))}`;
  const point = (vx: number, vy: number): string => `${f1(px(vx))} ${f1(surfaceY(px(vx), t) + py(vy))}`;

  // the leading edge runs from the nose at the base up and back to the tip
  const lead =
    `M ${base(FIN_BASE_LEFT)} C ${point(-56, -76)} ${point(-34, -150)} ${point(2, -200)} ` +
    `C ${point(18, -224)} ${point(32, -240)} ${point(FIN_APEX, -FIN_TALL)}`;
  // the trailing edge falls away behind the tip and meets the film again
  const trail =
    `M ${point(FIN_APEX, -FIN_TALL)} C ${point(36, -216)} ${point(44, -152)} ${point(54, -96)} ` +
    `C ${point(60, -56)} ${point(64, -24)} ${base(FIN_BASE_RIGHT)}`;
  // back along the film, so the base sits exactly on the water line
  const along = [40, 14, -12, -38].map((v) => `L ${base(v)}`).join(" ");
  const blade =
    `${lead} C ${point(36, -216)} ${point(44, -152)} ${point(54, -96)} ` +
    `C ${point(60, -56)} ${point(64, -24)} ${base(FIN_BASE_RIGHT)} ${along} Z`;
  // a shade step over the trailing half, so the blade has a wet and a dry side
  const shade =
    `M ${point(-18, -60)} C ${point(-26, -112)} ${point(-16, -152)} ${point(4, -184)} ` +
    `C ${point(16, -202)} ${point(30, -222)} ${point(FIN_APEX, -FIN_TALL)} ` +
    `C ${point(36, -216)} ${point(44, -152)} ${point(54, -96)} ` +
    `C ${point(58, -70)} ${point(61, -38)} ${base(62)} L ${base(-14)} Z`;

  // behind is the side it came from: the wake lies there, and nowhere else
  const back = (d: number): number => x - dir * d;

  return (
    <g>
      {/* the short V it leaves: two lines diverging behind the root, no pale skirt */}
      <g fill="none" strokeLinecap="round">
        <path d={`M ${f1(back(30))} ${f1(surfaceY(back(30), t) + 3)} Q ${f1(back(96))} ${f1(surfaceY(back(96), t) + 9)} ${f1(back(158))} ${f1(surfaceY(back(158), t) + 17)}`} stroke={RIVER.surfaceLit} strokeWidth={2.6} opacity={0.32} />
        <path d={`M ${f1(back(30))} ${f1(surfaceY(back(30), t) - 1)} Q ${f1(back(92))} ${f1(surfaceY(back(92), t) + 2)} ${f1(back(150))} ${f1(surfaceY(back(150), t) + 4)}`} stroke={c.snow} strokeWidth={1.6} opacity={0.2} />
      </g>
      {/* foam where the base breaks the film */}
      <g fill={c.snow}>
        <ellipse cx={f1(px(2))} cy={f1(surfaceY(px(2), t))} rx={f1(0.16 * h)} ry={2.6} opacity={0.34} />
        <ellipse cx={f1(px(-16))} cy={f1(surfaceY(px(-16), t) - 2)} rx={f1(0.07 * h)} ry={2} opacity={0.24} />
        <ellipse cx={f1(px(20))} cy={f1(surfaceY(px(20), t) - 2)} rx={f1(0.05 * h)} ry={1.8} opacity={0.2} />
      </g>
      {/* the blade: one shape, a shade step on its trailing side, then the pale lead */}
      <path d={blade} fill={mix(c.fishShade, c.abyss, 0.5)} />
      <path d={shade} fill={mix(c.fishShade, "#000000", 0.35)} opacity={0.7} />
      <path d={lead} fill="none" stroke={mix(RIVER.silt, c.snow, 0.5)} strokeWidth={4.2} strokeLinecap="round" opacity={0.72} />
      <path d={trail} fill="none" stroke={mix(RIVER.surfaceLit, c.snow, 0.4)} strokeWidth={2.2} strokeLinecap="round" opacity={0.42} />
      {/* one pale cut exactly on the film, never under it */}
      <path
        d={`M ${base(FIN_BASE_LEFT)} L ${base(FIN_BASE_RIGHT)}`}
        stroke={c.snow}
        strokeWidth={2.4}
        opacity={0.5 * fin.cut}
        fill="none"
      />
    </g>
  );
};

/**
 * `LampDrawing`: the night river with your lamp in the left of frame. The beam is
 * three flat sectors with a hard chord at the far end; the silt it crosses is lit
 * and the silt beyond it is not. The animal lies past that end, dim, never lit.
 */
export const LampDrawing: React.FC<LampProps> = ({ t, bleed, range, aim, blank, shark, fin = null, pores, breathe = 0, flow = 0 }) => {
  const c = useTokens();
  const id = cleanId(useId());
  const bx = -bleed;
  const bw = 1920 + bleed * 2;
  // your breath, in px: the hand rises and the lamp with it, so the beam leaves
  // from wherever the lens actually is instead of a fixed point on the stage
  const bs = Math.max(0, Math.min(1, breathe));
  const lift = bs > 0.01 ? bs * 3.2 * Math.sin(t * 1.55) : 0;
  const [lx, lyBase] = LENS;
  const ly = lyBase + lift;
  const spread = 6.5;
  const reach = range * (1 - 0.1 * cu(blank));
  /** The hard end of the beam: everything to the right of it is unlit brown. */
  const sharkId = shark === null ? 0 : sharkX(shark.cx, shark.scale);
  const surfY = (x: number, dy: number): number => surfaceY(x, t) + dy;
  const surfaceLine = (dy: number): string => {
    const pts: string[] = [];
    for (let x = bx; x <= bx + bw; x += 24) pts.push(`${f1(x)} ${f1(surfY(x, dy))}`);
    return `M ${pts.join(" L ")}`;
  };
  const surf = surfaceLine(0);
  const surfLip = surfaceLine(-5);
  return (
    <g>
      {/* night air: one dark band, one step of dusk resting on the water */}
      <rect x={bx} y={-bleed} width={bw} height={LAMP_SURFACE + bleed} fill={RIVER.skyHigh} />
      <rect x={bx} y={LAMP_SURFACE - 96} width={bw} height={96} fill={RIVER.skyLow} opacity={0.45} />
      {/* the water */}
      <rect x={bx} y={LAMP_SURFACE} width={bw} height={1240 - LAMP_SURFACE} fill={c.tide} />
      <path d={bedShape(bleed, -180)} fill={c.deep} opacity={0.44} />
      <path d={bedShape(bleed)} fill={RIVER.mudDark} />
      <path d={`M ${edge(bleed, 0)}`} fill="none" stroke={RIVER.siltDim} strokeWidth={10} opacity={0.36} />
      <path d={`M ${edge(bleed, -12)}`} fill="none" stroke={RIVER.silt} strokeWidth={3.5} opacity={0.22} />
      {STONES.map((s, i) => (
        <g key={`s${s.x}`}>
          <ellipse cx={s.x} cy={bedY(s.x) + 9} rx={s.rx} ry={s.ry} fill={RIVER.mud} />
          <ellipse cx={s.x - s.rx * 0.14} cy={bedY(s.x) + 1} rx={s.rx * 0.6} ry={s.ry * 0.42} fill={RIVER.mudLit} opacity={0.28 + i * 0.03} />
        </g>
      ))}
      {CRAGS.map((r) => (
        <g key={`c${r.x}`}>
          <ellipse cx={r.x} cy={bedY(r.x) + r.r * 0.1} rx={r.r} ry={r.r * 0.9} fill={RIVER.mud} />
          <ellipse cx={r.x + r.r * 0.1} cy={bedY(r.x) - r.r * 0.5} rx={r.r * 0.56} ry={r.r * 0.34} fill={RIVER.mudLit} opacity={0.18} />
        </g>
      ))}
      {PEBBLES.map((p) => (
        <g key={`p${p.x}`}>
          <ellipse cx={p.x} cy={bedY(p.x) - 1} rx={p.r} ry={p.r * 0.78} fill={RIVER.mudDark} />
          <ellipse cx={p.x - p.r * 0.2} cy={bedY(p.x) - p.r * 0.36} rx={p.r * 0.56} ry={p.r * 0.28} fill={RIVER.siltDim} opacity={0.34} />
        </g>
      ))}
      {/* two blades of river weed, one at each edge, to hold the bottom of the frame */}
      <path d={`M 588 ${f1(bedY(588) + 4)} C 576 ${f1(bedY(588) - 70)} 596 ${f1(bedY(588) - 110)} 616 ${f1(bedY(588) - 144)} C 624 ${f1(bedY(588) - 92)} 608 ${f1(bedY(588) - 44)} 612 ${f1(bedY(588) + 4)} Z`} fill={RIVER.grass} opacity={0.8} />
      <path d={`M 1876 ${f1(bedY(1876) + 4)} C 1866 ${f1(bedY(1876) - 84)} 1888 ${f1(bedY(1876) - 128)} 1908 ${f1(bedY(1876) - 166)} C 1914 ${f1(bedY(1876) - 104)} 1898 ${f1(bedY(1876) - 50)} 1900 ${f1(bedY(1876) + 4)} Z`} fill={RIVER.grassLit} opacity={0.5} />
      {/* open water: dim motes, a drift, nothing that reads as an object */}
      <Silt n={16} seed="lcol" t={t} speed={14} y0={LAMP_SURFACE + 80} y1={BED - 30} opacity={0.1} />
      <Specks n={30} seed="lfine" x0={bx} x1={1920 + bleed} y0={LAMP_SURFACE + 50} y1={BED - 20} r0={1.1} r1={2.6} color={RIVER.siltDim} opacity={0.05} />
      {/* the animal, out there */}
      {shark === null ? null : (
        <g>
          <SharkRig x={sharkId} y={shark.cy} scale={shark.scale} swim={0.62} body={0.55} lit={false} />
          {pores > 0.01 ? (
            <g transform={`translate(${f1(sharkId)} ${f1(shark.cy)}) scale(${shark.scale})`} fill={c.snow}>
              {PORE_ROW.map((p, i) => {
                const pi = cu((pores - (PORE_ROW.length - 1 - i) * 0.055) / 0.3);
                if (pi <= 0.01) return null;
                const rr = 2.9 + 1.1 * Math.sin((i / (PORE_ROW.length - 1)) * Math.PI);
                return <circle key={i} cx={p[0]} cy={p[1]} r={f1(rr)} opacity={0.9 * pi} />;
              })}
            </g>
          ) : null}
        </g>
      )}
      {/* the beam: one cone, cut into steps of brightness, hard end at its reach */}
      <g opacity={0.96 - 0.26 * cu(blank)}>
        {Array.from({ length: BEAM_STEPS }, (_, i) => {
          const a0 = (reach * i) / BEAM_STEPS;
          const a1 = (reach * (i + 1)) / BEAM_STEPS;
          return <path key={i} d={coneBand(lx, ly, a0, a1, aim, spread)} fill={c.beamMid} opacity={0.36 - i * 0.04} />;
        })}
        {[0, 1, 2].map((i) => {
          const a0 = (reach * 0.04 * i) / 1;
          const a1 = reach * (0.28 + 0.14 * i);
          return <path key={`k${i}`} d={coneBand(lx, ly, a0, a1, aim, spread * 0.42)} fill={c.beamCore} opacity={0.72 - i * 0.22} />;
        })}
        <circle cx={lx} cy={ly} r={38} fill={c.beamMid} opacity={0.14} />
        <circle cx={lx} cy={ly} r={20} fill={c.beamMid} opacity={0.32} />
        <circle cx={lx} cy={ly} r={9} fill={c.beamCore} opacity={0.85} />
      </g>
      {/* the silt the beam crosses: bright inside it, nearly gone outside */}
      <clipPath id={`lb${id}`}>
        <path d={sectorPath(lx, ly, reach, aim, spread)} />
      </clipPath>
      <g clipPath={`url(#lb${id})`}>
        <Specks n={68} seed="lbeam" x0={lx} x1={lx + reach} y0={ly - 160} y1={ly + 280} r0={1.8} r1={4.2} color={c.snow} opacity={0.9} />
        {flow > 0.01 ? <BeamMotes t={t} x0={lx - 60} x1={lx + reach + 60} y0={ly - 150} y1={ly + 300} n={55} /> : null}
        <Specks n={22} seed="lbeamdim" x0={lx} x1={lx + reach} y0={ly - 160} y1={ly + 280} r0={1.8} r1={3.4} color={RIVER.siltDim} opacity={0.3} />
      </g>
      {/* ONE surface line, drawn over the lit water */}
      {flow > 0.01 ? (
        <g fill="none" strokeLinecap="round">
          <path d={surf} fill="none" stroke={c.snow} strokeWidth={3} opacity={0.34} />
          <path d={surfLip} fill="none" stroke={RIVER.surfaceLit} strokeWidth={10} opacity={0.16} />
        </g>
      ) : (
        <g>
          <rect x={bx} y={LAMP_SURFACE - 2} width={bw} height={3} fill={c.snow} opacity={0.34} />
          <rect x={bx} y={LAMP_SURFACE - 10} width={bw} height={10} fill={RIVER.surfaceLit} opacity={0.16} />
        </g>
      )}
      {/* a fin crossing the film out past the reach: it cuts the surface and
          trails its own wake, and it is never inside the cone */}
      {fin === null ? null : <FinCrossing fin={fin} t={t} />}
      {/* you: waist cut by the water exactly as on the bank, arm drawn forward with
          the lamp held just clear of the surface */}
      <clipPath id={`mb${id}`}>
        <rect x={bx} y={-bleed} width={bw} height={LAMP_SURFACE + bleed} />
      </clipPath>
      <g clipPath={`url(#mb${id})`}>
        <g transform={`translate(${MX} ${MY + lift}) scale(${MS})`}>
          <clipPath id={`mw${id}`}>
            <rect x={-74} y={-346} width={148} height={470} />
            <circle cx={0} cy={-150} r={92} />
          </clipPath>
          <g clipPath={`url(#mw${id})`}>
            <Mascot x={0} y={0} scale={1} mood="calm" look={[0.35, 0.1]} holdLight={false} outfit={{ accessory: "none" }} />
          </g>
          {/* right arm forward and up, gloved hand on the lamp above the water */}
          <path d="M 58 -66 C 104 -62 130 -34 146 20" fill="none" stroke={c.suitShade} strokeWidth={44} strokeLinecap="round" />
          <circle cx={150} cy={30} r={24} fill={c.gear} />
          {/* the lamp: a solid body and a lens you can see */}
          <rect x={158} y={10} width={58} height={40} rx={11} fill={c.gear} />
          <rect x={210} y={2} width={14} height={56} rx={6} fill={c.gearShade} />
          <ellipse cx={LENS_LOCAL[0]} cy={LENS_LOCAL[1]} rx={7} ry={24} fill={c.beamCore} />
        </g>
      </g>
      {/* your waist breaks the line once */}
      <ellipse cx={MX} cy={LAMP_SURFACE} rx={86} ry={9} fill="none" stroke={c.snow} strokeWidth={3} opacity={0.3} />
    </g>
  );
};
