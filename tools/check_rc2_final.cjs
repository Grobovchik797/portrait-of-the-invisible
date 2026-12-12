const {chromium}=require('playwright'),fs=require('fs'),path=require('path'),assert=require('node:assert/strict'),{pathToFileURL}=require('url'),crypto=require('crypto');
const root=process.argv[2],base='http://127.0.0.1:8765';
const results=[];
const pass=(name,details={})=>{results.push({name,pass:true,...details});console.log('PASS '+name)};
const sha=b=>crypto.createHash('sha256').update(b).digest('hex');
const waitArt=f=>f.locator('#flagPlay:not([disabled])').waitFor({timeout:60000});
const waitScience=f=>f.locator('#view').waitFor({timeout:60000});
(async()=>{
const browser=await chromium.launch({headless:true,args:['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader']});
try {
 const ctx=await browser.newContext({viewport:{width:1280,height:920},acceptDownloads:true});
 const page=await ctx.newPage(),errors=[],parts=new Set();
 page.on('pageerror',e=>errors.push(e.message));page.on('response',r=>{if(r.ok()&&/\/research-data\/part-\d\.txt$/.test(r.url()))parts.add(r.url().split('/').pop())});
 await page.goto(base+'/index.html');const f=page.frameLocator('#exhibit');await waitArt(f);
 assert.equal(await page.locator('#art').getAttribute('aria-current'),'page');pass('default gallery');
 await f.locator('#flagPlay').click();await f.locator('#flagPlay[aria-pressed=true]').waitFor();await page.click('#art');assert.equal(await f.locator('#flagPlay').getAttribute('aria-pressed'),'true');await f.locator('#flagReset').click();pass('active tab preserves motion state');
 await page.click('#science');await waitScience(f);assert.equal(parts.size,8);pass('eight real HTTP parts');
 const fr=page.frames().find(x=>x!==page.mainFrame());
 for(const mode of ['inside','habitat','urease','outside']){
  await f.locator('[data-chapter="'+mode+'"]').click();assert.equal(await fr.evaluate(()=>window.document.querySelector('[data-chapter][aria-pressed=true]').dataset.chapter),mode);pass('chapter '+mode);
 }
 await f.locator('[data-chapter=inside]').click();
 assert.equal(await f.locator('.legend').count(),6);
 for(let i=0;i<6;i++){const el=f.locator('.legend').nth(i);await el.click();assert.equal(await el.getAttribute('aria-pressed'),'true');assert(await f.locator('#focusInfo').isVisible());assert.equal(await fr.evaluate(()=>selected),i);pass('anatomical structure '+(i+1),{label:await el.locator('b').textContent()});}
 const slider=f.locator('#spread');
 for(const v of [0,50,100,0]){await slider.evaluate((e,v)=>{e.value=v;e.dispatchEvent(new Event('input',{bubbles:true}))},v);await fr.waitForFunction(v=>Math.abs(spread-v/100)<.015,v);assert.equal(await slider.inputValue(),String(v));pass('anatomical spread '+v);}
 await f.locator('[data-chapter=urease]').click();const enzyme=await fr.evaluate(()=>window.document.querySelector('#enzyme').textContent);await f.locator('#enzyme').click();assert.notEqual(await f.locator('#enzyme').textContent(),enzyme);pass('urease toggle');
 await f.locator('[data-chapter=outside]').click();await f.locator('#compareToggle').click();assert(await fr.evaluate(()=>compare));await f.locator('#compareToggle').click();assert(!(await fr.evaluate(()=>compare)));pass('three morphology comparison');
 // Real elapsed time, no artificial clock or seek. Record chapter transitions and anatomy/urease states.
 await f.locator('#tourStart').click();const begin=Date.now();const states=[];let last=-1,seenSpread=false,seenEnzymeOff=false;
 while(Date.now()-begin<85000){
  const t=await fr.evaluate(()=>({running:!!tour,index:tour?.index,elapsed:tour?.elapsed,mode,spread,enzyme,paused:tour?.paused}));
  if(!t.running)break;
  if(t.index!==last){states.push({index:t.index,mode:t.mode,elapsed:t.elapsed});last=t.index;await page.screenshot({path:path.join(root,'tour-'+t.index+'.png')});}
  seenSpread||=t.index===1&&t.spread>.85;seenEnzymeOff||=t.index===3&&!t.enzyme;
  await page.waitForTimeout(300);
 }
 const elapsed=Date.now()-begin;assert(await fr.evaluate(()=>tour===null&&!motion&&!auto));assert.deepEqual(states.map(s=>s.index),[0,1,2,3]);assert(elapsed>=63000&&elapsed<=85000&&seenSpread&&seenEnzymeOff);assert(!(await f.locator('#tourOverlay').isVisible()));pass('full real-time tour',{elapsedMs:elapsed,states,seenSpread,seenEnzymeOff});
 await f.locator('#museumExit').click();await f.locator('[data-chapter=inside]').click();assert.equal(await fr.evaluate(()=>mode),'inside');pass('manual control after tour');
 await page.click('#art');await waitArt(f);await page.click('#science');await waitScience(f);pass('roundtrip');
 await page.click('#art');await waitArt(f);
 let block=true;await page.route('**/research-data/part-3.txt',r=>block?r.fulfill({status:503,body:'test failure'}):r.continue());
 await page.click('#science');await f.locator('#retry').waitFor();assert.match(await f.locator('#status').textContent(),/503/);pass('HTTP 503');
 await f.locator('a[href="gallery.html"]').click();await waitArt(f);await page.locator('#art[aria-current=page]').waitFor({state:'attached'});pass('loader internal navigation');
 await page.click('#science');await f.locator('#retry').waitFor();block=false;await f.locator('#retry').click();await waitScience(f);pass('retry with real data');
 assert.deepEqual(errors,[]);await ctx.close();
 for(const backend of ['webgl','canvas']){
  const ctx=await browser.newContext({viewport:{width:390,height:844},hasTouch:true,acceptDownloads:true,reducedMotion:'reduce'});
  if(backend==='canvas')await ctx.addInitScript(()=>{const o=HTMLCanvasElement.prototype.getContext;HTMLCanvasElement.prototype.getContext=function(t,...a){return t==='webgl2'||t==='webgl'||t==='experimental-webgl'?null:o.call(this,t,...a)}});
  const p=await ctx.newPage(),err=[];p.on('pageerror',e=>err.push(e.message));await p.goto(base+'/index.html');const f=p.frameLocator('#exhibit');await waitArt(f);const g=p.frames().find(x=>x!==p.mainFrame());
  assert.equal(await f.locator('#status').textContent(),backend==='webgl'?'WebGL 2':'Совместимый 3D-режим');
  assert(await g.evaluate(()=>flagPhase===null&&!flagRunning));
  const box=await f.locator('#flagPlay').boundingBox();assert(box&&box.y+box.height<=845);assert(await g.evaluate(()=>document.documentElement.scrollWidth===innerWidth));
  await f.locator('#flagPlay').tap();await g.waitForFunction(()=>flagRunning&&flagPhase>.05);await f.locator('#flagPlay').tap();const phase=await g.evaluate(()=>flagPhase);await p.waitForTimeout(200);assert.equal(await g.evaluate(()=>flagPhase),phase);await f.locator('#flagPlay').tap();await g.waitForFunction(old=>flagRunning&&Math.abs(flagPhase-old)>.01,phase);await f.locator('#flagReset').tap();assert(await g.evaluate(()=>flagPhase===null&&!flagRunning));pass(backend+' mobile animation controls');
  await p.emulateMedia({reducedMotion:'no-preference'});await f.locator('#flagPlay').tap();await p.emulateMedia({reducedMotion:'reduce'});await g.waitForFunction(()=>!flagRunning);await f.locator('#flagReset').tap();pass(backend+' reduced motion change');
  await f.locator('.extras summary').click();await f.locator('#poster').click();assert(await f.locator('#flagPlay').isDisabled());await f.locator('#poster').click();pass(backend+' original poster');
  for(const v of [11,12]){await f.locator('#v'+v).click();const ev=p.waitForEvent('download');await f.locator('#download').click();const d=await ev;assert.equal(sha(fs.readFileSync(await d.path())),v===11?'2a37fa10846f0c9db832f74b1d8503d6e741b2c390a3bfef967dd7dfb3d0a224':'3ccced781937a2ac54d92ab56211575f6bc1d87427ef20ff6609e03d88c3ceb2');pass(backend+' original GLB '+v)}
  if(backend==='webgl'){await f.locator('#v11').click();await f.locator('#flagPlay').click();await g.evaluate(()=>canvas.getContext('webgl2').getExtension('WEBGL_lose_context').loseContext());await f.locator('#status').filter({hasText:'Совместимый 3D-режим'}).waitFor();assert(await g.evaluate(()=>!flagRunning));pass('context loss during animation');}
  await p.click('#science');await waitScience(f);const sc=p.frames().find(x=>x!==p.mainFrame());await f.locator('[data-chapter=inside]').click();await sc.waitForFunction(()=>mode==='inside');assert.equal(await f.locator('.legend').count(),6);pass(backend+' science mobile chapter');
  assert.deepEqual(err,[]);await ctx.close();
 }
 for(const viewport of [{width:1280,height:920},{width:390,height:844},{width:844,height:390}]){
  const p=await browser.newPage({viewport}),errors=[];p.on('pageerror',e=>errors.push(e.message));await p.goto(pathToFileURL(path.join(root,'portrait-v014-rc2-final.html')).href);const f=p.frameLocator('#exhibit');await waitArt(f);
  await f.locator('#flagPlay').click();await f.locator('#flagPlay[aria-pressed=true]').waitFor();await f.locator('#flagReset').click();
  await p.click('#science');await waitScience(f);await p.click('#art');await waitArt(f);
  await f.locator('.extras summary').click();await f.locator('a[href="flagella-motion.html"]').click();await f.locator('#play').waitFor();await f.locator('a[href="gallery.html"]').click();await waitArt(f);
  assert.deepEqual(errors,[]);pass('standalone '+viewport.width+'x'+viewport.height);await p.close();
 }
}finally{await browser.close();fs.writeFileSync(path.join(root,'final-regression.json'),JSON.stringify(results,null,2));console.log('FINAL_REGRESSION='+JSON.stringify(results));}
})().catch(e=>{console.error(e.stack||e.message);process.exitCode=1});
