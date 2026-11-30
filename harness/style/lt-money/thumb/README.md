# lt-money thumbnail template

Props JSON in, 1280x720 PNG + 320x180 preview out. Pure SVG, Archivo, no images, no AI art. Brand rules from `../../lever-theory/BRAND.md` §4, §7 and the punctuation rule are enforced by the page itself.

```sh
sh harness/style/lt-money/thumb/build.sh path/thumb_a.json path/thumb_b.json            # → thumb_a.png + thumb_a_320.png, ...
SHEET=path/thumb_sheet.png sh harness/style/lt-money/thumb/build.sh path/thumb_*.json   # + a review sheet (full row, 320 row at 1:1)
```
Needs node, ffmpeg and the lemo-opuscar library (`$LIB`, default `~/lemo-opuscar`). Files: `index.html` (layouts, objects, checks), `render.mjs`, `build.sh`. `logos.js` and `Archivo.ttf` are copied in from `lever-theory/` on each build.

## Checks (a failure stops the build with a message; fix the props, never the check)
- exactly **one** orange element (one `*...*` span, or an object's accent such as the ticket's odds bar). The badge's fulcrum doesn't count.
- nothing in the bottom-right 220x80 (YouTube timestamp) or the badge's clear space (top-left 176x176); nothing leaves the frame.
- no em/en dashes anywhere in the props (use `·` `,` `:` `.`).
- at most 4 headline words (fields: `number` layout: kicker+number+unit+phrase; `split`: headline; `object`: lines).
- warning: text under 28 px (unreadable at 320x180).
- build.sh: PNG < 2 MB.

## Props
Common: `layout` (`"number"` | `"split"` | `"object"`), `ground` (`"page"` grey, default | `"paper"` white | `"night"` dark). Mark the one orange word/number with asterisks: `"*292M*"`. Write text in CAPS. Numbers must match the script.

### (a) `number`: huge number + short phrase
| key | | |
|---|---|---|
| `number` | req | the giant numeral, e.g. `"*$1.5*"` |
| `unit` | opt | word on the same baseline, right of it, e.g. `"BILLION"` |
| `phrase` | opt | line under it, fitted to the width, e.g. `"ON PURPOSE."` |
| `kicker` | opt | small grey caps right of the badge |
| `size` | opt | max number size px (default 330) |

### (b) `split`: before → after
| key | | |
|---|---|---|
| `headline` | opt | one line right of the badge, ≤ 4 words |
| `before`, `after` | req | `{ "label": "small grey caps", "pre": "1 IN", "value": "175M", "strike": false }`; put the `*...*` on the after value (the change) |
| `valueSize`, `headlineSize` | opt | caps in px (240, 120) |

### (c) `object`: one object + 2-4 words
| key | | |
|---|---|---|
| `lines` | req | 1-2 lines right of the badge, same size, e.g. `["HARDER", "ON PURPOSE."]` |
| `size` | opt | max line size px (default 150) |
| `object` | req | `{ "type": "ticket", "price": "$2", "label": "ONE PLAY", "before": 175223510, "after": 292201338, "bar": true }`: the ticket card + an odds bar whose ink part is before/after of its length and whose orange part is the added stretch. Or `{ "type": "sign", "label": "JACKPOT", "amount": "*$1.5* BILLION" }`. Optional `region: {x,y,w,h}` overrides the band. |

New object: add a function to `OBJECTS` in `index.html` that draws into the region, calls `reg(name, box)` for each mark and `accents.push(...)` for any orange.

## Example
`productions/lottery-harder-on-purpose/10_package/thumbnails/thumb_{a,b,c}.json` (one per layout).
