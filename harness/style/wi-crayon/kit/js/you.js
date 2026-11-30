// "you" (the rubbery crayon kid) and Stub (the sidekick): 3D bodies traced like the world, faces and comedy doodles in 2D.
// Moves are functions of the move's own time u (seconds, already stepped to 12 drawings a second) that write one pose.
import { THREE, C, P, K, W, H, BAND, cyl, sph, grp, put, prW, prL, idAt, inBand, bump, osc, erase, star, drop, bubble, clamp, hash, vnoise } from './common.js';
import { region, mesh } from '../engine/npr.js';
import { seg, ss, eo, ei, eio, back, spring } from '/core/lib.js';

export const HEAD_Y = 1.6, HEAD_R = .33;   // head centre above the feet, head radius (world units)
const PI = Math.PI, TAU = PI * 2;

export const R = {
  skin: region({ col: P.cream, p: .72, ang: .5, gap: 7, w: 9, ow: 10, grp: 'ch' }),
  neck: region({ col: P.cream, p: .72, ang: .5, gap: 7, w: 9, ow: 8, grp: 'ch' }),
  shirt: region({ col: P.lemon, p: .88, ang: .7, gap: 8, w: 10, ow: 10, grp: 'ch', shade: 1 }),
  shorts: region({ col: P.plum, p: .8, ang: .3, gap: 7, w: 9, ow: 10, grp: 'ch', shade: 1 }),
  hair: region({ col: P.earth, p: .92, ang: 1.0, gap: 7, w: 9, ow: 9, grp: 'ch', shade: 1 }),
  stub: region({ col: P.deep, p: .9, ang: .9, gap: 6, w: 8, ow: 8, grp: 'ch', shade: 1 }),
  stubW: region({ col: P.white, nofill: 1, ow: 7, grp: 'ch' }),
  stubLeg: region({ col: P.deep, p: .9, ang: .4, gap: 5, w: 7, ow: 6, grp: 'ch' }),
};

// ───────── the rig. root (placement, facing) > sq (squash and stretch about the feet) > body (move offsets) > parts
export let you;
export function buildYou(scene) {
  const root = grp(scene), sq = grp(root), body = grp(sq);
  you = { root, sq, body };
  you.legs = [-1, 1].map(s => {
    const hip = grp(body, s * .1, .56, 0);
    put(hip, mesh(cyl(.075, .068, .5), R.skin), 0, -.25, 0);
    put(hip, mesh(sph(.075), R.skin), 0, -.52, .03).scale.set(1, .8, 1.5);
    return hip;
  });
  const up = you.up = grp(body, 0, .56, 0);
  put(up, mesh(cyl(.245, .25, .2), R.shorts), 0, .02, 0);
  put(up, mesh(cyl(.2, .245, .48), R.shirt), 0, .3, 0);
  you.neckM = put(up, mesh(cyl(.115, .12, .3), R.neck), 0, .66, 0);
  const arm = s => {
    const sh = grp(up, s * .25, .46, 0);
    put(sh, mesh(cyl(.085, .08, .16), R.shirt), 0, -.06, 0);
    put(sh, mesh(cyl(.052, .05, .24), R.skin), 0, -.13, 0);
    const el = grp(sh, 0, -.24, 0);
    put(el, mesh(cyl(.05, .048, .22), R.skin), 0, -.1, 0);
    put(el, mesh(sph(.068), R.skin), 0, -.25, 0);
    return { sh, el, s };
  };
  you.armR = arm(-1); you.armL = arm(1);
  const neck = you.neckG = grp(up, 0, 1.04, 0);
  const head = you.head = grp(neck);
  put(head, mesh(sph(.33), R.skin));
  you.ears = [-1, 1].map(s => { const e = put(head, mesh(sph(.07), R.skin), s * .325, -.02, -.02); e.scale.set(.45, 1, .8); return e; });
  const cap = put(head, mesh(sph(.35, 0, TAU, 0, PI * .42), R.hair), 0, .02, -.04); cap.rotation.x = -.38;
  you.tufts = [[-.12, .7, .05], [.05, .9, -.08], [.17, .75, -.2]].map(([x, len, lean], i) => {
    const t = grp(head, x, .27, -.08 + i * .02);
    put(t, mesh(new THREE.CapsuleGeometry(.055, .14 * len, 6, 12), R.hair), 0, .09 * len, 0);
    t.userData.base = [lean - .35, 0, -x * 2.2];
    return t;
  });
}

// ───────── moves
const pose0 = () => ({ dx: 0, dy: 0, dz: 0, rx: 0, ry: 0, rz: 0, sx: 1, sy: 1, hx: 0, hy: 0, hz: 0, hs: 1, hsx: 1, hsy: 1, neck: 0,
  aL: { out: .12, fwd: 0, el: 0, k: 1 }, aR: { out: .12, fwd: 0, el: 0, k: 1 }, lL: { rx: 0, rz: .03 }, lR: { rx: 0, rz: .03 }, fx: {} });
const idle = (p, u) => { p.sy = 1 + .015 * Math.sin(TAU * u / 2.2); p.hz = .03 * Math.sin(TAU * u / 3.1); p.aL.out = p.aR.out = .14 + .03 * Math.sin(TAU * u / 2.2); };
const step = u => Math.floor(u * 12 + 1e-6);   // drawing index inside the move, for crayon shakes

