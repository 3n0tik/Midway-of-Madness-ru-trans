(function(root){'use strict';
const key='midway-progress-v1',legacyKey='midway-pick-unlocks-v1';
const own=(o,k)=>Object.prototype.hasOwnProperty.call(o||{},k);
const plain=v=>v&&typeof v==='object'&&!Array.isArray(v);
const uint64=v=>typeof v==='string'&&/^\d{1,20}$/.test(v)&&BigInt(v)<=18446744073709551615n;
function heroes(roster,data){return [...roster,...data.future.map(name=>({name,id:name.toLowerCase().replace(/ /g,'-'),future:true}))];}
function lists(roster,data,entries){return {
 heroes:new Set(heroes(roster,data).map(h=>h.id)),
 unlocked:new Set(roster.filter(h=>!h.starter).map(h=>h.id)),
 relics:new Set(data.relics.map(r=>r.name)),
 achievements:new Set(data.achievements.map(a=>a.id)),
 souvenirs:new Set(entries.filter(e=>e.category==='souvenir'&&!['Souvenir Bag',"Monkey's Paw",'Riftshadow Crystal'].includes(e.english)).map(e=>e.id))
};}
function list(v,allowed){return [...new Set(Array.isArray(v)?v.filter(x=>typeof x==='string'&&allowed.has(x)):[])];}
function snapshot(raw,roster,data,entries,transport='file'){
 if(!plain(raw)||raw.type!=='midway-dota-snapshot'||raw.schema!==1||raw.source!=='dota-gc'||raw.eventId!==54)throw Error('Это не снимок прогресса Балагана из Dota.');
 const accountId=String(raw.accountId??'');
 if(!/^[1-9]\d{0,9}$/.test(accountId)||BigInt(accountId)>4294967295n)throw Error('В снимке нет корректного Steam account ID.');
 const steamId=String(BigInt(accountId)+76561197960265728n);
 if(raw.steamId!=null&&String(raw.steamId)!==steamId)throw Error('Steam ID и account ID в снимке не совпадают.');
 const date=Date.parse(raw.fetchedAt);
 if(!Number.isFinite(date)||date<1577836800000)throw Error('В снимке нет даты получения данных.');
 const allow=lists(roster,data,entries),coverage={},out={};
 for(const field of ['unlocked','relics','souvenirs','achievements']){
  coverage[field]=raw.coverage?.[field]===true;
  if(coverage[field]&&!Array.isArray(raw[field]))throw Error('Не хватает данных коллекции: '+field+'.');
  out[field]=list(raw[field],allow[field]);
 }
 coverage.heroes=raw.coverage?.heroes===true;
 const heroChecks={};
 if(coverage.heroes&&!plain(raw.heroChecks))throw Error('В снимке нет результатов героев.');
 if(plain(raw.heroChecks))for(const id of allow.heroes){
  if(!own(raw.heroChecks,id))continue;
  const checks=raw.heroChecks[id];
  if(!Array.isArray(checks)||checks.length>100)throw Error('Некорректные результаты героя.');
  const levels=new Set();
  heroChecks[id]=checks.map(c=>{
   if(!plain(c)||!Number.isInteger(c.ascension)||c.ascension<0||c.ascension>9999||typeof c.completed!=='boolean'||levels.has(c.ascension))throw Error('Некорректная сложность в снимке.');
   levels.add(c.ascension);return {ascension:c.ascension,completed:c.completed};
  });
  if(heroChecks[id].some(a=>a.completed&&heroChecks[id].some(b=>!b.completed&&b.ascension<=a.ascension)))throw Error('В снимке противоречивые результаты героя.');
 }
 const notes=Array.isArray(raw.notes)?raw.notes.filter(x=>typeof x==='string').slice(0,20).map(x=>x.slice(0,500)):[];
 const stats={};
 for(const name of ['gamesPlayed','gamesBeaten','secondFormDefeats','kills','mostKills','damage','mostDamage','mostDamageInWin','highestAbilityLevel','heal','gold']){
  if(!own(raw.stats,name))continue;
  const value=typeof raw.stats[name]==='number'&&Number.isSafeInteger(raw.stats[name])?String(raw.stats[name]):raw.stats[name];
  if(!uint64(value))throw Error('Некорректный счётчик '+name+'.');stats[name]=value;
 }
 return {type:'midway-dota-snapshot',schema:1,source:'dota-gc',eventId:54,accountId,steamId,fetchedAt:new Date(date).toISOString(),transport:transport==='bridge'?'bridge':'file',coverage,heroChecks,stats,notes,...out};
}
function normalize(raw,roster,data,entries,legacy=[]){
 raw=plain(raw)?raw:{};const allow=lists(roster,data,entries),int=(v,max)=>typeof v==='number'&&Number.isFinite(v)?Math.max(0,Math.min(max,Math.floor(v))):0;
 const wins={};for(const id of roster.map(h=>h.id)){const v=raw.wins?.[id];if(Number.isInteger(v)&&v>=0&&v<=5)wins[id]=v;}
 let game=null;try{if(raw.game)game=snapshot(raw.game,roster,data,entries,raw.game.transport);}catch{/* Damaged stored snapshots never become confirmed progress. */}
 return {schema:2,unlocked:list(raw.unlocked??legacy,allow.unlocked),relics:list(raw.relics,allow.relics),souvenirs:list(raw.souvenirs,allow.souvenirs),achievements:list(raw.achievements,allow.achievements),wins,upgrade:int(raw.upgrade,80),kills:int(raw.kills,10000),heal:int(raw.heal,1000000),gold:int(raw.gold,1000000),game,view:game&&raw.view!=='manual'?'game':'manual',threshold:Number.isInteger(raw.threshold)&&raw.threshold>=0&&raw.threshold<=5?raw.threshold:2};
}
function current(state){return state.view==='game'&&state.game?state.game:state;}
function known(state,field){return state.view!=='game'||!state.game||state.game.coverage[field]===true;}
function heroStatus(state,id,threshold=state.threshold??2){
 if(state.view==='game'&&state.game){
  const checks=state.game.heroChecks[id]||[];
  if(checks.some(c=>c.completed&&c.ascension>=threshold))return 'done';
  if(checks.some(c=>!c.completed&&c.ascension<=threshold))return 'missing';
  return 'unknown';
 }
 return (state.wins[id]??-1)>=threshold?'done':'missing';
}
function bestEvidence(state,id){
 if(state.view==='game'&&state.game){const levels=(state.game.heroChecks[id]||[]).filter(c=>c.completed).map(c=>c.ascension);return levels.length?Math.max(...levels):null;}
 return own(state.wins,id)?state.wins[id]:null;
}
function toggle(values,id){return values.includes(id)?values.filter(x=>x!==id):[...values,id];}
function courier(state,roster){return roster.filter(h=>heroStatus(state,h.id,3)==='done').length;}
function completed(state,roster,threshold=state.threshold??2){return roster.filter(h=>heroStatus(state,h.id,threshold)==='done').length;}
function missingHeroes(state,roster,threshold=3){const s=current(state);return roster.filter(h=>(h.starter||s.unlocked.includes(h.id))&&heroStatus(state,h.id,threshold)==='missing');}
function hints(state,roster,data){
 if(state.view==='game'&&state.game)return [];
 const max=Math.max(-1,...Object.values(state.wins));const achieved=['clown','joker','jester','harlequin','puppet','insanity'].filter((_,i)=>max>=i);
 if(state.unlocked.length)achieved.push('unlock-one');if(state.upgrade>=1)achieved.push('upgrade-one');if(state.upgrade>=40)achieved.push('upgrade40');if(state.upgrade>=80)achieved.push('upgrade80');if(state.relics.length)achieved.push('relic-one');if(data.relics.filter(r=>r.name!=='Trident').every(r=>state.relics.includes(r.name)))achieved.push('relic-all');if(max>=0)achieved.push('first-game');if(state.kills>=10000)achieved.push('kills');if(state.heal>=1000000)achieved.push('heal');if(state.gold>=1000000)achieved.push('gold');return achieved.filter(id=>!state.achievements.includes(id));
}
const api={key,legacyKey,normalize,snapshot,current,known,heroes,heroStatus,bestEvidence,completed,toggle,courier,missingHeroes,hints};if(typeof module!=='undefined'&&module.exports)module.exports=api;else root.MidwayProgressModel=api;
})(globalThis);
