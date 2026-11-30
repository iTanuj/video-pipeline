// The shark's senses, seen from the side in river water.
//   side   the whole animal with one row of lateral-line pores, head to tail
//   heads  its eye beside a cousin's: small and flat against big and round
//   fin    the fin alone, cutting the surface film past the end of the lamp beam
// Pores on the flank are the lateral line; pores on the snout are the ampullae
// of Lorenzini. They are never the same row drawn twice.
import React, { useId } from "react";
import { useCurrentFrame, useVideoConfig } from "remotion";
import { SharkRig } from "../cast/shark";
import { mix, waveAt, type Pt } from "../cast/shark/path";
import { cleanId, easeInOut, easeOut, lerp, prog, rnd } from "../util";
import { useTokens } from "../PaletteContext";
import { Specks } from "./Specks";
import { Drop, Silt } from "./Substances";
import { RIVER } from "./tone";

export const COLD_PALE = "#DCE7EC";
export const SAND = mix(RIVER.silt, RIVER.mud, 0.46);
const SAND_HI = mix(RIVER.silt, RIVER.mudLit, 0.28);
const SAND_LO = mix(RIVER.silt, RIVER.mud, 0.62);
const RIVER_W = mix(RIVER.surface, RIVER.mud, 0.34);
const RIVER_W_HI = mix(RIVER_W, RIVER.silt, 0.16);
const RIVER_W_LO = mix(RIVER_W, RIVER.mud, 0.42);

export type SensesSetup = "line" | "pores" | "eyes" | "fin";
export type Channel = "pressure" | "electric" | "sight" | "surface";
export type Pores = "closed" | "open" | "lit";
export type Eye = "small" | "compare";
export type Fin = "none" | "cut";

export type SensesPlateProps = {
  setup?: SensesSetup;
  channel?: Channel;
  pores?: Pores;
  eye?: Eye;
  fin?: Fin;
  /** Scene-local seconds. */
  lineAt?: number | null;
  fieldAt?: number | null;
  buriedAt?: number | null;
  smallAt?: number | null;
  lessAt?: number | null;
  cutAt?: number | null;
  pastAt?: number | null;
  liftAt?: number | null;
};

// side view: the whole animal across the frame. The pores plate sits further
// right so the head fills the lens and the pectoral clears the frame edge.
const RIG_X_LINE = 985;
const RIG_X_PORES = 760;
const RIG_Y = 500;
const RIG_S = 1.65;
/** The side view is framed a little smaller so a push never crops the tail. */
const RIG_S_LINE = 1.48;

/** One row of lateral-line pores, snout to tail, riding the swim wave. */
const poreAt = (u: number, t: number, amp: number): Pt => {
  const x = 384 - 764 * u;
  const y = -40 + 34 * u - 13 * Math.sin(u * 2.7) + 4 * Math.sin(u * 7.4);
  return [x, y + waveAt(x, t, amp)];
};

const FlankPores: React.FC<{
  x: number;
  y: number;
  s: number;
  flip?: boolean;
  t: number;
  head?: number;
  open?: number;
}> = ({ x, y, s, flip = false, t, head = -1, open = 0 }) => {
  const px = flip ? x + 2 * -3 * s : x;
  const amp = 0.55;
  return (
    <g transform={`translate(${px} ${y}) scale(${flip ? -s : s} ${s})`}>
      {Array.from({ length: 26 }, (_, i) => {
        const u = Math.pow(i / 25, 0.93);
        const [gx, gy] = poreAt(u, t, amp);
        const g = head < 0 ? 0 : Math.exp(-(((head * 1.16 - u) / 0.11) ** 2));
        const r = 1.7 + 1.4 * open + 1.8 * g;
        const lift = -6 * g;
        return (
          <g key={i}>
            {g > 0.08 ? <circle cx={gx} cy={gy + lift} r={r + 3.4} fill={COLD_PALE} opacity={0.16 * g} /> : null}
            <circle cx={gx} cy={gy + lift} r={r} fill={mix("#0C0906", "#050403", g)} opacity={0.55 + 0.2 * open + 0.25 * g} />
          </g>
        );
      })}
    </g>
  );
};

const BED_D = (y: number): string =>
  `M -400 ${y + 44} C -160 ${y - 4} 60 ${y + 34} 280 ${y + 2} C 500 ${y - 30} 700 ${y + 30} 940 ${y - 2} C 1180 ${y - 34} 1400 ${y + 36} 1640 ${y} C 1860 ${y - 28} 2100 ${y + 26} 2320 ${y - 2}`;

