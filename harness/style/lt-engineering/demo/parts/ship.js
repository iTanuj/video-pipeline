// lt-engineering parts · ship.js: container ship (pointed bow at +x, deck house at the stern), its bays, and a hold cutaway.
import { seg, eo, hash, hatch, cutLine, PAL } from './engine.js';
import { P } from './palette.js';
import { BOX, BAY, slot, container, neutral } from './container.js';

export const HULL = { pts: [[-46, -9], [26, -9], [38, 4], [26, 17], [-46, 17]], z: -4.5, h: 10, side: 17 };   // deck at z = 5.5

// Hull + deck house (queued).
export function hull(iso) {
  iso.prism(HULL.pts, HULL.z, HULL.h, P.hull);
  iso.box(-44, -7, 5.5, 7, 22, 13.5, P.house);
  iso.box(-43.6, -7.2, 15.5, 6.2, 22.4, 1.1, P.craneDk);
}
// Deck stacks: tiers(b, r) → number of boxes in bay b, row r (return 0 for an empty slot). skip(b, r, k) leaves one slot out.
export function deckStacks(iso, tiers, { bays = 10, rows = 9, skip = () => false } = {}) {
  for (let b = 0; b < bays; b++) for (let r = 0; r < rows; r++) {
    const n = tiers(b, r);
    for (let k = 0; k < n; k++) { if (skip(b, r, k)) continue; const [x, y, z] = slot(b, r, k); container(iso, x, y, z, neutral(b * 17 + r * 11 + k * 5)); }
  }
}
// The default load used by the style frame and demo: bay 4 is mid-load (rows 0–5 three high, row 6 one high).
export const defaultTiers = (b, r) => {
  const x = BAY.x0 + b * BAY.pitchX;
  if (x > 24 && (r < 2 || r > 6)) return 0;
  let n = 2 + Math.floor(hash(b * 31 + r * 7) * 3);
  if (b === 4) n = r < 6 ? 3 : (r === 6 ? 1 : 0);
  if (b === 5 && r > 5) n = 1;
  if (x > 24) n = Math.min(n, 2);
  return n;
};

// Hold cutaway on the hull's near (+y) side, screen space, call AFTER iso.flush().
// win = [x0, x1, z0, z1] on the side plate; a ∈ [0,1]: 0–.25 cut line draws, .25–.6 the skin slides out (+y) and fades, .6–1 hatched rims.
// Inside: the hold, boxes below deck (bays 4–5, three tiers) and the steel cell guides at the bay ends.
export function holdCutaway(iso, a, { win = [-8.4, 4.8, -0.9, 4.7], bays = [4, 5], y = HULL.side } = {}) {
  if (a <= 0) return;
  const g = iso.g, [x0, x1, z0, z1] = win, Q = (x, z, dy = 0) => iso.P(x, y + dy, z);
  const W = [Q(x0, z0), Q(x1, z0), Q(x1, z1), Q(x0, z1)];
  const open = seg(a, .25, .6);
  if (open > 0) {
    g.save(); g.beginPath(); W.forEach((p, i) => i ? g.lineTo(...p) : g.moveTo(...p)); g.closePath(); g.clip();
    g.fillStyle = P.hold[1]; g.fill();
    const items = [];
    for (const b of bays) for (let r = 4; r < 9; r++) for (let k = 0; k < 3; k++) {
      const [x, yy] = slot(b, r, 0), z = HULL.z + .2 + k * BAY.pitchZ;
      items.push([x + yy + z, () => iso.boxNow(x, yy, z, BOX.L, BOX.W, BOX.H, neutral(b * 13 + r * 7 + k * 3))]);
    }
    for (const b of [...bays, bays[bays.length - 1] + 1]) {   // cell guides: steel uprights at each bay end
      const gx = BAY.x0 + b * BAY.pitchX - .35;
      for (let r = 4; r < 9; r++) { const gy = BAY.y0 + r * BAY.pitchY - .06; items.push([gx + gy + 0.5, () => iso.boxNow(gx, gy, HULL.z, .22, .22, HULL.h - .2, P.steel)]); }
    }
    items.sort((p, q) => p[0] - q[0]).forEach(i => i[1]());
    g.restore();
  }
  // the near skin slides out toward the viewer and fades (the one allowed alpha: a skin leaving, not a solid arriving)
  if (open < 1) {
    const s = eo(open), dy = 3 * s;
    g.save(); g.globalAlpha = 1 - s;
    g.beginPath(); [Q(x0, z0, dy), Q(x1, z0, dy), Q(x1, z1, dy), Q(x0, z1, dy)].forEach((p, i) => i ? g.lineTo(...p) : g.moveTo(...p)); g.closePath();
    g.fillStyle = P.hull[1]; g.fill(); g.restore();
  }
  // cut line first; then the hatched rims remain around the opening
  if (a < .6) cutLine(g, [...W, W[0]], seg(a, 0, .25));
  const rim = seg(a, .6, .8);
  if (rim > 0) {
    const t = .45 * rim, I = [Q(x0 + t, z0 + t), Q(x1 - t, z0 + t), Q(x1 - t, z1 - t), Q(x0 + t, z1 - t)];
    for (let i = 0; i < 4; i++) { const j = (i + 1) % 4; hatch(g, [W[i], W[j], I[j], I[i]], { sp: 6, fill: PAL.paper }); }
  }
}
