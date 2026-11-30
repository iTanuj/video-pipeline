import React, { useId } from "react";
import { useCurrentFrame, useVideoConfig } from "remotion";
import { Diver, type DiverMood } from "../kit/Mascot";
import { Label } from "../kit/Label";
import { Stage } from "../kit/Stage";
import { useTokens } from "../kit/PaletteContext";
import { tokens } from "../kit/tokens";
import { cleanId, easeInOut, easeOut, lerp, prog } from "../kit/util";
import { ChameleonRig } from "../kit/cast/chameleon/ChameleonRig";
import { MirrorPlane } from "../kit/cast/chameleon/MirrorPlane";
import { rigX } from "../kit/cast/chameleon/scene";

/** The premise object held into the frame: the built-in flashlight or any React node. */
export type HookHero = "flashlight" | "sign" | "mirror_tile" | React.ReactNode;

export type HookCloseupProps = {
  /** Hero object: "flashlight" (pilot premise), "sign", or a custom node drawn around the lens centre. */
  hero?: HookHero;
  /** Scene-local seconds when the lens catches the light. */
  igniteAt?: number;
  /** [mood before ignition, mood after]. */
  mood?: [DiverMood, DiverMood];
  /** Lens centre in 1080x1920 space. */
  center?: [number, number];
  /** Lens radius. */
  radius?: number;
  /** Premise title lines; the first line is the big hook line. */
  title?: string[];
  /** Scene-local seconds the title stays before wiping out. */
  titleHold?: number;
  /** Tilt of the hero object, degrees. */
  tilt?: number;
};

/** A hanging wooden sign, usable as a topic's premise object. Drawn around the lens centre; big enough to peek past the lens rings. */
export const SignHero: React.FC<{ text?: string }> = ({ text = "DIVE IN" }) => {
  const c = useTokens();
  return (
    <g>
      <line x1={-430} y1={-900} x2={-230} y2={-330} stroke={c.gearShade} strokeWidth={16} strokeLinecap="round" />
      <line x1={430} y1={-900} x2={230} y2={-330} stroke={c.gearShade} strokeWidth={16} strokeLinecap="round" />
      <rect x={-276} y={-356} width={580} height={420} rx={36} fill={c.cardShade} />
      <rect x={-292} y={-372} width={580} height={420} rx={36} fill={c.cardPaper} />
      <text x={-2} y={-118} textAnchor="middle" fontFamily={tokens.font.family} fontWeight={400} fontSize={110} fill={c.cardInk}>
        {text}
      </text>
    </g>
  );
};

const resolveHero = (hero: HookHero): { builtIn: boolean; tile: boolean; node: React.ReactNode } => {
  if (hero === "mirror_tile") return { builtIn: false, tile: true, node: null };
  if (hero === "sign") return { builtIn: false, tile: false, node: <SignHero /> };
  if (hero === "flashlight" || hero == null) return { builtIn: true, tile: false, node: null };
  return { builtIn: false, tile: false, node: hero };
};

/**
 * The premise object for the mirror film: one full-bleed tilted mirror tile with
 * the box lid dropping onto its top edge on frame 0. At `igniteAt` the glass
 * catches the light and a green flank slides across it — he is already in there,
 * which is the premise. Flat and hard-edged: no gradient, one shade step.
 */
