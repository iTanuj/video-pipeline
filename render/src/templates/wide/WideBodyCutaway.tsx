import React from "react";
import { useCurrentFrame, useVideoConfig } from "remotion";
import { ANATOMY } from "../../kit/cast/shark";
import { Camera, type Framing } from "../../kit/landscape/Camera";
import { channelY, cut, Cutaway, ductLocal, ductPoint, swimAt, VENT_LOCAL } from "../../kit/landscape/Body";
import { CHANNEL_GRAINS, ChannelPlate, GrainMark, PairPlate } from "../../kit/landscape/BodyPlates";
import { Cell, Drop, Salt, Silt, Urea } from "../../kit/landscape/Substances";
import { RIVER } from "../../kit/landscape/tone";
import { WideStage } from "../../kit/landscape/WideStage";
import { mix } from "../../kit/cast/shark/path";
import { easeOut, lerp, prog, rnd } from "../../kit/util";

export type WideBodyCutawayProps = {
  sceneId?: string;
  /** Which approved drawing is framed, and how. */
  setup?:
    | "body_wide"
    | "channel_mid"
    | "blood_macro"
    | "pair_wide"
    | "dial_mid"
    | "dial_shark"
    | "kidney_wide"
    | "kidney_macro"
    | "stream_mid"
    | "gland_mid"
    | "outlets"
    | "duct_wide";
  /** How much of the blood's cargo is drawn. */
  grain?: "full" | "half" | "thin" | "none";
  /** The blood's colour state. */
  depth?: "deep" | "pale" | "held" | "salt";
  /** A hand on the dial. */
  hand?: "none" | "river";
  /** The shark's fin on the dial. */
  shark?: "none" | "on_dial";
  /** What the two rear outlets are doing. */
  duct?: "idle" | "kidney" | "gland";
  /** Scene-local seconds. */
  packAt?: number | null;
  drawAt?: number | null;
  halfAt?: number | null;
  saltAt?: number | null;
  lightAt?: number | null;
  pairAt?: number | null;
  settleAt?: number | null;
  handAt?: number | null;
  stayAt?: number | null;
  turnAt?: number | null;
  leaveAt?: number | null;
  returnAt?: number | null;
  backAt?: number | null;
  trickleAt?: number | null;
  streamAt?: number | null;
  workAt?: number | null;
  fallAt?: number | null;
  climbAt?: number | null;
  crossAt?: number | null;
  takeAt?: number | null;
  downAt?: number | null;
};

/** Every framing is a window onto the one approved cut-away, never a new drawing. */
const SHOT: Record<NonNullable<WideBodyCutawayProps["setup"]>, Framing> = {
  body_wide: { cx: 960, cy: 540, zoom: 1 },
  channel_mid: { cx: 960, cy: 600, zoom: 1.15 },
  blood_macro: { cx: 1100, cy: 660, zoom: 2.2 },
  pair_wide: { cx: 960, cy: 540, zoom: 0.92 },
  dial_mid: { cx: 960, cy: 600, zoom: 1.15 },
  dial_shark: { cx: 960, cy: 540, zoom: 1.06 },
  kidney_wide: { cx: 700, cy: 530, zoom: 1.75 },
  kidney_macro: { cx: 730, cy: 520, zoom: 2.7 },
  stream_mid: { cx: 700, cy: 690, zoom: 2.6 },
  gland_mid: { cx: 640, cy: 540, zoom: 3 },
  outlets: { cx: 742, cy: 566, zoom: 4 },
  duct_wide: { cx: 730, cy: 552, zoom: 3.1 },
};

/** The vent, in stage pixels. */
const VENT_W = cut(VENT_LOCAL.x, VENT_LOCAL.y);

/** Each grain's position within its own kind, so thinning removes whole marks. */
const KIND_RANK = CHANNEL_GRAINS.map((g) => {
  const same = CHANNEL_GRAINS.filter((o) => o.kind === g.kind);
  return same.indexOf(g) / Math.max(1, same.length - 1);
});