export const MOVES = {
  idle,
  swim(p, u) {
    const w = TAU * u / 1.2;
    p.rx = .18; p.dy = .06 * Math.sin(w);
    p.aL.out = p.aR.out = .9 + .7 * Math.sin(w); p.aL.fwd = p.aR.fwd = .5 + .4 * Math.cos(w); p.aL.el = p.aR.el = -.4 * Math.max(0, Math.cos(w));
    p.lL.rx = .35 * Math.sin(w * 2.5); p.lR.rx = -.35 * Math.sin(w * 2.5); p.hx = -.12;
  },
  walk(p, u) {
    const w = TAU * u / 1.1;
    p.lL.rx = .45 * Math.sin(w); p.lR.rx = -.45 * Math.sin(w); p.aL.fwd = -.4 * Math.sin(w); p.aR.fwd = .4 * Math.sin(w);
    p.dy = .04 * Math.abs(Math.cos(w)); p.hz = .04 * Math.sin(w);
  },
  point(p, u, ctx) {
    idle(p, u); const k = back(seg(u, 0, .3), 2.2), a = (ctx.pointSide ?? 1) > 0 ? p.aL : p.aR;
    a.out = .14 + 1.25 * k; a.fwd = .55 * k; p.rz = -.05 * k * (ctx.pointSide ?? 1); p.hy = .15 * k * (ctx.pointSide ?? 1);
  },
  'what-if-boing'(p, u) {
    idle(p, u);
    const launch = bump(u, .15, .32);
    p.sy = 1 + .08 * launch; p.sx = 1 - .04 * launch; p.dy = .04 * launch;
    const j = osc(u - .78, 4, 5);   // the whole head jiggles like jelly when the brow lands
    p.hsy = 1 + .12 * j; p.hsx = 1 - .1 * j; p.hz = .05 * osc(u - .8, 3, 4);
    p.fx.boing = u;
  },
  'double-take'(p, u, ctx) {
    idle(p, u); const s = ctx.side || 1;
    p.hy = -s * .55 * (ss(seg(u, 0, .25)) - ss(seg(u, .3, .45)));
    const snap = u > .6 ? u - .6 : -1;
    if (snap >= 0) {
      p.hy += s * .3 * osc(snap, 3, 6) * (snap < .05 ? snap / .05 : 1);
      p.sy = 1 + .14 * bump(u, .6, .78) + .05 * osc(u - .78, 3, 5); p.sx = 1 - .07 * bump(u, .6, .78);
      p.hs = 1 + .16 * bump(u, .6, .82); p.dy = .14 * bump(u, .6, .82);
      p.aL.out = p.aR.out = .14 + .9 * bump(u, .6, .9);
      p.fx.zip = bump(u, .6, .9);
    }
  },
  'noodle-flail'(p, u) {
    const e = Math.min(seg(u, 0, .15), 1 - seg(u, 1.4, 1.6)), w = TAU * 3.2 * u;
    idle(p, u);
    p.aL.out = .14 + e * (1.4 + 1.1 * Math.sin(w)); p.aR.out = .14 + e * (1.4 + 1.1 * Math.sin(w + 2.1));
    p.aL.fwd = e * .6 * Math.sin(w * .7); p.aR.fwd = e * .6 * Math.cos(w * .7);
    p.aL.el = -e * (.9 + .8 * Math.sin(w + 1)); p.aR.el = -e * (.9 + .8 * Math.sin(w + 3));
    p.aL.k = p.aR.k = 1 + .45 * e;
    p.rz = .08 * e * Math.sin(w / 2); p.dy = .06 * e * Math.abs(Math.sin(w)); p.hz = -.1 * e * Math.sin(w / 2);
    p.lL.rx = .25 * e * Math.sin(w); p.lR.rx = -.25 * e * Math.sin(w);
    p.fx.flail = e;
  },
  'jelly-land'(p, u) {
    idle(p, u);
    if (u < .28) { const k = u / .28; p.dy = .9 * (1 - k * k); p.sy = 1.12; p.sx = .92; p.aL.out = p.aR.out = 1.6; p.lL.rx = -.3; p.lR.rx = .2; return; }
    const s = u - .28, v = Math.exp(-5 * s) * Math.cos(TAU * 2.6 * s);
    p.sy = 1 - .34 * v; p.sx = 1 + .3 * v; p.hsy = 1 - .1 * osc(s - .05, 3, 5); p.hsx = 1 + .08 * osc(s - .05, 3, 5);
    p.aL.out = p.aR.out = .14 + 1.2 * Math.exp(-4 * s); p.lL.rz = p.lR.rz = .03 + .3 * Math.exp(-5 * s);
    p.fx.puff = s < .45 ? s / .45 : 0;
  },
  'freeze-scream'(p, u) {
    const k = eo(seg(u, 0, .12)), rel = ss(seg(u, 1.3, 1.5)), kk = k * (1 - rel);
    p.sy = 1 + .17 * kk; p.sx = 1 - .08 * kk; p.aL.out = p.aR.out = .14 + 2.75 * kk; p.lL.rz = p.lR.rz = .03 + .22 * kk; p.hs = 1 + .08 * kk;
    if (u > .12 && u < 1.3) { const n = step(u); p.dx = (hash(n * 1.31) - .5) * .07; p.rz = (hash(n * 2.7) - .5) * .07; p.dz = (hash(n * .73) - .5) * .04; p.fx.shake = 1; }
  },
  'sneaky-tiptoe'(p, u, ctx) {
    const w = TAU * u / 2, s = ctx.side || 1;
    p.sy = .88; p.rx = .2; p.dy = .05 * Math.abs(Math.sin(w)) - .06;
    p.lL.rx = -.95 * Math.max(0, Math.sin(w)); p.lR.rx = -.95 * Math.max(0, -Math.sin(w));
    p.aL.out = p.aR.out = .3; p.aL.fwd = p.aR.fwd = 1.25; p.aL.el = p.aR.el = -1.5;
    p.dx = s * .18 * Math.sin(w / 2); p.hy = s * .35 * Math.sin(w / 2 + .6); p.ry = s * .2;
  },
  'head-spin'(p, u) {
    idle(p, u);
    p.hy = eio(seg(u, .1, .9)) * TAU * 2; p.neck = .14 * bump(u, .05, 1.0); p.sy = 1 - .05 * bump(u, .05, 1);
    p.hz = .18 * osc(u - .9, 3, 5); p.aL.out = p.aR.out = .14 + .5 * bump(u, .1, .9);
    p.fx.swirl = bump(u, .1, .9);
  },
  'rubber-snap'(p, u, ctx) {
    idle(p, u); const s = ctx.side || 1;
    let v; if (u < .55) v = ss(seg(u, 0, .55)); else v = Math.exp(-4.5 * (u - .55)) * Math.cos(TAU * 2.4 * (u - .55));
    p.sx = 1 + .5 * v; p.sy = 1 - .2 * v; p.dx = -s * .3 * v; p.rz = s * .25 * v;
    (s > 0 ? p.aR : p.aL).out = .14 + 1.3 * Math.max(0, v); p.hz = s * .15 * v;
    if (u >= .55) p.fx.zip = bump(u, .55, .85);
  },
  'faint-bounce'(p, u, ctx) {
    idle(p, u); const s = ctx.side || 1;
    if (u < .35) { p.rz = .12 * Math.sin(TAU * 2 * u); p.hz = .15 * Math.sin(TAU * 2 * u + 1); return; }
    const k = ei(seg(u, .35, .6));
    p.dy = -.55 * k; p.rz = s * .45 * k; p.lL.rx = p.lR.rx = -1.25 * k; p.lL.rz = p.lR.rz = .03 + .35 * k;
    p.aL.out = p.aR.out = .14 + 1.1 * k; p.hz = s * .2 * k;
    if (u > .6) { const t = u - .6; p.dy += .26 * Math.abs(Math.sin(TAU * 1.4 * t)) * Math.exp(-2.6 * t); p.sy = 1 - .12 * Math.exp(-6 * t) * Math.abs(Math.cos(TAU * 1.4 * t)); p.fx.puff = t < .4 ? t / .4 : 0; }
  },
  'victory-dance'(p, u) {
    const h = Math.abs(Math.sin(PI * 2.5 * u)), w = TAU * 1.25 * u;
    p.dy = .14 * h; p.sy = 1 + .06 * h - .1 * Math.pow(1 - h, 6); p.sx = 1 + .05 * Math.pow(1 - h, 6);
    p.aL.out = 1.6 + 1.0 * Math.sin(w); p.aR.out = 1.6 - 1.0 * Math.sin(w); p.aL.el = p.aR.el = -.3;
    p.rz = .12 * Math.sin(w); p.hz = -.1 * Math.sin(w); p.lL.rx = -.3 * Math.max(0, Math.sin(w)); p.lR.rx = -.3 * Math.max(0, -Math.sin(w));
    p.fx.sparkle = 1;
  },
  'spit-take'(p, u) {
    idle(p, u);
    const k = ss(seg(u, 0, .4)), j = eo(seg(u, .4, .55)), r = ss(seg(u, 1.05, 1.45));
    p.rx = (-.2 * k + .48 * j) * (1 - r); p.hs = 1 + .1 * k * (1 - j); p.sy = 1 + .05 * k + .04 * j * (1 - r);
    p.aL.out = p.aR.out = .14 + .5 * j * (1 - r); p.aL.fwd = p.aR.fwd = -.4 * j * (1 - r);
    p.fx.cheeks = k * (1 - j); p.fx.spit = u > .42 && u < 1.25 ? (u - .42) / .83 : 0;
  },
};

