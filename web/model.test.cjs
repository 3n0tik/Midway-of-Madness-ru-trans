const test=require('node:test');
const assert=require('node:assert/strict');
const {search,normalize,toggle}=require('./model.js');
const entries=[{id:'one',name:'Сувенир',english:'Relic',description:'Gyrocopter',category:'souvenir'},{id:'two',name:'Примочка',english:'Augment',description:'Damage',category:'augment'}];
test('search combines category and case-insensitive terms',()=>{assert.equal(search(entries,'relic gyro','all').length,1);assert.equal(search(entries,'РЕЛИК','all').length,0);assert.equal(search(entries,'СУВЕНИР','souvenir').length,1);assert.equal(search(entries,'Relic','augment').length,0);});
test('saved builds reject missing ids and duplicates',()=>{let b=normalize({hero:'Axe',ids:['one','one','bad']},entries);assert.deepEqual(b.ids,['one']);assert.deepEqual(toggle(b,'two').ids,['one','two']);assert.deepEqual(toggle(b,'one').ids,[]);assert.deepEqual(normalize(null,entries).ids,[]);});