const WaterBed: React.FC<{ y: number }> = ({ y }) => (
  <g>
    <path d={`${BED_D(y)} L 2320 1360 L -400 1360 Z`} fill={SAND} />
    <path d={BED_D(y)} fill="none" stroke={SAND_HI} strokeWidth={6} opacity={0.7} />
    <path d={BED_D(y + 18)} fill="none" stroke={SAND_LO} strokeWidth={4} opacity={0.5} />
    <g fill={RIVER.mudDark} opacity={0.3}>
      <path d={`M 120 ${y + 96} q 90 -6 170 2`} fill="none" stroke={RIVER.mudDark} strokeWidth={5} strokeLinecap="round" />
      <path d={`M 560 ${y + 146} q 120 -8 230 2`} fill="none" stroke={RIVER.mudDark} strokeWidth={5} strokeLinecap="round" />
      <path d={`M 1040 ${y + 112} q 100 -6 190 2`} fill="none" stroke={RIVER.mudDark} strokeWidth={5} strokeLinecap="round" />
      <path d={`M 1500 ${y + 168} q 130 -8 250 2`} fill="none" stroke={RIVER.mudDark} strokeWidth={5} strokeLinecap="round" />
    </g>
    {Array.from({ length: 16 }, (_, i) => {
      const px = -340 + rnd("bpeb-s", i * 3) * 2600;
      const py = y + 60 + rnd("bpeb-s", i * 3 + 1) * 170;
      return <circle key={i} cx={px} cy={py} r={2 + rnd("bpeb-s", i * 3 + 2) * 4} fill={RIVER.mud} opacity={0.34} />;
    })}
    <g fill="none" strokeLinecap="round" stroke={SAND_HI} opacity={0.34}>
      {Array.from({ length: 9 }, (_, i) => {
        const px = -300 + rnd("brip", i * 3) * 2500;
        const py = y + 34 + rnd("brip", i * 3 + 1) * 190;
        const w = 46 + rnd("brip", i * 3 + 2) * 120;
        return <path key={i} d={`M ${px.toFixed(0)} ${py.toFixed(0)} q ${(w / 2).toFixed(0)} -9 ${w.toFixed(0)} 2`} strokeWidth={2.4} />;
      })}
    </g>
    <g fill="none" strokeLinecap="round" stroke={RIVER.mud} opacity={0.22}>
      {Array.from({ length: 7 }, (_, i) => {
        const px = -260 + rnd("brip2", i * 3) * 2480;
        const py = y + 96 + rnd("brip2", i * 3 + 1) * 150;
        const w = 60 + rnd("brip2", i * 3 + 2) * 140;
        return <path key={i} d={`M ${px.toFixed(0)} ${py.toFixed(0)} q ${(w / 2).toFixed(0)} 8 ${w.toFixed(0)} -2`} strokeWidth={2} />;
      })}
    </g>
  </g>
);

type SideProps = {
  sand: boolean;
  lineAt: number | null;
  fieldAt: number | null;
  buriedAt: number | null;
};

