// "You": the viewer's stand-in for the What-if Shorts, drawn in the Mid-century Cartoon grammar
// (egg head with the nose inside one outline, flat two-or-three-colour garments, four-finger gloves,
// a held body where only arms, hands, eyes and mouth animate). Original design: a short dark cap of
// hair with one round curl at the front (the "what if" loop), a mustard crew-neck with one cream
// chest stripe, navy trousers, ink shoes. No cheek blush (pink would compete with the channel red).
// Units: feet near (0,0), head top near -590. Angles: 0 = right, PI/2 = down (before dir mirroring).
import { PAL, shape, ink, ellipse, spline, xform, move, rrect, TAU, reg } from './toon.js';
import { drawHand } from './chars.js';

export const YOU = {
  sweater: '#E8B43A', sweaterD: '#C08A1E', stripe: '#FBF6EA',
  pants: '#3B4766', pantsD: '#2A3350', skin: '#EDB98C', skinD: '#D29A6C', hair: '#2E211C',
};
export const RED = '#E12D27', REDD = '#A81F1B';   // the channel red: only the subject of the episode carries it

const UA = 100, FA = 92, HEAD_UP = -24;
export function armJoints(pose, which) {
  const sh = which === 'F' ? [42, -382] : [-38, -384];
  const rest = which === 'F' ? { a1: 1.3, a2: 1.52 } : { a1: 1.86, a2: 1.7 };
  const arm = pose[which === 'F' ? 'armF' : 'armB'] || rest;
  const el = [sh[0] + Math.cos(arm.a1) * UA, sh[1] + Math.sin(arm.a1) * UA];
  const ha = [el[0] + Math.cos(arm.a2) * FA, el[1] + Math.sin(arm.a2) * FA];
  return { sh, el, ha, a2: arm.a2 };
}
// local point -> canvas point for a pose (no camera), including the pose's tilt
export function youPoint(pose, p) {
  const s = pose.s ?? 1, d = pose.dir ?? 1, r = pose.rot || 0, x = p[0] * s * d, y = p[1] * s;
  return [pose.x + x * Math.cos(r) - y * Math.sin(r), pose.y + x * Math.sin(r) + y * Math.cos(r)];
}
// where the gills sit (local units), for call-out pins
export const GILL_SPOT = [8, -416];

function sleeve(ctx, J, seed, col, cuff) {
  const P = spline([J.sh, [(J.sh[0] + J.el[0]) / 2, (J.sh[1] + J.el[1]) / 2], J.el, [(J.el[0] + J.ha[0]) / 2, (J.el[1] + J.ha[1]) / 2], J.ha], false, 6);
  ink(ctx, P, 27, { seed, taper: false, wob: 0.08 });
  const o = reg(seed, 1);
  ink(ctx, move(P, o[0] * 0.6, o[1] * 0.6), 18, { seed: seed + 1, taper: false, wob: 0.05, color: col });
  const a = J.a2, cx = J.ha[0] - Math.cos(a) * 9, cy = J.ha[1] - Math.sin(a) * 9;
  ink(ctx, [[cx + Math.cos(a + 1.57) * 12, cy + Math.sin(a + 1.57) * 12], [cx - Math.cos(a + 1.57) * 12, cy - Math.sin(a + 1.57) * 12]], 3, { seed: seed + 2, taper: false, color: cuff });
}
function arm(ctx, pose, which, seed) {
  const J = armJoints(pose, which);
  sleeve(ctx, J, seed, which === 'B' ? YOU.sweaterD : YOU.sweater, YOU.sweaterD);
  drawHand(ctx, J.ha[0], J.ha[1], J.a2, pose[which === 'F' ? 'handF' : 'handB'] || 'open', which === 'F' ? -1 : 1, 1, YOU.skin);
}
// trousers as two thick ribbons (ink under, colour cel on top, off register), so a floating pose can bend at the knee
function leg(ctx, P, seed, col) {
  const S = spline(P, false, 6);
  ink(ctx, S, 46, { seed, taper: false, wob: 0.05 });
  const o = reg(seed, 1);
  ink(ctx, move(S, o[0] * 0.6, o[1] * 0.6), 36, { seed: seed + 1, taper: false, wob: 0.04, color: col });
  const f = P[P.length - 1], k = P[P.length - 2], a = Math.atan2(f[1] - k[1], f[0] - k[0]);
  const sh = xform(spline([[-14, -12], [8, -14], [32, -4], [28, 6], [-14, 8]], true, 4), f[0], f[1], a - Math.PI / 2);
  shape(ctx, sh, { fill: PAL.ink, line: 0, off: [0, 0], grain: 0 });
}
const LEGS = {
  stand: [[[-20, -286], [-22, -150], [-18, -20]], [[22, -286], [24, -150], [22, -20]]],
  tread: [[[-18, -286], [-52, -170], [-30, -40]], [[20, -286], [92, -214], [70, -96]]],
};

