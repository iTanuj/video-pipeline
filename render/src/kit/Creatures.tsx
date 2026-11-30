import React, { useId } from "react";
import { useCurrentFrame } from "remotion";
import { Shaded } from "./Shaded";
import { useTokens } from "./PaletteContext";
import { cleanId } from "./util";

/** Shared placement props. All creatures are drawn facing right at scale 1, centred near the origin. */
export type CreatureBase = {
  x: number;
  y: number;
  scale?: number;
  /** Mirror so the animal faces left. */
  flip?: boolean;
  /** 0..1 rim light from the beam on the side facing it. */
  lit?: number;
};

const place = (x: number, y: number, scale = 1, flip = false) => `translate(${x} ${y}) scale(${flip ? -scale : scale} ${scale})`;

/* ------------------------------------------------------------------ fangtooth-style fish */

export type FangtoothProps = CreatureBase & {
  /** Tail swing in degrees. */
  tail?: number;
  /** Jaw opening, degrees. */
  jaw?: number;
  /** Eye pupil size multiplier (a bright light shrinks it). */
  pupil?: number;
};

/** Dark, big-headed deep-sea fish with a huge jaw of long fangs, spiny back and translucent tail. Species deliberately unnamed. */
export const Fangtooth: React.FC<FangtoothProps> = ({ x, y, scale = 1, flip, lit = 0, tail: tailIn = 0, jaw = 8, pupil = 1 }) => {
  const c = useTokens();
  const tail = tailIn + Math.sin(useCurrentFrame() * 0.16) * 5;
  const body =
    "M 208 -6 C 196 -62 146 -104 74 -104 C -6 -104 -78 -72 -130 -30 C -150 -14 -166 -6 -180 -4 L -180 8 C -166 12 -150 22 -130 40 C -80 76 -10 90 52 86 C 102 82 150 62 172 34 L 208 -6 Z";
  return (
    <g transform={place(x, y, scale, flip)}>
      <g transform={`rotate(${tail} -170 2)`}>
        <path d="M -170 2 L -262 -70 C -240 -20 -240 26 -262 74 Z" fill={c.fishRim} opacity={0.35} />
        <path d="M -170 2 L -262 -70 M -170 2 L -250 -20 M -170 2 L -250 26 M -170 2 L -262 74" stroke={c.fishRim} strokeWidth={3} opacity={0.6} fill="none" />
      </g>
      <path d="M 10 -102 L -16 -140 L 34 -106 Z M 50 -104 L 40 -134 L 84 -104 Z" fill={c.fishShade} />
      <path d="M 40 84 L 6 134 L 78 88 Z" fill={c.fishRim} opacity={0.35} />
      <g transform={`rotate(${jaw} 56 56)`}>
        <Shaded d="M 56 56 C 112 106 200 98 246 26 L 236 6 C 196 54 130 60 56 36 Z" base={c.fish} shade={c.fishShade} />
        {[96, 128, 160, 192, 220].map((fx, i) => (
          <path key={fx} d={`M ${fx} ${66 - i * 3} l 5 -${46 - i * 3} l 9 ${46 - i * 3} Z`} fill="#EAF2FF" />
        ))}
      </g>
      <Shaded d={body} base={c.fish} shade={c.fishShade} />
      <path d="M 208 -6 C 196 -62 146 -104 74 -104 C -6 -104 -78 -72 -130 -30" fill="none" stroke={c.fishRim} strokeWidth={7} strokeLinecap="round" opacity={lit} />
      {[150, 182, 208].map((fx, i) => (
        <path key={fx} d={`M ${fx} ${2 + i * -2} l 5 38 l 9 -38 Z`} fill="#EAF2FF" />
      ))}
      <path d="M 110 -58 Q 90 -10 108 40" fill="none" stroke={c.fishShade} strokeWidth={5} strokeLinecap="round" />
      {[-120, -80, -40, 0, 40].map((px, i) => (
        <circle key={px} cx={px} cy={50 + (i % 2) * 8} r={6} fill={c.bio} opacity={0.75} />
      ))}
      <circle cx={150} cy={-44} r={19} fill="#D6E6FF" />
      <circle cx={154} cy={-44} r={11 * pupil} fill={c.abyss} />
      <circle cx={158} cy={-49} r={4} fill="#FFFFFF" />
    </g>
  );
};

/* ------------------------------------------------------------------ lanternfish-style fish */

export type LanternfishProps = CreatureBase & { tail?: number };

