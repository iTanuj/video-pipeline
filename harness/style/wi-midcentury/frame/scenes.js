// What-if Mid-century Toon: the two proof stills for "What if you could breathe underwater?"
// 1080x1920. Caption band y 1380-1700 is reserved (nothing key drawn there). Red = the subject only.
import { PAL, setClock, shape, plane, ink, rays, ellipse, rect, rrect, spline, move, star, sparkle, text, fit, measure, arrow,
  paperFinish, kidney, boomerang, clamp, TAU, hash, REG } from './engine/toon.js';
import { drawYou, youPoint, GILL_SPOT, RED, REDD, YOU } from './engine/you.js';

export const W = 1080, H = 1920, BAND = [1380, 1700];
const hx = c => [1, 3, 5].map(i => parseInt(c.slice(i, i + 2), 16));
const mix = (a, b, k) => { const A = hx(a), B = hx(b); return '#' + A.map((v, i) => Math.round(v + (B[i] - v) * k).toString(16).padStart(2, '0')).join(''); };
const tint = (c, k) => mix(c, '#FFFFFF', k), shade = (c, k) => mix(c, '#2B2420', k);

// one ground colour per scene: water is the scene's ground (lighter tint above, darker shade for the sea floor)
const WATER = '#3FA7A0';
const COL = { paper: '#F4EAD5', ink: PAL.ink, water: tint(WATER, 0.28), deep: WATER, floor: shade(WATER, 0.3), mustard: '#E8B43A' };

function bubble(ctx, x, y, r, seed) {
  ink(ctx, ellipse(x, y, r, r, 28), Math.max(2.2, r * 0.16), { closed: true, seed, breaks: 0.18, color: PAL.ink });
  sparkle(ctx, x - r * 0.35, y - r * 0.35, r * 0.45, { fill: PAL.white, alpha: 0.9 });
}
function seaFloor(ctx, y0) {
  plane(ctx, [[-20, y0], [W + 20, y0 - 30], [W + 20, H + 20], [-20, H + 20]], COL.floor);
  ink(ctx, [[-20, y0], [W * 0.3, y0 - 8], [W * 0.62, y0 - 22], [W + 20, y0 - 30]], 5, { seed: 301, breaks: 0.3 });
  shape(ctx, kidney(860, y0 + 40, 120, 0.1), { fill: shade(WATER, 0.45), line: 3.6, seed: 302, grain: 0.3 });
  shape(ctx, kidney(170, y0 + 70, 80, -0.3), { fill: tint(WATER, 0.1), line: 3.2, seed: 303, grain: 0.3 });
}
function kelp(ctx, x, y0, h, seed, sway) {
  const P = []; for (let i = 0; i <= 8; i++) { const u = i / 8; P.push([x + Math.sin(u * 3.2 + seed) * 26 * u + sway * u * u, y0 - u * h]); }
  const S = spline(P, false, 6);
  ink(ctx, S, 26, { seed, taper: true, wob: 0.15 });
  ink(ctx, move(S, 5, 3), 17, { seed: seed + 1, taper: true, wob: 0.1, color: '#A7AE5B' });
}
function fish(ctx, x, y, s, dir, fill, seed) {
  ctx.save(); ctx.translate(x, y); ctx.scale(dir * s, s);
  shape(ctx, spline([[-60, 0], [-10, -26], [44, -8], [58, 0], [44, 8], [-10, 24]], true, 6), { fill, line: 3.4, seed, grain: 0.3 });
  shape(ctx, [[-56, 0], [-92, -24], [-84, 0], [-92, 24]], { fill, line: 3.2, seed: seed + 1, grain: 0.3 });
  shape(ctx, ellipse(34, -4, 4.5, 5.5, 10), { fill: PAL.ink, line: 0, grain: 0, off: [0, 0] });
  ctx.restore();
}
// the water: a surface line with gaps near the top, sun rays down through it, flat bands below
function water(ctx, surfaceY, t) {
  ctx.fillStyle = COL.paper; ctx.fillRect(0, 0, W, H);
  plane(ctx, rect(-20, surfaceY, W + 40, H), COL.water);
  rays(ctx, W * 0.62, surfaceY - 260, 30, 2600, PAL.white, { alpha: 0.16, rot: 0.05, r0: 200 });
  ink(ctx, spline([[-20, surfaceY], [200, surfaceY - 12], [420, surfaceY + 6], [660, surfaceY - 10], [880, surfaceY + 4], [W + 20, surfaceY - 6]], false, 8), 5, { seed: 310, breaks: 0.35 });
}

