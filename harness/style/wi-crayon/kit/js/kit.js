// The kit's frame loop: a scene list (SCENE_SCHEMA.json) -> one crayon drawing per 1/12 s.
// Per drawing: pick the beat, show its set, place you / Stub / props from screen fractions on the beat's rest camera, move the camera,
// render the analysis image, trace, colour by region recipe, add the 2D faces and doodles, erase blank paper, print words, composite.
import { THREE, C, P, K, W, H, BAND, TITLE_BOTTOM, FOV, PAPER, prW, prL, idAt, placeAt, erase, eraseOutside, raggedRect, clamp, hash, vnoise } from './common.js';
import { makeComp } from '../engine/gl.js';
import { makeNPR, snap, shapes, silhouette, REG, REGM, RW, RH } from '../engine/npr.js';
import { seg, ss, eio } from '/core/lib.js';
import * as Y from './you.js';
import * as WD from './world.js';

let comp, N, scene, cam, rest, LY, SETS, CAT, SC, curBi = 0, LAST = null;
const HEAD_PX = 0.0797;   // head radius at scale 1, fraction of frame height (catalog you_size.head_r)
const YOU_H = Y.HEAD_R / HEAD_PX;   // world units per frame-height fraction (used as wh/hf for placement)

export async function init(scenes, catalog) {
  CAT = K.cat = catalog; SC = scenes;
  comp = makeComp(document.getElementById('gl'), W, H);
  N = makeNPR(); scene = K.scene = new THREE.Scene();
  cam = K.cam = new THREE.PerspectiveCamera(FOV, W / H, .05, 400);
  rest = new THREE.PerspectiveCamera(FOV, W / H, .05, 400);
  Y.buildYou(scene); Y.buildStub(scene); SETS = WD.buildSets(scene); WD.buildProps(scene);
  const L = () => C.layer();
  LY = K.LY = { bg: [L(), L()], ch: [L(), L()], fg: [L(), L()], ann: L(), tx: L(), sil: document.createElement('canvas'), knock: L() };
  LY.sil.width = RW; LY.sil.height = RH;
  // every catalog name must have an implementation here (a name in the docs that the renderer lacks would fail silently)
  const miss = [];
  for (const k of Object.keys(CAT.expressions)) if (!Y.EXPRESSIONS.includes(k)) miss.push('expression ' + k);
  for (const k of Object.keys(CAT.moves)) if (k !== '_' && !Y.MOVES[k]) miss.push('move ' + k);
  for (const k of Object.keys(CAT.settings)) if (!SETS[k]) miss.push('setting ' + k);
  for (const k of Object.keys(CAT.props)) if (k !== '_' && !WD.PROP_NAMES.includes(k)) miss.push('prop ' + k);
  if (miss.length) throw new Error('kit catalog names without an implementation: ' + miss.join(', '));
  try { await document.fonts.load('80px "Patrick Hand"', 'What if you could ABC abc ?'); } catch (e) { }
}

// ───────── timeline
const TR = .25;   // half a transition
export const lastLabel = () => LAST;
export function duration() { return SC.beats[SC.beats.length - 1].t_end; }
function beatAt(t) { const B = SC.beats; let i = B.findIndex(b => t >= b.t_start && t < b.t_end); if (i < 0) i = t < B[0].t_start ? 0 : B.length - 1; return i; }

