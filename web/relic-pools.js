(function(root){'use strict';
// Reference snapshot from published BattlePass relic pool lists, checked 2026-12-06.
// Membership is a pool entry, not proof every component is obtainable.
const raw={
  "Treads of Ermacor": "arc-warden axe gyrocopter hoodwink invoker kez kunkka legion-commander lina marci mars mirana muerta snapfire sniper troll-warlord ursa void-spirit windranger",
  "Spell Prism": "*",
  "Watcher's Gaze": "arc-warden hoodwink kez kunkka legion-commander snapfire sniper troll-warlord ursa windranger",
  "Giant's Ring": "axe dark-seer kunkka largo legion-commander marci mars snapfire spirit-breaker techies timbersaw troll-warlord ursa venomancer",
  "Ballista": "arc-warden gyrocopter hoodwink invoker lina mirana muerta snapfire sniper troll-warlord venomancer windranger",
  "Slippers of the Abyss": "gyrocopter kez kunkka legion-commander lina marci mirana muerta snapfire sniper spirit-breaker troll-warlord ursa venomancer void-spirit windranger",
  "Timeless Relic": "arc-warden axe crystal-maiden dark-seer dazzle gyrocopter hoodwink invoker keeper-of-the-light kunkka largo lina mars mirana muerta oracle snapfire sniper spirit-breaker techies timbersaw venomancer void-spirit",
  "Paladin Sword": "arc-warden axe crystal-maiden dark-seer gyrocopter invoker keeper-of-the-light kez kunkka largo legion-commander lina marci mars mirana muerta oracle snapfire sniper spirit-breaker timbersaw troll-warlord ursa venomancer void-spirit windranger",
  "Havoc Hammer": "axe dark-seer kunkka largo legion-commander mars snapfire spirit-breaker techies timbersaw",
  "Wand of the Brine": "crystal-maiden dark-seer dazzle hoodwink keeper-of-the-light largo lina muerta oracle snapfire techies venomancer void-spirit",
  "Trident": "arc-warden invoker keeper-of-the-light kez mirana oracle spirit-breaker techies venomancer void-spirit windranger",
  "Force Boots": "arc-warden crystal-maiden dark-seer dazzle hoodwink invoker keeper-of-the-light largo lina mirana oracle snapfire techies timbersaw venomancer",
  "Minotaur Horn": "axe dark-seer kunkka legion-commander marci mars spirit-breaker timbersaw",
  "Penta-Edged Sword": "axe kez kunkka legion-commander marci mars troll-warlord ursa",
  "Elven Tunic": "axe gyrocopter kez legion-commander lina marci mars mirana sniper spirit-breaker troll-warlord ursa void-spirit",
  "Telescope": "crystal-maiden dazzle hoodwink invoker keeper-of-the-light largo lina muerta oracle snapfire sniper techies venomancer",
  "Trickster Cloak": "crystal-maiden dark-seer dazzle hoodwink keeper-of-the-light largo mirana oracle snapfire spirit-breaker techies timbersaw venomancer windranger",
  "Vambrace": "crystal-maiden dark-seer",
  "Devil's Will": "crystal-maiden invoker keeper-of-the-light lina oracle techies timbersaw void-spirit",
  "Book of the Dead": "arc-warden crystal-maiden dark-seer dazzle hoodwink invoker keeper-of-the-light largo lina muerta oracle snapfire techies timbersaw venomancer void-spirit",
  "Prince's Knife": "arc-warden gyrocopter hoodwink kez marci muerta spirit-breaker void-spirit windranger",
  "Khanda": "arc-warden hoodwink largo lina oracle sniper"
};
const pools=Object.fromEntries(Object.entries(raw).map(([name,value])=>[name,value==='*'?'*':value.split(' ')]));
function eligible(name,hero){const pool=pools[name];return pool===undefined?null:pool==='*'||pool.includes(hero);}
function heroesFor(name,roster){return roster.filter(h=>eligible(name,h.id)===true);}
function forHero(relics,hero){return relics.filter(r=>eligible(r.name,hero)===true);}
function missingComponents(route,owned){const stock=new Map();for(const n of owned)stock.set(n,(stock.get(n)||0)+1);return route.filter(n=>{const left=stock.get(n)||0;if(left){stock.set(n,left-1);return false;}return true;});}
const api={pools,eligible,heroesFor,forHero,missingComponents};if(typeof module!=='undefined'&&module.exports)module.exports=api;else root.MidwayRelicPools=api;})(globalThis);
