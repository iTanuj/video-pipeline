// Page contract (Lemo-Opuscar core/render): window.READY, window.render(t). ?shot=styleframe|cover
import { textures } from './engine/toon.js';
const Q = new URLSearchParams(location.search);
const g = document.getElementById('c').getContext('2d');
await Promise.all(['700 80px Oleo', '80px Slab', '500 40px Jost', '600 40px Jost'].map(f => document.fonts.load(f)));
textures();
const sc = await import('./scenes.js');
window.DUR = 1;
window.render = async t => { g.setTransform(1, 0, 0, 1, 0, 0); sc.draw(g, t, Q.get('shot') || 'styleframe'); };
window.READY = true;
