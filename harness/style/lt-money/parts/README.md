# lt-money parts

Reusable ES modules for lt-money films (copy next to a page; see `../demo/build.sh`). SVG, deterministic. After Lemo-Opuscar swiss-motion, dataviz, pictogram-motion (MIT).

| File | Exports | Notes |
|---|---|---|
| `swiss.js` | `C` palette · grid `M G COL cx(i)` · `snap` (= cubic-bezier(.7,0,.2,1)), `bez()`, `steps(t,a,b,n)` (eased steps) · `el/txt/show/uid/seg/lerp/clamp/rng` · `defs(svg)` (#graphite) · `riseText(parent, s, attrs)` → `{t,set(p)}` clip-reveal from below the baseline · `rule(...)`, `captionRow(parent,x,y,w,s)` → `set(t,t0)` (24 px, min 22 px for 1080p) · pencil: `pencilRing(...)`, `pencilLine(...)` → `{set(p)}` drawn linearly; `pencilNote(parent,s,x,y,{size,rot})` → `{set(p)}` written left→right | two curves only (snap, linear); never fades; ≤ 2 pencil notes per frame; notes ≥ 28 px |
| `figure.js` | `figure(parent,x,y,H,tone,pose)`, `setTone(g,'ink'|'grey')`, `figureRow(parent,x0,base,n,gap,H)` → `{set(t,t0,step), ripple(t,t0,fromX,count,step)}` | faceless; ink = counted, grey = not; ripple ordered by distance from its cause |
| `price.js` | `price(parent, [['$','ink'],['9','acc'],…], {x,y,size})` → `{segs[i].box, tone(i,tn), move(i,dx,dy), set(t,a,b,n)}` | each segment its own `<text>` at the measured advance, so one digit can be the exception (orange, off-grid, linear) |

Example use: `../demo/index.html`.
