// Recurring props: the ticket card, ball discs, crowds of faceless figures, the store sign, the prize ladder, cells, quotations.
import { C, el, seg, snap, steps, lerp, clamp, uid, cx, COL, G, rect, rise, T, vis, tr, ev, knife, q, FPS } from './engine.js';
import { figure, setTone } from '../parts/figure.js';
export { figure, setTone };

// The $2 ticket card: paper rect, ink border, ruled lines, a giant "$2". set(t, t0) wipes it in from the top and climbs the price.
export function ticket(parent, x, y, w, h, { size = 300, label = true, border = true } = {}) {
  const g = el('g', {}, parent), id = uid('tk'), cp = el('clipPath', { id }, g), cr = el('rect', { x: x - 4, y: y - 4, width: w + 8, height: 0 }, cp);
  const body = el('g', { 'clip-path': `url(#${id})` }, g);
  rect(body, x, y, w, h, C.paper, border ? { stroke: C.ink, 'stroke-width': 3 } : {});
  if (label) T(body, 'ONE PLAY', x + 28, y + 46, 22, { w: 700, fill: C.ink, ls: '0.1em' });
  const rules = el('g', {}, body);
  const rx = Math.max(x + 28 + size * 1.25, x + w * 0.5); for (let k = 0; k < 4; k++) rect(rules, rx, y + h - 46 - k * 22, (x + w - 28 - rx) * (k % 2 ? 0.6 : 1), 6, C.g1);
  const pid = uid('tp'), pc = el('clipPath', { id: pid }, body); rect(pc, x, y + 8, w, h - 16, '#000');
  const pg = el('g', { 'clip-path': `url(#${pid})` }, body);
  const price = T(pg, '$2', x + 24, y + 60 + size * 0.74, size, { w: 800, fill: C.ink, ls: '-0.045em' });
  return {
    g, price, box: { x, y, w, h },
    set(t, t0, { wipe = 0.28, climb = 0.42 } = {}) {
      cr.setAttribute('height', (h + 8) * snap(seg(t, t0, t0 + wipe)));
      price.setAttribute('transform', `translate(0 ${(size * 1.1) * (1 - steps(t, t0 + 0.05, t0 + 0.05 + climb, 3))})`);
    },
  };
}

// ball discs on a grid: discs(parent, n, cols, x0, y0, pitch, r, style) → {d: [{g,x,y}], set...}
export function discs(parent, n, cols, x0, y0, pitch, r, { fill = C.paper, stroke = C.ink, sw = 3 } = {}) {
  const d = [];
  for (let i = 0; i < n; i++) {
    const x = x0 + (i % cols) * pitch, y = y0 + Math.floor(i / cols) * pitch;
    const c = el('circle', { cx: x, cy: y, r, fill, stroke, 'stroke-width': sw }, parent);
    d.push({ c, x, y, i });
  }
  return d;
}
// a disc pops into place by scaling from its centre in an eased step (no overshoot)
export const discIn = (c, x, y, p) => { c.setAttribute('transform', `translate(${x} ${y}) scale(${snap(clamp(p))}) translate(${-x} ${-y})`); vis(c, p > 0); };

// crowd: figures at arbitrary spots; each rises out of its own baseline clip. set(t, order) with order[i] = entry time.
export function crowd(parent, spots, H, tone = 'grey') {
  const rows = {}; const figs = [];
  for (const [x, base] of spots) {
    if (!rows[base]) { const id = uid('cr'), cp = el('clipPath', { id }, parent); el('rect', { x: 0, y: base - H * 1.4, width: 1920, height: H * 1.4 + 2 }, cp); rows[base] = el('g', { 'clip-path': `url(#${id})` }, parent); }
    figs.push({ x, base, g: figure(rows[base], x, base, H, tone, figs.length % 2) });
  }
  return {
    figs,
    enter(t, times, d = 0.25) { figs.forEach((f, i) => { const p = snap(seg(t, times[i], times[i] + d)); f.g.setAttribute('transform', `translate(${f.x} ${f.base + H * 1.3 * (1 - p)})`); }); },
    tone(i, tn) { setTone(figs[i].g, tn); },
  };
}

// The store sign: ink frame, "JACKPOT" caps, a fill that rises inside it (the growth), and a numeral slot.
export function sign(parent, x, y, w, h, { fill = C.acc, label = 'JACKPOT' } = {}) {
  const g = el('g', {}, parent);
  rect(g, x, y, w, h, C.paper, { stroke: C.ink, 'stroke-width': 6 });
  const lab = T(g, label, x + 24, y + 44, 24, { w: 700, fill: C.ink, ls: '0.12em' });
  const lev = rect(g, x + 14, y + h - 14, w - 28, 0, fill);
  const num = el('g', {}, g);
  return {
    g, num, lab, lev, box: { x, y, w, h },
    level(p) { const H = (h - 80) * clamp(p); lev.setAttribute('y', y + h - 14 - H); lev.setAttribute('height', H); },
    tone(c) { lev.setAttribute('fill', c); },
  };
}

