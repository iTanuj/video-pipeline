// Lever Theory brand helpers (canonical copy; style frames carry a copy next to their index.html).
// Needs window.LT_LOGOS (logos.js). Pure DOM/SVG, deterministic, no network.
(function () {
  const BRAND = {
    accent: '#FF5A1F',            // Lever Orange
    ink: '#121417', graphite: '#5E636B', stone: '#A9A59C', fog: '#DAD6CE',
    paper: '#F3F0EA', white: '#FFFFFF', night: '#0D1015',
    font: "'Archivo', sans-serif",
  };
  const NS = 'http://www.w3.org/2000/svg';
  // An <svg> of logo k ('a' | 'b' | 'c') with given ink/accent, sized by height or width (px).
  function logoSVG(k, { ink = BRAND.ink, acc = BRAND.accent, h = null, w = null } = {}) {
    const L = window.LT_LOGOS[k], [x, y, W, H] = L.vb;
    const s = document.createElementNS(NS, 'svg');
    s.setAttribute('viewBox', `${x} ${y} ${W} ${H}`);
    if (h != null) { s.setAttribute('height', h); s.setAttribute('width', h * W / H); }
    else if (w != null) { s.setAttribute('width', w); s.setAttribute('height', w * H / W); }
    for (const p of L.parts) {
      const e = document.createElementNS(NS, 'path');
      e.setAttribute('d', p.d); e.setAttribute('fill', p.role === 'ink' ? ink : acc); s.appendChild(e);
    }
    return s;
  }
  // The badge: a rounded tile in the colour that contrasts with the ground, the mark inside.
  //   tile 'ink' (default, on light grounds): ink tile, paper bar, accent fulcrum
  //   tile 'paper' (on dark grounds): paper tile, ink bar, accent fulcrum
  // k = 'a' (square tile) | 'b' (square tile) | 'c' (wide tile, wordmark)
  function badge(k = 'a', { size = 64, tile = 'ink' } = {}) {
    const bg = tile === 'ink' ? BRAND.ink : BRAND.paper, fg = tile === 'ink' ? BRAND.paper : BRAND.ink;
    const d = document.createElement('div');
    const wide = k === 'c';
    const W = wide ? size * 4.6 : size, H = size;
    Object.assign(d.style, { width: W + 'px', height: H + 'px', background: bg, borderRadius: (size * 0.16) + 'px',
      display: 'flex', alignItems: 'center', justifyContent: 'center', boxSizing: 'border-box' });
    const inner = wide ? logoSVG('c', { ink: fg, w: W * 0.86 }) : logoSVG(k, { ink: fg, w: size * (k === 'a' ? 0.78 : 0.64) });
    d.appendChild(inner);
    return d;
  }
  // Place the in-video badge: top-right, 48 px margins, 64 px tile (BRAND.md "Badge").
  function placeVideoBadge(parent, { k = 'a', tile = 'ink', size = 64, margin = 48, frameW = 1920 } = {}) {
    const b = badge(k, { size, tile });
    Object.assign(b.style, { position: 'absolute', top: margin + 'px', left: (frameW - margin - size) + 'px' });
    parent.appendChild(b); return b;
  }
  window.LT = { BRAND, logoSVG, badge, placeVideoBadge };
})();
