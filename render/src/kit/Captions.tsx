import React from "react";
import { useCurrentFrame, useVideoConfig } from "remotion";
import { tokens } from "./tokens";
import { easePop, prog } from "./util";
import { Callouts, StyledCaption } from "./CaptionStyles";
import { isLandscape } from "../formats";
import type { CaptionStyle, TimelineCallout, TimelineCaption, TimelineScene } from "../timeline";

/**
 * Caption placement rule: captions go where the subject isn't.
 * Each timeline scene picks a zone: "low" (default, above the Shorts UI), "high" (top band, below the safe top),
 * "none" (the scene already carries the words, e.g. the review card), or an explicit top y. All zones stay inside tokens.safe.
 * An unset zone inherits the previous scene's zone, so captions never flip-flop top<->bottom across a cut.
 * Landscape keeps its captions inside WideStage's caption band (910-1080) on one line.
 */
const ZONES = { low: 1370, high: tokens.safe.top + 30 } as const;
const LANDSCAPE_ZONES = { low: 920, high: 60 } as const;

const zoneOf = (
  zone: Exclude<NonNullable<TimelineScene["caption"]>, "none">,
  landscape: boolean,
): number => (typeof zone === "number" ? zone : (landscape ? LANDSCAPE_ZONES : ZONES)[zone]);

/** Frame bounds of a scene's <Sequence>, with the exact rounding Short.tsx uses to mount it. */
const sceneFrames = (scene: TimelineScene, fps: number): [number, number] => [
  Math.round(scene.start * fps),
  Math.round(scene.start * fps) + Math.max(1, Math.round((scene.end - scene.start) * fps)),
];

/** The scene whose Sequence covers `frame`, with its zone resolved (unset zones inherit the previous scene's). */
const sceneAt = (
  scenes: TimelineScene[],
  frame: number,
  fps: number,
): { scene: TimelineScene; zone: TimelineScene["caption"] } | undefined => {
  let zone: TimelineScene["caption"];
  for (const scene of scenes) {
    if (scene.caption !== undefined) zone = scene.caption;
    const [a, b] = sceneFrames(scene, fps);
    if (frame >= a && frame < b) return { scene, zone };
  }
  return undefined;
};

/**
 * Chunked word-by-word captions in the caption band (above the Shorts UI).
 * The currently-spoken word is lit in the accent colour; a word stays lit for the whole line when the
 * timeline marks it `emph`. Everything else is cream with a dark outline.
 * A line only shows inside the frame range of the scene that contains its start: at most a 2-frame
 * lead-in, and never a tail across a cut, so a new line can't pop up on the outgoing shot.
 * Landscape timelines may pick a different look with `captionStyle` (kit/CaptionStyles.tsx); unset, or
 * portrait, draws exactly the captions above. "none" draws the timeline's callouts and no words.
 */
export const Captions: React.FC<{
  lines: TimelineCaption[];
  scenes?: TimelineScene[];
  captionStyle?: CaptionStyle;
  callouts?: TimelineCallout[];
}> = ({ lines, scenes = [], captionStyle, callouts }) => {
  const frame = useCurrentFrame();
  const { fps, width, height } = useVideoConfig();
  const landscape = isLandscape(width, height);
  const style = landscape ? captionStyle : undefined;
  if (style === "none") return <Callouts callouts={callouts} />;
  const t = frame / fps;
  const here = sceneAt(scenes, frame, fps);
  if (!here || here.zone === "none") return null;
  const top = zoneOf(here.zone ?? "low", landscape);
  let line: TimelineCaption | undefined;
  let from = 0;
  let to = 0;
  for (const l of lines) {
    const home = sceneAt(scenes, Math.round(l.start * fps), fps);
    if (!home) continue;
    const [a, b] = sceneFrames(home.scene, fps);
    const visibleFrom = Math.max(a, Math.round(l.start * fps) - 2);
    const visibleTo = Math.min(b, Math.round((l.end + 0.18) * fps));
    if (frame >= visibleFrom && frame < visibleTo) {
      line = l;
      from = visibleFrom;
      to = visibleTo;
      break;
    }
  }
  if (!line) return null;
  if (style) return <StyledCaption style={style} line={line} from={from} to={to} top={top} />;
  const inK = prog(frame, from, from + 6, easePop);
  const words = line.words ?? [{ w: line.text, s: line.start, e: line.end }];
  const size = landscape ? 60 : 82;
  const stroke = 10 * (size / 82);
  return (
    <div
      style={{
        position: "absolute",
        left: landscape ? 240 : tokens.safe.left,
        right: landscape ? 240 : tokens.safe.right - 60,
        top,
        height: landscape ? 120 : 190,
        display: "flex",
        justifyContent: "center",
        alignItems: "center",
        flexWrap: landscape ? "nowrap" : "wrap",
        gap: `0 ${size * 0.28}px`,
        textAlign: "center",
        fontFamily: tokens.font.family,
        fontSize: size,
        lineHeight: 1.05,
        scale: String(0.9 + 0.1 * inK),
        opacity: Math.min(1, inK * 1.4),
      }}
    >
      {words.map((w, i) => {
        const now = t >= w.s - 0.02 && t <= w.e + 0.02;
        const emph = w.emph === true;
        // One yellow at a time: only the spoken word. Emphasis is shape, not hue: larger, pure white, with a sun underline.
        const color = now ? tokens.color.sun : emph ? "#FFFFFF" : tokens.color.cardPaper;
        return (
          <span
            key={i}
            style={{
              color,
              fontSize: emph ? size * 1.12 : size,
              WebkitTextStroke: `${stroke}px ${tokens.color.abyss}`,
              paintOrder: "stroke fill",
              display: "inline-block",
              translate: `0 ${now ? -6 : 0}px`,
              borderBottom: emph ? `9px solid ${tokens.color.sun}` : "none",
              lineHeight: 0.95,
            }}
          >
            {w.w}
          </span>
        );
      })}
    </div>
  );
};
