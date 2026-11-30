// What-if Crayon World (wi-crayon): style frames for "What if you could breathe underwater?".
// A real 3D place (three.js primitives) is rendered to an image nobody sees, traced, and redrawn in wax crayon 12 times a second
// (engine/ from Lemo-Opuscar crayon-world, sized for 1080x1920). On top of the base: the "you" character, one red-crayon callout
// pinned to a projected 3D point, printed captions on a blank-paper band (y 1380-1700), and the cover title.
import * as THREE from 'three';
import { makeComp } from './engine/gl.js';
import * as C from './engine/crayon.js';
import { makeNPR, snap, shapes, silhouette, region, mesh, REG, REGM, RW, RH } from './engine/npr.js';
import { clamp, hash, vnoise } from '/core/lib.js';

const W = 1080, H = 1920;
export const BAND = [1380, 1700];   // the reserved caption band: no key detail, blank paper while a caption shows

// The crayon box: 12 crayons for the sea plus the channel red, which only the callout and the cover's subject words may use
export const P = {
  line: '#2c2f6b', water: '#8cc3e8', deep: '#4f86c6', grass: '#6cb24a', olive: '#8a8f3a', lemon: '#f2d43a',
  caramel: '#d9932f', earth: '#5e3b25', cream: '#f4c49a', plum: '#8a4f8c', plumDeep: '#6B2A5C', rose: '#ec8a9a', white: '#ffffff',
  red: '#e52d28',
};
const PAPER = [0.957, 0.937, 0.890];

// ───────── regions (one drawing recipe each)
const R = {
  water: region({ col: P.water, p: .46, ang: .12, gap: 15, w: 15, ow: 0, cross: 1 }),
  floor: region({ col: P.caramel, p: .4, ang: .06, gap: 12, w: 13, ow: 0 }),
  rock: region({ col: P.plum, p: .72, ang: .5, gap: 10, w: 12, ow: 8, shade: 1 }),
  rock2: region({ col: P.olive, p: .72, ang: -.4, gap: 10, w: 12, ow: 8, shade: 1 }),
  kelp: region({ col: P.grass, p: .8, ang: 1.3, gap: 8, w: 10, ow: 7, shade: 1 }),
  kelp2: region({ col: P.olive, p: .8, ang: 1.1, gap: 8, w: 10, ow: 7, shade: 1 }),
  fish: region({ col: P.deep, p: .85, ang: .6, gap: 6, w: 8, ow: 6, shade: 1 }),
  fin: region({ col: P.caramel, p: .9, ang: 1.2, gap: 5, w: 7, ow: 6 }),
  // you (characters group)
  skin: region({ col: P.cream, p: .72, ang: .5, gap: 7, w: 9, ow: 10, grp: 'ch' }),
  neck: region({ col: P.cream, p: .72, ang: .5, gap: 7, w: 9, ow: 8, grp: 'ch' }),
  shirt: region({ col: P.lemon, p: .88, ang: .7, gap: 8, w: 10, ow: 10, grp: 'ch', shade: 1 }),
  shorts: region({ col: P.plum, p: .8, ang: .3, gap: 7, w: 9, ow: 10, grp: 'ch', shade: 1 }),
  hair: region({ col: P.earth, p: .92, ang: 1.0, gap: 7, w: 9, ow: 9, grp: 'ch', shade: 1 }),
  // nearest the camera
  kelpF: region({ col: P.grass, p: .85, ang: 1.3, gap: 10, w: 12, ow: 9, grp: 'fg', shade: 1 }),
};

let comp, N, scene, cam, LY, you, waterM, floorM, kelps = [], fishes = [];
const FL = 4.2;   // the sea floor's depth: low, so the water, not the sand, holds the frame
const cyl = (a, b, h, n = 20) => new THREE.CylinderGeometry(a, b, h, n);
const sph = (r, ...a) => new THREE.SphereGeometry(r, 28, 18, ...a);
const grp = (x = 0, y = 0, z = 0, parent = scene) => { const g = new THREE.Group(); g.position.set(x, y, z); parent.add(g); return g; };
const put = (m, x, y, z, parent = scene) => { m.position.set(x, y, z); parent.add(m); return m; };