function setRest(b) {
  rest.fov = FOV; rest.aspect = W / H; rest.position.set(0, 1.4, 0); rest.rotation.set(-.05, 0, 0, 'YXZ'); rest.updateProjectionMatrix(); rest.updateMatrixWorld(true);
}
// Camera move over the beat (u 0..1), relative to the rest camera; anchor = the world point to push toward
function moveCam(b, u, anchor, step) {
  cam.fov = FOV; cam.aspect = W / H; cam.position.copy(rest.position); cam.quaternion.copy(rest.quaternion);
  const mv = b.camera?.move || 'hold', e = ss(u);
  const toA = anchor.clone().sub(rest.position);
  if (mv === 'push-in' || mv === 'pull-out') { const z = CAT.camera[mv].zoom, k = mv === 'push-in' ? e : 1 - e; cam.position.addScaledVector(toA, (1 - 1 / z) * k); }
  if (mv === 'drift') { const a = (e - .5) * .24, piv = anchor; const off = cam.position.clone().sub(piv); off.applyAxisAngle(new THREE.Vector3(0, 1, 0), a); cam.position.copy(piv).add(off); cam.rotateOnWorldAxis(new THREE.Vector3(0, 1, 0), a); }
  if (mv === 'rise' || mv === 'truck-left' || mv === 'truck-right') {   // slide so things at the anchor's depth move by the catalog shift
    const d = toA.length(), span = 2 * d * Math.tan(FOV / 2 * Math.PI / 180);
    if (mv === 'rise') cam.position.y += CAT.camera.rise.shift_y * span * e;
    else { const right = new THREE.Vector3(1, 0, 0).applyQuaternion(rest.quaternion); cam.position.addScaledVector(right, (mv === 'truck-left' ? -1 : 1) * CAT.camera[mv].shift_x * span * W / H * e); }
  }
  if (mv === 'shake') { const k = 1 - clamp(u * (b.t_end - b.t_start) / .5); cam.position.x += (hash(step * 1.7) - .5) * .06 * k; cam.position.y += (hash(step * 2.3) - .5) * .06 * k; }
  cam.updateProjectionMatrix(); cam.updateMatrixWorld(true);
}