/** Slender silvery-blue fish with a big eye, rows of belly lights and a clear forked tail. Species unnamed. */
export const Lanternfish: React.FC<LanternfishProps> = ({ x, y, scale = 1, flip, lit = 0, tail: tailIn = 0 }) => {
  const c = useTokens();
  const tail = tailIn + Math.sin(useCurrentFrame() * 0.2) * 5;
  const body = "M 196 6 C 176 -30 112 -54 30 -54 C -60 -52 -130 -28 -190 -2 L -190 10 C -130 28 -60 50 30 48 C 112 46 176 26 196 6 Z";
  return (
    <g transform={place(x, y, scale, flip)}>
      <g transform={`rotate(${tail} -186 4)`}>
        <path d="M -186 4 L -262 -58 C -244 -22 -244 30 -262 68 Z" fill={c.fishRim} opacity={0.35} />
        <path d="M -186 4 L -258 -42 M -186 4 L -250 4 M -186 4 L -258 52" stroke={c.fishRim} strokeWidth={3} opacity={0.6} fill="none" />
      </g>
      <path d="M -30 -52 L -52 -74 L -4 -54 Z" fill={c.fishShade} />
      <Shaded d={body} base={c.fish} shade={c.fishShade} />
      <path d="M 196 6 C 176 -30 112 -54 30 -54 C -60 -52 -130 -28 -190 -2" fill="none" stroke={c.fishRim} strokeWidth={7} strokeLinecap="round" opacity={lit} />
      <path d="M 196 6 Q 160 14 132 10" fill="none" stroke={c.fishShade} strokeWidth={5} strokeLinecap="round" />
      {[-120, -80, -40, 0, 40, 80, 118].map((px, i) => (
        <g key={px}>
          <circle cx={px} cy={34 - Math.abs(px) * 0.03} r={7} fill={c.bioLight} />
          <circle cx={px + 18} cy={22 - Math.abs(px) * 0.02} r={4.5} fill={c.bio} opacity={i % 2 ? 0.9 : 0.5} />
        </g>
      ))}
      <circle cx={146} cy={-6} r={28} fill="#D6E6FF" />
      <circle cx={150} cy={-6} r={18} fill={c.abyss} />
      <circle cx={157} cy={-13} r={6} fill="#FFFFFF" />
    </g>
  );
};

/* ------------------------------------------------------------------ grenadier-type fish */

export type GrenadierProps = CreatureBase & {
  /** 0 open eye .. 1 closed. */
  lid?: number;
};

/** Big-headed fish with a long tapering "rat tail" (the grenadier body plan). Drawn generically, not as a specific species. */
export const Grenadier: React.FC<GrenadierProps> = ({ x, y, scale = 1, flip, lit = 0, lid = 0.5 }) => {
  const c = useTokens();
  const sway = Math.sin(useCurrentFrame() * 0.07) * 1.6;
  const id = cleanId(useId());
  const body =
    "M 190 12 C 178 -34 136 -70 76 -70 C 6 -70 -110 -38 -250 -8 L -400 2 L -250 10 C -110 36 6 62 76 58 C 136 56 176 44 190 12 Z";
  return (
    <g transform={`${place(x, y, scale, flip)} rotate(${sway} 150 0)`}>
      <path d="M 30 -68 L 6 -134 C 40 -120 72 -98 86 -68 Z" fill={c.fishRim} opacity={0.4} />
      <path d="M 40 -70 L 28 -122 M 56 -70 L 52 -116 M 72 -68 L 74 -102" stroke={c.fishRim} strokeWidth={3} opacity={0.7} fill="none" />
      <path d="M 0 54 C -80 58 -160 46 -230 30 L -230 14 C -160 26 -80 38 0 40 Z" fill={c.fishRim} opacity={0.4} />
      <Shaded d={body} base={c.fish} shade={c.fishShade} />
      <path d="M 190 12 C 178 -34 136 -70 76 -70 C 6 -70 -110 -38 -250 -8" fill="none" stroke={c.fishRim} strokeWidth={7} strokeLinecap="round" opacity={lit} />
      <path d="M 148 34 Q 176 32 190 20" fill="none" stroke={c.fishShade} strokeWidth={5} strokeLinecap="round" />
      <path d="M 150 40 Q 150 70 138 84" fill="none" stroke={c.fishShade} strokeWidth={3} strokeLinecap="round" />
      {[-60, -20, 20, 60].map((px) => (
        <circle key={px} cx={px} cy={44} r={5} fill={c.bio} opacity={0.7} />
      ))}
      <circle cx={128} cy={-10} r={38} fill="#D6E6FF" />
      <circle cx={132} cy={-8} r={25} fill={c.abyss} />
      <circle cx={140} cy={-17} r={7} fill="#FFFFFF" />
      <clipPath id={`gl${id}`}>
        <circle cx={128} cy={-10} r={38} />
      </clipPath>
      <g clipPath={`url(#gl${id})`}>
        <rect x={88} y={-50} width={80} height={80 * lid + 2} fill={c.fish} />
        <rect x={88} y={-50 + 80 * lid} width={80} height={6} fill={c.fishShade} />
      </g>
    </g>
  );
};