const MirrorTileHero: React.FC<{ cx: number; cy: number; igniteAt: number; tilt: number }> = ({ cx, cy, igniteAt, tilt }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const c = useTokens();
  const id = cleanId(useId());

  const f0 = Math.round(igniteAt * fps);
  const on = frame >= f0;
  const ign = prog(frame, f0, f0 + 6, easeOut);
  const drop = prog(frame, 0, 9, easeOut);
  // he slides in from the left and settles centred on the glass, so the premise
  // ("he is already in there") is legible on the same frame the light catches it
  const slideK = prog(frame, 0, f0 + 10, easeInOut);
  const drift = Math.sin(frame * 0.05) * 10 * slideK;
  const sway = Math.sin(frame * 0.35) * 1.6;

  const x0 = cx - 540;
  const y0 = cy - 650;
  const w = 1080;
  const h = 1310;

  const s = 1;
  const edgeX = lerp(x0 - 520, x0 + w * 0.5, slideK) + drift;
  const lidY = lerp(y0 - 600, y0 - 74, drop);

  return (
    <g transform={`rotate(${tilt + sway} ${cx} ${cy})`}>
      <MirrorPlane x={x0} y={y0} w={w} h={h} orient="v" rim />

      {/* ignition: the face catches light in one hard step, never a gradient */}
      {on ? <rect x={x0} y={y0} width={w} height={h} fill={c.beamMid} opacity={0.1 * ign} /> : null}

      <clipPath id={`mt${id}`}>
        <rect x={x0} y={y0} width={w} height={h} />
      </clipPath>
      <g clipPath={`url(#mt${id})`}>
        {/* the green flank travelling through the glass, with the lit seam it leads with */}
        {on ? <ChameleonRig x={rigX(edgeX, s)} y={y0 + h * 0.58} scale={s} hue={0} tailCurl={0.6} headYaw={2} /> : null}
        {on ? (
          <rect x={edgeX + 445} y={y0} width={20} height={h} fill={c.beamCore} opacity={0.75 * ign * (1 - prog(frame, f0, f0 + 14))} />
        ) : null}
        {/* the sheen: hard lines, the mirror telling you it is a mirror */}
        <path d={`M ${x0 + 120} ${y0 + h} L ${x0 + 640} ${y0}`} stroke={c.beamCore} strokeWidth={12} opacity={0.34} />
        <path d={`M ${x0 + 184} ${y0 + h} L ${x0 + 704} ${y0}`} stroke={c.beamCore} strokeWidth={4} opacity={0.24} />
      </g>

      {/* the box lid dropping onto the tile's top edge on frame 0 */}
      <rect x={x0 - 80} y={lidY + 12} width={w + 160} height={74} rx={16} fill={c.cardShade} />
      <rect x={x0 - 80} y={lidY} width={w + 160} height={74} rx={16} fill={c.cardPaper} />
      <rect x={x0 - 80} y={lidY} width={w + 160} height={74} rx={16} fill="none" stroke={c.cardInk} strokeWidth={8} opacity={0.5} />
    </g>
  );
};

/**
 * `hook_closeup`: the premise shot — a hero object fills the lens, the mascot's
 * face reflected in the glass, the premise title wiping in. Any topic swaps the
 * hero object; beat timing stays props.
 */
