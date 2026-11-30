import React from "react";
import { Beam } from "../../Beam";
import { Chimney, Crustacean, Fangtooth, Grenadier, Jelly, Lanternfish, Loosejaw, Squid, VentShrimp } from "../../Creatures";
import { FlashlightDisc } from "../../FlashlightDisc";
import { GlowMap } from "../../GlowMap";
import { Label } from "../../Label";
import { ReactionBubble, type ReactionBubbleProps } from "../../ReactionBubble";
import { Stage, camera } from "../../Stage";
import { tokens } from "../../tokens";
import { useTokens } from "../../PaletteContext";
import { Vision } from "../../Vision";
import { Window } from "../../Window";
import { easeInOut, easePop, keys, lerp, polar, prog, rnd } from "../../util";
import type { CastEnv, CastTopicPresets } from "../types";

/** Bioluminescent dots that blink on seeded cycles, plus some ring pulses. True blue; Vision decides how it is seen. */
const Sparks: React.FC<{ frame: number; seed: string; count?: number; fade?: number; area?: [number, number, number, number] }> = ({
  frame,
  seed,
  count = 60,
  fade = 1,
  area = [0, 200, 1080, 1500],
}) => {
  const c = useTokens();
  return (
    <g opacity={fade}>
      {Array.from({ length: count }, (_, i) => {
        const period = 38 + Math.floor(rnd(seed, i * 4 + 1) * 70);
        const phase = Math.floor(rnd(seed, i * 4 + 2) * period);
        const k = ((frame + phase) % period) / period;
        const on = k < 0.5 ? Math.sin((k / 0.5) * Math.PI) : 0;
        const x = area[0] + rnd(seed, i * 4) * (area[2] - area[0]);
        const y = area[1] + rnd(seed, i * 4 + 3) * (area[3] - area[1]);
        const big = i % 4 === 0;
        return (
          <g key={i} opacity={on}>
            <circle cx={x} cy={y} r={(big ? 90 : 46) * (0.6 + on * 0.4)} fill={c.bio} opacity={0.34} />
            <circle cx={x} cy={y} r={big ? 28 : 16} fill={c.bioLight} />
            {big ? <circle cx={x} cy={y} r={24 + 90 * k} fill="none" stroke={c.bio} strokeWidth={4} opacity={0.7 - k} /> : null}
          </g>
        );
      })}
    </g>
  );
};

/** Big dark flakes drifting in the foreground, drawn over a window's rim to make depth. */
const Foreground: React.FC<{ frame: number; items: { x: number; y: number; r: number; v: number }[] }> = ({ frame, items }) => (
  <g>
    {items.map((f, i) => (
      <g key={i} transform={`translate(${f.x + Math.sin(frame * 0.02 * f.v + i) * 14} ${f.y + frame * 0.35 * f.v})`}>
        <circle cx={0} cy={0} r={f.r} fill="#080D24" />
        <circle cx={f.r * 0.55} cy={-f.r * 0.3} r={f.r * 0.6} fill="#080D24" />
        <circle cx={-f.r * 0.5} cy={f.r * 0.45} r={f.r * 0.5} fill="#080D24" />
        <path d={`M ${-f.r} 0 A ${f.r} ${f.r} 0 0 1 0 ${-f.r}`} fill="none" stroke="#27408A" strokeWidth={5} strokeLinecap="round" />
      </g>
    ))}
  </g>
);

const Big: React.FC<{ text: string; frame: number; y?: number; size?: number }> = ({ text, frame, y = 330, size = 92 }) => (
  <Label text={text} x={540} y={y} size={size} anchor="middle" progress={prog(frame, 6, 22)} />
);

