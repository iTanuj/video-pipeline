import React from "react";
import { useCurrentFrame } from "remotion";
import { Shaded } from "./Shaded";
import { useTokens } from "./PaletteContext";
import { tokens } from "./tokens";
import type { PaletteColors } from "./palettes/deep-sea";

export type DiverMood = "calm" | "worried" | "shocked" | "sheepish" | "smug" | "squint" | "offended";

/** Outfit: recolour the suit/gear, drop the helmet, or swap the chest accessory so the mascot can play any topic. */
export type MascotOutfit = {
  /** Suit body. Defaults to the palette's diver suit. */
  suit?: string;
  /** Suit shade; defaults to the palette shade (or an auto-darkened `suit`). */
  suitShade?: string;
  /** Gear (tank, boots, cuffs, collar). Defaults to the palette's gear. */
  gear?: string;
  gearShade?: string;
  /** Helmet dome. `null` = bareheaded (hood). Defaults to the palette's helmet. */
  helmet?: string | null;
  helmetShade?: string;
  /** One chest accessory. Default "badge" (the pilot's flashlight badge). */
  accessory?: "badge" | "compass" | "radio" | "none";
};

/** Handheld object in the raised hand instead of the flashlight. */
export type MascotProp =
  | { kind: "flashlight" }
  | { kind: "none" }
  | { kind: "sign"; lines?: string[]; w?: number; h?: number; paper?: string; ink?: string; shade?: string }
  | { kind: "object"; render: (c: PaletteColors) => React.ReactNode };

export type MascotProps = {
  x: number;
  y: number;
  scale?: number;
  mood?: DiverMood;
  /** Pupil look direction, each -1..1. */
  look?: [number, number];
  /** 0 open .. 1 closed. */
  blink?: number;
  /** Right arm raised holding `prop` (lens position is `mascotLens`). */
  holdLight?: boolean;
  /** False: the lamp is off (dark lens). */
  lamp?: boolean;
  outfit?: MascotOutfit;
  prop?: MascotProp;
};

/** Where the flashlight lens sits when `holdLight` is set (scene coordinates). */
export const mascotLens = (x: number, y: number, scale = 1): [number, number] => [x + 128 * scale, y - 262 * scale];

/** Legacy name kept for pilot timelines and templates. */
export const diverLens = mascotLens;

const BROWS: Record<DiverMood, { l: string; r: string }> = {
  calm: { l: "M -40 -184 Q -24 -192 -8 -184", r: "M 8 -184 Q 24 -192 40 -184" },
  worried: { l: "M -42 -172 Q -24 -176 -8 -190", r: "M 8 -190 Q 24 -176 42 -172" },
  shocked: { l: "M -42 -198 Q -24 -208 -8 -198", r: "M 8 -198 Q 24 -208 42 -198" },
  sheepish: { l: "M -42 -170 Q -24 -176 -8 -188", r: "M 8 -188 Q 24 -176 42 -170" },
  smug: { l: "M -42 -176 Q -24 -184 -8 -182", r: "M 8 -190 Q 24 -194 42 -186" },
  squint: { l: "M -42 -170 Q -24 -176 -8 -168", r: "M 8 -168 Q 24 -176 42 -170" },
  offended: { l: "M -42 -192 Q -24 -184 -8 -172", r: "M 8 -172 Q 24 -184 42 -192" },
};

const MOUTH: Record<DiverMood, string> = {
  calm: "M -12 -118 Q 0 -112 12 -118",
  worried: "M -14 -114 Q 0 -124 14 -114",
  shocked: "M -9 -126 a 9 11 0 1 0 18 0 a 9 11 0 1 0 -18 0",
  sheepish: "M -14 -116 Q 0 -112 14 -120",
  smug: "M -14 -118 Q 4 -108 18 -124",
  squint: "M -12 -118 Q 0 -122 12 -118",
  offended: "M -14 -116 L 14 -116",
};

const darken = (hex: string, f: number): string => {
  const n = hex.replace("#", "");
  const v = n.length === 3 ? n.split("").map((ch) => ch + ch).join("") : n;
  const num = parseInt(v, 16);
  const r = Math.round(((num >> 16) & 255) * f);
  const g = Math.round(((num >> 8) & 255) * f);
  const b = Math.round((num & 255) * f);
  return `#${((r << 16) | (g << 8) | b).toString(16).padStart(6, "0")}`;
};

