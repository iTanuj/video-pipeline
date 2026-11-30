// Settings (7 sets with variants, plus blank paper) and 20 props, all three.js primitives traced into crayon by the engine.
// Every region is one drawing recipe; variants recolour regions and show or hide parts of a set.
import { THREE, C, P, K, W, H, cyl, sph, box, grp, put, prW, prL, inBand, bubble, star, clamp, hash } from './common.js';
import { region, mesh, REG } from '../engine/npr.js';
const PI = Math.PI, TAU = PI * 2;

const BIG = { p: .46, ang: .12, gap: 15, w: 15, ow: 0, cross: 1, noanc: 1 };   // a dome round the camera: light cross-hatch, no anchor
const reg = (col, o = {}) => region({ col, p: .78, ang: .6, gap: 9, w: 11, ow: 8, shade: 1, ...o });
const torus = (r, t) => new THREE.TorusGeometry(r, t, 10, 40);
const dome = (g, R) => { const m = mesh(sph(90, 0, TAU, 0, PI), R, THREE.BackSide); g.add(m); return m; };
const recol = (r, col, p) => { REG[r].col = col; if (p != null) REG[r].p = p; };

// 2D doodles shared by the sets (things too small or too flat to trace)
function sunDoodle(L, dir, tq, r = 70) {
  const q = prW(K.cam.position.clone().addScaledVector(dir, 80)); if (q[2] > 1 || inBand(q[1])) return;
  C.fill(L, C.handCircle(q[0], q[1], r, 5, 0, 24), { col: P.lemon, p: 1, gap: 6, w: 8, seed: 401 });
  C.line(L, C.handCircle(q[0], q[1], r, 5, .05, 24), { col: P.caramel, w: 8, p: .9, seed: 402, closed: false });
  for (let i = 0; i < 10; i++) { const a = i / 10 * TAU + tq * .3; C.line(L, [[q[0] + Math.cos(a) * r * 1.3, q[1] + Math.sin(a) * r * 1.3], [q[0] + Math.cos(a) * r * 1.75, q[1] + Math.sin(a) * r * 1.75]], { col: P.caramel, w: 8, p: .9, seed: 410 + i, closed: false }); }
}
function moonDoodle(L, dir, r = 60) {
  const q = prW(K.cam.position.clone().addScaledVector(dir, 80)); if (q[2] > 1 || inBand(q[1])) return;
  const pts = [...C.ellipse(q[0], q[1], r, r, 20, -PI * .6, PI * .6), ...C.ellipse(q[0] - r * .45, q[1], r * .75, r * .9, 20, PI * .55, -PI * .55)];
  C.fill(L, pts, { col: P.lemon, p: .95, gap: 5, w: 7, seed: 420 }); C.line(L, [...pts, pts[0]], { col: P.line, w: 6, p: .9, seed: 421, closed: false });
}
const DIRS = [...Array(46)].map((_, i) => new THREE.Vector3(hash(i * 1.7) * 2 - 1, hash(i * 3.1) * 1.4 - .25, -1 - hash(i * 5.3) * .6).normalize());
function starsDoodle(L, tq, n = 46, lo = -1) {
  for (let i = 0; i < n; i++) { const d = DIRS[i]; if (d.y < lo) continue; const q = prW(K.cam.position.clone().addScaledVector(d, 80)); if (q[2] > 1 || inBand(q[1]) || q[0] < -20 || q[0] > W + 20) continue;
    const k = .75 + .25 * Math.sin(tq * 3 + i * 2.3), r = (9 + 9 * hash(i * 9.9)) * k;
    if (i % 3) C.line(L, star(q[0], q[1], r, 0, .25, 4), { col: P.lemon, w: 5, p: 1, seed: 430 + i, closed: false }); else C.dab(L, q[0], q[1], r * .45, { col: P.lemon, p: 1, seed: 430 + i }); }
}
function risingBubbles(L, tq, pts, avoid, rise = 3, size = .05) {
  pts.forEach((p0, i) => { for (let k = 0; k < 3; k++) { const ph = (tq * .22 + k / 3 + hash(i * 3.3)) % 1, p = p0.clone(); p.y += ph * rise; p.x += .08 * Math.sin(tq * 2 + i + k);
    const q = prW(p); if (q[2] > 1 || inBand(q[1])) continue; const dd = K.cam.position.distanceTo(p), rr = (size + .03 * hash(i + k)) * (1 + ph) / dd / Math.tan(25 * PI / 180) * H / 2;
    if (rr < 5 || (avoid && Math.hypot(q[0] - avoid[0], q[1] - avoid[1]) < avoid[2] + rr)) continue; bubble(L, q[0], q[1], rr, 440 + i * 3 + k); } });
}