// Pose for a beat at beat-local time u. Once moves settle back to idle after their duration.
export function poseFor(mv, u, ctx) {
  const M = K.cat.moves[mv]; const p = pose0();
  if (M.loop) { MOVES[mv](p, u, ctx); return p; }   // loop moves are periodic in u
  if (u <= M.dur) { MOVES[mv](p, u, ctx); return p; }
  const a = pose0(); MOVES[mv](a, M.dur, ctx); const b = pose0(); idle(b, u); const k = ss(seg(u, M.dur, M.dur + .3));
  return mix(a, b, k);
}
function mix(a, b, k) {
  const o = pose0(); const L = (x, y) => x + (y - x) * k;
  for (const key of Object.keys(o)) { if (typeof o[key] === 'number') o[key] = L(a[key], b[key]); }
  for (const key of ['aL', 'aR']) for (const f of ['out', 'fwd', 'el', 'k']) o[key][f] = L(a[key][f], b[key][f]);
  for (const key of ['lL', 'lR']) for (const f of ['rx', 'rz']) o[key][f] = L(a[key][f], b[key][f]);
  return o;
}

// Apply: rest placement (head centre at hp, facing) + pose
export function applyYou(hp, facing, p, mods, tq) {
  const r = you.root; r.position.set(hp.x, hp.y - HEAD_Y, hp.z); r.rotation.set(0, facing, 0);
  you.sq.scale.set(p.sx, p.sy, (p.sx + 1) / 2);
  you.body.position.set(p.dx, p.dy, p.dz); you.body.rotation.set(p.rx, p.ry, p.rz);
  const arm = (a, q) => { a.sh.rotation.set(-q.fwd, 0, a.s * q.out); a.sh.scale.set(1, q.k, 1); a.el.rotation.set(q.el, 0, 0); };
  arm(you.armL, p.aL); arm(you.armR, p.aR);
  you.legs[0].rotation.set(p.lR.rx, 0, -p.lR.rz); you.legs[1].rotation.set(p.lL.rx, 0, p.lL.rz);
  you.neckG.position.y = 1.04 + p.neck;
  you.head.rotation.set(p.hx, p.hy, p.hz, 'YXZ'); you.head.scale.set(p.hs * p.hsx, p.hs * p.hsy, p.hs * p.hsx);
  for (const e of you.ears) e.scale.set(mods.includes('big-ears') ? 1 : .45, mods.includes('big-ears') ? 2.1 : 1, mods.includes('big-ears') ? 1.6 : .8);
  you.tufts.forEach((t, i) => { const b = t.userData.base; t.rotation.set(b[0] + .1 * Math.sin(tq * 2.1 + i), .15 * Math.sin(tq * 1.3 + t.position.x * 9), b[2] + .08 * Math.sin(tq * 1.7 + i * 2)); });
}

// ───────── 2D face. Points on the head sphere, projected; features are skipped when the face turns away.
function headGeo() {
  const h = you.head; const c = prL(h, 0, 0, 0), top = prL(h, 0, HEAD_R, 0);
  const r = Math.hypot(top[0] - c[0], top[1] - c[1]);
  const fw = new THREE.Vector3(0, 0, 1).transformDirection(h.matrixWorld), toCam = K.cam.position.clone().sub(new THREE.Vector3().setFromMatrixPosition(h.matrixWorld)).normalize();
  const onSph = (dx, dy) => { const z = Math.sqrt(Math.max(0, HEAD_R * HEAD_R - dx * dx - dy * dy)); return prL(h, dx, dy, z + .004); };
  return { c, r, onSph, front: fw.dot(toCam) };
}
export function headScreen() { const g = headGeo(); return { x: g.c[0], y: g.c[1], r: g.r }; }

