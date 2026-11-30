// lt-scams parts · exhibit.js: exhibit numeral, exhibit card (cut paper + tag), transfer slip (the object of the chase), board pin.
// After halftone-dossier + spy-titles (MIT). Needs dossier.defs(svg) (#paperShadow).
import { C, el, txt, halftone, cutPath, roundRect, clamp } from './dossier.js';

let _n = 0;
// Giant halftone-filled numeral bleeding off the frame: fog fill overprinted with grey dots clipped to the glyph (unique clip id).
export function exhibitNumeral(parent, str, { x = -30, y = 1215, size = 820 } = {}) {
  const g = el('g', {}, parent), id = 'numClip' + (++_n);
  const at = { x, y, 'font-size': size, 'font-weight': 900, 'letter-spacing': '-0.04em' };
  el('clipPath', { id }, g).appendChild(Object.assign(el('text', at), { textContent: str }));
  txt(g, str, { ...at, fill: C.fog });
  const hg = el('g', { 'clip-path': `url(#${id})`, style: 'mix-blend-mode:multiply' }, g);
  halftone(hg, { x0: x - 10, y0: y - size * 0.85, w: size * 1.2, h: size, step: 22, angle: 45, color: C.over, f: (px, py) => 0.25 + 0.55 * clamp((py - (y - size * 0.75)) / (size * 0.6)), maxK: 0.62 });
  return g;
}

// Exhibit card: a cut-paper card (ink edge + screen-cream face) with an EXHIBIT tag, centred on (0,0).
// draw(face, w, h) adds the card's content in card coordinates (top-left = (-w/2, -h/2)). Returns <g>.
export function exhibitCard(parent, { w = 560, h = 660, tag = 'EXHIBIT 05', seed = 31, draw } = {}) {
  const g = el('g', { filter: 'url(#paperShadow)' }, parent);
  el('path', { d: cutPath(roundRect(-w / 2, -h / 2, w, h, 18), { amp: 2.0, seed }), fill: C.ink }, g);
  el('path', { d: cutPath(roundRect(-w / 2 + 14, -h / 2 + 14, w - 28, h - 28, 10), { amp: 1.3, seed: seed + 1 }), fill: C.screen }, g);
  const face = el('g', {}, g);
  if (draw) draw(face, w, h);
  // the tag: a small paper label on a string, pinned over the top-left corner
  const tg = el('g', { transform: `translate(${-w / 2 - 40} ${-h / 2 - 18}) rotate(-7)` }, g);
  el('path', { d: cutPath(roundRect(0, 0, 200, 54, 6), { amp: 1.2, seed: seed + 2 }), fill: C.paper, stroke: C.ink, 'stroke-width': 3 }, tg);
  el('circle', { cx: 22, cy: 27, r: 7, fill: 'none', stroke: C.ink, 'stroke-width': 3 }, tg);
  txt(tg, tag, { x: 40, y: 36, 'font-size': 23, 'font-weight': 700, fill: C.ink, 'letter-spacing': '0.08em' });
  return g;
}

// Transfer slip = the object of the chase: an orange backing (offset) under a cut-paper slip. Centred on (0,0).
export function slip(parent, { amount = '$9,640', label = 'TRANSFER', w = 230, h = 120, seed = 41 } = {}) {
  const g = el('g', { filter: 'url(#paperShadow)' }, parent);
  el('path', { d: cutPath(roundRect(-w / 2 + 12, -h / 2 + 12, w, h, 8), { amp: 1.4, seed }), fill: C.acc }, g);
  el('path', { d: cutPath(roundRect(-w / 2, -h / 2, w, h, 8), { amp: 1.4, seed: seed + 1 }), fill: C.screen, stroke: C.ink, 'stroke-width': 3 }, g);
  txt(g, label, { x: -w / 2 + 22, y: -h / 2 + 38, 'font-size': 22, 'font-weight': 700, fill: C.ink, 'letter-spacing': '0.1em' });
  txt(g, amount, { x: -w / 2 + 20, y: h / 2 - 22, 'font-size': 46, 'font-weight': 800, fill: C.ink });
  return g;
}

// Board pin: a cut-paper tag pinned to the board (ink pin head), for money-trail nodes. Centred on its pin (0,0).
export function boardPin(parent, { title, sub, w = 250, seed = 51 } = {}) {
  const g = el('g', {}, parent), card = el('g', { filter: 'url(#paperShadow)' }, g);
  el('path', { d: cutPath(roundRect(-w / 2, 0, w, 96, 8), { amp: 1.3, seed }), fill: C.screen, stroke: C.ink, 'stroke-width': 3 }, card);
  txt(card, title, { x: -w / 2 + 20, y: 42, 'font-size': 26, 'font-weight': 700, fill: C.ink, 'letter-spacing': '0.08em' });
  if (sub) txt(card, sub, { x: -w / 2 + 20, y: 78, 'font-size': 23, 'font-weight': 500, fill: C.ink });
  el('circle', { cx: 0, cy: 0, r: 13, fill: C.ink }, g);
  el('circle', { cx: -4, cy: -4, r: 4, fill: C.over }, g);
  return g;
}
