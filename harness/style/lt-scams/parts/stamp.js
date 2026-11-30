// lt-scams parts · stamp.js: the orange verdict stamp and its slam.
// Needs dossier.defs(svg) on the page (#stampInk). After halftone-dossier (MIT).
import { C, el, txt, seg, eIn, lerp, tf } from './dossier.js';

// stamp(parent, 'PAY 20% FIRST', {size}) → <g> centred on (0,0). Double rounded rectangle + Archivo 900, ink-grain filter. Always orange.
export function stamp(parent, str, { size = 64, color = C.acc, padX = 34, padY = 18, border = 8 } = {}) {
  const g = el('g', { visibility: 'hidden' }, parent), inner = el('g', { filter: 'url(#stampInk)' }, g);
  const t = txt(inner, str, { x: 0, y: size * 0.36, 'font-size': size, 'font-weight': 900, fill: color, 'text-anchor': 'middle', 'letter-spacing': '0.02em' });
  const w = t.getComputedTextLength() + padX * 2, h = size * 1.02 + padY * 2;
  el('rect', { x: -w / 2, y: -h / 2, width: w, height: h, rx: 14, fill: 'none', stroke: color, 'stroke-width': border }, inner);
  el('rect', { x: -w / 2 + border * 1.7, y: -h / 2 + border * 1.7, width: w - border * 3.4, height: h - border * 3.4, rx: 8, fill: 'none', stroke: color, 'stroke-width': border * 0.35 }, inner);
  inner.appendChild(t);
  g.dataset.w = w; g.dataset.h = h; g.dataset.text = str;
  return g;
}

// slam(g, t, t0, {x, y, rot}): 2.6× → 1× in 0.09 s (ease-in), landing exactly on t0, then a small damped bounce.
// Returns the camera shake {dx, dy} to add on the same frame (≤ 10 px, quadratic decay over 0.35 s).
export function slam(g, t, t0, { x, y, rot = -8, dur = 0.09 } = {}) {
  const p = seg(t, t0 - dur, t0), after = Math.max(0, t - t0);
  g.setAttribute('visibility', t >= t0 - dur ? 'visible' : 'hidden');
  g.setAttribute('opacity', p < 1 ? 0.35 + 0.6 * p : 0.93);
  const bounce = 1 + 0.05 * Math.sin(after * 30) * Math.exp(-after * 9);
  tf(g, x, y, lerp(2.6, 1, eIn(p)) * bounce, rot);
  const k = t >= t0 ? (1 - seg(t, t0, t0 + 0.35)) ** 2 : 0;
  return { dx: 10 * k * Math.sin(after * 71), dy: 8 * k * Math.cos(after * 53) };
}
