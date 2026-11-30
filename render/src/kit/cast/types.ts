import type React from "react";
import type { PaletteColors } from "../palettes/deep-sea";

/** Scene-local beat times in seconds, set from the spoken words. */
export type CastBeats = {
  startleAt: number;
  flashAt: number;
  blinkAt: number;
  snapAt: number;
};

/** Everything a cast preset needs to draw its scene. Frame math is identical to what a template sees. */
export type CastEnv = {
  sceneId: string;
  frame: number;
  fps: number;
  durationInFrames: number;
  /** scene-local seconds */
  t: number;
  /** last frame of the composition (kept from the pilot's camera-move math) */
  end: number;
  /** frame / end progress used for slow camera pushes */
  u: number;
  /** eyelid open 0..1: framed windows slit open on entry so each cut reads as "an eye" */
  lid: number;
  /** eye tremor shake offsets [x, y] */
  sh: [number, number];
  /** the topic palette in effect */
  c: PaletteColors;
  beats: CastBeats;
  /** one big word or phrase, if the scene wants it */
  text?: string;
  /** mascot reaction cut-in, already built (see kit/ReactionBubble) */
  bubble: React.ReactNode;
};

/** A cast preset draws the whole shot: Stage + Window + Vision + creatures. */
export type CastPreset = React.FC<CastEnv>;

/** Registry entry: the scene plus per-scene tuning. `tremor` is eye-shake amplitude (px). */
export type CastPresetDef = {
  render: CastPreset;
  tremor?: number;
};

export type CastTopicPresets = Record<string, CastPresetDef>;
