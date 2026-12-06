(function(root){'use strict';
// Actual hero pools from local Dota config.
const verified=typeof module!=='undefined'&&module.exports?require('./game-pools.js'):root.MidwayGamePools;
const pools=Object.fromEntries(Object.entries(verified.data.relics).map(([id,name])=>[name,Object.keys(verified.data.heroes).filter(hero=>verified.data.heroes[hero].relics.includes(id))]));
function eligible(name,hero){const pool=pools[name];return pool===undefined?null:pool==='*'||pool.includes(hero);}
function heroesFor(name,roster){return roster.filter(h=>eligible(name,h.id)===true);}
function forHero(relics,hero){return relics.filter(r=>eligible(r.name,hero)===true);}
function missingComponents(route,owned){const stock=new Map();for(const n of owned)stock.set(n,(stock.get(n)||0)+1);return route.filter(n=>{const left=stock.get(n)||0;if(left){stock.set(n,left-1);return false;}return true;});}
const api={pools,eligible,heroesFor,forHero,missingComponents};if(typeof module!=='undefined'&&module.exports)module.exports=api;else root.MidwayRelicPools=api;})(globalThis);