// ───────── one drawing
export function frame(t, opt = {}) {
  const step = Math.floor(t * 12 + 1e-6), tq = step / 12;
  C.BOIL.step = step; C.BOIL.amp = 0;
  // which beat, and the transition state
  let bi = beatAt(tq), trans = null;
  const B = SC.beats;
  if (!opt.cover) {
    const nx = B[bi + 1]; if (nx && nx.transition && nx.transition !== 'cut' && tq >= nx.t_start - TR) { trans = { type: nx.transition, p: (tq - (nx.t_start - TR)) / TR, out: true }; }
    const cu = B[bi]; if (cu.transition && cu.transition !== 'cut' && bi > 0 && tq < cu.t_start + TR) trans = { type: cu.transition, p: 1 - (tq - cu.t_start) / TR, out: false };
  }
  const b = B[bi], bu = tq - b.t_start, bd = b.t_end - b.t_start; curBi = bi;
  setRest(b);
  cam.position.copy(rest.position); cam.quaternion.copy(rest.quaternion); cam.updateMatrixWorld(true);
  const set = WD.showSet(b.setting, b.variant, tq);
  // you
  const yo = b.you, mods = yo.mods || [];
  const hp = placeAt(rest, yo.x, yo.y, Y.HEAD_R * 2, HEAD_PX * 2 * yo.scale);
  const facing = { front: 0, left: -.45, right: .45 }[yo.facing || 'front'];
  const side = yo.facing === 'left' ? -1 : 1;
  const tgtName = b.callout?.target;
  let pointSide = 1;
  if (tgtName && !tgtName.startsWith('you.')) { const tp = tgtName === 'sidekick' ? b.sidekick : (b.props || []).find(p => 'prop:' + p.name === tgtName); if (tp) pointSide = tp.x < yo.x ? -1 : 1; }
  const mvName = opt.cover ? 'idle' : (yo.move || 'idle');
  const pose = Y.poseFor(mvName, opt.cover ? 0 : bu - (yo.move_at || 0) < 0 ? 0 : bu - (yo.move_at || 0), { side, pointSide });
  Y.applyYou(hp, facing, pose, mods, tq);
  // Stub
  Y.stub.root.visible = !!b.sidekick;
  if (b.sidekick) { const s = b.sidekick; Y.poseStub(placeAt(rest, s.x, s.y, Y.STUB_H, CAT.sidekick.size * (s.scale || 1)), s.mood, bu); }
  // props
  WD.hideProps();
  for (const p of b.props || []) { const a = CAT.props[p.name]; WD.poseProp(p.name, placeAt(rest, p.x, p.y, 1, a.h * (p.scale || 1)), p.anim || 'none', bu, step); }
  scene.updateMatrixWorld(true);
  // camera
  let anchor = hp.clone();
  if (tgtName?.startsWith('prop:')) { const pp = (b.props || []).find(p => 'prop:' + p.name === tgtName); if (pp) anchor = placeAt(rest, pp.x, pp.y, 1, CAT.props[pp.name].h * (pp.scale || 1)); }
  else if (tgtName === 'sidekick' && b.sidekick) anchor = placeAt(rest, b.sidekick.x, b.sidekick.y, Y.STUB_H, CAT.sidekick.size * (b.sidekick.scale || 1));
  else if (tgtName && tgtName !== 'you.head') { const off = CAT.targets[tgtName]; anchor = hp.clone().add(new THREE.Vector3(0, -off.dy * Y.HEAD_R, 0)); }
  moveCam(b, opt.cover ? 0 : clamp(bu / bd), anchor, step);
  if (set.domeM) WD.showSet(b.setting, b.variant, tq);   // the dome follows the moved camera
  scene.updateMatrixWorld(true);

  // analysis render and the crayon redraw (same recipe as frame/scene.js)
  const S = K.S = snap(N, scene, cam), SH = shapes(S);
  for (const k of ['bg', 'ch', 'fg']) LY[k].forEach(C.clear);
  C.clear(LY.ann); C.clear(LY.tx);
  const order = Object.keys(SH).map(Number).sort((a, c) => SH[c].n - SH[a].n);
  for (const r of order) {
    const g = REG[r], s = SH[r]; if (!g || !s.rings.length) continue;
    const [F, Ln] = LY[g.grp];
    const p = g.p * (1.05 - .25 * s.shade), anchor_ = anc(r);
    if (!g.nofill) C.fill(F, s.rings, { col: g.col, p, ang: g.ang, gap: g.gap, w: g.w, over: g.over, seed: r * 7.3, anchor: anchor_, hand: 1, cross: g.cross, crossP: .55 });
    if (s.dark.length && !g.nofill) C.fill(F, s.dark, { col: g.col, p: Math.min(1, g.p + .15), ang: g.ang + 1.1, gap: g.gap * .8, w: g.w * .9, over: 3, seed: r * 7.3 + 50, anchor: anchor_ });
    if (g.ow) openLines(s.rings).forEach((l, i) => C.line(Ln, l, { col: P.line, w: g.ow, p: .92, seed: r * 13 + i, closed: false, taper: .08 }));
  }
  // the callout target (2D point, radius), computed first so comedy can keep off it
  let tgt = null;
  const gl = mods.includes('gills') ? Y.gills() : null;
  if (b.callout && !opt.cover) {
    if (tgtName === 'you.gills') tgt = gl ? [gl.x, gl.y, gl.r] : null;
    else if (tgtName.startsWith('you.')) tgt = Y.youTarget(tgtName);
    else if (tgtName === 'sidekick') { const c = prL(Y.stub.body, 0, .3, 0); tgt = [c[0], c[1], 80]; }
    else { const pn = tgtName.slice(5); if ((b.props || []).some(p => p.name === pn)) tgt = WD.propScreen(pn); }
  }
  const avoid = tgt ? [tgt[0], tgt[1], tgt[2] * 1.3 + 30] : null;
  // 2D: set doodles, prop details, faces, comedy
  set.doodle(LY.bg[1], tq, avoid);   // behind you and Stub: their silhouettes knock it out
  for (const p of b.props || []) WD.propDoodle(LY.ch[1], p.name, tq);
  const ex = opt.cover ? (SC.cover?.expression || yo.expression) : yo.expression;
  const mu = bu - (yo.move_at || 0);
  Y.face(ex, tq, { boing: mvName === 'what-if-boing' && !opt.cover ? mu : null, avoid, cheeks: pose.fx.cheeks });
  if (mvName === 'what-if-boing' && !opt.cover) Y.boingBrow(mu);
  if (!opt.cover) Y.moveFx(pose.fx, tq, avoid, side);
  if (b.sidekick) Y.stubFace(b.sidekick.mood, tq, bu);
  // blank paper for words: the caption band and everything below it, the label patch, the title's sky
  const holes = [];
  const capLines = b.caption ? wrapCaption(b.caption) : null;
  if (!opt.cover) { if (capLines) holes.push(paperHole('band')); holes.push(paperHole('below')); }   // below the band the page is blank paper, caption or not
  const showTitle = opt.cover || (bi === 0 && SC.cover && SC.cover.in_video !== false);
  if (showTitle) holes.push(titleHole());
  let lab = null;
  if (tgt && b.callout && !opt.cover) {
    lab = calloutFollow(bi, tgtName, b.callout.label, tgt, prL(Y.you.head, 0, 0, 0), Y.headScreen().r, bu);
    if (lab.k3 > 0) holes.push(labHole(lab));   // the patch is exactly as wide as the words written so far
  }
  if (opt.label) { const g = LY.tx.g, sz = opt.labelSize ?? 96; g.font = `400 ${sz}px "Patrick Hand"`; const tw = g.measureText(opt.label).width, ly = opt.labelY ?? 1560; holes.push(raggedRect([W / 2 - tw / 2 - 30, ly - sz * .85, W / 2 + tw / 2 + 30, ly + sz * .3], 41, 12)); }   // catalog sheets: the name on its own paper
  for (const hole of holes) for (const k of ['bg', 'ch', 'fg']) for (const Lr of LY[k]) erase(Lr, hole, hole.soft || 26);
  if (lab) callout(LY.ann, LY.tx, tgt, lab);
  if (capLines && !opt.cover) caption(LY.tx, capLines, bu);
  if (showTitle) title(LY.tx);
  if (opt.label) C.text(LY.tx, opt.label, W / 2, opt.labelY ?? 1560, { size: opt.labelSize ?? 96, col: P.line, p: 1, seed: 9, stroke: 3 });
  // transitions are drawn things: a scribble, an iris, an eraser
  if (trans) transition(trans, tq);
  // composite: paper, background, knock out characters, characters, knock out foreground, foreground, marks, words
  comp.paperCam(0, 0, 1);
  comp.begin(PAPER, [0, 0]);
  const knock = (regs, pad = 0) => { const g = LY.knock.g; C.clear(LY.knock); g.imageSmoothingEnabled = true; const sil = silhouette(S, regs, LY.sil);
    g.drawImage(sil, 0, 0, W, H);
    // pad the mask a little so no set-dressing ink survives at your body's edge (kelp never draws over you)
    if (pad) for (let i = 0; i < 8; i++) { const a = i / 8 * Math.PI * 2; g.drawImage(sil, Math.cos(a) * pad, Math.sin(a) * pad, W, H); }
    for (const h of holes) erase(LY.knock, h, h.soft || 26); if (trans) maskTrans(LY.knock, trans); comp.knock(LY.knock.c, PAPER, [0, 0]); };
  const grpRegs = k => new Set(REG.filter(g => g && g.grp === k).map(g => g.id));
  comp.crayon(LY.bg[0].c); comp.crayon(LY.bg[1].c);
  knock(grpRegs('ch'), 6); comp.crayon(LY.ch[0].c); comp.crayon(LY.ch[1].c);
  knock(grpRegs('fg')); comp.crayon(LY.fg[0].c); comp.crayon(LY.fg[1].c);
  comp.crayon(LY.ann.c); comp.crayon(LY.tx.c);
  comp.finish({ vig: .22, emb: .55, poff: [0, 0] });
  LAST = lab ? { beat: bi, target: tgtName, side: lab.side, k3: lab.k3, box: lab.box, x: lab.x, y: lab.y, tw: lab.tw, tgt: tgt ? [tgt[0], tgt[1], tgt[2]] : null } : null;
  return { beat: bi, target: tgt };
}

