import React from "react";
import { useCurrentFrame, useVideoConfig } from "remotion";
import { Camera, mixFraming, type Framing } from "../../kit/landscape/Camera";
import { ChargeShark, ClosedShark, OpenShark, RiverColumn } from "../../kit/landscape/Scale";
import { RIVER } from "../../kit/landscape/tone";
import { WideStage } from "../../kit/landscape/WideStage";
import { easeInOut, easeOut, prog } from "../../kit/util";

export type WideSinkScaleProps = {
  sceneId?: string;
  /** Which of the six framings over the one river column. */
  setup?: "scale_hang" | "float" | "float_scale" | "float_back" | "float_light" | "swim_charge";
  /** What the river still charges: its water, or nothing once the shark leaves. */
  load?: "river" | "gone";
  /** What the liver is doing. */
  float?: "river" | "lift" | "big" | "pale";
  /** How hard the tail beats. */
  tail?: "slow" | "fast";
  /** Who pays the bill. */
  charge?: "none" | "swim";
  /** Scene-local seconds; null means the beat is absent. */
  priceAt?: number | null;
  heavyAt?: number | null;
  liftAt?: number | null;
  growAt?: number | null;
  depthAt?: number | null;
  backAt?: number | null;
  paleAt?: number | null;
  riseAt?: number | null;
  saltOutAt?: number | null;
  swimAt?: number | null;
  goneAt?: number | null;
};

/** The animal's scale: about 1060 px long, a little over half the stage. */
const SC = 1.12;
/** Its own middle when it carries the river level. */
const LEVEL = 480;
/** World x of its middle, and of the liver inside it. */
const CX = 960;
const LIVER_X = CX + 118 * SC;

const SHOT: Record<NonNullable<WideSinkScaleProps["setup"]>, Framing> = {
  scale_hang: { cx: 960, cy: 500, zoom: 0.92 },
  float: { cx: LIVER_X, cy: 520, zoom: 1.45 },
  float_scale: { cx: 1010, cy: 500, zoom: 0.98 },
  float_back: { cx: 1060, cy: 510, zoom: 1.58 },
  float_light: { cx: 1040, cy: 470, zoom: 1.3 },
  swim_charge: { cx: 900, cy: 560, zoom: 1.2 },
};

/**
 * `WideSinkScale`: the river's price carried by weight. One river column, one
 * large animal, and the liver as the float inside it. Nothing hangs, nothing is
 * tied and nothing is measured by a mark: the animal's height between bed and
 * surface carries "heavier", and the pale outline of the organ it would need
 * carries "impossible". The five opened framings differ in distance and in what
 * the eye is asked to look at.
 */
