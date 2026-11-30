import React, { useId } from "react";
import { useCurrentFrame } from "remotion";
import { useTokens } from "../../PaletteContext";
import { cleanId, rnd } from "../../util";
import { mix, smooth, warp, waveAt } from "./path";
import { SharkRig, bodyAt } from "./SharkRig";
import { ANATOMY } from "./tone";

export type SharkOrgan = "gill" | "liver" | "kidney" | "rectal" | "blood";

export type SharkCutawayProps = {
  x: number;
  y: number;
  /** 1 = a ~945 px animal. The cutaway fills most of a 1920x1080 frame at 1.6. */
  scale?: number;
  /** One organ carries the accent: a hard sun outline plus one lit step. */
  highlight?: SharkOrgan | null;
  /** Optional flat colour laid over the blood channel, replacing its grain. */
  channelFill?: string;
  /** Optional content clipped inside the blood channel, in this drawing's units. */
  channelLayer?: React.ReactNode;
  /** Optional content drawn in this drawing's units, clipped to the body. */
  layer?: React.ReactNode;
  /** Keep the approved rear organs (kidneys, gland, vent). Off when a kit overlay draws them. */
  legacyRear?: boolean;
  /** Extra blood-channel width in this drawing's units. 0 = the approved outline. */
  channelWiden?: number;
  /** Swim wave amplitude 0..1, shared with the body outline. 0 = the approved still. */
  swim?: number;
  /** Blood moving through the channel, in this drawing's units per second. 0 = still grain. */
  flow?: number;
  /** Seconds for the flow to ease to rest: the blood running itself down. 0 = steady flow. */
  slow?: number;
};

/** The opened flank: an inset of the body outline, behind the gills to the peduncle. */
const CAVITY_PTS = [
  [206, -74],
  [170, -84],
  [120, -88],
  [60, -88],
  [0, -84],
  [-60, -76],
  [-120, -63],
  [-180, -50],
  [-230, -40],
  [-258, -30],
  [-264, -14],
  [-256, 2],
  [-220, 8],
  [-170, 18],
  [-110, 30],
  [-50, 42],
  [10, 52],
  [70, 58],
  [130, 58],
  [180, 48],
  [206, 24],
] as const;

/** Blood: one continuous channel through the cavity, thick enough to carry grain. */
const CHANNEL_PTS = [
  [198, 12],
  [164, 30],
  [122, 42],
  [72, 46],
  [20, 46],
  [-30, 44],
  [-80, 38],
  [-130, 28],
  [-180, 16],
  [-226, 6],
  [-232, -8],
  [-186, -14],
  [-136, -2],
  [-86, 8],
  [-36, 16],
  [14, 22],
  [64, 26],
  [114, 28],
  [158, 24],
  [194, 8],
] as const;

/** The liver: large, smooth, filling the front-to-middle of the belly. */
const LIVER_PTS = [
  [202, -4],
  [200, -24],
  [186, -36],
  [164, -40],
  [138, -38],
  [110, -30],
  [84, -18],
  [60, -2],
  [44, 16],
  [34, 34],
  [40, 50],
  [60, 58],
  [92, 60],
  [126, 56],
  [158, 48],
  [184, 34],
  [198, 14],
] as const;
/** The liver's upper edge, where the accent light sits. */
const LIVER_RIM = "M 202 -4 C 202 -28 180 -40 150 -38 C 118 -34 86 -16 62 4 C 46 18 36 36 40 48";

/** The liver's pipe into the channel, with grain at its mouth. */
const LIVER_PIPE = "M 48 42 C 36 46 26 48 16 50";
const PIPE_MOUTH: readonly (readonly [number, number])[] = [
  [12, 49],
  [16, 53],
  [8, 52],
];

