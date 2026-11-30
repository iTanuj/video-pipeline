import type { CastTopicPresets } from "./types";
import { presets as deepSeaPresets } from "./deep-sea/presets";

/**
 * Cast registries per topic: `cast[topic][presetId]` draws one animal-view shot.
 * A topic adds its own file under cast/<topic>/presets.ts and registers it here.
 */
export const cast: Record<string, CastTopicPresets> = {
  "deep-sea": deepSeaPresets,
};

export type CastPresetId = string;