// prize ladder: rows of [label, amount, barFraction]; bars grey. returns rows with refs for the scene to animate.
export function ladder(parent, x, y, rowH, rows, { barX = null, barW = 520, size = 26 } = {}) {
  const bx = barX ?? x + 300, out = [];
  rows.forEach(([lab, amt, f], i) => {
    const yy = y + i * rowH, g = el('g', {}, parent);
    const l = T(g, lab, x, yy + rowH * 0.62, size, { w: 500, fill: C.ink });
    const a = amt ? T(g, amt, bx - 24, yy + rowH * 0.62, size, { w: 800, fill: C.ink, anchor: 'end' }) : null;
    const b = rect(g, bx, yy + rowH * 0.22, barW * f, rowH * 0.56, C.g1);
    el('line', { x1: x, x2: bx + barW + 160, y1: yy + rowH, y2: yy + rowH, stroke: C.grid, 'stroke-width': 1 }, g);
    out.push({ g, l, a, b, y: yy, f });
  });
  return out;
}

// a horizontal bar drawn linearly from x (a line being drawn): set(p)
export function hbar(parent, x, y, w, h, fill) { const r = rect(parent, x, y, 0, h, fill); return { r, set: p => r.setAttribute('width', w * clamp(p)) }; }

// a quotation set word by word in 800 ink on the right page; words timed on the spoken words of a line.
export function quote(parent, line, words, text, x, y, W, size = 56) {
  const toks = text.split(' '), out = []; let xx = x, yy = y, ci = 0;
  const lh = Math.round(size * 1.18), ws = words;
  const meas = el('text', { 'font-size': size, 'font-weight': 800, 'letter-spacing': '-0.02em' }, parent);
  for (const tok of toks) {
    const [show, spoken] = tok.includes('|') ? tok.split('|') : [tok, tok];
    const k = spoken.toLowerCase().replace(/[^a-z0-9']/g, '');
    let tt = null; for (let i = ci; i < ws.length; i++) if (ws[i].w.toLowerCase().replace(/[^a-z0-9']/g, '') === k) { tt = q(ws[i].start); ci = i + 1; break; }
    if (tt == null) throw new Error(`quote ${line}: "${spoken}"`);
    meas.textContent = show; const wd = meas.getComputedTextLength();
    if (xx + wd > x + W && xx > x) { xx = x; yy += lh; }
    out.push({ r: rise(parent, show, xx, yy, size, { w: 800, fill: C.ink }), t: tt, x: xx, y: yy, w: wd, show });
    xx += wd + size * 0.27;
  }
  meas.remove();
  return { words: out, set: t => out.forEach(o => o.r.set(snap(seg(t, o.t, o.t + 0.22)))) };
}

// a row of cells (drawings, days): rects with an ink outline that step in one by one.
export function cells(parent, n, x0, y, cw, ch, gap, { stroke = C.ink, fill = C.paper } = {}) {
  const out = [];
  for (let i = 0; i < n; i++) {
    const x = x0 + i * (cw + gap), g = el('g', {}, parent);
    const id = uid('ce'), cp = el('clipPath', { id }, g), cr = el('rect', { x: x - 3, y: y - 3, width: cw + 6, height: 0 }, cp);
    const inner = el('g', { 'clip-path': `url(#${id})` }, g);
    rect(inner, x, y, cw, ch, fill, { stroke, 'stroke-width': 2 });
    out.push({ g, inner, x, y, cw, ch, set: p => cr.setAttribute('height', (ch + 6) * snap(clamp(p))) });
  }
  return out;
}

// a tick mark (ink check) drawn linearly
export function tick(parent, x, y, s = 1, col = C.ink) {
  const p = el('path', { d: `M${x - 14 * s} ${y} L${x - 4 * s} ${y + 11 * s} L${x + 16 * s} ${y - 14 * s}`, fill: 'none', stroke: col, 'stroke-width': 5 * s, 'stroke-linecap': 'square', 'stroke-linejoin': 'miter' }, parent);
  const L = p.getTotalLength(); p.setAttribute('stroke-dasharray', `${L} ${L + 4}`);
  return { p, set: k => p.setAttribute('stroke-dashoffset', L * (1 - clamp(k))) };
}

// a grid of small cells (cents, tickets): returns rect list with (i, x, y)
export function cellGrid(parent, n, cols, x0, y0, cw, ch, gx, gy, fill = C.g1, extra = {}) {
  const out = [];
  for (let i = 0; i < n; i++) { const x = x0 + (i % cols) * (cw + gx), y = y0 + Math.floor(i / cols) * (ch + gy); out.push({ r: rect(parent, x, y, cw, ch, fill, extra), x, y, i }); }
  return out;
}
