// Soft Toy 3D: two shots of "What if you could breathe underwater?" rendered with the real style code.
// ?shot=style (mid-video moment with a callout and a caption) or ?shot=cover (first frame / thumbnail).
import * as THREE from 'three';
import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js';
import { makePost } from './post.js';
import * as T from './toy.js';
import { W, H, caption, callout, coverTitle } from './overlay.js';

const shot = new URLSearchParams(location.search).get('shot') || 'style';
const SS = 2;   // internal supersampling
const renderer = new THREE.WebGLRenderer({ canvas: document.getElementById('gl'), antialias: false, preserveDrawingBuffer: true });
renderer.setPixelRatio(1); renderer.setSize(W * SS, H * SS, false);
renderer.shadowMap.enabled = true; renderer.shadowMap.type = THREE.VSMShadowMap;
renderer.toneMapping = THREE.NeutralToneMapping; renderer.toneMappingExposure = .92;

const scene = new THREE.Scene();
scene.fog = new THREE.FogExp2(T.PAL.waterMid, .035);
const pm = new THREE.PMREMGenerator(renderer); scene.environment = pm.fromScene(new RoomEnvironment(), .04).texture;
T.makeSky(scene);

// lights (STYLE.md §2): warm key from the surface, cool rim from behind, soft sky/ground fill
const key = new THREE.DirectionalLight('#FFE3B8', 2.6); key.position.set(-6, 14, 7); key.castShadow = true;
key.shadow.mapSize.set(2048, 2048); key.shadow.radius = 14; key.shadow.blurSamples = 20; key.shadow.bias = -.0004;
Object.assign(key.shadow.camera, { left: -9, right: 9, top: 9, bottom: -9, near: 1, far: 40 }); scene.add(key);
const rim = new THREE.DirectionalLight('#8EE4FF', 2.2); rim.position.set(7, 6, -8); scene.add(rim);
T.U.rimDir.value.copy(rim.position).normalize();
scene.add(new THREE.HemisphereLight('#B5F1FF', '#1E5C7E', .9));

const cam = new THREE.PerspectiveCamera(36, W / H, .1, 300);
let you, focusObj, overlay;

T.makeFloor(scene);
// background set, the same reef for both shots
T.rock(scene, -4.2, -5, 1.6, T.PAL.rockA); T.rock(scene, 3.8, -7, 2.2, T.PAL.rockB); T.rock(scene, 5.5, -2.5, 1.1, T.PAL.rockA, .7);
T.rock(scene, -6.5, -10, 2.6, T.PAL.rockB);
T.coral(scene, -3.2, -3.2, 1.1, T.PAL.coralA, 3); T.coral(scene, 2.6, -4.4, 1.3, T.PAL.coralB, 5); T.coral(scene, 4.6, -1.2, .8, T.PAL.coralC, 9);
T.coral(scene, -5, -1.2, .9, T.PAL.coralB, 11); T.coral(scene, 1.2, -9, 1.6, T.PAL.coralC, 13);
T.kelp(scene, -5.6, -4, 6, 2); T.kelp(scene, -4.6, -6.5, 8, 4); T.kelp(scene, 6.2, -5.5, 7, 6); T.kelp(scene, 4.2, -9.5, 9, 8);
T.shafts(scene, [[-4.5, -13, 3, .3, .2], [-.8, -15, 2.2, .22, .14], [3.2, -14, 3.6, .26, .08], [6.5, -12, 2, .18, .02]]);


