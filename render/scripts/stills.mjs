// Render one representative still per scene of a timeline JSON, bundling once.
// The frame follows the scene's last anchored beat (see beatFrame.mjs), not the midpoint.
// usage: node scripts/stills.mjs <timeline.json> <storyboard.json> <outDir> [--dry-run] [sceneId ...]
import { bundle } from "@remotion/bundler";
import { renderStill, selectComposition } from "@remotion/renderer";
import { mkdirSync, readFileSync } from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { stillFrame } from "./beatFrame.mjs";

const argv = process.argv.slice(2);
const dryRun = argv.includes("--dry-run");
const [timelinePath, storyboardPath, outDir, ...only] = argv.filter((a) => !a.startsWith("--"));
const here = path.dirname(fileURLToPath(import.meta.url));
const timeline = JSON.parse(readFileSync(timelinePath, "utf8"));
const storyboard = JSON.parse(readFileSync(storyboardPath, "utf8"));
const sbScene = Object.fromEntries(storyboard.scenes.map((s) => [s.id, s]));

let serveUrl;
let composition;
if (!dryRun) {
  mkdirSync(outDir, { recursive: true });
  serveUrl = await bundle({ entryPoint: path.join(here, "../src/index.ts") });
  composition = await selectComposition({ serveUrl, id: "Short", inputProps: { timeline } });
}

for (const scene of timeline.scenes) {
  if (only.length && !only.includes(scene.id)) continue;
  const { frame, at, mid, lastBeat } = stillFrame(
    scene,
    sbScene[scene.id],
    30,
    dryRun ? Infinity : composition.durationInFrames
  );
  const beat = lastBeat === null ? "none" : `${lastBeat.toFixed(2)}s`;
  if (dryRun) {
    console.log(`${scene.id} frame ${frame} (t=${at.toFixed(2)}s, mid=${mid.toFixed(2)}s, lastBeat=${beat})`);
    continue;
  }
  await renderStill({ composition, serveUrl, output: path.join(outDir, `${scene.id}.png`), frame, inputProps: { timeline } });
  console.log(scene.id, "frame", frame);
}