const SidePlate: React.FC<SideProps> = ({ sand, lineAt, fieldAt, buriedAt }) => {
  const c = useTokens();
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const t = frame / fps;
  const id = cleanId(useId());
  const nf = (s: number) => Math.round(s * fps);

  const rigX = sand ? RIG_X_PORES : RIG_X_LINE;
  const rigS = sand ? RIG_S : RIG_S_LINE;
  const pulse = lineAt === null ? -1 : prog(frame, nf(lineAt), nf(lineAt + 1.2), easeInOut);
  // it keeps hunting: once it has found the sand the snout works over it, a few
  // degrees down and back, so the head and the ampullae on it are never still
  // it works the sand the whole shot, and harder once the field shows: the snout
  // rides a few degrees down and back, so the head is never a fixed drawing
  const hunting = sand ? (buriedAt === null ? 0.55 : 0.55 + 0.45 * prog(frame, nf(buriedAt), nf(buriedAt + 0.9), easeInOut)) : 0;
  const probe = hunting * (5.2 + 3.2 * Math.sin(t * 2.1));

  return (
    <g>
      <rect x={-400} y={-340} width={2720} height={1700} fill={RIVER_W} />
      <rect x={-400} y={-340} width={2720} height={300} fill={RIVER_W_HI} opacity={0.4} />
      <path
        d="M -400 902 C -120 866 160 906 460 878 C 760 850 1040 898 1320 868 C 1600 838 1900 890 2320 862 L 2320 1400 L -400 1400 Z"
        fill={RIVER_W_LO}
      />
      <Specks n={90} seed="side-grit" x0={-380} x1={2280} y0={-300} y1={880} r0={0.8} r1={2.1} color={RIVER.silt} opacity={0.2} />

      <g fill={RIVER.silt} opacity={0.13}>
        <path d="M 380 298 C 500 292 620 302 720 296 C 620 306 500 308 380 304 Z" />
        <path d="M 940 524 C 1080 516 1240 528 1360 520 C 1240 534 1080 536 940 532 Z" />
        <path d="M 520 680 C 640 674 760 684 860 678 C 760 690 640 692 520 688 Z" />
      </g>

      {sand ? (
        <g>
          <WaterBed y={620} />
          {/* the ray lies under the sand: a soft mound, its wings pressing through,
              two eye bumps and the whip of its tail */}
          <ellipse cx={1404} cy={694} rx={252} ry={64} fill={SAND_HI} opacity={0.16} />
          <path
            d="M 1560 690 C 1518 666 1468 652 1418 648 C 1348 642 1278 650 1234 672 C 1220 680 1222 696 1238 702 C 1282 716 1350 722 1418 718 C 1474 714 1524 702 1560 690 Z"
            fill={mix(SAND_LO, RIVER.mud, 0.16)}
          />
          <path
            d="M 1560 690 C 1518 666 1468 652 1418 648 C 1348 642 1278 650 1234 672 C 1220 680 1222 696 1238 702 C 1282 716 1350 722 1418 718 C 1474 714 1524 702 1560 690 Z"
            fill="none"
            stroke={mix(SAND_LO, RIVER.mud, 0.34)}
            strokeWidth={3}
            opacity={0.5}
          />
          <g stroke={SAND_HI} fill="none" opacity={0.34} strokeLinecap="round">
            <path d="M 1560 690 C 1518 666 1468 652 1418 648" strokeWidth={5} />
            <path d="M 1548 698 C 1500 680 1450 668 1404 666" strokeWidth={3} />
            <path d="M 1380 656 C 1330 660 1288 668 1252 680" strokeWidth={3} />
            <path d="M 1300 706 C 1340 712 1380 715 1418 715" strokeWidth={2.5} />
          </g>
          <ellipse cx={1502} cy={678} rx={6} ry={4.6} fill={RIVER.mudDark} opacity={0.55} />
          <ellipse cx={1502} cy={694} rx={6} ry={4.6} fill={RIVER.mudDark} opacity={0.55} />
          <path
            d="M 1236 692 C 1180 706 1140 726 1104 748"
            fill="none"
            stroke={mix(SAND_LO, RIVER.mud, 0.24)}
            strokeWidth={5}
            strokeLinecap="round"
          />
          <path
            d="M 1236 692 C 1180 706 1140 726 1104 748"
            fill="none"
            stroke={SAND_HI}
            strokeWidth={1.8}
            strokeLinecap="round"
            opacity={0.4}
          />
          <g fill={SAND_HI} opacity={0.3}>
            <ellipse cx={1360} cy={738} rx={64} ry={9} />
            <ellipse cx={1476} cy={730} rx={40} ry={7} />
          </g>
        </g>
      ) : null}

      {sand ? (
        <g>
          <clipPath id={`fd${id}`}>
            <rect x={1300} y={856 - 336 * prog(frame, nf(fieldAt ?? 1.5), nf((fieldAt ?? 1.5) + 0.85), easeInOut)} width={264} height={336} />
          </clipPath>
          <g clipPath={`url(#fd${id})`} fill="none" stroke={COLD_PALE} strokeLinecap="round">
            <path d="M 1372 712 C 1318 640 1338 552 1412 520" strokeWidth={3} opacity={0.36} />
            <path d="M 1424 720 C 1388 648 1406 566 1452 526" strokeWidth={2.5} opacity={0.3} />
            <path d="M 1478 716 C 1456 656 1464 590 1488 540" strokeWidth={2} opacity={0.24} />
            <path d="M 1508 704 C 1500 660 1500 612 1506 566" strokeWidth={1.6} opacity={0.18} />
          </g>
        </g>
      ) : null}

      {sand ? (
        <g fill={COLD_PALE}>
          <ellipse cx={1440} cy={528} rx={62} ry={17} opacity={0.09} />
          <circle cx={1412} cy={522} r={2.6} opacity={0.34} />
          <circle cx={1451} cy={526} r={2.4} opacity={0.34} />
          <circle cx={1487} cy={540} r={2.2} opacity={0.3} />
        </g>
      ) : null}

      {/* the probe: hunting over the sand it noses down a few degrees, so the
          snout and the ampullae on it come to the sand together */}
      {sand ? (
        <g>
          <g transform={`rotate(${probe.toFixed(2)} ${rigX} ${RIG_Y})`}>
            <SharkRig x={rigX} y={RIG_Y + 5 * Math.sin(t * 0.75)} scale={RIG_S} swim={0.66} body={0.6} />
            <g fill={c.abyss}>
            {[
              [396, -44],
              [408, -36],
              [420, -46],
              [432, -34],
              [400, -24],
              [412, -16],
              [424, -26],
              [436, -18],
              [428, -6],
              [440, -10],
            ].map(([ax, ay], i) => {
              const x = rigX + (ax ?? 0) * RIG_S;
              const y = RIG_Y + (ay ?? 0) * RIG_S;
              const flare = i === 4 ? prog(frame, nf(buriedAt ?? 3.6), nf((buriedAt ?? 3.6) + 0.6), easeInOut) : 0;
              return (
                <circle
                  key={i}
                  cx={x}
                  cy={y}
                  r={2.8 + 7 * flare}
                  fill={flare > 0.2 ? mix(c.abyss, COLD_PALE, flare) : c.abyss}
                  opacity={0.7 + 0.3 * flare}
                />
              );
            })}
            </g>
          </g>
          {buriedAt !== null ? (
            <g fill={SAND_HI}>
              {Array.from({ length: 7 }, (_, i) => {
                const p = prog(frame, nf(buriedAt), nf(buriedAt + 1.1), easeInOut);
                const dx = 1320 + i * 46;
                const dy = 660 - p * (18 + i * 5);
                return <rect key={i} x={dx} y={dy} width={7 + (i % 3) * 4} height={5} rx={2} opacity={0.55 * (1 - 0.55 * p)} />;
              })}
            </g>
          ) : null}
        </g>
      ) : (
        <g>
          <SharkRig x={rigX} y={RIG_Y + 5 * Math.sin(t * 0.75)} scale={rigS} swim={0.66} body={0.6} />
          <FlankPores x={rigX} y={RIG_Y} s={rigS} t={t} head={pulse} open={0.2} />
        </g>
      )}
    </g>
  );
};

