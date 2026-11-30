import React, { useId } from "react";
import { useCurrentFrame, useVideoConfig } from "remotion";
import { Stage, camera } from "../kit/Stage";
import { useTokens } from "../kit/PaletteContext";
import { Window } from "../kit/Window";
import { easeInOut, lerp, prog } from "../kit/util";
import { ChameleonRig } from "../kit/cast/chameleon/ChameleonRig";
import { Gauge } from "../kit/cast/chameleon/Gauge";
import { copyColor, rampColor } from "../kit/cast/chameleon/ramp";
import { KeeperSilhouette, rigX, windowOf } from "../kit/cast/chameleon/scene";

export type ReverseViewProps = {
  sceneId?: string;
  motif?: "copy_pair" | "copy_eye" | "gauge" | "wall_push";
  window?: string;
  hue?: number;
  bright?: number;
  /** Which c-n shade the copy holds (1 = exactly one bounce dimmer than him). */
  copyStep?: number;
  gaugeFrom?: number;
  gaugeTo?: number;
  /** Scene-local seconds the beat starts: the needle climbs, or the push into the eye. */
  riseAt?: number;
  /** Scene-local seconds the picture CUTS to the eye insert (S12's "Him." beat). 0 = never. */
  eyeAt?: number;
  zoom?: [number, number];
  keeper?: "none" | "silhouette";
};

type Box = { x: number; y: number; w: number; h: number };

const boxOf = (shape: ReturnType<typeof windowOf>): Box => {
  if (shape.kind === "circle") return { x: shape.cx - shape.r, y: shape.cy - shape.r, w: shape.r * 2, h: shape.r * 2 };
  if (shape.kind === "ellipse") return { x: shape.cx - shape.rx, y: shape.cy - shape.ry, w: shape.rx * 2, h: shape.ry * 2 };
  if (shape.kind === "rrect") return { x: shape.x, y: shape.y, w: shape.w, h: shape.h };
  return { x: 0, y: 0, w: 1080, h: 1920 };
};

/** Feet sit this far below a rig's `y` at scale 1 (RIG_BOUNDS.bottom). */
const FOOT = 160;

const clamp01 = (v: number): number => (v < 0 ? 0 : v > 1 ? 1 : v);

/**
 * `reverse_view`: the REVERSE side of the plane — you stand on the mirror and look
 * out at him. He is x-flipped (tail and casque mirror) and drawn at roughly half
 * size because he stands at twice the distance, and the copy in the wall behind
 * him is always exactly one bounce dimmer. Values never drift per frame: the
 * reverse is a place, not a second exposure (brief, POV vs REVERSE).
 *
 * Every animal stands on a drawn edge — he on the near floor line, the copies on
 * the far wall's base — so nothing floats and the depth is geometric, not stylistic.
 */
