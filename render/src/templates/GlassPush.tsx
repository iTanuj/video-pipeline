import React from "react";
import { useCurrentFrame, useVideoConfig } from "remotion";
import { Stage, camera } from "../kit/Stage";
import { useTokens } from "../kit/PaletteContext";
import { easeInOut, lerp, prog } from "../kit/util";
import { ChameleonRig } from "../kit/cast/chameleon/ChameleonRig";
import { MirrorPlane } from "../kit/cast/chameleon/MirrorPlane";
import { KeeperFace, rigX } from "../kit/cast/chameleon/scene";

export type GlassPushProps = {
  sceneId?: string;
  /** Camera zoom at scene start and end. */
  from?: number;
  to?: number;
  hue?: number;
  /** Scene-local seconds the glass edge closes over the frame. */
  rimAt?: number;
  /**
   * Fraction of the frame left open when the rim is shut (0 = fully shut). A scene
   * that ends on the closed rim must not end on an empty frame: S11 ends on the red
   * flank, seen through the last slot of glass.
   */
  endOpen?: number;
  keeper?: "recede" | "none";
};

/**
 * `glass_push`: the film's one authored move. The camera pushes through the
 * plane; the glass edge grows in from all four sides and swallows the frame at
 * `rimAt`, so the cut that follows lands inside the glass. The keeper's face
 * recedes behind the plane as the camera goes through it.
 */
export const GlassPush: React.FC<GlassPushProps> = ({
  from = 1,
  to = 2.4,
  hue = 3,
  rimAt = 0,
  endOpen = 0,
  keeper = "recede",
}) => {
  const frame = useCurrentFrame();
  const { fps, durationInFrames } = useVideoConfig();
  const c = useTokens();
  const u = frame / Math.max(1, durationInFrames - 1);

  const z = lerp(from, to, easeInOut(u));
  // rimAt is the instant the aperture is fully SHUT. The stories that pass the camera
  // through the pane (rimAt early) then let the bars rush outward; a scene whose rim
  // closes at its own cut (L12: rimAt 1.93 of 2.28) simply ends inside the closed glass.
  const f0 = rimAt > 0 ? Math.round(rimAt * fps) : Math.round(durationInFrames * 0.34);
  // the aperture holds open for most of the shot and snaps shut into the cut, so the
  // push itself stays readable instead of disappearing behind a letterbox slot
  const closeStart = Math.max(0, f0 - Math.round(durationInFrames * 0.28));
  const closeK = prog(frame, closeStart, Math.max(closeStart + 4, f0), easeInOut);
  const f1 = Math.max(f0 + 8, Math.round(durationInFrames * 0.62));
  const passK = f1 < durationInFrames - 2 ? prog(frame, f0, f1, easeInOut) : 0;
  // the aperture keeps the frame's 9:16 shape the whole way in: it is an iris, never a
  // letterbox slot and never a plus-sign of four bars. `endOpen` stops the iris short
  // of the frame edge, so the shut beat is still a picture (the flank through the slot).
  const openK = 1 - Math.min(1, Math.max(0, endOpen));
  const insetX = Math.min(lerp(0, 540, closeK) - lerp(0, 700, passK), 540 * openK);
  const insetY = Math.min(lerp(0, 960, closeK) - lerp(0, 1100, passK), 960 * openK);

  const breath = Math.sin(frame * 0.09) * 3;
  const glint = 0.4 + 0.25 * Math.sin(frame * 0.08);

  // the keeper sits behind the plane on the far left: the push carries him out of frame
  // (and the closing glass covers him) so he recedes without a fade
  const rec = prog(frame, 0, Math.max(1, Math.round(durationInFrames * 0.8)), easeInOut);
  const keeperScale = lerp(0.85, 0.45, rec);
  const keeperY = -140 * rec;

  const s = 0.5;

  return (
    <Stage bg={c.trench}>
      <g transform={camera(z, 540, 900)}>
        {/* the plane behind him: one empty mirror wall, the whole frame */}
        <MirrorPlane x={-60} y={-120} w={1200} h={2160} orient="v" rim={false} />
        <rect x={-60} y={-120} width={1200} height={2160} fill="none" stroke={c.tide} strokeWidth={10} opacity={glint} />

        {/* the keeper, behind the glass, no bubble and no expression detail */}
        {keeper === "recede" ? (
          <g opacity={1 - 0.4 * rec}>
            {/* the far-side ledge runs off the left edge of frame, so he stands on drawn
                ground instead of hovering in the void behind the glass */}
            <rect x={140} y={700 + keeperY + 168 * keeperScale - 5} width={360} height={12} fill={c.tide} opacity={0.9} />
            <KeeperFace x={360} y={700 + keeperY} scale={keeperScale} mood="calm" look={[0.4, 0.5]} />
          </g>
        ) : null}

        {/* him, in front of the plane, the one thing the camera is pushing at */}
        <ChameleonRig x={rigX(560, s)} y={1000 + breath} scale={s} hue={hue} tailCurl={0.62} headYaw={6} />

        {/* his reflection line on the plane: the same hue one bounce down, a flat band */}
        <rect x={96} y={1288} width={888} height={16} rx={8} fill={c.tide} opacity={0.9} />
      </g>

      {/* the glass edge: a dark tide iris closing in from all four sides, the aperture
          keeping the frame's shape, with one lit cream lip on its inner edge. Never a
          cream picture frame, never a plus-sign of four separate bars. */}
      {Math.max(insetX, insetY) > 6 ? (
        <g>
          <rect x={0} y={0} width={1080} height={Math.max(0, insetY)} fill={c.tide} />
          <rect x={0} y={1920 - Math.max(0, insetY)} width={1080} height={Math.max(0, insetY)} fill={c.tide} />
          <rect x={0} y={0} width={Math.max(0, insetX)} height={1920} fill={c.tide} />
          <rect x={1080 - Math.max(0, insetX)} y={0} width={Math.max(0, insetX)} height={1920} fill={c.tide} />
          <rect x={0} y={insetY - 12} width={1080} height={12} fill={c.beamCore} opacity={0.8} />
          <rect x={0} y={1920 - insetY} width={1080} height={12} fill={c.beamCore} opacity={0.8} />
          <rect x={insetX - 12} y={0} width={12} height={1920} fill={c.beamCore} opacity={0.8} />
          <rect x={1080 - insetX} y={0} width={12} height={1920} fill={c.beamCore} opacity={0.8} />
        </g>
      ) : null}
    </Stage>
  );
};
