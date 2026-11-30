/** Frame formats: the one place portrait and landscape sizes live for the renderer. */
import type { Timeline } from "./timeline";

export type FrameSize = { width: number; height: number };

export const PORTRAIT: FrameSize = { width: 1080, height: 1920 };
export const LANDSCAPE: FrameSize = { width: 1920, height: 1080 };
export const FRAME_SIZES: readonly FrameSize[] = [PORTRAIT, LANDSCAPE];

const isFrameSize = (width: number, height: number): boolean =>
  FRAME_SIZES.some((size) => size.width === width && size.height === height);

/** The timeline's frame size when it is one of the two valid pairs, else portrait. */
export const resolveFrame = (timeline: Timeline): FrameSize =>
  isFrameSize(timeline.width, timeline.height)
    ? { width: timeline.width, height: timeline.height }
    : PORTRAIT;

/** Landscape is simply wider than it is tall; the composition provides the config. */
export const isLandscape = (width: number, height: number): boolean => width > height;
