import type { FC } from "react";

/** The two placements YouTube needs: the Shorts card and the 16:9 upload thumbnail. */
export type ThumbLayout = "tall" | "wide";

/** One production's poster. Layout, type and brand come from the preset module, data from props. */
export type ThumbPreset = FC<{ layout: ThumbLayout }>;

export type ThumbPresetEntry = {
  /** Production folder name under `productions/`, e.g. "chameleon-mirror-box". */
  slug: string;
  /** Composition size per layout: the pilot's wide PNG is 1920x1080, newer ones 1280x720. */
  size: { tall: [number, number]; wide: [number, number] };
  /** Remotion composition ids (`npx remotion still src/thumb/index.ts <id> <out.png>`). */
  ids: { tall: string; wide: string };
  Art: ThumbPreset;
};
