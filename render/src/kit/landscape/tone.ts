// Extra landscape tones for the shark pilot. The river palette carries the role
// colours; these are the few steps the plates need beyond it (sky, bank, silt
// surface, grass), kept here instead of becoming palette keys.
export const RIVER = {
  /** dusk sky, two hard steps, no gradient */
  skyHigh: "#2A1F26",
  skyLow: "#7A4630",
  /** the far bank: one flat ridge, one lit edge */
  farBank: "#2C1C14",
  farBankLit: "#4A2E1E",
  /** near bank: wet mud and dry mud */
  mud: "#3A2718",
  mudLit: "#5E4026",
  mudDark: "#241708",
  grass: "#4A4A2A",
  grassLit: "#6E6A3A",
  /** water surface: a thin lit band, then the body of the river */
  surface: "#6B4526",
  surfaceLit: "#A9793F",
  /** silt specks in the water and in the air */
  silt: "#C9A87E",
  siltDim: "#7A5C3C",
  /** the blood-side depth step of the gill wall */
  bloodDeep: "#5A0D18",
  /** cold front / distant pale band (chapter G) */
  coldBand: "#8FA6B4",
} as const;