// ───────── "you": the viewer's stand-in. A child's proportions: a big round head, tube limbs, a mop of dark hair whose
// three tufts float up (it lives underwater in this film), a lemon T-shirt with short sleeves, plum shorts, bare arms and legs.
function buildYou() {
  you = { g: grp(0, 0, 0) };
  const g = you.g;
  you.legs = [-1, 1].map(s => {
    const hip = grp(s * .1, .56, 0, g);
    put(mesh(cyl(.075, .068, .5), R.skin), 0, -.25, 0, hip);
    put(mesh(sph(.075), R.skin), 0, -.52, .03, hip).scale.set(1, .8, 1.5);
    return hip;
  });
  const up = you.up = grp(0, .56, 0, g);
  put(mesh(cyl(.245, .25, .2), R.shorts), 0, .02, 0, up);
  put(mesh(cyl(.2, .245, .48), R.shirt), 0, .3, 0, up);
  you.neckM = put(mesh(cyl(.115, .12, .3), R.neck), 0, .66, 0, up);
  const arm = s => {
    const sh = grp(s * .25, .46, 0, up);
    put(mesh(cyl(.085, .08, .16), R.shirt), 0, -.06, 0, sh);
    put(mesh(cyl(.052, .048, .42), R.skin), 0, -.3, 0, sh);
    put(mesh(sph(.068), R.skin), 0, -.54, 0, sh);
    return sh;
  };
  you.armR = arm(-1); you.armL = arm(1);
  const head = you.head = grp(0, 1.04, 0, up);
  put(mesh(sph(.33), R.skin), 0, 0, 0, head);
  for (const s of [-1, 1]) put(mesh(sph(.07), R.skin), s * .325, -.02, -.02, head).scale.set(.45, 1, .8);   // ears
  const cap = put(mesh(sph(.35, 0, Math.PI * 2, 0, Math.PI * .42), R.hair), 0, .02, -.04, head); cap.rotation.x = -.38;
  you.tufts = [[-.12, .7, .05], [.05, .9, -.08], [.17, .75, -.2]].map(([x, len, lean], i) => {
    const t = grp(x, .27, -.08 + i * .02, head);
    put(mesh(new THREE.CapsuleGeometry(.055, .14 * len, 6, 12), R.hair), 0, .09 * len, 0, t);
    t.rotation.set(lean - .35, 0, -x * 2.2);
    return t;
  });
}

// ───────── the sea: a water dome around the camera, a sandy floor that ends (so the far water stays plain), rocks, kelp, fish
function buildSea() {
  waterM = mesh(sph(90, 0, Math.PI * 2, 0, Math.PI), R.water, THREE.BackSide); scene.add(waterM);
  floorM = put(mesh(new THREE.CylinderGeometry(6, 6, .02, 48), R.floor), 0, -FL, -4);
  const rock = (x, z, s, reg, sq = .55) => put(mesh(sph(s * .7), reg), x, -FL + s * .7 * sq * .6, z).scale.set(1.25, sq, 1);
  rock(-2.4, -3.5, .8, R.rock); rock(-1.5, -4.6, .5, R.rock2); rock(2.6, -2.2, .7, R.rock2); rock(3.6, -5, 1.1, R.rock); rock(.6, -6.5, .9, R.rock2, .45);
  const kelp = (x, z, n, reg, ph, name) => {
    n += 5;   // the floor is deep: taller kelp
    const root = grp(x, -FL, z); let parent = root; const k = { segs: [], ph, name, root, x0: x };
    for (let i = 0; i < n; i++) {
      const s = grp(0, i ? .42 : 0, 0, parent);
      put(mesh(cyl(.05, .055, .44, 8), reg), 0, .21, 0, s);
      const lf = put(mesh(sph(.12), reg), (i % 2 ? 1 : -1) * .1, .26, 0, s); lf.scale.set(1.2, .38, .22); lf.rotation.z = (i % 2 ? -1 : 1) * .6;
      k.segs.push(s); parent = s;
    }
    kelps.push(k); return k;
  };
  you.kelpSet = [kelp(-1.9, -2.2, 7, R.kelp, 0, 'a'), kelp(-2.8, -3.2, 8, R.kelp2, 1.3, 'b'), kelp(2.9, -3.8, 7, R.kelp, 2.1, 'c'), kelp(2.3, -2.8, 6, R.kelp2, .7, 'd'), kelp(-.9, -5.5, 9, R.kelp2, 2.7, 'e')];
  you.kelpF = kelp(-1.1, 1.55, 5, R.kelpF, .4, 'f');
  const fish = (x, y, z, s, ry) => {
    const f = grp(x, y, z); f.rotation.y = ry;
    put(mesh(sph(.2 * s), R.fish), 0, 0, 0, f).scale.set(1.35, .7, .42);
    const tail = put(mesh(new THREE.ConeGeometry(.12 * s, .2 * s, 3), R.fin), -.33 * s, 0, 0, f); tail.rotation.z = Math.PI / 2;
    tail.scale.set(1, 1, .3);
    fishes.push(f); return f;
  };
  fish(-1.6, 1.6, -3.2, 1, .25); fish(-.9, 1.25, -4.4, .9, .3); fish(2.3, .7, -4.2, 1.1, Math.PI - .3);
}