// THE PRECISE CALL-OUT. A magnifier circle drawn at native scale, a straight crisp leader (no register,
// no dashes) that ends in a red pin ring exactly on the part, and one short slab label on a tag that touches
// the circle. One per frame.
export function precise(ctx, o) {
  const { cx, cy, r, pin, inner, bg, label, sub } = o;
  const a = Math.atan2(pin[1] - cy, pin[0] - cx), e = [cx + Math.cos(a) * (r + 16), cy + Math.sin(a) * (r + 16)];
  const was = REG.on; REG.on = false;
  ink(ctx, [e, [pin[0] - Math.cos(a) * 32, pin[1] - Math.sin(a) * 32]], 4.2, { seed: 720, taper: false, wob: 0.05 });
  ink(ctx, ellipse(pin[0], pin[1], 30, 30, 40), 4.5, { closed: true, seed: 721, color: RED, wob: 0.05 });
  REG.on = was;
  shape(ctx, ellipse(cx, cy, r + 16, r + 16, 72), { fill: COL.paper, line: 4.5, seed: 722, grain: 0.15, breaks: 0.05 });
  ctx.save(); ctx.beginPath(); ctx.arc(cx, cy, r, 0, TAU); ctx.clip();
  ctx.fillStyle = bg; ctx.fillRect(cx - r, cy - r, 2 * r, 2 * r);
  ctx.translate(cx, cy); inner(ctx); ctx.restore();
  ink(ctx, ellipse(cx, cy, r, r, 72), 4, { closed: true, seed: 723, breaks: 0.1 });
  if (label) {
    const font = '58px Slab', sf = '500 30px Jost', w = Math.max(measure(ctx, label, font, 3), sub ? measure(ctx, sub, sf) : 0) + 64, h = sub ? 124 : 86;
    const x = cx - w / 2, y = cy + r + 8;
    shape(ctx, rrect(x, y, w, h, 14), { fill: COL.paper, line: 3.6, seed: 724, grain: 0.15, off: [6, 5] });
    text(ctx, label, cx, y + 66, { font, fill: PAL.ink, align: 'center', track: 3, plate: PAL.white, off: [4, 4] });
    if (sub) text(ctx, sub, cx, y + 106, { font: sf, fill: PAL.inkSoft, align: 'center' });
  }
}
// what the call-out shows: the side of the neck, three slits open, red gill filaments, water flowing out
function gillCloseUp(ctx) {
  ctx.fillStyle = YOU.skin; ctx.fillRect(-400, -400, 800, 800);
  shape(ctx, [[-400, -400], [400, -400], [400, -150], [180, -120], [-40, -170], [-400, -160]], { fill: tint(WATER, 0.28), line: 0, grain: 0.2 });
  ink(ctx, spline([[-300, -160], [-40, -172], [180, -122], [320, -150]], false, 8), 5.5, { seed: 730, breaks: 0.1 });   // the jaw
  shape(ctx, [[-400, 170], [-120, 150], [120, 165], [400, 140], [400, 400], [-400, 400]], { fill: YOU.sweater, line: 5, seed: 731, grain: 0.35, breaks: 0.15 });
  for (let i = 0; i < 3; i++) {
    const x = -120 + i * 118;
    shape(ctx, spline([[x, -112], [x + 22, 0], [x, 108], [x - 22, 0]], true, 8), { fill: REDD, line: 4.5, seed: 740 + i, grain: 0.2, breaks: 0.08 });
    for (let k = 0; k < 7; k++) {   // feathery filaments, red like a fish's, fanning out of the slit
      const u = (k + 0.5) / 7, fy = -96 + u * 192, fx = x - 4 + 10 * Math.sin(u * Math.PI);
      shape(ctx, ellipse(fx, fy, 15, 7, 10, 0, TAU, -0.2), { fill: RED, line: 0, seed: 750 + k + i * 9, grain: 0.15 });
    }
    arrow(ctx, [x - 18, 70], [x - 78, 128], { w: 5, head: 22, fill: PAL.white, bend: 0.15, seed: 760 + i });
  }
  bubble(ctx, -215, -60, 13, 770); bubble(ctx, -200, 30, 9, 771);
}

