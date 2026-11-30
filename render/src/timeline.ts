export type TimelineScene = {
  id: string;
  template: string;
  start: number;
  end: number;
  props: Record<string, unknown>;
  /** Where captions sit for this scene: "low" (default band), "high" (top band), "none", or an explicit top y in px. */
  caption?: "low" | "high" | "none" | number;
  /** QA hints: the subject's bounding box [x, y, w, h] in frame pixels of this timeline's size. */
  qa?: { subject_rect?: [number, number, number, number] };
};

export type TimelineCaptionWord = { w: string; s: number; e: number; /** Keep this word in the accent colour for the whole line. */ emph?: boolean };

export type TimelineCaption = {
  text: string;
  start: number;
  end: number;
  words?: TimelineCaptionWord[];
};

/** Landscape caption look: documentary, soft karaoke, card, or none (callouts only). Unset keeps the existing captions. */
export type CaptionStyle = "doc" | "karaoke" | "card" | "none";

/** A "lower third" label pinned to a point of the frame (centre in px of the timeline's frame size). */
export type TimelineCallout = {
  start: number;
  end: number;
  text: string;
  x: number;
  y: number;
  /** "slide": glides in toward the frame centre from its own side; "type": letters reveal one by one. Default "slide". */
  anim?: "slide" | "type";
};

export type Timeline = {
  version: 1;
  fps: 30;
  /** Frame size: portrait 1080x1920 or landscape 1920x1080 (schema enforces the pairing). */
  width: 1080 | 1920;
  height: 1080 | 1920;
  durationSeconds: number;
  /** Path relative to public/, or an absolute file URL. */
  audio?: { src: string };
  /** One-shot sound effects at absolute programme seconds. */
  sfx?: { src: string; at: number; volume?: number }[];
  /** Looping ambient bed, ducked under narration windows. */
  bed?: { src: string; volume: number; open: number; duck: [number, number][] };
  /** Music stem, ducked under narration (sidechain-style: fast attack, slow release) and open in the gaps. */
  music?: { src: string; volume: number; open: number; duck: [number, number][] };
  scenes: TimelineScene[];
  captions?: TimelineCaption[];
  /** Landscape caption look; unset renders the existing captions (portrait always does). */
  captionStyle?: CaptionStyle;
  /** Pill labels drawn instead of captions when captionStyle is "none". */
  callouts?: TimelineCallout[];
  /** Which topic palette to render with (kit/palettes/); defaults to "deep-sea". */
  palette?: string;
};

export const defaultTimeline: Timeline = {
  version: 1,
  fps: 30,
  width: 1080,
  height: 1920,
  durationSeconds: 5,
  scenes: [
    { id: "intro", template: "placeholder", start: 0, end: 2.5, props: { label: "Intro" } },
    { id: "outro", template: "placeholder", start: 2.5, end: 5, props: { label: "Outro" } },
  ],
};
