(function(root,factory){
 'use strict';
 const api=factory();
 if(typeof module==='object'&&module.exports)module.exports=api;
 else root.MidwayTakeSyncHandoff=api.capture(root);
})(typeof globalThis!=='undefined'?globalThis:this,function(){
 'use strict';
 const invalid='Ссылка подключения недействительна. Нажми Enter в окне Midway Sync, чтобы открыть новую.';
 function parse(hash){
  if(typeof hash!=='string')return null;
  const separator=hash.indexOf('?');
  if(separator<0)return null;
  const params=new URLSearchParams(hash.slice(separator+1));
  if(!params.has('midwayPair'))return null;
  const code=params.get('midwayPair'),port=params.get('port')||'57321';
  if(hash.length>512||hash.slice(0,separator)!=='#progress'||params.getAll('midwayPair').length!==1||params.getAll('port').length>1||
     [...params.keys()].some(key=>!['midwayPair','port'].includes(key))||!/^\d{4,5}$/.test(port)||Number(port)<1024||Number(port)>65535||!/^[a-f0-9]{64}$/.test(code))return {error:invalid};
  return {code,endpoint:'http://127.0.0.1:'+Number(port)};
 }
 function capture(win){
  let pending=null;
  function receive(notify){
   const next=parse(win.location.hash);
   if(!next)return;
   pending=next;
   // Remove the one-use capability before the router and other page scripts run.
   try{win.history.replaceState(win.history.state,'',win.location.pathname+win.location.search+'#progress');}
   catch{pending={error:invalid};}
   if(notify)win.dispatchEvent(new win.Event('midway-sync-handoff'));
  }
  receive(false);
  // Registered before the router: pasted helper links also work in an existing tab.
  win.addEventListener('hashchange',()=>receive(true));
  win.addEventListener('pagehide',()=>{pending=null;});
  return function take(){const value=pending;pending=null;return value;};
 }
 return {parse,capture};
});
