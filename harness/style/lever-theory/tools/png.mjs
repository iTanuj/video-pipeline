// Lossless PNG still of a page (the library's still.mjs writes JPEG): run from the library root:
//   node <this> <pageDir> <t> <out.png> [--size WxH] [--q 'k=v']
import path from 'path';
const LIB = process.env.LIB || path.join(process.env.HOME, 'lemo-opuscar');
const { openDemo, closeServer } = await import(path.join(LIB, 'core/render/page.mjs'));
const a = process.argv.slice(2), opt = (k, d) => { const i = a.indexOf(k); return i >= 0 ? a[i + 1] : d; };
const [W, H] = opt('--size', '1920x1080').split('x').map(Number);
const { browser, page } = await openDemo(path.resolve(a[0]), { w: W, h: H, q: opt('--q', '') });
await page.evaluate(t => window.render(t), +a[1]);
await page.screenshot({ path: path.resolve(a[2]), type: 'png' });
await browser.close(); closeServer(); console.log(a[2]);
