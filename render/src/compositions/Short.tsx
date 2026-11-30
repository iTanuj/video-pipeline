import React from "react";
import { AbsoluteFill, Audio, Sequence, staticFile } from "remotion";
import { Captions } from "../kit/Captions";
import { PaletteProvider } from "../kit/PaletteContext";
import { tokens } from "../kit/tokens";
import { templates } from "../templates";
import type { Timeline } from "../timeline";
import { isLandscape } from "../formats";

export type ShortProps = { timeline: Timeline };

const resolveAudioSrc = (src: string): string => {
  if (/^https?:\/\//.test(src) || src.startsWith("file://") || src.startsWith("/")) {
    return src;
  }
  return staticFile(src);
};

const ErrorCard: React.FC<{ template: string }> = ({ template }) => (
  <AbsoluteFill
    style={{
      backgroundColor: tokens.color.error,
      color: tokens.color.onError,
      fontFamily: tokens.font.family,
      justifyContent: "center",
      alignItems: "center",
      padding: 80,
      textAlign: "center",
    }}
  >
    <div style={{ fontSize: 64, fontWeight: tokens.font.weightBold }}>Unknown template</div>
    <div style={{ fontSize: 44, marginTop: 24, wordBreak: "break-all" }}>&quot;{template}&quot;</div>
  </AbsoluteFill>
);

/**
 * Sidechain-style ducking envelope for the bed and the music: a fast 0.08 s attack when narration starts and a slow 0.6 s release
 * after it ends, so short pauses between lines stay ducked and the music only opens in real gaps.
 */
const duckVolume = (bed: NonNullable<Timeline["bed"]>, fps: number) => (frame: number): number => {
  const t = frame / fps;
  let ducked = 0;
  for (const [s, e] of bed.duck) {
    const k = t < s - 0.08 || t > e + 0.6 ? 0 : t < s ? (t - (s - 0.08)) / 0.08 : t <= e ? 1 : 1 - (t - e) / 0.6;
    ducked = Math.max(ducked, k);
  }
  return bed.volume + (bed.open - bed.volume) * (1 - ducked);
};

/**
 * Landscape: end frame minus start frame, because rounding the length on its own
 * left 1-frame black gaps. Shorts keep the old rounding so approved looks hold.
 */
const sceneFrames = (scene: { start: number; end: number }, fps: number, landscape: boolean) =>
  Math.max(
    1,
    landscape
      ? Math.round(scene.end * fps) - Math.round(scene.start * fps)
      : Math.round((scene.end - scene.start) * fps),
  );

export const Short: React.FC<ShortProps> = ({ timeline }) => {
  const fps = timeline.fps;

  return (
    <PaletteProvider palette={timeline.palette}>
      <AbsoluteFill style={{ backgroundColor: tokens.color.paper }}>
        {timeline.scenes.map((scene) => {
          const Template = templates[scene.template];
          return (
            <Sequence
              key={scene.id}
              from={Math.round(scene.start * fps)}
              durationInFrames={sceneFrames(scene, fps, isLandscape(timeline.width, timeline.height))}
              name={`${scene.id} (${scene.template})`}
            >
              {Template ? <Template sceneId={scene.id} {...scene.props} /> : <ErrorCard template={scene.template} />}
            </Sequence>
          );
        })}
        {(timeline.captions || (timeline.callouts && timeline.callouts.length)) ? (
          <Captions
            lines={timeline.captions ?? []}
            scenes={timeline.scenes}
            captionStyle={timeline.captionStyle}
            callouts={timeline.callouts}
          />
        ) : null}
        {timeline.audio ? <Audio src={resolveAudioSrc(timeline.audio.src)} /> : null}
        {timeline.bed ? <Audio src={resolveAudioSrc(timeline.bed.src)} loop volume={duckVolume(timeline.bed, fps)} /> : null}
        {timeline.music ? <Audio src={resolveAudioSrc(timeline.music.src)} volume={duckVolume(timeline.music, fps)} /> : null}
        {(timeline.sfx ?? []).map((fx, i) => (
          <Sequence key={`${fx.src}-${i}`} from={Math.round(fx.at * fps)} layout="none">
            <Audio src={resolveAudioSrc(fx.src)} volume={fx.volume ?? 1} />
          </Sequence>
        ))}
      </AbsoluteFill>
    </PaletteProvider>
  );
};