export async function init() {
  comp = makeComp(document.getElementById('gl'), W, H);
  N = makeNPR();
  scene = new THREE.Scene();
  cam = new THREE.PerspectiveCamera(50, W / H, .05, 300);
  buildYou(); buildSea();
  const L = () => C.layer();
  LY = { bg: [L(), L()], ch: [L(), L()], fg: [L(), L()], ann: L(), tx: L(), sil: document.createElement('canvas'), knock: L() };
  LY.sil.width = RW; LY.sil.height = RH;
  try { await document.fonts.load('80px "Patrick Hand"', 'What if you could BREATHE UNDERWATER? gills'); } catch (e) { }
}

// ───────── shots: each sets the camera, the pose and what is printed
const SHOTS = {
  // Mid-video: you, swimming, a precise callout on the gills, a caption line in the band
  style: {
    cam: [1.5, 1.42, 2.8], at: [0, 1.18, 0], fov: 50, horizon: null,
    pose(t) {
      you.g.position.set(0, 0, 0); you.g.rotation.set(.12, 0, .03);
      you.armR.rotation.set(-1.05, 0, -.45); you.armL.rotation.set(-1.25, 0, .5);
      you.legs[0].rotation.set(.55, 0, -.06); you.legs[1].rotation.set(.25, 0, .06);
      you.head.rotation.set(-.08, .12, 0);
    },
    caption: ['Your gills pull oxygen', 'straight out of the water.'],
    callout: { label: 'your gills', side: 1 },
    kelpX: { e: -2.6 },   // the tall stalk leans off the label's paper patch, behind your shoulder
  },
  // First frame and thumbnail: the waterline high in the frame, the title on the blank paper above it, you just below the surface
  cover: {
    cam: [.42, 2.3, 2.5], at: [0, 1.84, 0], fov: 55, horizon: 2.24,
    pose(t) {
      you.g.position.set(0, .12, 0); you.g.rotation.set(-.02, -.12, 0);
      you.armR.rotation.set(-.35, 0, -1.25); you.armL.rotation.set(-.35, 0, 1.25);
      you.legs[0].rotation.set(.2, 0, -.1); you.legs[1].rotation.set(.1, 0, .1);
      you.head.rotation.set(.1, -.05, 0);
    },
    title: true,
    kelpX: { e: 1.5 },   // the tall stalk clears your head and neck: no kelp behind the face
  },
};

const _w = new THREE.Vector3();
function pose(shot, t) {
  const S = SHOTS[shot];
  cam.fov = S.fov; cam.aspect = W / H; cam.updateProjectionMatrix();
  cam.position.set(...S.cam); cam.lookAt(...S.at);
  waterM.position.copy(cam.position);
  if (S.horizon != null) {   // above the surface the dome stops: the air is blank paper
    waterM.geometry.dispose(); waterM.geometry = sph(90, 0, Math.PI * 2, Math.PI / 2 + .002, Math.PI / 2);
    waterM.position.y = S.horizon;
  }
  S.pose(t);
  for (const k of kelps) k.root.position.x = k.x0 + (S.kelpX?.[k.name] ?? 0);   // per-shot stalk placement (a stalk clear of your face)
  scene.updateMatrixWorld(true);
  for (const k of kelps) k.segs.forEach(s => { s.children[0].visible = s.children[1].visible = S.horizon == null || s.getWorldPosition(_w).y < S.horizon - .5; });
  // current: kelp sways from the base, each segment a little more
  for (const k of kelps) k.segs.forEach((s, i) => { s.rotation.z = (.05 + .02 * i) * Math.sin(t * 1.1 + k.ph + i * .5); s.rotation.x = .03 * Math.sin(t * .8 + k.ph * 2 + i * .4); });
  for (const t_ of you.tufts) t_.rotation.y = .15 * Math.sin(t * 1.3 + t_.position.x * 9);
}

