const {chromium}=require('playwright');
const assert=require('node:assert/strict');
const path=require('node:path');
const {pathToFileURL}=require('node:url');
(async()=>{
 const browser=await chromium.launch({headless:true,...(process.env.PLAYWRIGHT_CHROMIUM_EXECUTABLE?{executablePath:process.env.PLAYWRIGHT_CHROMIUM_EXECUTABLE,args:['--no-sandbox','--disable-dev-shm-usage']}:{} )});
 try {
  const page=await browser.newPage({viewport:{width:390,height:844}});
  // Test local UI without network dependencies; image fallbacks must be safe.
  await page.route('https://**/*',route=>route.abort());
  const errors=[];page.on('pageerror',err=>errors.push(err.message));
  await page.goto(pathToFileURL(path.resolve('web-dist/index.html')).href);
  assert.equal(await page.locator('#directory-results-panel .directory-hero').count(),20);
  assert.equal(await page.locator('#hero-directory button:disabled').count(),9);
  await page.locator('#directory-query').fill('Ларго');
  assert.equal(await page.locator('#directory-results-panel .directory-hero').count(),1);
  await page.locator('#directory-query').fill('');
  await page.locator('a[href="#exchange"]').first().click();
  assert.equal(await page.locator('.exchange-node').count(),64);
  await page.locator('#exchange-budget').fill('24');
  await page.locator('#exchange-budget').press('Tab');
  await page.locator('.exchange-track').first().locator('.exchange-node').last().click();
  assert.equal(await page.locator('.exchange-node[aria-pressed="true"]').count(),8);
  await page.locator('#exchange-undo').click();
  assert.equal(await page.locator('.exchange-node[aria-pressed="true"]').count(),0);
  await page.locator('a[href="#progress"]').first().click();
  await page.locator('#progress').waitFor({state:'visible'});
  assert.deepEqual(errors,[]);
  assert.equal(await page.evaluate(()=>globalThis.MIDWAY_ASSETS.length),377);
  const localAssets=await page.evaluate(()=>[
    globalThis.MidwayIcons.paths('hero','Axe','axe')[0],
    globalThis.MidwayIcons.paths('hero','Invoker','invoker')[0],
    globalThis.MidwayIcons.paths('item','Mjollnir')[0],
    globalThis.MidwayIcons.paths('relic','Spell Prism')[0],
    globalThis.MidwayIcons.paths('souvenir','Whirlwind Rig','dota_tooltip_ability_item_dark_carnival_relic_whirlwind_rig')[0]
  ]);
  assert.ok(localAssets.every(s=>s.startsWith('assets/game/')));
  const loaded=await page.evaluate(async paths=>Promise.all(paths.map(src=>new Promise(resolve=>{const img=new Image();img.onload=()=>resolve(img.naturalWidth>0);img.onerror=()=>resolve(false);img.src=src;}))),localAssets);
  assert.deepEqual(loaded,[true,true,true,true,true]);
  assert.equal(await page.locator('#progress-heroes article').count(),29);
  assert.equal(await page.locator('#progress-heroes .future-hero').count(),9);
  assert.equal(await page.locator('#progress-heroes .future-hero select').count(),0);
  assert.equal(await page.locator('#progress-achievements article').count(),26);
  assert.equal(await page.locator('#progress-relics article').count(),22);
  await page.getByRole('tab',{name:'Реликвии',exact:true}).click();
  await page.locator('#relic-hero').selectOption('gyrocopter');
  assert.ok(await page.locator('#progress-relics article').count()<22);
  await page.locator('#relic-hero').selectOption('all');
  await page.getByRole('tab',{name:'Герои',exact:true}).click();
  const axe=page.locator('#progress-heroes article').filter({has:page.getByRole('heading',{name:'Axe',exact:true})});
  await axe.getByRole('checkbox',{name:'Открыт'}).check();
  await axe.locator('select').selectOption('3');
  assert.match(await page.locator('#progress-stats').innerText(),/1\/29/);
  await page.getByRole('tab',{name:'Реликвии',exact:true}).click();
  const spell=page.locator('#progress-relics article').filter({has:page.getByRole('heading',{name:'Spell Prism',exact:true})});
  await spell.getByRole('checkbox',{name:'Создана'}).check();
  await page.reload();
  assert.equal(await page.locator('#progress-heroes article').filter({has:page.getByRole('heading',{name:'Axe',exact:true})}).getByRole('checkbox',{name:'Открыт'}).isChecked(),true);
  assert.match(await page.locator('#progress-stats').innerText(),/1\/22/);
  await page.locator('a[href="#pick"]').first().click();
  await page.locator('#pick').waitFor({state:'visible'});
  assert.equal(await page.locator('#pick-hero-gallery button').count(),29);
  assert.equal(await page.locator('#pick-hero-gallery button:disabled').count(),9);
  await page.locator('#pick-pool').selectOption('custom');
  assert.equal(await page.locator('#unlocks input[data-hero-id="axe"]').isChecked(),true);
  await page.locator('a[href="#guides"]').first().click();
  await page.locator('#guides').waitFor({state:'visible'});
  assert.equal(await page.locator('#guide-hero-gallery button:disabled').count(),9);
  assert.equal(await page.locator('#guide-hero option:disabled').count(),9);
  await page.locator('#guide-hero-gallery [data-hero-id="gyrocopter"]').click();
  assert.equal(await page.locator('#guide-hero').inputValue(),'gyrocopter');
  assert.ok(await page.locator('#guide-relics article').count()>0);
  assert.match(await page.locator('#guide-overview').innerText(),/Mjollnir/);
  await page.locator('#guide-route article').filter({has:page.getByRole('heading',{name:'Mjollnir',exact:true})}).getByRole('checkbox').check();
  assert.match(await page.locator('#guide-overview').innerText(),/Daedalus/);
  assert.deepEqual(errors,[]);
  // Imported game checkpoints stay separate from manual wins, and use UI level 3 = ascension 2.
  await page.locator('a[href="#progress"]').first().click();
  await page.evaluate(()=>globalThis.MidwayProgress.loadSnapshot({type:'midway-dota-snapshot',schema:1,eventId:54,source:'dota-gc',accountId:'1234',fetchedAt:'2026-12-07T10:00:00Z',coverage:{heroes:true,unlocked:true,achievements:false,relics:true,souvenirs:true},heroChecks:{axe:[{ascension:2,completed:true}]},unlocked:['axe'],achievements:[],relics:['Spell Prism'],souvenirs:[],stats:{gamesPlayed:'27'}},'file'));
  assert.equal(await page.locator('#progress-view').inputValue(),'game');
  assert.equal(await page.locator('#progress-difficulty').inputValue(),'2');
  assert.equal(await page.locator('#progress-heroes [data-hero-id="axe"] .hero-state').textContent(),'Цель закрыта');
  await page.locator('#progress-difficulty').selectOption('3');
  assert.equal(await page.locator('#progress-heroes [data-hero-id="axe"] .hero-state').textContent(),'Нет подтверждения');
  await page.locator('#progress-view').selectOption('manual');
  assert.equal(await page.locator('#progress-heroes [data-hero-id="axe"] select').inputValue(),'3');
  assert.equal(await page.locator('#sync-refresh').isDisabled(),true);
  await page.locator('#sync-connect').click();
  assert.equal(await page.locator('#sync-settings').getAttribute('open'),'');
  assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),true);
  assert.deepEqual(errors,[]);
  console.log('Browser smoke: original assets, progress persistence, Dota checkpoint provenance, profile tabs, shared unlocks and guide purchase tracking OK');
 } finally {await browser.close();}
})().catch(err=>{console.error(err);process.exitCode=1;});
