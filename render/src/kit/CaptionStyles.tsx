import React from "react";
import { spring, useCurrentFrame, useVideoConfig } from "remotion";
import { loadFont as loadInter } from "@remotion/google-fonts/Inter";
import { loadFont as loadDMSans } from "@remotion/google-fonts/DMSans";
import { easePop, prog } from "./util";
import type { CaptionStyle, TimelineCallout, TimelineCaption } from "../timeline";

/**
 * Landscape caption looks, drawn in the band Captions.tsx already resolves (left/right 240, top = zone, 120 px tall).
 * All of them are one nowrap row, centred, no outline; emphasis is colour only (never size or underline).
 * Timing comes from frame numbers alone, so a render is deterministic.
 */
const inter = loadInter("normal", { weights: ["600", "800"], subsets: ["latin"] });
const dmSans = loadDMSans("normal", { weights: ["600"], subsets: ["latin"] });

const CREAM = "#F1EFE9";
const TEAL = "#7FE0D0";
const SHADOW = "0 1px 3px rgba(0,0,0,.85), 0 2px 16px rgba(0,0,0,.65)";
const INK = "rgba(11,15,25,0.70)";

type Band = { line: TimelineCaption; from: number; to: number; top: number };

/** The caption band: one row, centred, inside the 240 px side insets. */
const band = (top: number): React.CSSProperties => ({
  position: "absolute",
  left: 240,
  right: 240,
  top,
  height: 120,
  display: "flex",
  justifyContent: "center",
  alignItems: "center",
  whiteSpace: "nowrap",
  textAlign: "center",
  lineHeight: 1.05,
});

/**
 * Words of a line with the spoken one flagged; a line without word times is drawn as one plain run.
 * Neighbouring words share an edge, so only the latest word that has started may be lit: never two at once.
 */
const spoken = (line: TimelineCaption, t: number): { w: string; s: number; now: boolean }[] => {
  const words = line.words ?? [{ w: line.text, s: line.start, e: line.end }];
  const lit = words.reduce((found, w, i) => (t >= w.s - 0.02 && t <= w.e + 0.02 ? i : found), -1);
  return words.map((w, i) => ({ w: w.w, s: w.s, now: i === lit }));
};

const fadeOut = (frame: number, to: number, over: number): number => 1 - prog(frame, to - over, to);

const Doc: React.FC<Band> = ({ line, from, to, top }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const opacity = Math.min(prog(frame, from, from + 4), fadeOut(frame, to, 4));
  return (
    <div
      style={{
        ...band(top),
        fontFamily: inter.fontFamily,
        fontWeight: 600,
        fontSize: 46,
        gap: "0 12px",
        color: "#FFFFFF",
        textShadow: SHADOW,
        opacity,
      }}
    >
      {spoken(line, frame / fps).map((w, i) => (
        <span key={i} style={{ display: "inline-block", whiteSpace: "pre" }}>
          {w.w}
        </span>
      ))}
    </div>
  );
};

const Karaoke: React.FC<Band> = ({ line, from, to, top }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const t = frame / fps;
  const enter = spring({ frame: frame - from, fps, config: { damping: 14, stiffness: 140 } });
  const inK = Math.min(enter, 1);
  return (
    <div
      style={{
        ...band(top),
        fontFamily: inter.fontFamily,
        fontWeight: 800,
        fontSize: 54,
        gap: "0 14px",
        letterSpacing: "-0.01em",
        color: CREAM,
        textShadow: SHADOW,
        opacity: inK * fadeOut(frame, to, 5),
        translate: `0 ${(1 - inK) * 16}px`,
      }}
    >
      {spoken(line, t).map((w, i) => {
        const now = w.now;
        // Scale on an inline-block word: the row keeps its layout, only the spoken glyph grows a touch.
        const pop = now
          ? Math.min(spring({ frame: frame - w.s * fps, fps, config: { damping: 14, stiffness: 200 } }), 1)
          : 0;
        return (
          <span
            key={i}
            style={{
              display: "inline-block",
              whiteSpace: "pre",
              color: now ? TEAL : CREAM,
              scale: String(1 + 0.04 * pop),
            }}
          >
            {w.w}
          </span>
        );
      })}
    </div>
  );
};