// ───────── frame: pose -> analysis render -> traced rings -> crayon, by region recipe -> 2D details -> paper and wax
export function frame(t, shot = 'style') {
  const step = Math.floor(t * 12 + 1e-6), tq = step / 12;   // 12 drawings a second
  C.BOIL.step = step; C.BOIL.amp = 0;
  const S0 = SHOTS[shot];
  pose(shot, tq);
  scene.updateMatrixWorld(true);
  const S = snap(N, scene, cam), SH = shapes(S);
  for (const k of ['bg', 'ch', 'fg']) LY[k].forEach(C.clear);
  C.clear(LY.ann); C.clear(LY.tx);
  const order = Object.keys(SH).map(Number).sort((a, b) => SH[b].n - SH[a].n);
  for (const r of order) {
    const g = REG[r], s = SH[r]; if (!g || !s.rings.length) continue;
    const [F, Ln] = LY[g.grp];
    const p = g.p * (1.05 - .25 * s.shade), anchor = anc(r);
    if (!g.nofill) C.fill(F, s.rings, { col: g.col, p, ang: g.ang, gap: g.gap, w: g.w, over: g.over, seed: r * 7.3, anchor, hand: 1, cross: g.cross, crossP: .55 });
    if (s.dark.length) C.fill(F, s.dark, { col: g.col, p: Math.min(1, g.p + .15), ang: g.ang + 1.1, gap: g.gap * .8, w: g.w * .9, over: 3, seed: r * 7.3 + 50, anchor });
    if (g.ow) openLines(s.rings).forEach((l, i) => C.line(Ln, l, { col: P.line, w: g.ow, p: .92, seed: r * 13 + i, closed: false, taper: .08 }));
  }
  face(LY.ch[1], S, shot);
  const gl = gills(LY.ch[1], S);
  bubbles(LY.fg[1], tq, shot);
  if (S0.horizon != null) surface(LY.fg[1], S0.horizon);
  // blank paper: the words get paper the world leaves free (the caption band, the callout label, the title)
  const holes = [];
  if (S0.caption) holes.push(bandHole());
  let lab = null;
  if (S0.callout && gl) { lab = calloutPlace(gl, S0.callout); holes.push(raggedRect(lab.box, 31, 16)); }
  for (const hole of holes) for (const k of ['bg', 'ch', 'fg']) for (const Lr of LY[k]) erase(Lr, hole);
  if (lab) callout(LY.ann, LY.tx, gl, lab);
  if (S0.caption) caption(LY.tx, S0.caption);
  if (S0.title) title(LY.tx);
  // composite: paper, background, knock out the characters' silhouettes, characters, knock out the foreground, foreground, marks, words
  comp.paperCam(0, 0, 1);
  comp.begin(PAPER, [0, 0]);
  const knock = regs => { const g = LY.knock.g; C.clear(LY.knock); g.imageSmoothingEnabled = true; g.drawImage(silhouette(S, regs, LY.sil), 0, 0, W, H); for (const h of holes) erase(LY.knock, h); comp.knock(LY.knock.c, PAPER, [0, 0]); };
  const grpRegs = k => new Set(REG.filter(g => g && g.grp === k).map(g => g.id));
  comp.crayon(LY.bg[0].c); comp.crayon(LY.bg[1].c);
  knock(grpRegs('ch')); comp.crayon(LY.ch[0].c); comp.crayon(LY.ch[1].c);
  knock(grpRegs('fg')); comp.crayon(LY.fg[0].c); comp.crayon(LY.fg[1].c);
  comp.crayon(LY.ann.c); comp.crayon(LY.tx.c);
  comp.finish({ vig: .22, emb: .55, poff: [0, 0] });
}