// ───────── the sets
const SETS = {};
function underwater(scene) {
  const g = grp(scene), R = {
    water: region({ col: P.water, ...BIG }), floor: reg(P.caramel, { p: .4, ang: .06, gap: 12, w: 13, ow: 0, shade: 0 }),
    rock: reg(P.plum, { ang: .5, gap: 10, w: 12 }), rock2: reg(P.olive, { ang: -.4, gap: 10, w: 12 }),
    kelp: reg(P.grass, { ang: 1.3, gap: 8, w: 10, ow: 7 }), kelp2: reg(P.olive, { ang: 1.1, gap: 8, w: 10, ow: 7 }),
    fish: reg(P.deep, { p: .85, gap: 6, w: 8, ow: 6 }), fin: reg(P.caramel, { p: .9, ang: 1.2, gap: 5, w: 7, ow: 6, shade: 0 }),
    c1: reg(P.lemon, { gap: 7, w: 9 }), c2: reg(P.orchid, { gap: 7, w: 9 }), c3: reg(P.caramel, { gap: 7, w: 9 }),
  };
  const domeM = dome(g, R.water), FL = -2.4;
  put(g, mesh(new THREE.CylinderGeometry(16, 16, .02, 48), R.floor), 0, FL, -14);
  const rocks = grp(g), kelpG = grp(g), reef = grp(g), fishG = grp(g);
  const rock = (x, z, s, rr, sq = .55) => put(rocks, mesh(sph(s * .7), rr), x, FL + s * .7 * sq * .6, z).scale.set(1.25, sq, 1);
  rock(-2.6, -11, 1.4, R.rock); rock(-1.6, -15, 1.1, R.rock2); rock(2.7, -10.5, 1.2, R.rock2); rock(4.2, -16, 1.8, R.rock); rock(.9, -20, 1.6, R.rock2, .45);
  const kelps = [];
  const kelp = (x, z, n, rr, ph, parent) => { const root = grp(parent, x, FL, z); let par = root; const k = { segs: [], ph };
    for (let i = 0; i < n; i++) { const s = grp(par, 0, i ? .5 : 0, 0); put(s, mesh(cyl(.07, .075, .52, 8), rr), 0, .25, 0); const lf = put(s, mesh(sph(.16), rr), (i % 2 ? 1 : -1) * .13, .3, 0); lf.scale.set(1.2, .38, .22); lf.rotation.z = (i % 2 ? -1 : 1) * .6; k.segs.push(s); par = s; }
    kelps.push(k); return k; };
  kelp(-1.7, -9, 10, R.kelp, 0, kelpG); kelp(-2.9, -13, 12, R.kelp2, 1.3, kelpG); kelp(1.8, -9.5, 9, R.kelp, 2.1, kelpG); kelp(3.1, -14, 12, R.kelp2, .7, kelpG); kelp(-.6, -18, 13, R.kelp2, 2.7, kelpG);
  const coral = (x, z, s, rr) => { const c = grp(reef, x, FL, z); for (let i = 0; i < 5; i++) { const a = i * 1.3; put(c, mesh(cyl(.08 * s, .12 * s, (.8 + .5 * hash(i + x)) * s, 8), rr), Math.cos(a) * .25 * s, .4 * s, Math.sin(a) * .2 * s).rotation.z = (hash(i * 3 + x) - .5) * .8; put(c, mesh(sph(.16 * s), rr), Math.cos(a) * .25 * s + (hash(i * 3 + x) - .5) * .3 * s, (.8 + .4 * hash(i + x)) * s, Math.sin(a) * .2 * s); } };
  coral(-2.2, -11, 2.2, R.c1); coral(2.3, -11.5, 2, R.c2); coral(-.2, -16, 2.6, R.c3); coral(4.4, -16, 2.4, R.c1); coral(-4.6, -15, 2.3, R.c2);
  const fishes = [];
  const fish = (y, z, s, dir, sp, parent) => { const f = grp(parent, 0, y, z); f.rotation.y = dir > 0 ? 0 : PI; put(f, mesh(sph(.2 * s), R.fish)).scale.set(1.35, .7, .42); const tail = put(f, mesh(new THREE.ConeGeometry(.12 * s, .2 * s, 3), R.fin), -.33 * s, 0, 0); tail.rotation.z = PI / 2; tail.scale.set(1, 1, .3); fishes.push({ f, dir, sp, x0: hash(z * 7) * 12 - 6 }); };
  fish(2.6, -9, 1.6, 1, .5, fishG); fish(3.4, -12, 1.4, -1, .4, fishG); fish(.2, -13, 1.5, 1, .35, fishG);
  const extra = grp(fishG); fish(1.6, -10, 1.2, -1, .6, extra); fish(4.2, -14, 1.3, 1, .45, extra);
  return { g, domeM, floating: true,
    variant(v) { recol(R.water, v === 'deep' ? P.deep : P.water, v === 'deep' ? .62 : .46); recol(R.floor, v === 'deep' ? P.slate : P.caramel); kelpG.visible = v !== 'reef'; kelpG.children.forEach((k, i) => k.visible = v !== 'deep' || i % 2 === 0); reef.visible = v === 'reef'; extra.visible = v === 'reef'; },
    anim(t) { kelps.forEach(k => k.segs.forEach((s, i) => { s.rotation.z = (.04 + .015 * i) * Math.sin(t * 1.1 + k.ph + i * .5); s.rotation.x = .03 * Math.sin(t * .8 + k.ph * 2 + i * .4); }));
      fishes.forEach(F => { F.f.position.x = ((F.x0 + F.dir * F.sp * t + 8) % 16 + 16) % 16 - 8; F.f.rotation.z = .05 * Math.sin(t * 4 + F.x0); }); },
    doodle(L, tq, avoid) { risingBubbles(L, tq, [new THREE.Vector3(-1.9, FL + .5, -10), new THREE.Vector3(2.2, FL + .6, -11), new THREE.Vector3(.6, FL + .4, -14)], avoid, 6, .09); },
  };
}
function space(scene) {
  const g = grp(scene), R = { sky: region({ col: P.night, ...BIG, p: .72 }), pl: reg(P.caramel), ring: reg(P.lemon, { gap: 6, w: 8 }), far: reg(P.orchid), ground: reg(P.moon, { p: .55, ang: .1, gap: 12, w: 13, ow: 8 }), crater: reg(P.sand, { p: .6, gap: 8, w: 10, ow: 6 }) };
  const domeM = dome(g, R.sky);
  const planet = grp(g, -7, -1.5, -30); put(planet, mesh(sph(6), R.pl)); const ring = put(planet, mesh(torus(9, .35), R.ring)); ring.scale.set(1, 1, .4); ring.rotation.set(1.25, 0, .35);
  const far = put(g, mesh(sph(1.4), R.far), 6, 7, -40);
  const moon = grp(g); put(moon, mesh(sph(40, 64, 32), R.ground), 0, -40.6, -14);
  for (let i = 0; i < 7; i++) { const x = (hash(i * 4.1) - .5) * 16, z = -5 - hash(i * 2.3) * 16, s = .6 + hash(i) * 1.2; const yy = -40.6 + Math.sqrt(1600 - x * x - (z + 14) * (z + 14)); put(moon, mesh(sph(s), R.crater), x, yy - s * .55, z).scale.set(1.3, .35, 1); }
  return { g, domeM, floating: true,
    variant(v) { planet.visible = v === 'planet'; far.visible = v === 'stars'; moon.visible = v === 'moon'; },
    anim(t) { planet.rotation.y = t * .05; },
    doodle(L, tq) { starsDoodle(L, tq); },
  };
}
function body(scene) {
  const g = grp(scene), R = { wall: region({ col: P.plum, ...BIG, p: .5, ang: .9, gap: 13, w: 14, cross: 1 }), rib: reg(P.plumDeep, { p: .6, ang: .3, gap: 9, w: 11, ow: 7, shade: 0 }), cell: reg(P.caramel, { p: .85, gap: 6, w: 8, ow: 6 }), sac: region({ col: P.white, nofill: 1, ow: 6, grp: 'bg' }) };
  const tube = mesh(new THREE.CylinderGeometry(4.6, 4.6, 120, 40, 1, true), R.wall, THREE.BackSide); tube.rotation.x = PI / 2; g.add(tube);
  const ribs = grp(g); for (let i = 0; i < 9; i++) { const r = put(ribs, mesh(torus(4.4, .4), R.rib), 0, 1.4, -3 - i * 5); r.scale.set(1, 1, 1.6); }
  const cells = [], cg = grp(g);
  for (let i = 0; i < 16; i++) { const c = put(cg, mesh(sph(.45), R.cell), (hash(i * 3.1) - .5) * 6.5, 1.4 + (hash(i * 5.7) - .5) * 6, -5 - hash(i * 1.9) * 26); c.scale.set(1, 1, .38); cells.push({ c, ph: hash(i) * 6, x0: c.position.x, y0: c.position.y, z0: c.position.z }); }
  const sacs = grp(g); for (let i = 0; i < 26; i++) { const a = hash(i * 2.2) * TAU, z = -4 - hash(i * 7.3) * 30; put(sacs, mesh(sph(.35 + .25 * hash(i)), R.sac), Math.cos(a) * 4.1, 1.4 + Math.sin(a) * 4.1, z); }
  return { g, domeM: tube, floating: true, follow: 'z',
    variant(v) { const m = { vessel: [P.plum, P.plumDeep, P.caramel], lung: [P.orchid, P.plum, P.orchid], gut: [P.olive, P.grass, P.lemon] }[v]; recol(R.wall, m[0]); recol(R.rib, m[1]); recol(R.cell, m[2]); cg.visible = v !== 'lung'; sacs.visible = v === 'lung'; },
    anim(t) { cells.forEach(o => { o.c.position.set(o.x0 + .3 * Math.sin(t * .5 + o.ph), o.y0 + .3 * Math.cos(t * .4 + o.ph), o.z0 + ((t * .8) % 5)); o.c.rotation.set(t * .3 + o.ph, t * .2, 0); }); },
    doodle() {},
  };
}
function house(parent, x, z, wall, roof, R) {
  const h = grp(parent, x, -.7, z); put(h, mesh(box(2.6, 2.4, 2), wall), 0, 1.2, 0);
  const rf = put(h, mesh(new THREE.CylinderGeometry(1.75, 1.75, 2.1, 3), roof), 0, 3.0, 0); rf.rotation.set(PI / 2, 0, PI / 2); rf.scale.set(1, 1, .62);
  put(h, mesh(box(.6, 1.1, .05), R.door), .5, .55, 1.01);
  const wins = [put(h, mesh(box(.6, .55, .05), R.win), -.6, 1.5, 1.01)];
  return { h, wins };
}
function street(scene) {
  const g = grp(scene), R = { sky: region({ col: P.sky, ...BIG, p: .42 }), ground: reg(P.grass, { p: .45, ang: .05, gap: 13, w: 14, ow: 0, shade: 0 }), road: reg(P.slate, { p: .55, ang: .02, gap: 11, w: 12, ow: 0, shade: 0 }), walk: reg(P.sand, { p: .5, ang: .03, gap: 11, w: 12, ow: 6, shade: 0 }),
    w1: reg(P.lemon), w2: reg(P.deep), w3: reg(P.caramel), w4: reg(P.orchid), roof: reg(P.earth), roof2: reg(P.plum), door: reg(P.earth, { shade: 0 }), win: region({ col: P.white, nofill: 1, ow: 6, grp: 'bg' }), trunk: reg(P.earth, { ang: 1.4 }), crown: reg(P.grass, { ang: .9 }), cloud: region({ col: P.white, nofill: 1, ow: 7, grp: 'bg' }) };
  const domeM = dome(g, R.sky);
  put(g, mesh(box(200, .2, 120), R.ground), 0, -.8, -40); put(g, mesh(box(200, .03, 4), R.road), 0, -.68, -10); put(g, mesh(box(200, .04, 1.2), R.walk), 0, -.66, -7.4);
  const hs = [[-9, R.w1, R.roof], [-5.5, R.w2, R.roof2], [-2, R.w3, R.roof], [1.6, R.w4, R.roof2], [5.2, R.w1, R.roof], [8.8, R.w2, R.roof]].map(([x, w, r], i) => house(g, x, -15 - (i % 2) * 1.5, w, r, R));
  for (const [x, z, s] of [[-4, -12, 1], [3.6, -12, 1.1], [-7.5, -12.5, .9], [7.4, -12.3, 1], [10.5, -11, 1.2]]) { const t = grp(g, x, -.7, z); put(t, mesh(cyl(.12 * s, .15 * s, 2 * s, 10), R.trunk), 0, s, 0); put(t, mesh(sph(.95 * s), R.crown), 0, 2.4 * s, 0); }
  const clouds = grp(g); for (const [x, y, z] of [[-14, 12, -40], [10, 14, -45], [26, 11, -50]]) { const c = grp(clouds, x, y, z); for (let i = 0; i < 4; i++) put(c, mesh(sph(2 + hash(i + x) * 1.2), R.cloud), i * 2.2 - 3, hash(i * 3 + x) * 1.2, 0); }
  let V = 'day';
  return { g, domeM, floating: false,
    variant(v) { V = v; recol(R.sky, { day: P.sky, dusk: P.caramel, night: P.night }[v], v === 'night' ? .7 : .42); REG[R.win].nofill = v !== 'night'; REG[R.win].col = P.lemon; REG[R.win].p = .95; clouds.visible = v !== 'night'; },
    anim(t) { clouds.position.x = t * .4; },
    doodle(L, tq) { if (V === 'night') { starsDoodle(L, tq, 30, .15); moonDoodle(L, new THREE.Vector3(.35, .45, -1).normalize()); } else sunDoodle(L, new THREE.Vector3(V === 'dusk' ? -.3 : .32, V === 'dusk' ? .12 : .48, -1).normalize(), tq, V === 'dusk' ? 90 : 70); },
  };
}
function bedroom(scene) {
  const g = grp(scene), R = { wall: reg(P.night, { p: .5, ang: .15, gap: 14, w: 15, ow: 0, shade: 0, cross: 1 }), floor: reg(P.caramel, { p: .55, ang: -.05, gap: 12, w: 13, ow: 0, shade: 0 }), pane: reg(P.night, { p: .8, ang: .3, gap: 9, w: 11, ow: 0, shade: 0 }), frame: region({ col: P.white, nofill: 1, ow: 9, grp: 'bg' }),
    curtain: reg(P.plum, { ang: 1.45, gap: 8, w: 10 }), bed: reg(P.earth, { ang: .3 }), blanket: reg(P.deep, { ang: .8 }), white: region({ col: P.white, nofill: 1, ow: 8, grp: 'bg' }), shade: reg(P.lemon, { gap: 7, w: 9 }), pic: reg(P.grass, { shade: 0 }) };
  put(g, mesh(box(60, 30, .3), R.wall), 0, 8, -16); put(g, mesh(box(60, .2, 40), R.floor), 0, -.8, -4);
  const win = grp(g, 2.8, 4.6, -15.8); put(win, mesh(box(4.2, 3.6, .2), R.pane)); put(win, mesh(box(4.5, .25, .4), R.frame), 0, 1.9, 0); put(win, mesh(box(4.5, .25, .4), R.frame), 0, -1.9, 0); put(win, mesh(box(.2, 3.6, .3), R.frame), 0, 0, .1);
  const curt = [-1, 1].map(s => { const c = grp(win, s * 2.5, 2.2, .4); put(c, mesh(box(1.1, 4.8, .2), R.curtain), 0, -2.4, 0); return c; });
  const bed = grp(g, -4.2, -.7, -12); put(bed, mesh(box(5, .9, 2.6), R.bed), 0, .45, 0); put(bed, mesh(box(4.9, .45, 2.5), R.white), 0, 1.1, 0); put(bed, mesh(box(3.2, .5, 2.6), R.blanket), .9, 1.15, 0); put(bed, mesh(box(.3, 2.6, 2.6), R.bed), -2.5, 1.3, 0); put(bed, mesh(sph(.6), R.white), -1.7, 1.55, 0).scale.set(1.3, .5, 1.4);
  const lamp = grp(g, -.6, -.7, -13.5); put(lamp, mesh(box(1.4, 1.6, 1.2), R.bed), 0, .8, 0); put(lamp, mesh(cyl(.06, .06, .9), R.bed), 0, 2, 0); put(lamp, mesh(cyl(.35, .6, .7, 16), R.shade), 0, 2.7, 0);
  put(g, mesh(box(1.6, 1.2, .1), R.pic), -2.6, 5, -15.8);
  let V = 'night';
  return { g, floating: false,
    variant(v) { V = v; recol(R.wall, { night: P.night, lamp: P.caramel, morning: P.sky }[v], v === 'night' ? .5 : .38); recol(R.pane, v === 'morning' ? P.sky : P.night, v === 'morning' ? .5 : .85); },
    anim(t) { curt.forEach((c, i) => { c.rotation.z = .035 * Math.sin(t * 1.3 + i * 1.7); }); },
    doodle(L, tq, avoid) {
      const c = prL(win.children[0], 0, 0, .2), q = prL(win.children[0], 1, 0, .2), s = Math.hypot(q[0] - c[0], q[1] - c[1]);
      if (inBand(c[1])) return;
      if (V === 'morning') { C.fill(L, C.handCircle(c[0] + s * .6, c[1] - s * .5, s * .4, 5, 0, 24), { col: P.lemon, p: 1, gap: 6, w: 8, seed: 401 }); C.line(L, C.handCircle(c[0] + s * .6, c[1] - s * .5, s * .4, 5, .05, 24), { col: P.caramel, w: 7, p: .9, seed: 402, closed: false }); }
      else { const r = s * .36, x = c[0] + s * .6, y = c[1] - s * .5, pts = [...C.ellipse(x, y, r, r, 20, -PI * .6, PI * .6), ...C.ellipse(x - r * .45, y, r * .75, r * .9, 20, PI * .55, -PI * .55)]; C.fill(L, pts, { col: P.lemon, p: .95, gap: 5, w: 7, seed: 420 }); C.line(L, [...pts, pts[0]], { col: P.line, w: 6, p: .9, seed: 421, closed: false });
        for (let i = 0; i < 4; i++) { const k = .7 + .3 * Math.sin(tq * 3 + i * 2); C.line(L, star(c[0] - s * (.8 - i * .35), c[1] + s * (.3 - .25 * (i % 2)), 12 * k, 0, .25, 4), { col: P.lemon, w: 5, p: 1, seed: 425 + i, closed: false }); } }
      if (V === 'lamp') { const l = prL(lamp.children[2], 0, 0, 0); for (let i = 0; i < 8; i++) { const a = -PI + i / 7 * PI; C.line(L, [[l[0] + Math.cos(a) * 70, l[1] + Math.sin(a) * 60], [l[0] + Math.cos(a) * 110, l[1] + Math.sin(a) * 95]], { col: P.lemon, w: 7, p: 1, seed: 440 + i, closed: false }); } }
    },
  };
}
function labKitchen(scene) {
  const g = grp(scene), R = { wall: reg(P.slate, { p: .32, ang: .1, gap: 14, w: 15, ow: 0, shade: 0, cross: 1 }), floor: reg(P.slate, { p: .5, ang: -.05, gap: 12, w: 13, ow: 0, shade: 0 }), bench: reg(P.earth, { ang: .25 }), top: reg(P.caramel, { ang: .05, shade: 0 }),
    glass: region({ col: P.white, nofill: 1, ow: 7, grp: 'bg' }), l1: reg(P.lemon, { gap: 6, w: 8 }), l2: reg(P.grass, { gap: 6, w: 8 }), l3: reg(P.orchid, { gap: 6, w: 8 }), shelf: reg(P.earth, { shade: 0 }), white: region({ col: P.white, nofill: 1, ow: 9, grp: 'bg' }), stove: reg(P.night, { gap: 8, w: 10 }), pot: reg(P.deep) };
  put(g, mesh(box(60, 30, .3), R.wall), 0, 8, -16); put(g, mesh(box(60, .2, 40), R.floor), 0, -.8, -4);
  const lab = grp(g), kit = grp(g);
  put(lab, mesh(box(11, 2.3, 2.2), R.bench), 0, .45, -12); put(lab, mesh(box(11.4, .25, 2.4), R.top), 0, 1.7, -12);
  const flasks = [];
  [[-3.6, R.l1], [-1.6, R.l2], [1.5, R.l3], [3.8, R.l1]].forEach(([x, l], i) => { const f = grp(lab, x, 1.8, -12); put(f, mesh(new THREE.ConeGeometry(.75, 1.1, 18), l), 0, .55, 0); put(f, mesh(cyl(.2, .2, .9, 12), R.glass), 0, 1.5, 0); flasks.push(f); });
  for (const y of [5, 7.2]) { put(lab, mesh(box(9, .2, .9), R.shelf), 0, y, -15.4); for (let i = 0; i < 5; i++) put(lab, mesh(cyl(.35, .35, 1, 12), [R.l1, R.l2, R.l3, R.glass, R.l2][i]), -3.6 + i * 1.8, y + .6, -15.3); }
  put(kit, mesh(box(13, 2.3, 2.2), R.bench), 1, .45, -12); put(kit, mesh(box(13.4, .25, 2.4), R.top), 1, 1.7, -12);
  put(kit, mesh(box(2.8, 5.6, 2.2), R.white), -6.8, 2.1, -12); put(kit, mesh(box(3, 2.3, 2.25), R.stove), 3.6, .45, -11.95);
  const pot = put(kit, mesh(cyl(.9, .8, 1, 18), R.pot), 3.6, 2.3, -12);
  put(kit, mesh(box(9, .2, .9), R.shelf), 0, 5.6, -15.4); for (let i = 0; i < 4; i++) put(kit, mesh(sph(.45), [R.l1, R.l2, R.l3, R.l1][i]), -2.5 + i * 1.6, 6.15, -15.3);
  let V = 'lab';
  return { g, floating: false,
    variant(v) { V = v; lab.visible = v === 'lab'; kit.visible = v === 'kitchen'; recol(R.wall, v === 'lab' ? P.slate : P.lemon, v === 'lab' ? .32 : .3); recol(R.floor, v === 'lab' ? P.slate : P.caramel); },
    anim(t) { flasks.forEach((f, i) => { f.rotation.z = .02 * Math.sin(t * 3 + i); }); },
    doodle(L, tq, avoid) { if (V === 'lab') risingBubbles(L, tq, flasks.map(f => new THREE.Vector3().setFromMatrixPosition(f.matrixWorld).add(new THREE.Vector3(0, 2, 0))), avoid, 2.5, .08);
      else risingBubbles(L, tq, [new THREE.Vector3().setFromMatrixPosition(pot.matrixWorld).add(new THREE.Vector3(0, .7, 0))], avoid, 4, .25); },
  };
}
function sky(scene) {
  const g = grp(scene), R = { sky: region({ col: P.sky, ...BIG, p: .42 }), cloud: region({ col: P.slate, nofill: 1, ow: 8, grp: 'bg', p: .7, ang: .3, gap: 10, w: 12 }), hill: reg(P.grass, { p: .55, ang: .1, gap: 13, w: 14, ow: 8 }), hill2: reg(P.olive, { p: .55, ang: -.1, gap: 13, w: 14, ow: 8 }) };
  const domeM = dome(g, R.sky);
  const clouds = []; for (let i = 0; i < 9; i++) { const c = grp(g, (hash(i * 2.9) - .5) * 30, -2 + hash(i * 6.1) * 14, -10 - hash(i * 4.4) * 30); for (let k = 0; k < 4; k++) put(c, mesh(sph(1 + hash(i + k * 3) * .8), R.cloud), k * 1.4 - 2, hash(i * 3 + k) * .8, hash(k + i) * .5); clouds.push({ c, x0: c.position.x, sp: .2 + hash(i) * .3 }); }
  for (let i = 0; i < 6; i++) put(g, mesh(sph(14 + hash(i) * 8), i % 2 ? R.hill : R.hill2), (i - 2.5) * 18, -34, -40 - hash(i * 3) * 30).scale.set(1.4, .5, 1);
  let V = 'day';
  return { g, domeM, floating: true,
    variant(v) { V = v; recol(R.sky, { day: P.sky, sunset: P.caramel, storm: P.plum }[v], v === 'storm' ? .55 : .42); REG[R.cloud].nofill = v !== 'storm'; },
    anim(t) { clouds.forEach(o => { o.c.position.x = ((o.x0 + o.sp * t + 20) % 40 + 40) % 40 - 20; }); },
    doodle(L, tq, avoid) {
      if (V === 'storm') { const n = Math.floor(tq * 12); if (n % 17 < 3) { const x0 = 200 + hash(Math.floor(n / 17)) * 680; const pts = [[x0, 120]]; for (let i = 1; i < 7; i++) pts.push([x0 + (i % 2 ? 60 : -30) + hash(i + n) * 20, 120 + i * 95]); if (!(avoid && pts.some(([x, y]) => Math.hypot(x - avoid[0], y - avoid[1]) < avoid[2]))) C.line(L, pts, { col: P.lemon, w: 16, p: 1, seed: 460, closed: false, taper: .3 }); } }
      else sunDoodle(L, new THREE.Vector3(V === 'sunset' ? -.35 : .3, V === 'sunset' ? .05 : .45, -1).normalize(), tq, V === 'sunset' ? 100 : 70);
    },
  };
}
function paper(scene) { const g = grp(scene); return { g, floating: true, variant() {}, anim() {}, doodle() {} }; }

