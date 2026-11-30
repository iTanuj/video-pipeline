// Soft Toy 3D: materials, the "you" character, and the underwater set. Everything is primitives:
// capsules, spheres, rounded boxes, tori. No textures from files, no generated images.
import * as THREE from 'three';
import { RoundedBoxGeometry } from 'three/addons/geometries/RoundedBoxGeometry.js';

// ---------- palette (STYLE.md §3) ----------
export const PAL = {
  waterTop: '#7FE3F0', waterMid: '#2BA7C9', waterDeep: '#0E4E86',
  sand: '#D9AE78', skin: '#E9A97F', skinWarm: '#F0B48E', hair: '#4A2C2A',
  shirt: '#FFC23D', shirtBand: '#2EC4B6', fins: '#3D7BFF', gills: '#FF8FA3', gillsIn: '#C2456A',
  eyeW: '#FFFDF7', iris: '#5B3A26', mouth: '#7A2E35', cheek: '#FF8E8E',
  rockA: '#8E7CF0', rockB: '#5FB8A8', coralA: '#FF9F6B', coralB: '#FF6FA8', coralC: '#FFD166', kelp: '#4CC17A',
  fishA: '#B48CFF', fishB: '#7EE0B0', red: '#E0342A', ink: '#14305A', cream: '#FFF6E6',
};

// ---------- the toy material: soft physical plastic/vinyl + caustics + a cool rim ----------
export const U = { time: { value: 0 }, caustic: { value: 1 }, rimDir: { value: new THREE.Vector3(.6, .55, -.6).normalize() },
  rimColor: { value: new THREE.Color('#8FE6FF') } };
const CAUSTIC_GLSL = `
uniform float uTime, uCaustic, uCauAmt, uRimAmt; uniform vec3 uRimDir, uRimColor; varying vec3 vWPos;
vec2 h2(vec2 p){ p = vec2(dot(p, vec2(127.1, 311.7)), dot(p, vec2(269.5, 183.3))); return fract(sin(p) * 43758.5453); }
float cellEdge(vec2 p){ vec2 i = floor(p), f = fract(p); float d1 = 8., d2 = 8.;
  for (int y = -1; y <= 1; y++) for (int x = -1; x <= 1; x++) { vec2 g = vec2(x, y); vec2 o = h2(i + g); o = .5 + .42 * sin(uTime * .7 + 6.2831 * o);
    float d = length(g + o - f); if (d < d1) { d2 = d1; d1 = d; } else if (d < d2) d2 = d; }
  return d2 - d1; }
float caustic(vec2 p){ p += .35 * sin(p.yx * 1.3 + uTime * .4);
  float a = 1. - smoothstep(0., .16, cellEdge(p)); float b = 1. - smoothstep(0., .2, cellEdge(p * 1.63 + 4.7));
  return a * a * .75 + b * b * .45; }
`;
export function toyMat(color, o = {}) {
  const m = new THREE.MeshPhysicalMaterial({ color, roughness: o.roughness ?? .55, sheen: o.sheen ?? .35, sheenRoughness: .6,
    sheenColor: new THREE.Color(color).lerp(new THREE.Color('#ffffff'), .5), clearcoat: o.clearcoat ?? .08, clearcoatRoughness: .35,
    envMapIntensity: o.env ?? .55, transparent: !!o.opacity, opacity: o.opacity ?? 1, emissive: o.emissive || '#000000', emissiveIntensity: o.ei ?? 1 });
  const cau = o.cau ?? 1, rim = o.rim ?? 1;
  m.onBeforeCompile = s => {
    Object.assign(s.uniforms, { uTime: U.time, uCaustic: U.caustic, uRimDir: U.rimDir, uRimColor: U.rimColor, uCauAmt: { value: cau }, uRimAmt: { value: rim } });
    s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vWPos;')
      .replace('#include <project_vertex>', `#include <project_vertex>
        vec4 wq = vec4(transformed, 1.);
        #ifdef USE_INSTANCING
          wq = instanceMatrix * wq;
        #endif
        vWPos = (modelMatrix * wq).xyz;`);
    s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\n' + CAUSTIC_GLSL)
      .replace('#include <lights_fragment_end>', `#include <lights_fragment_end>
        { vec3 nW = inverseTransformDirection(normal, viewMatrix);
          float up = smoothstep(-.25, .9, nW.y);
          float c = caustic(vWPos.xz * .42 + vec2(0., vWPos.y * .2));
          reflectedLight.directDiffuse += diffuseColor.rgb * vec3(1., .97, .85) * c * up * uCaustic * uCauAmt * 2.2; }`)
      .replace('#include <emissivemap_fragment>', `#include <emissivemap_fragment>
        { vec3 nW = inverseTransformDirection(normal, viewMatrix); vec3 V = normalize(vViewPosition);
          float fr = pow(1. - clamp(dot(normal, V), 0., 1.), 2.6);
          totalEmissiveRadiance += uRimColor * fr * smoothstep(-.35, .7, dot(nW, uRimDir)) * .9 * uRimAmt; }`);
  };
  m.customProgramCacheKey = () => `toy${cau}${rim}`;
  return m;
}

