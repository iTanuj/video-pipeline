// Chameleon-mirror-box palette: graphite box, cold mirror walls, one warm light,
// and a desaturated clay keeper. Same keys as `deepSea` so a topic switch stays a
// single `palette` field on the timeline (COMPONENT_DESIGN_GUIDE §3 #9).
//
// Values come from productions/chameleon-mirror-box/04_brief.md "Palette" table:
//   ground #0F1317 · ground step 1 (mirror plane) #1A2028 · ground step 2 (glass edge, rim, wall slab) #2A3340
//   light #FFF4D6 / #FFE7A0 / #FFC857 · paper #FFF4E2 · paper shade #F0DCC0 · ink #1A1530
//   keeper coat #9A6A55 / #6F4A3A · skin #E3C3A4 / #C39E7D · ink #241E1C
//   subject ramp c0 #4F7A55 / #E5C34A / #E8A33D / #C6432F, c1 #456B4A / #C8AB41 / #CB8F35 / #AD3B29
//   subject rim (glass-facing edge) #FFE7A0
// The c2..c5 copies and the flare step are NOT listed here: they are computed by
// `kit/cast/chameleon/ramp.ts` (copyColor / flareColor), so the brief's hand-typed
// hexes cannot drift from its own formula.
import type { PaletteColors } from "./deep-sea";

export const mirrorBox: PaletteColors = {
  // legacy keys used by the base composition (debug cards only)
  ink: "#1A1530",
  paper: "#0F1317",
  muted: "#8A96A3",
  error: "#C6432F",
  onError: "#FFF4E2",
  // ground steps
  abyss: "#0F1317",
  trench: "#1A2028",
  deep: "#1A2028",
  tide: "#2A3340",
  // glass sheen and particles (no second "way of seeing" in this topic: brief says none)
  bio: "#FFE7A0",
  bioLight: "#FFF4D6",
  bioDark: "#2A3340",
  snow: "#FFF4D6",
  snowDim: "#2A3340",
  // light and "look here" (one accent, 3 uses: swatch leader, gauge needle, crossed ladder)
  beamCore: "#FFF4D6",
  beamMid: "#FFE7A0",
  sun: "#FFC857",
  sunShade: "#D9A044",
  // keeper (the mascot): desaturated clay coat, no helmet (bareheaded in every scene)
  suit: "#9A6A55",
  suitShade: "#6F4A3A",
  helmet: "#E3C3A4",
  helmetShade: "#C39E7D",
  visor: "#241E1C",
  visorGlint: "#FFE7A0",
  gear: "#6F4A3A",
  gearShade: "#241E1C",
  // red channel: the ramp's red end (no red ground in this topic; REVERSE reuses #1A2028)
  red: "#C6432F",
  redShade: "#AD3B29",
  redDeep: "#662218",
  redGround: "#1A2028",
  // subject: c0 base, c1 shade, cream rim on the glass-facing edge
  fish: "#4F7A55",
  fishShade: "#456B4A",
  fishRim: "#FFE7A0",
  shrimp: "#FFF4E2",
  shrimpShade: "#F0DCC0",
  rock: "#1A2028",
  rockShade: "#0F1317",
  // paper cards (lid title slab, gauge face)
  cardPaper: "#FFF4E2",
  cardShade: "#F0DCC0",
  cardInk: "#1A1530",
};