/** Two kidneys: long flat strips along the spine, rear half, one step apart. */
const KIDNEY_1 = [
  [-34, -58],
  [-72, -60],
  [-110, -56],
  [-148, -48],
  [-186, -40],
  [-222, -32],
  [-244, -27],
  [-244, -13],
  [-210, -22],
  [-172, -30],
  [-134, -38],
  [-96, -46],
  [-60, -50],
  [-36, -47],
] as const;
const KIDNEY_2 = [
  [-30, -40],
  [-68, -42],
  [-106, -38],
  [-144, -30],
  [-182, -22],
  [-218, -14],
  [-240, -9],
  [-240, 3],
  [-206, -6],
  [-168, -14],
  [-130, -22],
  [-92, -30],
  [-56, -33],
  [-32, -30],
] as const;

/** The kidney's tube to the vent, and the vent itself on the belly wall. */
const KIDNEY_TUBE = "M -238 -14 C -240 -4 -237 4 -232 14";
const VENT = { x: -232, y: 23 } as const;

/** Rectal gland: a small pale finger at the rear of the cavity, near the gut end. */
const GLAND_PTS = [
  [-186, -14],
  [-200, -16],
  [-214, -9],
  [-228, 2],
  [-234, 14],
  [-222, 18],
  [-208, 10],
  [-194, 2],
] as const;
/** Its short duct down to the same vent. */
const GLAND_DUCT = "M -230 14 C -233 18 -234 20 -234 22";

/** One red arch where the gill wall was opened. No ticks, no hardware. */
const GILL_ARCH = "M 200 -66 C 189 -40 189 -12 201 12";

/** Vertebral line: the spine the kidneys sit against. */
const SPINE = "M 204 -76 C 120 -90 20 -88 -80 -72 C -150 -60 -210 -46 -252 -36";

/** Two grain shapes in the blood: round dots (urea) and small squares (salt). */
const GRAINS: readonly { x: number; y: number; s: number; sq: boolean }[] = Array.from({ length: 72 }, (_, i) => {
  const t = i / 71;
  return {
    x: 186 - 410 * t + (rnd("cut-gx", i) - 0.5) * 26,
    y: 34 - 26 * t + (rnd("cut-gy", i) - 0.5) * 30,
    s: 3 + rnd("cut-gs", i) * 5,
    sq: i % 5 < 2,
  };
});

/** One edge of the channel band at a given x: linear between the drawn points. */
const edgeAt = (pts: readonly (readonly [number, number])[], x: number, from: number, to: number): number => {
  for (let i = from; i < to; i += 1) {
    const a = pts[i];
    const b = pts[i + 1];
    if (!a || !b) continue;
    const [x0, y0] = a;
    const [x1, y1] = b;
    if (x >= Math.min(x0, x1) && x <= Math.max(x0, x1)) {
      const k = (x - x0) / (x1 - x0 || 1);
      return y0 + (y1 - y0) * k;
    }
  }
  return pts[from]?.[1] ?? 0;
};

/** The channel's upper and lower y at x, so cargo rides inside the band as it travels. */
const bandAt = (x: number): readonly [number, number] => {
  const a = edgeAt(CHANNEL_PTS, x, 0, 9);
  const b = edgeAt(CHANNEL_PTS, x, 10, 19);
  return a > b ? [a, b] : [b, a];
};

/** The channel's drawn length, in this drawing's units. */
const CHANNEL_SPAN = 410;

/** The approved grains, carried along the channel: the plate's own count, size
 *  and spacing. Each keeps the height it has in the plate, measured against the
 *  band at its own x, so the stream stays inside the channel and never gains
 *  marks the plate does not show. */
const FLOW_MARKS = GRAINS.map((g) => {
  const [hi, lo] = bandAt(g.x);
  const half = Math.max(0.8, (hi - lo) / 2);
  return {
    u: (186 - g.x) / CHANNEL_SPAN,
    s: g.s,
    sq: g.sq,
    off: Math.max(-3, Math.min(3, (g.y - (hi + lo) / 2) / half)),
  };
});

/** Move a path string's points by the swim wave, keeping its curve instructions. */
const warpD = (d: string, t: number, amp: number): string => {
  if (amp <= 0) return d;
  const out: string[] = [];
  let x0: number | null = null;
  for (const token of d.split(" ")) {
    const n = Number(token);
    if (token === "" || !Number.isFinite(n)) {
      out.push(token);
      x0 = null;
      continue;
    }
    if (x0 === null) {
      x0 = n;
      continue;
    }
    out.push(`${x0} ${(n + waveAt(x0, t, amp)).toFixed(1)}`);
    x0 = null;
  }
  return out.join(" ");
};

