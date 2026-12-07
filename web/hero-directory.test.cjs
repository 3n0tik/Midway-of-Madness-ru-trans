const test=require('node:test');const assert=require('node:assert/strict');
const directory=require('./hero-directory.js'),pick=require('./pick-model.js'),progress=require('./progress-data.js');

test('solo snapshot matches supplied screenshot exactly and includes each current hero once',()=>{
 const groups=directory.soloGroups(pick.roster);
 assert.deepEqual(groups.map(g=>[g.tier,g.heroes.length]),[['S',2],['A',7],['B',7],['C',4]]);
 assert.deepEqual(groups[0].heroes.map(h=>h.id),['largo','legion-commander']);
 assert.deepEqual(groups[1].heroes.map(h=>h.id),['dark-seer','gyrocopter','hoodwink','kunkka','lina','muerta','timbersaw']);
 assert.deepEqual(groups[2].heroes.map(h=>h.id),['axe','crystal-maiden','marci','mirana','sniper','troll-warlord','venomancer']);
 assert.deepEqual(groups[3].heroes.map(h=>h.id),['kez','snapfire','techies','void-spirit']);
 const ids=groups.flatMap(g=>g.heroes.map(h=>h.id));assert.equal(new Set(ids).size,pick.roster.length);assert.equal(ids.length,pick.roster.length);
 assert.equal(directory.source.date,'2026-12-05');
});
test('search understands Russian aliases and English names without moving tiers',()=>{
 assert.deepEqual(directory.soloGroups(pick.roster,'  ЦМ  ').map(g=>[g.tier,g.heroes[0].id]),[['B','crystal-maiden']]);
 assert.equal(directory.soloGroups(pick.roster,'Legion Commander')[0].heroes[0].id,'legion-commander');
 assert.equal(directory.soloGroups(pick.roster,'ларго')[0].tier,'S');
 assert.equal(directory.soloGroups(pick.roster,'минер')[0].heroes[0].id,'techies');
 assert.deepEqual(directory.soloGroups(pick.roster,'not a hero'),[]);
});
test('party filter uses the existing role profiles, not solo tier order',()=>{
 const team=directory.partyHeroes(pick.roster,'support');assert.ok(team.some(h=>h.id==='largo'));assert.ok(!team.some(h=>h.id==='sniper'));
 assert.ok(team.every(h=>h.values[4]>=2));assert.deepEqual(team.map(h=>h.name),team.map(h=>h.name).slice().sort((a,b)=>a.localeCompare(b)));
 assert.equal(directory.partyHeroes(pick.roster,'all').length,20);assert.equal(directory.partyHeroes(pick.roster,'unknown').length,20);
 assert.deepEqual(directory.partyHeroes(pick.roster,'support','sniper'),[]);
 assert.deepEqual(directory.roleNames(pick.roster.find(h=>h.id==='largo'),pick.roles,'support'),['Поддержка']);
});
test('future heroes stay outside the solo ranking and party choices',()=>{
 const future=directory.futureHeroes(progress.future);assert.equal(future.length,9);assert.ok(future.every(h=>h.future));
 assert.equal(directory.futureHeroes(progress.future,'инвокер')[0].id,'invoker');
 assert.ok(future.every(h=>!directory.soloGroups(pick.roster).flatMap(g=>g.heroes).some(current=>current.id===h.id)));
 assert.ok(future.every(h=>!directory.partyHeroes(pick.roster).some(current=>current.id===h.id)));
});
test('invalid saved preferences fall back without injecting arbitrary mode or role values',()=>{
 assert.deepEqual(directory.preferences(null),{mode:'solo',role:'all'});
 assert.deepEqual(directory.preferences({mode:'party',role:'frontline'}),{mode:'party',role:'frontline'});
 assert.deepEqual(directory.preferences({mode:'current-winrates',role:'invented'}),{mode:'solo',role:'all'});
});
