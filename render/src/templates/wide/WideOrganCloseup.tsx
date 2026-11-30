import React, { useId } from "react";
import { useCurrentFrame, useVideoConfig } from "remotion";
import { ANATOMY } from "../../kit/cast/shark";
import { mix } from "../../kit/cast/shark/path";
import { Camera, type Framing } from "../../kit/landscape/Camera";
import { channelY, cut, Cutaway, ductLocal, liverGrain, OutsideTint, VENT_LOCAL } from "../../kit/landscape/Body";
import { Salt, Urea } from "../../kit/landscape/Substances";
import { RIVER } from "../../kit/landscape/tone";
import { WideStage } from "../../kit/landscape/WideStage";
import { cleanId, easeOut, lerp, prog, rnd } from "../../kit/util";

export type WideOrganCloseupProps = {
  sceneId?: string;
  setup?: "liver" | "liver_measure" | "liver_loop" | "gland_ease";
  /** How the gland's outlet is set. */
  outlet?: "open" | "narrow";
  /** Grains stacked beside the liver. */
  stack?: "none" | "sea";
  /** What the plate floats in. */
  float?: "river";
  /** The blood loop is open or closed. */
  loop?: "open" | "closed";
  water?: "river";
  makeAt?: number | null;
  openAt?: number | null;
  stackAt?: number | null;
  downAt?: number | null;
  loopAt?: number | null;
  easeAt?: number | null;
  fallAt?: number | null;
};

/** Every framing is a window onto the one approved cut-away: the liver sits at the
 *  front of the body, right of the channel, so the frame centres on that half. */
const SHOT: Record<NonNullable<WideOrganCloseupProps["setup"]>, Framing> = {
  liver: { cx: 1060, cy: 555, zoom: 2.05 },
  liver_measure: { cx: 1050, cy: 570, zoom: 1.5 },
  liver_loop: { cx: 1100, cy: 560, zoom: 1.75 },
  gland_ease: { cx: 640, cy: 540, zoom: 3 },
};

const VENT = cut(VENT_LOCAL.x, VENT_LOCAL.y);
const [VENT_X, VENT_Y] = VENT;
const wrap2 = (v: number) => ((v % 1) + 1) % 1;

/** Distance travelled by a loop that runs at v0 from the cut, then ramps to v1 over
 *  [T0, T0 + D]. Integrating the ramp keeps every grain continuous: nothing jumps
 *  when the stream slows down, and nothing freezes while it waits for a beat. */
const slowPhase = (tt: number, v0: number, v1: number, T0: number, D: number): number => {
  const u = Math.max(0, tt - T0);
  const ramp = u < D ? (u * u) / (2 * D) : u - D / 2;
  return v0 * tt + (v1 - v0) * ramp;
};
const wrap = (v: number) => ((v % 1) + 1) % 1;