const EX = {   // eyes, brows [lift, inner tilt] per side (s = -1 screen left, 1 right), mouth, extras
  'neutral':         { eyes: 'dot', brows: [[0, 0], [0, 0]], mouth: 'smile', cheeks: 1 },
  'eyes-pop':        { eyes: 'pop', pupil: .045, R: .245, brows: [[.08, .02], [.08, .02]], mouth: 'o' },
  'jaw-drop':        { eyes: 'pop', pupil: .04, R: .25, brows: [[.11, .02], [.11, .02]], mouth: 'jaw' },
  'dizzy':           { eyes: 'spiral', brows: [[.03, .03], [.01, -.02]], mouth: 'wobble', fx: 'orbit' },
  'cross-eyed':      { eyes: 'cross', brows: [[.06, -.02], [-.01, .03]], mouth: 'tongue' },
  'smug':            { eyes: 'side', brows: [[-.01, 0], [.09, -.02]], mouth: 'smirk', cheeks: 1 },
  'wobbly-lip':      { eyes: 'teary', brows: [[.03, .06], [.03, .06]], mouth: 'quiver', fx: 'tears' },
  'steam-ears':      { eyes: 'angry', brows: [[-.02, -.07], [-.02, -.07]], mouth: 'gritted', fx: 'steam' },
  'sweat-sprinkler': { eyes: 'pop', pupil: .03, R: .17, brows: [[.06, .05], [.06, .05]], mouth: 'nervous', fx: 'sweat' },
  'starry-eyed':     { eyes: 'star', brows: [[.07, .02], [.07, .02]], mouth: 'open', fx: 'sparkle', cheeks: 1 },
  'suspicious':      { eyes: 'sus', brows: [[-.04, -.04], [.1, .01]], mouth: 'flat' },
  'big-grin':        { eyes: 'happy', brows: [[.06, 0], [.06, 0]], mouth: 'grin', cheeks: 2 },
  'teeth-chatter':   { eyes: 'pop', pupil: .035, R: .16, brows: [[.05, .06], [.05, .06]], mouth: 'chatter', fx: 'shiver' },
  'puffer-cheeks':   { eyes: 'shut', brows: [[.02, -.03], [.02, -.03]], mouth: 'purse', fx: 'cheeks' },
};
export const EXPRESSIONS = Object.keys(EX);

