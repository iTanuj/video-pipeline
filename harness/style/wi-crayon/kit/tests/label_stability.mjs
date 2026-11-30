// Regression check: the callout label must hold its side and follow the part smoothly.
// Renders the demo's callout beats at every drawing (12 a second) and records where the
// label box and its target land. Fails when the box jumps between drawings while the
// target is nearly still, or when the label switches side inside one beat.
//
//   node harness/style/wi-crayon/kit/tests/label_stability.mjs [scenes.json]
//
// LIB = the Lemo-Opuscar clone (default ~/lemo-opuscar), used read-only.
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const KIT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const LIB = process.env.LIB || path.join(process.env.HOME, 'lemo-opuscar');
const SCENES = path.resolve(process.argv[2] || path.join(KIT, 'demo/scenes.json'));
const JUMP = 40;   // px: a box centre that moves more than this between drawings has jumped
const STILL = 40;  // px: while the target itself moved less than this

const { openDemo, closeServer } = await import(pathToFileURL(path.join(LIB, 'core/render/page.mjs')).href);
if (!fs.existsSync(SCENES)) { console.error(`no scene list at ${SCENES}`); process.exit(2); }
const scenes = JSON.parse(fs.readFileSync(SCENES, 'utf8'));
const calloutBeats = scenes.beats.map((b, i) => ({ b, i })).filter(x => x.b.callout);
if (!calloutBeats.length) { console.log('LABELS_OK no callout beats to check'); process.exit(0); }

const { browser, page } = await openDemo(KIT, { w: 1080, h: 1920, q: `scenes=${path.relative(KIT, SCENES)}`, warnings: true });
const problems = [];
try {
  await page.waitForFunction('window.READY === true', null, { timeout: 120000 });
  for (const { b, i } of calloutBeats) {
    const first = Math.ceil(b.t_start * 12), last = Math.floor(b.t_end * 12) - 1;
    let prev = null;
    const sides = new Set();
    for (let step = first; step <= last; step++) {
      const t = step / 12 + 1e-4;
      await page.evaluate(tt => window.render(tt), t);
      const box = await page.evaluate(() => window.labelBox());
      if (!box || box.beat !== i) continue;
      const cx = (box.box[0] + box.box[2]) / 2, cy = (box.box[1] + box.box[3]) / 2;
      sides.add(box.side);
      if (prev) {
        const dBox = Math.hypot(cx - prev.cx, cy - prev.cy);
        const dTgt = box.tgt && prev.tgt ? Math.hypot(box.tgt[0] - prev.tgt[0], box.tgt[1] - prev.tgt[1]) : Infinity;
        if (dBox > JUMP && dTgt < STILL) problems.push(`beat ${i + 1} at t=${t.toFixed(2)}: the label box jumped ${dBox.toFixed(0)} px while the target moved ${dTgt.toFixed(0)} px`);
      }
      prev = { cx, cy, tgt: box.tgt };
    }
    if (sides.size > 1) problems.push(`beat ${i + 1}: the label switched side inside the beat (${[...sides].join(', ')})`);
    console.log(`beat ${i + 1} "${b.callout.label}": ${last - first + 1} drawings, side ${[...sides].join('/') || 'none'}`);
  }
} finally {
  await browser.close();
  closeServer();
}
for (const p of problems) console.log('FAIL ' + p);
if (problems.length) { console.log(`LABELS_FAIL ${problems.length} problem(s)`); process.exit(1); }
console.log('LABELS_OK every callout label holds its side and follows its target');
