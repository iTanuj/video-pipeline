// Chapter B · More players than the game was built for (L11–L23)
import { C, el, seg, snap, steps, lerp, clamp, cx, COL, G, rect, rise, T, vis, tr, ev, knife, ring, pline, note, w, we, ls, le, scene, q } from './engine.js';
import { ticket, crowd, sign, hbar, quote, cells, tick, cellGrid } from './props.js';
import { reg } from './registry.js';

// a quotation page: big grey opening mark, a date line and a rule, then the quote set word by word
export function quotePage(g, { line, text, date, tDate, tRule, tMark, y = 400, size = 60, W = 1100 }) {
  const mk = rise(g, '“', 668, 300, 220, { w: 800, fill: C.g1 });
  const dt = rise(g, date, 680, 200, 28, { w: 500, fill: C.ink });
  const rl = el('line', { x1: 680, x2: 680, y1: 222, y2: 222, stroke: C.ink, 'stroke-width': 1 }, g);
  const qt = quote(g, line, (window.__LINE || {})[line] || null, text, 680, y, W, size);
  return { qt, set: t => { mk.climb(t, tMark, 0.3); dt.at(t, tDate); rl.setAttribute('x2', 680 + 1100 * seg(t, tRule, tRule + 0.6)); qt.set(t); } };
}

