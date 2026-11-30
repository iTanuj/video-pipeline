// lt-engineering parts · blueprint.js: the blueprint inset content (white line-work on Prussian blue), after Lemo-Opuscar blueprint (MIT).
// Line weights: outline 2.6, detail 2.2, thin 1.2, hatch 1.0 px. Blue and white only, never orange. Use inside engine.inset(...).
import { hash, clamp, seg, lerp } from './engine.js';
import { P } from './palette.js';

// Cyanotype ground: two-blue mottling (upscaled noise tile) + faint coating streaks. Build once per radius.
export function blueprintSheet(R) {
  const c = document.createElement('canvas'); c.width = c.height = 2 * R; const x = c.getContext('2d');
  const s = document.createElement('canvas'); s.width = s.height = 24; const sx = s.getContext('2d'); const im = sx.createImageData(24, 24);
  for (let i = 0; i < im.data.length; i += 4) { const v = hash(i * .37 + 3); im.data[i] = 23 + v * 14; im.data[i + 1] = 52 + v * 24; im.data[i + 2] = 102 + v * 44; im.data[i + 3] = 255; }
  sx.putImageData(im, 0, 0); x.imageSmoothingEnabled = true; x.drawImage(s, 0, 0, 2 * R, 2 * R);
  x.globalAlpha = .06; x.strokeStyle = '#fff'; for (let i = 0; i < 40; i++) { const yy = hash(i + 9) * 2 * R; x.beginPath(); x.moveTo(0, yy); x.lineTo(2 * R, yy + 6); x.stroke(); }
  return c;
}

// Partial stroke of a polyline (drafting: lines are drawn, not faded). pts in screen px, p ∈ [0,1].
function stroke(g2, pts, p, close = false) {
  if (p <= 0) return; const P2 = close ? [...pts, pts[0]] : pts; let L = 0; const d = [];
  for (let i = 1; i < P2.length; i++) { d.push(Math.hypot(P2[i][0] - P2[i - 1][0], P2[i][1] - P2[i - 1][1])); L += d[i - 1]; }
  let rem = L * clamp(p); g2.beginPath(); g2.moveTo(...P2[0]);
  for (let i = 1; i < P2.length && rem > 0; i++) { const f = Math.min(1, rem / d[i - 1]); g2.lineTo(lerp(P2[i - 1][0], P2[i][0], f), lerp(P2[i - 1][1], P2[i][1], f)); rem -= d[i - 1]; }
  g2.stroke();
}
const rect = (X, Y, x0, y0, x1, y1) => [[X(x0), Y(y0)], [X(x1), Y(y0)], [X(x1), Y(y1)], [X(x0), Y(y1)]];

