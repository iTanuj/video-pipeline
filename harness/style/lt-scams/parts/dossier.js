// lt-scams parts · dossier.js: palette, SVG helpers, halftone, scissor-cut edges, paper + grain, dot wipe, caption bar.
// Techniques after Lemo-Opuscar halftone-dossier and spy-titles (MIT, Copyright (c) 2026 SecondFirst Pty Ltd, trading as LemoLab).
// Pure functions of their inputs: deterministic, no network. ES module.
export const ACC = '#FF5A1F';   // Lever Orange (BRAND.md)
export const C = { paper: '#EFE6D6', screen: '#F7F1E6', ink: '#161A22', over: '#A99F8F', fog: '#DCD1BE', sleeve: '#4A453F', acc: ACC };
export const NS = 'http://www.w3.org/2000/svg';
export const clamp = (x, a = 0, b = 1) => Math.max(a, Math.min(b, x));
export const lerp = (a, b, t) => a + (b - a) * t;
export const seg = (t, a, b) => clamp((t - a) / (b - a));
export const eOut = t => 1 - Math.pow(1 - clamp(t), 3);
export const eIn = t => clamp(t) ** 3;
export const eio = t => { t = clamp(t); return t < .5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2; };
export const back = (t, s = 1.4) => { t = clamp(t) - 1; return 1 + t * t * ((s + 1) * t + s); };   // restrained overshoot (STYLE §5: s 1.2–1.6)
export function rng(seed) { let a = seed >>> 0; return () => { a |= 0; a = a + 0x6D2B79F5 | 0; let t = Math.imul(a ^ a >>> 15, 1 | a); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; }; }
export function el(tag, attrs = {}, parent) { const e = document.createElementNS(NS, tag); for (const k in attrs) e.setAttribute(k, attrs[k]); if (parent) parent.appendChild(e); return e; }
export function txt(parent, s, attrs) { const e = el('text', attrs, parent); e.textContent = s; return e; }
export const tf = (g, x, y, s = 1, r = 0) => g.setAttribute('transform', `translate(${x} ${y}) rotate(${r}) scale(${s})`);
export const show = (g, on) => g.setAttribute('display', on ? 'inline' : 'none');   // display, not visibility: children set visible would leak through

// SVG filter defs every dossier page needs: #stampInk (ink grain + displacement), #paperShadow (cut-paper drop shadow).
export function defs(svg) {
  const d = el('defs', {}, svg);
  d.innerHTML = `
  <filter id="stampInk" x="-10%" y="-10%" width="120%" height="120%">
    <feTurbulence type="fractalNoise" baseFrequency="0.04" numOctaves="3" seed="11" result="w"/>
    <feDisplacementMap in="SourceGraphic" in2="w" scale="6" xChannelSelector="R" yChannelSelector="G" result="d"/>
    <feTurbulence type="fractalNoise" baseFrequency="0.55" numOctaves="3" seed="21" result="g"/>
    <feColorMatrix in="g" type="matrix" values="0 0 0 0 0  0 0 0 0 0  0 0 0 0 0  0 0 0 -9 6.2" result="gm"/>
    <feComposite in="d" in2="gm" operator="in"/>
  </filter>
  <filter id="paperShadow" x="-10%" y="-10%" width="130%" height="130%">
    <feGaussianBlur in="SourceAlpha" stdDeviation="5"/><feOffset dx="5" dy="6" result="b"/>
    <feFlood flood-color="#2A2218" flood-opacity="0.32"/><feComposite in2="b" operator="in" result="s"/>
    <feMerge><feMergeNode in="s"/><feMergeNode in="SourceGraphic"/></feMerge>
  </filter>`;
  return d;
}