// ───────── projection helpers
const _v = new THREE.Vector3();
const prW = v => { _v.copy(v).project(cam); return [(_v.x * .5 + .5) * W, (.5 - _v.y * .5) * H, _v.z]; };
function anc(r) {   // hatching anchor; none for the dome around the camera (its centre projects to infinity)
  const m = REGM[r]?.[0]; if (!m || m === waterM) return undefined; m.getWorldPosition(_v); const q = prW(_v);
  return Number.isFinite(q[0]) && Number.isFinite(q[1]) && q[2] < 1 ? [q[0], q[1]] : undefined; }
const idAt = (S, x, y) => (x < 0 || y < 0 || x >= W || y >= H) ? 0 : S.id[Math.floor(y / 2) * RW + Math.floor(x / 2)];
function openLines(rings) {   // no outline along the frame edge
  const out = [];
  for (const r of rings) {
    let cur = []; const on = ([x, y]) => x > 3 && x < W - 3 && y > 3 && y < H - 3;
    for (const p of r) { if (on(p)) cur.push(p); else { if (cur.length > 3) out.push(cur); cur = []; } }
    if (cur.length > 3) out.push(cur);
    if (out.length && r.every(on)) { out.pop(); out.push([...r, r[0]]); }
  }
  return out;
}

// ───────── 2D details placed by projecting 3D points (too small to trace)
function face(L, S, shot) {
  const head = you.head;
  const pr = (x, y, z) => prW(new THREE.Vector3(x, y, z).applyMatrix4(head.matrixWorld));
  const c = pr(0, 0, 0), top = pr(0, .33, 0); const r = Math.hypot(top[0] - c[0], top[1] - c[1]);
  const seen = ([x, y]) => idAt(S, x, y) === R.skin;
  const onSph = (dx, dy) => { const z = Math.sqrt(Math.max(0, .33 * .33 - dx * dx - dy * dy)); return pr(dx, dy, z + .004); };
  for (const s of [-1, 1]) {
    const [x, y] = onSph(s * .115, .03); if (!seen([x, y])) continue;
    C.dab(L, x, y, r * .085, { col: P.line, p: .97, seed: 31 + s, gap: 3, w: 4, sq: 1.25 });
    const [bx, by] = onSph(s * .12, .14);
    C.line(L, [[bx - r * .1, by + r * .015 * s], [bx + r * .1, by - r * .015 * s]], { col: P.earth, w: Math.max(4, r * .035), p: .85, seed: 71 + s, closed: false });
    const [cx, cy] = onSph(s * .19, -.08);
    if (seen([cx, cy])) C.dab(L, cx, cy, r * .1, { col: P.rose, p: .55, seed: 51 + s, sq: .7 });
  }
  const [mx, my] = onSph(0, -.15); if (!seen([mx, my])) return;
  const wide = shot === 'cover' ? 1.35 : 1;   // the grin of someone who just found out they can breathe
  C.line(L, C.ellipse(mx, my - r * .04, r * .13 * wide, r * .07 * wide, 14, .35, Math.PI - .35), { col: P.line, w: Math.max(4, r * .035), p: .95, seed: 61 });
}

// Gills: three slits on each side of the neck, drawn where that side faces the camera; returns the centre and size of the visible set.
// At phone-feed size the slits read only when they are deep: a filled plum shape inside an indigo outline, never a thin scratch.
function gills(L, S) {
  const nk = you.neckM; let best = null;
  for (const side of [-1, 1]) {
    const a0 = side * 1.28, segs = [];
    for (let k = -1; k <= 1; k++) {
      const a = a0 + k * .5, pts = [];
      for (let i = 0; i <= 16; i++) { const u = i / 16, y = -.15 + .4 * u, aa = a + .05 * Math.sin(Math.PI * u) * side; pts.push(prW(new THREE.Vector3(.122 * Math.sin(aa), y, .122 * Math.cos(aa)).applyMatrix4(nk.matrixWorld))); }
      const seen = pts.map(p => idAt(S, p[0], p[1]) === R.neck);   // trim each slit to the part of the neck the camera can see
      let run = null, cur = null;
      seen.forEach((ok, i) => { if (ok) { cur = cur || [i, i]; cur[1] = i; if (!run || cur[1] - cur[0] > run[1] - run[0]) run = [...cur]; } else cur = null; });
      if (run && run[1] - run[0] >= 6) segs.push(pts.slice(run[0], run[1] + 1));
    }
    if (!segs.length) continue;
    segs.forEach((pts, i) => {
      const ln = pts.map(p => [p[0], p[1]]);
      C.line(L, ln, { col: P.line, w: 26, p: 1, seed: 800 + i + side * 10, closed: false, taper: .18 });   // indigo outline
      C.line(L, ln, { col: P.plumDeep, w: 15, p: 1, seed: 840 + i + side * 10, closed: false, taper: .16 });   // deep plum fill
    });
    const all = segs.flat(); const cx = all.reduce((s, p) => s + p[0], 0) / all.length, cy = all.reduce((s, p) => s + p[1], 0) / all.length;
    const rad = Math.max(...all.map(p => Math.hypot(p[0] - cx, p[1] - cy)));
    if (!best || segs.length > best.n) best = { x: cx, y: cy, r: rad, n: segs.length };
  }
  return best;
}

