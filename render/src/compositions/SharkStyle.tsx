import React from "react";
import { AbsoluteFill, Sequence } from "remotion";
import { PaletteProvider, useTokens } from "../kit/PaletteContext";
import { WideStage } from "../kit/landscape/WideStage";
import { Specks } from "../kit/landscape/Specks";
import { RIVER } from "../kit/landscape/tone";
import { GillPlate } from "../kit/landscape/Gill";
import { Bank } from "../kit/landscape/Bank";
import { SharkCutaway, SharkHead, SharkRig, sharkX } from "../kit/cast/shark";

const PLATE = 30;

// ---------------------------------------------------------------- plate 1: sheet
// The rig sheet: one big side view on plain paper, a small mirrored copy and a
// head study cropped from the same rig. No labels: the shapes carry it.
const SheetPlate: React.FC = () => {
  const c = useTokens();
  return (
    <WideStage bg={c.abyss}>
      <ellipse cx={960} cy={480} rx={900} ry={500} fill={c.trench} opacity={0.8} />
      <Specks n={26} seed="sheet-air" x0={0} x1={1920} y0={0} y1={1000} r0={1.5} r1={4} color={c.snowDim} opacity={0.25} />

      {/* plate: one hard shadow step, then paper */}
      <rect x={152} y={106} width={1640} height={780} rx={24} fill={c.cardShade} opacity={0.45} />
      <rect x={140} y={90} width={1640} height={780} rx={24} fill={c.cardPaper} />
      <rect x={140} y={862} width={1640} height={8} fill={c.cardShade} opacity={0.7} />

      {/* small mirrored animal, top right */}
      <SharkRig x={sharkX(1400, 0.34)} y={210} scale={0.34} flip swim={0.7} />

      {/* head study: a crop of the same animal, in its own disc */}
      <circle cx={1490} cy={630} r={228} fill={c.cardShade} opacity={0.5} />
      <circle cx={1490} cy={630} r={214} fill={c.cardShade} />
      <SharkHead x={1490} y={630} />
      <circle cx={1490} cy={630} r={214} fill="none" stroke={c.cardInk} strokeWidth={3} opacity={0.25} />

      {/* the animal, large, left */}
      <SharkRig x={sharkX(700, 1.05)} y={470} scale={1.05} swim={0.42} />

      {/* foreground: the table the plate sits on */}
      <rect x={0} y={938} width={1920} height={142} fill={c.trench} />
      <rect x={0} y={938} width={1920} height={4} fill={c.deep} />
      <Specks n={9} seed="sheet-table" x0={60} x1={1860} y0={960} y1={1060} r0={3} r1={7} color={c.rockShade} opacity={0.8} />
    </WideStage>
  );
};

// ------------------------------------------------------------- plate 4: cutaway
// The same animal opened down the flank, in the river, the liver carrying the accent.
const CutawayPlate: React.FC = () => {
  const c = useTokens();
  return (
    <WideStage bg={c.trench}>
      {/* river: surface at the top, one light shaft, then depth */}
      <rect x={0} y={0} width={1920} height={40} fill={RIVER.skyHigh} />
      <rect x={0} y={40} width={1920} height={8} fill={RIVER.surfaceLit} opacity={0.85} />
      <rect x={0} y={48} width={1920} height={272} fill={c.deep} />
      <rect x={0} y={320} width={1920} height={760} fill={c.trench} />
      <path d="M 320 48 L 880 48 L 1150 1080 L 500 1080 Z" fill={c.tide} opacity={0.14} />
      <Specks n={70} seed="cut-water" x0={0} x1={1920} y0={70} y1={1040} r0={1.5} r1={5} color={RIVER.siltDim} opacity={0.4} />

      <SharkCutaway x={940} y={512} scale={1.55} highlight="liver" />

      {/* foreground: bank edge and near silt */}
      <path d="M -20 1080 L -20 936 C 130 942 260 996 350 1080 Z" fill={RIVER.mudDark} />
      <Specks n={12} seed="cut-fg" x0={0} x1={1920} y0={930} y1={1070} r0={4} r1={9} color={RIVER.mud} opacity={0.7} />
      <Specks n={7} seed="cut-fg2" x0={1600} x1={1920} y0={70} y1={320} r0={3} r1={6} color={RIVER.silt} opacity={0.3} />
    </WideStage>
  );
};

/** Landscape style frames: sheet, bank, three gill setups, cut-away. Proof of look only. */
export const SharkStyle: React.FC = () => (
  <PaletteProvider palette="river">
    <AbsoluteFill>
      <Sequence from={0} durationInFrames={PLATE}>
        <SheetPlate />
      </Sequence>
      <Sequence from={PLATE} durationInFrames={PLATE}>
        <Bank />
      </Sequence>
      {(["rack", "filament", "wall"] as const).map((setup, i) => (
        <Sequence key={setup} from={PLATE * (2 + i)} durationInFrames={PLATE}>
          <GillPlate setup={setup} />
        </Sequence>
      ))}
      <Sequence from={PLATE * 5} durationInFrames={PLATE}>
        <CutawayPlate />
      </Sequence>
    </AbsoluteFill>
  </PaletteProvider>
);