export const WideSinkScale: React.FC<WideSinkScaleProps> = ({
  setup = "scale_hang",
  priceAt = null,
  heavyAt = null,
  liftAt = null,
  growAt = null,
  depthAt = null,
  backAt = null,
  paleAt = null,
  riseAt = null,
  swimAt = null,
  goneAt = null,
}) => {
  const frame = useCurrentFrame();
  const { fps, durationInFrames } = useVideoConfig();
  const t = frame / fps;
  const dur = durationInFrames / fps;
  const f = (s: number): number => Math.round(s * fps);

  /** 0..1 eased from a scene-local second, for as long as `len`. */
  const beat = (at: number | null, len: number): number => (at === null ? 0 : prog(frame, f(at), f(at + len), easeOut));
  /** 0..1 eased between two scene-local seconds. */
  const span = (a: number | null, b: number | null): number =>
    a === null || b === null ? 0 : prog(frame, f(a), f(b), easeInOut);

  // a deliberate push into the shot, run over the shot's own length
  const shot = SHOT[setup];
  const cam: Framing = mixFraming(shot, { ...shot, zoom: shot.zoom * 1.35 }, prog(frame, 0, Math.max(1, Math.round(dur * fps))));

  let content: React.ReactNode;

  if (setup === "scale_hang") {
    // Sags to the bed at the price, then beats and climbs back toward level.
    const price = beat(priceAt, 1.2);
    const fast = heavyAt === null ? 0 : prog(frame, f(heavyAt - 1), f(heavyAt + 0.2));
    const climb = heavyAt === null ? 0 : prog(frame, f(heavyAt), f(heavyAt + 2.2), easeInOut);
    const burst = heavyAt === null ? 0 : prog(frame, f(heavyAt - 1), f(heavyAt - 0.1));
    content = (
      <g>
        <RiverColumn t={t} bleed={220} seed="ss-hang" flow={1} />
        <ClosedShark
          cx={CX}
          cy={LEVEL + 110 * price - 110 * climb}
          scale={SC}
          tilt={-7 + 6 * climb}
          beat={fast}
          swim={0.78 + 0.22 * fast}
          body={0.95}
          burst={burst}
        />
      </g>
    );
  } else if (setup === "float") {
    // Pushed in on the opened flank: the organ comes up, and the animal lifts.
    const light = prog(frame, 0, f((liftAt ?? 0) + 0.3));
    const lift = liftAt === null ? 0 : prog(frame, f(liftAt), f((liftAt ?? 0) + 1.8), easeInOut);
    content = (
      <g>
        <RiverColumn t={t} bleed={220} seed="ss-float" flow={1} />
        <OpenShark cx={CX} cy={LEVEL - 44 * lift} scale={SC} lit={light} t={t} work={1} swim={0.62} />
      </g>
    );
  } else if (setup === "float_scale") {
    // The outline grows to eight times the organ's area and hangs out of the body.
    const grow = beat(growAt, 2.1);
    const depth = span(depthAt === null ? null : depthAt - 0.7, depthAt === null ? null : depthAt + 0.7);
    const size = Math.sqrt(1 + 7 * grow);
    content = (
      <g>
        <RiverColumn t={t} bleed={220} seed="ss-scale" flow={1} />
        <OpenShark cx={CX} cy={LEVEL - 12 + 20 * depth} scale={SC} lit={1} ghostScale={size} t={t} work={1} swim={0.58} />
      </g>
    );
  } else if (setup === "float_back") {
    // The outline lands back on the organ, which has not changed size at all.
    const back = prog(frame, 0, Math.max(1, f((backAt ?? 0) * 0.85)));
    content = (
      <g>
        <RiverColumn t={t} bleed={220} seed="ss-back" flow={1} />
        <OpenShark cx={CX} cy={LEVEL} scale={SC} lit={0} ghostScale={1 + 1.83 * (1 - back)} t={t} work={1} swim={0.58} />
      </g>
    );
  } else if (setup === "float_light") {
    // Same organ, one step paler, its flecks thinning as the density comes down.
    const pale = beat(paleAt, 0.9);
    const rise = span(riseAt === null ? null : riseAt - 0.4, riseAt === null ? null : riseAt + 0.9);
    content = (
      <g>
        <RiverColumn t={t} bleed={220} seed="ss-light" flow={1} />
        <OpenShark cx={CX} cy={LEVEL - 32 * rise} scale={SC} lit={0.45} pale={pale} flecks={1 - pale} t={t} work={1} swim={0.62} />
      </g>
    );
  } else {
    // Closed, close, swimming hard: the bill paid in the water it moves.
    const speed = beat(swimAt, 0.8);
    const out = goneAt === null ? 0 : prog(frame, f(goneAt), f(goneAt + 2.2), easeInOut);
    content = (
      <g>
        <RiverColumn t={t} bleed={220} seed="ss-swim" flow={1} />
        <ChargeShark t={t} bleed={220} cx={870 + 450 * out} cy={540} scale={SC} speed={speed} />
      </g>
    );
  }

  return (
    <WideStage bg={RIVER.mudDark}>
      <Camera from={cam} bleed={240} drift={4} seed={`ss${setup}`}>
        {content}
      </Camera>
    </WideStage>
  );
};