/* ------------------------------------------------------------------ loosejaw */

export type LoosejawProps = CreatureBase & {
  /** Jaw opening in degrees. */
  jaw?: number;
  /** 0..1 brightness of the red light organ under the eye. */
  organ?: number;
};

/** Slender dragonfish-type predator: big eye, hanging lower jaw, red light organ under the eye. */
export const Loosejaw: React.FC<LoosejawProps> = ({ x, y, scale = 1, flip, lit = 0, jaw = 6, organ = 1 }) => {
  const c = useTokens();
  const barbel = Math.sin(useCurrentFrame() * 0.12) * 7;
  const body =
    "M 196 -2 C 184 -42 140 -72 92 -70 C 40 -68 0 -52 -30 -40 C -120 -16 -220 -4 -330 2 C -220 10 -120 30 -30 44 C 20 58 80 60 124 48 C 164 38 188 18 196 -2 Z";
  return (
    <g transform={place(x, y, scale, flip)}>
      <Shaded d="M -326 2 L -384 -34 L -368 2 L -384 38 Z" base="#6A2538" shade="#42141F" />
      <Shaded d="M -30 -28 L -60 -70 L 20 -34 Z" base="#6A2538" shade="#42141F" />
      <g transform={`rotate(${jaw} 70 30)`}>
        <Shaded d="M 70 54 C 120 76 180 78 224 58 L 230 46 C 186 58 126 58 70 40 Z" base="#6A2538" shade="#42141F" />
        {[100, 130, 160, 190].map((tx) => (
          <path key={tx} d={`M ${tx} 56 l 6 -16 l 6 16 Z`} fill="#F3D9D2" />
        ))}
      </g>
      <Shaded d={body} base="#6A2538" shade="#42141F" />
      <path d="M 196 -2 C 184 -42 140 -72 92 -70 C 40 -68 0 -52 -30 -40" fill="none" stroke={c.red} strokeWidth={6} strokeLinecap="round" opacity={lit} />
      {[150, 176].map((tx) => (
        <path key={tx} d={`M ${tx} 36 l 6 14 l 6 -14 Z`} fill="#F3D9D2" />
      ))}
      <circle cx={136} cy={-20} r={28} fill="#2A0A12" />
      <circle cx={140} cy={-20} r={17} fill={c.red} opacity={0.9} />
      <circle cx={146} cy={-26} r={5} fill="#FFFFFF" />
      {/* red light organ under the eye: solid core plus two hard rings */}
      <ellipse cx={138} cy={22} rx={38} ry={26} fill={c.red} opacity={0.14 * organ} />
      <ellipse cx={138} cy={22} rx={25} ry={16} fill={c.red} opacity={0.3 * organ} />
      <ellipse cx={138} cy={22} rx={15} ry={9} fill={organ > 0 ? "#FFB0BA" : c.redDeep} />
      <g transform={`rotate(${barbel} 224 58)`}>
        <path d="M 224 58 Q 214 112 238 148" fill="none" stroke="#6A2538" strokeWidth={4} strokeLinecap="round" />
        <circle cx={238} cy={154} r={11} fill={c.red} opacity={0.35 * organ} />
        <circle cx={238} cy={154} r={6} fill="#FFB0BA" />
      </g>
      {[-200, -140, -80, -20, 40].map((px) => (
        <circle key={px} cx={px} cy={26} r={5} fill={c.bio} opacity={0.5} />
      ))}
    </g>
  );
};

/* ------------------------------------------------------------------ vent shrimp */

export type VentShrimpProps = CreatureBase & {
  /** 0..1 how strongly the pale dorsal light-sensing patch is flaring. */
  flare?: number;
  /** Leg wiggle phase in radians. */
  wiggle?: number;
  /** Body tilt in degrees (turning toward the light). */
  rot?: number;
  /** Antenna sway in degrees. */
  sway?: number;
};

