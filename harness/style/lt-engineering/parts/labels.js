// lt-engineering parts · labels.js: the subtitle as a map label (pale card, 2.5 px ink border, tiny orange iso cube as the legend chip,
// Archivo 500 at 40 px, bottom-centre; the border draws first, then the text wipes in). Pins, insets, rings: see engine.js.
import { C30, S30, seg, eo, ss, softBackdrop, haloText } from './engine.js';
// Labels (pins, rings, tags) are black text over softBackdrop(): a blurred, slightly lightened, feathered ellipse of the picture.
export { softBackdrop, haloText as label };
import { P } from './palette.js';

// subtitle(g, text, a): a ∈ [0,1] is the reveal (0–.4 border, .3–1 text wipe). Keep the bottom ~150 px clear for it.
export function subtitle(g, s, a, { W = 1920, H = 1080, bottom = 64 } = {}) {
  if (a <= 0) return;
  g.save(); g.font = '500 40px Archivo';
  const tw = g.measureText(s).width, w = tw + 110, h = 78, x = W / 2 - w / 2, y = H - bottom - h;
  g.beginPath(); g.roundRect(x, y, w, h, 10); g.fillStyle = P.card; g.fill(); g.lineWidth = 2.5; g.strokeStyle = P.ink;
  g.setLineDash([2 * (w + h) * eo(seg(a, 0, .4)), 9999]); g.stroke(); g.setLineDash([]);
  const k = 7, cx = x + 34, cy = y + h / 2 + 2, Pm = (X, Y, Z) => [cx + (X - Y) * C30 * k, cy + ((X + Y) * S30 - Z) * k];
  const f = (pts, c) => { g.beginPath(); pts.forEach((p, j) => { const q = Pm(...p); j ? g.lineTo(q[0], q[1]) : g.moveTo(q[0], q[1]); }); g.closePath(); g.fillStyle = c; g.fill(); };
  const T = P.acc; f([[-1, 1, -1], [1, 1, -1], [1, 1, 1], [-1, 1, 1]], T[1]); f([[1, -1, -1], [1, 1, -1], [1, 1, 1], [1, -1, 1]], T[2]); f([[-1, -1, 1], [1, -1, 1], [1, 1, 1], [-1, 1, 1]], T[0]);
  g.save(); g.beginPath(); g.rect(x + 66, y, (tw + 20) * ss(seg(a, .3, 1)), h); g.clip();
  g.fillStyle = P.ink; g.textBaseline = 'middle'; g.fillText(s, x + 72, y + h / 2 + 2); g.restore();
  g.restore();
}
