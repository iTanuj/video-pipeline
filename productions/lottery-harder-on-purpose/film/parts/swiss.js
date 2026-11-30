// lt-money parts · swiss.js: palette, 12-column grid, the one precise ease, SVG helpers, clip-reveals, pencil (ring, line, written note).
// After Lemo-Opuscar swiss-motion (grid, ease, clip-reveal) and dataviz (pinned un-closed pencil rings) (MIT, Copyright (c) 2026 SecondFirst Pty Ltd, trading as LemoLab).
export const ACC = '#FF5A1F';
export const C = { page: '#EAE8E3', paper: '#FFFFFF', ink: '#111214', g1: '#C9C6BF', g2: '#8C8A85', grid: '#E4E1DA', pencil: '#4A4743', acc: ACC };
export const NS = 'http://www.w3.org/2000/svg';
export const clamp = (x, a = 0, b = 1) => Math.max(a, Math.min(b, x));
export const lerp = (a, b, t) => a + (b - a) * t;
export const seg = (t, a, b) => clamp((t - a) / (b - a));
// the one precise ease: cubic-bezier(.7,0,.2,1). The only other curve is linear.
export function bez(x1, y1, x2, y2) { return t => { t = clamp(t); let u = t; for (let i = 0; i < 8; i++) { const x = 3 * (1 - u) ** 2 * u * x1 + 3 * (1 - u) * u * u * x2 + u ** 3 - t; const dx = 3 * (1 - u) ** 2 * x1 + 6 * (1 - u) * u * (x2 - x1) + 3 * u * u * (1 - x2); if (Math.abs(dx) < 1e-6) break; u -= x / dx; u = clamp(u); } return 3 * (1 - u) ** 2 * u * y1 + 3 * (1 - u) * u * u * y2 + u ** 3; }; }
export const snap = bez(.7, 0, .2, 1);
// n eased steps over [a, b]: a numeral "climbs in" in snapped steps
export const steps = (t, a, b, n = 3) => { const p = seg(t, a, b) * n, k = Math.min(n - 1, Math.floor(p)); return p >= n ? 1 : (k + snap(p - k)) / n; };
export function rng(seed) { let a = seed >>> 0; return () => { a |= 0; a = a + 0x6D2B79F5 | 0; let t = Math.imul(a ^ a >>> 15, 1 | a); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; }; }
export function el(tag, attrs = {}, parent) { const e = document.createElementNS(NS, tag); for (const k in attrs) e.setAttribute(k, attrs[k]); if (parent) parent.appendChild(e); return e; }
export function txt(parent, s, attrs) { const e = el('text', attrs, parent); e.textContent = s; return e; }
export const show = (g, on) => g.setAttribute('display', on ? 'inline' : 'none');

// ---- grid: 1920×1080, 12 columns, 96 px margins, 24 px gutters (column 122), 24 px baseline ----
export const M = 96, G = 24, COL = (1920 - 2 * M - 11 * G) / 12;
export const cx = i => M + i * (COL + G);   // column start

// SVG defs: #graphite (grainy alpha so pencil reads as pencil, never vector)
export function defs(svg) {
  const d = el('defs', {}, svg);
  d.innerHTML = `<filter id="graphite" x="-5%" y="-5%" width="110%" height="110%">
    <feTurbulence type="fractalNoise" baseFrequency="0.9" numOctaves="2" seed="5" result="g"/>
    <feColorMatrix in="g" type="matrix" values="0 0 0 0 0  0 0 0 0 0  0 0 0 0 0  0 0 0 -2.6 2.15" result="gm"/>
    <feComposite in="SourceGraphic" in2="gm" operator="in"/></filter>`;
  return d;
}
let _id = 0; export const uid = p => p + (++_id);

