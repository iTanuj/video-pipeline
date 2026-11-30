// Page contract (Lemo-Opuscar core/README.md): window.READY, window.render(t), window.DUR.
//   ?scenes=<path to a scene list>            the Short (render.sh copies the list into .run/ and passes its path)
//   ?scenes=...&cover=1                       the cover still (thumbnail): the first beat, cover expression, title, no caption
//   ?mode=sheet&item=expr:<name>|move:<name>|mood:<name>|set:<name>:<variant>|prop:<name>   one catalog cell (sheets.sh)
//   ?mode=moves                               every move once, labelled (moves_preview.mp4)
const K = await import('./js/kit.js');
const Q = new URLSearchParams(location.search);
const cat = await (await fetch('catalog.json')).json();
const names = o => Object.keys(o).filter(k => k !== '_');
let scenes, opt = {};
const mode = Q.get('mode');
const you = (o = {}) => ({ expression: 'neutral', move: 'idle', x: .5, y: .3, scale: 1, facing: 'front', ...o });
if (mode === 'sheet') {
  const [kind, name, variant] = Q.get('item').split(':');
  const beat = { t_start: 0, t_end: 3, setting: 'paper', variant: 'plain', you: you() };
  if (kind === 'expr') { beat.you = you({ expression: name, y: .34, scale: 1.55 }); opt = { label: name, labelY: 1215, labelSize: 110 }; }
  if (kind === 'move') { const fun = { 'what-if-boing': 'eyes-pop', 'faint-bounce': 'dizzy', 'freeze-scream': 'jaw-drop', 'victory-dance': 'big-grin', 'spit-take': 'puffer-cheeks', 'noodle-flail': 'sweat-sprinkler', 'sneaky-tiptoe': 'suspicious', 'head-spin': 'dizzy', 'double-take': 'eyes-pop', 'rubber-snap': 'teeth-chatter', 'jelly-land': 'big-grin' }[name] || 'neutral';
    beat.you = you({ move: name, expression: fun, y: .29, scale: .74 }); opt = { label: name, labelY: 1205, labelSize: 100, at: cat.moves[name].peak }; }
  if (kind === 'mood') { beat.sidekick = { mood: name, x: .5, y: .33, scale: 2.6 }; beat.you = you({ x: 1.6 }); opt = { label: 'Stub: ' + name, labelY: 1215, labelSize: 96, at: .55 }; }
  if (kind === 'set') { beat.setting = name; beat.variant = variant; beat.you = you({ y: .36, scale: .7 }); opt = { label: name + ' / ' + variant, labelY: 1560, labelSize: 96, at: 1 }; beat.caption = ' '; }
  if (kind === 'prop') { beat.props = [{ name, x: .5, y: .3, scale: 2.4 / Math.max(1, cat.props[name].aspect * .8) * (.13 / cat.props[name].h) }]; beat.you = you({ x: 1.6 }); opt = { label: name, labelY: 1215, labelSize: 104, at: .5 }; }
  scenes = { beats: [beat] };
} else if (mode === 'moves') {
  const fun = { 'what-if-boing': 'eyes-pop', 'faint-bounce': 'dizzy', 'freeze-scream': 'jaw-drop', 'victory-dance': 'big-grin', 'spit-take': 'puffer-cheeks', 'noodle-flail': 'sweat-sprinkler', 'sneaky-tiptoe': 'suspicious', 'head-spin': 'dizzy', 'double-take': 'eyes-pop', 'rubber-snap': 'teeth-chatter', 'jelly-land': 'big-grin' };
  let t = 0; const beats = [];
  for (const m of names(cat.moves)) { const d = Math.min(1.75, cat.moves[m].dur + .25); beats.push({ t_start: +t.toFixed(3), t_end: +(t + d).toFixed(3), setting: 'underwater', variant: 'shallow', you: you({ move: m, expression: fun[m] || 'neutral', y: .36, scale: .85 }), caption: m }); t += d; }
  scenes = { beats };
} else {
  scenes = await (await fetch(Q.get('scenes'))).json();
  if (Q.get('cover')) opt = { cover: true };
}
await K.init(scenes, cat);
window.DUR = K.duration();
window.render = t => K.frame(opt.at ?? t, opt);
window.measure = (m, s) => K.measureMove(m, s);
window.labelBox = () => K.lastLabel();   // the last drawing's callout label box (tests/label_stability.mjs)
window.READY = true;
