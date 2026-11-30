// Chapter F · The ticket in your pocket (L58–L68) and the end card
import { C, el, seg, snap, steps, lerp, clamp, cx, COL, G, rect, rise, T, vis, tr, ev, knife, ring, pline, note, w, we, ls, le, scene, q, camera, END_CARD } from './engine.js';
import { ticket, crowd, sign, hbar, quote, cells, tick, cellGrid } from './props.js';
import { END_AT } from './script.js';
import { reg } from './registry.js';
import { rng, C as SC } from '../parts/swiss.js';

reg(() => {
  // ——— L58–L62 the "$?" bar fills: break-even at about $490M cash (roughly $790M on the sign); January's $983.5M clears it twice ———
  scene('breakeven', ls('L58'), { layout: 'spread', focus: [1300, 600], fig: 'Fig. 44   When one $2 ticket breaks even' }, g0 => {
    const bc = el('clipPath', { id: 'beclip' }, g0); rect(bc, 656, 140, 1264, 940, '#000');
    const g = el('g', {}, el('g', { 'clip-path': 'url(#beclip)' }, g0));
    const cam = camera(g, [[0, 960, 540, 1], [w('L59', 'sign'), 900, 640, 1.18], [w('L60', 'taxes') - 0.3, 900, 720, 1.22], [w('L60', 'chance'), 880, 770, 1.26], [w('L61', 'cleared') - 0.2, 960, 540, 1.0], [w('L61', 'ticket'), 1180, 420, 1.12], [ls('L62'), 900, 470, 1.15], [w('L62', 'seventy'), 1000, 420, 1.24]], 0.8);
    const BX = cx(9), BW = 170, B0 = 980, U = 400 / 490.7;   // px per $1M cash: the break-even line sits 400 px up
    const yBE = B0 - 400, yJan = B0 - 983.5 * U;
    el('path', { d: `M${BX} 170 L${BX} ${B0} L${BX + BW} ${B0} L${BX + BW} 170`, fill: 'none', stroke: C.ink, 'stroke-width': 4 }, g);
    const fill = rect(g, BX + 4, B0, BW - 8, 0, C.ink), exc = rect(g, BX + 4, yBE, BW - 8, 0, C.acc);
    const tP = w('L58', 'passes'), tA = w('L58', 'about'), tN = w('L58', 'ninety');
    const tSg = w('L59', 'sign'), tBE = w('L59', 'break-even'), tR = w('L59', 'roughly');
    const tTx = w('L60', 'taxes'), tSh = w('L60', 'share');
    const tJ = w('L61', 'january'), tCl = w('L61', 'cleared');
    const tTwo = w('L62', 'two'), tThr = w('L62', 'three');
    const rule_ = hbar(g, 680, yBE - 1, 1144, 3, C.ink);
    const l1 = rise(g, 'about $490M cash', 680, yBE - 20, 40, { w: 800 }), l1s = rise(g, 'break-even', 680, yBE - 76, 24, { w: 500, fill: C.g2 });
    const sgn = rect(g, 1200, yBE + 30, 0, 70, 'none', { stroke: C.ink, 'stroke-width': 3 }), sgl = rise(g, 'SIGN', 1214, yBE + 74, 22, { w: 700, ls: '0.12em' });
    const l2 = rise(g, 'roughly $790M on the sign', 680, yBE + 76, 32, { w: 800 }), l2s = rise(g, '(the annuity)', 680, yBE + 112, 24, { w: 500, fill: C.g2 });
    const ld = pline(g, [[1000, yBE - 34], [1150, yBE + 4], [1196, yBE + 60]], 201, tBE, 0.4);
    const n1 = note(g, 'before tax', 700, yBE + 180, tTx, { size: 32 }), n2 = note(g, 'if no one else wins', 700, yBE + 226, tSh - 0.2, { size: 32 });
    const jl = rise(g, 'January 2016 cash: $983.5M', BX + BW, yJan - 18, 28, { w: 800, anchor: 'end' });
    const tw = rise(g, 'twice the bar', BX - 20, yBE - 40, 28, { w: 800, anchor: 'end' }), tkB = tick(g, BX + BW + 40, yJan + 30, 1.4), tEa = w('L61', 'easily'), tBa = w('L61', 'bargain');
    const p2 = rise(g, '$2', 680, 360, 150, { w: 800 }), ar = rise(g, '→', 880, 330, 72, { w: 800, fill: C.g2 }), p3 = rise(g, 'about $3.70', 980, 330, 72, { w: 800 }), p3s = rise(g, 'if you kept it all', 980, 372, 26, { w: 500, fill: C.g2 });
    ev(tCl, 'sine', { d: 1.2 });
    return t => {
      const f1 = 400 * seg(t, tP, tP + 1.0);
      fill.setAttribute('y', B0 - f1); fill.setAttribute('height', f1);
      const f2 = (983.5 * U - 400) * seg(t, tCl, tCl + 1.2); exc.setAttribute('y', yBE - f2); exc.setAttribute('height', f2);
      rule_.set(seg(t, tA, tA + 0.7)); l1.at(t, tN); l1s.at(t, tA);
      sgn.setAttribute('width', 130 * snap(seg(t, tSg, tSg + 0.3))); sgl.at(t, tSg + 0.1); ld.set(t); l2.at(t, tR); l2s.at(t, tR + 0.2);
      n1.set(t); n2.set(t); jl.at(t, tJ); tw.at(t, tEa); tkB.set(seg(t, tBa, tBa + 0.25)); cam(t);
      p2.at(t, tTwo); ar.at(t, tThr - 0.2); p3.at(t, tThr); p3s.at(t, tThr + 0.3);
    };
  });

  // ——— L63 four or five winners: the jackpot bar knife-cut into 4, then 5 shares ———
  scene('shares', ls('L63'), { layout: 'spread', fig: 'Fig. 45   January 2016: expected winners' }, g => {
    const t0 = ls('L63'), tF = w('L63', 'four'), tV = w('L63', 'five'), tW = w('L63', 'winners'), tS = w('L63', 'split'), W_ = 1140, X = 680, Y = 280, H = 110;
    const lab = rise(g, 'the January cash jackpot', X, Y - 24, 28, { w: 500, fill: C.g2 });
    const blocks = [...Array(5)].map(() => rect(g, X, Y, 0, H, C.ink));
    const k4 = [1, 2, 3].map(i => knife(g, X + W_ * i / 4, Y - 20, X + W_ * i / 4, Y + H + 20, tF + (i - 1) * 0.05));
    const sp = [...Array(5)].map((_, i) => [X + (W_ / 5) * (i + 0.5), 720]);
    const cr = crowd(g, sp, 220, 'grey'), tTk = w('L63', 'tickets');
    const nt = note(g, 'or five', X + W_ * 0.8 + 20, 800, tV + 0.15, { size: 32 });
    return t => {
      lab.at(t, t0 + 0.2);
      const n = t < k4[0].cut ? 1 : t < tV ? 4 : 5, gp = 18, p = n === 5 ? snap(seg(t, tV, tV + 0.35)) : snap(seg(t, k4[0].cut, k4[0].cut + 0.3));
      const grow = seg(t, t0 + 0.2, t0 + 0.7);
      blocks.forEach((b, i) => {
        if (n === 1) { b.setAttribute('x', X); b.setAttribute('width', i === 0 ? W_ * grow : 0); return; }
        const m = n, from = n === 5 ? 4 : 1, wFrom = (W_ - (from - 1) * gp) / from, wTo = (W_ - (m - 1) * gp) / m;
        const x0 = n === 5 ? (i < 4 ? X + i * (wFrom + gp) : X + W_) : X + i * W_ / 4, x1 = X + i * (wTo + gp);
        b.setAttribute('x', i < m ? lerp(x0, x1, p) : X + W_); b.setAttribute('width', i < m ? lerp(n === 5 && i === 4 ? 0 : (n === 5 ? wFrom : W_ / 4), wTo, p) : 0);
      });
      k4.forEach(k => k.set(t));
      cr.enter(t, sp.map((_, i) => tTk + i * 0.1), 0.25); for (let i = 0; i < 4; i++) cr.tone(i, t >= tF + i * 0.08 ? 'ink' : 'grey'); nt.set(t);
    };
  });

  // ——— L64 your chance of having it to yourself: about 1 in 100 ———
  scene('hundred', ls('L64'), { layout: 'spread', fig: 'Fig. 46   Keeping it to yourself' }, g => {
    const t0 = ls('L64'), tC = w('L64', 'chance'), tY = w('L64', 'yourself'), tH = w('L64', 'hundred');
    const sp = []; for (let r = 0; r < 10; r++) for (let c = 0; c < 10; c++) sp.push([720 + c * 60, 250 + r * 74]);
    const cr = crowd(g, sp, 60, 'grey'), ME = 46;
    const big = rise(g, '1 in 100', 1380, 560, 120, { w: 800 }), sub = rise(g, 'about', 1380, 430, 28, { w: 500, fill: C.g2 });
    const rg = ring(g, sp[ME][0], sp[ME][1] - 30, 36, 46, 211, tH, 0.5);
    ev(tY, 'tap');
    return t => { cr.enter(t, sp.map((_, i) => tC + Math.floor(i / 10) * 0.07 + (i % 10) * 0.012), 0.2); cr.tone(ME, t >= tY ? 'ink' : 'grey'); big.climb(t, tH, 0.3); sub.at(t, tH); rg.set(t); };
  });

  // ——— L65 count the sharing: $3.70 struck through; about $1 of prizes for your $2 ———
  scene('dollar', ls('L65'), { layout: 'spread', fig: 'Fig. 47   What $2 bought, January 2016' }, g => {
    const t0 = ls('L65'), tS = w('L65', 'sharing'), tD = w('L65', 'dollar'), tTwo = w('L65', 'two');
    const k = ticket(g, 680, 240, 360, 250, { size: 150 });
    const p3 = rise(g, '$3.70', 1120, 400, 150, { w: 800 }), p3s = rise(g, 'if you kept it all', 1124, 448, 26, { w: 500, fill: C.g2 });
    const strike = el('line', { x1: 1110, y1: 350, x2: 1110, y2: 350, stroke: C.ink, 'stroke-width': 8 }, g);
    const one = rise(g, '≈ $1', 1100, 860, 330, { w: 800, fill: C.acc }), ones = rise(g, 'of prizes, counting the sharing', 1124, 920, 28, { w: 500 });
    ev(tS, 'knife'); ev(tD, 'clack'); ev(tD, 'sine', { d: 1.0 });
    return t => {
      k.set(t, t0 - 10); p3.at(t, t0 + 0.2); p3s.at(t, t0 + 0.3);
      const s = seg(t, tS, tS + 0.12); strike.setAttribute('x2', 1110 + 470 * s); strike.setAttribute('y2', 350 - 40 * s);
      p3.t.setAttribute('fill', t >= tS + 0.12 ? C.g1 : C.ink);
      one.climb(t, tD, 0.5); ones.at(t, tD + 0.3);
    };
  });

  // ——— L66 the jackpot big enough fills the line behind you (music stopped) ———
  scene('line', ls('L66'), { layout: 'spread', fig: 'Fig. 48   The line behind you' }, g => {
    const t0 = ls('L66'), tWo = w('L66', 'worth'), tF = w('L66', 'fills'), s = sign(g, cx(5), 160, 860, 300);
    const be = el('line', { x1: cx(5) + 14, x2: cx(5) + 846, y1: 300, y2: 300, stroke: C.ink, 'stroke-width': 2, 'stroke-dasharray': '10 8' }, g);
    const bel = rise(g, 'break-even', cx(5) + 846, 290, 22, { w: 500, anchor: 'end' });
    const youG = crowd(g, [[740, 900]], 160, 'ink');
    const q_ = el('g', {}, g), sp = []; for (let k = 0; k < 34; k++) sp.push([830 + k * 64, 900]);
    const cr = crowd(q_, sp, 140, 'grey');
    const times = sp.map((_, k) => t0 + 0.4 + k * 0.14);
    const nt = note(g, 'you', 712, 700, t0 + 0.3, { size: 34 });
    for (let k = 0; k < 34; k += 3) ev(times[k], 'tap');
    return t => {
      s.level(0.3 + 0.65 * clamp((t - t0) / 4.5)); bel.at(t, tWo);
      youG.enter(t, [t0 + 0.1]); cr.enter(t, times);
      q_.setAttribute('transform', `translate(${-150 * Math.max(0, t - tF)} 0)`); nt.set(t);
    };
  });

  // ——— L67 the lever: the sign on the left page, the stretched odds on the right, joined by the pencil ———
  scene('lever', ls('L67'), { layout: 'spread', fig: 'Fig. 49   What the jackpot is made of' }, g => {
    const t0 = ls('L67'), tSe = w('L67', 'sells'), tO = w('L67', 'odds'), tSp = w('L67', 'spends'), tG = w('L67', 'grow'), L0 = 560, L1 = L0 * 292201338 / 175223510 - L0;
    const s = sign(g, 96, 170, 520, 380, { fill: C.ink });
    const la = rise(g, 'your odds  ·  1 in 292,201,338', 680, 520, 28, { w: 500 });
    const b0 = hbar(g, 680, 546, L0, 60, C.ink), b1 = hbar(g, 680 + L0, 546, L1, 60, C.acc);
    const ld = pline(g, [[680 + L0 + L1 / 2, 530], [1000, 380], [640, 330]], 221, tSp, 0.6);
    ev(tO, 'sine', { d: 0.9 });
    return t => { s.level(0.2 + 0.6 * seg(t, tSe, tG)); la.at(t, t0 + 0.2); b0.set(seg(t, t0 + 0.2, t0 + 0.6)); b1.set(seg(t, tO, tO + 0.9)); ld.set(t); };
  });

  // ——— L68 the ticket from the first frame, alone; the pencil ring almost closes ———
  scene('ending', ls('L68'), { layout: 'page', fig: 'Fig. 50   Same ticket' }, g => {
    const t0 = ls('L68'), tL = w('L68', 'longer'), tG = we('L68', 'grow');
    const k = ticket(g, 242, 240, 680, 420, { size: 380 }), pb = k.price.getBBox();
    const cx_ = pb.x + pb.width / 2 + 6, cy_ = pb.y + pb.height / 2 + 4, rx = pb.width / 2 + 60, ry = pb.height / 2 + 34, r = rng(231), pts = [];
    for (let i = 0; i <= 80; i++) { const a = 0.35 + (Math.PI * 2 - 0.14) * i / 80; const kk = 1 + 0.025 * Math.sin(a * 3 + 1.3) + (r() - 0.5) * 0.006; pts.push([cx_ + Math.cos(a) * rx * kk, cy_ + Math.sin(a) * ry * kk]); }
    const p = el('path', { d: 'M' + pts.map(q_ => q_.map(v => v.toFixed(1)).join(' ')).join(' L'), fill: 'none', stroke: C.pencil, 'stroke-width': 3.8, 'stroke-linecap': 'round', filter: 'url(#graphite)' }, g);
    const L = p.getTotalLength(); p.setAttribute('stroke-dasharray', `${L} ${L + 10}`);
    ev(tL, 'pencil', { d: 1.6 }); ev(t0, 'clack');
    return t => { k.set(t, t0, { wipe: 0.28, climb: 0.42 }); p.setAttribute('stroke-dashoffset', L * (1 - seg(t, tL, tL + 1.6))); };
  });

  // ——— end card (BRAND.md §6, money ground, ~6 s, quiet): wordmark C, the line, empty end-screen slots, a drifting dot lattice ———
  scene('endcard', END_AT, { layout: 'page', grid: false }, g => {
    const BG = '#EAE8E3', FOG = '#DAD6CE', CELL = 32, SLOTS = [[1104, 120, 720, 405], [1104, 555, 720, 405]], SUB = [206, 670, 110];
    const d = el('defs', {}, g);
    const pat = el('pattern', { id: 'ecdots', width: CELL, height: CELL, patternUnits: 'userSpaceOnUse' }, d);
    el('circle', { cx: CELL / 2, cy: CELL / 2, r: 1.7, fill: 'rgba(18,20,23,.09)' }, pat);
    const m = el('mask', { id: 'ecfree' }, d); rect(m, 0, 0, 1920, 1080, '#fff');
    for (const [x, y, w_, h] of SLOTS) rect(m, x - 24, y - 24, w_ + 48, h + 48, '#000');
    el('circle', { cx: SUB[0], cy: SUB[1], r: SUB[2] + 24, fill: '#000' }, m);
    rect(g, 0, 0, 1920, 1080, BG);
    const lat = rect(el('g', { mask: 'url(#ecfree)' }, g), -CELL, -CELL, 1920 + 2 * CELL, 1080 + 2 * CELL, 'url(#ecdots)');
    for (const [x, y, w_, h] of SLOTS) rect(g, x, y, w_, h, FOG, { opacity: 0.55 });
    el('circle', { cx: SUB[0], cy: SUB[1], r: SUB[2], fill: FOG, opacity: 0.55 }, g);
    const Lc = window.LT_LOGOS.c, [vx, vy, vw] = Lc.vb, S = 600 / vw;
    const wm = el('g', { transform: `translate(${96 - 74 * S} ${160 - vy * S}) scale(${S})` }, g);
    for (const pp of Lc.parts) el('path', { d: pp.d, fill: pp.role === 'ink' ? '#121417' : '#FF5A1F' }, wm);
    T(g, 'Find the hidden lever.', 96, 330, 40, { w: 500, fill: '#5E636B', ls: '0' });
    T(g, 'Gambling problem? Call 1-800-GAMBLER (US).', 96, 1000, 22, { w: 500, fill: '#5E636B', ls: '0.01em' });
    return t => { const p = ((t - END_AT) % 5) / 5; lat.setAttribute('transform', `translate(${CELL * p} ${CELL * p})`); };
  });
});