export const ReverseView: React.FC<ReverseViewProps> = ({
  motif = "copy_pair",
  window: windowName = "rrect_portrait",
  hue = 3,
  bright = 0,
  copyStep = 1,
  gaugeFrom = 0,
  gaugeTo = 0,
  riseAt = 0,
  eyeAt = 0,
  zoom = [1, 1],
  keeper = "none",
}) => {
  const frame = useCurrentFrame();
  const { fps, durationInFrames } = useVideoConfig();
  const c = useTokens();
  const u = frame / Math.max(1, durationInFrames - 1);

  const shape = windowOf(windowName);
  const box = boxOf(shape);
  const f0 = Math.round(riseAt * fps);
  const z = lerp(zoom[0] as number, zoom[1] as number, easeInOut(u));

  // the needle: a beat, then one climb that lands on `gaugeTo` — and never freezes,
  // because a needle held at rest reads as a still image (MOTION_LANGUAGE §4)
  const climb = prog(frame, f0, f0 + 16, easeInOut);
  const live = 0.018 * Math.sin(frame * 0.21) + 0.008 * Math.sin(frame * 0.43 + 1.2);
  const needle = clamp01(lerp(gaugeFrom, gaugeTo, climb) + live);
  // his own gauge is always one notch ABOVE the copy's, so the copy can never be
  // the brighter of the two (L18: the copy lands one notch under his, ~7/8)
  const hisNeedle = Math.min(1, Math.max(needle + 0.125, gaugeTo + 0.125));

  // REVERSE geometry: he is SMALLER than the copy he faces (he stands at twice the
  // distance), and every animal stands on a drawn edge.
  const s = motif === "wall_push" ? 0.36 : 0.3;
  // the near floor sits lower on the copy-pair plates so he is not stranded in the
  // middle of an empty lower third
  const floorY = box.y + box.h * (motif === "copy_pair" ? 0.8 : 0.72);
  const wallBase = box.y + box.h * 0.4;
  const hisY = floorY - FOOT * s;
  // the copy he faces is always the biggest animal on screen. wall_push presses the
  // wall close, so that copy is larger again and the two of them fill the pushed frame.
  const nearS = s * (motif === "wall_push" ? 1.7 : 1.5);
  const nearX = box.x + box.w * (box.w < 600 ? 0.55 : 0.6);

  // The rim of the plate is a frame; a 1.3+ push drags it over a caption band, so a
  // cropped plate goes full-bleed (no rim) instead of letting the frame cut the line.
  const rimTop = box.y + box.h / 2 + (box.y - (box.y + box.h / 2)) * z;
  const rimBottom = box.y + box.h / 2 + (box.y + box.h - (box.y + box.h / 2)) * z;
  const plate: ReturnType<typeof windowOf> = rimTop < 420 || rimBottom > 1360 ? { kind: "full" } : shape;

  const body = rampColor(hue);
  const dim = copyColor(body, copyStep);

  // the eye push: 1 at `riseAt` and onwards, used by the copy_eye motif
  const push = motif === "copy_eye" ? prog(frame, f0, f0 + 20, easeInOut) : 0;

  // The "Him." insert: at `eyeAt` the picture CUTS to one flat red eye disc with a
  // smaller, dimmer eye behind it on the same axis. The cut is hard (the wide shot
  // is replaced, not dissolved), and the insert keeps moving: both discs drift along
  // the axis at different speeds, which is parallax — a held insert must not read as
  // a still image (MOTION_LANGUAGE §4).
  const eyeF = Math.round(eyeAt * fps);
  const eyeOn = eyeAt > 0 && frame >= eyeF;
  const eyePop = prog(frame, eyeF, eyeF + 8, (x) => x);
  const eyeDrift = prog(frame, eyeF, Math.max(eyeF + 1, durationInFrames - 1), easeInOut);
  // TIGHT: the near disc is ~400px across at 1080x1920 — the insert is a macro, so it
  // fills its share of the subject box instead of sitting in the middle of it.
  const eyeNear = {
    x: lerp(556, 500, eyeDrift),
    y: lerp(950, 800, eyeDrift),
    r: lerp(196, 214, eyeDrift) * lerp(0.55, 1, eyePop),
  };
  // the eye behind drifts the OTHER way (near goes up, far goes DOWN): relative motion
  // is what survives the QA subject metric's global-translation compensation
  const eyeFar = {
    x: eyeNear.x - lerp(232, 300, eyeDrift),
    y: eyeNear.y - lerp(138, 122, eyeDrift),
    r: lerp(148, 164, eyeDrift),
  };
  // Two quick blinks: the lid wipes DOWN over the near disc and opens again, twice.
  // The blink is what keeps the insert alive: the discs only translate, and the QA
  // subject metric subtracts global translation, so a pure drift still reads as a
  // frozen subject. A closing lid changes SHAPE inside the subject box for as long as
  // it runs, and the wipe is LINEAR, not eased, so every frame of it changes the same
  // area (an eased wipe stalls at both ends and stalls read as stillness). Blink one
  // starts at +10, one frame after the beat still is taken at +9, so the still is the
  // fully open eye; blink two ends on the last frame, open.
  const blinkK = (start: number, span: number) =>
    Math.min(
      prog(frame, start, start + span, (x) => x),
      1 - prog(frame, start + span, start + span * 2, (x) => x),
    );
  const lidK = Math.max(blinkK(eyeF + 10, 4), blinkK(eyeF + 18, 4));
  const lidY = eyeNear.y - eyeNear.r - 10 + 2 * (eyeNear.r + 10) * lidK;
  const lidDy = lidY - eyeNear.y;
  const lidHalf = Math.sqrt(Math.max(0, eyeNear.r * eyeNear.r - lidDy * lidDy));
  const lidClip = useId();

  // The gauge motif is one instrument panel inside the window. At the scene's 1.3
  // push only the middle of the shape stays visible, so he stands small in the UPPER
  // half and the two needles stand on their own bench in the LOWER half: nothing can
  // cover anything, and both read at phone size.
  const gw = 160;
  const gh = 300;
  // the shelf IS the near floor edge: one drawn line for the instrument, so the
  // panel never shows two parallel rules with nothing between them
  const gBench = wallBase;
  const gy = gBench + 26 + gh / 2;
  const gx1 = box.x + box.w * 0.33;
  const gx2 = box.x + box.w * 0.67;
  const gScale = 0.42;

  return (
    <Stage>
      <g transform={camera(z, box.x + box.w / 2, box.y + box.h / 2)}>
        <Window shape={plate} ground={c.trench} rim="blue">
          {/* the far wall the copies stand against, and the plane you stand on:
              two hard value steps with drawn edges, so nothing hovers in the air.
              The wall is the same cool graphite as every other scene — the copies read
              by VALUE against it, and nothing up there takes his hue. */}
          <rect x={0} y={0} width={1080} height={wallBase} fill={c.abyss} />
          <rect x={0} y={wallBase} width={1080} height={floorY - wallBase} fill={c.trench} />
          <line x1={0} y1={wallBase} x2={1080} y2={wallBase} stroke={c.tide} strokeWidth={7} opacity={motif === "gauge" ? 0 : 1} />
          {/* the near floor only exists where someone stands on it: the gauge panel
              owns the lower half, so it draws no second ground rule */}
          {motif !== "gauge" ? (
            <g>
              <rect x={0} y={floorY} width={1080} height={1920 - floorY} fill={c.abyss} />
              <line x1={0} y1={floorY} x2={1080} y2={floorY} stroke={c.tide} strokeWidth={9} />
            </g>
          ) : null}

          {motif === "copy_pair" || motif === "wall_push" ? (
            <g>
              {/* the copy he faces: nearest the mirror, so the BIGGEST animal on screen,
                  still exactly one bounce dimmer than him */}
              <ChameleonRig
                x={rigX(nearX, nearS)}
                y={wallBase - FOOT * nearS}
                scale={nearS}
                hue={hue}
                bright={bright}
                copyIndex={copyStep}
                flip
                tailCurl={0.62}
                headYaw={0}
              />
              {/* and one more, smaller again, at the far left of the same wall. A narrow
                  window has no room for two side by side, so it keeps the single copy. */}
              {box.w >= 600 ? (
                <ChameleonRig
                  x={rigX(box.x + box.w * 0.22, s * 1.2)}
                  y={wallBase - FOOT * s * 1.2}
                  scale={s * 1.2}
                  hue={hue}
                  bright={bright}
                  copyIndex={copyStep + 1}
                  flip
                  tailCurl={0.62}
                  headYaw={0}
                />
              ) : null}
            </g>
          ) : null}

          {/* him: x-flipped, at twice the distance so he reads smaller than his copy.
              The gauge motif draws its own him on the panel's bench instead. */}
          {motif !== "gauge" ? <ChameleonRig x={rigX(box.x + box.w * 0.5, s)} y={hisY} scale={s} hue={hue} bright={bright} flip tailCurl={0.58} headYaw={4} /> : null}

          {/* motif copy_eye: tight on the copy's flat red disc, a smaller dimmer eye behind it */}
          {motif === "copy_eye" ? (
            <g>
              <circle cx={box.x + box.w * 0.6} cy={wallBase - 40} r={lerp(64, 150, push)} fill={body} />
              <circle cx={box.x + box.w * 0.6} cy={wallBase - 40} r={lerp(42, 100, push)} fill={c.cardPaper} />
              <circle cx={box.x + box.w * 0.6 + lerp(16, 40, push)} cy={wallBase - 40} r={lerp(20, 48, push)} fill={c.cardInk} />
              <circle cx={box.x + box.w * 0.26} cy={box.y + box.h * 0.24} r={lerp(26, 54, push)} fill={dim} />
              <circle cx={box.x + box.w * 0.26} cy={box.y + box.h * 0.24} r={lerp(17, 36, push)} fill={c.cardPaper} />
              <circle cx={box.x + box.w * 0.26 + lerp(7, 14, push)} cy={box.y + box.h * 0.24} r={lerp(8, 17, push)} fill={c.cardInk} />
            </g>
          ) : null}

          {/* motif gauge: one instrument panel. He stands on the panel's upper floor,
              the two needles stand on a shelf beneath him, and the panel's own
              mid-rule runs between them so it reads as one instrument, not two cards. */}
          {motif === "gauge" ? (
            <g>
              <rect x={box.x} y={gBench} width={box.w} height={26} fill={c.trench} />
              <rect x={box.x} y={gBench} width={box.w} height={8} fill={c.tide} />
              <ChameleonRig
                x={rigX(box.x + box.w * 0.5, gScale)}
                y={gBench - FOOT * gScale}
                scale={gScale}
                hue={hue}
                bright={bright}
                copyIndex={copyStep}
                flip
                tailCurl={0.62}
                headYaw={0}
              />
              <Gauge x={gx1} y={gy} w={gw} h={gh} value={hisNeedle} tick={5} pinned={hisNeedle >= 0.99} />
              <Gauge x={gx2} y={gy} w={gw} h={gh} value={needle} tick={5} color={copyColor(c.sun, copyStep)} />
            </g>
          ) : null}

          {keeper === "silhouette" ? <KeeperSilhouette x={box.x + box.w * 0.9} y={wallBase + 6} scale={0.42} /> : null}
        </Window>
      </g>

      {/* the insert ignores the camera: it is its own shot, cut in at `eyeAt` */}
      {eyeOn ? (
        <g>
          <rect x={0} y={0} width={1080} height={1920} fill={c.abyss} />
          {/* the eye behind: smaller, one bounce dimmer, on the same axis */}
          <circle cx={eyeFar.x} cy={eyeFar.y} r={eyeFar.r} fill={dim} />
          <clipPath id={lidClip}>
            <rect
              x={eyeNear.x - eyeNear.r - 20}
              y={lidY}
              width={(eyeNear.r + 20) * 2}
              height={eyeNear.r * 2 + 60}
            />
          </clipPath>
          <g clipPath={`url(#${lidClip})`}>
            <circle cx={eyeNear.x} cy={eyeNear.y} r={eyeNear.r} fill={body} stroke={c.abyss} strokeWidth={12} />
          </g>
          {/* the lid edge: a sagging arc in one shade of the disc's own red, so the
              closing shape reads as skin coming down and not as the disc being erased */}
          {lidHalf > 1 ? (
            <path
              d={`M ${eyeNear.x - lidHalf} ${lidY} Q ${eyeNear.x} ${lidY + lidHalf * 0.34} ${eyeNear.x + lidHalf} ${lidY}`}
              stroke={copyColor(body, 2)}
              strokeWidth={12}
              strokeLinecap="round"
              fill="none"
            />
          ) : null}
        </g>
      ) : null}
    </Stage>
  );
};
