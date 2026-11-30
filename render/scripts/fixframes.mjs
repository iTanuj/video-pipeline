// Render the first and last visible frame of named scenes, for motion review.
// usage: node scripts/fixframes.mjs <timeline.json> <outDir> [sceneId ...]
import { bundle } from "@remotion/bundler";
import { renderStill, selectComposition } from "@remotion/renderer";
import { mkdirSync, readFileSync } from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const argv = process.argv.slice(2);
const [timelinePath, outDir, ...only] = argv;
const here = path.dirname(fileURLToPath(import.meta.url));
const timeline = JSON.parse(readFileSync(timelinePath, "utf8"));
const FPS = 30;

mkdirSync(outDir, { recursive: true });
const serveUrl = await bundle({ entryPoint: path.join(here, "../src/index.ts") });
const composition = await selectComposition({ serveUrl, id: "Short", inputProps: { timeline } });

for (const scene of timeline.scenes) {
  if (only.length && !only.includes(scene.id)) continue;
  const first = Math.round((scene.start + 0.2) * FPS);
  const last = Math.round((scene.end - 0.2) * FPS);
  for (const [tag, frame] of [
    ["start", first],
    ["end", last],
  ]) {
    const output = path.join(outDir, `${scene.id}_${tag}.png`);
    await renderStill({ composition, serveUrl, output, frame, inputProps: { timeline } });
    console.log(scene.id, tag, "frame", frame, "->", output);
  }
}
