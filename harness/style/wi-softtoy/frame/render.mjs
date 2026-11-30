// Render the two stills headless: node render.mjs <outDir> [shot ...]   (shots: style cover)
// Serves this folder on 127.0.0.1 (ES modules can't load over file://) and maps /lib/three/ to $LIB/node_modules/three (read only).
import http from 'http'; import fs from 'fs'; import path from 'path'; import { fileURLToPath } from 'url';
const LIB = process.env.LIB || path.join(process.env.HOME, 'lemo-opuscar');
const { chromium } = await import(path.join(LIB, 'node_modules/playwright-core/index.mjs'));
const HERE = path.dirname(fileURLToPath(import.meta.url)), THREE_DIR = path.join(LIB, 'node_modules/three');
const [outDir = path.join(HERE, '..'), ...shots] = process.argv.slice(2); if (!shots.length) shots.push('style', 'cover');
const MIME = { '.html': 'text/html', '.js': 'text/javascript', '.woff2': 'font/woff2' };
const srv = http.createServer((q, r) => {
  const u = decodeURIComponent(q.url.split('?')[0]);
  const [base, rest] = u.startsWith('/lib/three/') ? [THREE_DIR, u.slice(11)] : [HERE, u.slice(1)];
  const p = path.resolve(base, rest); if (!p.startsWith(base)) { r.writeHead(403); return r.end(); }
  fs.readFile(p, (e, d) => { if (e) { r.writeHead(404); return r.end(); } r.writeHead(200, { 'Content-Type': MIME[path.extname(p)] || 'application/octet-stream' }); r.end(d); });
});
await new Promise(res => srv.listen(0, '127.0.0.1', res));
const port = srv.address().port;
const args = [...(process.platform === 'darwin' ? ['--use-angle=metal'] : []), '--enable-gpu', '--ignore-gpu-blocklist', '--font-render-hinting=none', '--force-color-profile=srgb'];
const browser = await chromium.launch({ args });
try {
  for (const shot of shots) {
    const page = await browser.newPage({ viewport: { width: 1080, height: 1920 }, deviceScaleFactor: 1 });
    page.on('pageerror', e => { console.error('page error:', e.message); process.exitCode = 1; });
    page.on('console', m => { if (m.type() === 'error') console.error('console:', m.text()); });
    await page.goto(`http://127.0.0.1:${port}/index.html?shot=${shot}`);
    await page.waitForFunction(() => window.READY === true, null, { timeout: 120000 });
    const f = path.join(outDir, shot === 'style' ? 'styleframe.jpg' : `${shot}.jpg`);
    await page.screenshot({ path: f, type: 'jpeg', quality: 92 }); console.log(f);
    await page.close();
  }
} finally { await browser.close(); srv.close(); }
