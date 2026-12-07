const test=require('node:test');
const assert=require('node:assert/strict');
const D=require('./exchange-data.js'),M=require('./exchange-model.js');

test('verified snapshot keeps eight independent paths and the nonuniform AoE price',()=>{
 assert.equal(D.tracks.length,8);assert.equal(M.nodes.length,64);
 assert.equal(new Set(M.nodes.map(n=>n.gameId)).size,64);
 assert.equal(M.nodes.reduce((sum,n)=>sum+n.requires.length,0),56);
 assert.equal(M.cost(M.nodes.map(n=>n.id)),146);
 assert.equal(M.MAX_BUDGET,146);
 const complete=M.normalize({budget:M.MAX_BUDGET,selected:M.nodes.map(n=>n.id)});
 assert.equal(complete.selected.length,64);assert.equal(M.summary(complete).remaining,0);
 assert.equal(M.byId.get('aoe_bonus_1').cost,4);
 assert.equal(M.byId.get('starting_gold_1').value,25);
 for(const t of D.tracks){assert.equal(t.nodes.length,8);assert.deepEqual(t.nodes[0].requires,[]);for(let i=1;i<t.nodes.length;i++)assert.deepEqual(t.nodes[i].requires,[t.nodes[i-1].id]);}
});
test('choosing a distant node buys its required path with actual costs',()=>{
 const s=M.withBudget(M.normalize(null),20).state;
 const q=M.quote(s,'aoe_bonus_1');assert.equal(q.cost,12);assert.equal(q.ids.length,6);
 const result=M.toggle(s,'aoe_bonus_1');assert.equal(result.error,undefined);
 assert.equal(M.summary(result.state).spent,12);
 assert.equal(M.quote(result.state,'spell_lifesteal_1').cost,8);
 const full=M.toggle(result.state,'spell_lifesteal_1').state;
 assert.equal(M.summary(full).spent,20);assert.equal(M.summary(full).remaining,0);
});
test('insufficient budget is atomic, with no free prerequisite nodes',()=>{
 const s={schema:1,budget:11,selected:[]};const r=M.toggle(s,'aoe_bonus_1');assert.match(r.error,/1 очк/);assert.deepEqual(r.state,s);
 assert.equal(M.toggle({...s,budget:0},'starting_gold_1').state.selected.length,0);
});
test('removing a prerequisite removes only its descendants',()=>{
 let s={budget:40,selected:[]};s=M.toggle(s,'spell_lifesteal_1').state;s=M.toggle(s,'shop_slot_1').state;
 assert.equal(M.summary(s).spent,38);
 const r=M.toggle(s,'cooldown_1');assert.equal(r.removed.length,5);
 assert.equal(M.summary(r.state).spent,21);
 assert.ok(r.state.selected.includes('shop_slot_1'));assert.ok(r.state.selected.includes('cast_range_2'));
 assert.ok(!r.state.selected.includes('aoe_bonus_1'));
});
test('budget lowering never silently erases an existing plan',()=>{
 const s=M.toggle({budget:80,selected:[]},'shop_slot_1').state;
 assert.match(M.withBudget(s,17).error,/18 очк/);assert.deepEqual(M.withBudget(s,17).state,s);
 assert.equal(M.withBudget(s,18).error,undefined);
 for(const value of [-1,M.MAX_BUDGET+1,1.5,NaN])assert.ok(M.withBudget(s,value).error);
});
test('storage normalization discards injected IDs, incomplete paths and overspending',()=>{
 assert.deepEqual(M.normalize({budget:80,selected:['__proto__','shop_slot_1','starting_gold_1','starting_gold_1']}),{schema:1,budget:80,selected:['starting_gold_1']});
 assert.deepEqual(M.normalize({budget:0,selected:['starting_gold_1']}).selected,[]);
 assert.equal(M.normalize({budget:999,selected:[]}).budget,M.MAX_BUDGET);
 assert.ok(M.toggle(M.normalize(null),'unknown').error);
});
