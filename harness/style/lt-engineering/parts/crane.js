// lt-engineering parts · crane.js: ship-to-shore (STS) crane with its tell-tale parts: legs on the quay rails, portal,
// boom + back reach over the ship, machinery house, trolley, four ropes, spreader, and the box it carries.
// Composite: parts are biased forward (boom 2, house 3, trolley 4, ropes/spreader/box 1) so painter sorting holds.
import { P } from './palette.js';
import { BOX } from './container.js';

// stsCrane(iso, {xc, ty, zs, cargo}) — xc: crane centre x; ty: trolley y; zs: spreader underside z (box hangs below it);
// cargo: tri for the box under the spreader, or null for an empty spreader. rails: the two quay rail y's.
export function stsCrane(iso, { xc, ty, zs, cargo = null, rails = [-28.5, -15.5], zq = 2 } = {}) {
  const leg = (x, y) => iso.box(x - .7, y - .7, zq, 1.4, 1.4, 34, P.crane);
  for (const x of [xc - 7, xc + 7]) for (const y of rails) leg(x, y);
  for (const y of rails) iso.box(xc - 7.7, y - .8, 30, 15.4, 1.6, 2, P.crane);
  for (const x of [xc - 7, xc + 7]) iso.box(x - .8, rails[0] - .8, 20, 1.6, rails[1] - rails[0] + 1.6, 1.4, P.crane);
  iso.box(xc - 1.6, -36, 36, 3.2, 58, 2.8, P.crane, { bias: 2 });          // boom + back reach
  iso.box(xc - 4, -35.5, 38.8, 8, 7.5, 4.4, P.craneDk, { bias: 3 });      // machinery house
  iso.box(xc - 2.4, ty - 1.8, 33.8, 4.8, 3.6, 2.2, P.craneDk, { bias: 4 }); // trolley
  for (const [dx, dy] of [[-2, -1], [2, -1], [-2, 1], [2, 1]]) iso.line3([[xc + dx, ty + dy, 33.8], [xc + dx * 1.3, ty + dy * .9, zs + .6]], '#3A3D42', 1.6, { bias: 1 });
  iso.box(xc - 3.3, ty - 1.4, zs, 6.6, 2.8, .6, P.spreader, { bias: 1 });
  if (cargo) iso.box(xc - BOX.L / 2, ty - BOX.W / 2, zs - BOX.H, BOX.L, BOX.W, BOX.H, cargo, { bias: 1 });
}
