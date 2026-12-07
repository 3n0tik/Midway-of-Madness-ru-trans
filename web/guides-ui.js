(function(){'use strict';
const data=globalThis.MidwayGuides,m=globalThis.MidwayGuideModel,p=globalThis.MidwayPick,$=id=>document.getElementById(id);
const context={pools:globalThis.MidwayGamePools,entries:globalThis.MIDWAY_CATALOG.entries};
function el(tag,txt,cls){const node=document.createElement(tag);if(txt!=null)node.textContent=txt;if(cls)node.className=cls;return node;}
function button(txt,handler,cls){const b=el('button',txt,cls);b.type='button';b.addEventListener('click',handler);return b;}
const hero=$('guide-hero'),plan=$('guide-plan'),kind=$('offer-kind'),section=$('guides');
const sessionKey='midway.guide.session.v1';let raw=null,canStore=true;
try{raw=JSON.parse(localStorage.getItem(sessionKey));}catch(_){canStore=false;}
let session=m.normalizeSession(raw,data),offers=new Set(),inspectedSouvenir='',carriedSouvenir='';
for(const h of globalThis.MidwayHeroGallery.allHeroes()){const option=new Option(h.name+(h.future?' — следующая глава':''),h.id);option.disabled=!!h.future;hero.append(option);}

const galleryDetails=el('details',null,'guide-hero-picker');galleryDetails.open=true;
const gallerySummary=el('summary','Выбрать героя');galleryDetails.append(gallerySummary);
$('guide-hero-gallery').before(galleryDetails);galleryDetails.append($('guide-hero-gallery'));
// The select remains a functional compatibility control; the visible buttons
// expose the same choices without making the user choose a route twice.
plan.closest('label').hidden=true;

const modeSwitch=el('div',null,'guide-mode-switch');modeSwitch.id='guide-mode-switch';modeSwitch.setAttribute('role','group');modeSwitch.setAttribute('aria-label','Состав команды');
for(const [id,label] of [['solo','Соло с рандомами'],['party','Пати с друзьями']]){const b=button(label,()=>{session.mode=id;save();render();});b.dataset.guideMode=id;modeSwitch.append(b);}
galleryDetails.before(modeSwitch);
const tabs=el('div',null,'guide-plan-tabs');tabs.id='guide-plan-tabs';tabs.setAttribute('role','group');tabs.setAttribute('aria-label','Сборки героя');$('guide-overview').before(tabs);
const tactical=el('div',null,'guide-context');tactical.id='guide-context';$('guide-overview').after(tactical);
// Keep the most useful decisions ahead of the long reference lists.
for(const id of ['guide-souvenirs','guide-augments']){const node=$(id),heading=node.previousElementSibling;const anchor=id==='guide-souvenirs'?tactical:$('guide-souvenirs');if(heading?.tagName==='H2')anchor.after(heading,node);}
const backstage=el('section',null,'guide-backstage');backstage.id='guide-backstage';backstage.setAttribute('aria-labelledby','guide-backstage-title');$('guide-augments').after(backstage);
for(const id of ['guide-actual-items','guide-relics']){const node=$(id);let heading=node.previousElementSibling;while(heading&&heading.tagName!=='H2')heading=heading.previousElementSibling;if(!heading)continue;const detail=el('details',null,'guide-reference');detail.append(el('summary',heading.textContent));heading.before(detail);let next=heading.nextSibling;while(next&&next!==node){const after=next.nextSibling;detail.append(next);next=after;}detail.append(node);heading.remove();}
const storageNote=el('p',null,'muted guide-storage-note');storageNote.id='guide-storage-note';$('guide-source').after(storageNote);
kind.querySelector('option[value="augment"]').textContent='Примочки по эффекту';
const offerSearch=el('input');offerSearch.type='search';offerSearch.id='guide-offer-search';offerSearch.placeholder='Поиск по названию';offerSearch.setAttribute('aria-label','Найти вариант для сравнения');offerSearch.addEventListener('input',filterOffers);$('guide-offers').before(offerSearch);

function current(){return data.find(g=>g.id===plan.value);}
function owned(){return session.ownedByHero[hero.value]||[];}
function save(){try{localStorage.setItem(sessionKey,JSON.stringify(session));canStore=true;}catch(_){canStore=false;}}
function setHero(id,requestedPlan){
 if(!p.roster.some(h=>h.id===id))return;
 const changed=session.hero!==id;hero.value=id;session.hero=id;
 globalThis.MidwayHeroGallery.render($('guide-hero-gallery'),selected=>{setHero(selected);galleryDetails.open=false;tabs.scrollIntoView({block:'start'});},id);
 gallerySummary.textContent='Герои · '+p.roster.find(h=>h.id===id).name;
 const routes=m.plans(data,id);plan.replaceChildren(...routes.map(g=>new Option(g.skill+(g.kind==='main'?' — основной':' — альтернатива'),g.id)));
 plan.value=routes.some(g=>g.id===requestedPlan)?requestedPlan:routes[0].id;session.plan=plan.value;
 offers.clear();offerSearch.value='';inspectedSouvenir='';if(changed)carriedSouvenir='';save();render();
}
function selectPlan(id){if(!m.plans(data,hero.value).some(g=>g.id===id))return;plan.value=id;session.plan=id;offers.clear();offerSearch.value='';inspectedSouvenir='';save();render();}
function mini(name,desc,category='item'){
 const card=el('article',null,'card'),entry=m.entryFor(name,category,context.entries);
 if(category!=='ability'||entry)card.append(globalThis.MidwayIcons.icon(category,name,entry?.id));card.append(el('h3',name));
 if(entry?.name&&entry.name!==name)card.append(el('small',entry.name,'muted'));
 if(desc)card.append(el('p',desc,'muted'));return card;
}
function toggleOwned(name,checked){const next=new Set(owned());if(checked)next.add(name);else next.delete(name);session.ownedByHero[hero.value]=[...next];save();render();}
function purchaseControl(name){const label=el('label',null,'unlock'),c=el('input');c.type='checkbox';c.checked=owned().includes(name);c.addEventListener('change',()=>toggleOwned(name,c.checked));label.append(c,el('span','Уже собрано'));return label;}
function render(){
 const g=current();if(!g)return;const h=p.roster.find(x=>x.id===g.hero),next=m.nextCore(g,owned(),context);
 modeSwitch.querySelectorAll('button').forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.guideMode===session.mode)));
 tabs.replaceChildren(...m.plans(data,g.hero).map(route=>{const b=button('',()=>selectPlan(route.id),'guide-plan-tab');b.setAttribute('aria-pressed',String(route.id===g.id));b.dataset.planId=route.id;b.append(el('strong',route.skill),el('small',route.kind==='main'?'Основной маршрут':'Другая специализация','tag'));return b;}));
 const title=el('div',null,'guide-intro');title.append(globalThis.MidwayIcons.icon('hero',h.name,g.hero),el('span',session.mode==='party'?'ПАТИ · '+g.skill:'СОЛО · '+g.skill,'tag'),el('h2',h.name),el('p',g.note));
 const focus=el('div',null,'guide-focus');if(next)focus.append(globalThis.MidwayIcons.icon('item',next));focus.append(el('span','СЛЕДУЮЩИЙ КЛЮЧЕВОЙ СЛОТ','tag'),el('h2',next||'Доступный маршрут собран'),el('p',next?'Сверь цену, компоненты и текущую потребность в защите.':'Проверь ситуативные замены и запас выживаемости.','muted'));
 $('guide-overview').replaceChildren(title,focus);
 const skill=mini(g.skill,'Приоритет улучшений: '+g.augments.join(' → ')+'.','ability');skill.classList.add('guide-skill-focus');skill.prepend(el('span','ОСНОВА СБОРКИ','tag'));
 const teamwork=el('article',null,'card guide-team-advice');teamwork.append(el('span',session.mode==='party'?'ИГРА В ПАТИ':'ИГРА С РАНДОМАМИ','tag'),el('h3','Как действовать в команде'),el('p',m.runAdvice(g,h,session.mode)),el('p',h.note,'muted'));tactical.replaceChildren(skill,teamwork);
 renderSouvenirs();renderAugments();renderBackstage();renderRoute();renderReferences();renderOffers();
 const link=el('a','Источник маршрута ↗');link.href=g.source;link.target='_blank';link.rel='noopener noreferrer';$('guide-source').replaceChildren(el('span','Маршрут обновлён '+g.verified+' · '),link,el('span',' · доступность и механики сувениров сверены с игровым снимком. Порядок выбора — редакционная рекомендация.'));
 storageNote.textContent=canStore?'Отмеченные покупки сохраняются в этом браузере отдельно для каждого героя. Переключение сборки их не стирает.':'Браузер не разрешил сохранение. Покупки останутся отмеченными до закрытия страницы.';
 document.dispatchEvent(new CustomEvent('midway-guide-change',{detail:{hero:g.hero,plan:g.id,mode:session.mode}}));
}
function renderRoute(){
 const g=current(),early=el('article',null,'card guide-early');early.append(el('span','СТАРТ','tag'),el('h3','Ранние покупки'));
 for(const name of g.early){const line=el('div',null,'guide-line');line.append(globalThis.MidwayIcons.icon('item',name),el('span',name));early.append(line);}
 early.append(el('p','Выбирай компоненты под доступный предмет, а не все сразу.','muted'));
 if(owned().length)early.append(button('Снять отметки закупки',()=>{session.ownedByHero[hero.value]=[];save();render();},'secondary'));
 $('guide-route').replaceChildren(early);
 for(const [i,name] of [g.boots,...g.core].entries()){
  const card=mini(name,i===0?'Обувь':i===1?'Первый ключевой слот':'Следующий ориентир '+i),status=context.pools.status(g.hero,name,'item',context.entries);card.classList.toggle('is-owned',owned().includes(name));card.prepend(el('span',owned().includes(name)?'СОБРАНО':String(i+1).padStart(2,'0'),'tag'));
  if(status==='absent')card.append(el('p','Нет в индивидуальном пуле. Не включён в автоматический выбор следующей покупки.','note muted'));
  else if(status==='main')card.append(el('p','В пуле героя','tag'));
  else card.append(el('p','Наличие компонентов проверь в лавке','muted'));
  card.append(purchaseControl(name));$('guide-route').append(card);
 }
}
function renderReferences(){
 const g=current(),actual=context.pools.data.heroes[g.hero];
 $('guide-actual-items').replaceChildren(...actual.items.map(id=>mini(context.pools.data.items[id],'Подтверждён в индивидуальном пуле')));
 const relics=globalThis.MidwayProgressData.relics,pools=globalThis.MidwayRelicPools;
 $('guide-relics').replaceChildren(...pools.forHero(relics,g.hero).map(r=>{const box=mini(r.name,r.price.toLocaleString('ru-RU')+' золота','relic');for(const route of r.components){box.append(el('p',route.join(' + ')+(r.recipe?' + рецепт '+r.recipe:''),'muted'));const missing=pools.missingComponents(route,owned());box.append(el('p',missing.length?'Компоненты без отметки: '+missing.join(' + '):'Все указанные компоненты отмечены','tag'));}return box;}));
 $('guide-alts').replaceChildren(...g.alternatives.map(a=>{const box=mini(a.name,a.when),status=context.pools.status(g.hero,a.name,'item',context.entries);if(status==='absent')box.append(el('p','Не подтверждён в индивидуальном пуле','note muted'));box.append(purchaseControl(a.name));return box;}));
}
function renderSouvenirs(){
 const g=current(),sets=m.groups(g,context),all=[...sets.priority,...sets.available],container=$('guide-souvenirs');container.replaceChildren();
 if(!all.some(x=>x.name===inspectedSouvenir))inspectedSouvenir=all[0]?.name||'';
 const detail=el('article',null,'card souvenir-detail');detail.id='guide-souvenir-detail';detail.setAttribute('aria-live','polite');
 function inspect(name){inspectedSouvenir=name;const item=all.find(x=>x.name===name);if(!item)return;container.querySelectorAll('[data-souvenir]').forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.souvenir===name)));detail.replaceChildren(globalThis.MidwayIcons.icon('souvenir',name,item.entry?.id),el('span',item.rank===null?'В ПУЛЕ · БЕЗ ОЦЕНКИ':item.rank===1?'ОСНОВА МАРШРУТА':'ПРИОРИТЕТ МАРШРУТА','tag'),el('h3',item.entry?.name||name));if(item.entry?.name!==name)detail.append(el('small',name,'muted'));detail.append(el('p',item.reason),el('p',item.availability==='main'?'Основной пул героя':'Дополнительный пул героя','muted'));
  detail.append(button(carriedSouvenir===name?'Уже выбран для совета Помятыша':'Этот сувенир у меня',()=>{carriedSouvenir=name;renderBackstage();inspect(name);},'secondary'));
 }
 function group(label,items,extraClass){if(!items.length)return;const block=el('section',null,'souvenir-group '+extraClass);block.append(el('h3',label));const strip=el('div',null,'souvenir-strip');for(const x of items){const b=button('',()=>inspect(x.name),'souvenir-tile');b.dataset.souvenir=x.name;b.title=(x.entry?.name||x.name)+' · '+x.reason;b.setAttribute('aria-label',(x.entry?.name||x.name)+(x.entry?.name!==x.name?' — '+x.name:''));b.setAttribute('aria-pressed',String(x.name===inspectedSouvenir));b.append(globalThis.MidwayIcons.icon('souvenir',x.name,x.entry?.id));strip.append(b);}block.append(strip);container.append(block);}
 group('Приоритет этой сборки',sets.priority,'priority');container.append(detail);
 if(sets.available.length){const more=el('details',null,'souvenir-more');more.append(el('summary','Остальные '+sets.available.length+' сувениров в пуле'));container.append(more);group('По ситуации · без заданного порядка',sets.available,'situational');more.append(container.lastElementChild);}
 container.append(el('p','Нажми на иконку, чтобы увидеть механику и условия выбора. Порядок отражает маршрут сборки; отсутствующая оценка не означает, что сувенир плохой.','muted'));
 inspect(inspectedSouvenir);
}
function renderAugments(){const g=current();$('guide-augments').replaceChildren(...g.augments.map((name,i)=>{const row=el('article',null,'guide-line guide-augment');row.append(el('span',String(i+1).padStart(2,'0'),'tag'),el('div',name),el('small',g.skill,'muted'));return row;}));}
function renderBackstage(){
 const g=current(),choices=m.offerChoices(g,'souvenir',context);if(!choices.some(x=>x.name===carriedSouvenir))carriedSouvenir='';
 const heading=el('h2','Закулисье');heading.id='guide-backstage-title';const label=el('label','Какой сувенир уже есть?');label.htmlFor='guide-carried-souvenir';const select=el('select');select.id='guide-carried-souvenir';select.append(new Option('Пока не выбран',''),...choices.map(x=>new Option((x.entry?.name||x.name)+(x.entry?.name!==x.name?' · '+x.name:''),x.name)));select.value=carriedSouvenir;select.addEventListener('change',()=>{carriedSouvenir=select.value;renderBackstage();});label.append(select);
 const advice=m.backstageAdvice(g,carriedSouvenir,context),crumpy=el('article',null,'card');crumpy.append(el('span','ПОМЯТЫШ','tag'),el('h3',advice.title),el('p',advice.text),el('p','На старте поговори с Помятышем до распределения очков способностей.','muted'));
 const life=el('article',null,'card');life.append(el('span','АСМОДЕЛЬ','tag'),el('h3','Цена сделки — слот жизни'),el('p','Обмен может дать золото, скидку в лавке или Unwavering Condition, но уменьшает максимальное число жизней. Оцени, переживёт ли команда следующий этап без этого запаса.'),el('p','У скидки также есть штраф к максимальной мане. Учитывай его, если сборка держится на частых заклинаниях.','muted'));
 const shop=el('article',null,'card'),next=m.nextCore(g,owned(),context);shop.append(el('span','ПЕРЕД ВЫХОДОМ','tag'),el('h3',next?'Ориентир: '+next:'Проверь готовность команды'),el('p','Проверь здоровье, ману, свободные слоты и нужный защитный предмет. Сравнение ниже поможет выбрать из реально предложенных вариантов.'));
 backstage.replaceChildren(heading,label,crumpy,life,shop);
}
function renderOffers(){
 const g=current(),list=m.offerChoices(g,kind.value,context);const valid=new Set(list.map(x=>x.name));offers=new Set([...offers].filter(n=>valid.has(n)&&!(kind.value==='item'&&owned().includes(n))));
 $('guide-offers').replaceChildren(...list.map(x=>{const label=el('label',null,'unlock'),c=el('input');c.type='checkbox';c.checked=offers.has(x.name);c.disabled=kind.value==='item'&&owned().includes(x.name);c.addEventListener('change',()=>{if(c.checked)offers.add(x.name);else offers.delete(x.name);choice();});label.append(c);if(kind.value!=='augment')label.append(globalThis.MidwayIcons.icon(kind.value,x.name,x.entry?.id));label.append(el('span',x.entry?.name||x.name));label.title=x.name+' · '+x.reason;label.dataset.search=[x.name,x.entry?.name||''].join(' ').toLowerCase();if(x.rank===null)label.append(el('small','без приоритета','muted'));return label;}));filterOffers();choice();
}
function filterOffers(){const q=offerSearch.value.trim().toLowerCase();$('guide-offers').querySelectorAll('label').forEach(label=>{label.hidden=!label.dataset.search.includes(q);});}
function choice(){
 const g=current(),result=m.compareOffers(g,kind.value,[...offers],kind.value==='item'?owned():[],context),target=$('guide-choice');target.replaceChildren();
 if(!offers.size){target.append(el('p','Отметь варианты, которые действительно видишь в игре.','muted'));return;}
 if(result.ranked.length){const first=result.ranked[0],card=mini(first.name,first.reason,kind.value);card.prepend(el('span','ПРИОРИТЕТ СРЕДИ ВЫБРАННОГО','tag'));target.append(card);for(const x of result.ranked.slice(1))target.append(el('p','Запасной: '+x.name+' — '+x.reason,'guide-line'));}
 else target.append(el('p','Для этих вариантов нет заданного приоритета. Сравни их эффекты с потребностями сборки; лучший вариант автоматически не выбран.','muted'));
 for(const x of result.unrated)target.append(mini(x.name,x.reason+' В этом маршруте отдельная оценка не задана.',kind.value));
 if(result.ranked.length&&result.unrated.length)target.append(el('p','Рекомендация сравнивает только варианты с заданным приоритетом. Неоценённые сувениры могут оказаться полезнее в текущем забеге.','note muted'));
}
hero.addEventListener('change',()=>{setHero(hero.value);galleryDetails.open=false;});plan.addEventListener('change',()=>selectPlan(plan.value));kind.addEventListener('change',()=>{offers.clear();offerSearch.value='';renderOffers();});
$('guide-to-build').addEventListener('click',()=>{$('hero').value=p.roster.find(h=>h.id===hero.value).name;$('hero').dispatchEvent(new Event('input',{bubbles:true}));location.hash='build';});
globalThis.MidwayOpenGuide=id=>{setHero(id);galleryDetails.open=false;location.hash='guides';};
setHero(session.hero,session.plan);
})();
