(function(){'use strict';
const p=globalThis.MidwayPick;
const $=id=>document.getElementById(id);
function make(tag,text,cls){const node=document.createElement(tag);if(text!=null)node.textContent=text;if(cls)node.className=cls;return node;}
const selects=[0,1,2].map(i=>$('ally-'+i));
const counts=[...document.querySelectorAll('input[name="pick-count"]')];
let count=0;
function setCount(next){count=next;counts.forEach(r=>r.checked=Number(r.value)===count);selects.forEach((s,i)=>{if(i>=count)s.value='';s.parentElement.hidden=i>=count;s.disabled=i>=count;});$('pick-team').hidden=count===0;render();}
counts.forEach(r=>r.addEventListener('change',()=>{if(r.checked)setCount(Number(r.value));}));
const profileStore=globalThis.MidwayProgress;let unlocked=new Set(profileStore.current().unlocked);
const ordered=[...p.roster].sort((a,b)=>a.name.localeCompare(b.name));
for(const select of selects){select.append(new Option('Выбери героя',''));for(const h of ordered)select.append(new Option(h.name,h.id));select.addEventListener('change',render);}
for(const h of ordered.filter(h=>!h.starter)){const label=make('label',null,'unlock');const check=make('input');check.type='checkbox';check.dataset.heroId=h.id;check.checked=unlocked.has(h.id);check.addEventListener('change',()=>{if(check.checked)unlocked.add(h.id);else unlocked.delete(h.id);profileStore.set({...profileStore.get(),unlocked:[...unlocked]});render();});label.append(check,globalThis.MidwayIcons.icon('hero',h.name,h.id),make('span',h.name));$('unlocks').append(label);}
function render(){
 const state=p.stage(count,selects.map(s=>s.value)),team=state.team;
 $('pick-title').textContent=state.label;
 $('pick-progress').textContent='Выбрано: '+team.length+' из 4 · Свободно: '+(4-team.length)+' · '+state.label+'.';
 selects.forEach(s=>Array.from(s.options).forEach(o=>{o.disabled=!!o.value&&o.value!==s.value&&team.includes(o.value);}));
 const synced=profileStore.get().view==='game'&&profileStore.get().game; $('unlocks').querySelectorAll('input').forEach(input=>input.disabled=!!synced); const mode=$('pick-pool').value;$('unlock-panel').hidden=mode!=='custom';
 const available=p.roster.filter(h=>h.starter||mode==='all'||mode==='custom'&&unlocked.has(h.id)).map(h=>h.id);
 const base=p.coverage(team);$('coverage').replaceChildren(...p.roles.map((role,i)=>{const box=make('div',null,'coverage-row');const header=make('div',null,'coverage-label');header.append(make('span',role),make('span',base[i]>=p.targets[i]?'Достаточно':'Не хватает','muted'));const track=make('div',null,'track'),fill=make('div',null,'fill');fill.style.width=Math.min(100,base[i]/p.targets[i]*100)+'%';track.append(fill);box.append(header,track);return box;}));
 $('pick-results').replaceChildren();
 if(!state.ready){$('pick-status').textContent='Заполни все '+count+' выбранные позиции разными героями.';return;}
 const results=p.recommend(team,available,$('pick-profile').value);
 $('pick-status').textContent=results.length?(count===0?'Стартовые рекомендации без известных союзников. ':count===3?'Рекомендации для последнего места. ':'Предварительный подбор следующего героя. ')+'Вариантов: '+results.length+' · показаны до 3.':'Нет доступных героев. Проверь список открытых героев.';
 for(const [i,result] of results.slice(0,3).entries()){const box=make('article',null,'card pick-card');box.append(globalThis.MidwayIcons.icon('hero',result.hero.name,result.hero.id),make('span','ВАРИАНТ '+(i+1),'tag'),make('h3',result.hero.name),make('p',result.hero.note));box.append(make('p',result.reasons.length?'Усиливает: '+result.reasons.slice(0,3).map(r=>r.name.toLowerCase()).join(', ')+'.':'Основные роли уже покрыты; дополнительная полезность по выбранной цели.','muted'));const btn=make('button','Выбрать для моего билда','secondary');btn.type='button';btn.addEventListener('click',()=>{$('hero').value=result.hero.name;$('hero').dispatchEvent(new Event('input',{bubbles:true}));location.hash='build';});if(count<3){const add=make('button','Добавить в состав и продолжить','primary');add.type='button';add.addEventListener('click',()=>{selects[count].value=result.hero.id;setCount(count+1);});box.append(add);}const guide=make('button','Гайд по герою','secondary');guide.type='button';guide.addEventListener('click',()=>globalThis.MidwayOpenGuide(result.hero.id));box.append(guide,btn);$('pick-results').append(box);}
}
globalThis.MidwayHeroGallery.render($('pick-hero-gallery'),id=>globalThis.MidwayOpenGuide(id));
$('pick-pool').addEventListener('change',render);$('pick-profile').addEventListener('change',render);window.addEventListener('midway-progress',()=>{unlocked=new Set(profileStore.current().unlocked);$('unlocks').querySelectorAll('input[data-hero-id]').forEach(c=>c.checked=unlocked.has(c.dataset.heroId));render();});setCount(0);
})();