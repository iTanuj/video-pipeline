import React from "react";
import { useCurrentFrame, useVideoConfig } from "remotion";
import { Stage } from "../kit/Stage";
import { useTokens } from "../kit/PaletteContext";
import { easeInOut, lerp, prog } from "../kit/util";
import { ChameleonRig } from "../kit/cast/chameleon/ChameleonRig";
import { Gauge } from "../kit/cast/chameleon/Gauge";
import { KeeperSilhouette, rigX } from "../kit/cast/chameleon/scene";
import { rampColor } from "../kit/cast/chameleon/ramp";

export type GaugePairProps = {
  sceneId?: string;
  hue?: number;
  bright?: number;
  /** Where the hue gauge sits; 1 = pinned at the top of its travel and still. */
  huePinned?: number;
  brightFrom?: number;
  brightTo?: number;
  /** Scene-local seconds the brightness needle starts climbing. */
  raiseAt?: number;
  keeper?: "none" | "silhouette";
};

/**
 * `gauge_pair`: hue and brightness read as two separate instruments, because they
 * are two separate things (the ramp never moves the hue when it dims). The hue
 * gauge is pinned at red and does not move; the brightness needle climbs, and his
 * skin brightens on the same envelope so the needle is never lying.
 *
 * Layout: one bench. The two instruments stand on its left end, his flank stands on
 * its right end, and the bench's rail runs under both — so the gauges visibly
 * measure the animal next to them instead of floating in an unrelated half-frame.
 */
export const GaugePair: React.FC<GaugePairProps> = ({
  hue = 3,
  bright = 0,
  huePinned = 1,
  brightFrom = 0,
  brightTo = 1,
  raiseAt = 0,
  keeper = "none",
}) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const c = useTokens();

  const f0 = Math.round(raiseAt * fps);
  // one envelope drives the needle AND the skin: brightness is one parameter. The
  // needle lands on the beat and then keeps reading a hair either side — an
  // instrument frozen at its stop is a still image (MOTION_LANGUAGE §4).
  const climb = prog(frame, f0, f0 + 20, easeInOut);
  const live = 0.015 * Math.sin(frame * 0.21) + 0.007 * Math.sin(frame * 0.47 + 0.9);
  const lit = clamp01(lerp(brightFrom, brightTo, climb));
  const brightValue = Math.max(bright, lit);
  const reading = clamp01(brightValue + live);

  // the bench is a float in the dark, like every other body in this film: the whole
  // instrument set keeps one slow breath, so the panel never reads as a pinned still
  const float = Math.sin(frame * 0.16) * 12 + Math.sin(frame * 0.31 + 1.2) * 5;

  // one shelf carries BOTH instruments, his feet and the keeper: one bench, one scene
  const benchY = 1230;
  const s = 0.5;
  const hisCx = 700;
  const gw = 168;
  const gh = 384;
  const gaugeCy = benchY - 4 - gh / 2;

  return (
    <Stage>
      <g transform={`translate(0 ${float})`}>
        {/* one panel face, one value step off the ground: only as tall as the bench
            needs, so the instruments are not stranded under an empty upper half */}
        <rect x={0} y={0} width={1080} height={1920} fill={c.abyss} />
        <rect x={48} y={700} width={984} height={530} rx={36} fill={c.trench} />

        {/* the shelf: a slab with one shade step and a lit lip, so it reads as a bench
            and not as a stray rule floating at the animal's feet */}
        <rect x={48} y={benchY} width={984} height={44} fill={c.abyss} />
        <rect x={48} y={benchY} width={984} height={10} fill={c.tide} />

        {/* the instruments on the shelf's left end: hue pinned, brightness climbing.
            The pinned hue reads in the flank's own red with a fat cap, so at sheet
            scale the pin is a colour mark and not a hairline (S13). */}
        <Gauge x={158} y={gaugeCy} w={gw} h={gh} value={huePinned} pinned={huePinned >= 0.99} tick={5} color={rampColor(hue)} pin={26} />
        <Gauge x={352} y={gaugeCy} w={gw} h={gh} value={reading} tick={5} />

        {/* his flank, standing on the same shelf: the needles' subject */}
        <ChameleonRig x={rigX(hisCx, s)} y={benchY - 160 * s} scale={s} hue={hue} bright={brightValue} tailCurl={0.66} headYaw={-8} flip />

        {/* the keeper on the reverse side: a backlit bust standing on the shelf's far
            end, fully inside the panel and clear of the animal's tail */}
        {keeper === "silhouette" ? <KeeperSilhouette x={1000} y={benchY} scale={0.46} /> : null}
      </g>
    </Stage>
  );
};

const clamp01 = (v: number): number => (v < 0 ? 0 : v > 1 ? 1 : v);
