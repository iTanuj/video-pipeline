# wi-softtoy · changes from the technique base (Exploded Teardown)

Made from a blank page (MY-STYLES "Start from a blank page"). Technique base: `teardown`. Borrows: none.

**Why teardown.** Of the four three.js candidates it is the only one already built around the light this look needs: real-time physical materials, a warm studio key plus a cool rim, soft contact shadow from GTAO, a physical depth of field focused on one part, a restrained bloom, all rendered at 2× (`core/three/post.js`). It also owns the "leader that lands on the part" move, which is exactly the lane's precise callout. The others fight the ask: `memphis-diorama` forbids smooth shading and blur (flat fills, hard shadows, no DOF), `lowpoly-island` is flat-shaded facets with an orthographic camera ("not a smooth-shaded 3D cartoon"), `paper-popup` is flat cut-paper cards ("nothing modelled round").

| Section | Base | Now | Why |
|---|---|---|---|
| §1 Essence | a real product from its CAD files, taken apart in one orbit | an original soft-toy "you" character living the premise in a small set; nothing sourced from files | the lane needs a recurring viewer stand-in and a body change, not a product |
| §2 Materials | exact PBR from CAD (metal, FR-4, ABS), studio HDRI, dark seamless | `toyMat`: physical + sheen .3-.6, clearcoat ≤ .1, fresnel cool rim, world-space caustics; capsules / spheres / rounded boxes; VSM soft shadows + blob decal; underwater kit (fog, gradient dome, shafts, particles, bubbles). Post chain kept as is | "soft, squashy, toy" is a material and silhouette change; the base's light and post already give key, rim, contact shadow, DOF and bloom |
| §3 Colour | dark neutral ground, product colours, one orange accent `#ff6b3d` | saturated-soft set palette (warm and cool families), channel red `#E0342A` as the one accent, only on the callout or the cover's subject words | channel consistency (FINDINGS: one look, the channel's red across every style) and a bright, friendly lane |
| §4 Type | Noto Sans SC / Inter names + JetBrains Mono specs in a side label column; bottom subtitle strip | Fredoka only (500/600/700); callout = red-dot anchor, curved white leader, cream pill with red tab; captions centred in the band y 1380-1700; cover title names the subject in big red sticker type; dash guard in code | rounded type matches the toy forms; FINDINGS: the subject must be named on the cover; the caption band is fixed by the lane |
| §5-7 Motion, camera, sound | mechanical separation (ease-in-out cubed, no rubber), orbit-and-dive camera through layers, dry mallets and plastic clacks | squash and settle (≤ 12 % stretch), floating idle, pose-to-pose acting, callouts that draw in; camera pushes to the part, orbits "you", racks focus; bouncy ukulele / pizzicato with toy foley and bubble blips | a character comedy about your body needs performance, not disassembly |

Forced by the frame (not counted): 1080×1920 vertical; the caption band y 1380-1700 holds only soft set; callouts sit above or beside the part inside a 56 px margin; the top 140 px stays quiet for platform UI; 30 fps.

Kept from the base unchanged: the post chain (MSAA, GTAO, physical DOF, bloom, grade), focus on the part being explained, warm key + cool rim, "the leader that lands on the part".

## What a real-time renderer can't reach (honest note)

The frames read as a clean, soft real-time toy render (think a polished mobile-game cinematic), not as feature-film offline rendering:
- no true subsurface scattering: skin is matte vinyl with sheen, so ears and cheeks don't glow with light passing through;
- no path-traced bounce light or area-light penumbrae: softness comes from VSM blur, GTAO, a hemisphere fill and a blob decal, so contact shadows are present but faint;
- hair is one smooth sculpted cap (no strands or fuzz); fabric has no weave;
- caustics are a procedural Voronoi web added to up-facing surfaces, not light refracted through a real water surface; light shafts are additive cards;
- bubbles are fresnel-rimmed transparent spheres without real refraction.
