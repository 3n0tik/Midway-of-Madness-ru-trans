(function(){'use strict';
const d=globalThis.MidwayProgressData,m=globalThis.MidwayProgressModel,p=globalThis.MidwayPick,store=globalThis.MidwayProgress,icons=globalThis.MidwayIcons,$=id=>document.getElementById(id);
const verified=globalThis.MidwayGamePools,pools=globalThis.MidwayRelicPools;
const souvenirEntries=globalThis.MIDWAY_CATALOG.entries.filter(verified.isActiveSouvenir);
const roster=m.heroes(p.roster,d).sort((a,b)=>Number(!!a.future)-Number(!!b.future)||a.name.localeCompare(b.name));
for(const h of roster)$('relic-hero').append(new Option(h.name+(h.future?' (следующая глава)':''),h.id));
for(const [i,name] of d.difficulty.entries())$('progress-difficulty').append(new Option((i+1)+'. '+name+' и выше',String(i)));
let limit=36;
function el(tag,txt,cls){const node=document.createElement(tag);if(txt!=null)node.textContent=txt;if(cls)node.className=cls;return node;}
function update(field,value){store.set({...store.get(),[field]:value});}
function checkbox(label,checked,callback,disabled=false){const box=el('label',null,'unlock');const c=el('input');c.type='checkbox';c.checked=checked;c.disabled=disabled;c.addEventListener('change',()=>callback(c.checked));box.append(c,el('span',label));return box;}
function card(kind,name,id){const box=el('article',null,'card');const head=el('div',null,'icon-heading');head.append(icons.icon(kind,name,id),el('h3',name));box.append(head);return box;}
function stat(name,value){const box=el('div',null,'stat');box.append(el('strong',value),el('span',name,'muted'));return box;}
function sourceMark(game){return el('span',game?'ИЗ СНИМКА DOTA':'РУЧНАЯ ОТМЕТКА','progress-source');}
function collectionControl(box,state,field,id,label){
 const s=m.current(state),game=state.view==='game'&&state.game;
 if(game){const isKnown=m.known(state,field);box.append(el('p',!isKnown?'Нет данных в снимке':s[field].includes(id)?'✓ Получено':'Ещё не получено','collection-state '+(!isKnown?'is-unknown':s[field].includes(id)?'is-done':'is-missing')));}
 else box.append(checkbox(label,s[field].includes(id),()=>update(field,m.toggle(store.get()[field],id))));
}
function count(state,field,total){return m.known(state,field)?m.current(state)[field].length+'/'+total:'— / '+total;}
function renderHero(h,state){
 const s=m.current(state),game=state.view==='game'&&state.game,box=card('hero',h.name,h.id);
 box.dataset.heroId=h.id;
 if(h.future){box.classList.add('future-hero');box.append(el('p','Следующая глава','hero-state is-future'),el('p','Портрет уже здесь. Герой появится в списке доступных после открытия главы.','muted'));return box;}
 const status=m.heroStatus(state,h.id),best=m.bestEvidence(state,h.id);box.classList.add('hero-progress-card','hero-'+status);
 box.append(el('span',status==='done'?'Цель закрыта':status==='unknown'?'Нет подтверждения':'Впереди победа','hero-state is-'+status));
 if(h.starter)box.append(el('p','Стартовый герой','muted'));
 else if(game)box.append(el('p',!m.known(state,'unlocked')?'Открытие: нет данных':s.unlocked.includes(h.id)?'Герой открыт':'Герой ещё не открыт','muted'));
 else box.append(checkbox('Открыт',s.unlocked.includes(h.id),()=>update('unlocked',m.toggle(store.get().unlocked,h.id))));
 const levels=el('div',null,'difficulty-stamps');levels.setAttribute('aria-label','Победы на сложности или выше');
 for(let level=2;level<=5;level++){
  const value=m.heroStatus(state,h.id,level),stamp=el('span',String(level+1)+' '+(value==='done'?'✓':value==='unknown'?'?':'—'),'difficulty-stamp '+value+(state.threshold===level?' selected':''));
  stamp.title=d.difficulty[level]+' и выше: '+(value==='done'?'есть победа':value==='unknown'?'нет данных':'победа не отмечена');stamp.setAttribute('aria-label',stamp.title);levels.append(stamp);
 }
 box.append(levels);
 if(game){box.append(el('p',best==null?'Данных о лучшей победе пока нет.':'Подтверждена победа: '+(best+1)+'+ · '+(d.difficulty[best]||'Безумие'),'muted'));box.append(sourceMark(true));}
 else{
  const label=el('label','Лучшая победа');const select=el('select');select.append(new Option('Нет отметки','-1'),...d.difficulty.map((v,i)=>new Option((i+1)+'. '+v,String(i))));
  if(best>5)select.append(new Option((best+1)+'. Безумие',String(best)));
  select.value=String(s.wins[h.id]??-1);select.addEventListener('change',()=>{const wins={...store.get().wins};if(select.value==='-1')delete wins[h.id];else wins[h.id]=Number(select.value);update('wins',wins);});label.append(select);box.append(label);
 }
 const guide=el('button','Гайд по герою','text-button');guide.type='button';guide.addEventListener('click',()=>globalThis.MidwayOpenGuide(h.id));box.append(guide);return box;
}
function renderHeroes(){
 const state=store.get(),s=m.current(state),threshold=state.threshold,done=m.completed(state,p.roster),unknown=p.roster.filter(h=>m.heroStatus(state,h.id)==='unknown').length;
 $('progress-difficulty').value=String(threshold);
 $('difficulty-explanation').textContent='Уровень '+(threshold+1)+' · '+d.difficulty[threshold]+'. Зачёт — победа на этой сложности или выше. '+(state.view==='game'?'Знак «?» означает, что снимок не содержит подтверждения для этой сложности.':'Измени лучшую победу в карточке — прогресс сохранится автоматически.');
 $('hero-completion-label').textContent=done+' из 20 текущих героев'+(unknown?' · без данных: '+unknown:'')+' · ещё 9 ждут следующей главы';
 $('hero-completion').value=done;
 const next=m.missingHeroes(state,p.roster,threshold);
 $('progress-next').replaceChildren(el('h3','Кого взять следующим?'),el('p',next.length?'У этих открытых героев ещё нет отмеченной победы на '+(threshold+1)+'+. Выбери героя и открой маршрут сборки.':unknown?'Обнови снимок Dota или переключись на ручные отметки, чтобы выбрать следующую цель.':'Открытые герои закрыты на выбранной сложности. Можно поднять уровень испытания или открыть нового героя.'));
 for(const h of next.slice(0,4)){const b=el('button',null,'next-hero secondary');b.append(icons.icon('hero',h.name,h.id),el('span',h.name));b.addEventListener('click',()=>globalThis.MidwayOpenGuide(h.id));$('progress-next').append(b);}
 const mode=$('hero-progress-filter').value,query=$('hero-progress-query').value.trim().toLowerCase();
 const found=roster.filter(h=>(!query||[h.id,h.name].join(' ').toLowerCase().includes(query))&&(mode==='all'||mode==='unlocked'&&!h.future&&(h.starter||s.unlocked.includes(h.id))||!h.future&&m.heroStatus(state,h.id)===mode));
 $('progress-heroes').replaceChildren(...found.map(h=>renderHero(h,state)));
 $('hero-results').textContent='Показано '+found.length+' из 29 героев.';
 if(!found.length)$('progress-heroes').append(el('p','Ничего не найдено. Измени фильтр или имя героя.','empty-state'));
}
function renderAchievements(){
 const state=store.get(),s=m.current(state),hints=m.hints(state,p.roster,d),known=m.known(state,'achievements');
 $('progress-hints').textContent=!known?'Снимок пока не содержит статусы достижений. Они не подставляются из ручных отметок.':hints.length?'Стоит проверить в игре: '+d.achievements.filter(a=>hints.includes(a.id)).map(a=>a.name).join(' · ')+'. Подсказка не выдаёт достижение автоматически.':state.view==='game'?'Статусы загружены из снимка аккаунта. Награду можно забрать в Dota.':'Отмечай достижения, которые засчитаны в Dota.';
 const mode=$('achievement-filter').value,query=$('achievement-query').value.trim().toLowerCase();
 const found=d.achievements.filter(a=>(!query||[a.name,a.condition,a.reward].join(' ').toLowerCase().includes(query))&&(mode==='all'||mode===a.group||known&&((mode==='done'&&s.achievements.includes(a.id))||(mode==='missing'&&!s.achievements.includes(a.id)))));
 $('progress-achievements').replaceChildren(...found.map(a=>{const box=card('achievement',a.name);if(s.achievements.includes(a.id)&&known)box.classList.add('collection-done');box.append(el('span',a.group==='wins'?'ПОБЕДЫ':a.group==='run'?'ИСПЫТАНИЕ ЗАБЕГА':a.group==='collection'?'КОЛЛЕКЦИЯ':'СЧЁТЧИК','tag'),el('p',a.condition),el('p','Награда: '+a.reward,'reward-line'));collectionControl(box,state,'achievements',a.id,'Засчитано в игре');return box;}));
 if(!found.length)$('progress-achievements').append(el('p','Подходящих достижений нет. Измени фильтр.','empty-state'));
 if(state.view==='game'&&state.game){
  $('progress-counters').replaceChildren(...[['gamesPlayed','Забегов'],['gamesBeaten','Побед над Кольяччи'],['kills','Убито врагов'],['damage','Нанесено урона'],['heal','Исцелено здоровья'],['gold','Заработано золота']].map(([key,title])=>stat(title,s.stats[key]!=null?BigInt(s.stats[key]).toLocaleString('ru-RU'):'—')));
 }else $('progress-counters').replaceChildren(...[['upgrade','Очки улучшений',80],['kills','Убитые враги',10000],['heal','Исцеление',1000000],['gold','Золото',1000000]].map(([key,title,max])=>{const box=el('div',null,'card');const label=el('label',title+' / '+max.toLocaleString('ru-RU'));const input=el('input');input.type='number';input.min='0';input.max=String(max);input.step='1';input.value=String(s[key]);input.addEventListener('change',()=>update(key,Number(input.value)));label.append(input);box.append(label);return box;}));
}
function renderRelics(){
 const state=store.get(),s=m.current(state),rf=$('relic-filter').value,rh=$('relic-hero').value,known=m.known(state,'relics');
 const filtered=d.relics.filter(r=>(rh==='all'||pools.eligible(r.name,rh)===true)&&(rf==='all'||rf==='required'&&verified.relicRequired(r.name)||known&&(rf==='done'&&s.relics.includes(r.name)||rf==='missing'&&!s.relics.includes(r.name))));
 $('relic-pool-status').textContent='Показано '+filtered.length+' из '+d.relics.length+' реликвий.'+(!known?' Получение не загружено из Dota.':'');
 $('progress-relics').replaceChildren(...filtered.map(r=>{
  const box=card('relic',r.name);box.append(el('p',r.price.toLocaleString('ru-RU')+' золота','tag'));if(!verified.relicRequired(r.name))box.append(el('span','Бонусная · вне достижения','optional-badge'));
  const heroes=pools.heroesFor(r.name,roster),details=el('details');details.append(el('summary','В пуле '+heroes.length+' из 29 героев'));const group=el('div',null,'pool-heroes');
  for(const h of heroes){const node=el('span',null,'pool-hero'+(h.future?' future-hero':''));node.append(icons.icon('hero',h.name,h.id),el('span',h.name+(h.future?' · будущий':'')));group.append(node);}details.append(group);box.append(details);
  for(const route of r.components){const line=el('div',null,'recipe-line');for(const [i,component] of route.entries()){if(i)line.append(el('span','+','recipe-plus'));const node=el('span',null,'recipe-component');node.append(icons.icon('item',component),el('span',component));line.append(node);}if(r.recipe)line.append(el('span','+ рецепт '+r.recipe,'muted'));box.append(line);}
  collectionControl(box,state,'relics',r.name,'Создана');return box;
 }));
 if(!filtered.length)$('progress-relics').append(el('p','Для выбранных условий реликвий нет.','empty-state'));
}
function renderSouvenirs(){
 const state=store.get(),s=m.current(state),known=m.known(state,'souvenirs'),query=$('souvenir-query').value.toLowerCase().trim(),mode=$('souvenir-filter').value;
 const found=souvenirEntries.filter(e=>(!query||[e.name,e.english,e.id].join(' ').toLowerCase().includes(query))&&(mode==='all'||known&&(mode==='done')===s.souvenirs.includes(e.id)));
 $('progress-souvenirs').replaceChildren(...found.slice(0,limit).map(e=>{const box=card('souvenir',e.name,e.id);if(e.english!==e.name)box.append(el('span',e.english,'muted'));collectionControl(box,state,'souvenirs',e.id,'Собран');return box;}));
 $('souvenir-results').textContent='Показано '+Math.min(found.length,limit)+' из '+found.length+'.'+(!known?' Получение не загружено из Dota.':'');$('souvenir-more').hidden=found.length<=limit;
 if(!found.length)$('progress-souvenirs').append(el('p','Сувениров с такими условиями нет.','empty-state'));
}
function render(){
 const state=store.get(),s=m.current(state),game=state.view==='game'&&state.game;
 $('progress-view').value=game?'game':'manual';$('progress-view').querySelector('[value="game"]').disabled=!state.game;
 $('progress-origin').textContent=game?'Steam '+s.accountId+' · '+new Date(s.fetchedAt).toLocaleString('ru-RU')+' · '+(s.transport==='bridge'?'через локальное подключение':'импорт JSON'):'Отметки из этого браузера. Они сохраняются отдельно от снимка Dota.';
 const souvenirCount=m.known(state,'souvenirs')?s.souvenirs.filter(id=>souvenirEntries.some(e=>e.id===id)).length+'/'+souvenirEntries.length:'— / '+souvenirEntries.length;
 const requiredCount=m.known(state,'relics')?s.relics.filter(name=>verified.relicRequired(name)).length+'/21':'— / 21';
 $('progress-stats').replaceChildren(stat('Открыто героев',m.known(state,'unlocked')?(8+s.unlocked.length)+'/20':'— / 20'),stat('Побед на '+(state.threshold+1)+'+',p.roster.some(h=>m.heroStatus(state,h.id)!=='unknown')?m.completed(state,p.roster)+'/20':'— / 20'),stat('Арлекин и выше',p.roster.some(h=>m.heroStatus(state,h.id,3)!=='unknown')?m.courier(state,p.roster)+'/29':'— / 29'),stat('Достижения',count(state,'achievements',26)),stat('Реликвии для цели',requiredCount),stat('Вся коллекция реликвий',count(state,'relics',22)),stat('Сувениры',souvenirCount));
 renderHeroes();renderAchievements();renderRelics();renderSouvenirs();$('progress-status').textContent=store.persistent()?'Изменения сохранены в этом браузере.':'Хранилище недоступно — экспортируй прогресс перед закрытием страницы.';
}
for(const id of ['hero-progress-filter','hero-progress-query'])$(id).addEventListener('input',renderHeroes);
for(const id of ['achievement-filter','achievement-query'])$(id).addEventListener('input',renderAchievements);
for(const id of ['relic-filter','relic-hero'])$(id).addEventListener('change',renderRelics);
for(const id of ['souvenir-query','souvenir-filter'])$(id).addEventListener('input',()=>{limit=36;renderSouvenirs();});
$('souvenir-more').addEventListener('click',()=>{limit+=36;renderSouvenirs();});
$('progress-difficulty').addEventListener('change',()=>update('threshold',Number($('progress-difficulty').value)));
$('progress-view').addEventListener('change',()=>update('view',$('progress-view').value));
const tabs=[...document.querySelectorAll('[data-progress-tab]')];
function openTab(tab){for(const b of tabs){const active=b===tab;b.setAttribute('aria-selected',String(active));b.tabIndex=active?0:-1;$(b.getAttribute('aria-controls')).hidden=!active;}}
for(const [i,tab] of tabs.entries()){tab.addEventListener('click',()=>openTab(tab));tab.addEventListener('keydown',e=>{let next;if(e.key==='ArrowRight')next=(i+1)%tabs.length;if(e.key==='ArrowLeft')next=(i+tabs.length-1)%tabs.length;if(e.key==='Home')next=0;if(e.key==='End')next=tabs.length-1;if(next!=null){e.preventDefault();openTab(tabs[next]);tabs[next].focus();}});}
$('progress-export').addEventListener('click',()=>{const url=URL.createObjectURL(new Blob([JSON.stringify({type:'midway-progress',...store.get()},null,2)],{type:'application/json'}));const a=el('a');a.href=url;a.download='midway-progress.json';a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);});
$('progress-import').addEventListener('click',()=>$('progress-file').click());
$('progress-file').addEventListener('change',async()=>{const file=$('progress-file').files[0];if(!file)return;try{if(file.size>500000)throw Error('Файл слишком большой');const raw=JSON.parse(await file.text());if(raw.type!=='midway-progress'||![1,2].includes(raw.schema))throw Error('Неизвестный формат резервной копии');if(raw.game)m.snapshot(raw.game,p.roster,d,globalThis.MIDWAY_CATALOG.entries);if(confirm('Заменить ручные отметки и снимок Dota данными из этой резервной копии?'))store.set(raw);}catch(error){$('progress-status').textContent='Импорт не выполнен: '+error.message;}finally{$('progress-file').value='';}});
window.addEventListener('midway-progress',render);render();
})();