// ---------- geometry helpers ----------
const SEG = 48;
export const sphere = (r, mat, sx = 1, sy = 1, sz = 1) => { const m = new THREE.Mesh(new THREE.SphereGeometry(r, SEG, SEG / 2 + 8), mat); m.scale.set(sx, sy, sz); return m; };
export const capsule = (r, len, mat) => new THREE.Mesh(new THREE.CapsuleGeometry(r, len, 12, 32), mat);
export const rbox = (w, h, d, r, mat) => new THREE.Mesh(new RoundedBoxGeometry(w, h, d, 6, r), mat);
const shade = m => { m.traverse(o => { if (o.isMesh) { o.castShadow = true; o.receiveShadow = true; } }); return m; };
// put a child on a sphere's surface (centre c, radius r) at yaw/pitch, facing outward, pushed out by `out`
function onSurface(obj, c, r, yaw, pitch, out = 0) {
  const n = new THREE.Vector3(Math.sin(yaw) * Math.cos(pitch), Math.sin(pitch), Math.cos(yaw) * Math.cos(pitch));
  obj.position.copy(c).addScaledVector(n, r + out);
  obj.lookAt(obj.position.clone().add(n)); return n;
}

// ---------- the "you" character ----------
// Local units: head radius .95; origin at the hip. Returns { group, anchors } where anchors are Object3Ds for callouts.
export function makeYou(o = {}) {
  const g = new THREE.Group(), A = {};
  const skin = toyMat(PAL.skin, { roughness: .6, sheen: .5 }), hair = toyMat(PAL.hair, { roughness: .7, sheen: .6 });
  const shirt = toyMat(PAL.shirt, { roughness: .5 }), band = toyMat(PAL.shirtBand), fin = toyMat(PAL.fins, { roughness: .4, clearcoat: .3 });
  // body: a squat capsule
  const body = capsule(.56, .5, shirt); body.scale.set(1, 1, .88); g.add(body);
  const belt = new THREE.Mesh(new THREE.TorusGeometry(.53, .07, 16, 64), band); belt.rotation.x = Math.PI / 2; belt.position.y = -.12; belt.scale.set(1, .88, 1); g.add(belt);
  // head
  const HC = new THREE.Vector3(0, 1.38, .02), HR = .95;
  const head = sphere(HR, skin); head.position.copy(HC); g.add(head);
  // hair: a cap tipped back, a soft front swoop of three blobs, one tuft on top
  const cap = new THREE.Mesh(new THREE.SphereGeometry(HR * 1.035, SEG, 32, 0, Math.PI * 2, 0, 1.25), hair);
  cap.position.copy(HC); cap.rotation.x = -.42; g.add(cap);
  [[-.38, .62, .55, .26], [.02, .72, .6, .3], [.4, .64, .52, .24]].forEach(([x, y, z, r]) => { const b = sphere(r, hair, 1.25, .8, .9); b.position.set(x, HC.y + y, HC.z + z - .02); b.rotation.z = -x * .8; g.add(b); });
  // ears
  for (const s of [-1, 1]) { const e = sphere(.17, skin, .55, 1, .9); e.position.set(s * .93, HC.y - .02, -.05); g.add(e); }
  // eyes: big, slightly tall, set wide and low
  for (const s of [-1, 1]) {
    const eg = new THREE.Group(); onSurface(eg, HC, HR, s * .37, .02, -.1); g.add(eg);
    const scl = sphere(.27, toyMat(PAL.eyeW, { roughness: .25, clearcoat: .6, cau: .3, rim: .3, sheen: 0 }), .92, 1.12, .62); eg.add(scl);
    const iris = sphere(.175, toyMat(PAL.iris, { roughness: .3, clearcoat: 1, cau: .2, rim: 0, sheen: 0 }), 1, 1.08, .4); iris.position.set(s * -.01, -.01, .13); eg.add(iris);
    const pup = sphere(.095, toyMat('#170d08', { roughness: .2, clearcoat: 1, cau: 0, rim: 0, sheen: 0 }), 1, 1.08, .4); pup.position.set(s * -.01, -.01, .175); eg.add(pup);
    const hl = new THREE.MeshBasicMaterial({ color: '#ffffff' });
    const h1 = sphere(.05, hl); h1.position.set(.06, .07, .215); eg.add(h1);
    const h2 = sphere(.024, hl); h2.position.set(-.05, -.07, .21); eg.add(h2);
    const brow = capsule(.035, .16, hair); onSurface(brow, HC, HR, s * .36, .37, .0); brow.rotateZ(Math.PI / 2 + s * .18); g.add(brow);
    const ck = new THREE.Mesh(new THREE.CircleGeometry(.13, 32), new THREE.MeshBasicMaterial({ color: PAL.cheek, transparent: true, opacity: .45, depthWrite: false }));
    onSurface(ck, HC, HR, s * .62, -.2, .012); ck.scale.set(1.25, .8, 1); g.add(ck);
  }
  const nose = sphere(.1, toyMat(PAL.skinWarm, { sheen: .5 }), 1.1, .85, 1); onSurface(nose, HC, HR, 0, -.1, -.03); g.add(nose);
  const mouth = new THREE.Mesh(new THREE.TorusGeometry(.13, .034, 16, 40, Math.PI), toyMat(PAL.mouth, { cau: .3 }));
  onSurface(mouth, HC, HR, 0, -.33, -.015); mouth.rotateZ(Math.PI); g.add(mouth);
  // gills: three soft arcs on each side of the jaw, just under and behind the ear
  const gillM = toyMat(PAL.gills, { roughness: .45, emissive: PAL.gills, ei: .12 }), gillIn = toyMat(PAL.gillsIn, { roughness: .6 });
  for (const s of [-1, 1]) {
    const gg = new THREE.Group(); onSurface(gg, HC, HR, s * 1.3, -.5, -.01); g.add(gg);
    for (let i = 0; i < 3; i++) {
      const arc = new THREE.Mesh(new THREE.TorusGeometry(.25 - i * .025, .042, 14, 40, Math.PI * .85), gillM);
      arc.position.set(0, .15 - i * .14, 0); arc.rotation.z = Math.PI * .075 + Math.PI; arc.scale.set(1, .55, 1); gg.add(arc);
      const slit = new THREE.Mesh(new THREE.TorusGeometry(.25 - i * .025, .016, 8, 40, Math.PI * .8), gillIn);
      slit.position.set(0, .13 - i * .14, -.014); slit.rotation.z = Math.PI * .1 + Math.PI; slit.scale.set(1, .55, 1); gg.add(slit);
    }
    const an = new THREE.Object3D(); an.position.set(0, .02, .02); gg.add(an); A[s < 0 ? 'gillR' : 'gillL'] = an;   // gillL is on the character's +x side
  }
  // arms and hands
  const armL = new THREE.Group(), armR = new THREE.Group();
  for (const [arm, s] of [[armL, 1], [armR, -1]]) {
    arm.position.set(s * .5, .38, 0); g.add(arm);
    const up = capsule(.16, .5, shirt); up.position.y = -.3; arm.add(up);
    const hand = sphere(.19, skin, 1, 1.05, .9); hand.position.y = -.68; arm.add(hand);
    const thumb = sphere(.08, skin); thumb.position.set(-s * .13, -.6, .09); arm.add(thumb);
  }
  armL.rotation.z = o.armL ?? 1.1; armR.rotation.z = -(o.armR ?? 1.1); armL.rotation.x = o.armLx ?? 0; armR.rotation.x = o.armRx ?? 0;
  // legs with flippers
  for (const s of [-1, 1]) {
    const leg = new THREE.Group(); leg.position.set(s * .24, -.62, 0); g.add(leg);
    const l = capsule(.17, .32, skin); l.position.y = -.25; leg.add(l);
    const f = rbox(.42, .1, .78, .05, fin); f.position.set(s * .03, -.55, .2); f.rotation.x = .35; leg.add(f);
    leg.rotation.x = s * (o.kick ?? .25); leg.rotation.z = s * .08;
  }
  shade(g);
  return { group: g, anchors: A, head, arms: [armL, armR] };
}

