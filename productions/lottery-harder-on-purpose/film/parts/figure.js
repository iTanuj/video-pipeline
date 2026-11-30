// lt-money parts · figure.js: the faceless pictogram person (after pictogram-motion, MIT) and a counted row of them.
// Unit = body height H. Disc head, capsule torso, round-capped limbs (stroke 8.5 % of H). Two tones only: ink (counted), light grey (not counted).
import { C, el, seg, snap, uid } from './swiss.js';

export const TONE = { ink: [C.ink, '#77767A'], grey: [C.g1, '#DEDBD5'] };   // [near, far] (far limbs mixed ~40 % toward the ground)

// figure(parent, x, y, H, tone='grey', pose=0) → <g> standing on (x, y). setTone(g, 'ink'|'grey') switches the tone.
export function figure(parent, x, y, H, tone = 'grey', pose = 0) {
  const g = el('g', { transform: `translate(${x} ${y})` }, parent);
  const lw = H * 0.085, hip = -H * 0.42, sh = -H * 0.76, s = pose ? 1 : -1;
  const limb = (x0, y0, x1, y1, role) => el('line', { x1: x0, y1: y0, x2: x1, y2: y1, 'stroke-width': lw, 'stroke-linecap': 'round', 'data-r': role }, g);
  limb(0, hip, s * H * 0.08, -lw / 2, 'far'); limb(0, sh + lw * 0.4, s * -H * 0.1, hip + H * 0.06, 'far');
  el('rect', { x: -H * 0.075, y: sh - H * 0.02, width: H * 0.15, height: hip - sh + H * 0.06, rx: H * 0.075, 'data-r': 'near' }, g);
  limb(0, hip, s * -H * 0.07, -lw / 2, 'near'); limb(0, sh + lw * 0.4, s * H * 0.09, hip + H * 0.08, 'near');
  el('circle', { cx: 0, cy: sh - H * 0.13, r: H * 0.095, 'data-r': 'near' }, g);
  setTone(g, tone); return g;
}
export function setTone(g, tone) {
  const [near, far] = TONE[tone];
  for (const e of g.children) { const c = e.dataset.r === 'far' ? far : near; e.setAttribute(e.tagName === 'line' ? 'stroke' : 'fill', c); }
}

// A row of n figures on a baseline, each stepping in out of a clip (rises from below the baseline) on its own beat.
// row.set(t, t0, step): figure i enters at t0 + i·step (snap, 0.25 s). row.ripple(t, t0, from, count, step): the `count` figures
// nearest to x = from turn ink, ordered by distance (the ripple is ordered by distance from its cause).
export function figureRow(parent, x0, base, n, gap, H) {
  const id = uid('fr'), cp = el('clipPath', { id }, parent); el('rect', { x: 0, y: base - H * 1.4, width: 1920, height: H * 1.4 + 2 }, cp);
  const g = el('g', { 'clip-path': `url(#${id})` }, parent);
  const figs = [...Array(n)].map((_, i) => ({ x: x0 + i * gap, g: figure(g, x0 + i * gap, base, H, 'grey', i % 2) }));
  return {
    figs,
    set(t, t0, step) { figs.forEach((f, i) => { const p = snap(seg(t, t0 + i * step, t0 + i * step + 0.25)); f.g.setAttribute('transform', `translate(${f.x} ${base + H * 1.3 * (1 - p)})`); }); },
    ripple(t, t0, from, count, step) {
      const order = figs.map((f, i) => [Math.abs(f.x - from), i]).sort((a, b) => a[0] - b[0]).slice(0, count);
      figs.forEach(f => setTone(f.g, 'grey'));
      order.forEach(([, i], k) => { if (t >= t0 + k * step) setTone(figs[i].g, 'ink'); });
    },
  };
}
