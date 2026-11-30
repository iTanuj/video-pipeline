# lt-engineering — style frame notes

One example among many. Don't reuse its story, arc, shots, props or timings.

- **Topic**: how a container ship gets loaded in 24 h. The decisive frame is a wide diorama: a ship alongside the quay, two ship-to-shore cranes, and the orange box hanging just above its slot in a half-loaded bay. A blueprint inset shows the twistlock that holds it (head turned 90° across the slot = locked). An Isotype panel counts one crane-hour.
- **Frame**: `frame/index.html` (ES module) + `frame/engine.js`; `render(t)` animates 0–2 s (pins, inset, Isotype fill, subtitle). `styleframe.jpg` = t 2.0, rendered with `$LIB/core/render/still.mjs`.
- **What draws what**: board, ship, containers, cranes (`world`, `crane`), pins (`pin` from engine.js), inset (`inset` + `blueprintSheet` + `twistlock`), Isotype panel (`isotype`), map-label subtitle (`subtitle`), badge (`badge.js`).
- **Numbers are `illustrative`**: about 30 boxes per crane-hour, 4 cranes × 24 h ≈ 2,900 moves, "box 1,312 of 2,880". These are plausible orders of magnitude for a mid-size call, not sourced facts. The twistlock drawing is a simplified schematic, not a manufacturer's design.
- **Brand checks**: one accent (the box, its pin dot, the subtitle chip, the badge fulcrum); blueprint blue only inside the inset; Archivo only; badge top-right.
- **Credits**: `engine.js` copied from Lemo-Opuscar `iso-infographic` (MIT, Copyright (c) 2026 SecondFirst Pty Ltd, trading as LemoLab); blueprint conventions after Lemo-Opuscar `blueprint`. Archivo, SIL OFL 1.1 (Omnibus-Type).