export const HookCloseup: React.FC<HookCloseupProps> = ({
  hero = "flashlight",
  igniteAt = 0.35,
  mood = ["calm", "shocked"],
  center = [590, 1130],
  radius = 290,
  title = ["WHAT IF…", "YOU SHINE A FLASHLIGHT", "AT THE OCEAN FLOOR"],
  titleHold = 2.0,
  tilt = -13,
}) => {
  const frame = useCurrentFrame();
  const { fps, durationInFrames } = useVideoConfig();
  const c = useTokens();
  const id = cleanId(useId());
  const [cx, cy] = center;
  const R = radius;
  const m = mood[1];
  const { builtIn, tile, node } = resolveHero(hero);

  const f0 = Math.round(igniteAt * fps);
  const on = frame >= f0;
  const k = prog(frame, f0, f0 + 4);
  const flare = prog(frame, f0, f0 + 22, (x) => 1 - Math.pow(1 - x, 2));
  const zoom = 1 + 0.08 * Math.min(1, frame / durationInFrames);
  const jitter = on ? Math.max(0, 1 - (frame - f0) / 10) * 10 * Math.sin(frame * 3) : Math.sin(frame * 1.9) * 3;
  const dS = (R * 0.78) / 90;
  const squeeze = frame >= f0 - 3 && frame < f0 + 3 ? 8 : 0;
  const pulse = on ? 0.5 + 0.5 * Math.sin((frame - f0) * 0.55) : 0;
  const sway = Math.sin(frame * 0.35) * 1.6;
  const tOut = Math.round(titleHold * fps);
  const titleOut = prog(frame, tOut, tOut + 8);

  return (
    <Stage>
      <clipPath id={`lc${id}`}>
        <circle cx={cx} cy={cy} r={R * 0.84} />
      </clipPath>
      {tile ? (
        <MirrorTileHero cx={cx} cy={cy} igniteAt={igniteAt} tilt={tilt} />
      ) : (
      <g transform={`translate(${jitter} 0) translate(${cx} ${cy}) scale(${zoom}) translate(${-cx} ${-cy})`}>
        {on && !tile ? (
          <g>
            {[0, 1, 2, 3, 4].map((i) => (
              <circle
                key={i}
                cx={cx}
                cy={cy}
                r={R * 1.4 + (R * (2.6 + i * 1.6) - R * 1.4) * flare + i * 10}
                fill="none"
                stroke={i % 2 ? c.sun : c.beamMid}
                strokeWidth={26 - i * 4}
                opacity={(0.9 - i * 0.12) * (1 - flare * 0.5)}
              />
            ))}
            <circle cx={cx} cy={cy} r={R * 2.3 * (0.6 + 0.4 * flare)} fill={c.beamMid} opacity={0.16} />
            <circle cx={cx} cy={cy} r={R * (1.65 + 0.12 * pulse)} fill={c.beamMid} opacity={0.3 * k} />
            {[0, 1, 2].map((i) => {
              const ph = (((frame - f0) / 14 + i / 3) % 1 + 1) % 1;
              return <circle key={i} cx={cx} cy={cy} r={R * (1.3 + ph * 1.6)} fill="none" stroke={c.beamCore} strokeWidth={10 * (1 - ph)} opacity={0.5 * (1 - ph)} />;
            })}
          </g>
        ) : null}
        <g transform={`rotate(${tilt + sway} ${cx} ${cy})`}>
          {builtIn ? (
            <g>
              <path d={`M ${cx - R * 0.8} ${cy + R * 1.1} L ${cx + R * 0.8} ${cy + R * 1.1} L ${cx + R * 0.66} ${cy + R * 6} L ${cx - R * 0.66} ${cy + R * 6} Z`} fill={c.gearShade} />
              <rect x={cx - R * 0.66} y={cy + R * 1.9} width={R * 1.32} height={R * 0.14} rx={R * 0.06} fill={c.gear} />
              <g transform={`translate(0 ${squeeze})`}>
                <path d={`M ${cx - R * 1.05} ${cy + R * 4.0} L ${cx + R * 1.05} ${cy + R * 4.0} L ${cx + R * 1.35} ${cy + R * 7} L ${cx - R * 1.35} ${cy + R * 7} Z`} fill={c.suitShade} />
                <rect x={cx - R * 1.2} y={cy + R * 3.85} width={R * 2.4} height={R * 0.34} rx={R * 0.1} fill={c.gear} />
                <rect x={cx - R} y={cy + R * 2.2} width={R * 2.0} height={R * 1.8} rx={R * 0.4} fill={c.suitShade} />
                {[0, 1, 2, 3].map((i) => (
                  <rect key={i} x={cx - R * 1.25} y={cy + R * (2.3 + i * 0.4)} width={R * 2.3} height={R * 0.4} rx={R * 0.2} fill={c.suit} stroke={c.suitShade} strokeWidth={6} />
                ))}
                <rect x={cx + R * 0.72} y={cy + R * 1.35} width={R * 0.52} height={R * 1.3} rx={R * 0.26} fill={c.suit} stroke={c.suitShade} strokeWidth={6} transform={`rotate(8 ${cx + R * 0.98} ${cy + R * 2.0})`} />
              </g>
            </g>
          ) : (
            <g transform={`translate(${cx} ${cy})`}>{node}</g>
          )}
          <circle cx={cx} cy={cy} r={R * 1.25} fill={c.gearShade} />
          <circle cx={cx} cy={cy} r={R * 1.12} fill={c.gear} />
          <circle cx={cx} cy={cy} r={R * 1.02} fill={on ? c.sun : "#1B2744"} />
          <circle cx={cx} cy={cy} r={R * 0.92} fill={on ? c.beamMid : "#16203D"} />
          <clipPath id={`lc${id}`}>
            <circle cx={cx} cy={cy} r={R * 0.84} />
          </clipPath>
          <circle cx={cx} cy={cy} r={R * 0.84} fill={on ? c.beamCore : "#0B1330"} />
          <g clipPath={`url(#lc${id})`} opacity={on ? 0.9 : 0.6}>
            <g transform={`translate(${cx} ${cy}) scale(${-dS} ${dS}) translate(0 150)`}>
              <Diver x={0} y={0} mood={m} look={[Math.sin(frame * 0.22) * 0.8, -0.2]} holdLight={false} />
            </g>
          </g>
          <path d={`M ${cx - R * 0.62} ${cy - R * 0.3} A ${R * 0.7} ${R * 0.7} 0 0 1 ${cx - R * 0.2} ${cy - R * 0.66}`} fill="none" stroke="#FFFFFF" strokeWidth={14} opacity={0.7} strokeLinecap="round" />
        </g>
      </g>
      )}
      <g opacity={1 - titleOut} transform={`translate(${-60 * titleOut} 0)`}>
        {title.map((line, i) => (
          <Label
            key={i}
            text={line}
            x={tokens.safe.left + 10}
            y={(i === 0 ? 340 : 340 + 30 + i * 116) + (tile ? 70 : 0)}
            size={i === 0 ? 180 : 80}
            color={i === 0 ? c.sun : c.beamCore}
            progress={prog(frame, i * 2, i * 2 + 8)}
          />
        ))}
      </g>
    </Stage>
  );
};
