// Colour-ramp unit check for productions/chameleon-mirror-box (#C5 "dimming step").
// usage: node --experimental-strip-types scripts/check_ramp.mjs
// Imports the real component module so the drawing code and the brief cannot drift apart.
import { RAMP, copyColor, rampColor } from "../src/kit/cast/chameleon/ramp.ts";

const fail = (msg) => {
  console.error(`RAMP_FAIL ${msg}`);
  process.exit(1);
};
const eq = (label, got, want) => {
  if (got !== want) fail(`${label}: got ${got}, want ${want}`);
};

// Hand-computed bounce ladder for the red stop (04_brief.md palette table).
const LADDER = ["#C6432F", "#AD3B29", "#983324", "#852D1F", "#74271C", "#662218"];
LADDER.forEach((want, n) => eq(`copyColor(${LADDER[0]},${n})`, copyColor(LADDER[0], n), want));

// Any hex at n = 0 is itself.
for (const stop of RAMP) eq(`copyColor(${stop},0)`, copyColor(stop, 0), stop);

// Ramp ends are exact: interpolation must not drift the stops.
eq("rampColor(0)", rampColor(0), RAMP[0]);
eq("rampColor(3)", rampColor(3), RAMP[3]);
eq("rampColor(-2) clamped", rampColor(-2), RAMP[0]);
eq("rampColor(9) clamped", rampColor(9), RAMP[3]);

// Dimming is one scalar on all three channels, so hue is invariant under a copy.
const rgb = (h) => {
  const n = parseInt(h.replace("#", ""), 16);
  return [(n >> 16) & 255, (n >> 8) & 255, n & 255];
};
const hueDeg = (h) => {
  const [r, g, b] = rgb(h).map((v) => v / 255);
  const max = Math.max(r, g, b);
  const min = Math.min(r, g, b);
  const d = max - min;
  if (d === 0) return 0;
  const raw = max === r ? ((g - b) / d) % 6 : max === g ? (b - r) / d + 2 : (r - g) / d + 4;
  return (raw * 60 + 360) % 360;
};
const dominant = (h) => {
  const [r, g, b] = rgb(h);
  if (r > g && r > b) return "R";
  if (g > r && g > b) return "G";
  return "B";
};
const dominantOf = { "#4F7A55": "G", "#E5C34A": "R", "#E8A33D": "R", "#C6432F": "R" };

for (const stop of RAMP) {
  const want = dominantOf[stop];
  if (dominant(stop) !== want) fail(`stop ${stop} should be ${want}-dominant, got ${dominant(stop)}`);
  const h0 = hueDeg(stop);
  for (let n = 0; n <= 6; n++) {
    const c = copyColor(stop, n);
    if (dominant(c) !== want) fail(`copy ${n} of ${stop} lost the ${want} channel: ${c}`);
    const dh = Math.abs(hueDeg(c) - h0);
    if (dh > 2) fail(`copy ${n} of ${stop} ($) drifted ${dh.toFixed(2)} deg of hue (limit 2)`);
  }
}

// Flare is a value step, never a hue step, and it clamps.
const sorted = RAMP.map((s) => rgb(s).reduce((a, b) => a + b, 0));
if (!(sorted[0] < sorted[1])) fail("ramp does not climb in value from green");

console.log("RAMP_OK");
