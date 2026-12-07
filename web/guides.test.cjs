const test=require('node:test');const assert=require('node:assert/strict');const data=require('./guides-data.js'),m=require('./guides-model.js'),p=require('./pick-model.js');
test('every playable hero has a complete sourced main route',()=>{assert.equal(data.filter(g=>g.kind==='main').length,p.roster.length);assert.equal(new Set(data.map(g=>g.id)).size,data.length);for(const h of p.roster){const g=m.plans(data,h.id).find(x=>x.kind==='main');assert.ok(g);assert.ok(g.early.length&&g.boots&&g.core.length>=3&&g.souvenirs.length&&g.augments.length&&g.alternatives.length);assert.ok(g.source.endsWith('/'+h.id));}for(const g of data){assert.equal(new Set([g.boots,...g.core]).size,g.core.length+1);assert.ok(p.roster.some(h=>h.id===g.hero));}});
test('available alternatives are ranked and owned items excluded',()=>{const g=m.plans(data,'gyrocopter')[0];assert.equal(m.rankOffers(g,'souvenir',['Nightsilver Glaive','Napalm Array'])[0].name,'Napalm Array');assert.equal(m.rankOffers(g,'item',['Daedalus','Mjollnir'],['Mjollnir'])[0].name,'Daedalus');assert.equal(m.rankOffers(g,'item',['unknown']).length,0);assert.equal(m.nextCore(g,['Mjollnir']),'Daedalus');assert.equal(m.nextCore(g,g.core),null);});
test('alternate plans remain separate',()=>{const plans=m.plans(data,'lina');assert.equal(plans.length,2);assert.notEqual(plans[0].skill,plans[1].skill);assert.notEqual(plans[0].souvenirs[0],plans[1].souvenirs[0]);assert.deepEqual(m.options(plans[0],'bad'),[]);});

const fs=require('node:fs');
const pools=require('./game-pools.js');
const en=Object.fromEntries(Object.entries(JSON.parse(fs.readFileSync(require('node:path').join(__dirname,'../localization/english.json'),'utf8')).dark_carnival_game_mode).map(([k,v])=>[k.toLowerCase(),v]));
const entries=[...new Set(Object.values(pools.data.heroes).flatMap(h=>[...h.souvenirs,...h.flexSouvenirs]))].map(id=>({id:'dota_tooltip_ability_'+id,category:'souvenir',english:en['dota_tooltip_ability_'+id],description:en['dota_tooltip_ability_'+id+'_description']}));
const context={entries,pools};

test('all guide souvenirs are real pool choices and get qualitative explanations',()=>{
 for(const g of data){
  const groups=m.groups(g,context),hero=pools.data.heroes[g.hero];
  assert.equal(groups.priority.length,g.souvenirs.length,g.id);
  assert.equal(new Set([...groups.priority,...groups.available].map(x=>x.entry.id)).size,new Set([...hero.souvenirs,...hero.flexSouvenirs]).size,g.id);
  for(const x of groups.priority){assert.ok(x.entry.description,x.name);assert.ok(x.reason.length>40);assert.doesNotMatch(x.reason,/%\w+%/);}
  for(const x of groups.available)assert.equal(x.rank,null);
 }
});
test('offer comparison keeps unranked real drops separate and excludes other heroes',()=>{
 const g=m.plans(data,'gyrocopter')[0],choices=m.groups(g,context),unrated=choices.available[0];
 const result=m.compareOffers(g,'souvenir',['Napalm Array',unrated.name,'Stomping Metronome','unknown'],[],context);
 assert.deepEqual(result.ranked.map(x=>x.name),['Napalm Array']);
 assert.deepEqual(result.unrated.map(x=>x.name),[unrated.name]);
 assert.equal(m.compareOffers(g,'souvenir',[unrated.name],[],context).ranked.length,0);
});
test('shopping suggestion and comparison omit unavailable and already bought items',()=>{
 const original=m.plans(data,'gyrocopter')[0];
 const g={...original,core:['Bloodstone',...original.core]};
 assert.equal(pools.status(g.hero,'Bloodstone','item'),'absent');
 assert.equal(m.nextCore(g,['Mjollnir'],context),'Daedalus');
 const result=m.compareOffers(g,'item',['Bloodstone','Mjollnir','Daedalus'],['Mjollnir'],context);
 assert.deepEqual(result.ranked.map(x=>x.name),['Daedalus']);
});
test('saved shopping survives route changes without crossing hero inventories',()=>{
 const session=m.normalizeSession({hero:'lina',plan:'lina-alt',mode:'party',ownedByHero:{lina:['Mjollnir','Mjollnir','not-an-item'],gyrocopter:['Daedalus']}},data);
 assert.equal(session.plan,'lina-alt');assert.equal(session.mode,'party');
 assert.deepEqual(session.ownedByHero.lina,['Mjollnir']);assert.deepEqual(session.ownedByHero.gyrocopter,['Daedalus']);
 const switched=m.normalizeSession({...session,plan:'lina-main'},data);
 assert.deepEqual(switched.ownedByHero,session.ownedByHero);
 const invalid=m.normalizeSession({hero:'invoker',plan:'lina-alt',mode:'invented',ownedByHero:{lina:'Satanic'}},data);
 assert.equal(invalid.hero,'gyrocopter');assert.equal(invalid.plan,'gyrocopter-main');assert.equal(invalid.mode,'solo');assert.deepEqual(invalid.ownedByHero.lina,[]);
});
test('backstage advice responds to carried souvenir instead of inventing a fixed best offer',()=>{
 const g=m.plans(data,'largo')[0];
 const empty=m.backstageAdvice(g,'',context),core=m.backstageAdvice(g,'Stomping Metronome',context);
 assert.match(empty.text,/Stomping Metronome/);assert.match(core.text,/попадания|Попадания/);assert.match(core.text,/случайной/);
 const other=m.groups(g,context).available[0];assert.match(m.backstageAdvice(g,other.name,context).text,/не входит в приоритеты/);
 const h=p.roster.find(x=>x.id==='largo');assert.notEqual(m.runAdvice(g,h,'solo'),m.runAdvice(g,h,'party'));
 assert.doesNotMatch(m.runAdvice(g,h,'party'),/\d+%/);
});
