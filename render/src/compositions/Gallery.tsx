import React from "react";
import { AbsoluteFill, Sequence } from "remotion";
import { Mascot, type MascotOutfit, type MascotProp } from "../kit/Mascot";
import { PaletteProvider, useTokens } from "../kit/PaletteContext";
import { Stage } from "../kit/Stage";
import { tokens } from "../kit/tokens";
import { HookCloseup } from "../templates/HookCloseup";
import { ThroughTheirEyes } from "../templates/ThroughTheirEyes";

/**
 * Kit gallery: one full-frame cell per component/variant, ~2 s each, for
 * visual review of the design system. Pinned to the deep-sea palette.
 * Labels sit in the caption band so they never collide with scene content.
 */
const CELL = 60; // frames per cell @30fps

const GalleryLabel: React.FC<{ tag: string; text: string }> = ({ tag, text }) => {
  const c = useTokens();
  return (
    <AbsoluteFill style={{ pointerEvents: "none" }}>
      <div style={{ position: "absolute", left: tokens.safe.left, top: 1540 }}>
        <div
          style={{
            fontFamily: tokens.font.labelFamily,
            fontWeight: 800,
            fontSize: 23,
            letterSpacing: 4.5,
            textTransform: "uppercase",
            color: c.sun,
          }}
        >
          {tag}
        </div>
        <div style={{ fontFamily: tokens.font.family, fontSize: 64, letterSpacing: 1, color: c.beamCore, marginTop: 6 }}>{text}</div>
      </div>
    </AbsoluteFill>
  );
};

const MascotCell: React.FC<{
  name: string;
  mood: Parameters<typeof Mascot>[0]["mood"];
  outfit?: MascotOutfit;
  prop?: MascotProp;
}> = ({ name, mood, outfit, prop }) => (
  <>
    <Stage>
      <Mascot x={470} y={1160} scale={1.7} mood={mood} look={[0.05, -0.1]} outfit={outfit} prop={prop} />
    </Stage>
    <GalleryLabel tag="Mascot" text={name} />
  </>
);

const SwatchCell: React.FC<{ name: string }> = ({ name }) => {
  const c = useTokens();
  const entries = Object.entries(c);
  const cols = 5;
  const cellW = 168;
  const swatchH = 84;
  const x0 = 64;
  const y0 = 200;
  const rowH = 128;
  return (
    <>
      <Stage>
        {entries.map(([key, hex], i) => {
          const col = i % cols;
          const row = Math.floor(i / cols);
          const x = x0 + col * (cellW + 6);
          const y = y0 + row * rowH;
          return (
            <g key={key}>
              <rect x={x} y={y} width={cellW} height={swatchH} rx={12} fill={hex} stroke={c.snowDim} strokeWidth={2} />
              <text
                x={x + cellW / 2}
                y={y + swatchH + 28}
                textAnchor="middle"
                fontFamily={tokens.font.labelFamily}
                fontWeight={800}
                fontSize={22}
                fill={c.snow}
              >
                {key}
              </text>
            </g>
          );
        })}
      </Stage>
      <GalleryLabel tag="palette" text={name} />
    </>
  );
};

const cells: React.ReactNode[] = [
  <MascotCell key="m1" name="Deep-sea suit" mood="calm" />,
  <MascotCell
    key="m2"
    name="Bareheaded + sign"
    mood="shocked"
    outfit={{ suit: "#2E9E5B", helmet: null }}
    prop={{ kind: "sign", lines: ["DIVE", "SAFE"] }}
  />,
  <MascotCell key="m3" name="Teal + radio" mood="smug" outfit={{ suit: "#1FA0A8", accessory: "radio" }} />,
  <React.Fragment key="tte1">
    <ThroughTheirEyes sceneId="gallery-tte1" preset="sparks" text="SPARKS" />
    <GalleryLabel tag="ThroughTheirEyes" text="sparks" />
  </React.Fragment>,
  <React.Fragment key="tte2">
    <ThroughTheirEyes sceneId="gallery-tte2" preset="fish_flee" startleAt={0.5} text="FLEE" />
    <GalleryLabel tag="ThroughTheirEyes" text="fish_flee" />
  </React.Fragment>,
  <React.Fragment key="hc1">
    <HookCloseup />
    <GalleryLabel tag="HookCloseup" text="flashlight hero" />
  </React.Fragment>,
  <React.Fragment key="hc2">
    <HookCloseup hero="sign" title={["WHAT IF…", "THE OCEAN HANGS", "A SIGN?"]} />
    <GalleryLabel tag="HookCloseup" text="sign hero" />
  </React.Fragment>,
  <SwatchCell key="pal" name="deep-sea" />,
];

export const Gallery: React.FC = () => (
  <PaletteProvider palette="deep-sea">
    {cells.map((cell, i) => (
      <Sequence key={i} from={i * CELL} durationInFrames={CELL} name={`cell ${i + 1}`}>
        {cell}
      </Sequence>
    ))}
  </PaletteProvider>
);