export function face(ex, tq, extra = {}) {
  const L = K.LY.ch[1], L0 = K.LY.ch[0], E = EX[ex]; const G = headGeo(); const { r, onSph } = G;
  if (G.front < .15) return G;   // the back of the head is to us
  const lw = Math.max(4, r * .035), n = Math.floor(tq * 12 + 1e-6);
  const ln = (pts, o = {}) => C.line(L, pts, { col: P.line, w: lw, p: .95, closed: false, seed: 61, ...o });
  const white = (pts, seed) => { erase(L0, pts, false); erase(L, pts, false); ln(pts, { seed, closed: true }); };
  const eyeAt = s => onSph(s * .115, .03);
  // eyes
  for (const s of [-1, 1]) {
    const [x, y] = eyeAt(s), sd = 31 + s;
    switch (E.eyes) {
      case 'dot': C.dab(L, x, y, r * .085, { col: P.line, p: .97, seed: sd, gap: 3, w: 4, sq: 1.25 }); break;
      case 'pop': case 'cross': case 'teary': {
        const R0 = r * (E.R ?? (E.eyes === 'teary' ? .2 : .19)); white(C.handCircle(x, y - R0 * .2, R0, sd, 0, 26), sd);
        const pr = r * (E.eyes === 'teary' ? .1 : (E.pupil ?? .06)), px = E.eyes === 'cross' ? x - s * R0 * .5 : x, py = y - R0 * .2 + (E.eyes === 'teary' ? R0 * .2 : 0);
        C.dab(L, px, py, pr, { col: P.line, p: 1, seed: sd + 5, gap: 2.5, w: 3.5 });
        if (E.eyes === 'teary') { erase(L, C.handCircle(px - pr * .35, py - pr * .4, pr * .35, sd, 0, 10), false); C.line(L, C.ellipse(x, y + R0 * .78, R0 * .7, R0 * .18, 12, .2, PI - .2), { col: P.deep, w: r * .05, p: .9, seed: sd + 9, closed: false }); }
        break; }
      case 'spiral': { const pts = []; const a0 = tq * 7 * s; for (let i = 0; i <= 40; i++) { const u = i / 40, a = a0 + u * TAU * 2.4; pts.push([x + Math.cos(a) * r * .18 * u, y + Math.sin(a) * r * .18 * u]); } ln(pts, { seed: sd }); break; }
      case 'side': {
        const R0 = r * .16; const pts = C.ellipse(x, y, R0, R0 * .62, 20); white(pts, sd);
        C.dab(L, x + R0 * .55, y + R0 * .1, r * .055, { col: P.line, p: 1, seed: sd + 5, gap: 2.5, w: 3.5 });
        ln([[x - R0 * 1.1, y - R0 * .1 + s * R0 * .05], [x + R0 * 1.1, y - R0 * .2 - s * R0 * .05]], { w: lw * 1.6, seed: sd + 7 });
        break; }
      case 'angry': ln([[x - r * .13, y - s * r * .05], [x + r * .13, y + s * r * .05]].map(([a, b]) => [a, b]), { w: lw * 1.7, seed: sd }); C.dab(L, x, y + r * .03, r * .05, { col: P.line, p: 1, seed: sd + 3 }); break;
      case 'sus': if (s < 0) ln([[x - r * .13, y + r * .01], [x, y + r * .03], [x + r * .13, y + r * .01]], { w: lw * 1.7, seed: sd });
                  else { const R0 = r * .19; white(C.handCircle(x, y - R0 * .2, R0, sd, 0, 26), sd); C.dab(L, x - R0 * .45, y - R0 * .2, r * .055, { col: P.line, p: 1, seed: sd + 5 }); } break;
      case 'star': { const k = 1 + .12 * Math.sin(tq * 9 + s); const st = star(x, y, r * .19 * k, tq * .8 * s); C.fill(L, st, { col: P.lemon, p: 1, gap: 3, w: 5, over: 1, seed: sd }); ln([...st, st[0]], { seed: sd + 2, w: lw * .8 }); break; }
      case 'happy': ln(C.ellipse(x, y + r * .04, r * .12, r * .1, 12, PI + .2, TAU - .2), { w: lw * 1.6, seed: sd }); break;
      case 'shut': ln([[x - s * r * .13, y - r * .07], [x + s * r * .06, y], [x - s * r * .13, y + r * .07]], { w: lw * 1.6, seed: sd }); break;
    }
  }
  // brows (the boing brow is drawn by the opener)
  for (const s of [-1, 1]) {
    if (extra.boing != null && s === 1 && extra.boing > .15 && extra.boing < 1.15) continue;
    const [lift, tilt] = E.brows[s < 0 ? 0 : 1];
    const a = onSph(s * .05, .12 + lift * .35 + tilt), b = onSph(s * .2, .11 + lift * .35 - tilt * .4);
    ln([a, b], { col: P.earth, w: Math.max(6, r * .06), p: .95, seed: 71 + s });
  }
  // cheeks
  if (E.cheeks) for (const s of [-1, 1]) { const [cx, cy] = onSph(s * .19, -.08); C.dab(L, cx, cy, r * (E.cheeks > 1 ? .13 : .1), { col: P.rose, p: E.cheeks > 1 ? .7 : .55, seed: 51 + s, sq: .7 }); }
  // mouth
  const [mx, my] = onSph(0, -.15), mw = r * .13;
  switch (E.mouth) {
    case 'smile': ln(C.ellipse(mx, my - r * .04, mw, r * .07, 14, .35, PI - .35)); break;
    case 'o': { const pts = C.ellipse(mx, my + r * .02, r * .07, r * .09, 16); C.fill(L, pts, { col: P.line, p: .95, gap: 3, w: 4, over: 1, seed: 66 }); ln(pts, { closed: true }); break; }
    case 'jaw': {   // the mouth falls past the chin: a long dark oval with a rose tongue at the bottom
      const drop_ = r * (.75 + .06 * Math.sin(tq * 5)), pts = C.ellipse(mx, my + drop_ * .5, r * .22, drop_ * .55 + r * .06, 28);
      C.fill(L, pts, { col: P.line, p: .95, gap: 3.5, w: 5, over: 1, seed: 67 });
      C.dab(L, mx, my + drop_ * .9, r * .11, { col: P.rose, p: 1, seed: 68, sq: .55 }); ln(pts, { closed: true }); break; }
    case 'wobble': case 'quiver': {
      const pts = []; const sad = E.mouth === 'quiver'; for (let i = 0; i <= 16; i++) { const u = i / 16, x = mx - mw + 2 * mw * u; pts.push([x, my + (sad ? -Math.sin(PI * u) * r * .06 : 0) + Math.sin(u * TAU * 2 + n * 1.7) * r * (sad ? .025 : .03)]); }
      ln(pts, { seed: 62 + (n % 3) }); break; }
    case 'tongue': ln(C.ellipse(mx, my - r * .04, mw, r * .07, 14, .35, PI - .35)); C.dab(L, mx + r * .05, my + r * .07, r * .07, { col: P.rose, p: 1, seed: 69, sq: 1.2 }); ln(C.ellipse(mx + r * .05, my + r * .07, r * .07, r * .085, 14, -.2, PI + .2), { w: lw * .8 }); break;
    case 'smirk': ln([[mx - mw * .8, my], [mx + mw * .2, my + r * .02], [mx + mw * .9, my - r * .07]]); break;
    case 'flat': ln([[mx - mw * .2, my + r * .01], [mx + mw * .9, my - r * .02]], { w: lw * 1.2 }); break;
    case 'gritted': case 'nervous': case 'chatter': {
      const ww = r * (E.mouth === 'nervous' ? .22 : .17), hh = r * (E.mouth === 'nervous' ? .07 : .1), jy = E.mouth === 'chatter' ? (n % 2 ? -1 : 1) * r * .03 : 0;
      const box = [[mx - ww, my - hh + jy], [mx + ww, my - hh + jy - (E.mouth === 'nervous' ? r * .02 : 0)], [mx + ww, my + hh + jy], [mx - ww, my + hh + jy]];
      white(box, 63); ln([[mx - ww, my + jy], [mx + ww, my + jy]], { w: lw * .7 });
      for (let k = 1; k < 5; k++) { const x = mx - ww + 2 * ww * k / 5; ln([[x, my - hh + jy], [x, my + hh + jy]], { w: lw * .6, seed: 64 + k }); }
      break; }
    case 'open': { const pts = [...C.ellipse(mx, my - r * .04, r * .14, r * .13, 16, 0, PI)]; C.fill(L, pts, { col: P.line, p: .95, gap: 3, w: 4, over: 1, seed: 66 }); C.dab(L, mx, my + r * .05, r * .06, { col: P.rose, p: 1, seed: 70, sq: .6 }); ln([...pts, pts[0]]); break; }
    case 'grin': {   // a huge D: paper teeth, a line between them, a rose tongue
      const ww = r * .24, pts = [[mx - ww, my - r * .08], ...C.ellipse(mx, my - r * .08, ww, r * .22, 18, 0, PI).reverse().reverse()];
      white([...C.ellipse(mx, my - r * .08, ww, r * .22, 18, 0, PI), [mx - ww, my - r * .08]], 63);
      C.dab(L, mx, my + r * .07, r * .08, { col: P.rose, p: 1, seed: 70, sq: .6 }); ln([[mx - ww * .95, my - r * .01], [mx + ww * .95, my - r * .01]], { w: lw * .7 });
      break; }
    case 'purse': C.dab(L, mx, my, r * .04, { col: P.line, p: 1, seed: 66 }); ln(C.handCircle(mx, my, r * .055, 3, 0, 12), { w: lw * .8 }); break;
  }
  // comedy doodles around the head (kept out of the band and off the callout target)
  const fx = E.fx, c = G.c, ok = (x, y, rr = 0) => !inBand(y) && !(extra.avoid && Math.hypot(x - extra.avoid[0], y - extra.avoid[1]) < extra.avoid[2] + rr);
  if (fx === 'orbit') for (let i = 0; i < 3; i++) { const a = tq * 4 + i * TAU / 3, x = c[0] + Math.cos(a) * r * 1.15, y = c[1] - r * 1.05 + Math.sin(a) * r * .3; if (!ok(x, y, r * .15)) continue; const st = star(x, y, r * .14, a); C.fill(L, st, { col: P.lemon, p: 1, gap: 3, w: 5, over: 1, seed: 90 + i }); ln([...st, st[0]], { seed: 93 + i, w: lw * .8 }); }
  if (fx === 'tears') for (const s of [-1, 1]) { const [x, y] = eyeAt(s), ph = (tq * 1.6 + (s > 0 ? .5 : 0)) % 1, ty = y + r * (.25 + .55 * ph); if (ok(x, ty)) { const d = drop(x + s * r * .12, ty, r * .055, -PI / 2); C.fill(L, d, { col: P.deep, p: 1, gap: 3, w: 4, over: 1, seed: 95 + s }); } }
  if (fx === 'steam') for (const s of [-1, 1]) for (let i = 0; i < 3; i++) { const ph = (tq * 1.7 + i / 3 + (s > 0 ? .17 : 0)) % 1, x = c[0] + s * r * (1.1 + .55 * ph), y = c[1] - r * (.05 + .7 * ph), rr = r * (.1 + .2 * ph); if (ok(x, y, rr)) bubble(L, x, y, rr, 100 + i + s * 7); }
  if (fx === 'sweat') { const sweep = Math.sin(tq * 5) * .9; for (let i = 0; i < 7; i++) { const ph = (tq * 2.2 + i / 7) % 1, a = -PI / 2 + sweep + (i % 2 ? .5 : -.5) * (1 - ph * .3), dd = r * (1.05 + .9 * ph), x = c[0] + Math.cos(a) * dd, y = c[1] - r * .2 + Math.sin(a) * dd + ph * ph * r * 1.1; if (!ok(x, y, r * .1)) continue; const d = drop(x, y, r * .07, a + PI); C.fill(L, d, { col: P.deep, p: 1, gap: 3, w: 4, over: 1, seed: 110 + i }); } }
  if (fx === 'sparkle') for (let i = 0; i < 3; i++) { const a = i * 2.1 + .5, x = c[0] + Math.cos(a) * r * 1.2, y = c[1] - r * .4 + Math.sin(a) * r * .9, k = .5 + .5 * Math.sin(tq * 8 + i * 2); if (ok(x, y)) C.line(L, star(x, y, r * .16 * k, 0, .2, 4), { col: P.lemon, w: lw, p: 1, seed: 120 + i, closed: false }); }
  if (fx === 'shiver') for (const s of [-1, 1]) for (let i = 0; i < 3; i++) { const x = c[0] + s * r * (1.2 + i * .14) + (n % 2 ? 3 : -3), y = c[1] + (i - 1) * r * .25; if (ok(x, y)) ln([[x, y - r * .12], [x, y + r * .12]], { seed: 130 + i + s }); }
  if (fx === 'cheeks' || extra.cheeks > .05) {
    const k = fx === 'cheeks' ? 1 + .05 * Math.sin(tq * 6) : extra.cheeks;
    for (const s of [-1, 1]) { const x = c[0] + s * r * .62 * k, y = c[1] + r * .18, rr = r * .38 * k, pts = C.handCircle(x, y, rr, 140 + s, 0, 26); C.fill(L, pts, { col: P.cream, p: .8, gap: 6, w: 8, over: 1, seed: 141 + s }); C.dab(L, x, y, rr * .4, { col: P.rose, p: .6, seed: 143 + s, sq: .7 }); ln(pts, { seed: 145 + s, closed: true }); }
    if (fx === 'cheeks') C.dab(L, mx, my, r * .045, { col: P.line, p: 1, seed: 66 });
  }
  return G;
}

