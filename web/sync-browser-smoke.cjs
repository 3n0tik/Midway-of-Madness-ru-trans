'use strict';
const {chromium}=require('playwright');
const assert=require('node:assert/strict');
const fs=require('node:fs/promises');
const http=require('node:http');
const path=require('node:path');
const {createBridge}=require('../companion/server.cjs');
const root=path.resolve('web-dist');
const listen=server=>new Promise((resolve,reject)=>{server.once('error',reject);server.listen(0,'127.0.0.1',()=>resolve(server.address().port));});
const close=server=>new Promise(resolve=>{server.closeAllConnections();server.close(resolve);});
function snapshot(accountId='1234'){
 return {type:'midway-dota-snapshot',schema:1,eventId:54,source:'dota-gc',accountId,steamId:String(76561197960265728n+BigInt(accountId)),fetchedAt:new Date().toISOString(),coverage:{heroes:true,unlocked:true,achievements:true,relics:true,souvenirs:true},heroChecks:{axe:[{ascension:2,completed:true}]},unlocked:['axe'],achievements:[],relics:['Spell Prism'],souvenirs:[],stats:{gamesPlayed:'27'},notes:[]};
}
(async()=>{
 const site=http.createServer(async(req,res)=>{
  try{
   const pathname=new URL(req.url,'http://127.0.0.1').pathname;
   const file=path.resolve(root,'.'+decodeURIComponent(pathname==='/'?'/index.html':pathname));
   if(!file.startsWith(root+path.sep)){res.writeHead(403);return res.end();}
   const bytes=await fs.readFile(file);
   res.writeHead(200,{'Content-Type':({'.html':'text/html; charset=utf-8','.js':'text/javascript; charset=utf-8','.css':'text/css; charset=utf-8','.png':'image/png'})[path.extname(file)]||'application/octet-stream'});res.end(bytes);
  }catch{res.writeHead(404);res.end();}
 });
 const token='ca'.repeat(32),requests=[];let syncs=0;
 const bridge=createBridge({token,sync:async()=>{syncs++;return snapshot();}});
 bridge.server.on('request',req=>{if(req.method!=='OPTIONS')requests.push([req.method,req.url]);});
 bridge.setSnapshot(snapshot());
 let browser;
 try{
  const sitePort=await listen(site),bridgePort=await listen(bridge.server),base='http://127.0.0.1:'+sitePort+'/';
  browser=await chromium.launch({headless:true,...(process.env.PLAYWRIGHT_CHROMIUM_EXECUTABLE?{executablePath:process.env.PLAYWRIGHT_CHROMIUM_EXECUTABLE,args:['--no-sandbox','--disable-dev-shm-usage']}:{} )});
  const page=await browser.newPage({viewport:{width:390,height:844}}),errors=[];
  await page.addInitScript(()=>{
   const original=navigator.permissions.query.bind(navigator.permissions);
   navigator.permissions.query=async descriptor=>descriptor.name==='loopback-network'?{state:sessionStorage.getItem('midway-test-permission')||'prompt'}:original(descriptor);
  });
  page.on('pageerror',error=>errors.push(error.message));
  await page.route('https://**/*',route=>route.abort());
  await page.goto(base+'#progress');
  await page.evaluate(()=>MidwayProgress.set({...MidwayProgress.get(),wins:{axe:3},relics:['Trident']}));
  const code=bridge.makePairingCode(),url=base+'#progress?midwayPair='+code+'&port='+bridgePort;
  await page.goto(url);
  // A pasted helper link must also work in an already open tab, without reload.
  await page.getByRole('button',{name:'Подключить помощник',exact:true}).waitFor();
  assert.equal(requests.length,0,'A first-time permission prompt must wait for an explicit click');
  assert.equal(page.url(),base+'#progress','The link must be cleaned even while waiting for permission');
  await page.getByRole('button',{name:'Подключить помощник',exact:true}).click();
  await page.waitForFunction(()=>document.getElementById('sync-badge').textContent==='ПОМОЩНИК ПОДКЛЮЧЁН');
  assert.equal(page.url(),base+'#progress');
  assert.equal(await page.locator('#progress').isVisible(),true);
  assert.equal(await page.locator('#progress-view').inputValue(),'game');
  assert.equal(await page.locator('#sync-refresh').isDisabled(),false);
  assert.equal(syncs,0,'Connecting to the initial snapshot must not log into Steam again');
  assert.deepEqual(requests,[['POST','/pair'],['GET','/snapshot']]);
  assert.deepEqual(await page.evaluate(()=>({wins:MidwayProgress.get().wins,relics:MidwayProgress.get().relics,handoff:typeof MidwayTakeSyncHandoff})),{wins:{axe:3},relics:['Trident'],handoff:'undefined'});
  const stored=await page.evaluate(()=>JSON.stringify({local:{...localStorage},session:{...sessionStorage},state:history.state}));
  assert.ok(!stored.includes(code)&&!stored.includes(token),'Neither credential belongs in browser persistence');
  assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),true);
  await page.evaluate(()=>sessionStorage.setItem('midway-test-permission','granted'));
  await page.reload();
  assert.equal(await page.locator('#sync-badge').textContent(),'СНИМОК DOTA СОХРАНЁН');
  assert.equal(await page.locator('#sync-refresh').isDisabled(),true);
  assert.equal(requests.length,2,'Reload must not replay a handoff or recover a stored credential');

  await page.goto(url);
  await page.waitForFunction(()=>document.getElementById('sync-status').textContent.includes('уже использована'));
  assert.equal(page.url(),base+'#progress');
  assert.equal(await page.locator('#sync-refresh').isDisabled(),true);
  assert.match(await page.locator('#sync-status').textContent(),/Enter/);
  assert.equal(syncs,0);

  // Missing first snapshot may request exactly one fresh update after pairing.
  bridge.setSnapshot(null);
  await page.goto(base+'#progress?midwayPair='+bridge.makePairingCode()+'&port='+bridgePort);
  await page.waitForFunction(()=>document.getElementById('sync-badge').textContent==='ПОМОЩНИК ПОДКЛЮЧЁН');
  assert.equal(syncs,1);
  assert.deepEqual(requests.slice(-3),[['POST','/pair'],['GET','/snapshot'],['POST','/sync']]);

  // Another account still requires a deliberate confirmation before replacing data.
  bridge.setSnapshot(snapshot('5678'));
  page.once('dialog',dialog=>dialog.dismiss());
  await page.goto(base+'#progress?midwayPair='+bridge.makePairingCode()+'&port='+bridgePort);
  await page.waitForFunction(()=>document.getElementById('sync-status').textContent.includes('Смена аккаунта отменена'));
  assert.equal(await page.evaluate(()=>MidwayProgress.get().game.accountId),'1234');
  assert.equal(await page.locator('#sync-refresh').isDisabled(),true);

  // A response which arrives after pagehide must not resurrect the connection.
  bridge.setSnapshot(snapshot());
  await page.evaluate(raw=>{
   const original=globalThis.fetch;
   globalThis.fetch=(url,options)=>String(url).endsWith('/snapshot')?new Promise(resolve=>{globalThis.finishDelayedSnapshot=()=>resolve(new Response(JSON.stringify(raw),{status:200,headers:{'Content-Type':'application/json'}}));}):original(url,options);
  },{...snapshot(),stats:{gamesPlayed:'999'}});
  await page.goto(base+'#progress?midwayPair='+bridge.makePairingCode()+'&port='+bridgePort);
  await page.waitForFunction(()=>typeof globalThis.finishDelayedSnapshot==='function');
  await page.evaluate(async()=>{
   window.dispatchEvent(new PageTransitionEvent('pagehide',{persisted:true}));
   globalThis.finishDelayedSnapshot();
   await new Promise(resolve=>setTimeout(resolve,0));
   window.dispatchEvent(new PageTransitionEvent('pageshow',{persisted:true}));
  });
  assert.equal(await page.locator('#sync-refresh').isDisabled(),true);
  assert.equal(await page.evaluate(()=>MidwayProgress.get().game.stats.gamesPlayed),'27');

  // The normal OS-open path starts a new document and must clean the URL too.
  await page.goto('about:blank');
  await page.goto(base+'#progress?midwayPair='+bridge.makePairingCode()+'&port='+bridgePort);
  await page.waitForFunction(()=>document.getElementById('sync-badge').textContent==='ПОМОЩНИК ПОДКЛЮЧЁН');
  assert.equal(page.url(),base+'#progress');
  assert.deepEqual(errors,[]);
  console.log('Sync browser smoke: permission gesture, automatic pairing, clean URLs, existing tabs, replay, page lifecycle and account confirmation OK');
 }finally{if(browser)await browser.close();await Promise.all([close(site),close(bridge.server)]);}
})().catch(error=>{console.error(error);process.exitCode=1;});
