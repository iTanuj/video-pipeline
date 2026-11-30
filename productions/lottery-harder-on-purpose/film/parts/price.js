// lt-money parts · price.js: the giant price numeral, split into segments that can each change tone or move on their own
// (the exception), optically flush left, Archivo 800, letter-spacing −0.045 em, tabular figures.
import { C, el, txt, uid, steps } from './swiss.js';

// price(parent, [['$', 'ink'], ['9', 'ink'], ['.99', 'ink']], {x, y, size}) → {g, segs: [{t, box}], set(t, a, b)}
// Each segment is its own <text> placed at the advance measured on one full string, so kerning and spacing match the whole.
// tone(i, 'ink'|'skip'|'acc') recolours a segment. segs[i].box = advance extent; segs[i].ink = painted ink bounds (centre rings on this).
const inkCtx = document.createElement('canvas').getContext('2d');
export function price(parent, parts, { x = 662, y = 560, size = 420, clipTop = 140, clipBottom = 600 } = {}) {
  const id = uid('pc'), cp = el('clipPath', { id }, parent); el('rect', { x: 0, y: clipTop, width: 1920, height: clipBottom - clipTop }, cp);
  const outer = el('g', { 'clip-path': `url(#${id})` }, parent), g = el('g', {}, outer);
  const at = { y, 'font-size': size, 'font-weight': 800, 'letter-spacing': '-0.045em' };
  const full = txt(g, parts.map(p => p[0]).join(''), { ...at, x, fill: 'none' });
  const col = { ink: C.ink, skip: C.g1, acc: C.acc };
  let i0 = 0;
  const segs = parts.map(([s, tone]) => {
    const sx = full.getStartPositionOfChar(i0).x;
    const ext = [...s].map((_, k) => full.getExtentOfChar(i0 + k));
    const box = { x: ext[0].x, y: Math.min(...ext.map(e => e.y)), width: ext[ext.length - 1].x + ext[ext.length - 1].width - ext[0].x, height: Math.max(...ext.map(e => e.height)) };
    i0 += s.length;
    const wrap = el('g', {}, g);
    // ink: the glyphs' actual painted bounds (canvas measureText actualBoundingBox*), not the advance/line box
    const m = (inkCtx.font = `800 ${size}px Archivo`, inkCtx.letterSpacing = `${-0.045 * size}px`, inkCtx.measureText(s));
    const ink = { x: sx - m.actualBoundingBoxLeft, y: y - m.actualBoundingBoxAscent, width: m.actualBoundingBoxLeft + m.actualBoundingBoxRight, height: m.actualBoundingBoxAscent + m.actualBoundingBoxDescent };
    return { t: txt(wrap, s, { ...at, x: sx, fill: col[tone] }), wrap, box, ink };
  });
  full.remove();
  return {
    g, segs,
    tone: (i, tn) => segs[i].t.setAttribute('fill', col[tn]),
    move: (i, dx, dy) => segs[i].wrap.setAttribute('transform', `translate(${dx} ${dy})`),
    // climbs in out of its clip in n eased steps between a and b
    set: (t, a, b, n = 3) => g.setAttribute('transform', `translate(0 ${(clipBottom - clipTop + 40) * (1 - steps(t, a, b, n))})`),
  };
}
