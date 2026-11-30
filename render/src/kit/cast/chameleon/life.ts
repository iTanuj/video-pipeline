// Idle life for every chameleon in the film. One pure function of the frame, so any
// two rigs agree about a pose: a copy that must be the same instant (his reflection,
// the diagram's other) simply shares the clock, and only the receding wall copies take
// a phase offset — which the brief asks for by name ("receding copies breathing on
// staggered phases so no two copies move together").
//
// MOTION_LANGUAGE §4 wants a creature that always breathes. The brief's text
// numbers (3 px breath, 5° tail) measured as a still image on a phone, so the
// amplitudes here are staged to the frame instead: a breath that moves the
// silhouette a few px per frame, at a calm 1-2 s rhythm, never a shake (M2).

/** One number to trim every idle amplitude, so the choreography stays in one place. */
export const LIFE_GAIN = 2.2;

export type IdleLife = {
  /** Whole-rig shunt, px. */
  bobX: number;
  bobY: number;
  /** Uniform puff about the chest line (breathing body scale). */
  puff: number;
  /** Whole-rig lean, degrees. */
  lean: number;
  /** Leaf-sway: the body rocks about its planted feet, degrees (a real chameleon's tell). */
  rock: number;
  /** Head carriage relative to the body, px (baked into the head paths). */
  headDx: number;
  headDy: number;
  /** Crest height multiplier. */
  crest: number;
  /** Tail: added degrees of spiral rotation, and added curl (0..1). */
  sway: number;
  curl: number;
  /** Turret eye: gaze degrees and lid 0..1. */
  eyeAz: number;
  eyeLid: number;
  /** Skin life: extra blend toward the flare step, same hue (0.1 = a visible shimmer). */
  shimmer: number;
  /** Per-foot lift in px, rear to front. */
  feet: [number, number, number, number];
};

const REST: IdleLife = {
  bobX: 0,
  bobY: 0,
  puff: 1,
  lean: 0,
  rock: 0,
  headDx: 0,
  headDy: 0,
  crest: 1,
  sway: 0,
  curl: 0,
  eyeAz: 0,
  eyeLid: 0,
  shimmer: 0,
  feet: [0, 0, 0, 0],
};

/** A blink every ~2.6 s: a 5-frame lid close on this rig's own clock. */
const blink = (f: number): number => {
  const period = 78;
  const p = ((f % period) + period) % period;
  return p < 5 ? Math.sin(((p + 0.5) / 5) * Math.PI) : 0;
};

/**
 * The idle pose at `frame`. `phase` shifts this instance's clock: 0 for the animal
 * himself, a distinct value per copy so no two breathe on the same beat. `gain`
 * scales every amplitude: a subject that is small in frame needs proportionally
 * bigger secondary motion to read at phone size (and to keep the frame alive).
 */
export const idleLife = (frame: number, phase = 0, gain = 1): IdleLife => {
  if (!Number.isFinite(frame)) return REST;
  // translations scale with the caller's `gain` (a subject small in frame needs a
  // longer stroke to read); rotations and the breath keep the house gain, because a
  // rock or a tail swing big enough for the metric would topple him
  const g = LIFE_GAIN * gain;
  const a = LIFE_GAIN;
  const f = frame + phase * 41;
  const s = Math.sin;

  // Three incommensurate rates per channel: no channel ever repeats on the beat of
  // another, and the per-frame change never falls to a still frame.
  const breath = s(f * 0.15);
  const ripple = s(f * 0.31 + 1.7);

  return {
    bobX: g * (6.5 * s(f * 0.21 + 0.6) + 3 * s(f * 0.44 + 0.2)),
    bobY: g * (13 * breath + 5.5 * ripple),
    puff: 1 + a * (0.016 * breath + 0.007 * s(f * 0.27 + 0.8)),
    lean: a * 1.5 * s(f * 0.13 + 2.0),
    // the leaf sway: a chameleon rocks over its planted feet to read as a leaf in wind
    rock: a * (1.9 * s(f * 0.17 + 0.3) + 0.8 * s(f * 0.33 + 2.6)),
    headDx: g * (7 * s(f * 0.19 + 2.4) + 3 * s(f * 0.41 + 1.1)),
    headDy: g * (7 * s(f * 0.16 + 0.2) + 3 * s(f * 0.35 + 1.8)),
    crest: 1 + a * (0.2 * s(f * 0.26) + 0.07 * s(f * 0.47 + 1.5)),
    sway: a * (10 * s(f * 0.16 + 0.9) + 4 * s(f * 0.34 + 1.0)),
    curl: a * (0.09 * s(f * 0.11 + 1.3) + 0.04 * s(f * 0.29 + 0.5)),
    eyeAz: a * (15 * s(f * 0.17 + 0.4) + 8 * s(f * 0.39 + 2.2)),
    eyeLid: blink(f),
    shimmer: a * (0.1 * s(f * 0.24 + 0.3) + 0.04 * s(f * 0.51)),
    feet: [0, 1, 2, 3].map((i) => g * 6 * Math.max(0, s(f * 0.19 + i * 1.9))) as IdleLife["feet"],
  };
};
