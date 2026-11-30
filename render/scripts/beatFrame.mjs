// Where in a scene to take its animatic still.
// A scene's key beat can land AFTER the midpoint (S14's step at 1.34 s of 2.61 s,
// S16's gauge rise), so a mid-scene still showed the moment BEFORE the beat and the
// image reviewer reported a false contradiction (OPEN_ISSUES #39).
//
// Rule: start + clamp(max(mid, lastBeat + BEAT_MARGIN), 0, dur - TAIL).
// The beats are the numeric props the storyboard scene anchors: its `anchors` keys are
// dotted prop paths ("riseAt", "hueSteps.1.at") that point into the timeline scene props.

export const BEAT_MARGIN = 0.3; // seconds of action after the last beat to show its result
export const TAIL = 0.1; // keep the frame this far from the scene end (no cut frame)

// An "off" anchor is the beat where the picture deliberately goes dark (S22's
// `offAt` fades the box to black). It is a beat, but it is the WORST frame to
// show: the still came out 100% black (OPEN_ISSUES #42). Anchors named for the
// ending are therefore never used to place the still.
export const OFF_ANCHOR_LEAF = /^(off|end|black|blackout|fade)(at|start|time|out|to)?$/i;

/** Is this anchor path the end/off beat rather than the action beat? */
export function isOffAnchor(dotted) {
  const parts = String(dotted).split(".");
  const leaf = parts[parts.length - 1] ?? "";
  return OFF_ANCHOR_LEAF.test(leaf);
}

/** Read a dotted path out of a props object; returns undefined when any step is missing. */
export function propAt(props, dotted) {
  let cur = props;
  for (const key of String(dotted).split(".")) {
    if (cur === null || typeof cur !== "object") return undefined;
    cur = cur[key];
  }
  return cur;
}

/** Dotted beat paths a storyboard scene declares (object keys or a plain string list). */
export function anchorPaths(storyboardScene) {
  const anchors = storyboardScene?.anchors;
  if (!anchors) return [];
  let paths = [];
  if (Array.isArray(anchors)) paths = anchors.filter((p) => typeof p === "string");
  else if (typeof anchors === "object") paths = Object.keys(anchors);
  return paths.filter((p) => !isOffAnchor(p));
}

/** Largest anchored numeric beat in the timeline props, in scene-local seconds (null if none). */
export function lastBeat(props, storyboardScene) {
  let last = null;
  for (const dotted of anchorPaths(storyboardScene)) {
    const value = propAt(props ?? {}, dotted);
    if (typeof value !== "number" || !Number.isFinite(value)) continue;
    if (last === null || value > last) last = value;
  }
  return last;
}

/** Scene-local seconds for the still, plus the midpoint and beat it came from. */
export function stillTime(scene, storyboardScene) {
  const dur = scene.end - scene.start;
  const mid = dur / 2;
  const beat = lastBeat(scene.props, storyboardScene);
  const wanted = beat === null ? mid : Math.max(mid, beat + BEAT_MARGIN);
  return { at: Math.min(Math.max(wanted, 0), dur - TAIL), mid, lastBeat: beat };
}

/** Absolute frame for the still, capped like before at the composition's last frame. */
export function stillFrame(scene, storyboardScene, fps = 30, totalFrames = Infinity) {
  const { at, mid, lastBeat: beat } = stillTime(scene, storyboardScene);
  const frame = Math.round((scene.start + at) * fps);
  return { frame: Math.min(Math.round(totalFrames - 1), frame), at, mid, lastBeat: beat };
}
