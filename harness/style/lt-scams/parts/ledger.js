// lt-scams parts · ledger.js: the ledger (what the victim sees vs what is real), rows that settle one by one.
// Rows: 25 px 700 caps label left, 32 px 800 value right-aligned, 1.5 px ink rules, 3 px top and bottom rules (STYLE §4).
import { C, el, txt, seg, back } from './dossier.js';

// ledger(parent, [[label, value], ...], {x, y, w, rowH}) → {g, rows: [<g>...]}
export function ledger(parent, rows, { x = 134, y = 392, w = 640, rowH = 58 } = {}) {
  const g = el('g', { transform: `translate(${x} ${y})` }, parent), out = [];
  rows.forEach(([k, v], i) => {
    const r = el('g', { visibility: 'hidden' }, g), yy = i * rowH;
    el('line', { x1: 0, x2: w, y1: yy, y2: yy, stroke: C.ink, 'stroke-width': i ? 1.5 : 3 }, r);
    txt(r, k, { x: 0, y: yy + 40, 'font-size': 25, 'font-weight': 700, fill: C.ink, 'letter-spacing': '0.06em' });
    if (v) txt(r, v, { x: w, y: yy + 41, 'font-size': 32, 'font-weight': 800, fill: C.ink, 'text-anchor': 'end' });
    if (i === rows.length - 1) el('line', { x1: 0, x2: w, y1: yy + rowH, y2: yy + rowH, stroke: C.ink, 'stroke-width': 3 }, r);
    out.push(r);
  });
  return { g, rows: out, rowH };
}
// settle(L, t, t0, step): row i appears at t0 + i·step, dropping the last 24 px into place with restrained overshoot (no fade).
export function settle(L, t, t0, step = 0.2) {
  L.rows.forEach((r, i) => {
    const a = t0 + i * step, p = seg(t, a, a + 0.35);
    r.setAttribute('visibility', t >= a ? 'visible' : 'hidden');
    r.setAttribute('transform', `translate(0 ${-24 * (1 - back(p))})`);
  });
}