/** Hydrothermal-vent shrimp: pale, hunched, with the pale dorsal patch where its light-sensing organ sits. */
export const VentShrimp: React.FC<VentShrimpProps> = ({ x, y, scale = 1, flip, lit = 0, flare = 0, wiggle = 0, rot = 0, sway = 0 }) => {
  const c = useTokens();
  return (
    <g transform={`${place(x, y, scale, flip)} rotate(${rot})`}>
      <g transform={`rotate(${sway} 140 -10)`}>
        <path d="M 140 -14 C 190 -44 250 -34 306 -76" fill="none" stroke={c.shrimpShade} strokeWidth={5} strokeLinecap="round" />
        <path d="M 138 -6 C 200 -8 262 14 318 -8" fill="none" stroke={c.shrimpShade} strokeWidth={4} strokeLinecap="round" />
      </g>
      {[-40, -10, 20, 50, 80].map((lx, i) => (
        <path
          key={lx}
          d={`M ${lx} 66 q ${6 + Math.sin(wiggle + i) * 8} 28 ${-8 + Math.cos(wiggle + i) * 8} 52`}
          fill="none"
          stroke={c.shrimpShade}
          strokeWidth={7}
          strokeLinecap="round"
        />
      ))}
      <Shaded d="M -185 112 L -226 142 L -190 154 L -154 142 Z" base={c.shrimp} shade={c.shrimpShade} />
      <Shaded d="M -110 30 C -170 20 -204 60 -184 112 C -170 146 -122 152 -92 126 C -132 130 -152 96 -140 70 C -132 52 -120 46 -100 48 Z" base={c.shrimp} shade={c.shrimpShade} />
      <Shaded d="M 142 -10 C 122 -62 50 -82 -20 -66 C -80 -52 -122 -10 -112 40 C -106 72 -60 86 -20 78 C 30 70 112 52 142 -10 Z" base={c.shrimp} shade={c.shrimpShade} />
      <path d="M 142 -10 C 122 -62 50 -82 -20 -66" fill="none" stroke="#FFFFFF" strokeWidth={6} strokeLinecap="round" opacity={lit * 0.8} />
      <path d="M 70 -4 Q 100 10 124 -2" fill="none" stroke={c.shrimpShade} strokeWidth={5} strokeLinecap="round" />
      {/* dorsal light-sensing patch */}
      <g transform="rotate(-8 10 -62)">
        <ellipse cx={10} cy={-62} rx={44 + 36 * flare} ry={16 + 22 * flare} fill="#F2FAFF" opacity={0.16 * flare} />
        <ellipse cx={10} cy={-62} rx={44 + 16 * flare} ry={16 + 10 * flare} fill="#F2FAFF" opacity={0.3 * flare} />
        <ellipse cx={10} cy={-62} rx={38} ry={13} fill={flare > 0.05 ? "#F7FBFF" : c.shrimpShade} />
      </g>
    </g>
  );
};

/** A dark vent chimney: ragged column with a flat rim light. */
export const Chimney: React.FC<{ x: number; y: number; scale?: number; height?: number }> = ({ x, y, scale = 1, height = 900 }) => {
  const c = useTokens();
  const d = `M -150 0 L -120 ${-height * 0.5} L -90 ${-height * 0.62} L -70 ${-height * 0.9} L -40 ${-height} L -10 ${-height * 0.94} L 20 ${-height * 0.98} L 50 ${-height * 0.82} L 70 ${-height * 0.6} L 110 ${-height * 0.4} L 150 0 Z`;
  return (
    <g transform={`translate(${x} ${y}) scale(${scale})`}>
      <Shaded d={d} base={c.rock} shade={c.rockShade} dx={-12} dy={0} />
      <path d={`M -120 ${-height * 0.5} L -90 ${-height * 0.62} L -70 ${-height * 0.9}`} fill="none" stroke={c.tide} strokeWidth={6} strokeLinecap="round" />
    </g>
  );
};

/* ------------------------------------------------------------------ small crustacean (loosejaw's dinner) */

export const Crustacean: React.FC<CreatureBase & { tone?: string; wiggle?: number }> = ({ x, y, scale = 1, flip, tone = "#C58A98", wiggle = 0 }) => (
  <g transform={place(x, y, scale, flip)}>
    {[-26, -8, 10, 28].map((lx, i) => (
      <path key={lx} d={`M ${lx} 16 q ${4 + Math.sin(wiggle + i) * 5} 18 ${-6 + Math.cos(wiggle + i) * 5} 34`} fill="none" stroke={tone} strokeWidth={5} strokeLinecap="round" />
    ))}
    <path d="M 46 -4 C 80 -30 110 -26 132 -50" fill="none" stroke={tone} strokeWidth={4} strokeLinecap="round" />
    <ellipse cx={0} cy={0} rx={52} ry={26} fill={tone} />
    <ellipse cx={-6} cy={-6} rx={40} ry={16} fill="#E0B1BC" opacity={0.6} />
    <circle cx={34} cy={-6} r={6} fill="#1A0A10" />
    <path d="M -50 0 L -78 -14 L -74 14 Z" fill={tone} />
  </g>
);