/** Pop-bursts of bioluminescence at given scene-local seconds: a bright core, a fading halo and one expanding ring each. */
const Bursts: React.FC<{ frame: number; fps: number; seed: string; at: number[]; area: [number, number, number, number] }> = ({ frame, fps, seed, at, area }) => {
  const c = useTokens();
  return (
    <g>
      {at.flatMap((t0, bi) =>
        Array.from({ length: 5 }, (_, j) => {
          const f0 = Math.round(t0 * fps) + j * 2;
          const k = (frame - f0) / 16;
          if (k < 0 || k > 1) return null;
          const x = area[0] + rnd(seed + bi, j * 2) * (area[2] - area[0]);
          const y = area[1] + rnd(seed + bi, j * 2 + 1) * (area[3] - area[1]);
          const pop = k < 0.25 ? k / 0.25 : 1 - (k - 0.25) / 0.75;
          return (
            <g key={`${bi}-${j}`}>
              <circle cx={x} cy={y} r={110 * pop} fill={c.bio} opacity={0.4 * pop} />
              <circle cx={x} cy={y} r={18 * pop + 4} fill={c.bioLight} />
              <circle cx={x} cy={y} r={20 + 110 * k} fill="none" stroke={c.bio} strokeWidth={5} opacity={0.8 * (1 - k)} />
            </g>
          );
        }),
      )}
    </g>
  );
};

