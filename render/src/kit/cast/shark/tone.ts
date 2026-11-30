// Anatomy tones for the shark pilot: the extra values the river palette does not
// carry (STYLE_BIBLE §2 says a topic changes palette VALUES, so anything only this
// animal needs stays in the animal's own module instead of becoming a palette key).
// All are flat opaque steps: one base + one shade per organ, no gradients.
export const ANATOMY = {
  /** countershaded belly: the pale lower flank of a live shark */
  belly: "#E4D8C2",
  bellyShade: "#CBBBA0",
  /** body wall opened in the cutaway: muscle, then the dark cavity behind it */
  flesh: "#8A5A48",
  fleshShade: "#6B4234",
  cavity: "#3C1117",
  cavityDeep: "#2A0E11",
  /** gill chamber: pale pink tissue with one dark arch */
  gillTissue: "#D2A794",
  gillTissueShade: "#A87B6C",
  gillSlit: "#5E1A22",
  /** gill-wall macro: one thin living sheet */
  sheet: "#E3C6B0",
  sheetShade: "#B9907C",
  /** the liver: large, pale, oily, one flat step */
  liver: "#BFA173",
  liverShade: "#93744A",
  liverLit: "#D2B584",
  /** kidneys: two dark red-brown strips along the spine */
  kidney: "#A56A6E",
  kidneyShade: "#7A464A",
  /** rectal gland: small pale finger at the rear of the cavity */
  gland: "#EADFC6",
  glandShade: "#C6B79A",
  /** the blood channel and the two grain shapes carried in it */
  channel: "#B22434",
  channelDeep: "#7A1424",
  cell: "#E8D6BC",
} as const;