// ───────── the signature opener: one eyebrow shoots up on a spring, curls into a "?", boings back
export function boingBrow(u) {
  if (u <= .15 || u >= 1.15) return;
  const L = K.LY.ann, G = headGeo(); if (G.front < .15) return; const { r, onSph } = G;   // on the marks layer: blank-paper holes never cut it
  const a = onSph(.05, .125), b = onSph(.2, .115), base = [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2];
  let h; if (u < .32) h = 1.18 * back(seg(u, .15, .32), 2.4); else if (u < .76) h = 1.18 + .05 * Math.sin((u - .32) * 18) * Math.exp(-(u - .32) * 4); else h = 1.18 * (1 - spring(u - .76, 9, .3));
  const lift = h * r * 1.5, m = clamp((h - .45) / .5), top = [base[0] + r * .05 * h, base[1] - lift];
  // the spring: a zigzag coil from the brow's place on the face to the flying brow
  if (lift > r * .08) { const pts = [], nC = 8; for (let i = 0; i <= nC * 2; i++) { const v = i / (nC * 2); pts.push([base[0] + (top[0] - base[0]) * v + (i % 2 ? 1 : -1) * r * .13 * (i && i < nC * 2 ? 1 : 0), base[1] + (top[1] - base[1]) * v]); } C.line(L, pts, { col: P.earth, w: Math.max(5, r * .035), p: .95, seed: 77, closed: false, taper: .05 }); }
  // the brow: a flat stroke that bends into a question mark at the top
  const bw = r * .34, Q = r * .36, flat = [], q = [];
  for (let i = 0; i <= 20; i++) { const v = i / 20; flat.push([top[0] - bw / 2 + bw * v, top[1] - (v - .5) * r * .03]); }
  for (let i = 0; i <= 20; i++) { const v = i / 20; if (v < .72) { const ang = PI * 1.05 - v / .72 * PI * 1.55; q.push([top[0] + Math.cos(ang) * Q, top[1] - Q * 1.5 - Math.sin(ang) * Q]); } else { const w = (v - .72) / .28, s0 = q[q.length - 1] || [top[0], top[1]]; q.push([s0[0] + (top[0] - s0[0]) * w * .25, s0[1] + (top[1] - Q * .35 - s0[1]) * w]); } }
  const pts = flat.map((p, i) => [p[0] + (q[i][0] - p[0]) * m, p[1] + (q[i][1] - p[1]) * m]);
  C.line(L, pts, { col: P.earth, w: Math.max(10, r * .11), p: 1, seed: 78, closed: false, taper: .2 });
  if (m > .8) C.dab(L, top[0], top[1] + Q * .3, r * .09, { col: P.earth, p: 1, seed: 79 });
  if (u > .3 && u < .5) for (let i = -1; i <= 1; i++) { const a0 = -PI / 2 + i * .55; C.line(L, [[top[0] + Math.cos(a0) * r * .55, top[1] - Q * 1.5 + Math.sin(a0) * r * .55], [top[0] + Math.cos(a0) * r * .8, top[1] - Q * 1.5 + Math.sin(a0) * r * .8]], { col: P.line, w: Math.max(4, r * .03), p: .9, seed: 80 + i, closed: false }); }
}

