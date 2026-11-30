// Scene modules register builders here; they run after brief/words.json is loaded (they need the measured word times).
const FNS = [];
export const reg = f => FNS.push(f);
export const registerAll = () => FNS.forEach(f => f());
