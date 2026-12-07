(function(){'use strict';
const $=id=>document.getElementById(id),store=globalThis.MidwayProgress,m=globalThis.MidwayProgressModel;
const endpoint='http://127.0.0.1:57321';let token='',busy=false,timer=null,connected=false;
function status(message,error=false){$('sync-status').textContent=message;$('sync-status').classList.toggle('sync-error',error);}
function update(){
 const game=store.get().game;
 $('sync-badge').textContent=connected?'ПОМОЩНИК ПОДКЛЮЧЁН':game?'СНИМОК DOTA СОХРАНЁН':'ЛОКАЛЬНЫЙ ПРОФИЛЬ';
 $('sync-badge').classList.toggle('is-connected',connected);
 $('sync-evidence').hidden=!game;$('sync-notes').replaceChildren(...(game?.notes||[]).map(text=>{const li=document.createElement('li');li.textContent=text;return li;}));
 const unavailable=game?Object.entries({heroes:'победы героев',achievements:'достижения',unlocked:'открытие героев',souvenirs:'коллекция сувениров',relics:'реликвии'}).filter(([field])=>!game.coverage[field]).map(([,label])=>label):[];
 $('sync-limitations').hidden=!unavailable.length;$('sync-limitations').textContent=unavailable.length?'В снимке пока нет: '+unavailable.join(', ')+'. Эти разделы помечены как неизвестные.':'';
 $('sync-account').textContent=game?'Steam account ID '+game.accountId+' · обновлён '+new Date(game.fetchedAt).toLocaleString('ru-RU'):'Подключи свой аккаунт через локальный помощник или загрузи его снимок прогресса.';
 $('sync-refresh').disabled=!token||busy;$('sync-pair').disabled=busy;
}
function setAuto(){if(timer)clearInterval(timer);timer=null;if($('sync-auto').checked&&token)timer=setInterval(()=>{if(!document.hidden&&!busy)sync(false);},60000);}
async function sync(manual=true){
 if(busy||!token)return;busy=true;update();status('Получаю прогресс из Dota…');
 const controller=new AbortController(),timeout=setTimeout(()=>controller.abort(),75000);
 try{
  const response=await fetch(endpoint+'/sync',{method:'POST',headers:{Authorization:'Bearer '+token,'Content-Type':'application/json'},body:'{}',signal:controller.signal,cache:'no-store',credentials:'omit',redirect:'error'});
  if(!response.ok){let msg='Локальный помощник вернул ошибку '+response.status+'.';try{const error=await response.json();if(typeof error.message==='string')msg=error.message.slice(0,300);}catch{}throw Error(msg);}
  const raw=await response.json();
  const game=m.snapshot(raw,globalThis.MidwayPick.roster,globalThis.MidwayProgressData,globalThis.MIDWAY_CATALOG.entries,'bridge');
  if(store.get().game&&store.get().game.accountId!==game.accountId&&!confirm('Помощник вошёл в другой аккаунт Steam ('+game.accountId+'). Показать его прогресс вместо текущего снимка?')){status('Смена аккаунта отменена. Сохранён прежний снимок.');return;}
  store.loadSnapshot(game,'bridge');connected=true;status('Прогресс обновлён. Ручные отметки сохранены отдельно.');$('sync-token').value='';setAuto();
 }catch(error){connected=false;status(error.name==='AbortError'?'Dota не ответила за 75 секунд. Проверь окно помощника и попробуй ещё раз.':error instanceof TypeError?'Не удалось связаться с локальным помощником. Запусти его на этом ПК, разреши локальное подключение в браузере или загрузи JSON-снимок.':error.message,true);if(!manual){$('sync-auto').checked=false;setAuto();}}
 finally{clearTimeout(timeout);busy=false;update();}
}
$('sync-connect').addEventListener('click',()=>{$('sync-settings').open=true;$('sync-settings').scrollIntoView({block:'nearest',behavior:matchMedia('(prefers-reduced-motion: reduce)').matches?'auto':'smooth'});$('sync-token').focus();});
$('sync-form').addEventListener('submit',e=>{e.preventDefault();const value=$('sync-token').value.trim();if(!/^[A-Za-z0-9_-]{24,128}$/.test(value)){status('Вставь полный код подключения из окна помощника.',true);return;}token=value;sync();});
$('sync-refresh').addEventListener('click',()=>sync());$('sync-auto').addEventListener('change',setAuto);
$('sync-import').addEventListener('click',()=>$('sync-file').click());
$('sync-file').addEventListener('change',async()=>{
 const file=$('sync-file').files[0];if(!file)return;
 try{if(file.size>500000)throw Error('Снимок слишком большой.');const raw=JSON.parse(await file.text()),game=m.snapshot(raw,globalThis.MidwayPick.roster,globalThis.MidwayProgressData,globalThis.MIDWAY_CATALOG.entries);
  const heroCount=Object.values(game.heroChecks).filter(a=>a.some(c=>c.completed&&c.ascension>=2)).length;
  const summary='Steam account ID: '+game.accountId+'\nПолучен: '+new Date(game.fetchedAt).toLocaleString('ru-RU')+'\nПобеды 3+: '+(game.coverage.heroes?heroCount:'нет данных')+'\nДостижения: '+(game.coverage.achievements?game.achievements.length:'нет данных')+'\n\nЗагрузить снимок? Ручные отметки останутся отдельно.';
  if(confirm(summary)){store.loadSnapshot(game,'file');status('Снимок Dota загружен. Для следующего обновления подключи помощник или импортируй новый файл.');}
 }catch(error){status('Импорт не выполнен: '+error.message,true);}finally{$('sync-file').value='';update();}
});
window.addEventListener('pageshow',update);window.addEventListener('midway-progress',update);window.addEventListener('pagehide',()=>{if(timer)clearInterval(timer);token='';connected=false;$('sync-token').value='';});update();
})();