// ───────── move doodles: motion lines, impact puffs, spit spray (never in the band, never on the callout target)
export function moveFx(fx, tq, avoid, side = 1) {
  const L = K.LY.fg[1], G = headGeo(), { c, r } = G, lw = Math.max(4, r * .035);
  const ok = (x, y, rr = 0) => !inBand(y) && x > -50 && x < W + 50 && !(avoid && Math.hypot(x - avoid[0], y - avoid[1]) < avoid[2] + rr);
  const ln = (pts, seed) => C.line(L, pts, { col: P.line, w: lw, p: .9, seed, closed: false });
  if (fx.zip > .05) for (const s of [-1, 1]) for (let i = 0; i < 3; i++) { const x = c[0] + s * r * (1.25 + i * .08), y = c[1] + (i - 1) * r * .35; if (ok(x, y)) ln([[x, y], [x + s * r * .4 * fx.zip, y]], 150 + i + s * 5); }
  if (fx.swirl > .05) for (let i = 0; i < 2; i++) { const pts = C.ellipse(c[0], c[1] - r * .1, r * (1.25 + i * .15), r * (.45 + i * .1), 16, tq * 9 + i * PI, tq * 9 + i * PI + 1.6); if (pts.every(([x, y]) => ok(x, y))) ln(pts, 160 + i); }
  if (fx.shake) for (const s of [-1, 1]) for (let i = 0; i < 2; i++) { const x = c[0] + s * r * (1.4 + i * .2), y = c[1] + r * (.6 + i * .3) + (Math.floor(tq * 12) % 2 ? 5 : -5); if (ok(x, y)) ln(C.ellipse(x, y, r * .25, r * .5, 8, s > 0 ? -.8 : PI - .8, s > 0 ? .8 : PI + .8), 170 + i + s); }
  if (fx.flail > .3) for (const s of [-1, 1]) { const x = c[0] + s * r * 2.1, y = c[1] + r * 1.4; if (ok(x, y)) ln(C.ellipse(x, y, r * .7, r * .6, 10, s > 0 ? -1.4 : PI - 1.0, s > 0 ? -.2 : PI + .2), 175 + s); }
  if (fx.puff > 0) { const feet = prL(you.root, 0, 0, 0); for (const s of [-1, 1]) for (let i = 0; i < 3; i++) { const x = feet[0] + s * r * (.9 + i * .5 + fx.puff * .6), y = feet[1] - r * (.1 + i * .22 * fx.puff); if (ok(x, y)) bubble(L, x, y, r * (.16 + .08 * i) * (1 - fx.puff * .4), 180 + i + s * 4); } }
  if (fx.sparkle) for (let i = 0; i < 2; i++) { const a = tq * 3 + i * PI, x = c[0] + Math.cos(a) * r * 2, y = c[1] + r * .5 + Math.sin(a) * r * .5, k = .5 + .5 * Math.sin(tq * 10 + i); if (ok(x, y)) C.line(L, star(x, y, r * .2 * k, 0, .2, 4), { col: P.lemon, w: lw, p: 1, seed: 190 + i, closed: false }); }
  if (fx.spit > 0) {   // a cone of bubbles bursting from the mouth toward the camera side
    const m = G.onSph(0, -.15);
    for (let i = 0; i < 14; i++) { const ph = clamp(fx.spit * 1.3 - hash(i * 3.1) * .3); if (ph <= 0) continue; const a = side * (.25 + 1.1 * (hash(i * 7.7) - .5)) + (side > 0 ? 0 : PI), dd = r * (.3 + 2.6 * ph * (.6 + .4 * hash(i))), x = m[0] + Math.cos(a) * dd, y = m[1] + Math.sin(a) * dd + ph * ph * r * .9, rr = r * (.05 + .09 * hash(i * 1.9)) * (1 + ph); if (ok(x, y, rr)) bubble(L, x, y, rr, 200 + i, P.deep); }
  }
}

// Gills (a body mod): three deep slits on each side of the neck, trimmed to the visible neck; returns the visible set's centre
export function gills() {
  const L = K.LY.ch[1], nk = you.neckM, nR = R.neck; let best = null;
  for (const side of [-1, 1]) {
    const a0 = side * 1.28, segs = [];
    for (let k = -1; k <= 1; k++) {
      const a = a0 + k * .5, pts = [];
      for (let i = 0; i <= 16; i++) { const u = i / 16, y = -.15 + .4 * u, aa = a + .05 * Math.sin(PI * u) * side; pts.push(prL(nk, .122 * Math.sin(aa), y, .122 * Math.cos(aa))); }
      const seen = pts.map(p => idAt(p[0], p[1]) === nR); let run = null, cur = null;
      seen.forEach((ok, i) => { if (ok) { cur = cur || [i, i]; cur[1] = i; if (!run || cur[1] - cur[0] > run[1] - run[0]) run = [...cur]; } else cur = null; });
      if (run && run[1] - run[0] >= 6) segs.push(pts.slice(run[0], run[1] + 1));
    }
    if (!segs.length) continue;
    const w = Math.max(10, headScreen().r * .17);
    segs.forEach((pts, i) => { const ln = pts.map(p => [p[0], p[1]]); C.line(L, ln, { col: P.line, w: w * 1.7, p: 1, seed: 800 + i + side * 10, closed: false, taper: .18 }); C.line(L, ln, { col: P.plumDeep, w, p: 1, seed: 840 + i + side * 10, closed: false, taper: .16 }); });
    const all = segs.flat(); const cx = all.reduce((s, p) => s + p[0], 0) / all.length, cy = all.reduce((s, p) => s + p[1], 0) / all.length;
    const rad = Math.max(...all.map(p => Math.hypot(p[0] - cx, p[1] - cy)));
    if (!best || segs.length > best.n) best = { x: cx, y: cy, r: rad, n: segs.length };
  }
  return best;
}

// Screen point of a you.* callout target (projected from the 3D model)
export function youTarget(name) {
  const h = you.head, up = you.up;
  switch (name) {
    case 'you.head': return [...prL(h, 0, 0, 0).slice(0, 2), headScreen().r * 1.05];
    case 'you.eyes': { const a = prL(h, -.115, .03, .3), b = prL(h, .115, .03, .3); return [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2, Math.hypot(a[0] - b[0], a[1] - b[1]) * .85]; }
    case 'you.ears': { const r = headScreen().r; const a = prL(h, .33, -.02, 0); return [a[0], a[1], r * .32]; }
    case 'you.mouth': { const a = prL(h, 0, -.15, .3); return [a[0], a[1], headScreen().r * .3]; }
    case 'you.hair': { const a = prL(h, 0, .3, 0); return [a[0], a[1], headScreen().r * .7]; }
    case 'you.neck': case 'you.gills': { const a = prL(you.neckM, 0, .03, 0); return [a[0], a[1], headScreen().r * .45]; }
    case 'you.chest': { const a = prL(up, 0, .35, .2); return [a[0], a[1], headScreen().r * .6]; }
    case 'you.belly': { const a = prL(up, 0, .1, .22); return [a[0], a[1], headScreen().r * .55]; }
    case 'you.arm': { const a = prL(you.armL.el, 0, -.05, 0); return [a[0], a[1], headScreen().r * .4]; }
    case 'you.legs': { const a = prL(you.legs[1], -.1, -.25, 0); return [a[0], a[1], headScreen().r * .6]; }
  }
  return null;
}

