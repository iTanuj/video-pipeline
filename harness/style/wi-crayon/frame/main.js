// Page contract (Lemo-Opuscar core/README.md): window.READY, window.render(t), window.DUR, window.TEXTS(t).
// ?shot=style (mid-video moment, default) or ?shot=cover (first frame = thumbnail).
const M = await import('./scene.js');
const Q = new URLSearchParams(location.search);
const SHOT = Q.get('shot') || 'style';
await M.init();
window.DUR = 2;
window.render = t => M.frame(t, SHOT);
window.TEXTS = t => M.texts(t, SHOT);
window.READY = true;
