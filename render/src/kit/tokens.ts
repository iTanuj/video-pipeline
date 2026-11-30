// Design tokens for the "abyss" look: flat opaque shapes on night-blue ground,
// one shade step per object, hard-ring glows (grammar borrowed from the
// flat-space-explainer style seed), warm beam yellow = "look here".
import { loadFont as loadDisplay } from "@remotion/google-fonts/LilitaOne";
import { loadFont as loadLabel } from "@remotion/google-fonts/Nunito";
import { deepSea, type PaletteColors } from "./palettes/deep-sea";

export type Insets = { top: number; bottom: number; left: number; right: number };

export const display = loadDisplay("normal", { weights: ["400"], subsets: ["latin"] });
export const label = loadLabel("normal", { weights: ["800"], subsets: ["latin"] });

export const tokens = {
  // YouTube Shorts UI overlays: keep content inside this inset.
  safe: { top: 160, bottom: 420, left: 60, right: 140 } satisfies Insets,
  // Captions (added later) live in this band; subjects stay above it.
  captionBand: { top: 1500, bottom: 1760 },
  // Colours now live in per-topic palettes (kit/palettes/); this keeps the
  // pilot palette as the default for legacy `tokens.color` reads.
  color: deepSea as PaletteColors,
  font: {
    family: `${display.fontFamily}, system-ui, sans-serif`,
    labelFamily: `${label.fontFamily}, system-ui, sans-serif`,
    weightNormal: 400,
    weightBold: 400,
    weightLabel: 800,
  },
  radius: { card: 36 },
  w: 1080,
  h: 1920,
} as const;

export type Tokens = typeof tokens;