// Bubbles: paper-white circles with an outline (white things are not coloured), rising from the gills and the mouth
function bubbles(L, t, shot) {
  const nk = you.neckM, out = [];
  const src = [[.2, -.02, -.12]].map(p => new THREE.Vector3(...p).applyMatrix4(nk.matrixWorld));
  for (let i = 0; i < 9; i++) {
    const s = src[0], ph = (hash(i * 3.7) + t * .25) % 1, h = ph * (shot === 'cover' ? .75 : 1.6);
    const out_ = Math.sign(s.x) * (.08 + h * .35), p = new THREE.Vector3(s.x + out_ + (hash(i * 9.1) - .5) * .12 + .04 * Math.sin(t * 2 + i), s.y + .05 + h, s.z - h * .25 + (hash(i * 5.3) - .5) * .12);
    const q = prW(p); const d = cam.position.distanceTo(p);
    const rr = (.025 + .035 * hash(i * 1.3)) * (1 + ph) / d / Math.tan(cam.fov / 2 * Math.PI / 180) * H / 2;
    if (shot === 'cover' && q[1] < 610 + rr) continue;
    if (q[1] > BAND[0] - 30 && q[1] < BAND[1] + 30) continue;
    C.line(L, C.handCircle(q[0], q[1], rr, 40 + i, .1, 28), { col: P.line, w: Math.max(3.5, rr * .16), p: .9, seed: 60 + i, closed: false, taper: .2 });
    if (rr > 12) C.line(L, C.ellipse(q[0] - rr * .35, q[1] - rr * .35, rr * .32, rr * .32, 8, Math.PI * 1.05, Math.PI * 1.55), { col: P.deep, w: Math.max(3, rr * .1), p: .7, seed: 90 + i, closed: false });
  }
}

// The surface seen from just above it: a child's wavy line where the water starts
function surface(L, y0) {
  const far = new THREE.Vector3(); const dir = new THREE.Vector3(); cam.getWorldDirection(dir); dir.y = 0; dir.normalize();
  far.copy(cam.position).addScaledVector(dir, 80); far.y = y0; const hy = prW(far)[1];
  const pts = []; for (let x = -20; x <= W + 20; x += 10) pts.push([x, hy + 9 * Math.sin(x / 46) + 3 * Math.sin(x / 13 + 1)]);
  C.line(L, pts, { col: P.deep, w: 11, p: .95, seed: 501, closed: false, taper: 0 });
}

// ───────── blank paper: ragged holes erased from the wax layers
function raggedRect([x0, y0, x1, y1], seed, amp) {
  const pts = [], per = (x1 - x0) * 2 + (y1 - y0) * 2, n = Math.ceil(per / 18);
  for (let i = 0; i < n; i++) {
    let d = i / n * per, x, y, nx, ny;
    if (d < x1 - x0) { x = x0 + d; y = y0; nx = 0; ny = -1; }
    else if ((d -= x1 - x0) < y1 - y0) { x = x1; y = y0 + d; nx = 1; ny = 0; }
    else if ((d -= y1 - y0) < x1 - x0) { x = x1 - d; y = y1; nx = 0; ny = 1; }
    else { d -= x1 - x0; x = x0; y = y1 - d; nx = -1; ny = 0; }
    const o = (vnoise(i * .35 + seed) - .5) * 2 * amp; pts.push([x + nx * o, y + ny * o]);
  }
  return pts;
}
function bandHole() {   // full width; top and bottom edges ragged, as if the colouring stopped short of the words
  const pts = [];
  for (let x = -40; x <= W + 40; x += 20) pts.push([x, BAND[0] + (vnoise(x / 40 + 3) - .5) * 34 + 8]);
  for (let x = W + 40; x >= -40; x -= 20) pts.push([x, BAND[1] + (vnoise(x / 40 + 9) - .5) * 34 - 8]);
  return pts;
}
function erase(L, poly) {
  const g = L.g; g.save(); g.globalCompositeOperation = 'destination-out';
  const path = () => { g.beginPath(); poly.forEach(([x, y], i) => i ? g.lineTo(x, y) : g.moveTo(x, y)); g.closePath(); };
  g.globalAlpha = .55; g.lineWidth = 26; g.lineJoin = 'round'; path(); g.stroke();   // the colour thins out at the edge
  g.globalAlpha = 1; path(); g.fill(); g.restore();
}