/* ------------------------------------------------------------------ eyes in the dark */

export type EyePairProps = {
  x: number;
  y: number;
  size?: number;
  color?: string;
  /** 0..1 how far the pair has opened. */
  open?: number;
  /** Rotate the pair. */
  tilt?: number;
};

/** A pair of glowing eyes: iris, slit pupil, and two hard-edged glow rings. */
export const EyePair: React.FC<EyePairProps> = ({ x, y, size = 40, color, open = 1, tilt = 0 }) => {
  const c = useTokens();
  const ink = color ?? c.bioLight;
  if (open <= 0.02) return null;
  const gap = size * 1.9;
  return (
    <g transform={`translate(${x} ${y}) rotate(${tilt})`}>
      {[-gap / 2, gap / 2].map((ex) => (
        <g key={ex}>
          <circle cx={ex} cy={0} r={size * 1.9 * open} fill={ink} opacity={0.12} />
          <circle cx={ex} cy={0} r={size * 1.35 * open} fill={ink} opacity={0.22} />
          <ellipse cx={ex} cy={0} rx={size * 0.62} ry={size * 0.62 * open} fill={ink} />
          <ellipse cx={ex} cy={0} rx={size * 0.16} ry={size * 0.5 * open} fill={c.abyss} />
        </g>
      ))}
    </g>
  );
};

/* ------------------------------------------------------------------ light-makers for the bioluminescence beat */

/** A jellyfish drawn as a glowing outline: a dome, a few tentacles and a rim of lights. True blue. */
export const Jelly: React.FC<{ x: number; y: number; scale?: number; pulse?: number; opacity?: number }> = ({ x, y, scale = 1, pulse = 0, opacity = 1 }) => {
  const c = useTokens();
  const k = 1 + 0.06 * pulse;
  return (
    <g transform={`translate(${x} ${y}) scale(${scale * k} ${scale / k})`} opacity={opacity}>
      <path d="M -120 0 C -120 -110 120 -110 120 0 C 80 18 40 -6 0 14 C -40 -6 -80 18 -120 0 Z" fill={c.bio} opacity={0.18} />
      <path d="M -120 0 C -120 -110 120 -110 120 0 C 80 18 40 -6 0 14 C -40 -6 -80 18 -120 0 Z" fill="none" stroke={c.bioLight} strokeWidth={7} strokeLinejoin="round" />
      <path d="M -70 -40 C -40 -70 40 -70 70 -40" fill="none" stroke={c.bioLight} strokeWidth={5} strokeLinecap="round" opacity={0.7} />
      {[-90, -45, 0, 45, 90].map((tx, i) => (
        <path key={tx} d={`M ${tx} 12 C ${tx + 20 * (i % 2 ? 1 : -1)} 70 ${tx - 20 * (i % 2 ? 1 : -1)} 120 ${tx + 10} 190`} fill="none" stroke={c.bio} strokeWidth={5} strokeLinecap="round" opacity={0.85} />
      ))}
      {[-100, -50, 0, 50, 100].map((px) => (
        <circle key={px} cx={px} cy={-6 + Math.abs(px) * 0.05} r={8} fill="#F2FAFF" />
      ))}
    </g>
  );
};

/** A squid as a dark silhouette with glowing eyes and a row of photophores; arms trail behind. */
export const Squid: React.FC<CreatureBase & { arms?: number }> = ({ x, y, scale = 1, flip, arms = 0 }) => {
  const c = useTokens();
  return (
    <g transform={place(x, y, scale, flip)}>
      <path d="M 120 0 C 90 -34 20 -44 -90 -30 L -130 -62 L -150 0 L -130 62 L -90 30 C 20 44 90 34 120 0 Z" fill="#0C1B45" stroke={c.bioLight} strokeWidth={6} strokeLinejoin="round" />
      {[0, 1, 2, 3, 4, 5].map((i) => (
        <path key={i} d={`M 120 ${-14 + i * 5.6} C 170 ${-30 + i * 12 + arms * 6 * Math.sin(i + 1)} 220 ${-20 + i * 8} 260 ${-34 + i * 14 + arms * 10}`} fill="none" stroke={c.bio} strokeWidth={6} strokeLinecap="round" />
      ))}
      {[-60, -30, 0, 30, 60].map((px) => (
        <circle key={px} cx={px} cy={8} r={5} fill="#F2FAFF" />
      ))}
      <circle cx={78} cy={-8} r={11} fill={c.bioLight} />
      <circle cx={78} cy={-8} r={5} fill={c.abyss} />
    </g>
  );
};
