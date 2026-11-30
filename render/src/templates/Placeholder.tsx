import React from "react";
import { AbsoluteFill, useCurrentFrame, useVideoConfig } from "remotion";
import { tokens } from "../kit/tokens";

export type PlaceholderProps = {
  sceneId: string;
  label?: string;
};

/** Full-frame card used until real templates land. Shows the scene id and a frame counter. */
export const Placeholder: React.FC<PlaceholderProps> = ({ sceneId, label }) => {
  const frame = useCurrentFrame();
  const { fps, durationInFrames } = useVideoConfig();

  return (
    <AbsoluteFill
      style={{
        backgroundColor: tokens.color.paper,
        color: tokens.color.ink,
        fontFamily: tokens.font.family,
        paddingTop: tokens.safe.top,
        paddingBottom: tokens.safe.bottom,
        paddingLeft: tokens.safe.left,
        paddingRight: tokens.safe.right,
        justifyContent: "center",
        alignItems: "center",
        textAlign: "center",
      }}
    >
      <div style={{ fontSize: 72, fontWeight: tokens.font.weightBold }}>{label ?? sceneId}</div>
      <div style={{ fontSize: 36, fontWeight: tokens.font.weightNormal, color: tokens.color.muted, marginTop: 24 }}>
        scene {sceneId}
      </div>
      <div
        style={{
          fontSize: 32,
          fontWeight: tokens.font.weightNormal,
          color: tokens.color.muted,
          marginTop: 48,
          fontVariantNumeric: "tabular-nums",
        }}
      >
        frame {frame} / {durationInFrames} · {fps} fps
      </div>
    </AbsoluteFill>
  );
};
