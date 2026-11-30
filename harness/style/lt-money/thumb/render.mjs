// Render thumbnails: node render.mjs <props.json> [...]  → <props>.png (1280x720) next to each props file.
// Runs the page's brand checks first; any error skips that thumbnail and the exit code is 1. Called by build.sh.
import fs from 'fs'; import path from 'path'; import { fileURLToPath } from 'url';
const LIB = process.env.LIB || path.join(process.env.HOME, 'lemo-opuscar');
const { openDemo, closeServer } = await import(path.join(LIB, 'core/render/page.mjs'));
const D = path.dirname(fileURLToPath(import.meta.url));
const files = process.argv.slice(2).map(f => path.resolve(f));
if (!files.length) { console.error('usage: node render.mjs <props.json> [...]'); process.exit(2); }
const { browser, page } = await openDemo(D, { w: 1280, h: 720 });
let bad = 0;
for (const f of files) {
  let props; try { props = JSON.parse(fs.readFileSync(f, 'utf8')); } catch (e) { console.error(`${f}: ${e.message}`); bad++; continue; }
  const rep = await page.evaluate(p => window.build(p), props);
  for (const w of rep.warnings) console.warn(`${path.basename(f)}: warning: ${w}`);
  if (rep.errors.length) { for (const e of rep.errors) console.error(`${path.basename(f)}: ERROR: ${e}`); bad++; continue; }
  const out = f.replace(/\.json$/, '.png');
  await page.screenshot({ path: out, type: 'png' }); console.log(out);
}
await browser.close(); closeServer(); process.exit(bad ? 1 : 0);
