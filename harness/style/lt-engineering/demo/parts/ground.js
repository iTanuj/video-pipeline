// lt-engineering parts · ground.js: the pale ground with its iso dot lattice, the floating board (strata at its edges) and its soft shadow.
import { TAU } from './engine.js';
import { P } from './palette.js';

// Pale ground + faint isometric dot lattice (lattice lives on plane z = zLat, so it moves with the camera).
export function ground(iso, { step = 8, zLat = -16 } = {}) {
  const g = iso.g; g.fillStyle = P.bg; g.fillRect(0, 0, iso.W, iso.H);
  if (iso.cam.k * step < 14) return;                     // too dense to read: skip
  g.fillStyle = 'rgba(18,20,23,.07)';
  const [cx, cy] = iso.unP(iso.W / 2, iso.H / 2, zLat), R = Math.ceil(Math.hypot(iso.W, iso.H) / (iso.cam.k * step * 0.86)) + 2;
  const i0 = Math.round(cx / step), j0 = Math.round(cy / step);
  for (let i = i0 - R; i <= i0 + R; i++) for (let j = j0 - R; j <= j0 + R; j++) {
    const [sx, sy] = iso.P(i * step, j * step, zLat); if (sx < -10 || sx > iso.W + 10 || sy < -10 || sy > iso.H + 10) continue;
    g.beginPath(); g.arc(sx, sy, 1.6, 0, TAU); g.fill();
  }
}
// Soft blurred shadow under a board footprint [x0, y0, x1, y1] at its underside z.
export function boardShadow(iso, [x0, y0, x1, y1] = [-50, -34, 50, 24], z = -18) {
  const g = iso.g, pts = [[x0, y0], [x1, y0], [x1, y1], [x0, y1]].map(([x, y]) => iso.P(x + 3, y + 3, z));
  g.save(); g.filter = `blur(${Math.max(6, iso.cam.k * 2.2)}px)`; g.beginPath(); pts.forEach((p, i) => i ? g.lineTo(p[0], p[1] + 12) : g.moveTo(p[0], p[1] + 12)); g.closePath();
  g.fillStyle = 'rgba(30,28,26,.16)'; g.fill(); g.restore();
}
// Port board: seabed strata, water column, quay (top at z = 2) with two crane rails. Queued (call iso.flush()).
export function portBoard(iso, { x0 = -50, w = 100, rails = [-28.5, -15.5] } = {}) {
  iso.box(x0, -34, -16, w, 58, 4, P.bed, { cull: false, bias: -400 });
  iso.box(x0, -12, -12, w, 36, 10.5, P.water, { cull: false, bias: -300 });
  iso.box(x0, -34, -12, w, 22, 14, P.quay, { cull: false, bias: -300 });
  for (const y of rails) iso.line3([[x0 + 1, y, 2.02], [x0 + w - 1, y, 2.02]], '#8E8980', 2, { layer: 0, bias: -200 });
}
