// River palette for the landscape pilot ("What happens if you put a shark in
// river water"): brown silty river on a warm dusk bank, dark blood red for the
// inside of the animal, and a slate blue that means "the sea".
//
// Same keys as `deepSea`, so a topic switch is still one `palette` field
// (COMPONENT_DESIGN_GUIDE §3 #9). Extra tones that only this pilot needs (sky
// steps, mud, gill tissue, organ colours) live in the pilot's own modules
// (`kit/landscape/tone.ts`, `kit/cast/shark/tone.ts`), never as new keys here.
//
// Role -> value, following STYLE_BIBLE §2:
//   ground #0B0705 · steps #150E09 / #241708 / #3A2712
//   river silt (the "world" the animal swims in) #241708 mid, #3A2712 shallow
//   light #FFF3D8 / #FFDFA4 / #FFC857 (the lamp is the only warm thing at night)
//   mascot: cold teal suit, the most saturated object on a brown frame (S4)
//   blood #C22A3A / #8A1526 / #4E0A14 on #1A0709
//   sea #5C7E96 / #9DB6C6 / #34506A
//   shark #6E6A5E grey-brown above, pale belly (see cast/shark/tone.ts)
import type { PaletteColors } from "./deep-sea";

export const river: PaletteColors = {
  // legacy keys used by the base composition (debug cards only)
  ink: "#0B0705",
  paper: "#0B0705",
  muted: "#A08872",
  error: "#C22A3A",
  onError: "#FFF4E2",
  // ground steps: night bank, deep water, mid water, shallow silt
  abyss: "#0B0705",
  trench: "#150E09",
  deep: "#241708",
  tide: "#3A2712",
  // the second "way of seeing" in this topic is the sea: slate blue, never warm
  bio: "#5C7E96",
  bioLight: "#9DB6C6",
  bioDark: "#34506A",
  // silt particles and the pale belly / pale tissue family
  snow: "#EADCC4",
  snowDim: "#6E5640",
  // lamp: three warm steps, the only warm light in a brown night
  beamCore: "#FFF3D8",
  beamMid: "#FFDFA4",
  sun: "#FFC857",
  sunShade: "#D89B2C",
  // mascot: cold teal wetsuit (complementary to the brown ground, S4)
  suit: "#2FBDB4",
  suitShade: "#1B8079",
  helmet: "#DCE7E4",
  helmetShade: "#ADC0BE",
  visor: "#0E2220",
  visorGlint: "#A8F0E8",
  gear: "#33484A",
  gearShade: "#1F2E30",
  // blood: the inside of the animal, and the "look here" red of the cutaway
  red: "#C22A3A",
  redShade: "#8A1526",
  redDeep: "#4E0A14",
  redGround: "#1A0709",
  // the bull shark: grey-brown above, cooler rim, pale belly
  fish: "#74756F",
  fishShade: "#52534D",
  fishRim: "#C0BFB2",
  shrimp: "#EADCC4",
  shrimpShade: "#C0AC90",
  rock: "#1C130D",
  rockShade: "#120C08",
  // paper cards (specimen plate, inset rims)
  cardPaper: "#FFF4E2",
  cardShade: "#F0DCC0",
  cardInk: "#1A1530",
};
