// The landscape camera. A framing is a centre in 1920x1080 frame pixels plus a
// zoom; `Camera` moves the drawing so that centre sits in the middle of the
// frame at that zoom, eases between two framings on a scene-local beat, and adds
// a slow drift so no shot is ever frozen.
//
// With zoom >= 1 the frame window never leaves the drawn rectangle (the frame
// plus `bleed` px of artwork on every side). Below zoom 1 the window is wider
// than the frame, which is why base drawings must extend past the edges.
import React from "react";
import { useCurrentFrame, useVideoConfig } from "remotion";
import { easeInOut, lerp, prog, rnd } from "../util";

export type Framing = { cx: number; cy: number; zoom: number };

export const STAGE = { w: 1920, h: 1080 } as const;

/** Keep the view window inside [-bleed, 1920+bleed] x [-bleed, 1080+bleed]. */
export const clampFraming = (f: Framing, bleed = 0): Framing => {
  const hw = STAGE.w / 2 / f.zoom;
  const hh = STAGE.h / 2 / f.zoom;
  const x0 = -bleed;
  const x1 = STAGE.w + bleed;
  const y0 = -bleed;
  const y1 = STAGE.h + bleed;
  const cx = x1 - x0 < hw * 2 ? (x0 + x1) / 2 : Math.min(x1 - hw, Math.max(x0 + hw, f.cx));
  const cy = y1 - y0 < hh * 2 ? (y0 + y1) / 2 : Math.min(y1 - hh, Math.max(y0 + hh, f.cy));
  return { cx, cy, zoom: f.zoom };
};

export const mixFraming = (a: Framing, b: Framing, t: number): Framing => ({
  cx: lerp(a.cx, b.cx, t),
  cy: lerp(a.cy, b.cy, t),
  zoom: lerp(a.zoom, b.zoom, t),
});

/** World point that lands in the frame centre for a framing (for placing detail). */
export const framingCentre = (f: Framing): [number, number] => [f.cx, f.cy];

export type CameraProps = {
  from: Framing;
  /** Optional second framing; the camera eases from `from` to `to` on `at`. */
  to?: Framing;
  /** Scene-local seconds the move starts. */
  at?: number;
  /** Move length in seconds. */
  dur?: number;
  /** Idle drift in px (0 freezes the camera, only for still tests). */
  drift?: number;
  /** Artwork beyond the frame edges, px. Must match what the plate draws. */
  bleed?: number;
  seed?: string;
  children?: React.ReactNode;
};

/** The framing the plate is drawn at this frame, so a `Depth` layer can follow it. */
export const CameraContext = React.createContext<Framing | null>(null);

/**
 * One plane of the drawing, at its own distance. Used inside `Camera`; `k` = 1
 * is the plate itself and adds no wrapper at all, k < 1 is farther (the lens
 * moves it less) and k > 1 nearer (it moves more, like a side-scroller's
 * foreground). The same framing is rebuilt around that plane's own centre and
 * zoom, so the whole plate keeps one perspective instead of sliding as a sheet.
 */
export const Depth: React.FC<{ k: number; children: React.ReactNode }> = ({ k, children }) => {
  const f = React.useContext(CameraContext);
  if (!f || k === 1) return <>{children}</>;
  const z = f.zoom;
  const zk = 1 + (z - 1) * k;
  const cxk = STAGE.w / 2 + (f.cx - STAGE.w / 2) * k;
  const cyk = STAGE.h / 2 + (f.cy - STAGE.h / 2) * k;
  return (
    <g
      transform={
        `scale(${(1 / z).toFixed(5)}) ` +
        `translate(${-(STAGE.w / 2 - f.cx * z)} ${-(STAGE.h / 2 - f.cy * z)}) ` +
        `translate(${(STAGE.w / 2 - cxk * zk).toFixed(3)} ${(STAGE.h / 2 - cyk * zk).toFixed(3)}) ` +
        `scale(${zk.toFixed(5)})`
      }
    >
      {children}
    </g>
  );
};

export const Camera: React.FC<CameraProps> = ({ from, to, at = 0, dur = 1.2, drift = 7, bleed = 0, seed = "cam", children }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const u = to ? prog(frame, Math.round(at * fps), Math.round((at + dur) * fps), easeInOut) : 0;
  const base = to ? mixFraming(from, to, u) : from;

  // idle life: two slow sines on the centre and a breath on the zoom
  const ph = rnd(seed, 0) * Math.PI * 2;
  const s = frame / fps;
  const dx = Math.sin(s * 0.31 + ph) * drift;
  const dy = Math.cos(s * 0.23 + ph * 1.7) * drift * 0.6;
  const dz = 1 + Math.sin(s * 0.19 + ph * 0.6) * 0.004;
  const f = clampFraming({ cx: base.cx + dx, cy: base.cy + dy, zoom: base.zoom * dz }, bleed);

  return (
    <g transform={`translate(${(STAGE.w / 2 - f.cx * f.zoom).toFixed(2)} ${(STAGE.h / 2 - f.cy * f.zoom).toFixed(2)}) scale(${f.zoom.toFixed(4)})`}>
      <CameraContext.Provider value={f}>{children}</CameraContext.Provider>
    </g>
  );
};
