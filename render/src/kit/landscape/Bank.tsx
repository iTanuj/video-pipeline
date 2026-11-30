// The river bank: one surface line. Sky and bank above it, the river below. You
// stand in the shallows at left, waist cut by the water, lamp out at the surface;
// the shark is half a body in front of your hands, back and dorsal breaking the
// same line. This is the approved SharkStyle plate, moved out of the composition
// so every bank setup is a camera framing over the same drawing.
import React, { useId } from "react";
import { useCurrentFrame, useVideoConfig } from "remotion";
import { useTokens } from "../PaletteContext";
import { Mascot } from "../Mascot";
import { tokens } from "../tokens";
import { SharkRig, bodyAt, sharkX } from "../cast/shark";
import { cleanId, easeInOut, easeOut, lerp, prog, sectorPath } from "../util";
import { Specks } from "./Specks";
import { RIVER } from "./tone";
import { WideStage } from "./WideStage";

export const SURFACE = 430;
const MX = 340;
const MY = 363;
const MS = 0.9;
/** The lens in the mascot's own units; the beam starts exactly here. */
const LENS_LOCAL: readonly [number, number] = [226, 30];
/** Kept for callers that placed detail against the old fixed lens point. */
export const LENS: readonly [number, number] = [546, 402];
/** One step under the plate: the dusk river after the click. Never black. */
const NIGHT = "#3A2A1C";

/** A ragged leading edge for the cold body of water: same points every frame. */
const coldEdge = (x0: number, amp: number, lean = 0): string => {
  const pts: string[] = [];
  for (let y = SURFACE; y <= 1140; y += 24) {
    const x = x0 + lean * (y - SURFACE) + Math.sin(y * 0.013) * amp + Math.sin(y * 0.031 + 1.3) * amp * 0.4;
    pts.push(`${x.toFixed(1)} ${y}`);
  }
  return pts.join(" L ");
};

/**
 * The lamp: three nested flat sectors, a bright edge line and a small stepped
 * bloom at the lens. Narrow enough to read as a torch, not a searchlight.
 */
export const LampBeam: React.FC<{ x: number; y: number; aim: number; spread: number; range: number }> = ({
  x,
  y,
  aim,
  spread,
  range,
}) => {
  const c = useTokens();
  const steps = [
    { r: range, h: spread, o: 0.18, line: true },
    { r: range * 0.78, h: spread * 0.64, o: 0.34 },
    { r: range * 0.52, h: spread * 0.34, o: 0.72 },
  ];
  return (
    <g>
      {steps.map((s, i) => (
        <path
          key={i}
          d={sectorPath(x, y, s.r, aim, s.h)}
          fill={i === 2 ? c.beamCore : c.beamMid}
          opacity={s.o}
          stroke={s.line ? c.beamCore : "none"}
          strokeWidth={s.line ? 3 : 0}
        />
      ))}
      <circle cx={x} cy={y} r={42} fill={c.beamMid} opacity={0.16} />
      <circle cx={x} cy={y} r={24} fill={c.beamMid} opacity={0.3} />
      <circle cx={x} cy={y} r={12} fill={c.beamCore} opacity={0.9} />
    </g>
  );
};

export type BankProps = {
  /** "on" = lit; "off" = lit until `offAt`, then dead. */
  lamp?: "on" | "off";
  /** "in" = the approved half-in posture; "gone" = out of sight, never injured. */
  shark?: "in" | "gone";
  /** Scene-local seconds the shark leaves the hands; null = already in the water. */
  releaseAt?: number | null;
  /** Scene-local seconds the arms come down; null = arms stay up on the lamp. */
  armsAt?: number | null;
  /** Scene-local seconds the last step up the bank lands; null = no climb. */
  climbAt?: number | null;
  /** Scene-local seconds the lamp clicks off; null = the lamp state never changes. */
  offAt?: number | null;
  /** Scene-local seconds the last ripple closes; null = the approved still ring. */
  ringAt?: number | null;
  /** World x the ripple rings and the still ring are centred on. */
  ringX?: number;
  /** The pale cold band lying far out on the water. */
  front?: "none" | "far";
  /** Scale and centre of the animal where it leaves your hands. */
  sharkScale?: number;
  sharkCx?: number;
  /** Card text; "" = no card. */
  card?: string;
  /** Scene-local seconds the card starts wiping in. */
  cardAt?: number | null;
  /** World x the card is centred on; the camera passes its own centre. */
  cardX?: number;
  /** Beam aim in degrees, reach in px, half-angle in degrees. */
  aim?: number;
  /** Degrees the arm holding the lamp turns with the beam; 0 = the approved plate. */
  swing?: number;
  range?: number;
  spread?: number;
  /** Draw the beam behind the animal, so the light never lies over its body. */
  beamBehind?: boolean;
  /** Artwork beyond the frame edges, px (for camera framings). */
  bleed?: number;
  /** 0..1: how alive the water is — your own breathing, the animal's. 0 = the approved plate. */
  waterLife?: number;
  /** px the animal travels away from you once it has dropped in. */
  sharkTravel?: number;
  /** World y it is held at in your hands, above the line. */
  sharkHoldY?: number;
  /** World y once it is down in the water. */
  sharkWaterY?: number;
  /** Seconds the drop through the line takes, and the swim away after it. */
  dropLen?: number;
  swimLen?: number;
  /** px you wade along the bank; 0 = you stand still. */
  wade?: number;
  /** Scene-local seconds the wade starts, and how long it takes. */
  wadeAt?: number | null;
  wadeLen?: number;
};