// ───────── the callout: a red crayon ring around the exact part, a leader to a printed label on blank paper
const LABEL = 72;
function calloutPlace(gl, o) {
  const g = LY.tx.g; g.font = `400 ${LABEL}px "Patrick Hand"`; const tw = g.measureText(o.label).width;
  const lx = Math.min(W - 50 - tw, gl.x + 190 * o.side), ly = gl.y + 130;   // label to the side of the part, off the face
  return { label: o.label, x: lx, y: ly, tw, box: [lx - 26, ly - LABEL * .82 - 16, lx + tw + 26, ly + 26] };
}
function callout(La, Lt, gl, lab) {
  const rr = gl.r * 1.25 + 16;
  // ring: hand-drawn, not closed, starting and ending near the leader
  const a0 = Math.atan2(lab.y - gl.y, lab.x - gl.x) + .5;
  const ring = []; for (let i = 0; i <= 40; i++) { const a = a0 + i / 40 * Math.PI * 1.85; const k = 1 + .05 * Math.sin(a * 2 + 1); ring.push([gl.x + Math.cos(a) * rr * k, gl.y + Math.sin(a) * rr * .9 * k]); }
  C.line(La, ring, { col: P.red, w: 12, p: 1, seed: 701, closed: false, taper: .15, wob: .4 });
  // leader: from the ring's edge toward the label, a slight bow, ending at the label's top-left
  const ang = Math.atan2(lab.y - LABEL * .45 - gl.y, lab.x - 18 - gl.x);
  const s = [gl.x + Math.cos(ang) * rr * 1.02, gl.y + Math.sin(ang) * rr * .92], e = [lab.x - 14, lab.y - LABEL * .4];
  const m = [(s[0] + e[0]) / 2 + (e[1] - s[1]) * .12, (s[1] + e[1]) / 2 - (e[0] - s[0]) * .12];
  C.line(La, C.bez([s, m, m, e], 20), { col: P.red, w: 10, p: 1, seed: 702, closed: false, taper: .1, wob: .3 });
  C.dab(La, e[0], e[1], 9, { col: P.red, p: 1, seed: 703 });
  C.text(Lt, lab.label, lab.x, lab.y, { size: LABEL, col: P.line, p: 1, align: 'left', seed: 11, stroke: 2.5 });
}
// ───────── captions: printed on the band in the outline colour, centred, at most two lines
const CAP = 76;
function caption(L, lines) {
  const y0 = (BAND[0] + BAND[1]) / 2 - (lines.length - 1) * CAP * .55 + CAP * .32;
  lines.forEach((s, i) => C.text(L, s, W / 2, y0 + i * CAP * 1.1, { size: CAP, col: P.line, p: 1, seed: 21 + i, stroke: 2.5 }));
}

// ───────── the cover title: names the subject; the subject words carry the red
function title(L) {
  C.text(L, 'What if you could', W / 2, 190, { size: 112, col: P.line, p: 1, seed: 3, stroke: 4 });
  C.text(L, 'BREATHE', W / 2, 375, { size: 200, col: P.red, p: 1, seed: 4, stroke: 7, track: 6 });
  C.text(L, 'UNDERWATER?', W / 2, 540, { size: 158, col: P.red, p: 1, seed: 5, stroke: 6, track: 3 });
}

// Reading check: boxes of the printed words
export function texts(t, shot) {
  const S0 = SHOTS[shot], out = [];
  if (S0.caption) out.push({ id: 'cap', text: S0.caption.join(' '), x0: 60, y0: BAND[0], x1: W - 60, y1: BAND[1] });
  return out;
}
