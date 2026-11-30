// Frame choice for animatic stills (OPEN_ISSUES #39).
// run: node render/scripts/test_beat_frames.mjs
import assert from "node:assert/strict";
import { lastBeat, stillFrame, stillTime } from "./beatFrame.mjs";

const near = (a, b, msg) => assert.ok(Math.abs(a - b) < 1e-9, `${msg}: ${a} != ${b}`);

// no anchors -> midpoint, unchanged
{
  const scene = { id: "S01", start: 0, end: 2, props: { igniteAt: 0.35 } };
  assert.equal(lastBeat(scene.props, null), null);
  near(stillTime(scene, { props: {} }).at, 1, "no anchors -> mid");
}

// S14 of chameleon-mirror-box: dur 2.61, step at 1.34 s (mid 1.305 would land before it)
{
  const scene = { id: "S14", start: 30.53, end: 33.14, props: { kind: "contest", stepAt: 1.34, crossAt: null } };
  assert.equal(lastBeat(scene.props, { anchors: { stepAt: { line: "L16", word: "close" } } }), 1.34);
  near(stillTime(scene, { anchors: { stepAt: {} } }).at, 1.64, "beat + 0.3 after mid");
}

// largest anchored beat wins; dotted list paths and non-numeric values are handled
{
  const props = { hueSteps: [{ at: 0.4 }, { at: 1.1 }], crossAt: null, label: "red" };
  const anchors = { "hueSteps.0.at": {}, "hueSteps.1.at": {}, crossAt: {}, label: {} };
  near(lastBeat(props, { anchors }), 1.1, "largest anchored number");
}

// a beat near the end is clamped to dur - 0.1
{
  const scene = { id: "S99", start: 10, end: 12, props: { riseAt: 1.95 } };
  const t = stillTime(scene, { anchors: { riseAt: {} } });
  near(t.at, 1.9, "end clamp");
  assert.equal(stillFrame(scene, { anchors: { riseAt: {} } }, 30, Infinity).frame, Math.round(11.9 * 30));
}

// frame is scene-start + t, and never past the last frame of the composition
{
  const scene = { id: "S02", start: 4, end: 6, props: {} };
  assert.equal(stillFrame(scene, null, 30, 300).frame, 150);
  assert.equal(stillFrame(scene, null, 30, 100).frame, 99);
}

// an off/end anchor is the dark beat, never the still: S22's offAt (OPEN_ISSUES #42)
{
  const scene = { id: "S22", start: 49.48, end: 51.08, props: { overlayAt: 0.1, offAt: 1.2 } };
  const board = { anchors: { overlayAt: {}, offAt: {} } };
  assert.equal(lastBeat(scene.props, board), 0.1, "offAt must not be the beat");
  near(stillTime(scene, board).at, 0.8, "still after the overlay, before black");
  // nothing but an off anchor -> midpoint, not the black frame
  const onlyOff = { anchors: { offAt: {} } };
  assert.equal(lastBeat(scene.props, onlyOff), null);
  near(stillTime(scene, onlyOff).at, 0.8, "off-only scene falls back to mid");
}

console.log("beat frames OK");
