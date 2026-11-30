# lt-engineering parts

Reusable ES modules for lt-engineering films (copy next to a page; see `../demo/build.sh`). Canvas 2D, true isometric, deterministic.
`engine.js` is the canonical copy of the iso engine (from Lemo-Opuscar iso-infographic, MIT; `../frame/engine.js` stays only so the approved style frame still renders).

| File | Exports | Notes |
|---|---|---|
| `engine.js` | `Iso` (`cam {x,y,z,k}`, `P/unP`, queued `box prism cyl cone roof sphere flat line3 bill text3`, `flush()`, `boxNow` for immediate draws) · `tri(hex)` three tones · infographic: `pin(iso,x,y,z,{a,title,up,len,dir,dot})`, `inset(iso,ax,ay,cx,cy,r,a,drawIn)`, `ring`, `cutLine`, `hatch`, `iconGrid`, `haloText` · eases `ss eo eio back`, `seg lerp clamp hash` | depth = x+y+z; composites need bias; motion only, never alpha on solids |
| `palette.js` | `P` (neutral tris, `P.acc` = the tracked subject only, blueprint blues), `ACC` | one orange object per frame |
| `ground.js` | `ground(iso)` pale ground + dot lattice (moves with camera) · `boardShadow(iso, [x0,y0,x1,y1])` · `portBoard(iso)` seabed / water / quay + rails | |
| `container.js` | `BOX` (6.1×2.44×2.59), `BAY` grid, `slot(b,r,k)` → min corner, `container(iso,x,y,z,t3)`, `stack(...)`, `neutral(seed)`, `corner(...)` | |
| `ship.js` | `HULL`, `hull(iso)` (pointed bow, deck house), `deckStacks(iso, tiers(b,r))`, `defaultTiers`, `holdCutaway(iso, a, {win})` (cut line → skin slides out → hatched rims; hold boxes + cell guides; call after `flush()`) | |
| `crane.js` | `stsCrane(iso,{xc,ty,zs,cargo})` legs, portal, boom + back reach, machinery house, trolley, ropes, spreader, box | the box hangs under `zs`; lower it along z only |
| `blueprint.js` | `blueprintSheet(R)` cyanotype ground · `twistlock(g2,cx,cy,R,{d,turn,sheet,fig})` drafting progress `d` (section → shaft/head → centre line → dimension/note), quarter-turn `turn` | blue + white only, never orange; use inside `inset()` |
| `labels.js` | `subtitle(g, text, a)` map-label subtitle (orange cube chip, border then wipe) | keep the bottom ~150 px clear |

Camera: log-interpolate `k` (`exp(lerp(log k0, log k1, p))`); the projection never rotates. Example use: `../demo/index.html`.