export const WideOrganCloseup: React.FC<WideOrganCloseupProps> = ({
  setup = "liver",
  makeAt = null,
  openAt = null,
  downAt = null,
  loopAt = null,
  easeAt = null,
}) => {
  const frame = useCurrentFrame();
  const { fps, durationInFrames } = useVideoConfig();
  const t = frame / fps;
  const beat = (at: number | null, len = 1.1) => (at === null ? 0 : prog(frame, Math.round(at * fps), Math.round((at + len) * fps), easeOut));
  const uid = cleanId(useId());
  const shot = SHOT[setup];

  /** The same cargo, but run the whole visible length of the channel: out of the
   *  pipe at the liver's mouth and away along the blood until it leaves the shot.
   *  k runs 0..1 across that one long path, lane 0..1 fans the grains apart. */
  const runGrain = (k: number, lane: number): readonly [number, number] => {
    const kIn = 0.14;
    if (k < kIn) {
      const u = k / kIn;
      return [lerp(74, 16, u), lerp(38, 50, u)];
    }
    const u = (k - kIn) / (1 - kIn);
    const x = lerp(16, -286, u);
    return [x, channelY(x) + (lane - 0.5) * 15 * (1 - 0.45 * u)];
  };

  // ---- S18: liver large, its grains crossing into the channel, the sea arriving
  const liver = () => {
    const open = beat(openAt, 1.2);
    const n = Math.round(lerp(14, 30, open));
    const v0 = 1 / 2.6;
    const v1 = 1 / 1.15;
    const running =
      makeAt === null ? null : (
        <g>
          {Array.from({ length: n }, (_, i) => {
            const k = wrap2(slowPhase(t, v0, v1, openAt ?? 1e4, 1.2) - slowPhase(makeAt, v0, v1, openAt ?? 1e4, 1.2) + i / n);
            const [gx, gy] = runGrain(k, (i % 4) / 3);
            const fade = Math.min(1, k / 0.05) * Math.min(1, (1 - k) / 0.1);
            return <Urea key={`r${i}`} x={gx} y={gy} r={5.6 + (i % 3) * 1.4} opacity={0.97 * fade} />;
          })}
        </g>
      );
    return (
      <g>
        <Cutaway
          t={t}
          swim={0.5}
          flow={96}
          accent="liver"
          rear={null}
          outside={<OutsideTint color={RIVER.coldBand} opacity={0.46 * open} />}
          layer={
            <g>
              {running}
              {/* the pipe mouth itself opens out, so the line of grains leaves it wider */}
              <ellipse cx={16} cy={50} rx={7 + 4 * open} ry={3.4 + 2.6 * open} fill={ANATOMY.channel} opacity={0.55 + 0.35 * open} />
            </g>
          }
        />
      </g>
    );
  };

  // ---- S19: the same front half twice, side by side: sea on the left, river on the right.
  //  Two framed panels rather than a split of one picture, so each side reads as its own
  //  window on the liver. Sea cargo runs straight through; river cargo thins as it slows.
  const halves = () => {
    const down = beat(downAt, 1.5);
    // A slow push inside each fixed window: the plates are shot, not stills.
    const push = 1 + 0.12 * Math.min(1, Math.max(0, t / Math.max(0.1, durationInFrames / fps)));
    const z = 1.5 * push;
    const pw = 820;
    const ph = 780;
    const py = 100;
    const spot = { cx: 1030, cy: 550 };
    const left = 120;
    const right = left + pw + 40;
    // grains die before the panel's left edge (k ~ 0.62 there) so nothing is sliced
    const fade = (k: number) => Math.min(1, k / 0.08) * Math.min(1, (0.58 - k) / 0.1);
    const cargo = (n: number, v0: number, v1: number, T0: number, r: number) => {
      const k0 = wrap2(slowPhase(t, v0, v1, T0, 1.5) - slowPhase(0.06, v0, v1, T0, 1.5));
      if (t < 0.06) return null;
      return Array.from({ length: n }, (_, i) => {
        const k = wrap2(k0 + i / n);
        const [gx, gy] = liverGrain(k, 0.15 + 0.7 * (i / Math.max(1, n - 1)));
        return <Urea key={`c${i}`} x={gx} y={gy} r={r + (i % 3) * 0.7} opacity={0.95 * fade(k)} />;
      });
    };
    const panel = (sea: boolean, x: number, cargo_: React.ReactNode) => {
      const tx = x + pw / 2 - spot.cx * z;
      const ty = py + ph / 2 - spot.cy * z;
      return (
        <g clipPath={`url(#${uid}${sea ? "a" : "b"})`}>
          <g transform={`translate(${tx} ${ty}) scale(${z})`}>
            <Cutaway
              t={t}
              sea={sea}
              swim={0.45}
              flow={sea ? 104 : 88}
              accent="liver"
              rear={null}
              // the river's deep trench is nearly black at this zoom; lift it to
              // mud so the right panel reads as river water, not a void. Drawn
              // under the animal, so no fin or belly is ever washed.
              outside={sea ? null : <OutsideTint color={RIVER.mud} opacity={0.62} />}
              layer={<g>{cargo_}</g>}
            />
          </g>
        </g>
      );
    };
    return (
      <g>
        <defs>
          <clipPath id={`${uid}a`}>
            <rect x={left} y={py} width={pw} height={ph} rx={26} />
          </clipPath>
          <clipPath id={`${uid}b`}>
            <rect x={right} y={py} width={pw} height={ph} rx={26} />
          </clipPath>
        </defs>
        {/* dark ground behind both panels, so the gutter reads as a gap, not a seam */}
        <rect x={left - 34} y={py - 34} width={pw * 2 + 108} height={ph + 68} rx={44} fill={RIVER.mudDark} opacity={0.92} />
        {panel(true, left, cargo(24, 1 / 0.62, 1 / 0.62, 1e4, 5.4))}
        {panel(false, right, cargo(Math.round(lerp(8, 4, down)), 1 / 1.05, 1 / 3.2, downAt ?? 1e4, 4.8))}
        <rect x={left} y={py} width={pw} height={ph} rx={26} fill="none" stroke={RIVER.siltDim} strokeWidth={2} opacity={0.42} />
        <rect x={right} y={py} width={pw} height={ph} rx={26} fill="none" stroke={RIVER.siltDim} strokeWidth={2} opacity={0.42} />
      </g>
    );
  };

  // ---- S20: the channel fills to a steady level, one grain at a time
  const fill = () => {
    const start = loopAt ?? 0;
    const n = 24;
    const travel = 0.45;
    const grains = Array.from({ length: n }, (_, i) => {
      const t0 = start + i * 0.045;
      if (t < t0) return null;
      const lane = (i % 12) / 11;
      const jx = (rnd("lf-x", i) - 0.5) * 12;
      const jy = (rnd("lf-y", i) - 0.5) * 15;
      const u = prog(frame, Math.round(t0 * fps), Math.round((t0 + travel) * fps), easeOut);
      const [px, py] = liverGrain(0.32 + 0.68 * u, lane);
      return <Urea key={`f${i}`} x={px + jx * u} y={py + jy * u} r={4.2 + rnd("lf-r", i) * 1.8} opacity={0.95} />;
    });
    return <Cutaway t={t} swim={0.4} flow={124} accent="liver" rear={null} channelFill={mix(ANATOMY.channel, ANATOMY.channelDeep, 0.24)} layer={<g>{grains}</g>} />;
  };

  // ---- S25: the gland's duct narrows, its salt thinning to a few squares
  const gland = () => {
    const ease = beat(easeAt, 1.1);
    const n = Math.round(lerp(9, 5, ease));
    const salt = Array.from({ length: n }, (_, i) => {
      const k = wrap(t * 0.5 + i / n);
      const [gx, gy] = ductLocal("gland", Math.min(1, 0.08 + 0.84 * k));
      const fall = wrap(t * 0.7 + i / n);
      return <Salt key={`g${i}`} x={gx} y={gy + 4 + fall * 24} s={6.4} deg={i * 9 - 10 + fall * 30} opacity={0.98 - fall * 0.24} />;
    });
    const trail = Array.from({ length: Math.round(lerp(10, 5, ease)) }, (_, i) => {
      const fall = wrap(t * 0.5 + i / 5);
      return (
        <Salt
          key={`t${i}`}
          x={VENT_X - 10 - fall * 78 + (rnd("gt-x", i) - 0.5) * 26}
          y={VENT_Y + 14 + fall * 78}
          s={8.4}
          deg={fall * 40 - 10}
          opacity={0.95 * (1 - 0.4 * fall)}
        />
      );
    });
    return (
      <g>
        <Cutaway t={t} swim={0.45} flow={104} rear={{ glandW: 13, glandOpen: 0.55 }} layer={<g>{salt}</g>} />
        {trail}
      </g>
    );
  };

  const plate = () => {
    if (setup === "liver") return liver();
    if (setup === "liver_measure") return halves();
    if (setup === "liver_loop") return fill();
    return gland();
  };

  if (setup === "liver_measure") {
    return <WideStage bg={RIVER.mudDark}>{plate()}</WideStage>;
  }

  // S18: the frame stays with the liver and then rides the line of grains out
  // along the channel; the other setups keep the small steady push they had.
  const to =
    setup === "liver"
      ? { cx: 900, cy: 592, zoom: 2.4 }
      : { ...shot, zoom: shot.zoom * (setup === "liver_loop" ? 1.12 : 1.04) };

  return (
    <WideStage bg={RIVER.mudDark}>
      <Camera from={shot} to={to} at={0} dur={Math.max(1.2, durationInFrames / fps)} bleed={120} seed={`organ-${setup}`}>
        {plate()}
      </Camera>
    </WideStage>
  );
};
