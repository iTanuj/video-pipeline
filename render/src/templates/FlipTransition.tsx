import React from "react";
import { Easing, useCurrentFrame, useVideoConfig } from "remotion";
import { Stage } from "../kit/Stage";
import { tokens } from "../kit/tokens";
import { easeInOut, lerp, polar, prog } from "../kit/util";

export type FlipTransitionProps = {
  sceneId: string;
  /** Where the fish's eye sits (scene px) before we push into the pupil. */
  eye?: [number, number];
};

const easeIn = Easing.in(Easing.cubic);

/**
 * The POV -> REVERSE flip, readable at first sight: the beam lands on a fish's huge eye seen from OUTSIDE
 * (your lamp is a tiny star in the pupil), the pupil narrows, we push into it until it fills the frame (a hard iris close),
 * and the next shot starts on black. The creature window then blinks open, so the viewer knows it is looking out of an eye.
 */
export const FlipTransition: React.FC<FlipTransitionProps> = ({ eye = [540, 900] }) => {
  const frame = useCurrentFrame();
  const { durationInFrames } = useVideoConfig();
  const n = durationInFrames;
  const c = tokens.color;
  const hit = Math.round(n * 0.12);
  const pushA = Math.round(n * 0.52);
  const pushB = Math.round(n * 0.86);
  const hold = prog(frame, 0, pushA, easeInOut);
  const push = prog(frame, pushA, pushB, easeIn);
  const z = lerp(1, 1.25, hold) * Math.pow(9 / 1.25, push);
  const pupilR = lerp(210, 165, prog(frame, hit, hit + 5));
  const [ex, ey] = eye;
  const black = frame >= pushB;
  const beam = prog(frame, 0, hit, (x) => x);
  const IR = 340;
  return (
    <Stage bg="#03050E">
      {!black ? (
        <g transform={`translate(${ex} ${ey}) scale(${z}) translate(${-ex} ${-ey})`}>
          {/* fish skin with scale arcs and light spots */}
          <rect x={-400} y={-400} width={1900} height={2800} fill={c.fish} />
          {Array.from({ length: 40 }, (_, i) => {
            const rx = (i % 8) * 190 - 100 + (Math.floor(i / 8) % 2) * 95;
            const ry = Math.floor(i / 8) * 150 + 250;
            return <path key={i} d={`M ${rx} ${ry} q 70 -60 140 0`} fill="none" stroke={c.fishShade} strokeWidth={8} strokeLinecap="round" opacity={0.7} />;
          })}
          <rect x={-400} y={ey + IR * 0.9} width={1900} height={2200} fill={c.fishShade} opacity={0.55} />
          {[120, 300, 780, 960].map((x, i) => (
            <circle key={i} cx={x} cy={ey + 470 + (i % 2) * 60} r={20} fill={c.bioLight} opacity={0.85} />
          ))}
          {/* the eye */}
          <circle cx={ex} cy={ey} r={IR + 28} fill={c.fishShade} />
          <circle cx={ex} cy={ey} r={IR} fill="#D6E6FF" />
          <circle cx={ex} cy={ey} r={IR * 0.82} fill={c.bio} />
          <circle cx={ex} cy={ey} r={IR * 0.7} fill={c.bioDark} />
          <circle cx={ex} cy={ey} r={pupilR} fill="#02040A" />
          {/* the beam's lamp as a tiny star reflected in the pupil, with two hard rings */}
          <g opacity={beam}>
            <circle cx={ex - 70} cy={ey - 60} r={46} fill={c.beamMid} opacity={0.3} />
            <circle cx={ex - 70} cy={ey - 60} r={28} fill={c.beamMid} opacity={0.6} />
            <circle cx={ex - 70} cy={ey - 60} r={14} fill="#FFFFFF" />
          </g>
          {/* light rays arriving from the upper left, hard-edged wedges */}
          {[-14, -5, 5, 14].map((d) => {
            const [x1, y1] = polar(ex - 70, ey - 60, 900, -60 + d);
            const [x2, y2] = polar(ex - 70, ey - 60, 900, -60 + d + 3.5);
            return <path key={d} d={`M ${ex - 70} ${ey - 60} L ${x1} ${y1} L ${x2} ${y2} Z`} fill={c.beamMid} opacity={0.18 * beam} />;
          })}
          <path d={`M ${ex - IR} ${ey} A ${IR} ${IR} 0 0 1 ${ex + IR} ${ey}`} fill="none" stroke={c.fishRim} strokeWidth={10} opacity={0.6} transform={`translate(0 ${-IR * 0.05})`} />
        </g>
      ) : null}
    </Stage>
  );
};
