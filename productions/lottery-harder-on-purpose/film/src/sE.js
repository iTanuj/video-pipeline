// Chapter E · The lottery's side (L47–L57)
import { C, el, seg, snap, steps, lerp, clamp, cx, COL, G, rect, rise, T, vis, tr, ev, knife, ring, pline, note, w, we, ls, le, scene, q } from './engine.js';
import { ticket, crowd, sign, hbar, quote, cells, tick, cellGrid } from './props.js';
import { reg } from './registry.js';

reg(() => {
  const LW = id => window.__LINE[id].words;
  // ——— L47–L48 your $2 as 200 cents, knife-cut on the words: 100 prizes, 80 causes, 20 stores and costs ———
  scene('cents2', ls('L47'), { layout: 'spread', fig: 'Fig. 34   Your $2, as Grief split it' }, g => {
    const t0 = ls('L47'), tTwo = w('L47', 'two'), tRo = w('L47', 'roughly'), P = 26, cs = 22, Y = 420;
    const tD = w('L48', 'dollar'), tPr = w('L48', 'prizes'), tE = w('L48', 'eighty'), tCa = w('L48', 'causes'), tTw = w('L48', 'twenty'), tSt = w('L48', 'stores');
    const cell = [...Array(200)].map((_, i) => { const c = Math.floor(i / 5), r = i % 5; return { r: rect(g, 680 + c * P, Y + r * P, cs, cs, C.g1), c, row: r }; });
    const gapX = c => (c >= 20 ? 36 : 0) + (c >= 36 ? 36 : 0);
    const k1 = knife(g, 680 + 20 * P - 2, Y - 30, 680 + 20 * P - 2, Y + 5 * P + 26, tD), k2 = knife(g, 680 + 36 * P + 34, Y - 30, 680 + 36 * P + 34, Y + 5 * P + 26, tTw);
    const labs = [['prizes', 680, tPr], ['causes, such as education', 680 + 20 * P + 36, tCa], ['stores, costs', 680 + 40 * P + 72 - 4, tSt]].map(([s, x, tt], i) => ({ r: rise(g, s, x, Y + 5 * P + 50, 26, { w: 500, anchor: i === 2 ? 'end' : 'start' }), tt }));
    const lt = rise(g, '200 cents', 680, Y - 40, 28, { w: 800 });
    const nt = note(g, 'roughly', 1500, Y - 50, tRo, { size: 34 });
    ev(tTwo, 'tick');
    return t => {
      const s1 = snap(seg(t, k1.cut, k1.cut + 0.3)), s2 = snap(seg(t, k2.cut, k2.cut + 0.3));
      cell.forEach(o => { vis(o.r, t >= t0 + 0.2 + o.c * 0.03); const fill = t >= tTwo + o.c * 0.012; o.r.setAttribute('fill', fill ? C.ink : C.g1); o.r.setAttribute('x', 680 + o.c * P + (o.c >= 20 ? 36 * s1 : 0) + (o.c >= 36 ? 36 * s2 : 0)); });
      k1.set(t); k2.set(t); labs.forEach(l => l.r.at(t, l.tt)); lt.at(t, t0 + 0.3); nt.set(t);
    };
  });

  // ——— L49 the 80 cents stays with the lotteries that own the game, through a nonprofit group ———
  scene('route', ls('L49'), { layout: 'spread', fig: 'Fig. 35   Where the 80 cents goes' }, g => {
    const t0 = ls('L49'), tS = w('L49', 'stays'), tL = w('L49', 'lotteries'), tTh = w('L49', 'through'), tN = w('L49', 'nonprofit'), P = 28, Y = 420;
    for (let i = 0; i < 80; i++) rect(g, 680 + Math.floor(i / 5) * P, Y + (i % 5) * P, 24, 24, C.ink);
    rise(g, '80 cents', 680, Y - 40, 28, { w: 800 });
    const box = (x, y, w_, h, s, tt) => { const r = rect(g, x, y, w_, h, C.paper, { stroke: C.ink, 'stroke-width': 3 }); const l = rise(g, s, x + 20, y + h / 2 + 10, 28, { w: 800 }); return t => { const p = snap(seg(t, tt, tt + 0.3)); r.setAttribute('width', w_ * p); l.at(t, tt + 0.15); }; };
    const bN = box(1200, 400, 290, 110, 'nonprofit group', tN), bL = box(1200, 640, 600, 130, 'the lotteries that own the game', tL);
    const a1 = pline(g, [[1140, 466], [1170, 466], [1196, 456]], 171, tN - 0.3, 0.3), a2 = pline(g, [[1340, 516], [1344, 580], [1340, 636]], 172, tTh, 0.3);
    const a3 = pline(g, [[1000, 570], [1060, 660], [1194, 700]], 173, tS, 0.4);
    return t => { bN(t); bL(t); a1.set(t); a2.set(t); a3.set(t); };
  });

  // ——— L50 if bigger jackpots sell more tickets, the 80-cent block grows with the sign ———
  scene('programs', ls('L50'), { layout: 'spread', fig: 'Fig. 36   If bigger jackpots sell more tickets' }, g => {
    const t0 = ls('L50'), tB = w('L50', 'bigger'), tM = w('L50', 'more'), tPr = w('L50', 'programs'), tMo = w('L50', 'money'), P = 22, Y = 440;
    const s = sign(g, 680, 200, 400, 660);
    const cellsA = [...Array(24 * 5)].map((_, i) => ({ r: rect(g, 1180 + Math.floor(i / 5) * P, Y + (i % 5) * P, 18, 18, C.ink), c: Math.floor(i / 5) }));
    const lb = rise(g, 'the 80-cent share, per drawing', 1180, Y - 40, 26, { w: 500 }), lp = rise(g, 'programs those lotteries pay for', 1180, Y + 5 * P + 50, 26, { w: 800 });
    const nt = note(g, 'if', 1180, 300, t0, { size: 56, d: 0.3 });
    return t => {
      const grow = seg(t, tM, tPr + 0.8);
      s.level(0.25 + 0.6 * grow);
      cellsA.forEach(o => vis(o.r, o.c < 16 + 8 * grow));
      lb.at(t, tB); lp.at(t, tMo - 0.3); nt.set(t);
    };
  });

  // ——— L51 the same January drawing: 73 tickets won $1 million, 827 won $50,000 ———
  scene('lower', ls('L51'), { layout: 'spread', fig: 'Fig. 37   Jan 13, 2016: the lower prizes' }, g => {
    const t0 = ls('L51'), t73 = w('L51', 'seventy-three'), t827 = w('L51', 'eight'), tM = w('L51', 'million'), tF = w('L51', 'fifty');
    const A = [...Array(73)].map((_, i) => rect(g, 680 + (i % 9) * 52, 250 + Math.floor(i / 9) * 58, 42, 46, C.paper, { stroke: C.g1, 'stroke-width': 2 }));
    const B = [...Array(827)].map((_, i) => rect(g, 1240 + (i % 30) * 19, 250 + Math.floor(i / 30) * 17, 15, 13, C.paper, { stroke: C.g1, 'stroke-width': 1.5 }));
    const la = [rise(g, '$1,000,000', 680, 800, 48, { w: 800 }), rise(g, '73 tickets', 680, 840, 28, { w: 500 })];
    const lb = [rise(g, '$50,000', 1240, 800, 48, { w: 800 }), rise(g, '827 tickets', 1240, 840, 28, { w: 500 })];
    for (let k = 0; k < 8; k++) ev(t73 + k * 0.06, 'tap');
    ev(t827, 'paper');
    return t => {
      A.forEach((r, i) => r.setAttribute('fill', t >= t73 + i * 0.008 ? C.ink : C.paper));
      B.forEach((r, i) => r.setAttribute('fill', t >= t827 + i * 0.0012 ? C.ink : C.paper));
      la.forEach(l => l.at(t, tM)); lb.forEach(l => l.at(t, tF));
    };
  });

  // ——— L52 the operators' pitch, ticked: better overall odds, more people winning something ———
  scene('pitch', ls('L52'), { layout: 'spread', fig: "Fig. 38   The operators' pitch, checked" }, g => {
    const tO = w('L52', 'odds'), tS = w('L52', 'something'), tT = w('L52', 'true'), t0 = ls('L52');
    const rows = [['Better overall odds', 360, tO], ['More people winning something', 600, tS]].map(([s, y, tt]) => {
      const bx = el('rect', { x: 680, y: y - 62, width: 72, height: 72, fill: 'none', stroke: C.ink, 'stroke-width': 4 }, g);
      return { l: rise(g, s, 790, y, 60, { w: 800 }), k: tick(g, 716, y - 26, 1.6), tt };
    });
    const nt = note(g, 'about 1 in 25, was 1 in 32', 790, 440, tT, { size: 32 });
    rows.forEach(r => ev(r.tt + 0.2, 'pencil', { d: 0.25 }));
    return t => { rows.forEach((r, i) => { r.l.at(t, t0 + 0.3 + i * 0.5); r.k.set(seg(t, r.tt + 0.2, r.tt + 0.45)); }); nt.set(t); };
  });

  // ——— L53 "jackpot fatigue" comes back, smaller and grey ———
  scene('wears', ls('L53'), { layout: 'page', fig: 'Fig. 39   The effect wears off' }, g => {
    const tP = w('L53', 'people'), tR = w('L53', 'running'), tW = w('L53', 'wears');
    const j = rise(g, 'jackpot', 90, 330, 150, { w: 800, fill: C.g2 }), f = rise(g, 'fatigue', 90, 480, 150, { w: 800, fill: C.g2 });
    const rg = rise(g, 'said by the people who run the games', cx(7), 480, 28, { w: 500 });
    return t => { j.at(t, tP); f.at(t, tP + 0.125); rg.at(t, tR); };
  });

  // ——— L54 Mega Millions 2020: a sales bar loses a tenth by knife cut ———
  scene('mega', ls('L54'), { layout: 'spread', fig: 'Fig. 40   Mega Millions sales' }, g => {
    const t0 = ls('L54'), tMg = w('L54', 'mega'), tR = w('L54', 'reported'), tTen = w('L54', 'ten'), tY = w('L54', 'twenty'), tF = w('L54', 'fatigue'), W_ = 1000;
    const lab = rise(g, 'MEGA MILLIONS', 680, 330, 22, { w: 700, ls: '0.1em' }), yr = rise(g, '2020', 680, 420, 72, { w: 800 });
    const bar = hbar(g, 680, 460, W_, 120, C.ink), cut = rect(g, 680 + W_ * 0.9, 460, W_ * 0.1, 120, C.ink);
    const kn = knife(g, 680 + W_ * 0.9, 440, 680 + W_ * 0.9, 600, tTen);
    const l2 = rise(g, 'sales, down another 10%', 680, 640, 28, { w: 500 });
    const nt = note(g, 'jackpot fatigue', 680 + W_ * 0.9 - 80, 700, w('L54', 'jackpot'));
    const rgc = ring(g, 680 + W_ * 0.95, 520, 90, 90, 177, w('L54', 'blaming'), 0.5);
    return t => {
      lab.at(t, tMg); bar.set(seg(t, tMg, tMg + 0.6) * 0.9); yr.at(t, tY);
      vis(cut, seg(t, tMg, tMg + 0.6) >= 1);
      const p = snap(seg(t, kn.cut, kn.cut + 0.4)); cut.setAttribute('y', 460 + 600 * p); cut.setAttribute('fill', p > 0 ? C.g1 : C.ink); if (p >= 1) vis(cut, false);
      kn.set(t); l2.at(t, tR); nt.set(t); rgc.set(t);
    };
  });

  // ——— L55 five years later: slightly better odds, and a five-dollar ticket ———
  scene('five', ls('L55'), { layout: 'spread', fig: 'Fig. 41   Mega Millions, 2025' }, g => {
    const t0 = ls('L55'), tSl = w('L55', 'slightly'), tF = w('L55', 'five-dollar'), W_ = 1000, f = 290472336 / 302575350;
    const p2 = rise(g, '$2', 670, 470, 300, { w: 800 }), p5 = rise(g, '$5', 670, 470, 300, { w: 800, fill: C.acc });
    const lo = rise(g, 'jackpot odds  1 in 302,575,350  →  1 in 290,472,336', 680, 600, 28, { w: 500 });
    const bar = rect(g, 680, 630, W_, 70, C.ink), kn = knife(g, 680 + W_ * f, 610, 680 + W_ * f, 720, tSl + 0.2);
    ev(tF, 'tick'); ev(tF, 'sine', { d: 0.5 });
    return t => {
      p2.at(t, t0 + 0.2); p2.g.setAttribute('display', t < tF ? 'inline' : 'none'); p5.climb(t, tF, 0.42);
      lo.at(t, t0 + 0.5); bar.setAttribute('width', t >= kn.cut ? W_ * f : W_ * snap(seg(t, t0 + 0.5, t0 + 0.9))); kn.set(t);
    };
  });

  // ——— L56 its stated reason, word for word ———
  scene('reason', ls('L56'), { layout: 'spread', fig: 'Fig. 42   Mega Millions, in its own words' }, g => {
    const tS = w('L56', 'stated'), tW = w('L56', 'word'), tP = w('L56', 'prizes');
    const mk = rise(g, '“', 664, 600, 360, { w: 800, fill: C.ink }), rl = hbar(g, 680, 222, 1110, 4, C.ink), lbl = rise(g, 'MEGA MILLIONS  ·  ITS STATED REASON', 680, 290, 26, { w: 700, ls: '0.08em' });
    const qt = quote(g, 'L56', LW('L56'), 'Players told us they want bigger non-jackpot prizes.', 680, 700, 1110, 84);
    const a = qt.words.find(o => o.show === 'non-jackpot'), b = qt.words.find(o => o.show === 'prizes.');
    const ul = pline(g, [[a.x, a.y + 22], [(a.x + b.x + b.w) / 2, a.y + 27], [b.x + b.w - 8, a.y + 21]], 181, tP + 0.1, 0.45, 3.4);
    return t => { mk.climb(t, tS, 0.3); lbl.at(t, w('L56', 'reason')); rl.set(seg(t, tW, tW + 0.8)); qt.set(t); ul.set(t); };
  });

  // ——— L57 back to the question in your pocket: the ticket rises out of it, next to the tall empty bar ———
  scene('pocket2', ls('L57'), { layout: 'spread', fig: 'Fig. 43   Your ticket' }, g => {
    const X = cx(5), Y = 210, W_ = 440, H = 520, t0 = ls('L57'), tQ = w('L57', 'question'), tPk = w('L57', 'pocket'), tT = w('L57', 'ticket');
    const card = el('g', {}, g), k = ticket(card, X, Y, W_, H, { size: 260 });
    const P0 = X - 40, P1 = X + W_ + 40, PY = 740;
    const pk = [pline(g, [[P0, PY], [P0 + 6, 900], [P0 + 2, 1090]], 191, t0 + 0.2, 0.3), pline(g, [[P1, PY], [P1 - 4, 900], [P1 + 2, 1090]], 192, t0 + 0.45, 0.3), pline(g, [[P0 - 10, PY - 2], [(P0 + P1) / 2, PY + 16], [P1 + 12, PY]], 193, tPk, 0.35)];
    const BX = cx(9), BW = 170, BY0 = 980, BY1 = 170;
    const bar = el('path', { fill: 'none', stroke: C.ink, 'stroke-width': 4 }, g);
    const nq = note(g, '$?', BX + 30, BY1 - 20, tQ + 0.4, { size: 56, rot: -3, d: 0.4 });
    ev(tT, 'paper');
    return t => {
      k.set(t, -10); card.setAttribute('transform', `translate(0 ${500 * (1 - snap(seg(t, tT, tT + 0.42)))})`);
      pk.forEach(p => p.set(t));
      const p = snap(seg(t, tQ, tQ + 0.5)), top = lerp(BY0, BY1, p);
      bar.setAttribute('d', p > 0 ? `M${BX} ${top} L${BX} ${BY0} L${BX + BW} ${BY0} L${BX + BW} ${top}` : 'M0 0'); nq.set(t);
    };
  });
});
