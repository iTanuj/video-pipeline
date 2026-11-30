// Chapter A · Same ticket, longer odds (L01–L10)
import { C, el, seg, snap, lerp, clamp, cx, COL, G, rect, rise, T, vis, tr, ev, knife, ring, pline, note, w, we, ls, le, scene, q, FPS } from './engine.js';
import { ticket, discs, discIn, crowd, hbar, ladder } from './props.js';
import { reg } from './registry.js';

// the small ticket on the left page (the price that never changes)
export function smallTicket(g, t0 = -10) { const k = ticket(g, 96, 170, 400, 250, { size: 170 }); return t => k.set(t, t0); }

reg(() => {
  // ——— L01 hook: the $2 card from frame 1; on "Longer odds" an odds bar runs out of it and its orange stretch keeps going ———
  scene('hook', 0, { layout: 'page', tr: 'cut' }, g => {
    const k = ticket(g, 242, 240, 680, 420, { size: 380 });
    const pb = k.price.getBBox();
    const r = ring(g, pb.x + pb.width / 2 + 6, pb.y + pb.height / 2 + 4, pb.width / 2 + 60, pb.height / 2 + 34, 21, w('L01', 'dollars'), 0.6);
    const tL = w('L01', 'longer'), ink = hbar(g, 922, 436, 480, 30, C.ink), acc = hbar(g, 1402, 436, 422, 30, C.acc);
    ev(0, 'clack'); ev(tL, 'sine', { d: 1.3 });
    return t => {
      k.set(t, 0, { wipe: 0.001, climb: 0.42 });
      r.set(t);
      ink.set(seg(t, tL, tL + 0.25));
      acc.set(seg(t, tL + 0.25, tL + 1.55));             // the exception: linear, unsnapped
    };
  });

  // ——— L02 the ball swap: 59 white + 10 orange; 35 red-ball discs (ink), 9 knife-cut ———
  scene('swap', ls('L02'), { layout: 'spread', fig: 'Fig. 1   The two ball pools, October 2015' }, g => {
    const st = smallTicket(g), t0 = ls('L02');
    T(g, 'WHITE BALLS', 720 - 22, 196, 22, { w: 700, ls: '0.1em' }); T(g, 'RED BALL', cx(9) + 20 - 22, 196, 22, { w: 700, ls: '0.1em' });
    const wd = discs(g, 69, 10, 720, 240, 56, 22);
    wd.forEach(d => { if (d.i >= 59) { d.c.setAttribute('fill', C.acc); d.c.setAttribute('stroke', 'none'); } });
    const rd = discs(g, 35, 5, cx(9) + 20, 240, 56, 22, { fill: C.ink, stroke: 'none' });
    const tTen = w('L02', 'ten'), tNine = w('L02', 'nine'), tAway = w('L02', 'away');
    const cutT = rd.map((d, i) => i >= 26 ? tNine + (34 - i) * 0.07 : null);
    const knives = rd.map((d, i) => cutT[i] != null ? knife(g, d.x - 30, d.y + 30, d.x + 30, d.y - 30, cutT[i]) : null);
    for (let j = 0; j < 10; j++) ev(tTen + j * 0.07, 'tap');
    const n59 = rise(g, '59', 698, 790, 150, { w: 800 }), n69 = rise(g, '69', 698, 790, 150, { w: 800 });
    const n35 = rise(g, '35', cx(9) - 2, 790, 150, { w: 800 }), n26 = rise(g, '26', cx(9) - 2, 790, 150, { w: 800 });
    const tSw = tTen + 0.7, tSr = tAway + 0.1; ev(tSw, 'clack'); ev(tSr, 'clack');
    return t => {
      st(t);
      wd.forEach(d => discIn(d.c, d.x, d.y, d.i < 59 ? seg(t, t0 + 0.3 + d.i * 0.012, t0 + 0.45 + d.i * 0.012) : seg(t, tTen + (d.i - 59) * 0.07, tTen + (d.i - 59) * 0.07 + 0.12)));
      rd.forEach((d, i) => { discIn(d.c, d.x, d.y, seg(t, t0 + 0.5 + i * 0.012, t0 + 0.65 + i * 0.012)); if (cutT[i] != null) { knives[i].set(t); if (t >= knives[i].cut) vis(d.c, false); } });
      n59.at(t, t0 + 0.5); n59.g.setAttribute('display', t < tSw ? 'inline' : 'none'); n69.climb(t, tSw, 0.3);
      n35.at(t, t0 + 0.6); n35.g.setAttribute('display', t < tSr ? 'inline' : 'none'); n26.climb(t, tSr, 0.3);
    };
  });

  // ——— L03 the stretch: one ticket's jackpot odds, before and after; the added length is orange ———
  scene('stretch', ls('L03'), { layout: 'spread', fig: 'Fig. 2   Jackpot odds for one $2 ticket' }, g => {
    const st = smallTicket(g), L0 = 560, L1 = L0 * 292201338 / 175223510 - L0;
    const tA = w('L03', 'ticket'), tB = w('L03', 'jackpot'), tH = w('L03', 'harder'), tW = w('L03', 'win'), tTwo = w('L03', 'two');
    const la = rise(g, 'Before  ·  1 in 175,223,510', 680, 318, 28, { w: 500, fill: C.g2 });
    const b0 = hbar(g, 680, 344, L0, 52, C.ink);
    const lb = rise(g, 'After  ·  1 in 292,201,338', 680, 528, 28, { w: 500, fill: C.ink });
    const b1 = hbar(g, 680, 554, L0, 52, C.ink), b2 = hbar(g, 680 + L0, 554, L1, 52, C.acc);
    const ux = 120, under = pline(g, [[ux, 392], [ux + 120, 396], [ux + 236, 391]], 31, tTwo, 0.35);
    const x0 = 680 + L0 + 6, x1 = 680 + L0 + L1 - 6;
    const br = pline(g, [[x0, 626], [x0 + 4, 640], [(x0 + x1) / 2, 643], [x1 - 4, 640], [x1, 626]], 32, tH + 0.5, 0.35);
    const nt = note(g, 'about two-thirds longer', x0 + 4, 690, tH + 0.75, { d: 0.6 });
    ev(tH, 'sine', { d: 0.9 });
    return t => {
      st(t); la.at(t, tA); b0.set(seg(t, tA, tA + 0.5)); under.set(t);
      lb.at(t, tB); b1.set(seg(t, tB, tB + 0.5)); b2.set(seg(t, tH, tH + 0.9));
      br.set(t); nt.set(t);
    };
  });

  // ——— L04–L05 three press releases, dated; the pencil underlines one line on each ———
  scene('releases', ls('L04') + 0.42, { layout: 'page', fig: 'Fig. 3   The operators said so, in writing' }, g => {
    const sh = [['July 8, 2015', 'Pennsylvania', 'accident'], ['July 16, 2015', 'Louisiana', 'and'], ['October 1, 2015', 'New York', 'secret']];
    const us = ['explained', 'summer', 'releases'];
    const items = sh.map(([date, who, key], i) => {
      const x = cx(5 + 2 * i), y = 200, W = 268, H = 420, gg = el('g', {}, g), t0 = w('L04', key);
      const id = 'rs' + i, cp = el('clipPath', { id }, gg), cr = el('rect', { x: x - 2, y: y - 2, width: W + 4, height: 0 }, cp);
      const inner = el('g', { 'clip-path': `url(#${id})` }, gg);
      rect(inner, x, y, W, H, C.paper);
      T(inner, date, x + 22, y + 46, 24, { w: 500 });
      rect(inner, x + 22, y + 72, W * 0.62, 14, C.ink);
      const bars = [0.82, 0.74, 0.86, 0.6, 0.8, 0.7, 0.84, 0.52, 0.78, 0.66];
      bars.forEach((f, k) => rect(inner, x + 22, y + 116 + k * 27, (W - 44) * f, 9, C.g1));
      const lab = rise(gg, who, x, 672, 24, { w: 500, fill: C.g2 });
      const uy = y + 116 + (3 + i * 2) * 27 + 20, tu = w('L05', us[i]);
      const u = pline(gg, [[x + 18, uy], [x + 110, uy + 3], [x + W - 40, uy - 1]], 40 + i, tu, 0.35);
      ev(t0, 'paper');
      return t => { cr.setAttribute('height', (H + 4) * snap(seg(t, t0, t0 + 0.3))); lab.at(t, t0 + 0.15); u.set(t); };
    });
    return t => items.forEach(f => f(t));
  });

  // ——— L06 question 1: the question set large; the stretched bar small beside it, a pencil "?" on the orange ———
  scene('q1', ls('L06'), { layout: 'page', fig: 'Q1' }, g => {
    const t0 = ls('L06'), tH = w('L06', 'harder'), tW = w('L06', 'win');
    const b0 = hbar(g, cx(8), 520, 300, 30, C.ink), b1 = hbar(g, cx(8) + 300, 520, 200, 30, C.acc);
    const n = note(g, '?', cx(8) + 380, 488, tW, { size: 64, rot: -4, d: 0.35 });
    return t => { b0.set(seg(t, t0 + 0.15, t0 + 0.45)); b1.set(seg(t, tH, tH + 0.6)); n.set(t); };
  });

  // ——— L07–L09 your ticket: flips to its back (the prize ladder), back again, into the pocket; the tall "$?" bar rises ———
  scene('questions', ls('L07'), { layout: 'spread', fig: 'Fig. 4   Your ticket' }, g => {
    const X = cx(5), Y = 210, W = 440, H = 520, mid = X + W / 2;
    const card = el('g', {}, g), front = el('g', {}, card), back = el('g', {}, card);
    const k = ticket(front, X, Y, W, H, { size: 260 });
    rect(back, X, Y, W, H, C.paper, { stroke: C.ink, 'stroke-width': 3 });
    T(back, 'PRIZES', X + 28, Y + 46, 22, { w: 700, ls: '0.1em' });
    const rows = ['5 + 1', '5', '4 + 1', '4', '3 + 1', '3', '2 + 1', '1 + 1', '0 + 1'], fr_ = [1, .78, .6, .46, .4, .3, .26, .2, .16];
    rows.forEach((s, i) => { T(back, s, X + 28, Y + 104 + i * 44, 24, { w: 500 }); rect(back, X + 130, Y + 84 + i * 44, (W - 170) * fr_[i], 24, C.g1); });
    const tBack = w('L07', 'back'), tFront = w('L08', 'question'), tPocket = w('L08', 'pocket'), tDown = w('L08', 'ticket');
    const r1 = ring(back, X + 70, Y + 140, 66, 26, 51, w('L07', 'fair')), r2 = ring(back, X + 76, Y + 184, 74, 26, 52, w('L07', 'checking'));
    ev(tBack, 'paper'); ev(tFront, 'paper'); ev(tDown, 'paper');
    // the pocket (pencil), drawn on "pocket"; the card slides into it on "ticket"
    const P0 = X - 40, P1 = X + W + 40, PY = 740;
    const pk = pline(g, [[P0, PY], [P0 + 6, 900], [P0 + 2, 1090]], 55, tPocket, 0.3), pk2 = pline(g, [[P1, PY], [P1 - 4, 900], [P1 + 2, 1090]], 56, tPocket + 0.3, 0.3);
    const pk3 = pline(g, [[P0 - 10, PY - 2], [(P0 + P1) / 2, PY + 16], [P1 + 12, PY]], 57, tPocket + 0.55, 0.35);
    // the tall empty bar (L09): three sides, the top left open; "$?" in pencil
    const tR = w('L09', 'big'), tP = w('L09', 'paid'), BX = cx(9), BW = 170, BY0 = 980, BY1 = 170;
    const bar = el('path', { fill: 'none', stroke: C.ink, 'stroke-width': 4 }, g);
    const nq = note(g, '$?', BX + 30, BY1 - 20, tP, { size: 56, rot: -3, d: 0.4 });
    ev(tR, 'pencil', { d: 2.4 });
    return t => {
      k.set(t, -10);
      // flip: back on "back", front again on "question" (an eighth each way, scaled about the card's centre)
      const f1 = seg(t, tBack, tBack + 0.28), f2 = seg(t, tFront, tFront + 0.28);
      let sx = 1, showBack = false;
      if (t < tFront) { sx = Math.abs(1 - 2 * snap(f1)); showBack = f1 >= 0.5; } else { sx = Math.abs(1 - 2 * snap(f2)); showBack = f2 < 0.5; }
      back.setAttribute('display', showBack ? 'inline' : 'none'); front.setAttribute('display', showBack ? 'none' : 'inline');
      const dy = 500 * snap(seg(t, tDown, tDown + 0.42));
      card.setAttribute('transform', `translate(${mid} ${dy}) scale(${Math.max(0.001, sx)} 1) translate(${-mid} 0)`);
      r1.set(t); r2.set(t); pk.set(t); pk2.set(t); pk3.set(t);
      const p = clamp((t - tR) / 2.6), top = lerp(BY0, BY1, p);
      bar.setAttribute('d', p > 0 ? `M${BX} ${top} L${BX} ${BY0} L${BX + BW} ${BY0} L${BX + BW} ${top}` : 'M0 0');
      nq.set(t);
    };
  });

  // ——— L10 more players than the game was built for: a box sized for 21 figures; 27 more step in past its edge ———
  scene('overflow', ls('L10'), { layout: 'spread', fig: 'Fig. 5   Players in one drawing' }, g => {
    T(g, 'THE GAME, AS BUILT', 680, 238, 22, { w: 700, ls: '0.1em' });
    el('rect', { x: 680, y: 262, width: 540, height: 596, fill: 'none', stroke: C.ink, 'stroke-width': 3 }, g);
    const bases = [430, 610, 790], spots = [], inside = [];
    bases.forEach(b => { for (let k = 0; k < 7; k++) { spots.push([724 + k * 72, b]); inside.push(true); } });
    bases.forEach(b => { for (let k = 0; k < 8; k++) { spots.push([1268 + k * 72, b]); inside.push(false); } });
    const cr = crowd(g, spots, 118, 'grey');
    cr.figs.forEach((f, i) => { if (!inside[i]) cr.tone(i, 'ink'); });
    const t0 = w('L10', 'reason'), tM = w('L10', 'more');
    const times = spots.map((_, i) => i < 21 ? t0 + i * 0.139 : tM + (i - 21) * 0.069);
    times.forEach((tt, i) => { if (i < 21 ? i % 2 === 0 : i % 3 === 0) ev(tt, 'tap'); });
    return t => cr.enter(t, times, 0.25);
  });
});