const Card: React.FC<Band> = ({ line, from, to, top }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const t = frame / fps;
  const inK = Math.min(prog(frame, from, from + 6, easePop), 1);
  return (
    <div style={{ ...band(top), opacity: inK * fadeOut(frame, to, 5) }}>
      <div
        style={{
          display: "inline-flex",
          alignItems: "center",
          whiteSpace: "nowrap",
          gap: "0 13px",
          background: INK,
          backdropFilter: "blur(10px)",
          borderRadius: 18,
          padding: "16px 34px",
          border: "1px solid rgba(255,255,255,.10)",
          fontFamily: dmSans.fontFamily,
          fontWeight: 600,
          fontSize: 48,
          color: "#FFFFFF",
          translate: `0 ${(1 - inK) * 10}px`,
        }}
      >
        {spoken(line, t).map((w, i) => (
          <span
            key={i}
            style={{ display: "inline-block", whiteSpace: "pre", color: w.now ? "#FFFFFF" : "rgba(255,255,255,.66)" }}
          >
            {w.w}
          </span>
        ))}
      </div>
    </div>
  );
};

/**
 * captionStyle "none": pill labels only, each pinned to a point and timed in absolute seconds.
 * "slide": the pill glides 70 px toward the frame centre from its own side while fading in, and leaves the way it came.
 * "type": the pill fades in at full width and the letters reveal one by one (about 2 frames each); the hidden
 * rest of the text keeps its space, so the pill never grows while it types.
 */
export const Callouts: React.FC<{ callouts?: TimelineCallout[] }> = ({ callouts = [] }) => {
  const frame = useCurrentFrame();
  const { fps, width, height } = useVideoConfig();
  return (
    <>
      {callouts.map((c, i) => {
        const a = Math.round(c.start * fps);
        const b = Math.round(c.end * fps);
        if (frame < a || frame >= b) return null;
        const anim = c.anim ?? "slide";
        const inK = Math.min(prog(frame, a, a + 12), 1);
        const outK = prog(frame, b - 8, b);
        // Unit vector from the label toward the frame centre: it arrives from its own side.
        const vx = width / 2 - c.x;
        const vy = height / 2 - c.y;
        const len = Math.hypot(vx, vy) || 1;
        const off = anim === "slide" ? 70 * (1 - inK) + 40 * outK : 0;
        const shown =
          anim === "type" ? Math.round(c.text.length * prog(frame, a + 4, a + 4 + 2 * c.text.length, (t) => t)) : c.text.length;
        return (
          <div
            key={i}
            style={{
              position: "absolute",
              left: c.x,
              top: c.y,
              translate: `calc(-50% - ${(vx / len) * off}px) calc(-50% - ${(vy / len) * off}px)`,
              display: "flex",
              alignItems: "center",
              whiteSpace: "pre",
              background: "rgba(11,15,25,0.72)",
              borderRadius: 999,
              padding: "12px 28px",
              fontFamily: inter.fontFamily,
              fontWeight: 800,
              fontSize: 40,
              letterSpacing: "0.06em",
              textTransform: "uppercase",
              color: CREAM,
              opacity: inK * (1 - outK),
            }}
          >
            <span
              style={{ width: 12, height: 12, borderRadius: 999, background: TEAL, marginRight: 16, flex: "none" }}
            />
            <span>{c.text.slice(0, shown)}</span>
            <span style={{ color: "transparent" }}>{c.text.slice(shown)}</span>
          </div>
        );
      })}
    </>
  );
};

/** The four looks, minus "none" (callouts only, drawn by <Callouts>). */
export const StyledCaption: React.FC<Band & { style: Exclude<CaptionStyle, "none"> }> = ({ style, ...rest }) => {
  if (style === "doc") return <Doc {...rest} />;
  if (style === "karaoke") return <Karaoke {...rest} />;
  return <Card {...rest} />;
};