if (shot === 'style') {
  const y = T.makeYou({ armL: 1.25, armR: .9, armLx: -.25, armRx: .35, kick: .35 }); you = y;
  y.group.position.set(-.55, 2.3, 0); y.group.rotation.set(.06, -.72, -.08); scene.add(y.group);
  T.blobShadow(scene, -.4, 0, 1.4, .8, .42);
  T.fish(scene, 2.3, 4.6, -2.2, .55, T.PAL.fishA, -2.6); T.fish(scene, -2.6, 1.3, 1.6, .45, T.PAL.fishB, .5);
  scene.updateMatrixWorld(true); T.bubbles(scene, chain(y.anchors.gillL, y.head, 6, .12, .08, .03));
  T.bubbles(scene, [[-1.8, 5.8, -1, .12], [2.6, 2.3, -1.6, .1]]);
  cam.position.set(.1, 2.75, 10.6); cam.lookAt(.1, 2.05, 0);
  focusObj = y.anchors.gillL;
  overlay = (c, P) => {
    const a = P(y.anchors.gillL);
    callout(c, a.x, a.y, a.x + 60, a.y - 300, 'Gills', 'pull oxygen from water');
    caption(c, ['Water holds about 30 times', 'less oxygen than air.']);
  };
} else {
  const y = T.makeYou({ armL: 2.35, armR: 2.2, armLx: -.2, armRx: -.2, kick: .5 }); you = y;
  y.group.position.set(.05, 1.55, 0); y.group.rotation.set(.1, -.42, .04); scene.add(y.group);
  T.blobShadow(scene, .1, .2, 1.4, .8, .5);
  // the bold image: a big rising chain of bubbles from the gills
  scene.updateMatrixWorld(true); T.bubbles(scene, chain(y.anchors.gillL, y.head, 6, .16, .09, .05));
  T.fish(scene, -2.1, 3.5, -1.5, .5, T.PAL.fishA, .3);
  cam.position.set(.12, 2.6, 7.3); cam.lookAt(.12, 3.25, 0);
  focusObj = y.head;
  overlay = c => coverTitle(c, 'What if you could', ['BREATHE', 'UNDERWATER?']);
}

// particles are placed last so they can keep clear of the character's face
T.particles(scene, 420, [-9, 9, .2, 11, -12, 6], 7, you.head);
const post = makePost(renderer, scene, cam, W, H, { ssaa: SS, ao: true, aoRadius: .6, aoScale: 1.2, aoAmt: .7, bloom: .32, bloomRadius: .7, bloomThreshold: .9 });
post.vig.uniforms.amt.value = .28; post.vig.uniforms.sat.value = 1.05; post.vig.uniforms.contrast.value = .05;

// a chain of bubbles leaving a gill: rising, drifting out to the side and toward the camera, growing as they rise
function chain(anchor, head, n, drift, r0, grow) {
  const a = new THREE.Vector3(), h = new THREE.Vector3(); anchor.getWorldPosition(a); head.getWorldPosition(h);
  const out = a.clone().sub(h).setY(0).normalize(), pts = []; let up = .1, r = r0;
  for (let i = 0; i < n; i++) { const k = .38 + r + drift * i * (1 + .3 * Math.sin(i * 2.1));
    pts.push([a.x + out.x * k, a.y + up, a.z + out.z * k + .35, r]); up += r * 2.3 + .12; r += grow; }
  return pts;
}
function project(o) { const v = new THREE.Vector3(); o.getWorldPosition(v); v.project(cam); return { x: (v.x * .5 + .5) * W, y: (-v.y * .5 + .5) * H }; }

window.render = async (t = 0) => {
  T.U.time.value = 3.2 + t;
  scene.updateMatrixWorld(true); cam.updateMatrixWorld();
  const fp = new THREE.Vector3(); focusObj.getWorldPosition(fp);
  post.dof.focus = fp.distanceTo(cam.position); post.dof.aper = 60; post.dof.maxCoc = 14;
  post.composer.render();
  const c = document.getElementById('ui').getContext('2d'); c.clearRect(0, 0, W, H); overlay(c, project);
};
await document.fonts.load('700 100px Fredoka'); await document.fonts.load('600 100px Fredoka'); await document.fonts.load('500 100px Fredoka');
await window.render(0);
window.READY = true;