/**
 * The same animal cut open down the flank: gill arch at the front, the large
 * liver in the front-to-middle belly with its pipe into the blood, two distinct
 * kidney strips along the rear spine with a tube to the vent, and the small
 * finger-shaped rectal gland at the rear of the cavity. Blood is one red channel
 * carrying two grain shapes. Organs are told apart by shape and position only.
 */
export const SharkCutaway: React.FC<SharkCutawayProps> = ({
  x,
  y,
  scale = 1,
  highlight = null,
  channelFill,
  channelLayer,
  layer,
  legacyRear = true,
  channelWiden = 0,
  swim = 0,
  flow = 0,
  slow = 0,
}) => {
  const c = useTokens();
  const id = cleanId(useId());
  const tt = useCurrentFrame() / 30;
  const swim1 = Math.max(0, Math.min(1, swim));
  // every point of the drawing rides the same wave the body outline does, so the
  // organs never slide against their own wall; at swim 0 these are the plate.
  const shape = (pts: readonly (readonly [number, number])[]): string => smooth(warp(pts, tt, swim1));
  const drop = (px: number, py: number): number => py + waveAt(px, tt, swim1);
  const body = bodyAt(tt, swim1);
  const cavity = shape(CAVITY_PTS);
  const channel = shape(CHANNEL_PTS);
  const liver = shape(LIVER_PTS);
  // steady flow travels at `flow`; `slow` runs the same blood down to rest, so
  // the grains decelerate and halt instead of stopping dead.
  const drift = flow > 0 ? (slow > 0 ? (flow * slow * (1 - Math.exp(-tt / slow))) / CHANNEL_SPAN : (flow * tt) / CHANNEL_SPAN) : 0;
  const riding =
    flow > 0
      ? FLOW_MARKS.map((m) => {
          const k = (((m.u + drift) % 1) + 1) % 1;
          const px = 186 - CHANNEL_SPAN * k;
          const [hi, lo] = bandAt(px);
          const y = (hi + lo) / 2 + m.off * ((hi - lo) / 2);
          return { x: px, y: drop(px, y), s: m.s, sq: m.sq, o: Math.min(1, (1 - k) / 0.06) };
        })
      : null;

  const on = (o: SharkOrgan): boolean => highlight === o;
  const stroke = (o: SharkOrgan, w: number): number => (on(o) ? w : 0);

  return (
    <g transform={`translate(${x} ${y}) scale(${scale})`}>
      <SharkRig x={0} y={0} swim={swim1} lit />
      <clipPath id={`cw${id}`}>
        <path d={body} />
      </clipPath>
      <g clipPath={`url(#cw${id})`}>
        {/* the cavity, with the body wall left standing around it */}
        <path d={cavity} fill={ANATOMY.cavity} />
        <path d={cavity} fill="none" stroke={ANATOMY.flesh} strokeWidth={16} />
        <path d={cavity} fill="none" stroke={ANATOMY.cavityDeep} strokeWidth={5} />
        <path d={warpD(SPINE, tt, swim1)} fill="none" stroke={ANATOMY.bellyShade} strokeWidth={4} opacity={0.35} />

        {/* blood: one channel, then grain scattered through its volume */}
        <path
          d={channel}
          fill={ANATOMY.channel}
          stroke={on("blood") ? c.sun : channelWiden > 0 ? ANATOMY.channel : "none"}
          strokeWidth={on("blood") ? 7 : channelWiden}
          strokeLinejoin="round"
        />
        <clipPath id={`ch${id}`}>
          <path d={channel} />
        </clipPath>
        <g clipPath={`url(#ch${id})`}>
          <path
            d={channel}
            fill="none"
            stroke={ANATOMY.channelDeep}
            strokeWidth={26}
            opacity={0.35}
            transform="translate(0 8)"
          />
          {channelFill ? <path d={channel} fill={channelFill} /> : null}
          {riding
            ? riding.map((g, i) =>
                g.sq ? (
                  <rect key={i} x={g.x} y={g.y} width={g.s} height={g.s} fill={ANATOMY.cell} opacity={0.85 * g.o} />
                ) : (
                  <circle key={i} cx={g.x} cy={g.y} r={g.s * 0.55} fill={ANATOMY.cell} opacity={0.75 * g.o} />
                ),
              )
            : GRAINS.map((g, i) =>
                g.sq ? (
                  <rect key={i} x={g.x} y={drop(g.x, g.y)} width={g.s} height={g.s} fill={ANATOMY.cell} opacity={0.85} />
                ) : (
                  <circle key={i} cx={g.x} cy={drop(g.x, g.y)} r={g.s * 0.55} fill={ANATOMY.cell} opacity={0.75} />
                ),
              )}
          {channelLayer}
        </g>

        {/* two kidneys, distinct strips along the spine, each with a hard step */}
        {legacyRear ? (
          <g>
            {[KIDNEY_1, KIDNEY_2].map((k, i) => (
              <g key={i}>
                <path
                  d={shape(k)}
                  fill={on("kidney") ? mix(ANATOMY.kidney, c.snow, 0.16) : ANATOMY.kidney}
                  stroke={on("kidney") ? c.sun : "none"}
                  strokeWidth={stroke("kidney", 6)}
                />
                <path d={shape(k)} fill="none" stroke={ANATOMY.kidneyShade} strokeWidth={4} opacity={0.7} />
              </g>
            ))}
            <path d={warpD(KIDNEY_TUBE, tt, swim1)} fill="none" stroke={ANATOMY.kidneyShade} strokeWidth={7} strokeLinecap="round" />
          </g>
        ) : null}

        {/* the liver, in front of the gut */}
        <path d={liver} fill={on("liver") ? ANATOMY.liverLit : ANATOMY.liver} stroke={ANATOMY.liverShade} strokeWidth={3} />
        <path d={warpD(LIVER_RIM, tt, swim1)} fill="none" stroke={ANATOMY.liverShade} strokeWidth={7} opacity={0.75} strokeLinecap="round" />
        {on("liver") ? <path d={liver} fill="none" stroke={c.sun} strokeWidth={6} strokeLinejoin="round" /> : null}
        <path d={warpD(LIVER_PIPE, tt, swim1)} fill="none" stroke={ANATOMY.liverShade} strokeWidth={9} strokeLinecap="round" />
        {PIPE_MOUTH.map(([px, py], i) => (
          <circle key={i} cx={px} cy={drop(px, py)} r={4} fill={ANATOMY.cell} opacity={0.9} />
        ))}

        {/* the gill wall, opened: one red arch */}
        <path
          d={warpD(GILL_ARCH, tt, swim1)}
          fill="none"
          stroke={on("gill") ? c.sun : ANATOMY.gillTissueShade}
          strokeWidth={on("gill") ? 15 : 11}
          strokeLinecap="round"
        />

        {/* rectal gland: a small pale finger at the rear, short duct to the vent */}
        {legacyRear ? (
          <g>
            <path d={warpD(GLAND_DUCT, tt, swim1)} fill="none" stroke={ANATOMY.glandShade} strokeWidth={6} strokeLinecap="round" />
            <path
              d={shape(GLAND_PTS)}
              fill={on("rectal") ? mix(ANATOMY.gland, c.snow, 0.2) : ANATOMY.gland}
              stroke={on("rectal") ? c.sun : ANATOMY.glandShade}
              strokeWidth={on("rectal") ? 7 : 3}
            />
          </g>
        ) : null}
        {layer}
      </g>

      {/* the vent sits in the belly wall, inside the silhouette */}
      {legacyRear ? (
        <g>
          <ellipse cx={VENT.x} cy={drop(VENT.x, VENT.y)} rx={11} ry={5} fill={ANATOMY.cavityDeep} />
          <ellipse cx={VENT.x} cy={drop(VENT.x, VENT.y)} rx={11} ry={5} fill="none" stroke={ANATOMY.bellyShade} strokeWidth={3} />
        </g>
      ) : null}
    </g>
  );
};
