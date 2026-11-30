// Screen-space layer (2D canvas over the WebGL canvas): the callout, the caption band, the cover title.
// Rules from STYLE.md §4: one rounded family (Fredoka), no em or en dashes, the channel red on one thing per frame.
import { PAL } from './toy.js';
export const W = 1080, H = 1920, CAP = { top: 1380, bottom: 1700 };
const F = (w, px) => `${w} ${px}px Fredoka`;
const rr = (x, c, X, Y, w, h, r) => { c.beginPath(); c.roundRect(X, Y, w, h, r); };
function noDash(s) { if (/[–—]/.test(s)) throw new Error('em/en dash in on-screen text: ' + s); return s; }

// soft "toy" text: a cream outline, a navy drop that reads as thickness, then the fill
export function toyText(c, s, x, y, { px, weight = 700, fill = '#fff', outline = PAL.cream, ow = 0, drop = 0, align = 'left', shadow = .35 }) {
  noDash(s); c.save(); c.font = F(weight, px); c.textAlign = align; c.textBaseline = 'alphabetic'; c.lineJoin = 'round';
  if (drop) { c.fillStyle = PAL.ink; c.strokeStyle = PAL.ink; c.lineWidth = ow; for (let i = 1; i <= drop; i++) { if (ow) c.strokeText(s, x, y + i); c.fillText(s, x, y + i); } }
  c.shadowColor = `rgba(8,30,60,${shadow})`; c.shadowBlur = px * .25; c.shadowOffsetY = px * .05;
  if (ow) { c.strokeStyle = outline; c.lineWidth = ow; c.strokeText(s, x, y); }
  c.shadowColor = 'transparent'; c.fillStyle = fill; c.fillText(s, x, y); c.restore();
}

// caption: centred in the caption band, white Fredoka 600 with a soft navy halo; max two lines of ~22 characters
export function caption(c, lines) {
  const px = 66, lh = 82, y0 = (CAP.top + CAP.bottom) / 2 - (lines.length - 1) * lh / 2 + px * .35;
  lines.forEach((s, i) => {
    noDash(s); c.save(); c.font = F(600, px); c.textAlign = 'center'; c.lineJoin = 'round';
    c.strokeStyle = 'rgba(12,40,80,.55)'; c.lineWidth = 16; c.shadowColor = 'rgba(8,30,60,.5)'; c.shadowBlur = 24; c.strokeText(s, W / 2, y0 + i * lh);
    c.shadowColor = 'transparent'; c.fillStyle = '#ffffff'; c.fillText(s, W / 2, y0 + i * lh); c.restore();
  });
}

// the callout: red anchor dot ringed in white on the exact point, a curved white leader, a cream pill with a red tab
export function callout(c, ax, ay, lx, ly, title, sub) {
  noDash(title); noDash(sub);
  c.save(); c.font = F(700, 50); const tw = c.measureText(title).width; c.font = F(500, 34); const sw = c.measureText(sub).width;
  const pw = Math.max(tw, sw) + 34 + 40, ph = 126, side = lx < ax ? -1 : 1, py = ly - ph / 2;
  const px = Math.min(Math.max(side < 0 ? lx - pw : lx, 56), W - 56 - pw);   // the pill never leaves the 56 px safe margin
  // leader: a soft quadratic curve from the anchor to the pill's near edge
  const ex = side < 0 ? px + pw : px + ph * .3, ey = ly, mx = (ax + ex) / 2, my = Math.min(ay, ey) - 40;
  c.lineCap = 'round'; c.shadowColor = 'rgba(8,30,60,.45)'; c.shadowBlur = 14; c.shadowOffsetY = 4;
  c.strokeStyle = '#ffffff'; c.lineWidth = 7; c.beginPath(); c.moveTo(ax, ay); c.quadraticCurveTo(mx, my, ex, ey); c.stroke();
  // pill
  rr(0, c, px, py, pw, ph, ph / 2); c.fillStyle = PAL.cream; c.fill(); c.shadowColor = 'transparent';
  rr(0, c, px + 18, py + 22, 14, ph - 44, 7); c.fillStyle = PAL.red; c.fill();
  c.fillStyle = PAL.ink; c.textAlign = 'left'; c.font = F(700, 50); c.fillText(title, px + 52, py + 60);
  c.fillStyle = '#3d5a80'; c.font = F(500, 34); c.fillText(sub, px + 52, py + 101);
  // anchor: white ring, red dot
  c.shadowColor = 'rgba(8,30,60,.5)'; c.shadowBlur = 10; c.fillStyle = '#ffffff'; c.beginPath(); c.arc(ax, ay, 17, 0, 7); c.fill();
  c.shadowColor = 'transparent'; c.fillStyle = PAL.red; c.beginPath(); c.arc(ax, ay, 10, 0, 7); c.fill();
  c.restore();
}

// cover title: a small setup line, then the subject in big red sticker type (two lines), all inside the top 640 px
export function coverTitle(c, setup, big) {
  toyText(c, setup, W / 2, 196, { px: 84, weight: 600, align: 'center', fill: '#ffffff', ow: 0, shadow: .55 });
  big.forEach((s, i) => toyText(c, s, W / 2, 380 + i * 172, { px: s.length > 9 ? 138 : 170, weight: 700, align: 'center', fill: PAL.red, outline: PAL.cream, ow: 26, drop: 12, shadow: .4 }));
}