const deg = (a: readonly [number, number], b: readonly [number, number]) => (Math.atan2(b[1] - a[1], b[0] - a[0]) * 180) / Math.PI;
const wrap2 = (v: number) => ((v % 1) + 1) % 1;

/** Distance travelled by a loop whose speed ramps from v0 to v1 over [T0, T0 + D],
 *  integrated so a stream that speeds up or slows down never jumps. */
const phaseAt = (tt: number, v0: number, v1: number, T0: number | null, D: number): number => {
  const u = T0 === null ? tt : Math.max(0, tt - T0);
  const ramp = u < D ? (u * u) / (2 * D) : u - D / 2;
  return v0 * u + (v1 - v0) * ramp;
};

export const WideBodyCutaway: React.FC<WideBodyCutawayProps> = ({
  setup = "body_wide",
  grain = "thin",
  depth = "held",
  packAt = null,
  drawAt = null,
  halfAt = null,
  saltAt = null,
  lightAt = null,
  pairAt = null,
  settleAt = null,
  handAt = null,
  stayAt = null,
  turnAt = null,
  leaveAt = null,
  returnAt = null,
  backAt = null,
  trickleAt = null,
  streamAt = null,
  workAt = null,
  fallAt = null,
  climbAt = null,
  takeAt = null,
  downAt = null,
}) => {
  const frame = useCurrentFrame();
  const { fps, durationInFrames } = useVideoConfig();
  const t = frame / fps;
  const beat = (at: number | null, len = 0.9) => (at === null ? 0 : prog(frame, Math.round(at * fps), Math.round((at + len) * fps), easeOut));

  const shot = SHOT[setup];
  const blood =
    depth === "pale"
      ? mix(ANATOMY.channel, ANATOMY.cell, 0.12)
      : depth === "held"
        ? mix(ANATOMY.channel, ANATOMY.channelDeep, 0.18)
        : depth === "salt"
          ? mix(ANATOMY.channel, ANATOMY.cell, 0.06)
          : ANATOMY.channel;

  // ---- S12: the whole animal, its channel wider and its cargo moving through it
  const body = () => {
    const pack = beat(packAt, 1.8);
    const draw = beat(drawAt, 1.1);
    const at = (s: number) => Math.round(s * fps);
    // the cargo already in the channel runs on toward the gill wall; as the
    // blood holds water the grains crowd up behind it and the red survives
    // only in the seams between them
    const crowd = 24 * pack;
    const cargo =
      grain === "none" ? null : (
        <g>
          {Array.from({ length: 18 }, (_, i) => {
            const u0 = (((t * (0.3 - 0.09 * pack) + i / 18) % 1) + 1) % 1;
            if (u0 < 0.03 || u0 > 0.97) return null;
            const u = 1 - Math.pow(1 - u0, 1.8);
            const x = lerp(-204, 192 - crowd - (i % 3) * 6, u);
            const y = channelY(x) + ((i % 4) / 3 - 0.5) * 10 * (1 - 0.6 * u);
            return i % 5 < 2 ? (
              <Salt key={i} x={x} y={y} s={7.6} deg={i * 26 + t * 16} opacity={0.94} />
            ) : (
              <Urea key={i} x={x} y={y} r={5.6 + (i % 3) * 1.1} opacity={0.96} />
            );
          })}
        </g>
      );
    // "draw": a film of pale drops gathers on the inner face of the gill wall
    const wall =
      draw > 0
        ? Array.from({ length: 9 }, (_, i) => {
            const a = prog(frame, at((drawAt ?? 0) + i * 0.1), at((drawAt ?? 0) + i * 0.1 + 0.7), easeOut);
            if (a <= 0) return null;
            return (
              <Drop
                key={`w${i}`}
                x={199 - (i % 3) * 4 - 9 * (1 - a)}
                y={-36 + i * 9.6}
                r={5 + rnd("film-r", i) * 4}
                tail={10 + rnd("film-t", i) * 8}
                deg={186}
                opacity={a * (0.6 + 0.3 * rnd("film-o", i))}
              />
            );
          })
        : null;
    return (
      <g>
        <Cutaway
          t={t}
          swim={0.95}
          flow={240 - 40 * pack}
          channelWiden={14}
          channelFill={blood}
          rear={null}
          silt={{ n: 54, speed: 150 }}
          layer={
            <g>
              {cargo}
              <path
                d="M 200 -40 C 196 -12 196 16 199 44"
                fill="none"
                stroke={mix(ANATOMY.liverLit, "#E8F1F4", 0.3)}
                strokeWidth={7}
                strokeLinecap="round"
                opacity={0.26 * draw}
              />
              {wall}
            </g>
          }
        />
      </g>
    );
  };

  // ---- S13 / S14: one channel in section, its cargo running past as the river takes it
  const channel = (macro: boolean) => {
    const half = beat(halfAt, 1.2);
    const salt = beat(saltAt, 1.4);
    const light = beat(lightAt, 1.4);
    const fill = macro && depth === "pale" ? mix(ANATOMY.channel, ANATOMY.cell, 0.08 + 0.14 * light) : blood;
    const keep = grain === "none" ? 0 : grain === "thin" ? 0.86 : 1;
    const ureaGone = 0.58 * half + 0.42 * salt;
    const saltGone = 0.55 * salt;
    // blood runs past in lanes: salt hugs the wall and lags, urea deep in the
    // stream goes fastest. Each mark keeps its own place in the run.
    const lane = (kind: string): number => (kind === "salt" ? 62 : kind === "cell" ? 96 : 124);
    const run = (gx: number, kind: string): number => -140 + wrap2((gx + 140 + t * lane(kind)) / 2200) * 2200;
    return (
      <ChannelPlate t={t} fill={fill} press={half} silt={{ n: 30, speed: 64 }}>
        {CHANNEL_GRAINS.map((g, i) => {
          const rank = KIND_RANK[i] ?? 0;
          if (i / CHANNEL_GRAINS.length >= keep) return null;
          if (g.kind === "urea" && rank < ureaGone) return null;
          if (g.kind === "salt" && rank < saltGone) return null;
          const x = run(g.x, g.kind);
          const wobble = macro ? 6 * Math.sin(t * (0.8 + rnd("cg-w", i) * 0.7) + i) : 0;
          return <GrainMark key={i} g={g} dx={x - g.x} dy={wobble} rot={macro ? t * 34 + i * 12 : 0} />;
        })}
      </ChannelPlate>
    );
  };

  // ---- S15: the channel beside the river, its cargo running to the wall
  const pair = () => {
    const reveal = beat(pairAt, 1.5);
    const marks = Array.from({ length: 34 }, (_, i) => ({
      x: -60 + rnd("pw-x", i) * 880,
      y: 120 + rnd("pw-y", i) * 640,
      kind: i % 3,
    }));
    // the blood travels toward the wall and leaves behind it; the wrap points are
    // off-frame on the left and hidden by the wall on the right.
    const run = (m: (typeof marks)[number]): number => {
      const v = m.kind === 0 ? 196 : m.kind === 1 ? 152 : 244;
      return -300 + wrap2((m.x + 300 + t * v) / 1200) * 1200;
    };
    return (
      <PairPlate t={t} fill={ANATOMY.channel} reveal={reveal} silt={{ n: 20, speed: 58 }}>
        {marks.map((m, i) => {
          const x = run(m);
          return m.kind === 0 ? (
            <Urea key={i} x={x} y={m.y + Math.sin(t * 0.6 + i) * 7} r={19 + rnd("pw-r", i) * 12} opacity={0.9} />
          ) : m.kind === 1 ? (
            <Salt key={i} x={x} y={m.y + Math.sin(t * 0.5 + i) * 6} s={38 + rnd("pw-s", i) * 14} deg={i * 22 + t * 26} />
          ) : (
            <Cell key={i} x={x} y={m.y + Math.sin(t * 0.4 + i) * 8} rx={38 + rnd("pw-c", i) * 20} deg={i * 17 + t * 14} />
          );
        })}
        {reveal > 0
          ? [0, 1, 2].map((i) => (
              <Salt
                key={`rv${i}`}
                x={1180 + i * 250 + Math.sin(t * 0.4 + i) * 8}
                y={360 + i * 190 + Math.sin(t * 0.5 + i * 2) * 10}
                s={40 + i * 4}
                deg={14 + i * 20}
                opacity={reveal * 0.95}
              />
            ))
          : null}
      </PairPlate>
    );
  };

  // ---- S16: one steady red inside the animal while the river around it changes
  const held = () => {
    const settle = beat(settleAt, 1.0);
    const change = beat(handAt, 1.6);
    const stays = beat(stayAt, 0.9);
    return (
      <g>
        <Silt n={26} seed="held-water" t={t} speed={20 + 120 * settle} y0={-120} y1={700} opacity={0.45} />
        <Cutaway
          t={t}
          swim={0.95}
          flow={220}
          rear={null}
          channelFill={blood}
          silt={{ n: 40, speed: 60 + 60 * settle + 40 * change + 10 * stays }}
        />
      </g>
    );
  };

  // ---- S17: cut to the whole animal, the channel lighting up through the body
  const lit = () => {
    const turn = beat(turnAt, 0.7);
    const fill = mix(blood, ANATOMY.cell, 0.26 * turn);
    return <Cutaway t={t} swim={0.95} flow={250} rear={null} accent={turn > 0.45 ? "blood" : null} channelFill={fill} silt={{ n: 46, speed: 170 }} />;
  };

  // ---- S21 / S24: the approved rear organs, framed; one outlet working
  const rear = () => {
    const leave = beat(leaveAt, 1.3);
    const work = beat(workAt, 1.2);
    const kidneyN = 4 + Math.round(3 * leave);
    const rate = 0.48 + 0.14 * leave;
    const saltN = 16 + Math.round(10 * work);
    return (
      <g>
        <Cutaway
          t={t}
          swim={0.45}
          flow={52}
          sea={setup === "gland_mid"}
          rear={{}}
          // Water leaving the vent is drawn behind the animal: it slides out from
          // under the belly wall and falls into open water, so it never crosses a
          // fin or the belly outline.
          outside={
            setup === "kidney_wide" ? (
              <g>
                {[0, 1, 2].map((i) => {
                  const k = wrap2(t * 0.42 + i / 3);
                  const vx = VENT_W[0] - 3 + (rnd("kv-x", i) - 0.5) * 10;
                  const fade = Math.min(1, k / 0.12) * Math.min(1, (1 - k) / 0.12);
                  return (
                    <Drop
                      key={`v${i}`}
                      x={vx}
                      y={VENT_W[1] + swimAt(vx, t) + 6 + k * 130}
                      r={8}
                      tail={18}
                      deg={84}
                      opacity={(0.5 + 0.45 * leave) * fade}
                    />
                  );
                })}
              </g>
            ) : null
          }
        />
        {setup === "kidney_wide" ? (
          <g>
            {Array.from({ length: kidneyN }, (_, i) => {
              const k = wrap2(t * rate + i / kidneyN);
              const p = ductPoint("kidney", 0.08 + 0.9 * k);
              const rise = swimAt(p[0], t);
              return <Drop key={i} x={p[0]} y={p[1] + rise} r={5.6} tail={10} deg={62} opacity={0.9 * (1 - 0.22 * k)} />;
            })}
          </g>
        ) : null}
        {setup === "gland_mid" ? (
          <g>
            {[0, 1, 2, 3, 4, 5].map((i) => {
              const k = wrap2(t * 0.55 + i / 6);
              const p = ductPoint("gland", Math.min(1, k));
              return <Salt key={`d${i}`} x={p[0]} y={p[1]} s={9} deg={i * 24 + k * 30} opacity={0.95} />;
            })}
            {Array.from({ length: saltN }, (_, i) => {
              const k = wrap2(t * 0.42 + i / saltN);
              return (
                <Salt
                  key={i}
                  x={VENT_W[0] + (rnd("gm-x", i) - 0.5) * (22 + 30 * k)}
                  y={VENT_W[1] + 6 + k * 118}
                  s={(11 + rnd("gm-s", i) * 5) * (1 - 0.22 * k)}
                  deg={(rnd("gm-d", i) - 0.5) * 16 + k * 26}
                  opacity={0.95 - 0.55 * k}
                />
              );
            })}
          </g>
        ) : null}
      </g>
    );
  };

  // ---- S22: the kidneys in the cut-away; water in, urea back out
  const kidneyMacro = () => {
    const ret = beat(returnAt, 1.2);
    const since = returnAt ?? 0;
    const back = beat(backAt, 1.0);
    const drops = Array.from({ length: 9 }, (_, i) => {
      const k = (t * 0.5 + i / 9) % 1;
      const start: readonly [number, number] = [-94, channelY(-94) + 3];
      const mouth: readonly [number, number] = [-84, 6];
      if (k < 0.3) {
        const u = k / 0.3;
        return { p: [lerp(start[0], mouth[0], u), lerp(start[1], mouth[1], u)] as const, d: -70 };
      }
      const dk = 0.02 + ((k - 0.3) / 0.7) * 0.94;
      return { p: ductLocal("kidney", dk), d: deg(ductLocal("kidney", dk), ductLocal("kidney", Math.min(1, dk + 0.03))) };
    });
    const urea = Array.from({ length: 8 }, (_, i) => {
      const sx = -140 + rnd("kr-x", i) * 44;
      const start: readonly [number, number] = [sx, -22 + rnd("kr-y", i) * 16];
      const edge: readonly [number, number] = [sx - 8 + (rnd("kr-e", i) - 0.5) * 6, 6];
      const end: readonly [number, number] = [sx - 46, channelY(sx - 46) + 2];
      const k = ret <= 0 ? (t * 0.42 + i / 8) % 1 : wrap2((t - since) * 0.5 + i / 8);
      const p =
        k < 0.55
          ? ([lerp(start[0], edge[0], k / 0.55), lerp(start[1], edge[1], k / 0.55)] as const)
          : ([lerp(edge[0], end[0], (k - 0.55) / 0.45), lerp(edge[1], end[1], (k - 0.55) / 0.45)] as const);
      return { p, r: 3.8 + rnd("kr-r", i) * 0.9, o: ret <= 0 ? 0.75 : 0.55 + 0.45 * Math.min(1, ret * 1.4) };
    });
    return (
      <Cutaway
        t={t}
        swim={0.5}
        flow={60}
        rear={{}}
        layer={
          <g>
            {urea.map((u, i) => (
              <Urea key={`u${i}`} x={u.p[0]} y={u.p[1]} r={u.r} opacity={u.o} />
            ))}
            {drops.map((d, i) => (
              <Drop key={`d${i}`} x={d.p[0]} y={d.p[1]} r={3.6} tail={7} deg={d.d} opacity={0.55 + 0.35 * back} />
            ))}
          </g>
        }
      />
    );
  };

  // ---- S23: the vent; separate drops, a few then many
  const vent = () => {
    const trickle = beat(trickleAt, 0.8);
    const stream = beat(streamAt, 1.0);
    const n = Math.round(10 + 18 * stream);
    const span = 130 + 160 * stream;
    return (
      <g>
        <Cutaway t={t} swim={0.5} flow={56} rear={{}} />
        <Silt n={10} seed="vent-water" t={t} speed={30} y0={640} y1={960} opacity={0.3} />
        {Array.from({ length: n }, (_, i) => {
          const ph = wrap2(phaseAt(t, 0.5, 0.78, 0, 1.2) + i / n);
          const spread = 12 + 34 * stream;
          return (
            <Drop
              key={i}
              x={VENT_W[0] + (rnd("vn-x", i) - 0.5) * spread + ph * 10}
              y={VENT_W[1] + 8 + ph * span}
              r={5.2 + rnd("vn-r", i) * 3.4}
              tail={10 + rnd("vn-t", i) * 8}
              deg={88 + (rnd("vn-d", i) - 0.5) * 12}
              opacity={(0.4 + 0.6 * trickle) * (0.85 - 0.3 * ph)}
            />
          );
        })}
      </g>
    );
  };

  // ---- S26 / S27: the two tubes side by side, their streams swapping
  const tubes = () => {
    const fall = beat(fallAt, 1.4);
    const climb = beat(climbAt, 1.4);
    const take = beat(takeAt, 1.1);
    const down = beat(downAt, 1.3);
    const closing = setup === "duct_wide";
    const kidneyW = closing ? 16 + 6 * take : 7 + 11 * climb;
    const glandW = closing ? lerp(14, 4, down) : 15 - 8 * fall;
    const glandOpen = closing ? Math.max(0, 1 - 1.3 * down) : 1;
    const saltN = closing ? 4 : Math.max(1, Math.round(lerp(10, 2, fall)));
    const dropN = closing ? 5 : 3 + Math.round(4 * climb);
    const saltRate = closing ? 0.4 * (1 - 0.7 * down) : 0.46 * (1 - 0.72 * fall);
    return (
      <Cutaway
        t={t}
        swim={0.5}
        flow={58}
        rear={{ kidneyW, glandW, glandOpen, glandDim: closing ? 0.7 * down : 0 }}
        layer={
          <g>
            {Array.from({ length: saltN }, (_, i) => {
              const k = wrap2(t * saltRate + i / saltN);
              const p = ductLocal("gland", k);
              const off = (rnd("gs-o", i) - 0.5) * 3;
              return <Salt key={`s${i}`} x={p[0] + off} y={p[1] + off} s={4.6} deg={i * 26 + k * 40} opacity={0.95 - 0.3 * k} />;
            })}
            {Array.from({ length: dropN }, (_, i) => {
              const k = wrap2(t * (0.4 + 0.35 * climb) + i / dropN);
              const p = ductLocal("kidney", k);
              const off = (rnd("kd-o", i) - 0.5) * 5;
              const r = closing ? 3.2 : lerp(2.6, 3.8, climb);
              return <Drop key={`k${i}`} x={p[0]} y={p[1] + off} r={r} tail={r * 1.4} deg={deg(p, ductLocal("kidney", Math.min(1, k + 0.04)))} opacity={0.95} />;
            })}
          </g>
        }
      />
    );
  };

  const plate = () => {
    switch (setup) {
      case "body_wide":
        return body();
      case "channel_mid":
        return channel(false);
      case "blood_macro":
        return channel(true);
      case "pair_wide":
        return pair();
      case "dial_mid":
        return held();
      case "dial_shark":
        return lit();
      case "kidney_wide":
      case "gland_mid":
        return rear();
      case "kidney_macro":
        return kidneyMacro();
      case "stream_mid":
        return vent();
      case "outlets":
      case "duct_wide":
        return tubes();
    }
  };

  // S12 opens on the whole animal, then commits to the gill-side half of the
  // cavity: the wall the cargo is being drawn toward. Every other setup keeps
  // the small steady push it had.
  const to =
    setup === "body_wide"
      ? { cx: 1236, cy: 540, zoom: 1.42 }
      : { ...shot, zoom: shot.zoom * (shot.zoom >= 3 ? 1.02 : 1.04) };

  return (
    <WideStage bg={RIVER.mudDark}>
      <Camera from={shot} to={to} at={0} dur={Math.max(1.4, durationInFrames / fps)} bleed={120} seed={`body-${setup}`}>
        {plate()}
      </Camera>
    </WideStage>
  );
};