const _v = new THREE.Vector3();
function anc(r) {
  const g = REG[r]; if (g.noanc) return undefined;
  const m = REGM[r]?.find(x => { let o = x; while (o) { if (!o.visible) return false; o = o.parent; } return true; }); if (!m) return undefined;
  m.getWorldPosition(_v); _v.project(cam); const q = [(_v.x * .5 + .5) * W, (.5 - _v.y * .5) * H, _v.z];
  return Number.isFinite(q[0]) && Number.isFinite(q[1]) && q[2] < 1 && Math.abs(q[0]) < 1e5 && Math.abs(q[1]) < 1e5 ? [q[0], q[1]] : undefined;
}
function openLines(rings) {
  const out = [];
  for (const r of rings) {
    let cur = []; const on = ([x, y]) => x > 3 && x < W - 3 && y > 3 && y < H - 3;
    for (const p of r) { if (on(p)) cur.push(p); else { if (cur.length > 3) out.push(cur); cur = []; } }
    if (cur.length > 3) out.push(cur);
    if (out.length && r.every(on)) { out.pop(); out.push([...r, r[0]]); }
  }
  return out;
}

const CAP = 76, LABEL = 72;
const YOU_REGS = new Set([Y.R.skin, Y.R.neck, Y.R.shirt, Y.R.shorts, Y.R.hair]);
function wrapCaption(c) {
  const g = LY.tx.g; g.font = `400 ${CAP}px "Patrick Hand"`; const fit = s => g.measureText(s).width <= W - 120;
  if (Array.isArray(c)) return c;
  if (fit(c)) return [c];
  const w = c.split(' '); let best = null;
  for (let i = 1; i < w.length; i++) { const a = w.slice(0, i).join(' '), b = w.slice(i).join(' '); const m = Math.max(g.measureText(a).width, g.measureText(b).width); if (!best || m < best[0]) best = [m, [a, b]]; }
  return best ? best[1] : [c];
}
function caption(L, lines, bu) {
  const g = L.g; g.font = `400 ${CAP}px "Patrick Hand"`; const wmax = Math.max(...lines.map(s => g.measureText(s).width)), size = wmax > W - 100 ? CAP * (W - 100) / wmax : CAP;
  const y0 = (BAND[0] + BAND[1]) / 2 - (lines.length - 1) * size * .55 + size * .32, rv = clamp((bu + 1 / 24) / .2);   // written in over 2-3 drawings
  lines.forEach((s, i) => C.text(L, s, W / 2, y0 + i * size * 1.1, { size, col: P.line, p: 1, seed: 21 + i, stroke: 2.5, reveal: rv }));
}
function title(L) {
  const c = SC.cover || {}; const lead = c.lead || 'What if you could'; const words = (c.words || '').toUpperCase();
  const g = L.g; g.font = `400 200px "Patrick Hand"`;
  let lines = [words]; if (g.measureText(words).width > W - 120) { const w = words.split(' '); let best = null; for (let i = 1; i < w.length; i++) { const a = w.slice(0, i).join(' '), b = w.slice(i).join(' '); const m = Math.max(g.measureText(a).width, g.measureText(b).width); if (!best || m < best[0]) best = [m, [a, b]]; } if (best) lines = best[1]; }
  C.text(L, lead, W / 2, 175, { size: 112, col: P.line, p: 1, seed: 3, stroke: 4 });
  const wmax = Math.max(...lines.map(s => g.measureText(s).width)); const size = Math.min(200, 200 * (W - 110) / wmax, lines.length > 1 ? 175 : 200);
  lines.forEach((s, i) => C.text(L, s, W / 2, (lines.length > 1 ? 360 : 420) + i * size * .95, { size, col: P.red, p: 1, seed: 4 + i, stroke: size / 28, track: 4 }));
}
// Blank paper. From BAND[0] down the page is paper: the band itself while a caption shows, and always
// the strip below BAND[1] to the frame edge (no sand, legs or bubbles under the words). The title's sky is paper too.
function paperHole(from) {
  const pts = [], edge = from === 'band' ? BAND[0] : BAND[1], s = from === 'band' ? 3 : 9, off = from === 'band' ? 8 : -8;
  for (let x = -40; x <= W + 40; x += 20) pts.push([x, edge + (vnoise(x / 40 + s) - .5) * 34 + off]);
  pts.push([W + 40, H + 60], [-40, H + 60]);
  return pts;
}
function titleHole() { const pts = [[-40, -40], [W + 40, -40]]; for (let x = W + 40; x >= -40; x -= 20) pts.push([x, TITLE_BOTTOM - 20 + (vnoise(x / 40 + 5) - .5) * 30]); return pts; }

