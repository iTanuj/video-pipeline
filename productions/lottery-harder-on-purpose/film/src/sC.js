// Chapter C · The sweetener (L24–L36)
import { C, el, seg, snap, steps, lerp, clamp, cx, COL, G, rect, rise, T, vis, tr, ev, knife, ring, pline, note, w, we, ls, le, scene, q, camera } from './engine.js';
import { ticket, crowd, sign, hbar, quote, cells, tick, cellGrid } from './props.js';
import { reg } from './registry.js';

const ROWS = ['5 white + red', '5 white', '4 white + red', '4 white', '3 white + red', '3 white', '2 white + red', '1 white + red', 'red only'];
// the prize ladder on white paper: labels, the amounts the script names, and the third-prize money bar
function prizeLadder(g, { y0 = 190, rowH = 74, third = '$10,000' } = {}) {
  const out = ROWS.map((s, i) => {
    const y = y0 + i * rowH, gg = el('g', {}, g);
    el('line', { x1: 680, x2: 1824, y1: y + rowH, y2: y + rowH, stroke: C.grid, 'stroke-width': 2 }, gg);
    return { gg, y, l: rise(gg, s, 680, y + rowH * 0.64, 28, { w: 500 }) };
  });
  const amt = [['Jackpot', 0], ['$1,000,000', 1]].map(([s, i]) => rise(out[i].gg, s, 1150, out[i].y + rowH * 0.64, 34, { w: 800, anchor: 'end' }));
  return { out, amt, rowH };
}