/**
 * The recurring character: a small suited mascot seen from the front, outfit and
 * handheld prop pluggable per topic. Emotion lives in the face only (brows, eye
 * size, pupils, mouth), so one silhouette can carry the whole arc.
 */
export const Mascot: React.FC<MascotProps> = ({
  x,
  y,
  scale = 1,
  mood = "calm",
  look = [0, 0],
  blink: blinkProp,
  holdLight = true,
  lamp = true,
  outfit,
  prop,
}) => {
  const c = useTokens();
  const o = outfit ?? {};
  const suit = o.suit ?? c.suit;
  const suitShade = o.suitShade ?? (o.suit && o.suit !== c.suit ? darken(o.suit, 0.68) : c.suitShade);
  const gear = o.gear ?? c.gear;
  const gearShade = o.gearShade ?? (o.gear && o.gear !== c.gear ? darken(o.gear, 0.7) : c.gearShade);
  const bareheaded = o.helmet === null;
  const helmet = bareheaded ? suitShade : o.helmet ?? c.helmet;
  const helmetShade = o.helmetShade ?? (o.helmet && o.helmet !== c.helmet ? darken(o.helmet, 0.78) : c.helmetShade);
  const accessory = o.accessory ?? "badge";
  const kind = prop?.kind ?? "flashlight";

  const frame = useCurrentFrame();
  // idle life: slow breathing bob and a periodic blink unless the scene drives blink itself
  const breath = Math.sin(frame * 0.09) * 3 * scale;
  const phase = Math.abs(Math.round(x)) % 40;
  const blink = blinkProp ?? Math.max(0, 1 - Math.abs(((frame + phase * 2) % 96) - 3) / 3) * 0.95;
  const eyeR = mood === "shocked" ? 17 : 13;
  const lidK = mood === "squint" ? 0.4 : mood === "offended" ? 0.7 : 1;
  const ey = -152;
  const brows = BROWS[mood];
  return (
    <g transform={`translate(${x} ${y + breath}) scale(${scale})`}>
      {/* tank */}
      <rect x={-78} y={-104} width={156} height={150} rx={40} fill={gearShade} />
      {/* legs and boots */}
      <rect x={-56} y={30} width={46} height={118} rx={22} fill={suitShade} />
      <rect x={10} y={30} width={46} height={118} rx={22} fill={suitShade} />
      <rect x={-64} y={134} width={62} height={34} rx={16} fill={gear} />
      <rect x={2} y={134} width={62} height={34} rx={16} fill={gear} />
      {/* left arm hanging */}
      <path d="M -58 -66 Q -112 -10 -98 54" fill="none" stroke={suitShade} strokeWidth={42} strokeLinecap="round" />
      <circle cx={-98} cy={58} r={24} fill={gear} />
      {/* torso */}
      <Shaded d="M -66 -70 Q -66 -104 -30 -104 L 30 -104 Q 66 -104 66 -70 L 66 40 Q 66 74 30 74 L -30 74 Q -66 74 -66 40 Z" base={suit} shade={suitShade} dx={-8} dy={-8} />
      <rect x={-34} y={-62} width={68} height={50} rx={12} fill={gear} />
      {/* chest accessory */}
      {accessory === "badge" ? (
        <g>
          <circle cx={-14} cy={-37} r={8} fill={c.sun} />
          <rect x={4} y={-44} width={20} height={6} rx={3} fill={gearShade} />
          <rect x={4} y={-32} width={14} height={6} rx={3} fill={gearShade} />
        </g>
      ) : null}
      {accessory === "compass" ? (
        <g>
          <circle cx={-14} cy={-37} r={13} fill={gearShade} />
          <circle cx={-14} cy={-37} r={9} fill={c.beamCore} />
          <path d="M -14 -43 L -10 -37 L -14 -31 L -18 -37 Z" fill={c.sun} transform={`rotate(30 -14 -37)`} />
        </g>
      ) : null}
      {accessory === "radio" ? (
        <g>
          <rect x={-32} y={-48} width={34} height={24} rx={6} fill={gearShade} />
          <line x1={-26} y1={-48} x2={-30} y2={-66} stroke={suitShade} strokeWidth={4} strokeLinecap="round" />
          <circle cx={-30} cy={-68} r={4} fill={c.sun} />
        </g>
      ) : null}
      {/* right arm raised with the prop */}
      {holdLight && kind !== "none" ? (
        <g>
          <path d="M 58 -66 Q 118 -80 128 -150" fill="none" stroke={suitShade} strokeWidth={42} strokeLinecap="round" />
          {kind === "flashlight" ? (
            <g>
              <rect x={104} y={-222} width={48} height={110} rx={14} fill={gear} />
              <rect x={98} y={-248} width={60} height={34} rx={10} fill={gearShade} />
              <circle cx={128} cy={-155} r={25} fill={gear} />
              <path d="M 108 -150 Q 128 -138 148 -150" fill="none" stroke={suitShade} strokeWidth={6} strokeLinecap="round" />
              <ellipse cx={128} cy={-250} rx={26} ry={9} fill={lamp ? c.beamCore : "#1B2744"} />
            </g>
          ) : null}
          {prop?.kind === "sign" ? (
            <g>
              <circle cx={128} cy={-155} r={25} fill={gear} />
              <rect x={124} y={-300} width={8} height={150} fill={gearShade} />
              <rect x={128 - (prop.w ?? 170) / 2 + 8} y={-300 - (prop.h ?? 120) + 10} width={prop.w ?? 170} height={prop.h ?? 120} rx={12} fill={prop.shade ?? c.cardShade} />
              <rect x={128 - (prop.w ?? 170) / 2} y={-300 - (prop.h ?? 120)} width={prop.w ?? 170} height={prop.h ?? 120} rx={12} fill={prop.paper ?? c.cardPaper} />
              {(prop.lines ?? []).map((line, i) => (
                <text
                  key={i}
                  x={128}
                  y={-300 - (prop.h ?? 120) / 2 + 12 + i * ((prop.lines?.length ?? 1) > 1 ? 30 : 0)}
                  textAnchor="middle"
                  fontFamily={tokens.font.labelFamily}
                  fontWeight={tokens.font.weightLabel}
                  fontSize={30}
                  fill={prop.ink ?? c.cardInk}
                >
                  {line}
                </text>
              ))}
            </g>
          ) : null}
          {prop?.kind === "object" ? (
            <g>
              <circle cx={128} cy={-155} r={25} fill={gear} />
              <g transform="translate(128 -230)">{prop.render(c)}</g>
            </g>
          ) : null}
        </g>
      ) : (
        <g>
          <path d="M 58 -66 Q 112 -10 98 54" fill="none" stroke={suitShade} strokeWidth={42} strokeLinecap="round" />
          <circle cx={98} cy={58} r={24} fill={gear} />
        </g>
      )}
      {/* collar and helmet */}
      <ellipse cx={0} cy={-84} rx={70} ry={22} fill={gear} />
      {bareheaded ? (
        <circle cx={0} cy={-150} r={82} fill={helmet} />
      ) : (
        <g>
          <Shaded d="M -90 -150 a 90 90 0 1 0 180 0 a 90 90 0 1 0 -180 0 Z" base={helmet} shade={helmetShade} dx={-9} dy={-9} />
          <rect x={-14} y={-246} width={28} height={22} rx={8} fill={gear} />
          <ellipse cx={0} cy={-150} rx={66} ry={56} fill={c.visor} />
          <path d="M -46 -186 Q -28 -200 -4 -198" fill="none" stroke={c.visorGlint} strokeWidth={6} strokeLinecap="round" opacity={0.55} />
        </g>
      )}
      <g>
        {[-24, 24].map((ex) => (
          <g key={ex}>
            <ellipse cx={ex} cy={ey} rx={eyeR} ry={Math.max(1.5, eyeR * lidK * (1 - blink))} fill="#F4FAFF" />
            <circle cx={ex + look[0] * 6} cy={ey + look[1] * 5} r={mood === "shocked" ? 4.5 : 6.5} fill={bareheaded ? "#1A1530" : c.visor} opacity={blink > 0.8 ? 0 : 1} />
          </g>
        ))}
        <path d={brows.l} fill="none" stroke="#F4FAFF" strokeWidth={5} strokeLinecap="round" />
        <path d={brows.r} fill="none" stroke="#F4FAFF" strokeWidth={5} strokeLinecap="round" />
        <path d={MOUTH[mood]} fill={mood === "shocked" ? "#F4FAFF" : "none"} stroke="#F4FAFF" strokeWidth={5} strokeLinecap="round" />
      </g>
    </g>
  );
};

/** Legacy props: the pilot diver had no outfit or prop. */
export type DiverProps = Omit<MascotProps, "outfit" | "prop">;

/** The pilot diver: the deep-sea palette's suit and the flashlight, unchanged. */
export const Diver: React.FC<DiverProps> = (props) => <Mascot {...props} />;