// ───────── Stub, the sidekick: a little blue crayon with a paper wrapper, a worn tip, stubby legs
export let stub;
export const STUB_H = .5;
export function buildStub(scene) {
  const root = grp(scene), body = grp(root);
  put(body, mesh(cyl(.09, .09, .22, 18), R.stub), 0, .2, 0);
  put(body, mesh(cyl(.092, .092, .16, 18), R.stubW), 0, .36, 0);   // the paper wrapper: white, so outline only
  const tip = put(body, mesh(new THREE.ConeGeometry(.09, .12, 18), R.stub), 0, .5, 0); tip.scale.set(1, 1, 1);
  const legs = [-1, 1].map(s => { const l = grp(body, s * .045, .1, 0); put(l, mesh(cyl(.022, .022, .1, 8), R.stubLeg), 0, -.05, 0); put(l, mesh(sph(.032), R.stubLeg), 0, -.1, .02).scale.set(1, .6, 1.5); return l; });
  stub = { root, body, legs, tip };
}
export function poseStub(pos, mood, u) {
  stub.root.position.copy(pos); stub.root.position.y -= STUB_H / 2; stub.root.rotation.set(0, 0, 0);
  const b = stub.body; b.position.set(0, 0, 0); b.rotation.set(0, 0, 0); b.scale.set(1, 1, 1); stub.legs.forEach(l => l.rotation.set(0, 0, 0));
  switch (mood) {
    case 'unimpressed': stub.legs[1].rotation.x = -.5 * Math.max(0, Math.sin(u * 14)); break;
    case 'panic': { const a = u * 9; b.position.set(Math.cos(a) * .12, .05 * Math.abs(Math.sin(u * 18)), Math.sin(a) * .06); b.rotation.set(0, 0, .2 * Math.sin(u * 18)); stub.legs[0].rotation.x = .8 * Math.sin(u * 30); stub.legs[1].rotation.x = -.8 * Math.sin(u * 30); break; }
    case 'shocked': { const k = back(seg(u, 0, .25), 3); b.scale.set(1 - .12 * k, 1 + .3 * k, 1 - .12 * k); break; }
    case 'cheer': { const h = Math.abs(Math.sin(u * 8)); b.position.y = .12 * h; b.scale.set(1 + .08 * (1 - h), 1 - .08 * (1 - h), 1); break; }
    case 'sleepy': b.rotation.z = .25 + .04 * Math.sin(u * 2); break;
    default: b.scale.y = 1 + .02 * Math.sin(u * 3);
  }
}
export function stubFace(mood, tq, u) {
  const L = K.LY.ch[1], w = stub.body;
  const c = prL(w, 0, .37, .092), e = prL(w, 0, .37 + .05, .092), r = Math.hypot(e[0] - c[0], e[1] - c[1]) / .05 * .09;
  const lw = Math.max(3.5, r * .07), ln = (pts, o = {}) => C.line(L, pts, { col: P.line, w: lw, p: .95, closed: false, seed: 300, ...o });
  const eyes = [-1, 1].map(s => prL(w, s * .035, .385, .088));
  const blink = Math.floor(tq * 12) % 40 === 0;
  for (const [i, [x, y]] of eyes.entries()) {
    if (mood === 'sleepy' || blink) ln([[x - r * .15, y], [x + r * .15, y]], { seed: 301 + i });
    else if (mood === 'unimpressed') { C.dab(L, x, y + r * .05, r * .1, { col: P.line, p: 1, seed: 303 + i }); ln([[x - r * .2, y - r * .02], [x + r * .2, y - r * .02]], { seed: 305 + i, w: lw * 1.3 }); }
    else if (mood === 'panic' || mood === 'shocked') { bubble(L, x, y, r * .2, 307 + i); C.dab(L, x, y, r * .05, { col: P.line, p: 1, seed: 309 + i }); }
    else if (mood === 'cheer') ln(C.ellipse(x, y + r * .04, r * .14, r * .12, 10, PI + .2, TAU - .2), { seed: 311 + i });
    else C.dab(L, x, y, r * .1, { col: P.line, p: 1, seed: 313 + i, sq: 1.3 });
  }
  const m = prL(w, 0, .33, .092);
  if (mood === 'panic' || mood === 'shocked') { const pts = C.ellipse(m[0], m[1], r * .1, r * .13, 12); C.fill(L, pts, { col: P.line, p: .95, gap: 3, w: 4, seed: 320 }); }
  else if (mood === 'cheer') ln(C.ellipse(m[0], m[1] - r * .05, r * .18, r * .12, 10, .3, PI - .3));
  else ln([[m[0] - r * .12, m[1]], [m[0] + r * .12, m[1]]]);
  const top = prL(w, 0, .6, 0);
  if (mood === 'sleepy') for (let i = 0; i < 3; i++) { const ph = (tq * .7 + i / 3) % 1; if (!inBand(top[1] - ph * r * 2)) C.text(K.LY.ch[1], 'z', top[0] + r * (.5 + ph * 1.2), top[1] - ph * r * 2.2, { size: Math.max(28, r * (.5 + ph * .5)), col: P.line, p: .9, seed: 330 + i, stroke: 2 }); }
  if (mood === 'panic') for (let i = 0; i < 4; i++) { const ph = (tq * 2.5 + i / 4) % 1, a = -PI / 2 + (i % 2 ? .8 : -.8), x = top[0] + Math.cos(a) * r * (.6 + ph * 1.2), y = top[1] + Math.sin(a) * r * (.6 + ph) + ph * ph * r; if (!inBand(y)) C.fill(L, drop(x, y, r * .1, a + PI), { col: P.deep, p: 1, gap: 3, w: 4, seed: 340 + i }); }
  if (mood === 'shocked' && u < 1) for (let i = -1; i <= 1; i++) { const a0 = -PI / 2 + i * .5; ln([[top[0] + Math.cos(a0) * r * .5, top[1] + Math.sin(a0) * r * .5], [top[0] + Math.cos(a0) * r * .85, top[1] + Math.sin(a0) * r * .85]], { seed: 350 + i }); }
  return [c[0], c[1], r * 2.4];
}
