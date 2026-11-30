// The bull shark, as point lists. Facing RIGHT: nose at x=+460, caudal tip near
// x=-468, water line y=0. One list per shape, fed through `smooth()` so every
// edge is a cubic curve; nothing here is a stacked polygon.
//
// Silhouette keys (a bull shark must read from the outline alone):
//   stocky body deepest under the first dorsal · short blunt rounded snout ·
//   closed mouth set back under the snout · broad triangular first dorsal whose
//   origin is a third of the way back · small second dorsal · long pointed
//   pectoral · heterocercal tail with a long upper lobe, a real lower lobe and a
//   subterminal notch · five short gill slits ahead of the pectoral · small eye.
//
// The caudal lobes, the peduncle and the body are ONE outline (`BODY_PTS`), so
// the tail can never read as a fin pasted onto a neck. Fins that stay separate
// (dorsals, pectoral, pelvic, anal) sink their roots inside the body.
import type { Pt } from "./path";

/** Body + peduncle + both caudal lobes: one closed outline, nose -> tail -> nose. */
export const BODY_PTS = [
  // snout: a blunt, broadly rounded tip, then the back rising to the dorsal
  [460, -34],
  [452, -42],
  [438, -48],
  [420, -54],
  [398, -59],
  [374, -65],
  [348, -72],
  [318, -80],
  [286, -88],
  [250, -97],
  [212, -107],
  [172, -116],
  [132, -121],
  [92, -120],
  [52, -115],
  [12, -108],
  [-28, -100],
  [-68, -91],
  [-108, -82],
  [-148, -73],
  [-188, -64],
  [-228, -55],
  [-264, -47],
  [-292, -42],
  // caudal: upper lobe leading edge, tip, trailing edge down to the notch
  [-316, -52],
  [-348, -76],
  [-380, -100],
  [-412, -126],
  [-442, -156],
  [-468, -186],
  [-460, -150],
  [-446, -118],
  [-428, -92],
  [-408, -72],
  [-390, -58],
  [-378, -52],
  // caudal: lower lobe, then its trailing edge flowing into the belly
  [-392, -26],
  [-406, 0],
  [-422, 28],
  [-442, 58],
  [-414, 54],
  [-386, 46],
  [-358, 36],
  [-330, 26],
  [-300, 16],
  // belly back to the chin
  [-264, 20],
  [-228, 28],
  [-190, 38],
  [-150, 48],
  [-110, 58],
  [-70, 68],
  [-30, 78],
  [10, 88],
  [50, 96],
  [90, 101],
  [130, 102],
  [170, 100],
  [210, 95],
  [248, 86],
  [284, 76],
  [318, 65],
  [348, 54],
  [372, 44],
  [392, 34],
  [414, 24],
  [434, 15],
  [448, 6],
  [456, -3],
] as const satisfies readonly Pt[];

/** Only the upper profile, for the lit rim line. */
export const BACK_PTS = BODY_PTS.slice(0, 24) as readonly Pt[];

/**
 * The countershading boundary: one hard line that follows the belly, about a
 * third of the local depth up from the bottom edge and closing at the peduncle.
 * The cream shape is clipped to the body, so it can never leak past the outline.
 */
export const BELLY_PTS = [
  [430, 12],
  [410, 18],
  [386, 25],
  [360, 29],
  [340, 29],
  [304, 31],
  [264, 32],
  [220, 33],
  [176, 34],
  [132, 34],
  [88, 32],
  [44, 29],
  [0, 25],
  [-44, 21],
  [-88, 15],
  [-132, 9],
  [-176, 3],
  [-220, -1],
  [-256, 3],
  [-282, 9],
  [-300, 15],
  [-312, 20],
] as const satisfies readonly Pt[];

/**
 * First dorsal: origin a third of the way back, broad triangular blade with a
 * smooth concave trailing edge and a pointed free rear tip. The base sits inside
 * the body, so the blade grows out of the back with no seam.
 */
export const DORSAL1_PTS = [
  [178, -88],
  [172, -140],
  [164, -178],
  [154, -204],
  [144, -216],
  [134, -206],
  [122, -186],
  [108, -164],
  [92, -144],
  [76, -128],
  [62, -122],
  [56, -118],
  [66, -90],
  [100, -94],
  [136, -96],
  [162, -92],
] as const satisfies readonly Pt[];

/** Second dorsal: small triangle, high on the peduncle. */
export const DORSAL2_PTS = [
  [-192, -50],
  [-202, -86],
  [-210, -104],
  [-216, -110],
  [-222, -102],
  [-232, -78],
  [-238, -50],
  [-216, -52],
  [-204, -52],
] as const satisfies readonly Pt[];

/** Pectoral: long, pointed, wide-rooted, inserted low just behind the last gill.
 *  Drawn in front of the belly, so it overlaps the cream instead of hiding. */
export const PECTORAL_PTS = [
  [236, 8],
  [234, 56],
  [224, 106],
  [206, 148],
  [182, 174],
  [150, 188],
  [162, 160],
  [170, 126],
  [176, 94],
  [178, 62],
  [176, 30],
] as const satisfies readonly Pt[];

/** Pelvic: small, mid-belly. */
export const PELVIC_PTS = [
  [-42, 62],
  [-54, 98],
  [-64, 118],
  [-72, 128],
  [-80, 118],
  [-88, 84],
  [-88, 60],
] as const satisfies readonly Pt[];

/** Anal: small, opposite the second dorsal. */
export const ANAL_PTS = [
  [-228, 18],
  [-238, 48],
  [-246, 64],
  [-252, 72],
  [-258, 64],
  [-266, 40],
  [-270, 18],
  [-248, 22],
] as const satisfies readonly Pt[];

/** Five gill slits, front (nearest the head) first, all ahead of the pectoral. */
export const GILL_XS = [300, 286, 272, 258, 244] as const;

/** One gill slit: short, curved, slanting aft as it drops. */
export const gillPath = (x: number): string => `M ${x} -44 C ${x + 2} -26 ${x - 2} -8 ${x - 12} 2`;

/** The small eye sits between the snout tip and the mouth corner. */
export const EYE = { x: 374, y: -44, r: 9 } as const;

/** Mouth: one short hard line under the blunt snout, closed, no upturned smile. */
export const MOUTH = "M 436 8 C 424 15 410 20 396 21";

/** Drawn bounds of the rig at scale 1 (callers place it by its middle). */
export const SHARK_BOUNDS = { left: -476, right: 470, top: -220, bottom: 196 } as const;
export const SHARK_CX = (SHARK_BOUNDS.left + SHARK_BOUNDS.right) / 2;
export const SHARK_W = SHARK_BOUNDS.right - SHARK_BOUNDS.left;
export const SHARK_H = SHARK_BOUNDS.bottom - SHARK_BOUNDS.top;

/** x for a rig centred on `cx`. */
export const sharkX = (cx: number, scale = 1): number => cx - SHARK_CX * scale;