// label placement: chosen ONCE per callout (first drawing), then the box follows the target. Never re-scored.
// The last drawing's label box, read by tests/label_stability.mjs through window.labelBox().
const sideCache = new Map();   // "beatIndex|target" -> { sx, sy, ox, oy, tw, label }  (the chosen side and offset)
let lastSideKey = null;
function calloutFollow(bi, tgtName, label, tgt, hc, hr, bu) {
  const key = bi + '|' + tgtName;
  const [x, y, r] = tgt;
  let c = sideCache.get(key);
  if (!c) {
    // a new beat clears the cache unless the previous beat calls out the same target (then the side is kept)
    if (!sideCache.has(key)) { for (const k of sideCache.keys()) if (k.split('|')[0] !== String(bi)) sideCache.delete(k); }
    c = calloutPlace(tgt, label, hc, hr);
    sideCache.set(key, c); lastSideKey = key;
  }
  // offset from the target point at the moment the side was chosen
  const tx = x + c.ox, ty = y + c.oy;
  const alpha = .35;
  c.bx = c.bx == null ? tx : c.bx + (tx - c.bx) * alpha;
  c.by = c.by == null ? ty : c.by + (ty - c.by) * alpha;
  let lx = clamp(c.bx, 40, W - 40 - c.tw), ly = Math.min(c.by, BAND[0] - 50);
  ly = Math.max(ly, titleTop() + LABEL + 30);
  const k3 = clamp((bu - .8) / .45);
  return { label, x: lx, y: ly, tw: c.tw, side: c.side, k3, box: labBox(lx, ly, c.tw * k3) };
}
function titleTop() { return (SC.cover && curBi === 0 && SC.cover.in_video !== false) ? TITLE_BOTTOM : 0; }
function labBox(lx, ly, w) { return [lx - 26, ly - LABEL * .82 - 16, lx + Math.max(w, 0) + 26, ly + 26]; }
function labHole(lab) { const p = raggedRect(lab.box, 31, 16); p.soft = 12; return p; }   // a narrow collar: the usual 26 px edge would eat the part the ring points at
// choose a side once: four spots beside the target (level with it, then above it), scored; keep off your face,
// the band, the title and the frame edge. A spot whose full label does not fit is rejected (a label is never cut off).
function calloutPlace(tgt, label, hc, hr) {
  const g = LY.tx.g; g.font = `400 ${LABEL}px "Patrick Hand"`; const tw = g.measureText(label).width;
  const [x, y, r] = tgt, top = titleTop(), D = r * 1.25 + 92, up = r + 100;
  const cands = [
    { sx: 1, sy: 0, lx: x + D, ly: y + LABEL * .15 },            // beside the part, level with it
    { sx: -1, sy: 0, lx: x - D - tw, ly: y + LABEL * .15 },
    { sx: 1, sy: -1, lx: x + D * .5, ly: y - up },               // above the part, right then left
    { sx: -1, sy: -1, lx: x - D * .5 - tw, ly: y - up },
  ];
  const fits = ({ lx, ly }) => { const b = labBox(lx, ly, tw); return b[0] >= 24 && b[2] <= W - 24 && b[1] >= top + 12 && b[3] <= BAND[0] - 12; };
  const score = ({ lx, ly }) => { const bx = labBox(lx, ly, tw); let s = 0;
    if (bx[0] < 30) s += 30 - bx[0]; if (bx[2] > W - 30) s += bx[2] - (W - 30); if (bx[3] > BAND[0] - 20) s += 3 * (bx[3] - BAND[0] + 20); if (bx[1] < top + 20) s += 2 * (top + 20 - bx[1]);
    const cx = clamp(hc[0], bx[0], bx[2]), cy = clamp(hc[1], bx[1], bx[3]); const d = Math.hypot(cx - hc[0], cy - hc[1]); if (d < hr * 1.1) s += (hr * 1.1 - d) * 2;
    for (let yy = bx[1]; yy < bx[3]; yy += 12) for (let xx = bx[0]; xx < bx[2]; xx += 12) if (YOU_REGS.has(idAt(xx, yy))) s += 6;   // the patch must not cut into your body
    return s; };
  let pick = null, bs = Infinity;
  for (const c of cands) { if (!fits(c)) continue; const s = score(c); if (s < bs - 1) { bs = s; pick = c; } }
  if (!pick) pick = cands[0];   // nothing fits: clamp anyway (validate.py should have caught the place)
  const lx = clamp(pick.lx, 24, W - 24 - tw), ly = clamp(pick.ly, top + LABEL + 30, BAND[0] - 40);
  return { label, sx: pick.sx, sy: pick.sy, ox: lx - x, oy: ly - y, tw, side: pick.sx > 0 ? 'right' : 'left' };
}
function callout(La, Lt, tgt, lab) {
  const [x, y, r0] = tgt, rr = r0 * 1.25 + 16, k2 = lab.k3, k3 = lab.k3;
  const a0 = Math.atan2(lab.y - y, lab.x - x) + .5;
  const ring = []; for (let i = 0; i <= 40; i++) { const a = a0 + i / 40 * Math.PI * 1.85; const k = 1 + .05 * Math.sin(a * 2 + 1); ring.push([x + Math.cos(a) * rr * k, y + Math.sin(a) * rr * .9 * k]); }
  C.line(La, ring, { col: P.red, w: 12, p: 1, seed: 701, closed: false, taper: .15, wob: .4, draw: clamp(k3 * 2) });
  if (k3 <= 0) return;   // nothing but the ring before the words start: the leader waits for the first letter
  const lx = lab.x + lab.tw / 2 < x ? lab.x + lab.tw + 14 : lab.x - 14, ly = lab.y - LABEL * .4;
  const ang = Math.atan2(ly - y, lx - x), s = [x + Math.cos(ang) * rr * 1.02, y + Math.sin(ang) * rr * .92], e = [lx, ly];
  const m = [(s[0] + e[0]) / 2 + (e[1] - s[1]) * .12, (s[1] + e[1]) / 2 - (e[0] - s[0]) * .12];
  C.line(La, C.bez([s, m, m, e], 20), { col: P.red, w: 10, p: 1, seed: 702, closed: false, taper: .1, wob: .3, draw: k2 });
  if (k2 >= 1) C.dab(La, e[0], e[1], 9, { col: P.red, p: 1, seed: 703 });
  if (k3 > 0) C.text(Lt, lab.label, lab.x, lab.y, { size: LABEL, col: P.line, p: 1, align: 'left', seed: 11, stroke: 2.5, reveal: k3 });
}

