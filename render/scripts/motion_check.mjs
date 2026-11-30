// Is a scene alive? Render the frame just after its start and just before its
// end; if the two are near-identical nothing visibly changed across the shot.
// usage: node scripts/motion_check.mjs <timeline.json> <outDir> [sceneId ...]
import { bundle } from "@remotion/bundler";
import { renderStill, selectComposition } from "@remotion/renderer";
import { spawnSync } from "node:child_process";
import { existsSync, mkdirSync, readFileSync } from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const FFMPEG = existsSync("/opt/homebrew/bin/ffmpeg") ? "/opt/homebrew/bin/ffmpeg" : "ffmpeg";
const STILL_THRESHOLD = 0.998;
const EDGE = 0.2; // seconds in from each end

const argv = process.argv.slice(2);
const [timelinePath, outDir, ...only] = argv;
if (!timelinePath || !outDir) {
  console.error("usage: node scripts/motion_check.mjs <timeline.json> <outDir> [sceneId ...]");
  process.exit(2);
}
const here = path.dirname(fileURLToPath(import.meta.url));
const timeline = JSON.parse(readFileSync(timelinePath, "utf8"));
const fps = timeline.fps ?? 30;

function ssimScore(a, b) {
  const res = spawnSync(FFMPEG, ["-hide_banner", "-i", a, "-i", b, "-lavfi", "ssim", "-f", "null", "-"], { encoding: "utf8" });
  const m = res.stderr.match(/All:([0-9.]+)/);
  if (!m) throw new Error(`no ssim score for ${a} vs ${b}`);
  return Number(m[1]);
}

mkdirSync(outDir, { recursive: true });
const serveUrl = await bundle({ entryPoint: path.join(here, "../src/index.ts") });
const composition = await selectComposition({ serveUrl, id: "Short", inputProps: { timeline } });
const last = composition.durationInFrames - 1;

const rows = [];
let failed = 0;
for (const scene of timeline.scenes) {
  if (only.length && !only.includes(scene.id)) continue;
  const fa = Math.min(last, Math.max(0, Math.round((scene.start + EDGE) * fps)));
  const fb = Math.min(last, Math.max(0, Math.round((scene.end - EDGE) * fps)));
  const a = path.join(outDir, `${scene.id}_start.png`);
  const b = path.join(outDir, `${scene.id}_end.png`);
  await renderStill({ composition, serveUrl, output: a, frame: fa, inputProps: { timeline } });
  await renderStill({ composition, serveUrl, output: b, frame: fb, inputProps: { timeline } });
  const score = ssimScore(a, b);
  const still = score >= STILL_THRESHOLD;
  if (still) failed++;
  rows.push([scene.id, fa, fb, score, still]);
}

console.log("scene  frameA  frameB  ssim      verdict");
for (const [id, fa, fb, score, still] of rows) {
  console.log(`${String(id).padEnd(6)} ${String(fa).padStart(6)}  ${String(fb).padStart(6)}  ${score.toFixed(6)}  ${still ? "STATIC" : "moves"}`);
}
console.log(failed === 0 ? `MOTION OK — ${rows.length} scenes differ across the shot` : `MOTION FAILED — ${failed}/${rows.length} scenes are still (ssim >= ${STILL_THRESHOLD})`);
process.exit(failed === 0 ? 0 : 1);