// the caption card, in the reserved band
export function caption(ctx, str) {
  const f = fit(ctx, str, '600 {px}px Jost', 58, 880, 2, 44), lh = f.px * 1.24;
  const w = Math.max(...f.lines.map(l => measure(ctx, l, f.font))) + 150, h = 54 + lh * f.lines.length;
  const x = W / 2 - w / 2, y = (BAND[0] + BAND[1]) / 2 - h / 2;
  shape(ctx, rrect(x, y, w, h, 16), { fill: COL.paper, line: 3.6, seed: 901, grain: 0.15, breaks: 0.08, off: [6, 6] });
  star(ctx, x + 36, y + h / 2, 17, { n: 8, inner: 0.4, fill: COL.mustard, off: [0, 0], rot: 0.3 });
  star(ctx, x + w - 36, y + h / 2, 17, { n: 8, inner: 0.4, fill: COL.mustard, off: [0, 0], rot: -0.3 });
  f.lines.forEach((l, i) => text(ctx, l, W / 2, y + 27 + f.px * 0.88 + i * lh, { font: f.font, fill: PAL.ink, align: 'center' }));
}

// -------------------------------------------------------------- 1. the style frame (mid-video)
function styleframe(ctx, t) {
  water(ctx, 150, t);
  seaFloor(ctx, 1400);
  kelp(ctx, 70, 1420, 520, 11, 30); kelp(ctx, 130, 1440, 380, 13, -20); kelp(ctx, 1010, 1400, 300, 15, -24);
  fish(ctx, 880, 1150, 0.7, -1, '#7F9CC0', 320); fish(ctx, 990, 1225, 0.45, -1, '#7F9CC0', 322);
  const pose = { x: 330, y: 1300, s: 1.32, rot: -0.06, legs: 'tread', face: 'wow', gills: 1, look: [4, -2], drift: 1,
    armF: { a1: 0.9, a2: 1.6 }, handF: 'open', armB: { a1: 2.5, a2: 2.0 }, handB: 'open' };
  drawYou(ctx, pose, t);
  // bubbles from the slits drift up and back
  const g = youPoint(pose, GILL_SPOT);
  [[-60, 14, 12], [-125, -60, 16], [-150, -170, 11], [-140, -290, 20], [-175, -420, 13]].forEach(([dx, dy, r], i) => bubble(ctx, g[0] + dx, g[1] + dy, r, 780 + i));
  precise(ctx, { cx: 750, cy: 560, r: 230, pin: g, inner: gillCloseUp, bg: YOU.skin, label: 'GILLS', sub: 'oxygen straight from water' });
  caption(ctx, 'To breathe down here, your neck would need gills.');
}

// -------------------------------------------------------------- 2. the cover (first frame + thumbnail)
function cover(ctx, t) {
  water(ctx, 700, t);
  rays(ctx, 560, 1060, 30, 1400, PAL.white, { alpha: 0.22, rot: 0.1, r0: 120 });
  kelp(ctx, 60, 1600, 700, 21, 40); kelp(ctx, 1030, 1600, 560, 23, -30);
  fish(ctx, 930, 860, 0.8, -1, '#7F9CC0', 330);
  const pose = { x: 470, y: 2150, s: 2.2, rot: 0, legs: false, face: 'grin', gills: 1, look: [6, 0], drift: 1,
    armF: { a1: -0.55, a2: -1.2 }, handF: 'open', armB: { a1: 2.9, a2: 2.5 }, handB: 'open' };
  drawYou(ctx, pose, t);
  seaFloor(ctx, 1470);   // in front: You stands in the sea, cut by the floor band, not by the frame
  const m = youPoint(pose, [30, -456]);
  [[40, -60, 22], [90, -170, 30], [60, -300, 18], [120, -360, 14]].forEach(([dx, dy, r], i) => bubble(ctx, m[0] + dx, m[1] + dy, r, 790 + i));
  // the title names the subject: kicker in script, the subject in the channel red
  text(ctx, 'What if you could', 70, 190, { font: '700 104px Oleo', fill: PAL.ink, plate: COL.mustard, off: [5, 5] });
  const b = fit(ctx, 'BREATHE', '{px}px Slab', 230, 940, 1, 120);
  text(ctx, 'BREATHE', 62, 410, { font: b.font, fill: RED, plate: PAL.ink, off: [8, 8] });
  const u = fit(ctx, 'UNDERWATER?', '{px}px Slab', 160, 950, 1, 100);
  text(ctx, 'UNDERWATER?', 62, 600, { font: u.font, fill: RED, plate: PAL.ink, off: [7, 7] });
}

export function draw(ctx, t, shot) {
  setClock(t);
  ctx.save(); (shot === 'cover' ? cover : styleframe)(ctx, t); ctx.restore();
  paperFinish(ctx, W, H, 1);
}
