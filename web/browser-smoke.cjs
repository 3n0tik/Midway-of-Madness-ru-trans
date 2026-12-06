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
  await page.locator('#pick-pool').selectOption('custom');
  assert.equal(await page.locator('#unlocks input[data-hero-id="axe"]').isChecked(),true);
  await page.locator('a[href="#guides"]').first().click();
  await page.locator('#guides').waitFor({state:'visible'});
  await page.locator('#guide-hero').selectOption('gyrocopter');
  assert.ok(await page.locator('#guide-relics article').count()>0);
  assert.match(await page.locator('#guide-overview').innerText(),/Mjollnir/);
  await page.locator('#guide-route article').filter({has:page.getByRole('heading',{name:'Mjollnir',exact:true})}).getByRole('checkbox').check();
  assert.match(await page.locator('#guide-overview').innerText(),/Daedalus/);
  assert.deepEqual(errors,[]);
  console.log('Browser smoke: progress, reload, shared unlocks, guide purchase tracking OK');
 } finally {await browser.close();}
})().catch(err=>{console.error(err);process.exitCode=1;});
