import { deepSea, type PaletteColors } from "./deep-sea";
import { mirrorBox } from "./mirror-box";
import { river } from "./river";

export type { PaletteColors };

export type Palette = { colors: PaletteColors };

const palettes: Record<string, Palette> = {
  "deep-sea": { colors: deepSea },
  "mirror-box": { colors: mirrorBox },
  river: { colors: river },
};

export const paletteNames = Object.keys(palettes);

/** Unknown or missing palette names fall back to the pilot palette. */
export const resolvePalette = (name?: string | null): Palette => palettes[name ?? ""] ?? palettes["deep-sea"]!;

// Legacy singleton: the deep-sea palette, for callers outside a palette-aware
// composition (thumbnail, gallery chrome). New code inside a topic should read
// `useTokens()` instead.
export const tokens = resolvePalette("deep-sea").colors;