export function drawYou(ctx, pose, t = 0) {
  const face = pose.face || 'neutral';
  ctx.save(); ctx.translate(pose.x, pose.y); ctx.rotate(pose.rot || 0); ctx.scale((pose.s ?? 1) * (pose.dir ?? 1), pose.s ?? 1);
  if (pose.shadow) { ctx.save(); ctx.globalAlpha = 0.16; ctx.fillStyle = PAL.ink; ctx.beginPath(); ctx.ellipse(6, 2, 86, 10, 0, 0, TAU); ctx.fill(); ctx.restore(); }
  if (pose.legs !== false) {
    const L = LEGS[pose.legs || 'stand'];
    leg(ctx, L[0], 40, YOU.pantsD); leg(ctx, L[1], 42, YOU.pants);
  }
  arm(ctx, pose, 'B', 70);
  // neck (long enough to carry the gills), then the sweater over its base
  shape(ctx, rrect(-24, -448, 54, 64, 12), { fill: YOU.skin, line: 3.6, seed: 49, grain: 0.12, breaks: 0.15 });
  gills(ctx, pose.gills ?? 0);
  const torso = spline([[-56, -380], [-42, -398], [44, -398], [58, -380], [50, -304], [52, -278], [-50, -278], [-52, -304]], true, 6);
  shape(ctx, torso, { fill: YOU.sweater, line: 4.2, seed: 50, grain: 0.35, breaks: 0.2,
    shade: [{ pts: [[24, -400], [72, -400], [72, -270], [28, -270]], color: YOU.sweaterD, alpha: 0.55 },
      { pts: [[-60, -356], [62, -356], [62, -338], [-60, -338]], color: YOU.stripe, alpha: 1 }] });
  ink(ctx, spline([[-22, -396], [2, -382], [28, -394]], false, 5), 3.4, { seed: 51, taper: true });   // crew neck
  head(ctx, pose, face);
  arm(ctx, pose, 'F', 60);
  ctx.restore();
}

// three slits down the side of the neck; k 0..1 = how open (red is the subject, so the gills carry it)
function gills(ctx, k) {
  if (k <= 0) return;
  for (let i = 0; i < 3; i++) {   // vertical, side by side, like a shark's: they never read as a necklace or a spring
    const x = -4 + i * 12, w = 1.6 + 2.6 * k;
    const P = spline([[x, -430], [x + w, -416], [x, -401], [x - w, -416]], true, 5);
    shape(ctx, P, { fill: RED, line: 2.2, seed: 55 + i, grain: 0, breaks: 0.05, regK: 0.4 });
  }
}