// Halftone: rotated grid of dots, radius = density f(x,y) × step × maxK. One <path>. Step ≥ 14 px (moiré below that).
export function halftoneD({ x0 = 0, y0 = 0, w = 1920, h = 1080, step = 22, angle = 15, f, maxK = 0.64 }) {
  const a = angle * Math.PI / 180, ca = Math.cos(a), sa = Math.sin(a);
  const n = Math.ceil(Math.hypot(w, h) / step / 2) + 2; let d = '';
  for (let i = -n; i <= n; i++) for (let j = -n; j <= n; j++) {
    const u = i * step, v = j * step, x = x0 + w / 2 + u * ca - v * sa, y = y0 + h / 2 + u * sa + v * ca;
    if (x < x0 - step || x > x0 + w + step || y < y0 - step || y > y0 + h + step) continue;
    const s = clamp(f(x, y)); if (s < 0.05) continue; const r = s * step * maxK;
    d += `M${(x - r).toFixed(1)} ${y.toFixed(1)}a${r.toFixed(1)} ${r.toFixed(1)} 0 1 0 ${(2 * r).toFixed(1)} 0a${r.toFixed(1)} ${r.toFixed(1)} 0 1 0 ${(-2 * r).toFixed(1)} 0`;
  }
  return d;
}
export function halftone(parent, o) { return el('path', { d: halftoneD(o), fill: o.color || C.over, ...(o.attrs || {}) }, parent); }
// density fields
export const radial = (cx, cy, R, pw = 1.2) => (x, y) => Math.pow(clamp(1 - Math.hypot(x - cx, y - cy) / R), pw);
export const edge = (W = 1920, H = 1080, d = 260) => (x, y) => clamp(1 - Math.min(x, y, W - x, H - y) / d) ** 1.4;

// Scissor-cut edge (spy-titles): resample ~10 px, displace along the normal by smooth noise + a rare notch. Cut once, cache the string.
export function cutPath(pts, { amp = 1.8, seed = 1, stepPx = 10 } = {}) {
  const r = rng(seed), out = [], ph = [r() * 6.28, r() * 6.28];
  let acc = 0;
  for (let i = 0; i < pts.length; i++) {
    const [x0, y0] = pts[i], [x1, y1] = pts[(i + 1) % pts.length];
    const L = Math.hypot(x1 - x0, y1 - y0), n = Math.max(1, Math.round(L / stepPx));
    const nx = -(y1 - y0) / (L || 1), ny = (x1 - x0) / (L || 1);
    for (let k = 0; k < n; k++) {
      const u = k / n, s = acc + u * L;
      let dd = amp * (0.6 * Math.sin(s * 0.021 + ph[0]) + 0.4 * Math.sin(s * 0.057 + ph[1]));
      if (r() < 0.012) dd -= 1.6;
      out.push([x0 + (x1 - x0) * u + nx * dd, y0 + (y1 - y0) * u + ny * dd]);
    }
    acc += L;
  }
  return 'M' + out.map(p => p[0].toFixed(1) + ' ' + p[1].toFixed(1)).join(' L') + ' Z';
}
export function roundRect(x, y, w, h, r, n = 6) {
  const P = [], cs = [[x + w - r, y + r, -90], [x + w - r, y + h - r, 0], [x + r, y + h - r, 90], [x + r, y + r, 180]];
  for (const [cx, cy, a0] of cs) for (let i = 0; i <= n; i++) { const a = (a0 + 90 * i / n) * Math.PI / 180; P.push([cx + r * Math.cos(a), cy + r * Math.sin(a)]); }
  return P;
}

// Paper (built once, multiplied over everything) and grain (per frame, reseeded every 2 frames).
export function buildPaper(cv, seed = 3) {
  const ctx = cv.getContext('2d'), r = rng(seed), W = cv.width, H = cv.height;
  const small = document.createElement('canvas'); small.width = 96; small.height = 54;
  const sctx = small.getContext('2d'), sim = sctx.createImageData(96, 54);
  for (let i = 0; i < sim.data.length; i += 4) { const v = 243 + r() * 12; sim.data[i] = sim.data[i + 1] = sim.data[i + 2] = v; sim.data[i + 3] = 255; }
  sctx.putImageData(sim, 0, 0); ctx.imageSmoothingEnabled = true; ctx.drawImage(small, 0, 0, W, H);
  const b = ctx.getImageData(0, 0, W, H);
  for (let i = 0; i < b.data.length; i += 4) { const n = (r() - 0.5) * 22; b.data[i] = clamp(b.data[i] + n, 0, 255); b.data[i + 1] = clamp(b.data[i + 1] + n, 0, 255); b.data[i + 2] = clamp(b.data[i + 2] + n - 4, 0, 255); }
  ctx.putImageData(b, 0, 0);
  const gr = ctx.createRadialGradient(W / 2, H / 2, H * .39, W / 2, H / 2, H * 1.06);
  gr.addColorStop(0, 'rgba(255,255,255,0)'); gr.addColorStop(1, 'rgba(120,100,80,0.30)');
  ctx.fillStyle = gr; ctx.fillRect(0, 0, W, H);
  ctx.strokeStyle = 'rgba(140,120,100,0.16)'; ctx.lineWidth = 3; ctx.beginPath(); ctx.moveTo(W / 2, 0); ctx.lineTo(W / 2 + 2, H); ctx.stroke();
}
export function drawGrain(cv, frame) {
  const ctx = cv.getContext('2d'), W = cv.width, H = cv.height; ctx.clearRect(0, 0, W, H);
  const r = rng(1000 + Math.floor(frame / 2));
  ctx.fillStyle = 'rgba(250,244,232,0.7)';
  for (let i = 0; i < 420; i++) { ctx.beginPath(); ctx.arc(r() * W, r() * H, 0.6 + r() * 1.6, 0, 7); ctx.fill(); }
  ctx.fillStyle = 'rgba(22,26,34,0.22)';
  for (let i = 0; i < 70; i++) { ctx.beginPath(); ctx.arc(r() * W, r() * H, 0.6 + r() * 1.2, 0, 7); ctx.fill(); }
}

