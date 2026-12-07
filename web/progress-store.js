(function(){'use strict';
const m=globalThis.MidwayProgressModel,p=globalThis.MidwayPick,d=globalThis.MidwayProgressData,e=globalThis.MIDWAY_CATALOG.entries;
function read(k){try{return JSON.parse(localStorage.getItem(k));}catch{return null;}}
let state=m.normalize(read(m.key),p.roster,d,e,read(m.legacyKey));let persistent=true;
function set(next){state=m.normalize(next,p.roster,d,e);try{localStorage.setItem(m.key,JSON.stringify(state));persistent=true;}catch{persistent=false;}window.dispatchEvent(new Event('midway-progress'));}
function loadSnapshot(raw,transport){const game=m.snapshot(raw,p.roster,d,e,transport);if(state.game&&state.game.accountId===game.accountId&&Date.parse(game.fetchedAt)<Date.parse(state.game.fetchedAt))throw Error('Этот снимок старее уже сохранённого. Текущий прогресс оставлен без изменений.');set({...state,game,view:'game'});}
window.addEventListener('storage',event=>{if(event.key===m.key){state=m.normalize(read(m.key),p.roster,d,e);window.dispatchEvent(new Event('midway-progress'));}});
globalThis.MidwayProgress={get:()=>state,set,current:()=>m.current(state),loadSnapshot,persistent:()=>persistent};
})();