// ---------------------------------------------------------------------------
// two heads at the same scale: our small flat eye against a cousin's big round one

type EyesProps = { smallAt: number | null; lessAt: number | null };

const EyesPlate: React.FC<EyesProps> = ({ smallAt, lessAt }) => {
  const c = useTokens();
  const frame = useCurrentFrame();
  const { fps, durationInFrames } = useVideoConfig();
  const t = frame / fps;

  const OUR_X = 200;
  const CUS_X = 1720;
  const Y = 530;
  const S = 1.5;
  const OUR_PX = OUR_X;
  const CUS_PX = CUS_X + 2 * -3 * S;
  const EYE_Y = -44;
  const nf = (s: number) => Math.round(s * fps);
  const d = lessAt === null ? 0 : prog(frame, nf(lessAt), nf(lessAt + 0.9), easeInOut);
  // they close the gap before "smaller" so the two eyes are already side by
  // side when the line compares them, then keep drifting for the rest of the shot
  const leanIn = prog(frame, 0, nf((smallAt ?? 0.8) + 0.5), easeInOut);
  const leanDrift = prog(frame, 0, Math.max(1, durationInFrames - 1), easeInOut);
  const lean = 40 * leanIn + 12 * leanDrift;
  // the pore row on its flank answers instead: one lit pore running head to tail
  const seq = lessAt === null ? -1 : lerp(-0.12, 1.16, prog(frame, nf(lessAt), nf(lessAt + 1.3), easeInOut));
  const ourY = Y + 11 * Math.sin(t * 0.62);
  const cusY = Y + 11 * Math.sin(t * 0.71 + 1.9);

  return (
    <g>
      <rect x={-400} y={-340} width={2720} height={1700} fill={RIVER_W} />
      <rect x={-400} y={-340} width={2720} height={280} fill={RIVER_W_HI} opacity={0.4} />
      <path
        d="M -400 930 C -80 896 240 936 560 908 C 880 880 1180 928 1500 898 C 1800 870 2060 918 2320 892 L 2320 1400 L -400 1400 Z"
        fill={RIVER_W_LO}
      />
      <Specks n={80} seed="eyes-grit" x0={-380} x1={2280} y0={-300} y1={900} r0={0.8} r1={2.1} color={RIVER.silt} opacity={0.2} />

      {/* two separate animals: each holds its own depth, so they ride past each
          other instead of bobbing as one drawing */}
      <g transform={`translate(${(OUR_PX + lean).toFixed(1)} ${ourY.toFixed(1)}) rotate(${(2.6 * Math.sin(t * 0.83)).toFixed(2)}) scale(${S} ${S})`}>
        <SharkRig x={0} y={0} scale={1} swim={0.34} body={0.5} />
      </g>
      <FlankPores x={OUR_X} y={ourY} s={S} t={t} head={seq} open={0.24 + 0.5 * Math.max(0, d)} />

      <g transform={`translate(${(CUS_PX - lean).toFixed(1)} ${cusY.toFixed(1)}) rotate(${(2.4 * Math.sin(t * 0.77 + 1.5)).toFixed(2)}) scale(${-S} ${S})`}>
        {/* the rig's own eye is suppressed at body 0 and covered here, so each
            head carries exactly one eye and the two can be measured against
            each other: about one and a half times ours, calm, with a small,
            still pupil that dims one step when the eyes turn out to matter less */}
        <SharkRig x={0} y={0} scale={1} swim={0.34} body={0} />
        <circle cx={374} cy={EYE_Y} r={14.4} fill={mix(c.fish, "#F3EBDD", 0.62)} />
        <circle cx={374} cy={EYE_Y} r={14.4} fill="none" stroke={mix(RIVER.mud, c.abyss, 0.28)} strokeWidth={1.6} />
        <circle cx={374} cy={EYE_Y} r={6.4} fill={mix(c.abyss, RIVER.mud, d * 0.3)} />
        <circle cx={371.6} cy={-46.6} r={2.2} fill={c.snow} opacity={0.55 * (1 - d)} />
      </g>

      <FlankPores x={CUS_X} y={cusY} s={S} flip t={t} open={0.3} />
    </g>
  );
};

