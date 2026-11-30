// Visual regression for the render kit.
// usage: node scripts/regress.mjs [ref|check|both]
//   ref   — render reference stills (mid frame per scene) into out/ref/
//   check — re-render into out/new/ and compare vs ref per scene (ffmpeg ssim, threshold 0.995)
//   both  — ref first, then check (rewrites the baseline: only after a deliberate, reviewed look change)
// default: check
import { bundle } from "@remotion/bundler";
import { renderStill, selectComposition } from "@remotion/renderer";
import { spawnSync } from "node:child_process";
import { existsSync, mkdirSync, readFileSync, rmSync } from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const FFMPEG = existsSync("/opt/homebrew/bin/ffmpeg") ? "/opt/homebrew/bin/ffmpeg" : "ffmpeg";
const MODE = process.argv[2] ?? "check"; // never default to regenerating the baseline
const THRESHOLD = 0.995;

const here = path.dirname(fileURLToPath(import.meta.url));
const outDir = path.join(here, "..", "out");
const refDir = path.join(outDir, "ref");
const newDir = path.join(outDir, "new");
const timelinePath = path.join(here, "..", "..", "productions", "flashlight-ocean", "07_timeline.json");
const timeline = JSON.parse(readFileSync(timelinePath, "utf8"));

const midFrame = (scene, totalFrames) =>
  Math.min(totalFrames - 1, Math.round((scene.start + (scene.end - scene.start) / 2) * 30));

async function renderSet(dir) {
  rmSync(dir, { recursive: true, force: true });
  mkdirSync(dir, { recursive: true });
  const serveUrl = await bundle({ entryPoint: path.join(here, "..", "src", "index.ts") });
  const composition = await selectComposition({ serveUrl, id: "Short", inputProps: { timeline } });
  console.log("durationInFrames:", composition.durationInFrames);
  for (const scene of timeline.scenes) {
    const frame = midFrame(scene, composition.durationInFrames);
    const file = path.join(dir, `${scene.id}.png`);
    await renderStill({ composition, serveUrl, output: file, frame, inputProps: { timeline } });
    console.log(`render  ${scene.id}  frame ${frame}`);
  }
}

function ssimScore(a, b) {
  // ffmpeg prints "SSIM Y:.. U:.. V:.. All:0.xxxxxx (..)" on stderr
  const res = spawnSync(
    FFMPEG,
    ["-hide_banner", "-i", a, "-i", b, "-lavfi", "ssim", "-f", "null", "-"],
    { encoding: "utf8" }
  );
  const m = res.stderr.match(/All:([0-9.]+)/);
  if (!m) throw new Error(`no ssim score for ${a} vs ${b}\n${res}`);
  return Number(m[1]);
}

async function check() {
  const scenes = timeline.scenes;
  const missing = scenes.filter((s) => !existsSync(path.join(refDir, `${s.id}.png`)));
  if (missing.length) {
    console.error(`missing refs for: ${missing.map((s) => s.id).join(", ")}`);
    process.exit(2);
  }
  let failed = 0;
  console.log(`scene  ssim  ${THRESHOLD === undefined ? "" : `threshold ${THRESHOLD}`}`);
  for (const scene of scenes) {
    const ref = path.join(refDir, `${scene.id}.png`);
    const now = path.join(newDir, `${scene.id}.png`);
    if (!existsSync(now)) {
      console.log(`FAIL  ${scene.id}  (missing render)`);
      failed++;
      continue;
    }
    const score = ssimScore(now, ref);
    const ok = score >= THRESHOLD;
    if (!ok) failed++;
    console.log(`${ok ? "ok  " : "FAIL"}  ${scene.id}  ssim ${score.toFixed(6)}`);
  }
  console.log(failed === 0 ? `REGRESSION OK — all ${scenes.length} scenes >= ${THRESHOLD}` : `REGRESSION FAILED — ${failed}/${scenes.length} scenes below ${THRESHOLD}`);
  process.exit(failed === 0 ? 0 : 1);
}

if (MODE === "ref" || MODE === "both") await renderSet(refDir);
if (MODE === "check" || MODE === "both") await renderSet(newDir);
if (MODE === "check" || MODE === "both") await check();
