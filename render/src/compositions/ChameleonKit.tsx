import React from "react";
import { AbsoluteFill } from "remotion";
import { PaletteProvider, useTokens } from "../kit/PaletteContext";
import { Stage } from "../kit/Stage";
import { tokens } from "../kit/tokens";
import { BoxTop } from "../kit/cast/chameleon/BoxTop";
import { ChameleonRig, RIG_CX, RIG_W } from "../kit/cast/chameleon/ChameleonRig";
import { CopyFan } from "../kit/cast/chameleon/CopyFan";
import { Gauge } from "../kit/cast/chameleon/Gauge";
import { MirrorPlane } from "../kit/cast/chameleon/MirrorPlane";
import { TurretEye } from "../kit/cast/chameleon/TurretEye";
import { RAMP } from "../kit/cast/chameleon/ramp";

/**
 * Visual catalogue for the chameleon-mirror-box foundation kit (stage 6a): the rig
 * at all four ramp stops, the copy fan, and the shared props (mirror plane, gauges,
 * box lid, turret eye). Pinned to the mirror-box palette. Everything below is the
 * real component at its own default idle life, so the still is what a template gets.
 */

const rigX = (cx: number, scale: number): number => cx - RIG_CX * scale;

const RowLabel: React.FC<{ x: number; y: number; text: string }> = ({ x, y, text }) => {
  const c = useTokens();
  return (
    <text x={x} y={y} fontFamily={tokens.font.family} fontSize={54} letterSpacing={1} fill={c.beamCore}>
      {text}
    </text>
  );
};

const KitBody: React.FC = () => {
  const c = useTokens();

  // row 1: four stops, laid out from the rig's own drawn width
  const s1 = 0.25;
  const gap = 26;
  const total = 4 * RIG_W * s1 + 3 * gap;
  const first = (1080 - total) / 2 + (RIG_W * s1) / 2;

  // row 2: the animal and its copies share one baseline
  const s2 = 0.22;

  return (
    <Stage bg={c.abyss}>
      {/* row 1: the rig at every ramp stop. Same pose; `hue` is the only difference. */}
      <RowLabel x={60} y={250} text="rig · hue 0 1 2 3" />
      {RAMP.map((stop, i) => (
        <ChameleonRig key={stop} x={rigX(first + i * (RIG_W * s1 + gap), s1)} y={420} scale={s1} hue={i} tailCurl={0.6} />
      ))}

      {/* row 2: the animal plus four copies of the very same rig, one bounce dimmer each */}
      <RowLabel x={60} y={640} text="copy fan · 4 copies, hue 3" />
      <ChameleonRig x={rigX(210, s2)} y={830} scale={s2} hue={3} />
      <CopyFan x={rigX(210, s2)} y={830} hue={3} copies={4} d={96} pull={1} scale={s2} />

      {/* row 3: the shared props */}
      <RowLabel x={60} y={1010} text="plane · gauge · lid · eye" />
      <MirrorPlane x={60} y={1060} w={230} h={260} orient="v" />
      <MirrorPlane x={318} y={1060} w={230} h={260} orient="h" copyTone={2} />
      <Gauge x={680} y={1190} w={86} h={290} value={0.3} />
      <Gauge x={792} y={1190} w={86} h={290} value={0.9} />
      <Gauge x={904} y={1190} w={86} h={290} value={0.86} pinned tick={5} />

      {/* the turret eye on its own: at rest, half-lidded, and aimed the other way */}
      <TurretEye x={112} y={1410} r={48} az={0} />
      <TurretEye x={262} y={1410} r={48} az={35} lid={0.5} />
      <TurretEye x={412} y={1410} r={48} az={-70} />
      <TurretEye x={562} y={1410} r={48} az={110} lid={0.2} />

      {/* the box: sealed with the lid slab, and open with the lid gone from the frame */}
      <BoxTop x={790} y={1700} w={400} h={340} open={0} lidTitle={["WHAT IF…", "MIRROR BOX?"]} />
      <BoxTop x={290} y={1700} w={380} h={340} open={0.92} />
    </Stage>
  );
};

export const ChameleonKit: React.FC = () => (
  <PaletteProvider palette="mirror-box">
    <AbsoluteFill style={{ backgroundColor: "#0F1317" }}>
      <KitBody />
    </AbsoluteFill>
  </PaletteProvider>
);