// ---------- the set ----------
export function makeSky(scene) {
  const m = new THREE.ShaderMaterial({ side: THREE.BackSide, depthWrite: false, fog: false,
    uniforms: { top: { value: new THREE.Color(PAL.waterTop) }, mid: { value: new THREE.Color(PAL.waterMid) }, deep: { value: new THREE.Color(PAL.waterDeep) } },
    vertexShader: `varying vec3 vD; void main(){ vD = normalize(position); gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.); }`,
    fragmentShader: `varying vec3 vD; uniform vec3 top, mid, deep; void main(){ float y = vD.y;
      vec3 c = y > .05 ? mix(mid, top, smoothstep(.05, .75, y)) : mix(mid, deep, smoothstep(.05, -.45, y)); gl_FragColor = vec4(c, 1.); }` });
  const s = new THREE.Mesh(new THREE.SphereGeometry(200, 32, 16), m); s.renderOrder = -1; scene.add(s); return s;
}
function rng(seed) { let s = seed >>> 0; return () => ((s = Math.imul(s ^ (s >>> 15), 2246822519) + 0x9e3779b9 >>> 0) / 4294967296); }
export function makeFloor(scene) {
  const geo = new THREE.PlaneGeometry(80, 80, 200, 200); geo.rotateX(-Math.PI / 2);
  const p = geo.attributes.position;
  for (let i = 0; i < p.count; i++) { const x = p.getX(i), z = p.getZ(i); p.setY(i, .18 * Math.sin(x * .6 + z * .25) + .12 * Math.sin(z * .9 - x * .3) + .05 * Math.sin(x * 2.1)); }
  geo.computeVertexNormals();
  const fl = new THREE.Mesh(geo, toyMat(PAL.sand, { roughness: .9, sheen: .2, rim: .2, cau: .9, env: .35 })); fl.receiveShadow = true; scene.add(fl); return fl;
}
export function blobShadow(scene, x, z, r, op = .35, y = .2) {
  // a soft radial shadow decal (shader alpha, so it survives the transparent pass in any order)
  const m = new THREE.Mesh(new THREE.PlaneGeometry(r * 2, r * 2), new THREE.ShaderMaterial({ transparent: true, depthWrite: false, uniforms: { op: { value: op } },
    vertexShader: `varying vec2 vUv; void main(){ vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.); }`,
    fragmentShader: `varying vec2 vUv; uniform float op; void main(){ float d = length(vUv - .5) * 2.; float a = op * pow(1. - smoothstep(0., 1., d), 1.6); gl_FragColor = vec4(.04, .16, .28, a); }` }));
  m.rotation.x = -Math.PI / 2; m.position.set(x, y, z); m.renderOrder = 1; scene.add(m); return m;
}
export function rock(scene, x, z, s, col, sq = .6) {
  const m = sphere(1, toyMat(col, { roughness: .7, sheen: .4 }), s * 1.2, s * sq, s); m.position.set(x, s * sq * .45, z); m.rotation.y = x * 1.7; shade(m); scene.add(m); return m;
}
// a coral: a cluster of capsules growing up and out, with round tips
export function coral(scene, x, z, s, col, seed = 1) {
  const g = new THREE.Group(), r = rng(seed), mat = toyMat(col, { roughness: .5, sheen: .5 });
  const n = 5 + Math.floor(r() * 3);
  for (let i = 0; i < n; i++) {
    const len = .5 + r() * .9, c = capsule(.16 + r() * .06, len, mat), a = (i / n) * Math.PI * 2, tilt = .15 + r() * .5;
    c.position.set(Math.cos(a) * .18 * tilt * 3, (len / 2 + .16) * Math.cos(tilt), Math.sin(a) * .18 * tilt * 3);
    c.rotation.set(Math.sin(a) * tilt, 0, -Math.cos(a) * tilt); g.add(c);
  }
  g.position.set(x, 0, z); g.scale.setScalar(s); shade(g); scene.add(g); return g;
}
// kelp: a chain of capsules swaying
export function kelp(scene, x, z, h, seed = 1) {
  const g = new THREE.Group(), r = rng(seed), mat = toyMat(PAL.kelp, { roughness: .55, sheen: .6 }); let y = 0, px = 0;
  const n = Math.round(h / .55);
  for (let i = 0; i < n; i++) { const c = capsule(.11, .42, mat); const sw = Math.sin(i * .6 + seed) * .12 * i / n; px += sw;
    c.position.set(px, y + .3, 0); c.rotation.z = -sw * 2; g.add(c);
    if (i % 2 === 1) { const lf = sphere(.2, mat, .45, 1, .2); lf.position.set(px + (i % 4 === 1 ? .2 : -.2), y + .3, 0); lf.rotation.z = (i % 4 === 1 ? -1 : 1) * .7; g.add(lf); }
    y += .5; }
  g.position.set(x, 0, z); g.rotation.y = r() * 3; shade(g); scene.add(g); return g;
}
// a small round toy fish (not any real species' markings)
export function fish(scene, x, y, z, s, col, ry = 0) {
  const g = new THREE.Group(), mat = toyMat(col, { roughness: .45, clearcoat: .25 });
  g.add(sphere(.5, mat, 1.25, 1, .7));
  const tail = sphere(.3, mat, .4, 1, .25); tail.position.x = -.68; g.add(tail);
  const fin = sphere(.18, mat, 1, .5, .3); fin.position.set(.05, .45, 0); g.add(fin);
  for (const s2 of [-1, 1]) { const e = sphere(.13, toyMat(PAL.eyeW, { roughness: .2, clearcoat: .6, cau: 0 })); e.position.set(.33, .1, s2 * .26); g.add(e);
    const p = sphere(.07, toyMat('#150c08', { roughness: .2, clearcoat: 1, cau: 0, rim: 0 })); p.position.set(.4, .1, s2 * .33); g.add(p); }
  g.position.set(x, y, z); g.scale.setScalar(s); g.rotation.y = ry; shade(g); scene.add(g); return g;
}
// bubbles: clear spheres with a bright rim and one highlight
export function bubbles(scene, pts) {
  const mat = new THREE.MeshPhysicalMaterial({ color: '#dffaff', roughness: .05, metalness: 0, transparent: true, opacity: .28, envMapIntensity: 1.6, clearcoat: 1 });
  mat.onBeforeCompile = s => { s.fragmentShader = s.fragmentShader.replace('#include <emissivemap_fragment>', `#include <emissivemap_fragment>
      { float fr = pow(1. - clamp(dot(normal, normalize(vViewPosition)), 0., 1.), 2.2); totalEmissiveRadiance += vec3(.75, .97, 1.) * fr * 1.6; diffuseColor.a = max(diffuseColor.a, fr * .9); }`); };
  const hl = new THREE.MeshBasicMaterial({ color: '#ffffff' }), g = new THREE.Group();
  for (const [x, y, z, r] of pts) { const b = sphere(r, mat); b.position.set(x, y, z); g.add(b);
    const h = sphere(r * .2, hl, 1, .7, .5); h.position.set(x - r * .4, y + r * .45, z + r * .75); g.add(h); }
  scene.add(g); return g;
}
// floating particles: tiny opaque spheres so the depth of field blurs them into bokeh
export function particles(scene, n, box, seed = 7, avoid = null) {
  const r = rng(seed), m = new THREE.InstancedMesh(new THREE.IcosahedronGeometry(1, 2), new THREE.MeshBasicMaterial({ color: '#c6eef6' }), n), M = new THREE.Matrix4();
  const c = new THREE.Vector3(), p = new THREE.Vector3(); if (avoid) avoid.getWorldPosition(c);
  for (let i = 0; i < n; i++) { const s = .018 + r() * r() * .05; p.set(box[0] + r() * (box[1] - box[0]), box[2] + r() * (box[3] - box[2]), box[4] + r() * (box[5] - box[4]));
    if (avoid && Math.hypot(p.x - c.x, p.y - c.y) < 1.6) p.x += (p.x < c.x ? -1 : 1) * 1.6;   // keep the face clear
    M.makeScale(s, s, s).setPosition(p); m.setMatrixAt(i, M); }
  scene.add(m); return m;
}
// light shafts from the surface: additive soft quads (blurred further by the depth of field)
export function shafts(scene, list) {
  const c = document.createElement('canvas'); c.width = 64; c.height = 256; const x = c.getContext('2d');
  const gx = x.createLinearGradient(0, 0, 64, 0); gx.addColorStop(0, 'rgba(255,255,255,0)'); gx.addColorStop(.5, 'rgba(255,255,255,1)'); gx.addColorStop(1, 'rgba(255,255,255,0)');
  x.fillStyle = gx; x.fillRect(0, 0, 64, 256); x.globalCompositeOperation = 'destination-in';
  const gy = x.createLinearGradient(0, 0, 0, 256); gy.addColorStop(0, 'rgba(0,0,0,1)'); gy.addColorStop(1, 'rgba(0,0,0,0)'); x.fillStyle = gy; x.fillRect(0, 0, 64, 256);
  const tex = new THREE.CanvasTexture(c), g = new THREE.Group();
  for (const [px, pz, w, op, tilt] of list) {
    const m = new THREE.Mesh(new THREE.PlaneGeometry(w, 26), new THREE.MeshBasicMaterial({ map: tex, transparent: true, opacity: op, blending: THREE.AdditiveBlending, depthWrite: false, color: '#fff3d6', fog: false }));
    m.position.set(px, 13, pz); m.rotation.z = tilt; g.add(m);
  }
  scene.add(g); return g;
}
