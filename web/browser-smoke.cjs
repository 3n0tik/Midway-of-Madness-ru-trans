const {chromium}=require('playwright');
const assert=require('node:assert/strict');
const path=require('node:path');
const {pathToFileURL}=require('node:url');
(async()=>{
 const browser=await chromium.launch({headless:true});
 try {
  const page=await browser.newPage({viewport:{width:390,height:844}});
  // Test local UI without network dependencies; image fallbacks must be safe.
  await page.route('https://**/*',route=>route.abort());
  const errors=[];page.on('pageerror',err=>errors.push(err.message));
  await page.goto(pathToFileURL(path.resolve('web-dist/index.html')).href);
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
  await page.locator('#relic-hero').selectOption('gyrocopter');
  assert.ok(await page.locator('#progress-relics article').count()<22);
  await page.locator('#relic-hero').selectOption('all');
  const axe=page.locator('#progress-heroes article').filter({has:page.getByRole('heading',{name:'Axe',exact:true})});
  await axe.getByRole('checkbox',{name:'Открыт'}).check();
  await axe.locator('select').selectOption('3');
  assert.match(await page.locator('#progress-stats').innerText(),/1\/29/);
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
  console.log('Browser smoke: progress, reload, shared unlocks, guide purchase tracking OK');
 } finally {await browser.close();}
})().catch(err=>{console.error(err);process.exitCode=1;});
