(function(root){'use strict';
// Transcribed from the user's D2Helper screenshot headed "Ночные правки 05.12".
// This fixed solo snapshot is deliberately separate from our party role model.
const source={name:'D2Helper',url:'https://t.me/D2Helper_game',date:'2026-12-05',label:'Оценка D2Helper · 05.12'};
const soloTiers=[
 {tier:'S',ids:['largo','legion-commander']},
 {tier:'A',ids:['dark-seer','gyrocopter','hoodwink','kunkka','lina','muerta','timbersaw']},
 {tier:'B',ids:['axe','crystal-maiden','marci','mirana','sniper','troll-warlord','venomancer']},
 {tier:'C',ids:['kez','snapfire','techies','void-spirit']}
];
const roleIds=['frontline','waves','boss','control','support'];
const searchAliases={
 'axe':'акс могул хан', 'crystal-maiden':'кристал мейден цм рилай', 'dark-seer':'дарк сир дарксир тёмный пророк',
 'gyrocopter':'гирокоптер гиро', 'hoodwink':'худвинк белка', 'kunkka':'кункка кунка', 'legion-commander':'легион командер легионка лк',
 'lina':'лина', 'timbersaw':'тимберсоу тимбер ризрак', 'kez':'кез', 'largo':'ларго', 'marci':'марси', 'mirana':'мирана потма',
 'muerta':'муэрта муерта', 'sniper':'снайпер', 'snapfire':'снэпфайр снэпка снапфайр', 'techies':'течис течка минёр',
 'troll-warlord':'тролль варлорд тролл', 'venomancer':'веномансер веник', 'void-spirit':'войд спирит войд',
 'arc-warden':'арк варден арк', 'dazzle':'даззл дазл', 'invoker':'инвокер', 'keeper-of-the-light':'кипер оф зе лайт котл',
 'mars':'марс', 'oracle':'оракл', 'spirit-breaker':'спирит брейкер бара', 'ursa':'урса', 'windranger':'виндренджер вр винда'
};
function normalizeText(text){return String(text||'').trim().toLowerCase().replace(/ё/g,'е').replace(/[-_]/g,' ').replace(/\s+/g,' ');}
function matches(hero,query=''){const words=normalizeText(query).split(' ').filter(Boolean),haystack=normalizeText([hero.name,hero.id,searchAliases[hero.id]||''].join(' '));return words.every(word=>haystack.includes(word));}
function soloGroups(roster,query=''){const byId=new Map(roster.map(h=>[h.id,h]));return soloTiers.map(group=>({tier:group.tier,heroes:group.ids.map(id=>byId.get(id)).filter(h=>h&&matches(h,query))})).filter(group=>group.heroes.length);}
function partyHeroes(roster,role='all',query=''){const i=roleIds.indexOf(role);return roster.filter(h=>matches(h,query)&&(i<0||(h.values?.[i]||0)>=2)).slice().sort((a,b)=>a.name.localeCompare(b.name));}
function roleNames(hero,roles,selected='all'){const index=roleIds.indexOf(selected);if(index>=0)return [roles[index]];return roles.map((name,i)=>({name,value:hero.values?.[i]||0,i})).filter(x=>x.value>=2).sort((a,b)=>b.value-a.value||a.i-b.i).slice(0,2).map(x=>x.name);}
function futureHeroes(names,query=''){return names.map(name=>({name,id:name.toLowerCase().replace(/ /g,'-'),future:true})).filter(h=>matches(h,query));}
function preferences(raw){raw=raw&&typeof raw==='object'&&!Array.isArray(raw)?raw:{};return {mode:raw.mode==='party'?'party':'solo',role:roleIds.includes(raw.role)?raw.role:'all'};}

function mount(container){
 if(!container||container.dataset.directoryMounted||!root.MidwayPick||!root.MidwayIcons||!root.MidwayProgressData)return;
 container.dataset.directoryMounted='true';container.classList.add('hero-directory');
 const doc=container.ownerDocument,p=root.MidwayPick,storageKey='midway.directory.preferences.v1';let raw=null;
 try{raw=JSON.parse(root.localStorage.getItem(storageKey));}catch(_){}
 let state=preferences(raw),query='';
 function el(tag,text,cls){const node=doc.createElement(tag);if(text!=null)node.textContent=text;if(cls)node.className=cls;return node;}
 function button(text,action,cls){const b=el('button',text,cls);b.type='button';b.addEventListener('click',action);return b;}
 function persist(){try{root.localStorage.setItem(storageKey,JSON.stringify(state));}catch(_){}}
 const header=el('div',null,'directory-heading');header.append(el('p','АКТЁРЫ ЭТОГО ПРЕДСТАВЛЕНИЯ','eyebrow'));const title=el('h2','Найди своего героя');title.id='directory-title';header.append(title);container.setAttribute('aria-labelledby',title.id);container.append(header);
 const toolbar=el('div',null,'directory-toolbar'),tabs=el('div',null,'directory-mode');tabs.setAttribute('role','tablist');tabs.setAttribute('aria-label','Как выбираем героя');
 const tabButtons=[];
 for(const [id,label,sub] of [['solo','Соло','Ориентир по героям'],['party','Пати','Под роль в команде']]){const b=button('',()=>setMode(id),'directory-mode-tab');b.id='directory-tab-'+id;b.dataset.mode=id;b.setAttribute('role','tab');b.setAttribute('aria-controls','directory-results-panel');b.append(el('strong',label),el('small',sub));tabs.append(b);tabButtons.push(b);}
 tabs.addEventListener('keydown',event=>{const key=event.key;if(!['ArrowLeft','ArrowRight','Home','End'].includes(key))return;event.preventDefault();const i=tabButtons.findIndex(b=>b.dataset.mode===state.mode),next=key==='Home'?0:key==='End'?tabButtons.length-1:(i+(key==='ArrowRight'?1:-1)+tabButtons.length)%tabButtons.length;setMode(tabButtons[next].dataset.mode);tabButtons[next].focus();});
 const searchLabel=el('label','Поиск героя','directory-search');searchLabel.htmlFor='directory-query';const search=el('input');search.type='search';search.id='directory-query';search.placeholder='Largo, Ларго, ЦМ…';search.autocomplete='off';search.addEventListener('input',()=>{query=search.value;render();});searchLabel.append(search);toolbar.append(tabs,searchLabel);container.append(toolbar);
 const note=el('p',null,'directory-note'),roles=el('div',null,'directory-roles');roles.setAttribute('role','group');roles.setAttribute('aria-label','Какой роли не хватает');
 for(const [id,label] of [['all','Все роли'],...roleIds.map((id,i)=>[id,p.roles[i]])]){const b=button(label,()=>{state.role=id;persist();render();},'directory-role');b.dataset.role=id;roles.append(b);}
 const results=el('div',null,'directory-results');results.id='directory-results-panel';results.setAttribute('role','tabpanel');results.tabIndex=0;
 const count=el('p',null,'directory-count');count.setAttribute('role','status');count.setAttribute('aria-live','polite');
 const assembly=el('div',null,'directory-assembly');const assemblyCopy=el('div');assemblyCopy.append(el('strong','Уже знаешь, кого выбрали друзья?'),el('p','Добавь союзников и посмотри, каких ролей не хватает составу.','muted'));const pick=el('a','Выбрать под команду','secondary');pick.href='#pick';assembly.append(assemblyCopy,pick);
 const future=el('section',null,'directory-future');future.setAttribute('aria-labelledby','directory-future-title');
 container.append(note,roles,count,results,assembly,future);
 function setMode(mode){state.mode=mode;persist();render();}
 function openGuide(hero){if(typeof root.MidwayOpenGuide!=='function')return;root.MidwayOpenGuide(hero.id);doc.querySelector('#guide-mode-switch [data-guide-mode="'+state.mode+'"]')?.click();doc.getElementById('guides')?.scrollIntoView({block:'start'});}
 function card(hero,party=false){
  const b=button('',()=>openGuide(hero),'directory-hero'+(hero.future?' directory-hero-future':''));b.dataset.heroId=hero.id;b.disabled=!!hero.future;b.setAttribute('aria-label',hero.name+(hero.future?' — следующая глава':' — открыть гайд'));
  b.append(root.MidwayIcons.icon('hero',hero.name,hero.id),el('strong',hero.name));
  if(hero.future)b.append(el('small','Следующая глава','directory-hero-caption'));
  else if(party)b.append(el('small',roleNames(hero,p.roles,state.role).join(' · '),'directory-hero-caption'));
  return b;
 }
 function render(){
  for(const b of tabButtons){const active=b.dataset.mode===state.mode;b.setAttribute('aria-selected',String(active));b.tabIndex=active?0:-1;}
  results.setAttribute('aria-labelledby','directory-tab-'+state.mode);roles.hidden=state.mode!=='party';assembly.hidden=state.mode!=='party';
  roles.querySelectorAll('button').forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.role===state.role)));
  note.replaceChildren();let visible=0;
  if(state.mode==='solo'){
   const link=el('a',source.label);link.href=source.url;link.target='_blank';link.rel='noopener noreferrer';note.append(link,el('span',' · Редакционный ориентир со снимка. Открой героя, чтобы выбрать сборку.'));
   results.replaceChildren(...soloGroups(p.roster,query).map(group=>{visible+=group.heroes.length;const row=el('section',null,'directory-tier-row');row.dataset.tier=group.tier;row.setAttribute('aria-label','Тир '+group.tier);const badge=el('h3',group.tier,'directory-tier-badge');const heroes=el('div',null,'directory-heroes');heroes.append(...group.heroes.map(h=>card(h)));row.append(badge,heroes);return row;}));
  }else{
   note.append(el('span','Выбирай по роли, которой не хватает составу. Профили опираются на набор способностей и редакционные оценки ролей.'));
   const available=partyHeroes(p.roster,state.role,query);visible=available.length;const grid=el('div',null,'directory-heroes directory-party-heroes');grid.append(...available.map(h=>card(h,true)));results.replaceChildren(grid);
  }
  count.textContent='Героев текущей главы: '+visible+' из '+p.roster.length;
  if(!visible){const empty=el('div',null,'directory-empty');empty.append(el('h3','Нет совпадений в текущей главе'),el('p','Проверь название или выбери другую роль.','muted'),button('Сбросить поиск',()=>{query='';search.value='';state.role='all';persist();render();},'secondary'));results.replaceChildren(empty);}
  const waiting=futureHeroes(root.MidwayProgressData.future,query);future.replaceChildren();future.hidden=!waiting.length;
  if(waiting.length){const heading=el('h3','За следующим занавесом');heading.id='directory-future-title';const grid=el('div',null,'directory-heroes');grid.append(...waiting.map(h=>card(h)));future.append(heading,el('p','Герои следующей главы. Сейчас недоступны для выбора.','muted'),grid);}
 }
 render();
}
const api={source,soloTiers,roleIds,matches,soloGroups,partyHeroes,roleNames,futureHeroes,preferences,mount};
if(typeof module!=='undefined'&&module.exports)module.exports=api;else root.MidwayHeroDirectory=api;
if(root.document)mount(root.document.getElementById('hero-directory'));
})(globalThis);
