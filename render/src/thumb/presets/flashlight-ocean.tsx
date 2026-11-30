import { Thumbnail, type ThumbProps } from "../Thumbnail";
import type { ThumbPreset } from "./types";

// The pilot. Its caption and accent are the only per-video data; the composition
// itself (Thumbnail.tsx) is untouched, so `ThumbTall` / `ThumbWide` still render
// byte-for-byte what they rendered before the presets existed.
const FLASHLIGHT_OCEAN: Omit<ThumbProps, "layout"> = {
  badge: "WHAT IF…",
  lines: ["THE DEEP", "SAW YOU"],
  accent: "SAW YOU",
};

export const flashlightOcean: ThumbPreset = ({ layout }) => <Thumbnail {...FLASHLIGHT_OCEAN} layout={layout} />;
