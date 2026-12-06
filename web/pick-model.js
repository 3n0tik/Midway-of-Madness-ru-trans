(function(root){'use strict';
// Editorial estimates, not measured stats. Role order: frontline, waves, boss, control, support.
const roles=['Передняя линия','Зачистка волн','Урон по боссу','Контроль','Поддержка'];
const roster=[
['Crystal Maiden',1,[0,3,1,3,3],'Замедления, обездвиживание, помощь с маной.'],
['Dark Seer',1,[2,3,1,2,2],'Урон по группам, перемещение и стягивание врагов.'],
['Gyrocopter',1,[0,3,3,1,0],'Сильная зачистка и урон; нуждается в прикрытии.'],
['Hoodwink',1,[0,2,2,3,1],'Дистанционный урон и контроль.'],
['Kunkka',1,[3,2,2,3,1],'Выносливость и массовый контроль.'],
['Legion Commander',1,[3,2,3,1,2],'Передняя линия, урон и помощь союзникам.'],
['Lina',1,[0,3,3,2,0],'Взрывной и постоянный урон с дистанции.'],
['Timbersaw',1,[3,3,2,1,0],'Выносливая передняя линия и массовый урон.'],
['Axe',0,[3,2,2,3,0],'Передняя линия и контроль ближнего боя.'],
['Kez',0,[2,2,3,2,0],'Гибкий ближний урон и мобильность.'],
['Largo',0,[2,2,1,2,3],'Ориентир на поддержку команды и контроль.'],
['Marci',0,[2,1,3,2,2],'Ближний урон и усиление союзника.'],
['Mirana',0,[0,2,2,3,1],'Дистанционный контроль и мобильность.'],
['Muerta',0,[0,2,3,2,0],'Сильный дистанционный урон по одиночной цели.'],
['Sniper',0,[0,2,3,1,0],'Урон с безопасной дистанции при наличии прикрытия.'],
['Snapfire',0,[1,3,2,2,2],'Массовый урон и помощь с перемещением.'],
['Techies',0,[0,3,2,2,0],'Массовый магический урон и контроль пространства.'],
['Troll Warlord',0,[2,1,3,1,1],'Продолжительный урон по одиночным целям.'],
['Venomancer',0,[1,3,2,3,1],'Продолжительный массовый урон и замедления.'],
['Void Spirit',0,[1,3,2,2,0],'Мобильный массовый урон и контроль.']
].map(([name,starter,values,note])=>({id:name.toLowerCase().replace(/ /g,'-'),name,starter:!!starter,values,note}));
const profiles={balanced:[1.3,1.3,1.3,1,1.15],waves:[1.1,2.2,0.8,1.35,1],boss:[1.2,0.8,2.2,0.8,1.3]};
const targets=[3,5,5,4,3];
const byId=new Map(roster.map(h=>[h.id,h]));
function coverage(ids){return roles.map((_,i)=>ids.reduce((sum,id)=>sum+(byId.get(id)?.values[i]||0),0));}
function recommend(team,available,profile='balanced'){
 if(!Array.isArray(team)||team.length>3||new Set(team).size!==team.length||team.some(id=>!byId.has(id)))return [];
 const weights=profiles[profile]||profiles.balanced,base=coverage(team),allowed=new Set(available);
 return roster.filter(h=>allowed.has(h.id)&&!team.includes(h.id)).map(hero=>{
 const contribution=hero.values.map((v,i)=>Math.min(v,Math.max(0,targets[i]-base[i]))*weights[i]);
 // A small tie-break rewards utility beyond the initial role targets.
 const score=contribution.reduce((a,b)=>a+b,0)+hero.values.reduce((a,b,i)=>a+b*weights[i]*0.05,0);
 const reasons=roles.map((name,i)=>({name,value:contribution[i]})).filter(r=>r.value>0).sort((a,b)=>b.value-a.value);
 return {hero,score,reasons,coverage:coverage([...team,hero.id])};
 }).sort((a,b)=>b.score-a.score||a.hero.name.localeCompare(b.hero.name));
}
// The count is explicit: unfilled slots must not silently become an earlier pick.
function stage(count,slots){
 if(!Number.isInteger(count)||count<0||count>3||!Array.isArray(slots))return {ready:false,team:[],label:'Подбор героя',remaining:4};
 const team=slots.slice(0,count).filter(Boolean);
 const ready=team.length===count&&new Set(team).size===count&&team.every(id=>byId.has(id));
 return {ready,team,label:['Первый пик','Второй пик','Третий пик','Ласт пик'][count],remaining:4-count};
}
const api={roster,roles,profiles,targets,coverage,recommend,stage};if(typeof module!=='undefined'&&module.exports)module.exports=api;else root.MidwayPick=api;})(globalThis);