import React from "react";
import { useCurrentFrame, useVideoConfig } from "remotion";
import { cast } from "../kit/cast";
import type { CastBeats, CastEnv } from "../kit/cast/types";
import { ReactionBubble, type ReactionBubbleProps } from "../kit/ReactionBubble";
import { easeInOut, prog } from "../kit/util";
import { useTokens, usePaletteName } from "../kit/PaletteContext";

/**
 * `through_their_eyes`: an animal's view of the beam, one shot per cast preset.
 * Window shape, creatures, movement and vision filter all come from the topic's
 * cast registry (kit/cast/<topic>/presets.ts); beats stay props, set from the
 * spoken words.
 */
export type ThroughTheirEyesProps = {
  sceneId: string;
  /** Which topic's cast to use (defaults to the active palette's topic). */
  topic?: string;
  /** Cast preset id, e.g. "sparks" or "loosejaw_strike". */
  preset: string;
  /** One big word or phrase (>= 64 px). Only used when it adds meaning. */
  text?: string;
  /** Scene-local seconds of the key beats (set from the spoken words). */
  startleAt?: number;
  flashAt?: number;
  blinkAt?: number;
  snapAt?: number;
  /** Mascot reaction cut-in (see kit/ReactionBubble). */
  reaction?: Omit<ReactionBubbleProps, "size"> & { size?: number };
};

export const ThroughTheirEyes: React.FC<ThroughTheirEyesProps> = ({
  sceneId,
  topic,
  preset,
  text,
  reaction,
  startleAt = 0.5,
  flashAt = 1.0,
  blinkAt = 1.3,
  snapAt = 2.0,
}) => {
  const frame = useCurrentFrame();
  const { fps, durationInFrames } = useVideoConfig();
  const paletteName = usePaletteName();
  const c = useTokens();

  const topicName = topic ?? paletteName;
  const def = cast[topicName]?.[preset];
  const beats: CastBeats = { startleAt, flashAt, blinkAt, snapAt };

  if (!def) {
    return null;
  }

  // every framed window opens like an eyelid on entry, so each cut into an animal's view reads as "an eye"
  const lid = prog(frame, 0, 7, easeInOut);
  // eye tremor: a small deterministic micro-shake so an animal's view is never a frozen picture
  const amp = def.tremor ?? 3.5;
  const t = frame / fps;
  const sh: [number, number] = [amp * (Math.sin(t * 47) + 0.6 * Math.sin(t * 29 + 1)), amp * (Math.sin(t * 41 + 2) + 0.6 * Math.sin(t * 23))];
  const bubble = reaction ? <ReactionBubble {...reaction} size={reaction.size ?? 250} /> : null;

  const env: CastEnv = {
    sceneId,
    frame,
    fps,
    durationInFrames,
    t,
    end: Math.max(1, durationInFrames - 1),
    u: frame / Math.max(1, durationInFrames - 1),
    lid,
    sh,
    c,
    beats,
    text,
    bubble,
  };

  return def.render(env);
};
