// The pilot palette: night-blue abyss, warm beam yellow as the "look here" accent.
// One palette per topic; every entry keeps the same keys so a topic switch is a
// single `palette` field on the timeline.
export const deepSea = {
  // legacy keys used by the base composition
  ink: "#060914",
  paper: "#060914",
  muted: "#7F93C7",
  error: "#c62828",
  onError: "#ffffff",
  // ground steps
  abyss: "#060914",
  trench: "#0B1230",
  deep: "#12204F",
  tide: "#1E3A7A",
  // bioluminescence and animal vision (blue)
  bio: "#4FB3FF",
  bioLight: "#A6E0FF",
  bioDark: "#2B6CC4",
  snow: "#DCE8FF",
  snowDim: "#41528A",
  // beam and "look here"
  beamCore: "#FFF4D6",
  beamMid: "#FFE29A",
  sun: "#FFC857",
  sunShade: "#E8A52E",
  // diver
  suit: "#FF7A3D",
  suitShade: "#D85A22",
  helmet: "#CFE3EC",
  helmetShade: "#9DB8C6",
  visor: "#0C2233",
  visorGlint: "#7FE3F5",
  gear: "#3A4A6B",
  gearShade: "#27344F",
  // red channel (loosejaw)
  red: "#FF3D52",
  redShade: "#B8202F",
  redDeep: "#4A0C18",
  redGround: "#14060B",
  // animals
  fish: "#2A4390",
  fishShade: "#1B2B66",
  fishRim: "#5B86E6",
  shrimp: "#EAD9D0",
  shrimpShade: "#C7AFA6",
  rock: "#101A3C",
  rockShade: "#0A1230",
  // review card
  cardPaper: "#FFF4E2",
  cardShade: "#F0DCC0",
  cardInk: "#1A1530",
} as const;

/**
 * The palette shape: every topic palette has exactly these keys (values are hexes,
 * so the type is widened to `string` — a second topic is a different file, not a
 * different shape).
 */
export type PaletteColors = { readonly [K in keyof typeof deepSea]: string };
