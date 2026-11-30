import { flashlightOcean } from "./flashlight-ocean";
import { chameleonMirrorBox } from "./chameleon-mirror-box";
import { sharkInRiverWater } from "./shark-in-river-water";
import type { ThumbPresetEntry } from "./types";

export type { ThumbLayout, ThumbPreset, ThumbPresetEntry } from "./types";

/**
 * Every production's thumbnail pair, in one place. `ThumbRoot` registers each entry as
 * two compositions, so a new video is one object here plus one preset module — no edits
 * to the layout code and no risk of overwriting an older video's artwork.
 *
 *   npx remotion still src/thumb/index.ts ThumbWide-chameleon-mirror-box out.png
 */
export const thumbPresets: ThumbPresetEntry[] = [
  {
    slug: "flashlight-ocean",
    // The pilot's PNGs were rendered at 1920x1080; keep that so a re-render matches.
    size: { tall: [1080, 1920], wide: [1920, 1080] },
    ids: { tall: "ThumbTall", wide: "ThumbWide" },
    Art: flashlightOcean,
  },
  {
    slug: "chameleon-mirror-box",
    // YouTube's own size: the caption is measured at this scale, so 1280x720 is the truth.
    size: { tall: [1080, 1920], wide: [1280, 720] },
    ids: { tall: "ThumbTall-chameleon-mirror-box", wide: "ThumbWide-chameleon-mirror-box" },
    Art: chameleonMirrorBox,
  },
  {
    slug: "shark-in-river-water",
    size: { tall: [1080, 1920], wide: [1280, 720] },
    ids: { tall: "ThumbTall-shark-in-river-water", wide: "ThumbWide-shark-in-river-water" },
    Art: sharkInRiverWater,
  },
];
