# lt-money — style frame notes

One example among many. Don't reuse its story, arc, shots, props or timings.

- **Topic**: why $9.99 works on your brain (the left-digit effect). The decisive frame is a spread. The left page states the rule. The right page sets "$9.99" giant, with the 9 in orange (the lever) and ".99" in skip-grey. Pencil notes pin "read first" and "weighed last, and least", and a row of faceless shoppers shows which price feels cheaper.
- **Frame**: `frame/index.html`; `render(t)` animates 0–1.6 s (price climbs in, statement, pencil, figures). `styleframe.jpg` = t 2.0, rendered with `$LIB/core/render/still.mjs`.
- **What draws what**: grid and spread (`build`, `cx(i)`), giant price (one `<text>` with three tspans), pencil (`pencilRing`, `pencilLine`, `#graphite`), figures (`figure`), badge (`badge.js`).
- **Numbers are `illustrative`**: "8 of 12" vs "4 of 12" shoppers, and "a one-cent gap, read as a one-dollar gap". These show the effect's direction, not a cited study. A real episode uses researched figures and names the source on screen.
- **Brand checks**: one accent (the 9, plus the badge fulcrum); Archivo only; badge top-right; figures faceless.
- **Credits**: grid, ease and clip-reveal after Lemo-Opuscar `swiss-motion`; pinned un-closed pencil rings after `dataviz`; figure model after `pictogram-motion` (Lemo-Opuscar, MIT, Copyright (c) 2026 SecondFirst Pty Ltd, trading as LemoLab). Archivo, SIL OFL 1.1 (Omnibus-Type).
