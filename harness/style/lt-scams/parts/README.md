# lt-scams parts

Reusable ES modules for lt-scams films (copy `parts/` next to a page, or let a `build.sh` do it; see `../demo/build.sh`). Pure SVG/canvas, deterministic. Techniques after Lemo-Opuscar halftone-dossier + spy-titles (MIT).

| File | Exports | Notes |
|---|---|---|
| `dossier.js` | `C` palette, `el/txt/tf/show`, eases `eOut eIn eio back(s=1.4)`, `seg lerp clamp rng` · `defs(svg)` (#stampInk, #paperShadow) · `halftone(parent,{x0,y0,w,h,step,angle,f,maxK})` / `halftoneD(o)` (path string, for per-frame halo breathing) · fields `radial(cx,cy,R)`, `edge()` · `cutPath(pts,{amp,seed})`, `roundRect(x,y,w,h,r)` · `buildPaper(canvas)`, `drawGrain(canvas, frame)` · `dotWipe(parent,{cell,color})` → `u => …` (full cover at u = 0.5: swap scenes there) · `captionBar(parent, [[text, isKeyword]…])` → `{g,w}` + `captionIn(cap,t,t0,x,y)` · `clipRise(parent,{x,y,w,h})` → `{g,set(dy)}` | step ≥ 14 px; cut once, never per frame; `show()` uses `display` so hidden scenes can't leak children |
| `stamp.js` | `stamp(parent, 'PAY 20% FIRST', {size})` → `<g>` · `slam(g, t, t0, {x,y,rot})` → `{dx,dy}` shake for the camera | 2.6×→1× in 0.09 s landing on t0, damped bounce, ≤10 px shake; one stamp per exhibit |
| `exhibit.js` | `exhibitNumeral(parent,'05',{x,y,size})` · `exhibitCard(parent,{w,h,tag,seed,draw(face,w,h)})` · `slip(parent,{amount,label})` (object of the chase, orange backing) · `boardPin(parent,{title,sub})` | unique clip ids; card content in card coordinates centred on (0,0) |
| `ledger.js` | `ledger(parent, [[label,value]…], {x,y,w,rowH})` → `{g,rows}` · `settle(L, t, t0, step)` | rows drop in one by one (no fade) |

Orange budget: at most two orange things per frame (subject + the word naming it) plus the badge. Example use: `../demo/index.html`.