/** The bank drawing as bare SVG content, for a camera. */
export const BankContent: React.FC<BankProps> = ({
  lamp = "on",
  shark = "in",
  releaseAt = null,
  armsAt = null,
  climbAt = null,
  offAt = null,
  ringAt = null,
  ringX = 1180,
  front = "none",
  sharkScale = 0.9,
  sharkCx = 1060,
  card = "",
  cardAt = null,
  cardX = 960,
  aim = 102.4,
  swing = 0,
  range = 482,
  spread = 7.4,
  beamBehind = false,
  bleed = 0,
  waterLife = 0,
  sharkTravel = 0,
  sharkHoldY = 470,
  sharkWaterY = 530,
  dropLen = 1.2,
  swimLen = 1.9,
  wade = 0,
  wadeAt = null,
  wadeLen = 1.6,
}) => {
  const c = useTokens();
  const id = cleanId(useId());
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const t = frame / fps;
  const at = (s: number) => Math.round(s * fps);

  const sharkS = sharkScale;

  // beats: every one is a pure function of the scene frame. The swim is linear on
  // purpose: an eased swim covers the same distance but spends most of the scene
  // nearly stopped, which reads as a still plate with a nudge at one end.
  const lin = (a: number, b: number): number => (b <= a ? 1 : Math.max(0, Math.min(1, (frame - a) / (b - a))));
  const drop = releaseAt == null ? 1 : prog(frame, at(releaseAt), at(releaseAt + dropLen), easeInOut);
  const swim = releaseAt == null ? 0 : lin(at(releaseAt + dropLen * 0.35), at(releaseAt + dropLen * 0.35 + swimLen));
  /** The V the swim drags open: widens for the rest of the scene, never closes. */
  const wake = releaseAt == null ? 0 : lin(at(releaseAt), at(releaseAt + dropLen + swimLen + 0.9));
  const arms = armsAt == null ? 0 : prog(frame, at(armsAt), at(armsAt + 0.7));
  const climb = climbAt == null ? 0 : prog(frame, at(climbAt), at(climbAt + 0.9));
  const ringSpread = ringAt == null ? 0 : prog(frame, at(ringAt - 0.6), at(ringAt + 1.2));
  const cardP = cardAt == null ? 0 : prog(frame, at(cardAt), at(cardAt + 0.3), easeInOut);
  const off = offAt == null ? 0 : prog(frame, at(offAt), at(offAt + 0.12));
  const lit = lamp === "on" ? 1 : offAt == null ? 0 : 1 - off;
  /** The river after the click: one step down, never to black. */
  const dusk = offAt == null ? 0 : prog(frame, at(offAt), at(offAt + 0.26), easeInOut);

  // the animal: held at the line, down through it, then away to the right
  const sCx = sharkCx + sharkTravel * swim;
  const sCy = lerp(sharkHoldY, sharkWaterY, drop);
  const sX = sharkX(sCx, sharkS);

  const bx = -bleed;
  const bw = 1920 + bleed * 2;
  const by = -bleed;
  const bh = 1080 + bleed * 2;
  const left = -20 - bleed;
  const wadeP = wadeAt == null ? (wade !== 0 ? 1 : 0) : lin(at(wadeAt), at(wadeAt + wadeLen));
  const mx = MX + wade * wadeP - 26 * climb;
  const my = MY - 44 * climb;

  /** Where you stood when a wade ripple was made: the ring stays there. */
  const wadePos = (secs: number): number => {
    const u = Math.max(0, Math.min(1, (secs - (wadeAt ?? 0)) / Math.max(1e-3, wadeLen)));
    return MX + wade * u;
  };

  // the torch leaves the hand: the beam origin is the lens, riding the arm as it
  // comes down and riding your whole body when you climb or wade
  const breathe = waterLife * Math.sin(t * 1.45);
  const ms = MS * (1 + 0.009 * breathe);
  const armA = ((30 * arms + swing) * Math.PI) / 180;
  // the lens, exactly where the arm rotation puts it in the mascot's own space:
  // (226,30) turned about (58,-66), then the whole body's scale and translation
  const lensLocalX = 58 + 168 * Math.cos(armA) - 96 * Math.sin(armA);
  const lensLocalY = -66 + 168 * Math.sin(armA) + 96 * Math.cos(armA);
  // plus the approved plate's small bloom offset, so the default frame matches the approved still
  const beam: readonly [number, number] = [
    mx + lensLocalX * ms + (LENS[0] - (MX + 226 * MS)),
    my + 1.6 * breathe + lensLocalY * ms + (LENS[1] - (MY + 30 * MS)),
  ];
  const beamNode =
    lit > 0.02 ? (
      <LampBeam x={beam[0]} y={beam[1]} aim={aim + 30 * arms} spread={spread} range={range * lit} />
    ) : null;

  return (
    <g>
      {/* sky above the bank: two flat dusk steps */}
      <rect x={bx} y={by} width={bw} height={300 - by} fill={RIVER.skyHigh} />
      <rect x={bx} y={300} width={bw} height={50} fill={RIVER.skyLow} opacity={0.75} />

      {/* the bank: one flat strip with one lit top edge, then the water line */}
      <rect x={bx} y={350} width={bw} height={80} fill={RIVER.farBank} />
      <rect x={bx} y={350} width={bw} height={5} fill={RIVER.farBankLit} />
      <Specks n={16} seed="bank-top" x0={bleed > 0 ? bx : 0} x1={1920 - bx} y0={358} y1={420} r0={2} r1={5} color={RIVER.mudDark} opacity={0.5} />

      {/* the river: two flat steps, no extra horizon */}
      <rect x={bx} y={SURFACE} width={bw} height={310 + bleed} fill={c.tide} />
      <rect x={bx} y={740} width={bw} height={340 + bleed} fill={c.deep} />
      {/* the silt the plate hangs in the water: a few short specks, nothing else */}
      <Specks
        n={54}
        seed="bank-silt"
        x0={bleed > 0 ? bx : 0}
        x1={1920 - bx}
        y0={450}
        y1={1060 + bleed}
        r0={1.5}
        r1={4}
        color={RIVER.siltDim}
        opacity={0.4}
      />

      {/* the shallow bed, sloping down to the right under the water */}
      <path d={`M ${left} 466 C 220 500 520 580 900 770 C 980 812 1000 866 1000 1080 L ${left} 1080 Z`} fill={RIVER.mudDark} />
      <path d={`M ${left} 466 C 220 500 520 580 900 770`} fill="none" stroke={RIVER.silt} strokeWidth={4} opacity={0.12} />

      {/* the animal, half in: back just breaking the surface, dorsal well out */}
      {/* S02: the torch sits behind the animal, so the beam stops at its body */}
      {beamBehind ? beamNode : null}
      {shark === "gone" ? null : (
        <SharkRig x={sX} y={sCy} scale={sharkS} swim={0.7} lit />
      )}

      {/* the water itself: one tint over everything below the surface */}
      <rect x={bx} y={SURFACE} width={bw} height={1080 - SURFACE + bleed} fill={c.trench} opacity={0.4} />

      {/* the cold water arriving far out on the right: a shaped body, not a panel */}
      {front === "far" ? (
        <g>
          <path d={`M ${coldEdge(1530, 17, -0.05)} L ${1920 + bleed} 1140 L ${1920 + bleed} ${SURFACE} Z`} fill={c.bioDark} opacity={0.44} />
          <path d={`M ${coldEdge(1618, 10, -0.045)} L ${1920 + bleed} 1140 L ${1920 + bleed} ${SURFACE} Z`} fill={c.bio} opacity={0.24} />
          <path d={`M ${coldEdge(1580, 14, -0.04)} L ${1920 + bleed} 1140 L ${1920 + bleed} 620 Z`} fill={c.bioLight} opacity={0.07} />
          <path d={`M ${coldEdge(1530, 17, -0.05)}`} fill="none" stroke={c.bioLight} strokeWidth={3} opacity={0.4} />
        </g>
      ) : null}

      {/* ONE surface line */}
      <rect x={bx} y={SURFACE - 1} width={bw} height={2} fill={c.snow} opacity={0.28} />
      <rect x={bx} y={SURFACE - 6} width={bw} height={7} fill={RIVER.surfaceLit} opacity={0.1} />
      {ringAt == null ? (
        <ellipse cx={ringX} cy={SURFACE} rx={86} ry={8} fill="none" stroke={c.snow} strokeWidth={3} opacity={0.26} />
      ) : (
        <ellipse
          cx={ringX}
          cy={SURFACE}
          rx={18 + 104 * ringSpread}
          ry={7 + 9 * ringSpread}
          fill="none"
          stroke={c.snow}
          strokeWidth={3}
          opacity={0.45 * (1 - 0.45 * ringSpread)}
        />
      )}

      {/* the surface breaks where the shark left the hands: one pale V, widening
          and travelling with it, so the whole crossing reads as water parted */}
      {releaseAt != null && wake > 0.02 && shark === "in" ? (
        <g stroke={c.snow} strokeLinecap="round" opacity={0.55} fill="none">
          <path
            d={`M ${sCx - 34 - 96 * wake} ${SURFACE} L ${sCx} ${SURFACE - 10 - 16 * wake} L ${sCx + 34 + 96 * wake} ${SURFACE} Z`}
            fill={c.snow}
            opacity={0.18}
            stroke="none"
          />
          <path d={`M ${sCx - 34 - 96 * wake} ${SURFACE} L ${sCx} ${SURFACE - 10 - 16 * wake}`} strokeWidth={7} />
          <path d={`M ${sCx + 34 + 96 * wake} ${SURFACE} L ${sCx} ${SURFACE - 10 - 16 * wake}`} strokeWidth={7} />
          <path d={`M ${sCx - 110 - 60 * wake} ${SURFACE + 6} L ${sCx} ${SURFACE + 2}`} strokeWidth={4} opacity={0.6} />
          <path d={`M ${sCx + 110 + 60 * wake} ${SURFACE + 6} L ${sCx} ${SURFACE + 2}`} strokeWidth={4} opacity={0.6} />
        </g>
      ) : null}

      {/* the water you push aside wading out: rings left where each step landed */}
      {wadeAt == null || wade === 0
        ? null
        : [0, 1, 2].map((k) => {
            const born = wadeAt + (k * wadeLen) / 3;
            const age = prog(frame, at(born), at(born + 1.15), easeOut);
            if (age <= 0 || age >= 1) return null;
            const cxr = wadePos(born);
            return (
              <ellipse
                key={`w${k}`}
                cx={cxr}
                cy={SURFACE + 1}
                rx={34 + 118 * age}
                ry={8 + 11 * age}
                fill="none"
                stroke={c.snow}
                strokeWidth={3}
                opacity={0.5 * (1 - age)}
              />
            );
          })}

      {/* reeds behind you, based at the waterline, never crossing your body */}
      <path d="M 156 436 C 148 356 158 306 176 268 C 184 322 172 386 166 436 Z" fill={RIVER.grass} />
      <path d="M 206 436 C 202 370 214 318 234 282 C 240 344 226 400 220 436 Z" fill={RIVER.grassLit} opacity={0.8} />
      <path d="M 252 436 C 250 388 262 348 280 318 C 286 366 272 408 266 436 Z" fill={RIVER.grass} opacity={0.7} />

      {/* the light: a lit patch on the flank, then the lamp's stepped beam */}
      <clipPath id={`sk${id}`}>
        <g transform={`translate(${sX} ${sCy}) scale(${sharkS})`}>
          <path d={bodyAt(t, 0.7)} />
        </g>
      </clipPath>
      <g clipPath={`url(#sk${id})`}>
        <ellipse
          cx={sCx + 10}
          cy={sCy - 22}
          rx={92}
          ry={44}
          fill={c.beamCore}
          opacity={0.26}
          transform={`rotate(11 ${sCx + 10} ${sCy - 22})`}
        />
      </g>
      {lit > 0.02 && !beamBehind ? (
        <LampBeam x={beam[0]} y={beam[1]} aim={aim + 30 * arms} spread={spread} range={range * lit} />
      ) : null}

      {/* you: torso and head above water, arms drawn forward with the lamp */}
      <clipPath id={`ma${id}`}>
        <rect x={bx} y={by} width={bw} height={SURFACE - by} />
      </clipPath>
      <g clipPath={`url(#ma${id})`}>
        <g transform={`translate(${mx} ${my + 1.6 * breathe}) scale(${ms})`}>
          <clipPath id={`mw${id}`}>
            <rect x={-72} y={-330} width={144} height={440} />
            <circle cx={0} cy={-150} r={92} />
          </clipPath>
          <g clipPath={`url(#mw${id})`}>
            <Mascot x={0} y={0} scale={1} mood="calm" look={[0.35, 0]} holdLight={false} outfit={{ accessory: "none" }} />
          </g>
          {/* right arm forward and up, gloved hand on the lamp above the water */}
          <g transform={`rotate(${30 * arms + swing} 58 -66)`}>
            <path d="M 58 -66 C 104 -62 130 -34 146 20" fill="none" stroke={c.suitShade} strokeWidth={44} strokeLinecap="round" />
            <circle cx={150} cy={30} r={24} fill={c.gear} />
            {/* the lamp: a solid body and a lens you can see */}
            <rect x={158} y={10} width={58} height={40} rx={11} fill={c.gear} />
            <rect x={210} y={2} width={14} height={56} rx={6} fill={c.gearShade} />
            <ellipse cx={LENS_LOCAL[0]} cy={LENS_LOCAL[1]} rx={7} ry={24} fill={lit > 0.5 ? c.beamCore : c.gearShade} />
          </g>
          {/* left arm out and forward, clear of the torso */}
          <g transform={`rotate(${-12 * arms} -58 -66)`}>
            <path d="M -58 -66 C -80 -40 -94 -8 -104 18" fill="none" stroke={c.suitShade} strokeWidth={44} strokeLinecap="round" />
            <circle cx={-106} cy={24} r={22} fill={c.gear} />
          </g>
        </g>
      </g>

      {/* foreground: the near bank you stand on, out of focus at the bottom-left */}
      <path d={`M ${left} 1080 L ${left} 742 C 120 786 250 880 330 1010 C 360 1052 380 1070 390 1080 Z`} fill={RIVER.mudDark} />
      <path d="M -20 742 C 120 786 250 880 330 1010" fill="none" stroke={RIVER.mudLit} strokeWidth={5} opacity={0.35} />
      <path d="M 26 806 C 18 700 30 620 52 566 C 62 636 46 726 42 806 Z" fill={RIVER.grass} opacity={0.9} />
      <path d="M 96 856 C 92 768 106 700 130 654 C 136 724 118 796 112 856 Z" fill={RIVER.grassLit} opacity={0.55} />

      {/* foreground on the far bank: reeds at the right edge, a dark corner */}
      <path d="M 1920 1080 L 1760 1080 C 1748 972 1762 872 1790 800 C 1800 884 1786 986 1790 1080 Z" fill={RIVER.grass} opacity={0.55} />
      <path d="M 1860 1080 C 1850 1000 1866 916 1898 852 C 1906 936 1888 1014 1888 1080 Z" fill={RIVER.grass} opacity={0.4} />
      <path d="M 1920 1080 L 1920 900 C 1880 916 1852 960 1840 1010 C 1856 1046 1888 1070 1920 1080 Z" fill={RIVER.mudDark} opacity={0.9} />

      {/* your waist breaks the line once */}
      <ellipse cx={mx} cy={SURFACE} rx={96 - 30 * climb} ry={9 - 3 * climb} fill="none" stroke={c.snow} strokeWidth={3} opacity={0.3} />

      {/* the click: one step down to the dusk river, the surface line, the card.
          Always readable — the water stays a dim grey-brown, never black. */}
      {dusk > 0 ? (
        <g>
          <rect x={bx} y={by} width={bw} height={bh} fill={NIGHT} opacity={0.86 * dusk} />
          <rect x={bx} y={SURFACE - 1} width={bw} height={3} fill={c.snow} opacity={0.5 * dusk} />
          {card && cardP > 0 ? (
            <g>
              <rect x={cardX - 380} y={640 - 95 + 12} width={760} height={190} rx={18} fill={c.cardShade} />
              <rect x={cardX - 380} y={640 - 95} width={760} height={190} rx={18} fill={c.cardPaper} />
              <clipPath id={`cd${id}`}>
                <rect x={cardX - 380} y={640 - 95} width={760 * cardP} height={190} />
              </clipPath>
              <g clipPath={`url(#cd${id})`}>
                <text
                  x={cardX}
                  y={672}
                  textAnchor="middle"
                  fontFamily={tokens.font.family}
                  fontWeight={tokens.font.weightNormal}
                  fontSize={92}
                  fill={c.cardInk}
                >
                  {card}
                </text>
              </g>
            </g>
          ) : null}
        </g>
      ) : null}
    </g>
  );
};

/** The approved bank plate: its own stage, default state. */
export const Bank: React.FC = () => (
  <WideStage bg={RIVER.skyHigh}>
    <BankContent />
  </WideStage>
);
