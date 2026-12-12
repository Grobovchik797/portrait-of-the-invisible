const {chromium}=require('playwright');
const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto');
const out=process.argv[2], base=process.argv[3]||'http://127.0.0.1:8765';
const results=[];
const record=(name,pass,details={})=>results.push({name,pass:!!pass,...details});
const hash=b=>crypto.createHash('sha256').update(b).digest('hex');
const meta=JSON.parse(fs.readFileSync(path.join(out,'glb.json')));
async function settle(frame){await frame.locator('body').waitFor();await frame.waitForFunction(()=>!document.getElementById('retry')&&document.querySelector('canvas'),null,{timeout:60000});}
(async()=>{
const browser=await chromium.launch({headless:true,args:['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader']});
try{
for(const viewport of [{width:1280,height:800},{width:390,height:844},{width:844,height:390}]){
 const label=viewport.width+'x'+viewport.height;
 const ctx=await browser.newContext({viewport,acceptDownloads:true});
 const page=await ctx.newPage();const errors=[],parts=new Set();
 page.on('pageerror',e=>errors.push(e.message.slice(0,200)));
 page.on('response',r=>{if(r.ok()&&/\/research-data\/part-\d\.txt$/.test(r.url()))parts.add(r.url().split('/').pop())});
 try{
 await page.goto(base+'/index.html');
 const frame=page.frames().find(f=>f!==page.mainFrame());if(!frame)throw Error('No exhibit frame');
 await settle(frame);
 const science=await frame.evaluate(()=>({title:document.title,canvas:[...document.querySelectorAll('canvas')].map(c=>({id:c.id,w:c.width,h:c.height})),buttons:[...document.querySelectorAll('button')].map(b=>({id:b.id,text:b.textContent.trim().slice(0,100),title:b.title,aria:b.getAttribute('aria-label')})).slice(0,90),inputs:[...document.querySelectorAll('input')].map(e=>({id:e.id,type:e.type,title:e.title})).slice(0,40),body:document.body.innerText.slice(0,1400)}));
 record(label+' science assembly',parts.size===8&&science.canvas.some(c=>c.w>0&&c.h>0),{parts:parts.size,science});
 await frame.locator('canvas').first().screenshot({path:path.join(out,label+'-science.png')});
 // Test actual science controls via discovered accessible text; no invented selectors.
 const controls=frame.getByRole('button');const candidates=await controls.all();
 const chapters=[];let tour=null;
 for(const b of candidates){const info=await b.evaluate(e=>({text:e.textContent.trim(),id:e.id,title:e.title,aria:e.getAttribute('aria-label')||''}));const key=[info.text,info.id,info.title,info.aria].join(' ');if(/экскурс|tour/i.test(key)&&!/стоп|останов|stop/i.test(key)&&!tour)tour=b;if(/^(?:0?[1-4][.\s]|глава\s*[1-4])/i.test(info.text))chapters.push(b);}
 if(label==='1280x800'){
 const chapterResults=[];
 for(const b of [...chapters.slice(1,4),...chapters.slice(0,1)]){if(await b.isVisible()&&await b.isEnabled()){const before=await frame.locator('body').innerText();await b.click();await page.waitForTimeout(200);const after=await frame.locator('body').innerText();chapterResults.push({text:(await b.textContent()).trim().slice(0,100),changed:before!==after});}}
 record(label+' chapter controls',chapterResults.length===4&&chapterResults.every(c=>c.changed),{chapterResults});
 const anatomy=chapters[1];if(anatomy){await anatomy.click();const spread=frame.locator('#spread');if(await spread.isVisible()){const before=await spread.inputValue();await spread.focus();await spread.press('End');const after=await spread.inputValue();record(label+' anatomy spread control',before!==after,{before,after});}else record(label+' anatomy spread control',false,{reason:'not visible'});const inside=frame.locator('#inside');if(await inside.isVisible()&&await inside.isEnabled()){await inside.click();record(label+' anatomy cutaway control',await inside.isVisible(),{state:await inside.getAttribute('aria-pressed')});}}

 if(tour&&await tour.isVisible()&&await tour.isEnabled()){const before=await frame.locator('body').innerText();await tour.click();await page.waitForTimeout(1200);const after=await frame.locator('body').innerText();record(label+' tour start',before!==after,{control:(await tour.textContent()).trim()});const pause=frame.locator('#tourPause'),stop=frame.locator('#tourStop');if(await pause.isVisible()&&await stop.isVisible()){await pause.click();const pauseText=(await pause.textContent()).trim();await stop.click();record(label+' tour pause and stop',/▶|продолж|возобнов/i.test(pauseText)&&!(await stop.isVisible()),{pauseText});}else record(label+' tour pause and stop',false,{reason:'controls not visible'});}else record(label+' tour start',false,{reason:'Control not identified'});
 }
 await page.click('#art');await frame.locator('#v11').waitFor({timeout:60000});await frame.waitForFunction(()=>document.querySelector('#status')?.textContent!=='Загрузка…');
 await frame.click('#v11');const engine=await frame.locator('#status').textContent();
 record(label+' gallery navigation',engine==='WebGL 2'&&(await page.locator('#art').getAttribute('aria-current'))==='page',{engine});
 const fit=await page.evaluate(()=>({w:innerWidth,scroll:document.documentElement.scrollWidth,frame:document.getElementById('exhibit').getBoundingClientRect().width}));
 const inside=await frame.evaluate(()=>({w:innerWidth,scroll:document.documentElement.scrollWidth,stage:document.getElementById('stage').getBoundingClientRect().width}));
 record(label+' responsive bounds',fit.scroll===fit.w&&inside.scroll===inside.w&&inside.stage<=inside.w,{fit,inside});
 await frame.click('#plus');const zoomed=await frame.evaluate(()=>zoom>1);await page.click('#art');record(label+' active tab preserves state',zoomed&&await frame.evaluate(()=>zoom>1));
 await frame.click('#reset');
 const times=await frame.evaluate(()=>{const gl=canvas.getContext('webgl2'),ms=[],px=new Uint8Array(4);size();for(let i=0;i<8;i++){yaw=i*.08;const t=performance.now();draw();gl.finish();gl.readPixels(Math.floor(canvas.width/2),Math.floor(canvas.height/2),1,1,gl.RGBA,gl.UNSIGNED_BYTE,px);ms.push(performance.now()-t);}yaw=0;dirty=true;return ms.slice(2).sort((a,b)=>a-b);});
 record(label+' repeated render timing',times.length===6&&times.every(Number.isFinite)&&times.some(t=>t>0),{softwareMs:times,median:(times[2]+times[3])/2});
 for(const v of [11,12]){await frame.click('#v'+v);const event=page.waitForEvent('download');await frame.click('#download');const dl=await event;record(label+' GLB '+v,hash(fs.readFileSync(await dl.path()))===meta[v===11?'OLD':'DATA'].sha256);}
 await frame.click('#poster');record(label+' static poster',await frame.locator('#image').evaluate(i=>i.complete&&i.naturalWidth>0));await frame.click('#poster');
 await page.click('#science');await settle(frame);record(label+' science return',(await page.locator('#science').getAttribute('aria-current'))==='page');
 // Exercise compact fallback explicitly, not OS-native fullscreen.
 await page.evaluate(()=>{document.documentElement.requestFullscreen=()=>Promise.reject(new Error('test rejection'))});
 await page.click('#present');const compact=await page.locator('body').evaluate(b=>b.classList.contains('presentation'));
 await frame.locator('body').press('Escape');await page.waitForTimeout(100);
 const exited=await page.locator('body').evaluate(b=>!b.classList.contains('presentation'));
 record(label+' compact presentation Escape',compact&&exited);
 record(label+' page errors',errors.length===0,{errors});
 }catch(e){record(label+' integration exception',false,{error:e.message.slice(0,350),errors})}finally{await ctx.close();}
}
const ctx=await browser.newContext({viewport:{width:900,height:700}});
const page=await ctx.newPage();
let block=true;await page.route('**/research-data/part-3.txt',r=>block?r.fulfill({status:503,body:'test'}):r.continue());
await page.goto(base+'/index.html');const frame=page.frames().find(f=>f!==page.mainFrame());
await frame.locator('#retry').waitFor({state:'visible'});record('loader HTTP failure',/503/.test(await frame.locator('#status').textContent()));
await frame.locator('a[href="gallery.html"]').click();await frame.locator('#v11').waitFor();try{await page.locator('#art[aria-current="page"]').waitFor({state:'attached',timeout:10000});record('loader internal navigation',true);}catch(e){record('loader internal navigation',false,{url:frame.url(),art:await page.locator('#art').getAttribute('aria-current')});}
await page.click('#science');await frame.locator('#retry').waitFor({state:'visible'});block=false;await frame.click('#retry');await settle(frame);record('loader retry real parts',true);
await page.click('#art');await frame.locator('#v11').waitFor();await frame.waitForFunction(()=>document.querySelector('#status')?.textContent==='WebGL 2');
const loss=await frame.evaluate(()=>{const ext=canvas.getContext('webgl2').getExtension('WEBGL_lose_context');if(!ext)return false;ext.loseContext();return true;});
if(loss){await frame.waitForFunction(()=>document.querySelector('#status').textContent==='Совместимый 3D-режим');record('WebGL context loss fallback',true);}else record('WebGL context loss fallback',false,{reason:'extension unavailable'});
await ctx.close();
const nojs=await browser.newContext({javaScriptEnabled:false});const np=await nojs.newPage();await np.goto(base+'/index.html');record('no JS presentation hidden',!(await np.locator('#present').isVisible()));await nojs.close();
}finally{await browser.close();fs.writeFileSync(path.join(out,'integration.json'),JSON.stringify(results,null,2));console.log('INTEGRATION_SUMMARY='+JSON.stringify(results));}
if(results.some(r=>!r.pass))process.exitCode=1;
})().catch(e=>{console.error(e.message);process.exitCode=1});
