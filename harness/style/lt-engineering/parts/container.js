// lt-engineering parts · container.js: the ISO container (40 ft scaled: 6.1 × 2.44 × 2.59 world units), slot coordinates, stacks.
import { hash } from './engine.js';
import { P } from './palette.js';

export const BOX = { L: 6.1, W: 2.44, H: 2.59, gapZ: 0.01 };
// Grid of a ship's bays: bay b along x, row r across y, tier k up from the deck (deck = z0).
export const BAY = { x0: -34, pitchX: 6.6, y0: -7.5, pitchY: 2.55, z0: 5.5, pitchZ: 2.6 };
export const slot = (b, r, k, G = BAY) => [G.x0 + b * G.pitchX, G.y0 + r * G.pitchY, G.z0 + k * G.pitchZ];
// One container at its min corner. t3: a tri (P.box[i] neutral, P.acc for the tracked subject only).
export function container(iso, x, y, z, t3, o = {}) { iso.box(x, y, z, BOX.L, BOX.W, BOX.H, t3, o); }
// A neutral tone chosen deterministically from a seed (so stacks don't flicker between frames).
export const neutral = seed => P.box[Math.floor(hash(seed) * 4)];
// A stack of n boxes on (x, y, z).
export function stack(iso, x, y, z, n, seed = 0, o = {}) { for (let k = 0; k < n; k++) container(iso, x, y, z + k * BAY.pitchZ, neutral(seed + k * 5), o); }
// Screen point of a container's top corner castings (where twistlocks sit): corner 0..3 = (−x−y), (+x−y), (+x+y), (−x+y).
export function corner(x, y, z, c) { return [x + (c === 1 || c === 2 ? BOX.L : 0), y + (c >= 2 ? BOX.W : 0), z]; }