// Dot wipe (~0.44 s): a coarse grid of circles grows with a diagonal delay to FULL cover at u = 0.5, then shrinks away.
// Swap the scene underneath at u = 0.5. Max radius = 0.75 × cell (> half the diagonal), so the cut never shows.
export function dotWipe(parent, { cell = 96, color = C.over, W = 1920, H = 1080 } = {}) {
  const g = el('g', { fill: color }, parent), dots = [];
  for (let y = 0; y <= H + cell; y += cell) for (let x = 0; x <= W + cell; x += cell) {
    const d = (x / W * 0.6 + y / H * 0.4) * 0.2;   // diagonal delay 0..0.2
    dots.push({ d, e: el('circle', { cx: x, cy: y, r: 0 }, g) });
  }
  const R = cell * 0.75;
  return u => {   // u: 0..1 through the wipe; outside, the wipe is hidden
    show(g, u > 0 && u < 1);
    for (const p of dots) { const grow = eio(seg(u, p.d, p.d + 0.3)), shrink = eio(seg(u, 0.5 + p.d, 0.8 + p.d)); p.e.setAttribute('r', (R * grow * (1 - shrink)).toFixed(1)); }
  };
}

// Caption bar = the subtitle: ink pill, overprint-grey offset shadow, paper text Archivo 800, the keyword in orange.
// parts: [[text, isKeyword], ...]. Returns {g, w}. Place with tf(g, cx, cy).
export function captionBar(parent, parts, { size = 42, padX = 36, h = 74 } = {}) {
  const g = el('g', {}, parent);
  const sh = el('rect', { rx: 14, fill: C.over, style: 'mix-blend-mode:multiply' }, g), bar = el('rect', { rx: 14, fill: C.ink }, g);
  const ct = el('text', { 'font-size': size, 'font-weight': 800 }, g);
  parts.forEach(([s, key]) => { const sp = el('tspan', { fill: key ? C.acc : C.paper }, ct); sp.textContent = s; });
  const tw = ct.getComputedTextLength(), w = tw + padX * 2;
  ct.setAttribute('x', -tw / 2); ct.setAttribute('y', size * 0.36);
  for (const [r, o] of [[sh, 7], [bar, 0]]) { r.setAttribute('x', -w / 2 + o); r.setAttribute('y', -h / 2 + o); r.setAttribute('width', w); r.setAttribute('height', h); }
  return { g, w, text: parts.map(p => p[0]).join('') };
}
// Caption entrance: the only thing allowed a fade (first 0.12 s); rises 40 px with a slight scale settle.
export function captionIn(cap, t, t0, x, y) {
  const p = seg(t, t0, t0 + 0.4);
  cap.g.setAttribute('opacity', t < t0 ? 0 : seg(t, t0, t0 + 0.12));
  tf(cap.g, x, y + 40 * (1 - eOut(p)), lerp(0.85, 1, back(p)), -0.6 * (1 - p));
}

// Clip-rise: content rises out of a mask whose bottom edge is a fixed line (no fade). Returns {g, set(dy)}.
let _clipN = 0;
export function clipRise(parent, { x = 0, y = 0, w = 1920, h = 400 } = {}) {
  const id = 'cr' + (++_clipN);
  const cp = el('clipPath', { id }, parent); el('rect', { x, y, width: w, height: h }, cp);
  const outer = el('g', { 'clip-path': `url(#${id})` }, parent), g = el('g', {}, outer);
  return { g, set: dy => g.setAttribute('transform', `translate(0 ${dy})`) };
}