export function buildSets(scene) {
  Object.assign(SETS, { underwater: underwater(scene), space: space(scene), body: body(scene), street: street(scene), bedroom: bedroom(scene), 'lab-kitchen': labKitchen(scene), sky: sky(scene), paper: paper(scene) });
  return SETS;
}
export function showSet(name, variant, t) {
  for (const [k, s] of Object.entries(SETS)) s.g.visible = k === name;
  const S = SETS[name]; S.variant(variant); S.anim(t);
  if (S.domeM) { if (S.follow === 'z') S.domeM.position.set(0, 1.4, K.cam.position.z); else S.domeM.position.copy(K.cam.position); }
  return S;
}

// ───────── props: each built about its centre, hw world units tall, facing the camera (+z)
const PR = {};
function propRegs(name) { const m = {}; return (col, o = {}) => (m[col + (o.nofill ? 'n' : '')] ??= region({ col, p: .85, ang: .7, gap: 6, w: 8, ow: 7, grp: 'ch', shade: o.nofill ? 0 : 1, ...o })); }
const WHITE = { nofill: 1 };
const BUILD = {
  'glass-of-water'(g, r) { put(g, mesh(cyl(.3, .26, .62, 20), r(P.water)), 0, -.18, 0); put(g, mesh(cyl(.33, .3, .36, 20, 1, true), r(P.white, WHITE)), 0, .31, 0); return 1; },
  clock(g, r) { const f = put(g, mesh(cyl(.42, .42, .12, 32), r(P.white, WHITE)), 0, -.05, 0); f.rotation.x = PI / 2; put(g, mesh(torus(.44, .07), r(P.caramel)), 0, -.05, 0); for (const s of [-1, 1]) put(g, mesh(sph(.14), r(P.lemon)), s * .3, .4, -.05); return 1; },
  phone(g, r) { put(g, mesh(box(.55, 1, .08), r(P.night))); put(g, mesh(box(.44, .78, .02), r(P.sky, { p: .6, shade: 0, ow: 4 })), 0, .02, .05); return 1; },
  rocket(g, r) { put(g, mesh(cyl(.17, .17, .6, 20), r(P.white, WHITE)), 0, -.05, 0); put(g, mesh(new THREE.ConeGeometry(.17, .32, 20), r(P.plum)), 0, .41, 0); for (const s of [-1, 1]) { const f = put(g, mesh(box(.16, .26, .04), r(P.deep)), s * .2, -.28, 0); f.rotation.z = s * -.4; } return 1.05; },
  brain(g, r) { for (const s of [-1, 1]) put(g, mesh(sph(.4), r(P.orchid)), s * .2, .05, 0).scale.set(1, .85, .9); put(g, mesh(cyl(.08, .06, .3), r(P.caramel)), .05, -.38, -.1); return .9; },
  ear(g, r) { put(g, mesh(sph(.42), r(P.cream))).scale.set(.62, 1.1, .25); put(g, mesh(sph(.22), r(P.caramel)), .02, -.05, .06).scale.set(.6, 1.1, .3); return .95; },
  eye(g, r) { put(g, mesh(sph(.48), r(P.white, WHITE))); const i = put(g, mesh(cyl(.22, .22, .02, 24), r(P.deep, { shade: 0 })), 0, 0, .475); i.rotation.x = PI / 2; return .96; },
  heart(g, r) { for (const s of [-1, 1]) put(g, mesh(sph(.28), r(P.plum)), s * .19, .14, 0); const c = put(g, mesh(new THREE.ConeGeometry(.45, .62, 24), r(P.plum)), 0, -.2, 0); c.rotation.z = PI; for (const s of [-1, 1]) put(g, mesh(cyl(.06, .06, .3), r(P.orchid)), s * .1, .42, -.05); return 1; },
  lungs(g, r) { for (const s of [-1, 1]) { const l = put(g, mesh(new THREE.CapsuleGeometry(.24, .4, 6, 14), r(P.orchid)), s * .29, -.08, 0); l.rotation.z = s * .12; } put(g, mesh(cyl(.07, .07, .45), r(P.cream)), 0, .32, 0); return 1; },
  coin(g, r) { const c = put(g, mesh(cyl(.48, .48, .1, 32), r(P.lemon)), 0, 0, 0); c.rotation.x = PI / 2; put(g, mesh(torus(.46, .05), r(P.caramel))); return .98; },
  bed(g, r) { put(g, mesh(box(1.9, .35, 1), r(P.earth)), 0, -.28, 0); put(g, mesh(box(1.85, .22, .95), r(P.white, WHITE)), 0, .0, 0); put(g, mesh(box(1.2, .25, .98), r(P.deep)), .32, .02, 0); put(g, mesh(sph(.22), r(P.white, WHITE)), -.62, .18, 0).scale.set(1.3, .55, 1.6); put(g, mesh(box(.1, .95, 1), r(P.earth)), -.95, .02, 0); return 1; },
  car(g, r) { put(g, mesh(box(1.9, .45, .9), r(P.lemon)), 0, -.12, 0); put(g, mesh(box(1.05, .38, .85), r(P.lemon)), -.1, .28, 0); put(g, mesh(box(.85, .26, .02), r(P.white, WHITE)), -.1, .3, .43); for (const s of [-1, 1]) { const w = put(g, mesh(cyl(.22, .22, .2, 20), r(P.night)), s * .6, -.36, .4); w.rotation.x = PI / 2; } return 1; },
  tree(g, r) { put(g, mesh(cyl(.06, .08, .48, 10), r(P.earth)), 0, -.26, 0); put(g, mesh(sph(.3), r(P.grass)), 0, .2, 0); return 1; },
  planet(g, r) { put(g, mesh(sph(.42), r(P.caramel))); const ring = put(g, mesh(torus(.75, .05), r(P.lemon))); ring.scale.set(1, 1, .3); ring.rotation.set(1.2, 0, .3); return 1; },
  sun(g, r) { put(g, mesh(sph(.33), r(P.lemon))); return 1; },
  moon(g, r) { put(g, mesh(sph(.47), r(P.moon))); return .95; },
  lightbulb(g, r) { put(g, mesh(sph(.3), r(P.lemon)), 0, .12, 0); put(g, mesh(cyl(.13, .13, .26, 14), r(P.slate)), 0, -.3, 0); return 1; },
  magnifier(g, r) { put(g, mesh(torus(.28, .055), r(P.earth)), -.08, .2, 0); const h = put(g, mesh(cyl(.05, .05, .48, 10), r(P.earth)), .2, -.24, 0); h.rotation.z = .6; return 1; },
  thermometer(g, r) { put(g, mesh(new THREE.CapsuleGeometry(.08, .72, 6, 12), r(P.white, WHITE)), 0, .05, 0); put(g, mesh(box(.05, .5, .02), r(P.plum, { shade: 0, ow: 0 })), 0, -.05, .085); put(g, mesh(sph(.14), r(P.plum)), 0, -.38, 0); return 1; },
  xray(g, r) { put(g, mesh(box(.7, 1, .04), r(P.night, { p: .95, shade: 0 }))); return 1; },
};
export const PROP_NAMES = Object.keys(BUILD);
export function buildProps(scene) {
  for (const n of PROP_NAMES) { const g = grp(scene); const hw = BUILD[n](g, propRegs(n)); PR[n] = { g, hw, inner: g }; g.visible = false; }
  return PR;
}
export function hideProps() { for (const p of Object.values(PR)) p.g.visible = false; }
export function poseProp(name, pos, anim, u, n) {
  const p = PR[name]; p.g.visible = true; p.g.position.copy(pos); p.g.rotation.set(0, 0, 0); p.g.scale.setScalar(1);
  if (name === 'heart') p.g.scale.setScalar(1 + .07 * Math.max(0, Math.sin(u * 7)) ** 4);
  if (name === 'lungs') p.g.scale.set(1 + .05 * Math.sin(u * 2.2), 1 + .03 * Math.sin(u * 2.2), 1);
  switch (anim) {
    case 'bob': p.g.position.y += .08 * Math.sin(u * 3); break;
    case 'spin': p.g.rotation.y = u * 3; break;
    case 'wobble': p.g.rotation.z = .2 * Math.sin(u * 5); break;
    case 'shake': p.g.position.x += (hash(n * 1.3) - .5) * .06; p.g.rotation.z = (hash(n * 2.1) - .5) * .12; break;
    case 'pop': { const k = u < .35 ? 1 + 2.4 * Math.pow(u / .35 - 1, 3) + 1.4 * Math.pow(u / .35 - 1, 2) : 1; p.g.scale.setScalar(Math.max(.01, k)); break; }
  }
}
export function propScreen(name) { const p = PR[name]; const c = prL(p.g, 0, 0, 0), t = prL(p.g, 0, p.hw / 2, 0); return [c[0], c[1], Math.hypot(t[0] - c[0], t[1] - c[1])]; }
// 2D details of props (hands, flames, rays, pupils) at the projected size
export function propDoodle(L, name, tq) {
  const [x, y, r] = propScreen(name); if (inBand(y)) return; const lw = Math.max(4, r * .05), ln = (pts, o = {}) => C.line(L, pts, { col: P.line, w: lw, p: .95, closed: false, seed: 500, ...o });
  switch (name) {
    case 'clock': { const cy = y + r * .1; for (let i = 0; i < 12; i++) { const a = i / 12 * TAU; ln([[x + Math.cos(a) * r * .66, cy + Math.sin(a) * r * .66], [x + Math.cos(a) * r * .74, cy + Math.sin(a) * r * .74]], { seed: 501 + i, w: lw * .7 }); }
      const am = tq * PI - PI / 2, ah = tq * PI / 12 - PI / 2; ln([[x, cy], [x + Math.cos(am) * r * .6, cy + Math.sin(am) * r * .6]], { seed: 520 }); ln([[x, cy], [x + Math.cos(ah) * r * .38, cy + Math.sin(ah) * r * .38]], { seed: 521, w: lw * 1.4 }); break; }
    case 'rocket': { const b = prL(PR.rocket.g, 0, -.38, 0), k = 1 + .25 * Math.sin(tq * 20); C.fill(L, C.ellipse(b[0], b[1] + r * .25 * k, r * .14, r * .3 * k, 16), { col: P.caramel, p: 1, gap: 4, w: 6, seed: 530 }); C.fill(L, C.ellipse(b[0], b[1] + r * .16 * k, r * .07, r * .16 * k, 12), { col: P.lemon, p: 1, gap: 3, w: 5, seed: 531 });
      const w = prL(PR.rocket.g, 0, .05, .17); C.fill(L, C.handCircle(w[0], w[1], r * .1, 3, 0, 16), { col: P.sky, p: .9, gap: 3, w: 4, seed: 532 }); ln(C.handCircle(w[0], w[1], r * .1, 3, .05, 16), { seed: 533 }); break; }
    case 'brain': for (let i = 0; i < 5; i++) { const pts = []; for (let k = 0; k <= 10; k++) { const u = k / 10; pts.push([x - r * .7 + u * r * 1.4, y - r * .45 + i * r * .22 + Math.sin(u * 12 + i * 2) * r * .05]); } ln(pts, { seed: 540 + i, w: lw * .7 }); } ln([[x, y - r * .75], [x, y + r * .5]], { seed: 549 }); break;
    case 'ear': ln(C.ellipse(x + r * .02, y - r * .05, r * .2, r * .45, 14, -PI * .4, PI * .9), { seed: 550 }); break;
    case 'eye': { const a = tq * 1.3, px = x + Math.cos(a) * r * .08; C.dab(L, px, y, r * .2, { col: P.line, p: 1, seed: 555 }); erase_(L, px - r * .07, y - r * .08, r * .06); break; }
    case 'coin': C.line(L, star(x, y, r * .45, 0, .45, 5).concat([star(x, y, r * .45)[0]]), { col: P.caramel, w: lw * 1.2, p: 1, seed: 560, closed: false }); break;
    case 'sun': for (let i = 0; i < 10; i++) { const a = i / 10 * TAU + tq * .4; C.line(L, [[x + Math.cos(a) * r * .8, y + Math.sin(a) * r * .8], [x + Math.cos(a) * r * 1.0, y + Math.sin(a) * r * 1.0]], { col: P.caramel, w: lw * 1.4, p: .95, seed: 565 + i, closed: false }); } break;
    case 'moon': for (const [dx, dy, s] of [[-.3, -.2, .16], [.2, .25, .12], [.25, -.3, .09]]) C.line(L, C.handCircle(x + dx * r, y + dy * r, s * r, 9, .05, 14), { col: P.caramel, w: lw * .8, p: .8, seed: 580 + dx * 10, closed: false }); break;
    case 'lightbulb': { const b = prL(PR.lightbulb.g, 0, .12, .3); ln([[b[0] - r * .12, b[1] + r * .1], [b[0] - r * .06, b[1] - r * .08], [b[0], b[1] + r * .05], [b[0] + r * .06, b[1] - r * .08], [b[0] + r * .12, b[1] + r * .1]], { seed: 590 });
      const k = .8 + .2 * Math.sin(tq * 6); for (let i = 0; i < 7; i++) { const a = -PI + .25 + i / 6 * (PI - .5); C.line(L, [[b[0] + Math.cos(a) * r * .75, b[1] + Math.sin(a) * r * .75], [b[0] + Math.cos(a) * r * (.75 + .3 * k), b[1] + Math.sin(a) * r * (.75 + .3 * k)]], { col: P.lemon, w: lw * 1.3, p: 1, seed: 595 + i, closed: false }); } break; }
    case 'magnifier': { const c = prL(PR.magnifier.g, -.08, .2, 0); ln(C.ellipse(c[0] - r * .1, c[1] - r * .1, r * .3, r * .3, 10, PI * 1.05, PI * 1.5), { col: P.sky, seed: 600 }); break; }
    case 'thermometer': for (let i = 0; i < 6; i++) { const yy = y - r * .55 + i * r * .17; ln([[x + r * .12, yy], [x + r * .22, yy]], { seed: 610 + i, w: lw * .6 }); } break;
    case 'xray': {   // a skull-free X-ray: a white crayon body outline, two lungs, an orchid heart
      const wc = { col: P.white, w: lw * 1.1, p: .95, closed: false };
      C.line(L, C.handCircle(x, y - r * .55, r * .15, 3, .05, 16), { ...wc, seed: 620 }); C.line(L, [[x - r * .25, y - r * .35], [x - r * .28, y + r * .35], [x - r * .15, y + r * .8]], { ...wc, seed: 621 }); C.line(L, [[x + r * .25, y - r * .35], [x + r * .28, y + r * .35], [x + r * .15, y + r * .8]], { ...wc, seed: 622 });
      for (const s of [-1, 1]) C.fill(L, C.ellipse(x + s * r * .12, y - r * .1, r * .09, r * .2, 14), { col: P.white, p: .7, gap: 4, w: 5, seed: 625 + s });
      C.dab(L, x + r * .03, y, r * .07, { col: P.orchid, p: 1, seed: 628 }); break; }
    case 'phone': for (let i = 0; i < 3; i++) C.fill(L, C.ellipse(x + (i % 2 ? r * .08 : -r * .08), y - r * .45 + i * r * .3, r * .16, r * .07, 12), { col: i % 2 ? P.lemon : P.white, p: 1, gap: 3, w: 4, seed: 630 + i }); break;
    case 'glass-of-water': ln([[x - r * .18, y - r * .1], [x - r * .18, y + r * .4]], { col: P.white, seed: 640 }); break;
  }
}
function erase_(L, x, y, r) { const g = L.g; g.save(); g.globalCompositeOperation = 'destination-out'; g.beginPath(); g.arc(x, y, r, 0, TAU); g.fill(); g.restore(); }
