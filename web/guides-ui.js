(function(){'use strict';
const data=globalThis.MidwayGuides,m=globalThis.MidwayGuideModel,p=globalThis.MidwayPick,$=id=>document.getElementById(id);
function el(tag,txt,cls){const node=document.createElement(tag);if(txt!=null)node.textContent=txt;if(cls)node.className=cls;return node;}
const hero=$('guide-hero'),plan=$('guide-plan'),kind=$('offer-kind');
for(const h of [...p.roster].sort((a,b)=>a.name.localeCompare(b.name)))hero.append(new Option(h.name,h.id));
const owned=new Set(),offers=new Set();
function current(){return data.find(g=>g.id===plan.value);}
function setHero(id){if(!p.roster.some(h=>h.id===id))return;hero.value=id;plan.replaceChildren(...m.plans(data,id).map(g=>new Option(g.skill+(g.kind==='main'?' — основной':' — альтернатива'),g.id)));reset();}
function reset(){owned.clear();offers.clear();render();}
function mini(name,desc,kind='item'){const card=el('article',null,'card');const entry=globalThis.MIDWAY_CATALOG.entries.find(e=>e.english===name&&e.category===kind);card.append(globalThis.MidwayIcons.icon(kind,name,entry?.id),el('h3',name),el('p',desc,'muted'));return card;}
function render(){const g=current();if(!g)return;
 const title=el('div',null,'guide-intro');title.append(globalThis.MidwayIcons.icon('hero',p.roster.find(h=>h.id===g.hero).name,g.hero),el('span','СБОРКА · '+g.skill,'tag'),el('h2',p.roster.find(h=>h.id===g.hero).name),el('p',g.note));const focus=el('div',null,'guide-focus');focus.append(globalThis.MidwayIcons.icon('item',m.nextCore(g,[...owned])||'Готово'),el('span','СЛЕДУЮЩИЙ КЛЮЧЕВОЙ СЛОТ','tag'),el('h2',m.nextCore(g,[...owned])||'Основной маршрут собран'),el('p','Без учёта текущей цены и выпадения компонентов.','muted'));$('guide-overview').replaceChildren(title,focus);
 const early=mini('Ранние покупки',g.early.join(' · '));$('guide-route').replaceChildren(early);
 for(const [i,name] of [g.boots,...g.core].entries()){const item=mini(name,i===0?'Обувь':i===1?'Первый ключевой слот':'Следующий ориентир '+i);if(globalThis.MidwayRelicPools.eligible(name,g.hero)===false)item.append(el('p','В опубликованном пуле героя отсутствует — проверь доступность или выбери альтернативу.','note muted'));const label=el('label',null,'unlock');const c=el('input');c.type='checkbox';c.checked=owned.has(name);c.addEventListener('change',()=>{if(c.checked)owned.add(name);else owned.delete(name);render();});label.append(c,el('span','Уже собрано'));item.append(label);$('guide-route').append(item);}
 const relics=globalThis.MidwayProgressData.relics,pools=globalThis.MidwayRelicPools;$('guide-relics').replaceChildren(...pools.forHero(relics,g.hero).map(r=>{const box=mini(r.name,r.price.toLocaleString('ru-RU')+' золота','relic');for(const route of r.components)box.append(el('p',route.join(' + ')+(r.recipe?' + рецепт '+r.recipe:''),'muted'));return box;}));$('guide-alts').replaceChildren(...g.alternatives.map(a=>mini(a.name,a.when)));
 $('guide-souvenirs').replaceChildren(...g.souvenirs.map((n,i)=>mini(n,i===0?'Предпочтительный старт':'Запасной вариант № '+i,'souvenir')));
 $('guide-augments').replaceChildren(...g.augments.map((n,i)=>el('div',(i+1)+'. '+g.skill+' · '+n,'guide-line')));
 const link=el('a','BattlePass — страница героя ↗');link.href=g.source;$('guide-source').replaceChildren(el('span','Проверка доступности и ориентиров: '+g.verified+' · '),link,el('span',' · порядок и условия замен — наша эвристика.'));
 renderOffers();
}
function renderOffers(){const g=current();if(!g)return;const list=m.options(g,kind.value);$('guide-offers').replaceChildren(...list.map(x=>{const label=el('label',null,'unlock');const c=el('input');c.type='checkbox';c.checked=offers.has(x.name);c.disabled=kind.value==='item'&&owned.has(x.name);c.addEventListener('change',()=>{if(c.checked)offers.add(x.name);else offers.delete(x.name);choice();});const iconKind=kind.value==='souvenir'?'souvenir':kind.value==='augment'?'augment':'item';const entry=globalThis.MIDWAY_CATALOG.entries.find(e=>e.english===x.name&&e.category===iconKind);label.append(c,globalThis.MidwayIcons.icon(iconKind,x.name,entry?.id),el('span',x.name));return label;}));choice();}
function choice(){const ranked=m.rankOffers(current(),kind.value,[...offers],kind.value==='item'?[...owned]:[]);$('guide-choice').replaceChildren(el('p',ranked.length?'Приоритет среди выбранного: '+ranked[0].name+' — '+ranked[0].reason:'Отметь хотя бы один доступный вариант.','muted'),...ranked.slice(1).map(x=>el('div','Запасной: '+x.name+' — '+x.reason,'guide-line')));}
hero.addEventListener('change',()=>setHero(hero.value));plan.addEventListener('change',reset);kind.addEventListener('change',()=>{offers.clear();renderOffers();});
$('guide-to-build').addEventListener('click',()=>{$('hero').value=p.roster.find(h=>h.id===hero.value).name;$('hero').dispatchEvent(new Event('input',{bubbles:true}));location.hash='build';});
globalThis.MidwayOpenGuide=id=>{setHero(id);location.hash='guides';};
setHero('gyrocopter');
})();