reg(() => {
  const LW = id => window.__LINE[id].words;
  // ——— L11–L12 Rose Hudson, in the Louisiana Lottery's own words ———
  scene('hudson', ls('L11'), { layout: 'spread', fig: 'Fig. 6   Louisiana Lottery release' }, g => {
    const text = "The game's playing population has grown to include 47|forty-seven lottery jurisdictions, and jackpots are consequently hit faster.";
    const mk = rise(g, '“', 664, 640, 360, { w: 800, fill: C.ink }), dt = rise(g, 'July 16, 2015', 680, 204, 40, { w: 800 });
    const rl = el('line', { x1: 680, x2: 680, y1: 224, y2: 224, stroke: C.ink, 'stroke-width': 4 }, g);
    const lbl = rise(g, 'LOUISIANA LOTTERY  ·  PRESS RELEASE', 680, 290, 26, { w: 700, ls: '0.08em' });
    const qt = quote(g, 'L12', LW('L12'), text, 680, 730, 1110, 60);
    const hit = qt.words.find(o => o.show === 'hit'), fa = qt.words.find(o => o.show === 'faster.');
    const rx0 = hit.x - 16, rx1 = fa.x + fa.w + 10, cy = hit.y - 20;
    const rg = ring(g, (rx0 + rx1) / 2, cy, (rx1 - rx0) / 2 + 10, 46, 61, w('L12', 'faster'), 0.6);
    const tM = w('L11', 'louisiana'), tD = w('L11', "lottery's"), tR = w('L11', 'president');
    ev(tM, 'clack');
    const tLb = w('L11', 'put');
    return t => { mk.climb(t, tM, 0.3); lbl.at(t, tLb); dt.at(t, tD); rl.setAttribute('x2', 680 + 1110 * seg(t, tR, tR + 0.8)); qt.set(t); rg.set(t); };
  });

  // ——— L13 ten drawings: more tickets in each, so the winning tick lands sooner ———
  scene('drawings', ls('L13'), { layout: 'spread', fig: 'Fig. 7   Ten drawings, tickets in each' }, g => {
    const n = 10, x0 = 680, cw = 100, gap = 14, y = 300, ch = 330;
    const cs = cells(g, n, x0, y, cw, ch, gap);
    const tA = w('L13', 'drawing'), tMore = w('L13', 'tickets'), tMatch = w('L13', 'matched'), tSoon = w('L13', 'sooner');
    const sparse = [], dense = [];
    cs.forEach((c, i) => {
      for (let k = 0; k < 80; k++) {
        const col = k % 5, row = Math.floor(k / 5), r = rect(c.inner, c.x + 12 + col * 16, c.y + 14 + row * 14, 12, 8, C.g2);
        (row % 2 === 0 ? sparse : dense).push({ r, i, k });
      }
      T(g, String(i + 1), c.x, y + ch + 34, 22, { w: 500, fill: C.g2 });
    });
    const lab = rise(g, 'TICKETS IN EACH DRAWING', 680, 262, 22, { w: 700, ls: '0.1em' });
    const t1 = tick(g, x0 + 7 * (cw + gap) + cw / 2, y + ch - 44, 1.6), t2 = tick(g, x0 + 3 * (cw + gap) + cw / 2, y + ch - 44, 1.6);
    const kn = knife(g, x0 + 7 * (cw + gap) + 10, y + ch - 20, x0 + 7 * (cw + gap) + cw - 10, y + ch - 70, tMatch);
    ev(tA + 0.5, 'tick'); ev(tSoon, 'tick');
    return t => {
      lab.at(t, tA - 0.2);
      cs.forEach((c, i) => c.set(seg(t, tA + i * 0.07, tA + i * 0.07 + 0.25)));
      dense.forEach(d => vis(d.r, t >= tMore + d.i * 0.05 + (d.k % 10) * 0.01));
      t1.set(seg(t, tA + 0.9, tA + 1.15)); vis(t1.p, t < kn.cut); kn.set(t);
      t2.set(seg(t, tSoon, tSoon + 0.25));
    };
  });

  // ——— L14 the store sign: it climbs, a win knife-cuts it back to $40 million, it climbs again ———
  scene('sign1', ls('L14'), { layout: 'spread', fig: 'Fig. 8   The number on the store sign' }, g => {
    const s = sign(g, cx(5), 190, 760, 640);
    const t0 = ls('L14'), tWin = w('L14', 'win'), tReset = w('L14', 'reset'), tF = w('L14', 'forty'), tB = w('L14', 'before'), tG = w('L14', 'grow');
    const kn = knife(g, cx(5) - 30, 600, cx(5) + 790, 560, tReset);
    const num = rise(s.num, '$40 MILLION', cx(5) + 24, 330, 110, { w: 800 });
    const tk = tick(g, cx(5) + 700, 170, 1.4);
    ev(tF, 'clack');
    return t => {
      let p = t < kn.cut ? 0.25 + 0.25 * seg(t, t0 - 0.4, tReset) : 0.32 * clamp((t - tB) / 3.2);
      s.level(p); kn.set(t); tk.set(seg(t, tWin, tWin + 0.2)); vis(tk.p, t < kn.cut + 0.3);
      num.climb(t, tF, 0.42);
    };
  });

  // ——— L15–L16 Drew Svitko, in the Pennsylvania Lottery's own words ———
  scene('svitko', ls('L15'), { layout: 'spread', fig: 'Fig. 9   Pennsylvania Lottery release' }, g => {
    const text = "Powerball players are motivated by larger jackpots and that's what these game changes are designed to create.";
    const mk = rise(g, '“', 664, 640, 360, { w: 800, fill: C.ink }), dt = rise(g, 'July 8, 2015', 680, 204, 40, { w: 800 });
    const rl = el('line', { x1: 680, x2: 680, y1: 224, y2: 224, stroke: C.ink, 'stroke-width': 4 }, g);
    const lbl = rise(g, 'PENNSYLVANIA LOTTERY  ·  PRESS RELEASE', 680, 290, 26, { w: 700, ls: '0.08em' });
    const qt = quote(g, 'L16', LW('L16'), text, 680, 730, 1110, 60);
    const a = qt.words.find(o => o.show === 'designed'), b = qt.words.find(o => o.show === 'create.');
    const uy = a.y + 16, ul = pline(g, [[a.x - 4, uy], [(a.x + b.x + b.w) / 2, uy + 4], [b.x + b.w - 6, uy - 1]], 71, w('L16', 'create'), 0.45, 3.4);
    const tM = w('L15', 'lottery'), tD = w('L15', 'director'), tR = w('L15', 'why');
    ev(tM, 'clack');
    const tLb = w('L15', 'said');
    return t => { mk.climb(t, tM, 0.3); lbl.at(t, tLb); dt.at(t, tD); rl.setAttribute('x2', 680 + 1110 * seg(t, tR, tR + 0.8)); qt.set(t); ul.set(t); };
  });

  // ——— L17 "jackpot fatigue", set giant on the grey page; the days before sales began ———
  scene('fatigue', ls('L17'), { layout: 'page', fig: 'Fig. 10   Montana, two days before sales' }, g => {
    const days = ['Oct 2', 'Oct 3', 'Oct 4'], tD = w('L17', 'days'), tSales = w('L17', 'began'), tMt = w('L17', "montana's"), tN = w('L17', 'named');
    const cs = cells(g, 3, cx(7), 190, 206, 150, 24);
    const labs = cs.map((c, i) => rise(c.inner, days[i], c.x + 18, c.y + 46, 32, { w: 800 }));
    const sl = rise(cs[2].inner, 'sales begin', cs[2].x + 18, cs[2].y + 124, 24, { w: 500, fill: C.g2 });
    const rg = ring(g, cs[0].x + 70, cs[0].y + 36, 72, 34, 81, tN, 0.6);
    const lead = rise(g, "Montana's lottery director:", 96, 420, 28, { w: 500, fill: C.g2 });
    const j = rise(g, 'jackpot', 80, 640, 250, { w: 800 }), f = rise(g, 'fatigue.', 80, 880, 250, { w: 800 });
    const tJ = w('L17', 'jackpot'), tF = w('L17', 'fatigue');
    ev(tJ, 'clack'); ev(tF, 'clack');
    return t => {
      cs.forEach((c, i) => { c.set(seg(t, tD + i * 0.14, tD + i * 0.14 + 0.28)); labs[i].at(t, tD + i * 0.14 + 0.1); });
      sl.at(t, tSales); rg.set(t); lead.at(t, tMt);
      j.climb(t, tJ, 0.3); f.climb(t, tF, 0.3);
    };
  });

  // ——— L18 the same sales twice: the second jackpot has to grow much taller ———
  scene('twice', ls('L18'), { layout: 'spread', fig: 'Fig. 11   Jackpot needed for the same sales' }, g => {
    const base = 860, bw = 110, tJ = w('L18', 'jackpot'), tS = w('L18', 'sells'), tO = w('L18', 'once'), tSig = w('L18', 'significantly'), tA = w('L18', 'again');
    const col = (x, h, fill) => { const r = rect(g, x, base, bw, 0, fill); return p => { r.setAttribute('y', base - h * p); r.setAttribute('height', h * p); }; };
    const A = [col(cx(5), 230, C.ink), col(cx(5) + bw + 16, 300, C.g1)];
    const Bj = col(cx(8), 230, C.ink), Bx = (() => { const r = rect(g, cx(8), base - 230, bw, 0, C.acc); return p => { r.setAttribute('y', base - 230 - 360 * p); r.setAttribute('height', 360 * p); }; })();
    const Bs = col(cx(8) + bw + 16, 300, C.g1);
    el('line', { x1: 680, x2: 1824, y1: base, y2: base, stroke: C.ink, 'stroke-width': 2 }, g);
    const lab = [['first time', cx(5)], ['next time', cx(8)]].map(([s, x]) => rise(g, s, x, base + 46, 28, { w: 500 }));
    const leg = [rise(g, 'JACKPOT', cx(5), base + 86, 20, { w: 700, fill: C.ink, ls: '0.1em' }), rise(g, 'SALES', cx(5) + bw + 16, base + 86, 20, { w: 700, fill: C.g2, ls: '0.1em' })];
    const ln = el('line', { x1: cx(5) + bw + 16, x2: cx(5) + bw + 16, y1: base - 300, y2: base - 300, stroke: C.g2, 'stroke-width': 1, 'stroke-dasharray': '6 6' }, g);
    ev(tSig, 'sine', { d: 1.3 });
    return t => {
      A[0](snap(seg(t, tJ, tJ + 0.3))); A[1](snap(seg(t, tS, tS + 0.3))); lab[0].at(t, tJ); leg.forEach(l => l.at(t, tS));
      ln.setAttribute('x2', lerp(cx(5) + bw + 16, cx(8) + 2 * bw + 16, seg(t, tO - 0.3, tO + 0.3)));
      Bj(snap(seg(t, tO, tO + 0.3))); lab[1].at(t, tO);
      Bs(0.5 * snap(seg(t, tO + 0.1, tO + 0.4)) + 0.5 * seg(t, tSig + 0.4, tA));
      Bx(seg(t, tSig, tSig + 1.3));
    };
  });

  // ——— L19 Montana's Powerball income, one year to the next ———
  scene('montana', ls('L19'), { layout: 'spread', fig: 'Fig. 12   Montana Lottery, Powerball income' }, g => {
    const tA = w('L19', 'money'), tB = w('L19', 'fallen'), tN = w('L19', 'nearly'), tF = w('L19', 'fifth');
    const BX = cx(7), u = 40;
    const r1 = [rise(g, 'FY2014', 680, 330, 28, { w: 500, fill: C.g2 }), rise(g, '$15.5M', 680, 410, 72, { w: 800 })], b1 = hbar(g, BX, 350, 15.5 * u, 64, C.ink);
    const r2 = [rise(g, 'FY2015', 680, 560, 28, { w: 500, fill: C.g2 }), rise(g, '$12.5M', 680, 640, 72, { w: 800 })], ghost = hbar(g, BX, 580, 15.5 * u, 64, C.g1), b2 = hbar(g, BX, 580, 12.5 * u, 64, C.ink);
    const x0 = BX + 12.5 * u + 4, x1 = BX + 15.5 * u - 4;
    const br = pline(g, [[x0, 662], [x0 + 3, 676], [(x0 + x1) / 2, 679], [x1 - 3, 676], [x1, 662]], 91, tN, 0.35);
    const nt = note(g, 'nearly a fifth', x0 - 40, 730, tF);
    return t => {
      r1.forEach(r => r.at(t, tA)); b1.set(seg(t, tA, tA + 0.5));
      r2.forEach(r => r.at(t, tB)); ghost.set(seg(t, tB, tB + 0.3)); b2.set(seg(t, tB + 0.2, tB + 0.6));
      br.set(t); nt.set(t);
    };
  });

  // ——— L20 the redesigned game: the sign climbs in eased steps across drawings, with no reset ———
  scene('rolls', ls('L20'), { layout: 'spread', fig: 'Fig. 13   The new game rolls over for longer' }, g => {
    const s = sign(g, cx(4), 180, 700, 580), n = 12, t0 = ls('L20'), tEnd = we('L20', 'higher');
    const cs = cells(g, n, 680, 800, 80, 80, 14);
    const step = (tEnd - t0) / n, nt = note(g, 'no reset', cx(10) - 40, 360, w('L20', 'longer'), { size: 34 });
    for (let i = 0; i < n; i++) ev(t0 + i * step, 'tick');
    return t => {
      cs.forEach((c, i) => c.set(seg(t, t0 + i * step, t0 + i * step + 0.2)));
      s.level(0.06 + 0.9 * steps(t, t0, t0 + n * step, n)); nt.set(t);
    };
  });

  // ——— L21–L22 how often somebody wins: dots on a timeline; the odds stretch while the crowd doubles ———
  scene('winners', ls('L21'), { layout: 'spread', fig: 'Fig. 14   How often somebody, somewhere, wins' }, g => {
    const tL = w('L21', 'noticed'), tP = w('L21', 'players'), tJ = w('L21', 'players'), tM = w('L22', 'players'), tS = w('L22', 'stretch'), tW = w('L22', 'winnable');
    const line = hbar(g, 680, 558, 1140, 6, C.ink);
    const dots = [...Array(8)].map((_, k) => el('circle', { cx: 760 + k * 140, cy: 561, r: 13, fill: C.ink }, g));
    const ll = rise(g, 'a win, somewhere', 760 - 13, 520, 24, { w: 500, fill: C.g2 });
    const sp = [[740, 900]]; for (let k = 0; k < 12; k++) sp.push([860 + k * 70, 900]);
    const cr = crowd(g, sp, 140, 'grey'); cr.tone(0, 'ink');
    const tDe = w('L21', 'decades'), tNo = w('L21', 'noticed');
    const times = sp.map((_, i) => i === 0 ? tP : i <= 6 ? tDe + i * 0.07 : tM + (i - 7) * 0.07);
    const ob = rise(g, 'JACKPOT ODDS', 680, 296, 22, { w: 700, ls: '0.1em' });
    const b0 = hbar(g, 680, 320, 480, 40, C.ink), b1 = hbar(g, 1160, 320, 320, 40, C.acc);
    const x0 = 760 + 4 * 140, x1 = 760 + 5 * 140;
    const br = pline(g, [[x0, 600], [x0 + 3, 612], [(x0 + x1) / 2, 615], [x1 - 3, 612], [x1, 600]], 101, tW - 0.3, 0.3);
    const nt = note(g, 'feels just as often', x0 - 30, 668, tW);
    for (let k = 0; k < 8; k++) ev(tJ + k * 0.556, 'tick');
    return t => {
      line.set(seg(t, tL, tL + 0.8));
      dots.forEach((d, k) => { const p = snap(seg(t, tJ + k * 0.556, tJ + k * 0.556 + 0.14)); d.setAttribute('r', 13 * p); });
      ll.at(t, tJ + 0.1); cr.enter(t, times);
      ob.at(t, ls('L22')); b0.set(seg(t, ls('L22'), ls('L22') + 0.5)); b1.set(seg(t, tS, tS + 0.9));
      br.set(t); nt.set(t);
    };
  });

  // ——— L23 the back of the ticket again: one middle row starts to widen ———
  scene('back2', ls('L23'), { layout: 'spread', fig: 'Fig. 15   The back of your ticket' }, g => {
    const X = cx(5), Y = 180, W_ = 560, H = 660;
    rect(g, X, Y, W_, H, C.paper, { stroke: C.ink, 'stroke-width': 3 });
    T(g, 'PRIZES', X + 28, Y + 50, 22, { w: 700, ls: '0.1em' });
    const rows = ['5 + 1', '5', '4 + 1', '4', '3 + 1', '3', '2 + 1', '1 + 1', '0 + 1'], f = [1, .78, .6, .46, .4, .3, .26, .2, .16];
    const t0 = ls('L23'), tB = w('L23', 'brought'), tC = w('L23', 'clever');
    const rs = rows.map((s, i) => ({ l: rise(g, s, X + 28, Y + 120 + i * 60, 28, { w: 500 }), b: rect(g, X + 150, Y + 96 + i * 60, 0, 30, i === 2 ? C.ink : C.g1), f: f[i] }));
    const rg = ring(g, X + 70, Y + 110 + 2 * 60, 70, 30, 111, tB, 0.6);
    return t => {
      rs.forEach((r, i) => { const p = snap(seg(t, t0 + 0.3 + i * 0.07, t0 + 0.55 + i * 0.07)); r.l.set(p); r.b.setAttribute('width', (W_ - 190) * r.f * p * (i === 2 ? 1 + 0.5 * clamp((t - tC) / 0.9) : 1)); });
      rg.set(t);
    };
  });
});
