// Shared state and helpers for the wi-crayon kit. The look is the engine's (engine/ is ../frame/engine, unchanged).
import * as THREE from 'three';
import * as C from '../engine/crayon.js';
import { RW } from '../engine/npr.js';
import { clamp, hash, vnoise } from '/core/lib.js';

export const W = 1080, H = 1920, BAND = [1380, 1700], TITLE_BOTTOM = 640;
export const FOV = 50, TANH = Math.tan(FOV / 2 * Math.PI / 180);
export const PAPER = [0.957, 0.937, 0.890];

// The crayon box (STYLE.md §3) plus a few crayons the extra settings need. Red belongs to the callout and the cover words only.
export const P = {
  line: '#2c2f6b', water: '#8cc3e8', deep: '#4f86c6', grass: '#6cb24a', olive: '#8a8f3a', lemon: '#f2d43a',
  caramel: '#d9932f', earth: '#5e3b25', cream: '#f4c49a', plum: '#8a4f8c', plumDeep: '#6B2A5C', rose: '#ec8a9a', white: '#ffffff',
  night: '#3b4a8a', slate: '#8b8fa8', orchid: '#c48bbd', sand: '#e8c98a', moon: '#e9e2c4', sky: '#a9d3ef',
  red: '#e52d28',
};

export const K = { cam: null, scene: null, S: null, LY: null, cat: null };   // camera, scene, this drawing's analysis, layers, catalog

export const cyl = (a, b, h, n = 20) => new THREE.CylinderGeometry(a, b, h, n);
export const sph = (r, ...a) => new THREE.SphereGeometry(r, 28, 18, ...a);
export const box = (x, y, z) => new THREE.BoxGeometry(x, y, z);
export const grp = (parent, x = 0, y = 0, z = 0) => { const g = new THREE.Group(); g.position.set(x, y, z); parent.add(g); return g; };
export const put = (parent, m, x = 0, y = 0, z = 0) => { m.position.set(x, y, z); parent.add(m); return m; };

const _v = new THREE.Vector3();
export const prW = v => { _v.copy(v).project(K.cam); return [(_v.x * .5 + .5) * W, (.5 - _v.y * .5) * H, _v.z]; };
export const prL = (obj, x, y, z) => prW(new THREE.Vector3(x, y, z).applyMatrix4(obj.matrixWorld));
export const idAt = (x, y) => (x < 0 || y < 0 || x >= W || y >= H) ? 0 : K.S.id[Math.floor(y / 2) * RW + Math.floor(x / 2)];
export const inBand = y => y > BAND[0] - 20 && y < BAND[1] + 20;
export const bump = (u, a, b) => { const k = clamp((u - a) / (b - a)); return Math.sin(Math.PI * k); };
export const osc = (u, f, d) => u < 0 ? 0 : Math.exp(-d * u) * Math.cos(2 * Math.PI * f * u);

// Place an object so a point of it lands on screen fraction (x, y) at the size asked: a world height wh shown as hf of the frame height.
// Uses the beat's rest camera, so camera moves give real parallax afterwards.
export function placeAt(rest, x, y, wh, hf) {
  const d = wh / (hf * 2 * TANH);
  const ndc = new THREE.Vector3(x * 2 - 1, 1 - y * 2, .5).unproject(rest).sub(rest.position).normalize();
  const fwd = new THREE.Vector3(); rest.getWorldDirection(fwd);
  return rest.position.clone().addScaledVector(ndc, d / ndc.dot(fwd));
}

// Blank paper: erase wax inside a polygon (the colour thins out at the edge; a number = that collar width in px)
export function erase(L, poly, soft = true) {
  const g = L.g; g.save(); g.globalCompositeOperation = 'destination-out';
  const path = () => { g.beginPath(); poly.forEach(([x, y], i) => i ? g.lineTo(x, y) : g.moveTo(x, y)); g.closePath(); };
  if (soft) { g.globalAlpha = .55; g.lineWidth = soft === true ? 26 : soft; g.lineJoin = 'round'; path(); g.stroke(); }
  g.globalAlpha = 1; path(); g.fill(); g.restore();
}
export function eraseOutside(L, cx, cy, r) {   // everything outside a circle back to paper (the iris)
  const g = L.g; g.save(); g.globalCompositeOperation = 'destination-out'; g.beginPath(); g.rect(-10, -10, W + 20, H + 20);
  for (let i = 0; i <= 48; i++) { const a = -i / 48 * Math.PI * 2, rr = r * (1 + .03 * Math.sin(a * 3 + 1)); i ? g.lineTo(cx + Math.cos(a) * rr, cy + Math.sin(a) * rr) : g.moveTo(cx + Math.cos(a) * rr, cy + Math.sin(a) * rr); }
  g.closePath(); g.fill('evenodd'); g.restore();
}
export function raggedRect([x0, y0, x1, y1], seed, amp) {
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
export function star(cx, cy, r, rot = 0, k = .45, n = 5) {
  const out = []; for (let i = 0; i <= n * 2; i++) { const a = rot - Math.PI / 2 + i * Math.PI / n, rr = i % 2 ? r * k : r; out.push([cx + Math.cos(a) * rr, cy + Math.sin(a) * rr]); } return out;
}
export function drop(cx, cy, r, ang = 0) {   // a teardrop pointing along ang
  const out = []; for (let i = 0; i <= 24; i++) { const a = i / 24 * Math.PI * 2, k = Math.pow(Math.abs(Math.sin(a / 2)), 1.6); const x = Math.cos(a) * r * (1 + .9 * (1 - k)) - r * .2, y = Math.sin(a) * r * k; out.push([cx + x * Math.cos(ang) - y * Math.sin(ang), cy + x * Math.sin(ang) + y * Math.cos(ang)]); }
  return out;
}
// a paper-white doodle (white things are not coloured): outline only, like the bubbles
export const bubble = (L, x, y, r, seed, col = P.line) => C.line(L, C.handCircle(x, y, r, seed, .1, 28), { col, w: Math.max(3.5, r * .16), p: .9, seed, closed: false, taper: .2 });
export { THREE, C, clamp, hash, vnoise };
