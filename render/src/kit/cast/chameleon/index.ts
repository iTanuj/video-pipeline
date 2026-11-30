// The chameleon-mirror-box cast kit: the drawing pieces stage-6b templates compose.
// Every piece takes its time from props (never its own clock) and its colours from
// `useTokens()` / `ramp.ts`, so a template can only ever ask for "hue 2, 3 copies".
export { RAMP, DIM, FLARE, rampColor, copyColor, flareColor, copyScale, copyOffset, mixColor, bodyColor } from "./ramp";
export { ChameleonRig, type ChameleonRigProps } from "./ChameleonRig";
export { TurretEye, eyeSocketFor, type TurretEyeProps } from "./TurretEye";
export { CopyFan, type CopyFanProps } from "./CopyFan";
export { MirrorPlane, type MirrorPlaneProps } from "./MirrorPlane";
export { BoxTop, type BoxTopProps } from "./BoxTop";
export { Gauge, type GaugeProps } from "./Gauge";