/** The pilot's ten animal-view scenes, moved out of templates/CreatureView.tsx verbatim. */
export const presets: CastTopicPresets = {
  sparks: {
    render: ({ sceneId, frame, fps, end, u, lid, sh, c, bubble }: CastEnv) => {
      const t = frame / fps;
      const blink = 1 - 0.92 * Math.max(0, 1 - Math.abs(frame - Math.round(1.7 * fps)) / 4);
      const z = lerp(1, 1.09, easeInOut(u));
      const GROUND = { blue: "#0A1433" };
      return (
        <Stage shake={sh} bg={c.abyss}>
          <Window
            shape={{ kind: "circle", cx: 540, cy: 980, r: 500 }}
            ground={GROUND.blue}
            open={Math.max(0.03, lid) * blink}
            foreground={<Foreground frame={frame} items={[{ x: 110, y: 1330, r: 120, v: 1 }, { x: 990, y: 560, r: 90, v: 0.8 }, { x: 930, y: 1430, r: 140, v: 1.2 }]} />}
          >
            <g transform={camera(z, 540, 980, lerp(0, -26, u), 0)}>
              <Vision kind="blue">
                <Sparks frame={frame} seed={sceneId} area={[60, 480, 1020, 1480]} count={34} />
                <Bursts frame={frame} fps={fps} seed="burst" at={[0.9, 1.6, 2.3, 3.0, 3.7]} area={[160, 560, 920, 1380]} />
                {/* the animals behind the flashes: each appears on its burst */}
                <Jelly x={300 + Math.sin(t * 0.9) * 14} y={760 + Math.sin(t * 1.3) * 22} scale={0.62} pulse={Math.sin(t * 3)} opacity={prog(frame, Math.round(0.9 * fps), Math.round(0.9 * fps) + 8)} />
                <Lanternfish x={lerp(1350, -350, easeInOut(prog(frame, Math.round(1.6 * fps), end)))} y={1160 + Math.sin(t * 2) * 14} scale={0.85} flip lit={0.25} />
                <g opacity={prog(frame, Math.round(2.3 * fps), Math.round(2.3 * fps) + 8)}><Squid x={800 + Math.sin(t * 0.8) * 20} y={650 + Math.sin(t * 1.1) * 18} scale={0.62} flip arms={Math.sin(t * 2.5)} /></g>
                {[[0.9, 300, 760], [1.6, 760, 1160], [2.3, 800, 650]].map(([t0, bx, by], i) => {
                  const k = (frame - Math.round((t0 as number) * fps)) / 14;
                  return k >= 0 && k <= 1 ? <circle key={i} cx={bx as number} cy={by as number} r={40 + 180 * k} fill="none" stroke={c.bioLight} strokeWidth={8} opacity={1 - k} /> : null;
                })}
                <FlashlightDisc x={700} y={1250} r={22 + 3 * Math.sin(t * 2)} rays arm={false} />
              </Vision>
            </g>
          </Window>
          {bubble}
        </Stage>
      );
    },
  },

  star_grows: {
    render: ({ frame, fps, end, u, sh, c, text }: CastEnv) => {
      const g = prog(frame, 4, end, easeInOut);
      const wr = lerp(500, 1500, prog(frame, 0, Math.round(end * 0.7), easeInOut));
      const GROUND = { blue: "#0A1433" };
      return (
        <Stage shake={sh} bg={c.abyss}>
          <Window shape={wr > 1400 ? { kind: "full" } : { kind: "circle", cx: 540, cy: lerp(980, 900, g), r: wr }} ground={GROUND.blue}>
            <g transform={camera(lerp(1, 1.06, u), 540, 900)}>
              <Vision kind="blue">
                <Sparks frame={frame} seed="sparks" fade={1 - 0.8 * g} area={[0, 300, 1080, 1500]} />
                <FlashlightDisc x={lerp(700, 540, g)} y={lerp(1250, 900, g)} r={lerp(22, 380, g)} rays arm spin={(frame / fps) * 30} />
              </Vision>
            </g>
            <rect x={0} y={0} width={1080} height={1920} fill={c.bio} opacity={0.16 * g} />
          </Window>
          {text ? <Big text={text} frame={frame} y={300} /> : null}
        </Stage>
      );
    },
  },

  fish_flee: {
    render: ({ frame, fps, end, u, sh, c, beats, bubble }: CastEnv) => {
      const t = frame / fps;
      const startle = Math.round(beats.startleAt * fps);
      const fled = frame >= startle;
      const k = prog(frame, startle, end, (x) => x * x);
      const wind = fled ? 0 : prog(frame, startle - 5, startle, (x) => x); // anticipation: recoil toward the light before bolting
      const fx = fled ? lerp(250, -520, k) : 250 + Math.sin(t * 3) * 5 + wind * 26;
      const fy = (fled ? lerp(1180, 1350, k) : 1180) + Math.sin(t * 2) * 4;
      const GROUND = { blue: "#0A1433" };
      return (
        <Stage shake={sh} bg={c.abyss}>
          <Window shape={{ kind: "full" }} ground={GROUND.blue}>
            <g transform={camera(lerp(1, 1.07, u), 700, 800)}>
              <Vision kind="blue">
                <Sparks frame={frame} seed="sparks" count={14} fade={0.5} />
                <FlashlightDisc x={920} y={540} r={140 + (fled ? 10 : 0)} rays arm spin={t * 30} />
                <Fangtooth x={fx} y={fy + 30} scale={1.15} flip={fled} lit={0.9} tail={Math.sin(frame * (fled ? 1.1 : 0.25)) * (fled ? 18 : 6)} jaw={fled ? 20 : 8} pupil={fled ? 0.5 : 0.8} />
              </Vision>
            </g>
            {fled && frame < startle + 9
              ? [-34, 0, 34].map((a) => {
                  const [x1, y1] = polar(300, 1120, 230, a - 90);
                  const [x2, y2] = polar(300, 1120, 310 + (frame - startle) * 9, a - 90);
                  return <line key={a} x1={x1} y1={y1} x2={x2} y2={y2} stroke={c.sun} strokeWidth={10} strokeLinecap="round" />;
                })
              : null}
          </Window>
          {bubble}
        </Stage>
      );
    },
  },

  grenadier: {
    render: ({ frame, fps, u, sh, c, beats, bubble }: CastEnv) => {
      const t = frame / fps;
      const z = lerp(1, 1.1, easeInOut(u));
      const blinkF = Math.round(beats.blinkAt * fps);
      const lidK = 0.55 + 0.45 * Math.max(0, 1 - Math.abs(frame - blinkF - 4) / 4) * (frame >= blinkF && frame <= blinkF + 8 ? 1 : 0);
      const fin = Math.sin(prog(frame, Math.round(1.8 * fps), Math.round(2.1 * fps), (x) => x) * Math.PI) * 9;
      const gx = lerp(400, 540, easeInOut(u));
      const GROUND = { blue: "#0A1433" };
      return (
        <Stage shake={sh} bg={c.abyss}>
          <Window shape={{ kind: "ellipse", cx: 540, cy: 1000, rx: 520, ry: 600 }} ground={GROUND.blue}>
            <g transform={camera(z, 540, 980)}>
              <Vision kind="blue">
                <Sparks frame={frame} seed="sparks" count={12} fade={0.4} />
                <FlashlightDisc x={800} y={640} r={150} rays arm={false} spin={t * 28} />
                <g transform={`rotate(${fin} ${gx} 1100)`}>
                  <Grenadier x={gx + Math.sin(t * 1.2) * 6} y={1130 + Math.sin(t * 1.7) * 8} scale={1.55} lit={0.8} lid={lidK} />
                </g>
              </Vision>
            </g>
          </Window>
          {bubble}
        </Stage>
      );
    },
  },

  shrimp_swarm: {
    render: ({ frame, fps, u, sh, text }: CastEnv) => {
      const t = frame / fps;
      const gl = prog(frame, Math.round(0.3 * fps), Math.round(1.3 * fps), easeInOut);
      const recoil = prog(frame, Math.round(0.35 * fps), Math.round(0.8 * fps), (x) => 1 - Math.pow(1 - x, 3));
      const spots: { x: number; y: number; s: number; f: boolean }[] = [
        { x: 470, y: 1090, s: 1.0, f: false },
        { x: 720, y: 880, s: 0.62, f: true },
        { x: 330, y: 830, s: 0.58, f: false },
        { x: 790, y: 1230, s: 0.72, f: true },
        { x: 250, y: 1270, s: 0.6, f: false },
        { x: 620, y: 640, s: 0.5, f: true },
        { x: 430, y: 560, s: 0.46, f: false },
        { x: 850, y: 700, s: 0.44, f: true },
        { x: 210, y: 1000, s: 0.46, f: false },
        { x: 560, y: 1340, s: 0.5, f: true },
      ];
      const light: [number, number] = [880, 430];
      const GROUND = { dim: "#070B1E" };
      return (
        <Stage shake={sh} bg={GROUND.dim}>
          <g transform={camera(lerp(1, 1.08, easeInOut(u)), 540, 1000, lerp(0, -20, u), 0)}>
            <Chimney x={540} y={1700} height={1450} scale={1.7} />
            <FlashlightDisc x={880} y={430} r={70 * gl} rays={gl > 0.2} arm={false} level={gl} spin={t * 32} />
            {spots.map((s, i) => {
              // every shrimp scuttles on its own rhythm, recoils from the light as it arrives, turns to face it and flares in sequence
              const away = Math.atan2(s.y - light[1], s.x - light[0]);
              const rx = Math.cos(away) * -42 * recoil * -1;
              const ry = Math.sin(away) * -42 * recoil * -1;
              const toward = (Math.atan2(light[1] - s.y, light[0] - s.x) * 180) / Math.PI;
              const tilt = (s.f ? -1 : 1) * Math.max(-18, Math.min(18, (s.f ? 180 - Math.abs(toward) : toward) * 0.2)) * gl;
              const fl = prog(frame, Math.round(0.9 * fps) + i * 2, Math.round(0.9 * fps) + i * 2 + 10, easePop);
              return (
                <VentShrimp
                  key={i}
                  x={s.x + rx + Math.sin(t * (1.3 + i * 0.17) + i) * 10 + Math.sin(t * 7 + i * 2) * 2}
                  y={s.y + ry + Math.cos(t * (1.1 + i * 0.13) + i) * 8}
                  scale={s.s}
                  flip={s.f}
                  flare={fl}
                  lit={0.6 * gl}
                  wiggle={t * 11 + i * 1.7}
                  rot={tilt + Math.sin(t * 2.2 + i) * 3}
                  sway={Math.sin(t * 4 + i * 1.3) * 7}
                />
              );
            })}
          </g>
          {text ? <Label text={text} x={tokens.safe.left} y={330} size={64} progress={prog(frame, 6, 22)} /> : null}
        </Stage>
      );
    },
  },

  shrimp_vision: {
    tremor: 6,
    render: ({ frame, fps, sh, c, beats, text }: CastEnv) => {
      const t = frame / fps;
      const f0 = Math.round(beats.flashAt * fps);
      const pre = frame < f0;
      const lvl = pre ? lerp(0.5, 1.05, easeInOut(prog(frame, 0, f0))) : 0.3;
      const sinceFlash = frame - f0;
      const burst = sinceFlash >= 0 && sinceFlash < 3;
      const dark = sinceFlash >= 3 && sinceFlash < 7;
      const after = sinceFlash >= 7 ? Math.min(1, (sinceFlash - 7) / 24) : 0;
      const over = pre ? prog(frame, f0 - 8, f0) : 0; // the shrimp silhouettes blow out just before the burst
      return (
        <Stage shake={sh} bg="#0E1A48">
          <GlowMap
            level={dark ? 0 : lvl}
            blobs={[
              { x: 760, y: 760, rx: 900, ry: 560, rot: -20, weight: 1 },
              { x: 240, y: 1380, rx: 480, ry: 260, rot: 12, weight: 0.5 },
              { x: 560, y: 1150, rx: 360, ry: 200, rot: -6, weight: 0.4 },
            ]}
          />
          {!dark ? (
            <g opacity={pre ? 0.95 : 0.35}>
              <VentShrimp x={700} y={820} scale={0.9} flip flare={1} lit={1} wiggle={t * 9} sway={Math.sin(t * 5) * 6} />
              <VentShrimp x={420} y={1040} scale={0.65} flare={1} lit={1} wiggle={t * 8 + 2} sway={Math.sin(t * 4) * 6} />
              <VentShrimp x={880} y={1150} scale={0.5} flip flare={1} lit={1} wiggle={t * 10 + 4} />
            </g>
          ) : null}
          <rect x={0} y={0} width={1080} height={1920} fill="#FFFFFF" opacity={0.55 * over} />
          {burst ? (
            <g>
              <rect x={0} y={0} width={1080} height={1920} fill="#FFF4D6" opacity={0.88} />
              {[0, 1, 2].map((i) => (
                <circle key={i} cx={760} cy={760} r={120 + sinceFlash * 260 + i * 140} fill="none" stroke="#FFFFFF" strokeWidth={34 - i * 8} opacity={0.9 - i * 0.2} />
              ))}
            </g>
          ) : null}
          {dark ? <rect x={0} y={0} width={1080} height={1920} fill="#03050E" /> : null}
          {sinceFlash >= 7
            ? [0, 1, 2, 3].map((i) => {
                const k = Math.min(1, after + 0 - i * 0.12);
                if (k <= 0) return null;
                return <circle key={i} cx={760} cy={760} r={150 + k * 800} fill="none" stroke={i % 2 ? c.bio : c.bioLight} strokeWidth={16 - i * 3} opacity={(1 - k) * 0.7} />;
              })
            : null}
          {text ? <Label text={text} x={540} y={330} size={84} anchor="middle" progress={prog(frame, 6, 20)} color="#FFFFFF" /> : null}
        </Stage>
      );
    },
  },

  ghost_beam: {
    render: ({ frame, fps, u, sh, c }: CastEnv) => {
      const t = frame / fps;
      const fx = lerp(1250, -400, u);
      const GROUND = { blue: "#0A1433" };
      return (
        <Stage shake={sh} bg={c.abyss}>
          <Window shape={{ kind: "rrect", x: 120, y: 480, w: 840, h: 1000, rx: 100 }} ground={GROUND.blue}>
            <g transform={camera(lerp(1, 1.06, u), 540, 980)}>
              <Vision kind="blue">
                <Sparks frame={frame} seed="sparks" area={[130, 490, 950, 1470]} />
                <Lanternfish x={fx} y={900 + Math.sin(t * 2) * 12} scale={1.35} flip lit={0.3} tail={Math.sin(frame * 0.3) * 9} />
              </Vision>
              <Beam x={860} y={1380} aim={-26 + 5 * Math.sin(t * 2)} spread={20} range={1100} mode="red" ghost />
            </g>
          </Window>
        </Stage>
      );
    },
  },

  loosejaw_reveal: {
    render: ({ frame, fps, u, sh, bubble }: CastEnv) => {
      const t = frame / fps;
      const organ = prog(frame, 2, 14);
      const px = lerp(1080, 760, easeInOut(u));
      const s = 1.9;
      const org: [number, number] = [px - 138 * s, 1240 + 22 * s];
      return (
        <Stage shake={sh} bg="#05070F">
          <g transform={camera(lerp(1, 1.05, u), 540, 1200)}>
            <Beam x={org[0]} y={org[1]} aim={-84 + 8 * Math.sin(t * 2.4)} spread={13} range={900} mode="red" intensity={organ} />
            <Loosejaw x={px} y={1240 + Math.sin(t * 2.2) * 10} scale={s} flip lit={0.9} jaw={8 + 4 * Math.sin(t * 3)} organ={organ} />
          </g>
          {bubble}
        </Stage>
      );
    },
  },

  loosejaw_dual: {
    render: ({ frame, fps, u, sh, c, text }: CastEnv) => {
      const t = frame / fps;
      const s = 1.9;
      const jx = 380 + Math.sin(t * 0.9) * 14;
      const org: [number, number] = [jx + 138 * s, 1190 + 22 * s];
      const aim = 88 + 26 * Math.sin(t * 2.4);
      const fishX = lerp(-250, 1330, easeInOut(u));
      const scene2 = (
        <>
          <Sparks frame={frame} seed="sparks" count={40} area={[0, 200, 1080, 900]} />
          <Lanternfish x={fishX} y={640 + Math.sin(t * 2) * 10} scale={0.9} lit={0.3} />
          <Beam x={org[0]} y={org[1]} aim={aim} spread={14} range={760} mode="red" />
          <Crustacean x={960 + Math.sin(t * 2) * 8} y={1190 + Math.sin(t * 3) * 6} scale={1.2} wiggle={t * 6} tone="#C58A98" />
          <Loosejaw x={jx} y={1190} scale={s} lit={0.9} jaw={7 + 3 * Math.sin(t * 2)} />
        </>
      );
      const seamA = "M 0 0 L 1080 0 L 1080 640 L 0 940 Z";
      const seamB = "M 0 940 L 1080 640 L 1080 1920 L 0 1920 Z";
      const GROUND = { blue: "#0A1433", red: c.redGround };
      return (
        <Stage shake={sh} bg={c.abyss}>
          <clipPath id="dualA">
            <path d={seamA} />
          </clipPath>
          <clipPath id="dualB">
            <path d={seamB} />
          </clipPath>
          <g transform={camera(lerp(1, 1.14, u), 540, 900, Math.sin(t * 1.3) * 18, 0)}>
            <g clipPath="url(#dualA)">
              <rect width={1080} height={1920} fill={GROUND.blue} />
              <Vision kind="blue">{scene2}</Vision>
            </g>
            <g clipPath="url(#dualB)">
              <rect width={1080} height={1920} fill={GROUND.red} />
              <Vision kind="red">{scene2}</Vision>
            </g>
            <line x1={0} y1={940} x2={1080} y2={640} stroke={c.sun} strokeWidth={8} strokeLinecap="round" />
          </g>
          {text ? <Label text={text} x={540} y={600} size={68} anchor="middle" progress={prog(frame, 6, 22)} /> : null}
        </Stage>
      );
    },
  },

  loosejaw_strike: {
    tremor: 6,
    render: ({ frame, fps, durationInFrames, u, sh, beats }: CastEnv) => {
      const t = frame / fps;
      const s = 2.4;
      const jx = lerp(100, 300, easeInOut(u));
      const org: [number, number] = [jx + 138 * s, 1120 + 22 * s];
      const dur = durationInFrames / fps;
      const jaw = keys(t, [[0, 6], [Math.max(0.2, beats.snapAt - 1.5), 6], [Math.max(0.5, beats.snapAt - 1.1), 48], [beats.snapAt, 50], [beats.snapAt + 0.1, 3], [dur + 1, 3]], (x: number) => x);
      const eaten = t >= beats.snapAt + 0.05;
      const punch = 1 + 0.05 * Math.max(0, 1 - Math.abs(t - (beats.snapAt + 0.08)) / 0.12);
      const z = lerp(1, 1.3, u) * punch;
      const GROUND = { red: "#14060B" };
      return (
        <Stage shake={sh} bg={GROUND.red}>
          <g transform={camera(z, 700, 1100)}>
            <Vision kind="red">
              <Beam x={org[0]} y={org[1]} aim={90 + 16 * Math.sin(t * 3)} spread={12} range={900} mode="red" />
              {!eaten ? <Crustacean x={900 - lerp(0, 40, u)} y={1160 + Math.sin(t * 3) * 6} scale={1.5} wiggle={t * 6} tone="#C58A98" /> : null}
              <Loosejaw x={jx} y={1120} scale={s} lit={0.9} jaw={jaw} />
            </Vision>
          </g>
        </Stage>
      );
    },
  },
};

// Re-exported so the generic template can build reaction bubbles with the same types.
export type { ReactionBubbleProps };
export { ReactionBubble };
