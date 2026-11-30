// Film engine: measured word times, the music grid, scenes with wipes, the statement layer (subtitles as layout), caption rows,
// the badge, and the sound-event list. Everything is a pure function of t (any frame renders alone, in any order).
import { C, M, G, COL, cx, el, txt, seg, snap, steps, lerp, clamp, uid, riseText, rule, pencilRing, pencilLine, pencilNote } from '../parts/swiss.js';
export { C, M, G, COL, cx, el, txt, seg, snap, steps, lerp, clamp, uid, riseText, rule, pencilRing, pencilLine, pencilNote };

export const FPS = 24;
export let WORDS = [], LINES = [], LINE = {};
export async function loadData() {
  WORDS = await (await fetch('brief/words.json')).json();
  LINES = await (await fetch('brief/lines.json')).json();
  for (const l of LINES) LINE[l.id] = { ...l, words: [] };
  for (const w of WORDS) LINE[w.line].words.push(w);
  window.__LINE = LINE;
  try { const r = await fetch('nudge.json'); NUDGE = r.ok ? await r.json() : []; } catch { NUDGE = []; }
}
export let NUDGE = [];
export const norm = s => s.toLowerCase().replace(/[^a-z0-9']/g, '').replace(/'s$/, "'s");
// start time of a word in a line: w('L02', 'ten'), second occurrence 'balls#2'; end time with we()
function findWord(line, key) {
  const [k, n] = key.split('#'), ws = LINE[line].words; let c = 0;
  for (const x of ws) if (norm(x.w) === norm(k) && ++c === (+n || 1)) return x;
  throw new Error(`word "${key}" not in ${line}`);
}
export const wraw = (line, key) => findWord(line, key).start;
export const w = (line, key) => q(findWord(line, key).start);
export const we = (line, key) => q(findWord(line, key).end);
export const ls = line => q(LINE[line].start);
export const le = line => q(LINE[line].end);

// —— music grid (TREATMENT §7): onsets snap to the nearest sixteenth of the section's grid, then to a whole frame ——
export const MUSIC = [
  { t0: 0, start: 2.60, bpm: 120 },        // hook + A + B: main (Tuesday Vibraphone, 120 BPM, first downbeat at track 0.04 s)
  { t0: 128.2, start: 128.20, bpm: 118 },  // C + D: lift
  { t0: 264.5, start: 264.50, bpm: 90 },   // E: calm
  { t0: 330.26, start: 330.30, bpm: 120 }, // F: main again (hard stop on the downbeat at 374.30)
  { t0: 385.8, start: 385.85, bpm: 120 },  // F end: main returns under "Same two dollars"
];
export const sec = t => { let s = MUSIC[0]; for (const m of MUSIC) if (t >= m.t0 - 0.05) s = m; return s; };
export const fr = t => Math.round(t * FPS) / FPS;
export function q(t) { const s = sec(t), d = 60 / s.bpm / 4; return fr(s.start + Math.round((t - s.start) / d) * d); }
export const beat = t => 60 / sec(t).bpm;           // a beat at t
export const E8 = t => 30 / sec(t).bpm;             // an eighth at t (snap duration)

// —— sound events (exported by events.mjs to the mixer) ——
export const EV = [];
export const ev = (t, type, o = {}) => { EV.push({ t: +t.toFixed(4), type, ...o }); return t; };

// —— helpers ——
export const svg = () => document.getElementById('stage');
export function T(parent, s, x, y, size, { w = 500, fill = C.ink, anchor = 'start', ls: lsp = null, extra = {} } = {}) {
  const a = { x, y, 'font-size': size, 'font-weight': w, fill, 'text-anchor': anchor, ...extra };
  if (lsp != null) a['letter-spacing'] = lsp; else if (size >= 56) a['letter-spacing'] = size >= 160 ? '-0.045em' : '-0.02em';
  return txt(parent, s, a);
}
// rise(parent, s, x, y, size, opts) → {set(t, t0)}: clip-reveal from below the baseline, an eighth long
export function rise(parent, s, x, y, size, o = {}) {
  const a = { x, y, 'font-size': size, 'font-weight': o.w ?? 500, fill: o.fill ?? C.ink, 'text-anchor': o.anchor ?? 'start' };
  if (o.ls != null) a['letter-spacing'] = o.ls; else if (size >= 56) a['letter-spacing'] = size >= 160 ? '-0.045em' : '-0.02em';
  const r = riseText(parent, s, a);
  return { ...r, at: (t, t0, d = 0.28) => r.set(snap(seg(t, t0, t0 + d))), climb: (t, t0, d = 0.42, n = 3) => r.set(steps(t, t0, t0 + d, n)) };
}
export function rect(parent, x, y, w_, h, fill, extra = {}) { return el('rect', { x, y, width: Math.max(0, w_), height: Math.max(0, h), fill, ...extra }, parent); }
export const vis = (e, on) => e.setAttribute('visibility', on ? 'visible' : 'hidden');
export const tr = (e, x, y, s = 1) => e.setAttribute('transform', `translate(${x} ${y})${s !== 1 ? ` scale(${s})` : ''}`);
// knife cut: a 3 px ink line drawn across in 0.1 s, held one frame, gone; returns the cut time (hide the element at t >= cut)
export function knife(parent, x1, y1, x2, y2, t0) {
  const l = el('line', { x1, y1, x2: x1, y2: y1, stroke: C.ink, 'stroke-width': 3, 'stroke-linecap': 'square' }, parent);
  ev(t0, 'knife');
  return { cut: t0 + 0.125, set: t => { const p = seg(t, t0, t0 + 0.1); vis(l, t >= t0 && t < t0 + 0.2); l.setAttribute('x2', lerp(x1, x2, p)); l.setAttribute('y2', lerp(y1, y2, p)); } };
}
// pencil helpers that also register their sound
export function ring(parent, x, y, rx, ry, seed, t0, d = 0.6) { const r = pencilRing(parent, x, y, rx, ry, seed); ev(t0, 'pencil', { d }); return { set: t => r.set(seg(t, t0, t0 + d)) }; }
export function pline(parent, pts, seed, t0, d = 0.3, wd = 3) { const r = pencilLine(parent, pts, seed, wd); ev(t0, 'pencil', { d }); return { set: t => r.set(seg(t, t0, t0 + d)) }; }
export function note(parent, s, x, y, t0, { size = 30, rot = -2, d = null } = {}) {
  const n = pencilNote(parent, s, x, y, { size, rot }), dd = d ?? Math.max(0.4, s.length * 0.045); ev(t0, 'pencil', { d: dd });
  return { ...n, set: t => n.set(seg(t, t0, t0 + dd)) };
}
// 2D camera: keys [[t, x, y, s]] = the frame centre and zoom; moves between keys with the precise ease over d seconds
export function camera(g, keys, d = 0.8) {
  return t => {
    let [_, x, y, s] = keys[0];
    for (let i = 1; i < keys.length; i++) { const [tk, xk, yk, sk] = keys[i], p = snap(seg(t, tk, tk + d)); x = lerp(x, xk, p); y = lerp(y, yk, p); s = lerp(s, sk, p); }
    g.setAttribute('transform', `translate(960 540) scale(${s}) translate(${-x} ${-y})`);
  };
}

// —— scenes ——
// scene(id, t0, {layout: 'spread'|'paper'|'page', tr: 'wipe'|'cut', fig}, build(g) → draw(t))
export const SCENES = [];
export function scene(id, t0, opts, build) { SCENES.push({ id, t0: fr(t0), ...opts, build }); }
const PAPER_X = { spread: cx(4) - G, paper: 0, page: 1920 };
let root, figRows = [];
export function buildScenes(rootG) {
  root = rootG;
  SCENES.sort((a, b) => a.t0 - b.t0);
  SCENES.forEach((s, i) => {
    s.t1 = i + 1 < SCENES.length ? SCENES[i + 1].t0 : 1e9;
    s.wipe = (s.tr ?? 'wipe') === 'wipe' && i > 0 ? 0.42 : 0;
    const id = uid('sc'), cp = el('clipPath', { id }, root);
    s.clip = el('rect', { x: 0, y: 0, width: 1920, height: 1080 }, cp);
    s.g = el('g', { 'clip-path': `url(#${id})` }, root);
    rect(s.g, 0, 0, 1920, 1080, C.page);
    const px = PAPER_X[s.layout ?? 'spread'];
    if (px < 1920) rect(s.g, px, 0, 1920 - px, 1080, C.paper);
    if (s.grid !== false && px < 1920) {   // faint construction grid on the paper (STYLE §2 "grid lines while building"): columns only
      const gr = el('g', { stroke: C.grid, 'stroke-width': 1 }, s.g);
      for (let k = 0; k < 12; k++) for (const x of [cx(k), cx(k) + COL]) if (x > px) el('line', { x1: x, x2: x, y1: 0, y2: 1080 }, gr);
    }
    s.content = el('g', {}, s.g);
    s.draw = s.build(s.content, s) || (() => {});
    // holds found in the proxy (tools/holds.py → nudge.json): push in 1% on every other beat inside each hold
    s.ticks = [];
    for (const [a, b] of NUDGE) { if (b <= s.t0 || a >= s.t1) continue; for (let x = Math.max(a, s.t0 + 0.3) + 0.35; x < Math.min(b, s.t1 - 0.25); x += 1.0) s.ticks.push(q(x)); }
    s.ticks = s.ticks.slice(0, 12);
    s.focus ??= (s.layout === 'page' ? [760, 560] : [960, 560]);
    if (s.wipe) ev(s.t0, 'paper');
  });
}
export function renderScenes(t) {
  for (const s of SCENES) {
    const on = t >= s.t0 && t < s.t1 + (SCENES[SCENES.indexOf(s) + 1]?.wipe ?? 0) + 1 / FPS;
    s.g.setAttribute('display', on ? 'inline' : 'none');
    if (!on) continue;
    s.clip.setAttribute('width', s.wipe ? 1920 * snap(seg(t, s.t0, s.t0 + s.wipe)) : 1920);
    s.draw(t);
    if (s.ticks.length) { let k = 0; for (const x of s.ticks) k += snap(seg(t, x, x + 0.25)); const z = 1 + Math.min(0.008, 0.03 / s.ticks.length) * k, [fx, fy] = s.focus; s.content.setAttribute('transform', `translate(${fx} ${fy}) scale(${z}) translate(${-fx} ${-fy})`); }
  }
}

// —— statement layer (STYLE §4): grey lead-in 28/500 + key phrase 56/800, each word on its own onset ——
// spec: { lead, say: 'Two dollars. / Longer odds.' (' / ' = line break; token 'show|spoken' times 'show' on the spoken word), x, y, w, size, until }
export const STATEMENTS = [];
export function buildStatements(layer, table) {
  const ids = Object.keys(table).sort();
  ids.forEach((id) => {
    const sp = table[id]; if (!sp) return;
    const x = sp.x ?? cx(0), y = sp.y ?? 760, W = sp.w ?? (COL * 4 + G * 3), size = sp.size ?? 56, lh = Math.round(size * 1.12);
    const g = el('g', {}, layer), items = [];
    let cur = 0; const ws = LINE[id].words;
    const timeOf = sp_ => { const k = norm(sp_); for (let i = cur; i < ws.length; i++) if (norm(ws[i].w) === k) { cur = i + 1; return q(ws[i].start); } throw new Error(`${id}: "${sp_}" not found after word ${cur}`); };
    let first = null;
    if (sp.say) {
      const meas = el('text', { 'font-size': size, 'font-weight': 800, 'letter-spacing': '-0.02em' }, layer);
      const toks = [];
      sp.say.split(' / ').forEach((ln, li) => ln.split(' ').forEach((tok, k) => {
        const [show, spoken] = tok.includes('|') ? tok.split('|') : [tok, tok];
        const tt = timeOf(spoken.split('+')[0]); for (const extra of spoken.split('+').slice(1)) timeOf(extra);
        meas.textContent = show.replace(/_/g, ' '); toks.push({ show: show.replace(/_/g, ' '), t: tt, wd: meas.getComputedTextLength(), br: li > 0 && k === 0 });
      }));
      meas.remove();
      let row = 0, xx = x - 3;
      for (const tk of toks) { if ((tk.br || (xx + tk.wd > x + W)) && xx > x) { row++; xx = x - 3; } tk.row = row; tk.x = xx; xx += tk.wd + size * 0.27; }
      const rows = row + 1, y0 = sp.top ? y : y - (rows - 1) * lh;
      for (const tk of toks) { items.push({ r: rise(g, tk.show, tk.x, y0 + tk.row * lh, size, { w: 800, fill: C.ink }), t: tk.t }); first ??= tk.t; }
      sp._top = y0 - size;
    }
    let lead = null, leadT = sp.leadAt ? w(id, sp.leadAt) : (first != null ? Math.min(first, ls(id)) : ls(id));
    if (sp.lead) {
      const ly = sp.leadY ?? ((sp._top ?? (y - 40)) - 22);
      lead = rise(g, sp.lead, x, ly, 28, { w: 500, fill: C.g2 });
    }
    STATEMENTS.push({ id, g, items, lead, t0: Math.min(leadT, first ?? 1e9), leadT, until: typeof sp.until === 'string' ? ls(sp.until) : sp.until, hold: sp.hold });
  });
  // each statement lasts until the next one starts (a knife-cut swap), or its own `until`
  STATEMENTS.sort((a, b) => a.t0 - b.t0);
  STATEMENTS.forEach((s, i) => { s.t1 = s.until != null ? s.until : (i + 1 < STATEMENTS.length ? STATEMENTS[i + 1].t0 : 1e9); });
}
export function renderStatements(t) {
  for (const s of STATEMENTS) {
    const on = t >= s.t0 - 0.01 && t < s.t1;
    s.g.setAttribute('display', on ? 'inline' : 'none'); if (!on) continue;
    if (s.lead) s.lead.at(t, s.leadT);
    for (const it of s.items) it.r.set(snap(seg(t, it.t, it.t + 0.22)));
  }
}

// —— caption rows: section label (left page) and figure label (right page); the top-right 160 px stays for the badge ——
export function captionLayer(parent, left, right) {
  const mk = (list, x, wd) => {
    const r = rule(parent, x, 96, wd), items = list.map(([t, s]) => ({ t: fr(t), r: rise(parent, s, x, 96 + 24 + 10, 24, { w: 500, fill: C.ink, ls: '0.01em' }) }));
    return t => {
      r.set(seg(t, 2.9, 3.4));
      items.forEach((it, i) => { const nx = items[i + 1]?.t ?? 1e9; const on = t >= it.t && t < nx; it.r.g.setAttribute('display', on ? 'inline' : 'none'); if (on) it.r.at(t, Math.max(it.t, 3.1)); });
    };
  };
  const a = mk(left, cx(0), COL * 4 + G * 3), b = mk(right, cx(4), COL * 7 + G * 6);
  return t => { const on = t >= 2.9 && t < END_CARD; parent.setAttribute('display', on ? 'inline' : 'none'); if (on) { a(t); b(t); } };
}
export let END_CARD = 1e9; export const setEndCard = t => { END_CARD = t; };

// —— badge (BRAND §4): top-right, 64 px ink tile, 48 px margins; drawn into the SVG so it scales with the frame ——
export function badge(parent) {
  const g = el('g', {}, parent);
  rect(g, 1808, 48, 64, 64, '#121417', { rx: 64 * 0.16 });
  const L = window.LT_LOGOS.a, [vx, vy, vw, vh] = L.vb, S = (64 * 0.78) / vw;
  const m = el('g', { transform: `translate(${1840 - (vx + vw / 2) * S} ${80 - (vy + vh / 2) * S}) scale(${S})` }, g);
  for (const p of L.parts) el('path', { d: p.d, fill: p.role === 'ink' ? '#F3F0EA' : '#FF5A1F' }, m);
  const id = uid('bd'), cp = el('clipPath', { id }, parent), cr = el('rect', { x: 1808, y: 48, width: 64, height: 0 }, cp);
  g.setAttribute('clip-path', `url(#${id})`);
  return t => { const p = snap(seg(t, 2.9, 3.3)); cr.setAttribute('height', 64 * p); cr.setAttribute('y', 112 - 64 * p); g.setAttribute('display', t >= 2.9 && t < END_CARD ? 'inline' : 'none'); };
}