// Clip-reveal: content rises out of a clip rect from below its baseline (never fades). set(p) with p 0→1.
export function riseText(parent, s, attrs, { rise = null } = {}) {
  const size = +attrs['font-size'], id = uid('rt'), y = +attrs.y;
  const cp = el('clipPath', { id }, parent); el('rect', { x: 0, y: y - size * 1.05, width: 1920, height: size * 1.32 }, cp);   // full width: works for any text-anchor
  const g = el('g', { 'clip-path': `url(#${id})` }, parent), t = txt(g, s, attrs), R = rise ?? size * 1.3;
  return { g, t, set: p => t.setAttribute('transform', `translate(0 ${R * (1 - p)})`) };
}
// Rule drawn linearly left → right (a caption row's 1 px rule).
export function rule(parent, x, y, w, { col = C.ink, sw = 1 } = {}) {
  const l = el('line', { x1: x, x2: x + w, y1: y, y2: y, stroke: col, 'stroke-width': sw }, parent);
  return { l, set: p => l.setAttribute('x2', x + w * clamp(p)) };
}
// Caption row: 1 px rule + a 24 px medium note (min 22 px so it reads at 1080p). set(t, t0).
export function captionRow(parent, x, y, w, s, { col = C.ink, size = 24 } = {}) {
  const r = rule(parent, x, y, w, { col }), n = riseText(parent, s, { x, y: y + size + 10, 'font-size': size, 'font-weight': 500, fill: col, 'letter-spacing': '0.01em' });
  return { set: (t, t0) => { r.set(seg(t, t0, t0 + 0.5)); n.set(snap(seg(t, t0 + 0.25, t0 + 0.6))); } };
}

// ---- pencil (dataviz): graphite, grain filter, wobble, rings never close. All drawn linearly via dash. ----
function drawable(p) { const L = p.getTotalLength(); p.setAttribute('stroke-dasharray', `${L} ${L + 10}`); p.setAttribute('stroke-dashoffset', L); return { p, set: k => p.setAttribute('stroke-dashoffset', L * (1 - clamp(k))) }; }
export function pencilRing(parent, x, y, rx, ry, seed, a0 = 0.35) {
  const r = rng(seed), pts = [], ph = r() * 6;
  for (let i = 0; i <= 64; i++) { const a = a0 + (Math.PI * 2 - 0.55) * i / 64; const k = 1 + 0.025 * Math.sin(a * 3 + ph) + (r() - 0.5) * 0.006; pts.push([x + Math.cos(a) * rx * k * (1 + i / 900), y + Math.sin(a) * ry * k]); }
  return drawable(el('path', { d: 'M' + pts.map(p => p.map(v => v.toFixed(1)).join(' ')).join(' L'), fill: 'none', stroke: C.pencil, 'stroke-width': 3.8, 'stroke-linecap': 'round', filter: 'url(#graphite)' }, parent));
}
export function pencilLine(parent, pts, seed, w = 3) {
  const r = rng(seed); let d = `M${pts[0][0]} ${pts[0][1]}`;
  for (let i = 1; i < pts.length; i++) { const [x0, y0] = pts[i - 1], [x1, y1] = pts[i]; d += ` Q${(x0 + x1) / 2 + (r() - 0.5) * 10} ${(y0 + y1) / 2 + (r() - 0.5) * 10} ${x1} ${y1}`; }
  return drawable(el('path', { d, fill: 'none', stroke: C.pencil, 'stroke-width': w, 'stroke-linecap': 'round', filter: 'url(#graphite)' }, parent));
}
// Written-on note: Archivo 500 graphite, rotated −1.5° to −2°, revealed left → right linearly as it is spoken.
export function pencilNote(parent, s, x, y, { size = 28, rot = -2 } = {}) {
  const g = el('g', { transform: `rotate(${rot} ${x} ${y})` }, parent), id = uid('pn');
  const t = txt(g, s, { x, y, 'font-size': size, 'font-weight': 500, fill: C.pencil });
  const w = t.getComputedTextLength() + 8;
  const cp = el('clipPath', { id }, g), r = el('rect', { x: x - 4, y: y - size * 1.1, width: 0, height: size * 1.5 }, cp);
  t.setAttribute('clip-path', `url(#${id})`);
  return { g, w, set: k => r.setAttribute('width', w * clamp(k)) };
}
