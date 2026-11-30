# lt-scams — style frame notes

One example among many. Don't reuse its story, arc, shots, props or timings.

- **Topic**: how a pig-butchering scam moves your money. The decisive frame is exhibit 04, "The exit fee": the victim presses WITHDRAW on a fake trading app and the orange stamp PAY 20% FIRST lands.
- **Frame**: `frame/index.html`; `render(t)` animates 0–2 s (headline, ledger, exhibit rise; stamp slam at 1.10 s; caption at 1.35 s). `styleframe.jpg` = t 2.0, rendered with `$LIB/core/render/still.mjs`.
- **What draws what**: paper and grain (`buildPaper`, `drawFx`), halftone halo and numeral (`halftone`), cut-paper phone and hand (`cutPath`, `roundRect`, `#paperShadow`), stamp (`stampEl` + `#stampInk`), caption bar (in `build`), HUD and badge (`buildHud`, `badge.js`).
- **Numbers are `illustrative`**: case LT-014, exhibit 04/06, day 41, balance shown $48,200, withdrawable $0, +412 %, the 20 % "tax". These are plausible for the scam type, not sourced facts. A real episode replaces them with researched figures.
- **Brand checks**: one accent (stamp, keyword, badge fulcrum); Archivo only; badge top-right; no mascot, no torch, no faces.
- **Credits**: halftone, paper, grain and stamp-filter techniques after Lemo-Opuscar `halftone-dossier`; cut-edge technique after `spy-titles` (Lemo-Opuscar, MIT, Copyright (c) 2026 SecondFirst Pty Ltd, trading as LemoLab). Archivo, SIL OFL 1.1 (Omnibus-Type).