// ---------------------------------------------------------------------------
// the fin at the surface, past the end of the beam

const SURFACE = 470;
// a shark's first dorsal drawn at the waterline: base on the surface at y=0,
// long leading edge raked back to a point, trailing edge falling away behind it
const FIN_D =
  "M -62 0 C -56 -76 -34 -150 2 -200 C 18 -224 32 -240 44 -246 C 36 -216 44 -152 54 -96 C 60 -56 64 -24 66 0 Z";
const FIN_LEAD = "M -62 0 C -56 -76 -34 -150 2 -200 C 18 -224 32 -240 44 -246";
const FIN_TRAIL = "M 44 -246 C 36 -216 44 -152 54 -96 C 60 -56 64 -24 66 0";
const FIN_SHADE =
  "M -18 -60 C -26 -112 -16 -152 4 -184 C 16 -202 30 -222 44 -246 C 36 -216 44 -152 54 -96 C 58 -70 61 -38 62 0 L -14 0 Z";

type FinProps = { cutAt: number | null; pastAt: number | null };

const FinPlate: React.FC<FinProps> = ({ cutAt, pastAt }) => {
  const c = useTokens();
  const frame = useCurrentFrame();
  const { fps, durationInFrames } = useVideoConfig();
  const t = frame / fps;
  const nf = (s: number) => Math.round(s * fps);
  const id = cleanId(useId());

  // It crosses the frame once, edge to edge, at one steady speed from the first
  // frame to the last: it is already coming in before the cut and it is still
  // going when the clip ends. It starts inside the right edge so there is a fin
  // on screen at the moment it cuts, and it runs out past the far end of the beam.
  const span = Math.max(1, durationInFrames - 1);
  const across = Math.min(1, frame / span);
  const X_FROM = 1890;
  const X_TO = 40;
  const slide = lerp(X_FROM, X_TO, across);
  const cut = cutAt === null ? 0 : prog(frame, nf(cutAt), nf(cutAt + 0.4), easeInOut);
  const burst = cutAt === null ? 0 : prog(frame, nf(cutAt + 0.06), nf(cutAt + 0.75), easeOut);
  // once it is past the end of the beam it is out of the light, so its edge dulls
  const lit = 1 - (pastAt === null ? 0 : prog(frame, nf(pastAt), nf(pastAt + 0.9), easeInOut));
  const bob = Math.sin(t * 1.5) * 9;
  // The blade is not a sign being carried across: it is a body rolling as it
  // works. The roll swings the top of the fin some ninety pixels either way
  // while it travels, so the fin is a different shape in every frame and never
  // merely the same shape at a new position.
  const heel = 11 * Math.sin(t * 2.2) - 9 * cut;
  // the film the fin cuts is not a painted straight edge: river swell runs
  // down it, and it runs enough to lift and drop a full-width band of surface,
  // which is also what keeps the whole waterline working under the blade
  const surfY = (x: number): number =>
    SURFACE + Math.sin((x / 380 - t * 1.35) * Math.PI * 2) * 12 + Math.sin((x / 148 - t * 2.15) * Math.PI * 2) * 5;
  const surfLine = (() => {
    const pts: string[] = [];
    for (let x = -400; x <= 2320; x += 24) pts.push(`${x} ${surfY(x).toFixed(1)}`);
    return `M ${pts.join(" L ")}`;
  })();

  // the base sits under the film; the blade is clipped at the waterline
  const finY = SURFACE + 16 + bob * 0.5 + 12 * cut;
  // The fin is the whole subject of this shot and it must not read as a flat
  // cut-out being carried past the lens. It comes on small and far, and it is
  // near and tall by the time it has gone by, so the same blade is a different
  // size in every frame and its own edges race outward as it crosses. The peak
  // is held just short of cropping: the tip is the shape, so it stays whole.
  const finScale = lerp(0.95, 1.82, across);
  const fin = `translate(${slide.toFixed(1)} ${finY.toFixed(1)}) rotate(${heel.toFixed(2)}) scale(${finScale})`;

  // The sheet it throws is not carried along with the blade: the burst is fixed
  // at the place the film was broken and is left behind as the fin goes on. It
  // then keeps opening out from that one point, so the two move apart in the
  // frame instead of travelling as one object.
  const breakX = slide - 40;
  // the sheet keeps opening after the break: it is a thing spreading, not a
  // thing being carried, so its own outline is a new shape in every frame
  const spread = cutAt === null ? 0 : prog(frame, nf(cutAt + 0.05), nf(cutAt + 1.15), easeOut);
  const sheetFade = cutAt === null ? 0 : 1 - prog(frame, nf(cutAt + 0.95), nf(cutAt + 2.3), easeInOut);

  // A fin crossing water does not leave the surface flat behind it. Every
  // stretch of film it breaks goes on working for a second or two after the
  // blade has gone: the water is aerated, it goes pale all through, then it
  // gives the air back and darkens. Each patch is a broad body of water rather
  // than a thin line, so it changes a lot of the picture while it lives, and
  // the patches are spaced so that along the whole path there is always fresh
  // broken water somewhere at the pale end of its life.
  const travel = X_FROM - X_TO;
  const foam = Array.from({ length: 30 }, (_, i) => {
    const wx = X_FROM - 30 - i * 62;
    const passFrame = ((X_FROM - wx) / travel) * span;
    const age = (frame - passFrame) / (2.1 * fps);
    if (age <= 0 || age >= 1) return null;
    // pale fast, dark slow: most of the change lands in the first third
    const rise = Math.min(1, age / 0.22);
    const tone = rise * (1 - age) * (1 - age);
    return { key: i, wx, age, tone, seed: i };
  }).filter((p): p is { key: number; wx: number; age: number; tone: number; seed: number } => p !== null);

  // The water it has already cut stays where it was cut. The wake runs from the
  // point where the fin broke the film to wherever the blade is now, so the
  // broken surface grows longer every frame while the fin keeps its own steady
  // speed. That growth is anchored in the frame, which is what the eye reads.
  const trailRoot = 1720;
  const trailEdge = Math.min(trailRoot, slide + 30);
  const trailLen = Math.max(0, trailRoot - trailEdge);
  const wakePath = (drop: number, amp: number): string => {
    const x0 = trailRoot - 20;
    const x1 = trailEdge;
    return `M ${x0} ${SURFACE + drop} C ${x0 - trailLen * 0.4} ${SURFACE + drop - amp} ${x1 + trailLen * 0.35} ${SURFACE + drop - amp * 1.4} ${x1} ${SURFACE + drop}`;
  };

  // the lamp is off-frame to the right: the lit water reaches in from that side
  // and fades out around x=560, which is the far end of the beam. The fin is
  // seen going on past that point, into water the lamp does not reach.

  return (
    <g>
      {/* dusk in hard steps: dark plum, then the lit horizon, then the far bank */}
      <rect x={-400} y={-300} width={2720} height={1600} fill={RIVER.skyHigh} />
      <rect x={-400} y={252} width={2720} height={84} fill={mix(RIVER.skyHigh, RIVER.skyLow, 0.3)} />
      <rect x={-400} y={336} width={2720} height={56} fill={mix(RIVER.skyHigh, RIVER.skyLow, 0.62)} />
      <rect x={-400} y={392} width={2720} height={9} fill={mix(RIVER.skyLow, RIVER.silt, 0.18)} opacity={0.55} />
      <path
        d="M -400 410 C -140 400 110 416 370 404 C 630 392 870 412 1130 402 C 1390 392 1650 412 1890 400 C 2080 392 2210 406 2320 398 L 2320 478 L -400 478 Z"
        fill={mix(RIVER.farBank, RIVER.skyHigh, 0.38)}
      />
      <path
        d="M -400 410 C -140 400 110 416 370 404 C 630 392 870 412 1130 402 C 1390 392 1650 412 1890 400 C 2080 392 2210 406 2320 398"
        fill="none"
        stroke={RIVER.farBankLit}
        strokeWidth={3}
        opacity={0.5}
      />
      <g fill={mix(RIVER.farBank, RIVER.skyHigh, 0.08)}>
        <ellipse cx={238} cy={406} rx={66} ry={17} />
        <ellipse cx={282} cy={398} rx={38} ry={12} />
        <ellipse cx={1520} cy={410} rx={82} ry={16} />
        <ellipse cx={1584} cy={402} rx={44} ry={11} />
        <ellipse cx={846} cy={410} rx={52} ry={12} />
      </g>

      {/* water: a lit skin, then brown, then the mud bed the light dies in */}
      <rect x={-400} y={466} width={2720} height={112} fill={mix(RIVER.surface, RIVER.mud, 0.28)} />
      <rect x={-400} y={578} width={2720} height={300} fill={RIVER_W} />
      <path
        d="M -400 836 C 120 820 520 846 940 832 C 1360 818 1780 842 2320 828 L 2320 1400 L -400 1400 Z"
        fill={RIVER.mudDark}
      />
      <path
        d="M -400 836 C 120 820 520 846 940 832 C 1360 818 1780 842 2320 828"
        fill="none"
        stroke={mix(RIVER.mudLit, RIVER.silt, 0.2)}
        strokeWidth={4}
        opacity={0.34}
      />
      <Specks n={70} seed="fin-grit" x0={-380} x1={2280} y0={SURFACE + 20} y1={830} r0={0.8} r1={2} color={RIVER.silt} opacity={0.14} />
      <Silt n={16} seed="fin-silt" t={t} speed={7} y0={520} y1={820} opacity={0.12} />

      {/* the lamp: one soft wedge of lit water reaching in from off-frame right
          and fading out leftward, so the water is lit rather than painted over,
          and the beam has a far end the fin can be seen going past */}
      {/* the lamp is off-frame to the right: the lit water reaches in from that
          side and is gone well before the left edge, so the far end of the beam
          sits inside the frame and the fin can be seen carrying on past it */}
      <clipPath id={`fw2${id}`}>
        <rect x={-400} y={SURFACE} width={2720} height={370} />
      </clipPath>
      <linearGradient id={`bf${id}`} gradientUnits="userSpaceOnUse" x1={2360} y1={0} x2={210} y2={0}>
        <stop offset="0" stopColor={c.beamCore} stopOpacity={0.55} />
        <stop offset="0.34" stopColor={c.beamCore} stopOpacity={0.38} />
        <stop offset="0.62" stopColor={c.beamCore} stopOpacity={0.2} />
        <stop offset="0.8" stopColor={c.beamCore} stopOpacity={0.05} />
        <stop offset="1" stopColor={c.beamCore} stopOpacity={0} />
      </linearGradient>
      <g clipPath={`url(#fw2${id})`}>
        {/* depth bands rather than one wedge: light entering water is strongest
            at the surface and dies with depth, so it has no bottom edge at all */}
        {Array.from({ length: 26 }, (_, i) => {
          const y0 = SURFACE + i * 14;
          const fall = Math.pow(1 - i / 26, 1.7);
          return <rect key={i} x={-400} y={y0} width={2720} height={14.6} fill={`url(#bf${id})`} opacity={fall} />;
        })}
        {/* the lip of the beam: the far end has an edge the eye can find, which
            is what the fin goes on past */}
        <path
          d={`M 340 ${SURFACE + 30 - 34} C 296 ${SURFACE + 30 - 26} 286 ${SURFACE + 30 - 10} 282 ${SURFACE + 30} C 286 ${SURFACE + 30 + 10} 296 ${SURFACE + 30 + 26} 340 ${SURFACE + 30 + 34}`}
          fill="none"
          stroke={c.beamCore}
          strokeWidth={2.2}
          opacity={0.2}
          strokeLinecap="round"
        />
        <g fill={c.beamCore}>
          {Array.from({ length: 14 }, (_, i) => {
            const bx = 520 + rnd("bmote", i * 3) * 1560;
            const by = SURFACE + 24 + rnd("bmote", i * 3 + 1) * 250;
            return <circle key={i} cx={bx} cy={by} r={1.3 + rnd("bmoter", i) * 2} opacity={0.12 + rnd("bmoteo", i) * 0.2} />;
          })}
        </g>
      </g>

      <path d={surfLine} fill="none" stroke={RIVER.surfaceLit} strokeWidth={6} opacity={0.62} />

      {/* water worked pale by the blade along the whole path: each patch sits
          where the fin broke the film, goes pale over about half a second and
          then gives the air back, so the surface it has already crossed is
          still changing instead of settling into the picture from before. They
          stay a thin bright rind on the waterline: foam, not a pale band. */}
      <clipPath id={`fs${id}`}>
        <rect x={-400} y={SURFACE - 22} width={2720} height={62} />
      </clipPath>
      <g clipPath={`url(#fs${id})`}>
        {foam.map((f) => {
          const y = surfY(f.wx);
          return (
            <g key={f.key} opacity={0.55 * f.tone}>
              <ellipse cx={f.wx} cy={y + 3} rx={30} ry={4.2} fill={mix(RIVER_W, c.snow, 0.5)} />
              <ellipse cx={f.wx + 12} cy={y} rx={18} ry={2.4} fill={mix(RIVER.surfaceLit, c.snow, 0.8)} />
              <ellipse cx={f.wx - 16} cy={y - 2} rx={8} ry={1.8} fill={mix(c.snow, RIVER.silt, 0.1)} opacity={0.9} />
            </g>
          );
        })}
      </g>

      {/* the wake it has already cut: fixed at the point where the fin broke the
          film, stretching to wherever the blade is now, so it lengthens every
          frame while the fin itself moves at one speed */}
      {trailLen > 40 ? (
        <g stroke={mix(RIVER.surfaceLit, c.snow, 0.45)} fill="none" strokeLinecap="round">
          <path d={wakePath(7, 9)} strokeWidth={4} opacity={0.26} />
          <path d={wakePath(22, 13)} strokeWidth={2.4} opacity={0.2} />
          <path d={wakePath(38, 17)} strokeWidth={1.8} opacity={0.14} />
        </g>
      ) : null}
      {/* the thin sheet it threw: fixed at the break, opening as it falls back,
          so it grows outward from one point instead of following the blade */}
      <path
        d={`M ${breakX - 62} ${SURFACE + 2} C ${breakX - 92 - 90 * spread} ${SURFACE - 16 - 60 * spread} ${breakX - 122 - 150 * spread} ${SURFACE - 24 - 96 * spread} ${breakX - 152 - 210 * spread} ${SURFACE - 23 - 110 * spread} C ${breakX - 124 - 150 * spread} ${SURFACE - 12 - 40 * spread} ${breakX - 98 - 70 * spread} ${SURFACE - 4} ${breakX - 68} ${SURFACE + 2} Z`}
        fill={mix(c.snow, RIVER.silt, 0.42)}
        opacity={0.3 * sheetFade}
      />
      <path
        d={`M ${breakX - 60} ${SURFACE + 2} C ${breakX - 88 - 90 * spread} ${SURFACE - 12 - 50 * spread} ${breakX - 116 - 150 * spread} ${SURFACE - 18 - 80 * spread} ${breakX - 144 - 210 * spread} ${SURFACE - 18 - 92 * spread}`}
        fill="none"
        stroke={mix(c.snow, RIVER.silt, 0.3)}
        strokeWidth={1.8}
        opacity={0.26 * sheetFade}
      />

      {/* the fin */}
      <clipPath id={`fw${id}`}>
        <rect x={-400} y={-400} width={2720} height={SURFACE + 402} />
      </clipPath>
      <g transform={fin} clipPath={`url(#fw${id})`}>
        {/* a dorsal at dusk is dark against the lit sky, which is what makes its
            edge readable as it crosses; it is still a body, not a hole in the
            picture, so it keeps a slate back and a lit leading edge */}
        <path d={FIN_D} fill={mix(c.fishShade, c.abyss, 0.5)} />
        <path d={FIN_SHADE} fill={mix(c.fishShade, "#000000", 0.35)} opacity={0.7} />
        <path d={FIN_LEAD} fill="none" stroke={mix(RIVER.silt, c.snow, 0.4)} strokeWidth={6} strokeLinecap="round" opacity={0.4 + 0.4 * lit} />
        <path d={FIN_TRAIL} fill="none" stroke={mix(RIVER.surfaceLit, c.snow, 0.4)} strokeWidth={3} strokeLinecap="round" opacity={0.34 + 0.3 * lit} />
      </g>

      {/* the seam where the fin leaves the water */}
      <path
        d={`M ${slide - 86} ${SURFACE + 1} C ${slide - 44} ${SURFACE - 5} ${slide + 44} ${SURFACE - 5} ${slide + 92} ${SURFACE + 2}`}
        fill="none"
        stroke={mix(c.snow, RIVER.silt, 0.35)}
        strokeWidth={2.4}
        opacity={0.42}
      />

      {burst > 0 ? (
        <g>
          <path
            d={`M ${breakX - 140} ${SURFACE + 2} C ${breakX - 190} ${SURFACE - 78} ${breakX - 260} ${SURFACE - 128} ${breakX - 336} ${SURFACE - 140} C ${breakX - 262} ${SURFACE - 96} ${breakX - 206} ${SURFACE - 44} ${breakX - 176} ${SURFACE + 2} Z`}
            fill={mix(c.snow, RIVER.silt, 0.2)}
            opacity={0.62 * (1 - burst * 0.9)}
          />
          {[
            [-46, 0.95, 8.4],
            [-88, 0.9, 7.4],
            [-132, 0.82, 6.4],
            [-176, 0.68, 5.4],
          ].map(([dx, o, r], i) => {
            const p = Math.max(0, Math.min(1, prog(frame, nf((cutAt ?? 0) + i * 0.05), nf((cutAt ?? 0) + i * 0.05 + 0.72), easeOutSoft)));
            return (
              <Drop
                key={i}
                x={breakX + (dx ?? 0) - 96 * p}
                y={SURFACE - 8 - 148 * p + 116 * p * p}
                r={(r ?? 7) * (1 - 0.3 * p)}
                tail={24}
                deg={-148}
                opacity={(o ?? 0.6) * (1 - p * 0.95)}
              />
            );
          })}
        </g>
      ) : null}
    </g>
  );
};

const easeOutSoft = (x: number): number => 1 - (1 - x) * (1 - x) * (1 - x);

// ---------------------------------------------------------------------------

export const SensesPlate: React.FC<SensesPlateProps> = ({
  setup = "line",
  lineAt = null,
  fieldAt = null,
  buriedAt = null,
  smallAt = null,
  lessAt = null,
  cutAt = null,
  pastAt = null,
}) => {
  if (setup === "fin") {
    return <FinPlate cutAt={cutAt} pastAt={pastAt} />;
  }
  if (setup === "eyes") {
    return <EyesPlate smallAt={smallAt} lessAt={lessAt} />;
  }
  if (setup === "pores") {
    return <SidePlate sand lineAt={lineAt} fieldAt={fieldAt} buriedAt={buriedAt} />;
  }
  return <SidePlate sand={false} lineAt={lineAt} fieldAt={fieldAt} buriedAt={buriedAt} />;
};
