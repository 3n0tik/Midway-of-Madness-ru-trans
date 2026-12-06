const test=require('node:test');
const assert=require('node:assert/strict');
const p=require('./pick-model.js');
const all=p.roster.map(h=>h.id),starters=p.roster.filter(h=>h.starter).map(h=>h.id);
test('dated roster has 20 playable and eight starters',()=>{assert.equal(all.length,20);assert.equal(new Set(all).size,20);assert.equal(starters.length,8);assert.ok(!all.includes('arc-warden'));for(const h of p.roster){assert.equal(h.values.length,5);assert.ok(h.values.every(v=>Number.isInteger(v)&&v>=0&&v<=3));}});
test('reject incomplete and duplicate ally selections',()=>{assert.deepEqual(p.recommend(['lina'],all),[]);assert.deepEqual(p.recommend(['lina','lina','kunkka'],all),[]);assert.deepEqual(p.recommend(['lina','kunkka','unknown'],all),[]);});
test('filter unlocks and picked heroes',()=>{const team=['lina','gyrocopter','hoodwink'];const results=p.recommend(team,starters);assert.equal(results.length,5);assert.ok(results.every(r=>starters.includes(r.hero.id)&&!team.includes(r.hero.id)));assert.deepEqual(p.recommend(team,team),[]);});
test('three damage dealers need frontline and support',()=>{const team=['lina','gyrocopter','sniper'];const r=p.recommend(team,all);assert.ok(r[0].hero.values[0]>=2);assert.ok(r[0].reasons.some(x=>x.name==='Передняя линия'));assert.ok(r.every((v,i)=>i===0||r[i-1].score>=v.score));});
test('role priorities and custom available pool',()=>{const team=['timbersaw','axe','crystal-maiden'];const candidates=['gyrocopter','sniper'];const r=p.recommend(team,candidates,'boss');assert.equal(r.length,2);assert.ok(r.every(x=>Number.isFinite(x.score)&&x.hero.values[2]===3));assert.deepEqual(p.recommend(team,['sniper'],'boss').map(x=>x.hero.id),['sniper']);});