// Twistlock in section (spreader plate above, container corner casting below, shaft + cone head).
// d ∈ [0,1] drafting progress: 0–.35 section outlines + hatching, .35–.6 shaft + head, .6–.75 centre line, .75–1 dimension + note.
// turn ∈ [0,1]: head turns from along the slot (open) to across it (locked, 90°). sheet: blueprintSheet(R).
export function twistlock(g2, cx, cy, R, { d = 1, turn = 1, sheet, fig = 'FIG. 1 · TWISTLOCK' } = {}) {
  if (sheet) g2.drawImage(sheet, cx - R, cy - R, 2 * R, 2 * R);
  const L = P.line, u = R / 150, X = v => cx + v * u, Y = v => cy + v * u;
  g2.save(); g2.strokeStyle = L; g2.fillStyle = L; g2.lineCap = 'round'; g2.lineJoin = 'round';
  // title first (drafting always starts with the FIG. block)
  g2.font = `700 ${Math.round(15 * u)}px Archivo`; g2.letterSpacing = '2px'; g2.textAlign = 'center';
  g2.save(); g2.beginPath(); g2.rect(X(-110), Y(-125), 220 * u * clamp(seg(d, 0, .2)), 30 * u); g2.clip(); g2.fillText(fig, X(0), Y(-104)); g2.restore(); g2.letterSpacing = '0px';
  // section: hatched cut faces (casting walls below, spreader plate above)
  const sec = seg(d, 0, .35);
  for (const [x0, y0, x1, y1] of [[-110, 10, -26, 34], [26, 10, 110, 34], [-110, -70, -30, -48], [30, -70, 110, -48]]) {
    g2.lineWidth = 2.2; stroke(g2, rect(X, Y, x0, y0, x1, y1), sec, true);
    const hp = seg(d, .15, .4); if (hp <= 0) continue;
    g2.save(); g2.beginPath(); g2.rect(X(x0), Y(y0), (x1 - x0) * u * hp, (y1 - y0) * u); g2.clip(); g2.lineWidth = 1; g2.globalAlpha = .7; g2.beginPath();
    for (let s = -400; s < 400; s += 9) { g2.moveTo(X(x0) + s, Y(y1)); g2.lineTo(X(x0) + s + (y1 - y0) * u, Y(y0)); } g2.stroke(); g2.restore();
  }
  // shaft + head; the head's visible width follows the turn (along the slot = narrow, across = wide)
  const sh = seg(d, .35, .6); g2.lineWidth = 2.6;
  stroke(g2, rect(X, Y, -14, -92, 14, 20), sh, true);
  const hw = lerp(22, 58, Math.sin(clamp(turn) * Math.PI / 2)), hb = hw * 30 / 58;
  stroke(g2, [[X(-hw), Y(36)], [X(hw), Y(36)], [X(hb), Y(66)], [X(-hb), Y(66)]], seg(d, .45, .6), true);
  // centre line (long-short)
  const cl = seg(d, .6, .75); if (cl > 0) { g2.lineWidth = 1.2; g2.setLineDash([16, 5, 3, 5]); g2.beginPath(); g2.moveTo(X(0), Y(-92)); g2.lineTo(X(0), Y(lerp(-92, 78, cl))); g2.stroke(); g2.setLineDash([]); }
  // the quarter-turn arrow, drawn as the head turns
  if (turn > 0) {
    const a1 = lerp(Math.PI * .95, Math.PI * .1, clamp(turn)); g2.lineWidth = 2; g2.beginPath(); g2.ellipse(X(0), Y(-18), 46 * u, 12 * u, 0, a1, Math.PI * .95); g2.stroke();
    if (turn >= 1) { const ax = X(0) + Math.cos(Math.PI * .1) * 46 * u, ay = Y(-18) + Math.sin(Math.PI * .1) * 12 * u; g2.beginPath(); g2.moveTo(ax, ay); g2.lineTo(ax - 4 * u, ay + 10 * u); g2.lineTo(ax + 9 * u, ay + 3 * u); g2.closePath(); g2.fill();
      g2.font = `600 ${Math.round(17 * u)}px Archivo`; g2.textAlign = 'left'; g2.fillText('90°', X(52), Y(-12)); }
  }
  // dimension line + the one note
  const dm = seg(d, .75, .9); if (dm > 0) {
    g2.lineWidth = 1.1; stroke(g2, [[X(-hw), Y(82)], [X(hw), Y(82)]], dm);
    g2.beginPath(); g2.moveTo(X(-hw), Y(74)); g2.lineTo(X(-hw), Y(90)); g2.moveTo(X(hw), Y(74)); g2.lineTo(X(hw), Y(90)); g2.stroke();
  }
  const nt = seg(d, .85, 1); if (nt > 0) {
    g2.font = `500 ${Math.round(Math.min(15 * u, R * .1))}px Archivo`; g2.textAlign = 'center'; g2.letterSpacing = '0px';
    g2.save(); g2.beginPath(); g2.rect(X(-120), Y(86), 240 * u * nt, 22 * u); g2.clip();
    g2.fillText(turn >= 1 ? 'HEAD ACROSS SLOT = LOCKED' : 'HEAD ALONG SLOT = OPEN', X(0), Y(101)); g2.restore();
  }
  g2.restore();
}
