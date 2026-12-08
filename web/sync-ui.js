(function(){'use strict';
const $=id=>document.getElementById(id),store=globalThis.MidwayProgress,m=globalThis.MidwayProgressModel;
let endpoint='http://127.0.0.1:57321',token='',busy=false,timer=null,connected=false,lifecycle=0,pendingHandoff=null,handoffTimer=null;
const inFlight=new Set();
const addressSpace=(()=>{try{new Request('http://127.0.0.1',{targetAddressSpace:'loopback'});return {targetAddressSpace:'loopback'};}catch{return {};}})();
const takeHandoff=globalThis.MidwayTakeSyncHandoff;
delete globalThis.MidwayTakeSyncHandoff;
const handoff=typeof takeHandoff==='function'?takeHandoff():null;

function status(message,error=false){$('sync-status').textContent=message;$('sync-status').classList.toggle('sync-error',error);}
function update(){
 const game=store.get().game;
 $('sync-badge').textContent=connected?'ПОМОЩНИК ПОДКЛЮЧЁН':game?'СНИМОК DOTA СОХРАНЁН':'ЛОКАЛЬНЫЙ ПРОФИЛЬ';
 $('sync-badge').classList.toggle('is-connected',connected);
 $('sync-evidence').hidden=!game;
 $('sync-notes').replaceChildren(...(game?.notes||[]).map(text=>{const li=document.createElement('li');li.textContent=text;return li;}));
 const unavailable=game?Object.entries({heroes:'победы героев',achievements:'достижения',unlocked:'открытие героев',souvenirs:'коллекция сувениров',relics:'реликвии'}).filter(([field])=>!game.coverage[field]).map(([,label])=>label):[];
 $('sync-limitations').hidden=!unavailable.length;
 $('sync-limitations').textContent=unavailable.length?'Не все данные распознаны: '+unavailable.join(', ')+'. Подробности — в блоке «Источник и полнота данных». Неизвестные значения не засчитываются как пропущенные.':'';
 $('sync-account').textContent=game?'Steam account ID '+game.accountId+' · обновлён '+new Date(game.fetchedAt).toLocaleString('ru-RU'):'Запусти Midway Sync и подтверди QR в Steam Guard. Помощник откроет сайт с твоим прогрессом.';
 $('sync-refresh').disabled=!token||busy;
 $('sync-pair').disabled=busy;
 $('sync-connect').textContent=pendingHandoff?'Подключить помощник':connected?'Как подключиться повторно':'Подключить Dota';
 $('sync-connect').disabled=busy;
}
function setAuto(){
 if(timer)clearInterval(timer);timer=null;
 if($('sync-auto').checked&&token)timer=setInterval(()=>{if(!document.hidden&&!busy)sync(false);},60000);
}
function disconnect(){token='';connected=false;$('sync-auto').checked=false;setAuto();}
function endConnection(){
 lifecycle++;for(const controller of inFlight)controller.abort();
 if(pendingHandoff){delete pendingHandoff.code;takePending();}
 disconnect();busy=false;$('sync-token').value='';
}
async function request(path,{method='GET',body,authenticate=true,timeoutMs=75000}={}){
 const controller=new AbortController(),timeout=setTimeout(()=>controller.abort(),timeoutMs);
 inFlight.add(controller);
 try{
  const headers={};
  if(authenticate)headers.Authorization='Bearer '+token;
  if(body!==undefined)headers['Content-Type']='application/json';
  const response=await fetch(endpoint+path,{method,headers,body,signal:controller.signal,cache:'no-store',credentials:'omit',redirect:'error',...addressSpace});
  let data;try{data=await response.json();}catch{throw Error('Помощник вернул непонятный ответ. Обнови Midway Sync и открой сайт через него заново.');}
  return {ok:response.ok,status:response.status,data};
 }finally{clearTimeout(timeout);inFlight.delete(controller);}
}
function responseError(response){
 return Error(typeof response.data?.message==='string'?response.data.message.slice(0,300):'Локальный помощник вернул ошибку '+response.status+'.');
}
function applySnapshot(raw){
 const game=m.snapshot(raw,globalThis.MidwayPick.roster,globalThis.MidwayProgressData,globalThis.MIDWAY_CATALOG.entries,'bridge');
 if(store.get().game&&store.get().game.accountId!==game.accountId&&!confirm('Помощник вошёл в другой аккаунт Steam ('+game.accountId+'). Показать его прогресс вместо текущего снимка?')){
  disconnect();status('Смена аккаунта отменена. Сохранён прежний снимок.');return;
 }
 store.loadSnapshot(game,'bridge');connected=true;
 status('Подключено. Прогресс Dota загружен, ручные отметки сохранены отдельно.');
 $('sync-token').value='';setAuto();
}
function reportError(error){
 connected=false;
 status(error.name==='AbortError'?'Помощник не ответил вовремя. Проверь его окно и разрешение браузера на доступ к локальной сети.':error instanceof TypeError?'Браузер не связался с помощником. Если он запущен, разреши сайту доступ к локальной сети и нажми Enter в окне Midway Sync. Также можно загрузить JSON-снимок.':error.message,true);
}
async function loadLatest(generation){
 let response=await request('/snapshot',{timeoutMs:15000});
 if(generation!==lifecycle)return;
 if(response.status===404){status('Получаю прогресс из Dota…');response=await request('/sync',{method:'POST',body:'{}'});}
 if(generation!==lifecycle)return;
 if(!response.ok)throw responseError(response);
 applySnapshot(response.data);
}
async function connectFromHelper(value){
 if(value.error){status(value.error,true);return;}
 if(busy)return;
 const generation=lifecycle;
 busy=true;endpoint=value.endpoint;update();status('Подключаю Midway Sync…');
 const body=JSON.stringify({code:value.code});delete value.code;
 try{
  const response=await request('/pair',{method:'POST',body,authenticate:false,timeoutMs:30000});
  if(generation!==lifecycle)return;
  if(response.status===401)throw Error('Ссылка подключения истекла или уже использована. Нажми Enter в окне Midway Sync — помощник откроет новую.');
  if(response.status===404)throw Error('Этой версии помощника нужно обновление. Выполни git pull и снова открой Start-MidwaySync.cmd.');
  if(!response.ok)throw responseError(response);
  if(response.data?.service!=='midway-local-sync'||response.data.schema!==1||typeof response.data.token!=='string'||!/^[a-f0-9]{64}$/.test(response.data.token))throw Error('Не удалось проверить локальный помощник. Открой сайт через Midway Sync заново.');
  token=response.data.token;delete response.data.token;
  await loadLatest(generation);
 }catch(error){if(generation===lifecycle)reportError(error);}
 finally{if(generation===lifecycle){busy=false;update();}}
}
function takePending(){const value=pendingHandoff;pendingHandoff=null;clearTimeout(handoffTimer);handoffTimer=null;return value;}
async function prepareHandoff(value){
 if(value.error){update();status(value.error,true);return;}
 const generation=lifecycle;
 pendingHandoff=value;update();
 status('Нажми «Подключить помощник», чтобы получить прогресс. Браузер может запросить доступ к помощнику на этом компьютере.');
 handoffTimer=setTimeout(()=>{if(!pendingHandoff)return;delete pendingHandoff.code;takePending();status('Ссылка подключения истекла. Нажми Enter в окне Midway Sync, чтобы открыть новую.',true);update();},120000);
 // The first loopback permission request must follow a user gesture. Older
 // browsers may not recognize the granular permission; they also use the button.
 try{
  const permission=await navigator.permissions.query({name:'loopback-network'});
  if(generation!==lifecycle||!pendingHandoff)return;
  if(permission.state==='granted')void connectFromHelper(takePending());
  else if(permission.state==='denied')status('Браузер запретил связь с помощником. Разреши доступ к локальной сети в настройках этого сайта, затем нажми «Подключить помощник».',true);
 }catch{ /* Keep the explicit connection button. */ }
}
async function sync(manual=true){
 if(busy||!token)return;
 const generation=lifecycle;
 busy=true;update();status('Получаю прогресс из Dota…');
 try{
  const response=await request('/sync',{method:'POST',body:'{}'});
  if(generation!==lifecycle)return;
  if(!response.ok)throw responseError(response);
  applySnapshot(response.data);
 }catch(error){if(generation===lifecycle){reportError(error);if(!manual){$('sync-auto').checked=false;setAuto();}}}
 finally{if(generation===lifecycle){busy=false;update();}}
}
$('sync-connect').addEventListener('click',()=>{
 if(pendingHandoff){void connectFromHelper(takePending());return;}
 $('sync-settings').open=true;
 $('sync-settings').scrollIntoView({block:'nearest',behavior:matchMedia('(prefers-reduced-motion: reduce)').matches?'auto':'smooth'});
 $('sync-start-help').focus({preventScroll:true});
});
$('sync-form').addEventListener('submit',async e=>{
 e.preventDefault();if(busy)return;
 const value=$('sync-token').value.trim();
 if(!/^[a-f0-9]{64}$/.test(value)){status('Вставь полный резервный код подключения из окна Midway Sync.',true);return;}
 const generation=lifecycle;
 if(pendingHandoff){delete pendingHandoff.code;takePending();}
 token=value;endpoint='http://127.0.0.1:57321';busy=true;update();status('Подключаю Midway Sync…');
 try{await loadLatest(generation);}catch(error){if(generation===lifecycle)reportError(error);}finally{if(generation===lifecycle){busy=false;update();}}
});
$('sync-refresh').addEventListener('click',()=>sync());
$('sync-auto').addEventListener('change',setAuto);
$('sync-import').addEventListener('click',()=>$('sync-file').click());
$('sync-file').addEventListener('change',async()=>{
 const file=$('sync-file').files[0];if(!file)return;
 try{
  if(file.size>500000)throw Error('Снимок слишком большой.');
  const raw=JSON.parse(await file.text()),game=m.snapshot(raw,globalThis.MidwayPick.roster,globalThis.MidwayProgressData,globalThis.MIDWAY_CATALOG.entries);
  const heroCount=Object.values(game.heroChecks).filter(a=>a.some(c=>c.completed&&c.ascension>=2)).length;
  const summary='Steam account ID: '+game.accountId+'\nПолучен: '+new Date(game.fetchedAt).toLocaleString('ru-RU')+'\nПобеды 3+: '+(game.coverage.heroes?heroCount:'нет данных')+'\nДостижения: '+(game.coverage.achievements?game.achievements.length:'нет данных')+'\n\nЗагрузить снимок? Ручные отметки останутся отдельно.';
  if(confirm(summary)){endConnection();store.loadSnapshot(game,'file');status('Снимок Dota загружен. Для подключения нажми Enter в окне Midway Sync.');}
 }catch(error){status('Импорт не выполнен: '+error.message,true);}finally{$('sync-file').value='';update();}
});
window.addEventListener('pageshow',update);
window.addEventListener('midway-progress',update);
window.addEventListener('midway-sync-handoff',()=>{
 const next=typeof takeHandoff==='function'?takeHandoff():null;
 if(next){endConnection();void prepareHandoff(next);}
});
window.addEventListener('pagehide',()=>{
 endConnection();
 status('Для повторного подключения нажми Enter в окне Midway Sync.');
});
update();if(handoff)void prepareHandoff(handoff);
})();
