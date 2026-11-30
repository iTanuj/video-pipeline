// Chapter D · Nineteen drawings (L37–L46)
import { C, el, seg, snap, steps, lerp, clamp, cx, COL, G, rect, rise, T, vis, tr, ev, knife, ring, pline, note, w, we, ls, le, scene, q, camera } from './engine.js';
import { ticket, crowd, sign, hbar, quote, cells, tick, cellGrid, figure } from './props.js';
import { reg } from './registry.js';

reg(() => {
  // ——— L37–L38 the calendar strip: Nov 4 ticked, then 19 empty drawings, one per sixteenth ———
  scene('nineteen', ls('L37'), { layout: 'spread', fig: 'Fig. 25   Every drawing, Nov 4, 2015 to Jan 13, 2016' }, g => {
    const n = 21, pitch = 54, cw = 48, y = 360, ch = 130;
    const cs = cells(g, n, 680, y, cw, ch, pitch - cw);
    const tW = w('L37', 'win'), tNov = w('L37', 'november'), tN = w('L37', 'nineteen'), tRow = w('L37', 'row'), tR = w('L38', 'run'), tE = w('L38', 'expect');
    const nums = cs.slice(1, 20).map((c, i) => T(c.inner, String(i + 1), c.x + cw / 2, c.y + ch - 16, 22, { w: 500, fill: C.g2, anchor: 'middle' }));
    const tk = tick(g, 680 + cw / 2, y + 60, 1.1);
    const l0 = rise(g, 'Nov 4', 680, y + ch + 40, 24, { w: 500 }), l1 = rise(g, 'Jan 13', 680 + 20 * pitch + cw, y + ch + 40, 24, { w: 500, fill: C.g2, anchor: 'end' });
    const step = 0.125;
    for (let i = 0; i < 19; i++) ev(tN + i * step, 'tap');
    const big = rise(g, '19', 664, 880, 300, { w: 800 }), sub = rise(g, 'drawings in a row, no jackpot winner', 1160, 880, 28, { w: 500 });
    const x0 = 680 + pitch, x1 = 680 + 19 * pitch + cw;
    const br = pline(g, [[x0, y - 14], [x0 + 4, y - 30], [(x0 + x1) / 2, y - 34], [x1 - 4, y - 30], [x1, y - 14]], 151, tR, 0.45);
    const nt = note(g, 'more likely to roll', (x0 + x1) / 2 - 140, y - 60, tE);
    ev(tRow, 'clack');
    return t => {
      cs[0].set(seg(t, tW - 0.2, tW + 0.05)); tk.set(seg(t, tNov, tNov + 0.25)); l0.at(t, w('L37', 'fourth'));
      for (let i = 1; i < 20; i++) cs[i].set(seg(t, tN + (i - 1) * step, tN + (i - 1) * step + 0.18));
      cs[20].set(seg(t, tN + 19 * step + 0.2, tN + 19 * step + 0.4)); l1.at(t, tN + 19 * step + 0.3);
      big.climb(t, tRow, 0.42); sub.at(t, tRow + 0.4); br.set(t); nt.set(t);
    };
  });

  // ——— L39 the final day: one figure at a table, three microphones ———
  scene('grief', ls('L39'), { layout: 'spread', fig: 'Fig. 26   Press conference, Jan 13, 2016' }, g => {
    const tG = w('L39', 'grief'), tT = w('L39', 'texas'), tO = w('L39', 'official'), tR = w('L39', 'group'), tF = w('L39', 'final');
    const cr = crowd(g, [[cx(7) + 60, 740]], 300, 'ink');
    const tab = hbar(g, cx(5), 700, 760, 18, C.ink), legs = [cx(5) + 40, cx(5) + 700].map(x => rect(g, x, 718, 16, 0, C.ink));
    const mics = [-120, 0, 120].map(dx => { const m = el('g', {}, g); rect(m, cx(7) + 60 + dx - 4, 560, 8, 140, C.ink); el('circle', { cx: cx(7) + 60 + dx, cy: 550, r: 20, fill: C.ink }, m); return m; });
    const lab = rise(g, 'Texas Lottery', 680, 260, 28, { w: 500, fill: C.g2 }), dt = rise(g, 'January 13, 2016', 680, 330, 56, { w: 800 }), fd = rise(g, 'the final day of the run', 680, 380, 28, { w: 500 });
    mics.forEach((m, i) => ev(tR + i * 0.125, 'tap'));
    return t => {
      cr.enter(t, [tG], 0.3); tab.set(seg(t, tO, tO + 0.4)); legs.forEach(l => l.setAttribute('height', 160 * snap(seg(t, tO + 0.3, tO + 0.5))));
      mics.forEach((m, i) => { const p = snap(seg(t, tR + i * 0.125, tR + i * 0.125 + 0.2)); m.setAttribute('transform', `translate(0 ${200 * (1 - p)})`); vis(m, p > 0); });
      lab.at(t, tT); dt.at(t, tF); fd.at(t, tF + 0.2);
    };
  });

  // ——— L40 $2,650,000,000 of tickets since the last win ———
  scene('sold', ls('L40'), { layout: 'spread', fig: 'Fig. 27   Tickets sold, Nov 4 to Jan 13' }, g => {
    const t0 = ls('L40'), tTwo = w('L40', 'two'), tTk = w('L40', 'tickets'), tS = w('L40', 'sold');
    const lab = rise(g, 'POWERBALL TICKETS SOLD', 680, 300, 22, { w: 700, ls: '0.1em' });
    const big = rise(g, '$2,650,000,000', 670, 560, 138, { w: 800 });
    const rl = hbar(g, 680, 610, 1140, 3, C.ink), nt = note(g, 'since Nov 4', 680, 690, tTk, { size: 34 });
    ev(tTwo, 'clack');
    return t => { lab.at(t, t0 + 0.3); big.climb(t, tTwo, 0.6, 4); rl.set(seg(t, tS, tS + 0.6)); nt.set(t); };
  });

  // ——— L41 about $1.3 million a minute: a clock hand sweeps, one block per minute ———
  scene('rate', ls('L41'), { layout: 'spread', fig: 'Fig. 28   Expected buying, the evening rush' }, g => {
    const t0 = ls('L41'), tE = w('L41', 'expected'), tA = w('L41', 'about'), tM = w('L41', 'minute'), CX = 920, CY = 560, R = 210;
    el('circle', { cx: CX, cy: CY, r: R, fill: 'none', stroke: C.ink, 'stroke-width': 4 }, g);
    for (let k = 0; k < 12; k++) { const a = k * Math.PI / 6; el('line', { x1: CX + Math.cos(a) * (R - 22), y1: CY + Math.sin(a) * (R - 22), x2: CX + Math.cos(a) * (R - 6), y2: CY + Math.sin(a) * (R - 6), stroke: C.ink, 'stroke-width': 4 }, g); }
    const hand = el('line', { x1: CX, y1: CY, x2: CX, y2: CY - R + 34, stroke: C.ink, 'stroke-width': 6, 'stroke-linecap': 'round' }, g);
    el('circle', { cx: CX, cy: CY, r: 10, fill: C.ink }, g);
    const per = 1.0, tS = t0 + 0.3, N = 6;
    const blocks = [...Array(N)].map((_, k) => rect(g, 1300, 860 - (k + 1) * 64, 300, 0, C.ink));
    for (let k = 1; k <= N; k++) ev(tS + k * per, 'tick');
    const lab = rise(g, 'one block = $1.3 million', 1300, 300, 28, { w: 800 }), nt = note(g, 'expected', 1300, 360, tE + 0.2, { size: 32 });
    const ml = rise(g, '1 minute per turn', CX, CY + R + 60, 26, { w: 500, fill: C.g2, anchor: 'middle' });
    return t => {
      const a = clamp((t - tS) / per, 0, N) * 360; hand.setAttribute('transform', `rotate(${a} ${CX} ${CY})`);
      blocks.forEach((b, k) => { const p = snap(seg(t, tS + (k + 1) * per, tS + (k + 1) * per + 0.15)); b.setAttribute('height', 56 * p); b.setAttribute('y', 860 - k * 64 - 56 * p); });
      lab.at(t, tA); nt.set(t); ml.at(t, t0 + 0.4);
    };
  });

  // ——— L42 one of those lines: a queue under the sign; one figure in ink, two dollars in hand ———
  scene('queue', ls('L42'), { layout: 'spread', fig: 'Fig. 29   One of those lines' }, g => {
    const t0 = ls('L42'), tL = w('L42', 'lines'), tTwo = w('L42', 'two'), tS = w('L42', 'sign');
    const s = sign(g, cx(5), 170, 860, 300);
    const sp = []; for (let k = 0; k < 16; k++) sp.push([720 + k * 70, 900]);
    const cr = crowd(g, sp, 150, 'grey'), you = 12; cr.tone(you, 'ink');
    const tkt = rect(g, sp[you][0] + 12, 900 - 96, 30, 20, C.paper, { stroke: C.ink, 'stroke-width': 3 });
    const times = sp.map((_, i) => t0 + 0.2 + (15 - i) * 0.06);
    const nt = note(g, 'you', sp[you][0] - 24, 700, tTwo + 0.2, { size: 34 });
    ev(tTwo, 'tap');
    return t => { cr.enter(t, times); vis(tkt, t >= tTwo); nt.set(t); s.level(0.55 + 0.25 * steps(t, tS - 0.2, tS + 0.25, 1)); };
  });

  // ——— L43 that night: $1,586,400,000, three tickets, the sign's bar knife-cut into three equal blocks ———
  scene('split3', ls('L43'), { layout: 'spread', fig: 'Fig. 30   January 13, 2016: three winning tickets' }, g => {
    const t0 = ls('L43'), tN = w('L43', 'night'), tSp = w('L43', 'split'), keys = ['california', 'florida', 'tennessee'], tags = ['CA', 'FL', 'TN'];
    rect(g, 680, 170, 1144, 360, C.paper, { stroke: C.ink, 'stroke-width': 6 });
    T(g, 'JACKPOT', 704, 214, 24, { w: 700, ls: '0.12em' });
    const num = rise(g, '$1,586,400,000', 700, 380, 128, { w: 800 });
    const W3 = (1144 - 48 - 48) / 3, bx = [0, 1, 2].map(i => 704 + i * (W3 + 24));
    const bars = [0, 1, 2].map(i => rect(g, 704, 420, 0, 80, C.acc));
    const k1 = knife(g, 704 + W3 + 12, 400, 704 + W3 + 12, 520, tSp), k2 = knife(g, 704 + 2 * W3 + 36, 400, 704 + 2 * W3 + 36, 520, tSp + 0.06);
    const cards = keys.map((k, i) => { const tt = w('L43', k), x = bx[i] + W3 / 2 - 90; const c = ticket(g, x, 620, 180, 250, { size: 80, label: false }); const lb = rise(g, tags[i], x, 920, 32, { w: 800 }); return { c, lb, tt }; });
    ev(tN, 'clack');
    return t => {
      num.climb(t, t0 + 0.2, 0.5, 4);
      const p = snap(seg(t, tSp + 0.15, tSp + 0.5));
      bars.forEach((b, i) => { const full = seg(t, tN, tN + 0.5); if (t < tSp + 0.15) { b.setAttribute('x', 704); b.setAttribute('width', i === 0 ? (1144 - 48) * full : 0); } else { const T3 = (1144 - 48) / 3; b.setAttribute('x', lerp(704 + i * T3, bx[i], p)); b.setAttribute('width', lerp(T3, W3, p)); } });
      k1.set(t); k2.set(t);
      cards.forEach(o => { o.c.set(t, o.tt); o.lb.at(t, o.tt + 0.1); });
    };
  });

  // ——— L44 the Robinsons' share: annuity on the sign, cash taken ———
  scene('robinsons', ls('L44'), { layout: 'spread', fig: 'Fig. 31   One winning share, two ways to take it' }, g => {
    const t0 = ls('L44'), tL = w('L44', 'lisa'), tJ = w('L44', 'john'), tS = w('L44', 'share'), tC = w('L44', 'cash'), tX = w('L44', 'twenty-eight');
    const cr = crowd(g, [[1580, 860], [1690, 860]], 230, 'ink');
    const r1 = [rise(g, 'One share, as the annuity', 680, 330, 28, { w: 500, fill: C.g2 }), rise(g, '$528.8M', 680, 430, 96, { w: 800, fill: C.g1 })];
    const r2 = [rise(g, 'Taken as cash', 680, 590, 28, { w: 500 }), rise(g, '$327,835,000', 680, 690, 96, { w: 800 })];
    const bb = r2[1].t.getBBox();
    const rg = ring(g, bb.x + bb.width / 2, bb.y + bb.height / 2 + 6, bb.width / 2 + 36, bb.height / 2 + 20, 161, tX, 0.6);
    return t => { cr.enter(t, [tL, tJ], 0.3); r1.forEach(r => r.at(t, tS)); r2.forEach(r => r.at(t, tC)); rg.set(t); };
  });

  // ——— L45 about a fifth of the number on the sign ———
  scene('fifth', ls('L45'), { layout: 'spread', fig: 'Fig. 32   Their cash, against the sign' }, g => {
    const t0 = ls('L45'), tF = w('L45', 'fifth'), tT = w('L45', 'tax'), W_ = 1140, f = 327835000 / 1586400000;
    const lab = rise(g, 'the sign: $1,586,400,000', 680, 400, 28, { w: 500, fill: C.g2 });
    const full = hbar(g, 680, 430, W_, 130, C.ink), rest = rect(g, 680 + W_ * f, 430, 0, 130, C.g1);
    const l2 = rise(g, 'their cash: about a fifth', 680, 620, 28, { w: 800 });
    const nt = note(g, 'before tax', 680 + W_ * f + 30, 640, tT, { size: 34 });
    const bx1 = 680 + W_ * f;
    const br = pline(g, [[684, 578], [688, 592], [(684 + bx1) / 2, 595], [bx1 - 4, 592], [bx1, 578]], 166, w('L45', 'sign'), 0.4);
    ev(tF, 'tick');
    return t => {
      lab.at(t, t0); full.set(seg(t, t0, t0 + 0.4));
      const p = t >= tF ? 1 : 0; rest.setAttribute('width', W_ * (1 - f) * p);
      l2.at(t, tF + 0.1); nt.set(t); br.set(t);
    };
  });

  // ——— L46 who came out ahead? The $2, still undivided ———
  scene('ahead', ls('L46'), { layout: 'spread', fig: 'Fig. 33   Your $2' }, g => {
    const tL = w('L46', 'lottery'), tN = w('L46', 'not'), t0 = ls('L46');
    const o = el('rect', { x: 680, y: 420, width: 1140, height: 140, fill: 'none', stroke: C.ink, 'stroke-width': 4 }, g);
    const L = 2 * (1140 + 140); o.setAttribute('stroke-dasharray', `${L} ${L + 4}`);
    const p2 = rise(g, '$2.00', 680, 380, 64, { w: 800 }), q_ = note(g, 'who gets what?', 1500, 640, tN, { size: 34 });
    ev(tL, 'pencil', { d: 0.7 });
    return t => { o.setAttribute('stroke-dashoffset', L * (1 - seg(t, tL, tL + 0.7))); p2.at(t, t0 + 0.4); q_.set(t); };
  });
});
