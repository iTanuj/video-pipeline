import React from "react";
import { Composition, type CalculateMetadataFunction } from "remotion";
import { Gallery } from "./compositions/Gallery";
import { ChameleonKit } from "./compositions/ChameleonKit";
import { SharkStyle } from "./compositions/SharkStyle";
import { Short, type ShortProps } from "./compositions/Short";
import { defaultTimeline, type Timeline } from "./timeline";
import { resolveFrame } from "./formats";

const FPS = 30;
const WIDTH = 1080;
const HEIGHT = 1920;

/** Fall back to the default timeline when props are absent or malformed. */
const readTimeline = (props: Partial<ShortProps> & Partial<Timeline>): Timeline => {
  // Accept either {timeline: {...}} or the timeline JSON itself as the props.
  const candidate = Array.isArray(props.scenes) ? (props as Timeline) : props.timeline;
  if (!candidate || !Array.isArray(candidate.scenes) || typeof candidate.durationSeconds !== "number") {
    return defaultTimeline;
  }
  return candidate;
};

const calculateShortMetadata: CalculateMetadataFunction<any> = ({ props }) => {
  const timeline = readTimeline(props);
  const frames = Math.round(timeline.durationSeconds * 30);
  const frame = resolveFrame(timeline);

  return {
    durationInFrames: Math.max(1, frames),
    width: frame.width,
    height: frame.height,
  };
};

const ShortEntry: React.FC<Partial<ShortProps> & Partial<Timeline>> = (props) => <Short timeline={readTimeline(props)} />;

export const RemotionRoot: React.FC = () => (
  <>
    <Composition
      id="Short"
      component={ShortEntry}
      durationInFrames={Math.round(defaultTimeline.durationSeconds * FPS)}
      fps={FPS}
      width={WIDTH}
      height={HEIGHT}
      defaultProps={{ timeline: defaultTimeline }}
      calculateMetadata={calculateShortMetadata}
    />
    <Composition
      id="Gallery"
      component={Gallery}
      durationInFrames={480}
      fps={FPS}
      width={WIDTH}
      height={HEIGHT}
    />
    <Composition
      id="ChameleonKit"
      component={ChameleonKit}
      durationInFrames={60}
      fps={FPS}
      width={WIDTH}
      height={HEIGHT}
    />
    {/* Landscape pilot step 1: four style frames for the shark-in-river-water look.
        Wrapped in PaletteProvider palette="river" inside SharkStyle. */}
    <Composition id="SharkStyle" component={SharkStyle} durationInFrames={180} fps={FPS} width={1920} height={1080} />
  </>
);