function head(ctx, pose, face) {
  const blink = pose.blink ?? 0, look = pose.look || [0, 0];
  ctx.save(); ctx.translate(0, HEAD_UP);
  // ONE outline: forehead, skull, jaw, and out to the nose tip (the base's rule: the nose is part of the outline)
  const chain = [[50, -486], [50, -512], [34, -540], [-6, -556], [-46, -540], [-62, -498], [-58, -452], [-38, -422], [-8, -406], [22, -408], [38, -420], [46, -438], [52, -456]];
  shape(ctx, [...spline(chain, false, 6), [80, -466]], { fill: YOU.skin, line: 4, seed: 66, grain: 0.15, breaks: 0.12 });
  // hair: a short cap over the back and top of the skull
  shape(ctx, spline([[-64, -470], [-68, -522], [-42, -560], [0, -572], [40, -558], [58, -530], [36, -532], [8, -536], [-14, -524], [-30, -500], [-40, -474], [-52, -454]], true, 6),
    { fill: YOU.hair, line: 0, seed: 65, grain: 0.3, off: reg(65, 0.5) });
  // the signature curl: one round loop at the front of the hairline
  const lp = []; const drift = pose.drift || 0;
  for (let i = 0; i <= 40; i++) { const u = i / 40, a = Math.PI * 0.95 + u * TAU * 0.92, r = 22 - u * 9; lp.push([26 + Math.cos(a) * r + drift * u * 10, -578 + Math.sin(a) * r - drift * u * 6]); }
  ink(ctx, [[6, -560], [14, -574], ...lp], 9, { seed: 67, color: YOU.hair, taper: true, wob: 0.2 });
  // ear
  shape(ctx, ellipse(-28, -474, 11, 16, 16), { fill: YOU.skin, line: 3.2, seed: 68, grain: 0.1, breaks: 0.1 });
  ink(ctx, spline([[-24, -484], [-32, -476], [-26, -466]], false, 5), 2.4, { seed: 69 });
  // face
  [[8, -490], [40, -493]].forEach(([x, y], i) => eye(ctx, x + look[0], y + look[1], face, blink, i, i === 1 ? 0.78 : 1));
  mouth(ctx, 30, -434, face);
  shape(ctx, ellipse(-10, -456, 11, 7, 14), { fill: YOU.skinD, line: 0, grain: 0, seed: 101, alpha: 0.55 });
  ctx.restore();
}
function eye(ctx, x, y, face, blink, i, sx = 1) {
  if (face === 'happy' || blink > 0.5) {
    ink(ctx, face === 'happy' ? [[x - 8 * sx, y + 3], [x, y - 5], [x + 8 * sx, y + 3]] : [[x - 8 * sx, y], [x + 8 * sx, y]], 4, { seed: 80 + i, taper: false });
  } else {
    const r = face === 'wow' ? 8.8 : 7;
    shape(ctx, ellipse(x, y, r * 0.8 * sx, r * 1.3, 14), { fill: PAL.ink, line: 0, grain: 0, off: [0, 0] });
    shape(ctx, ellipse(x + 1.5, y - 3.5, 2.2, 2.6, 8), { fill: PAL.white, line: 0, grain: 0, off: [0, 0] });
  }
  const by = face === 'wow' ? y - 26 : y - 19;
  ink(ctx, [[x - 9 * sx, by], [x + 9 * sx, by - 2]], 3.4, { seed: 90 + i, taper: true });
}
function mouth(ctx, x, y, face) {
  if (face === 'happy' || face === 'grin') shape(ctx, spline([[x - 18, y - 6], [x + 12, y - 9], [x + 4, y + 12], [x - 11, y + 9]], true, 6), { fill: '#5A2E24', line: 3.2, seed: 95, grain: 0, breaks: 0 });
  else if (face === 'wow') shape(ctx, ellipse(x - 2, y + 2, 7, 10, 16), { fill: '#5A2E24', line: 3.2, seed: 96, grain: 0, breaks: 0 });
  else ink(ctx, spline([[x - 12, y - 2], [x - 1, y + 4], [x + 9, y - 3]], false, 5), 3.4, { seed: 100 });
}