// ───────── transitions (p: 0 = clear, 1 = fully covered at the cut)
function transPoly(tr) {
  const p = clamp(tr.p);
  if (tr.type === 'scribble-wipe') { const yb = -80 + p * (H + 160), pts = [[-40, -40], [W + 40, -40]]; for (let x = W + 40; x >= -40; x -= 30) pts.push([x, yb + (vnoise(x / 60 + 2) - .5) * 70]); return pts; }
  if (tr.type === 'eraser-swipe') { const xs = tr.out ? -200 + p * (W + 400) : W + 200 - p * (W + 400); const pts = []; if (tr.out) { pts.push([-40, -40], [xs + 150, -40], [xs - 150, H + 40], [-40, H + 40]); } else { pts.push([W + 40, -40], [xs + 150, -40], [xs - 150, H + 40], [W + 40, H + 40]); } return pts; }
  return null;
}
function transition(tr, tq) {
  const all = [...LY.bg, ...LY.ch, ...LY.fg, LY.ann, LY.tx];
  if (tr.type === 'iris') {
    const hc = prL(Y.you.head, 0, 0, 0), r = Math.max(0, (1 - ss(tr.p)) * 1500);
    for (const L of all) eraseOutside(L, hc[0], hc[1], r);
    if (r > 4) C.line(LY.tx, C.handCircle(hc[0], hc[1], r, 7, .05, 60), { col: P.line, w: 12, p: .95, seed: 720, closed: false });
    return;
  }
  const poly = transPoly(tr); if (!poly) return;
  for (const L of all) erase(L, poly);
  if (tr.type === 'scribble-wipe') C.fill(LY.tx, poly, { col: P.deep, p: .95, ang: .35, gap: 22, w: 26, over: 10, seed: 730 + Math.floor(tq * 12), hand: 1 });
  if (tr.type === 'eraser-swipe') { const e = poly[1][0], f = poly[2][0]; for (let i = 0; i < 9; i++) { const v = hash(i * 3.3), x = e + (f - e) * v + (hash(i) - .5) * 60, y = v * H; C.dab(LY.tx, x, y, 8 + 6 * hash(i * 7), { col: P.caramel, p: .8, seed: 740 + i }); } }
}
function maskTrans(L, tr) { if (tr.type === 'iris') { const hc = prL(Y.you.head, 0, 0, 0); eraseOutside(L, hc[0], hc[1], Math.max(0, (1 - ss(tr.p)) * 1500)); } else { const p = transPoly(tr); if (p) erase(L, p); } }

// ───────── catalog-sheet helpers
export function measureMove(mv, scale = 1) {   // how far the head travels during a move, in head radii (for catalog.json extents)
  const M = CAT.moves[mv]; setRest(); cam.position.copy(rest.position); cam.quaternion.copy(rest.quaternion); cam.updateMatrixWorld(true);
  const hp = placeAt(rest, .5, .4, Y.HEAD_R * 2, HEAD_PX * 2 * scale); let o = { drop: 0, rise: 0, spread: 0 };
  const r = HEAD_PX * H * scale;
  for (let u = 0; u <= M.dur + .4; u += 1 / 24) {
    const p = Y.poseFor(mv, u, { side: 1, pointSide: 1 }); Y.applyYou(hp, 0, p, [], u); scene.updateMatrixWorld(true);
    const c = prL(Y.you.head, 0, 0, 0); const dy = (c[1] - .4 * H) / r, dx = Math.abs(c[0] - .5 * W) / r;
    o.drop = Math.max(o.drop, dy); o.rise = Math.max(o.rise, -dy); o.spread = Math.max(o.spread, dx);
  }
  for (const k in o) o[k] = +o[k].toFixed(2); return o;
}