reg(() => {
  const LW = id => window.__LINE[id].words;
  // ——— L24 the sweetener: the third prize, $10,000 knife-cut to $50,000; its money bar runs out 5× ———
  scene('ladder', ls('L24'), { layout: 'spread', fig: 'Fig. 16   Powerball prize ladder, October 2015' }, g => {
    const t0 = ls('L24'), L = prizeLadder(g), y3 = L.out[2].y, rh = L.rowH;
    const tTo = w('L24', 'to'), tF = w('L24', 'fifty'), tFour = w('L24', 'four');
    const a10 = rise(g, '$10,000', 1150, y3 + rh * 0.64, 34, { w: 800, anchor: 'end' }), a50 = rise(g, '$50,000', 1150, y3 + rh * 0.64, 34, { w: 800, anchor: 'end' });
    const kn = knife(g, 990, y3 + rh * 0.5, 1162, y3 + rh * 0.36, tTo);
    const bar = rect(g, 1180, y3 + rh * 0.24, 0, rh * 0.52, C.ink);
    const hl = rect(g, 676, y3 + 2, 0, rh - 4, 'none', { stroke: C.ink, 'stroke-width': 3 });
    ev(tF, 'clack'); ev(tF, 'sine', { d: 0.9 });
    return t => {
      L.out.forEach((r, i) => r.l.at(t, t0 + 0.3 + i * 0.06)); L.amt.forEach((a, i) => a.at(t, t0 + 0.5 + i * 0.06));
      hl.setAttribute('width', 1150 * snap(seg(t, tFour, tFour + 0.35)));
      a10.at(t, t0 + 0.62); a10.g.setAttribute('display', t < kn.cut ? 'inline' : 'none'); kn.set(t);
      a50.climb(t, tF, 0.3);
      bar.setAttribute('width', 120 * snap(seg(t, t0 + 0.7, t0 + 1.0)) + 480 * seg(t, tF, tF + 0.9));
    };
  });

  // ——— L25 odds of winning any prize: a row of 32 tickets with one winner re-flows to 25 ———
  scene('any', ls('L25'), { layout: 'spread', fig: 'Fig. 17   Odds of winning any prize' }, g => {
    const t32 = w('L25', 'thirty-two'), t25 = w('L25', 'twenty-five'), t0 = ls('L25');
    const pos = (i, n) => { const per = Math.ceil(n / 2), col = i % per, row = Math.floor(i / per); const pitch = 1120 / per; return [690 + col * pitch, 330 + row * 150]; };
    const tk = [...Array(32)].map((_, i) => { const [x, y] = pos(i, 32); return { r: rect(g, x, y, 52, 100, i === 0 ? C.ink : C.paper, { stroke: C.ink, 'stroke-width': 2.5 }), x, y }; });
    const kn = tk.slice(25).map((k, j) => knife(g, k.x - 8, k.y + 108, k.x + 60, k.y - 8, t25 - 0.45 + j * 0.05));
    const l1 = rise(g, 'about 1 winning ticket in 32', 680, 690, 32, { w: 800 }), l2 = rise(g, 'about 1 winning ticket in 25', 680, 690, 32, { w: 800 });
    const lb = rise(g, 'BEFORE', 680, 290, 22, { w: 700, ls: '0.1em' }), la = rise(g, 'AFTER', 680, 290, 22, { w: 700, ls: '0.1em' });
    return t => {
      tk.forEach((k, i) => {
        const p0 = snap(seg(t, t0 + 0.4 + i * 0.05, t0 + 0.6 + i * 0.05)), p1 = snap(seg(t, t25, t25 + 0.42));
        const [x2, y2] = i < 25 ? pos(i, 25) : [k.x, k.y];
        k.r.setAttribute('x', lerp(k.x, x2, p1)); k.r.setAttribute('y', lerp(k.y, y2, p1) + 160 * (1 - p0)); vis(k.r, p0 > 0 && (i < 25 || t < kn[i - 25].cut));
      });
      kn.forEach(k => k.set(t));
      l1.at(t, t32); l1.g.setAttribute('display', t < t25 ? 'inline' : 'none'); l2.at(t, t25 + 0.2);
      lb.at(t, t0 + 0.3); lb.g.setAttribute('display', t < t25 ? 'inline' : 'none'); la.at(t, t25);
    };
  });

  // ——— L26 push into the third row: its odds, ringed ———
  scene('push', ls('L26'), { layout: 'spread', fig: 'Fig. 16   Powerball prize ladder, October 2015' }, g => {
    const pc = el('clipPath', { id: 'pushclip' }, g); rect(pc, 656, 0, 1264, 1080, '#000');
    const cam = el('g', {}, el('g', { 'clip-path': 'url(#pushclip)' }, g)), L = prizeLadder(cam), y3 = L.out[2].y, rh = L.rowH;
    rise(cam, '$50,000', 1150, y3 + rh * 0.64, 34, { w: 800, anchor: 'end' }); rect(cam, 1180, y3 + rh * 0.24, 600, rh * 0.52, C.ink);
    const od = rise(cam, 'odds 1 in 648,976  →  1 in 913,129', 1180, y3 + rh + 26, 24, { w: 500, fill: C.ink });
    const tC = w('L26', 'closer'), tH = w('L26', 'harder'), tA = w('L26', 'also');
    const rg = ring(cam, 1180 + 300, y3 + rh + 18, 250, 30, 121, tH, 0.6);
    const move = camera(cam, [[0, 960, 540, 1], [tC, 1120, y3 + rh * 0.8, 1.5]], 0.9);
    ev(tC, 'paper');
    return t => { L.out.forEach(r => r.l.set(1)); L.amt.forEach(a => a.set(1)); od.at(t, tA); rg.set(t); move(t); };
  });

  // ——— L27 five times the money, at about 40% longer odds ———
  scene('x5', ls('L27'), { layout: 'spread', fig: 'Fig. 18   The third prize: money against odds' }, g => {
    const tF = w('L27', 'five'), tM = w('L27', 'money'), tP = w('L27', 'forty'), tL = w('L27', 'longer'), u = 200;
    const lm = rise(g, 'PRIZE MONEY', 680, 300, 22, { w: 700, ls: '0.1em' }), lo = rise(g, 'ODDS AGAINST YOU', 680, 600, 22, { w: 700, ls: '0.1em' });
    const m0 = hbar(g, 680, 326, u, 110, C.g1), m1 = hbar(g, 680, 326, 5 * u, 110, C.ink);
    const o0 = hbar(g, 680, 626, u, 110, C.ink), o1 = hbar(g, 680 + u, 626, u * 0.407, 110, C.acc);
    const n1 = note(g, '×5', 680 + 5 * u + 24, 400, tM, { size: 48, d: 0.35 }), n2 = note(g, '×1.4', 680 + 1.41 * u + 24, 700, tL, { size: 48, d: 0.4 });
    ev(tP, 'sine', { d: 0.8 });
    return t => {
      lm.at(t, ls('L27')); m0.set(seg(t, ls('L27'), ls('L27') + 0.2)); m1.set(seg(t, tF, tF + 0.6));
      lo.at(t, tF + 0.6); o0.set(seg(t, tF + 0.6, tF + 0.9)); o1.set(seg(t, tP, tP + 0.8));
      n1.set(t); n2.set(t);
    };
  });

  // ——— L28 the $1,000,000 second prize: the money stays, the odds more than double ———
  scene('second', ls('L28'), { layout: 'spread', fig: 'Fig. 19   The second prize' }, g => {
    const t0 = ls('L28'), tP = w('L28', 'prize'), tT = w('L28', 'twice'), tR = w('L28', 'roughly'), u = 380;
    const big = rise(g, '$1,000,000', 680, 340, 140, { w: 800 });
    const lb = rise(g, 'before  ·  1 in 5,153,633', 680, 500, 28, { w: 500, fill: C.g2 }), b0 = hbar(g, 680, 520, u, 60, C.ink);
    const la = rise(g, 'after  ·  roughly 1 in 12 million', 680, 680, 28, { w: 500 }), a0 = hbar(g, 680, 700, u, 60, C.ink), a1 = hbar(g, 680 + u, 700, u * 1.268, 60, C.acc);
    const nt = note(g, 'unchanged', 1480, 330, tP, { size: 34 });
    ev(tT, 'sine', { d: 1.0 });
    return t => {
      big.climb(t, t0 + 0.2, 0.4); nt.set(t);
      lb.at(t, tP); b0.set(seg(t, tP, tP + 0.4)); la.at(t, tT - 0.3); a0.set(seg(t, tT - 0.3, tT)); a1.set(seg(t, tT, tT + 1.0));
    };
  });

  // ——— L29–L31 what moves ticket sales: two equal cells, the jackpot line rises, the second-prize line stays flat ———
  scene('study', ls('L29'), { layout: 'spread', fig: 'Fig. 20   What moves ticket sales (2024 study)' }, g0 => {
    const sc_ = el('clipPath', { id: 'stclip' }, g0); rect(sc_, 656, 140, 1264, 940, '#000');
    const g = el('g', {}, el('g', { 'clip-path': 'url(#stclip)' }, g0));
    const cam = camera(g, [[0, 960, 540, 1], [w('L30', 'study'), 955, 520, 1.12], [w('L31', 'changes'), 1550, 520, 1.12], [w('L31', 'economists'), 1560, 600, 1.24], [w('L31', 'difference') - 0.1, 1250, 520, 1.0]], 0.7);
    const t0 = ls('L29'), tSee = w('L29', 'see'), tMv = w('L29', 'moves'), tSt = w('L30', 'study'), tJ = we('L30', 'jackpot'), tC = w('L31', 'changes'), tD = we('L31', 'difference'), tS = w('L31', 'sales');
    const cellsX = [680, 1274], CW = 550, top = 220, bot = 760;
    const fr_ = cellsX.map((x, i) => { const r = rect(g, x, top - 34, 0, 8, C.ink); return p => r.setAttribute('width', CW * p); });
    const ax = cellsX.map((x, i) => pline(g, [[x + 40, top], [x + 36, bot], [x + CW - 20, bot + 3]], 131 + i, i ? w('L29', 'rarer') : w('L29', 'strange'), 0.6, 3.4));
    const yl = cellsX.map((x, i) => rise(g, 'sales', x + 54, top + 30, 26, { w: 500, fill: C.g2 }));
    const xl = [['jackpot size', 0], ['second-prize changes', 1]].map(([s, i]) => rise(g, s, cellsX[i] + CW - 20, bot + 44, 26, { w: 500, fill: C.g2, anchor: 'end' }));
    const pts = []; for (let k = 0; k <= 40; k++) { const u = k / 40; pts.push([680 + 60 + u * (CW - 100), bot - 30 - 420 * (0.15 * u + 0.85 * u * u)]); }
    const rl = el('path', { d: 'M' + pts.map(p => p.join(' ')).join(' L'), fill: 'none', stroke: C.ink, 'stroke-width': 9 }, g);
    const L1 = rl.getTotalLength(); rl.setAttribute('stroke-dasharray', `${L1} ${L1 + 5}`);
    const fl = hbar(g, 1274 + 60, bot - 192, CW - 100, 9, C.g2);
    const nt = note(g, 'flat', 1274 + CW - 120, bot - 220, w('L31', 'found'), { size: 34 });
    const rg2 = ring(g, 1274 + CW / 2 + 10, bot - 188, CW / 2 - 10, 40, 133, w('L31', 'difference'), 0.6);
    const tPr = we('L31', 'prize');
    ev(tSt, 'pencil', { d: tJ - tSt }); ev(tC, 'pencil', { d: tD - tC });
    return t => {
      fr_.forEach((f, i) => f(seg(t, t0 + 0.1 + i * 1.0, t0 + 0.6 + i * 1.0)));
      ax.forEach(a => a.set(t)); yl.forEach((l, i) => l.at(t, i ? tMv : tSee)); xl.forEach((l, i) => l.at(t, i ? tMv + 0.3 : tSee + 0.3));
      rl.setAttribute('stroke-dashoffset', L1 * (1 - seg(t, tSt, tJ)));
      fl.set(seg(t, tC, tPr)); nt.set(t); rg2.set(t); cam(t);
    };
  });

  // ——— L32 split frame: the second prize shrinks toward grey; the sign gets room to grow ———
  scene('room', ls('L32'), { layout: 'spread', fig: 'Fig. 21   Make one prize rarer, grow the sign' }, g => {
    const t0 = ls('L32'), tP = w('L32', 'prize'), tR = w('L32', 'rarer'), tS = w('L32', 'sign'), tG = we('L32', 'grow');
    el('line', { x1: 1250, x2: 1250, y1: 180, y2: 940, stroke: C.ink, 'stroke-width': 2 }, g);
    const lab = rise(g, 'SECOND PRIZE', 680, 300, 22, { w: 700, ls: '0.1em' }), am = rise(g, '$1,000,000', 680, 400, 72, { w: 800 });
    const b = rect(g, 680, 450, 0, 70, C.ink);
    const s = sign(g, 1300, 210, 520, 700);
    return t => {
      lab.at(t, tP); am.at(t, tP + 0.1);
      const sh = snap(seg(t, tR, tR + 0.5)); b.setAttribute('width', lerp(500 * snap(seg(t, tP, tP + 0.4)), 160, sh)); b.setAttribute('fill', sh > 0.5 ? C.g1 : C.ink);
      s.level(0.12 + 0.12 * seg(t, t0, tS) + 0.6 * seg(t, tS, tG + 0.3));
    };
  });

  // ——— L33–L34 the reply: payouts stayed at half; "more likely to roll more times" ———
  scene('reply', ls('L33'), { layout: 'spread', fig: "Fig. 22   North Carolina Lottery's reply to a reader" }, g => {
    const tCon = w('L33', 'con'), tN = w('L33', 'north'), tPay = w('L33', 'payouts'), tH = w('L33', 'half'), t0 = ls('L33');
    const box = rect(g, 680, 170, 0, 420, C.paper, { stroke: C.ink, 'stroke-width': 3 });
    const rd = rise(g, 'A reader:', 712, 236, 26, { w: 500, fill: C.g2 }), con = rise(g, '“a con”', 712, 300, 48, { w: 800, fill: C.g2 });
    el('line', { x1: 712, x2: 1790, y1: 334, y2: 334, stroke: C.grid, 'stroke-width': 2 }, g);
    const lt = rise(g, 'The lottery:', 712, 384, 26, { w: 500, fill: C.g2 });
    const fifty = rise(g, '50%', 1180, 552, 200, { w: 800 }), sub = rise(g, 'of sales, paid back in prizes', 712, 552, 28, { w: 500 });
    const qt = quote(g, 'L34', LW('L34'), 'It just means the jackpot is more likely to roll more times before it is won.', 680, 700, 1130, 54);
    const a = qt.words.find(o => o.show === 'roll'), b = qt.words.find(o => o.show === 'times');
    const rg = ring(g, (a.x + b.x + b.w) / 2, a.y - 18, (b.x + b.w - a.x) / 2 + 22, 34, 141, w('L34', 'times'), 0.6);
    ev(tPay, 'clack');
    return t => {
      box.setAttribute('width', 1140 * snap(seg(t, t0, t0 + 0.4)));
      rd.at(t, w('L33', 'reader')); con.at(t, tCon); lt.at(t, tN); fifty.climb(t, tPay, 0.42); sub.at(t, tH);
      qt.set(t); rg.set(t);
    };
  });

  // ——— L35 every dollar: the same 50 prize cents, re-flowed from a flat grid into one tall column under the sign ———
  scene('cents', ls('L35'), { layout: 'spread', fig: 'Fig. 23   One dollar of sales, in cents' }, g => {
    const t0 = ls('L35'), tS = w('L35', 'same'), tRe = w('L35', 'reshaped'), tSg = w('L35', 'sign'), P = 52;
    const home = i => [700 + (i % 10) * P, 230 + Math.floor(i / 10) * P];
    const dest = k => [1480 + (k % 5) * P, 900 - Math.floor(k / 5) * P];
    const cs = [...Array(100)].map((_, i) => { const [x, y] = home(i); return { r: rect(g, x, y, 44, 44, i < 50 ? C.ink : C.g1), x, y, i }; });
    const pl = rise(g, '50¢ prizes', 700, 230 + 10 * P + 30, 28, { w: 800 }), ol = rise(g, '50¢ everything else', 700, 230 + 10 * P + 66, 28, { w: 500, fill: C.g2 });
    const sg = rect(g, 1460, 230, 0, 110, 'none', { stroke: C.ink, 'stroke-width': 4 }), sgl = rise(g, 'JACKPOT', 1480, 300, 26, { w: 700, ls: '0.12em' });
    const order = cs.slice(0, 50).map(c => [Math.hypot(c.x - 1480, c.y - 900), c.i]).sort((a, b) => a[0] - b[0]);
    const slot = {}; order.forEach(([, i], k) => { slot[i] = k; });
    const nt = note(g, 'still 50', 1340, 440, tSg, { size: 32 });
    ev(tRe, 'paper');
    return t => {
      cs.forEach(c => {
        const p0 = snap(seg(t, t0 + 0.2 + c.i * 0.008, t0 + 0.4 + c.i * 0.008));
        let [x, y] = [c.x, c.y];
        if (c.i < 50) { const k = slot[c.i], p = snap(seg(t, tRe + k * 0.02, tRe + k * 0.02 + 0.35)), [dx, dy] = dest(k); x = lerp(c.x, dx, p); y = lerp(c.y, dy, p); }
        c.r.setAttribute('x', x); c.r.setAttribute('y', y); c.r.setAttribute('height', 44 * p0);
      });
      pl.at(t, tS); ol.at(t, tS + 0.15);
      sg.setAttribute('width', 260 * snap(seg(t, tRe, tRe + 0.3))); sgl.at(t, tRe + 0.2); nt.set(t);
    };
  });

  // ——— L36 three months later: the sign passes $1.5 billion ———
  scene('billion', ls('L36'), { layout: 'spread', fig: 'Fig. 24   The sign, January 2016' }, g => {
    const t0 = ls('L36'), tL = w('L36', 'later'), tN = w('L36', 'number'), tO = w('L36', 'one'), tP = w('L36', 'passed');
    const s = sign(g, 680, 170, 1144, 780, { fill: C.g1 });
    const dt = rise(g, 'January 2016', 704, 280, 32, { w: 500, fill: C.g2 });
    const n1 = rise(g, '$1.5', 690, 640, 380, { w: 800, fill: C.acc }), n2 = rise(g, 'BILLION', 704, 820, 140, { w: 800, fill: C.acc });
    const nt = note(g, 'and still climbing', 1400, 280, we('L36', 'dollars'), { size: 34 });
    ev(tO, 'clack'); ev(tO, 'sine', { d: 1.2 });
    return t => { dt.at(t, tL); s.level(0.15 + 0.2 * seg(t, tN, tO)); n1.climb(t, tO, 0.45); n2.climb(t, tO + 0.3, 0.3); nt.set(t); };
  });
});
