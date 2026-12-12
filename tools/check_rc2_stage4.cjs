const {chromium}=require('playwright'),fs=require('fs'),path=require('path'),assert=require('node:assert/strict'),{pathToFileURL}=require('url'),crypto=require('crypto');
const root=process.argv[2],base='http://127.0.0.1:8765';
const report=[];
const median=a=>a.slice().sort((x,y)=>x-y)[Math.floor(a.length/2)];
async function ready(page){await page.waitForFunction(()=>document.querySelector('#status')?.textContent&&document.querySelector('#status').textContent!=='Загрузка…');}
(async()=>{
const browser=await chromium.launch({headless:true,args:['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader']});
try {
 for(const backend of ['webgl','canvas']){
  for(const variant of ['before','after']){
   const ctx=await browser.newContext({viewport:{width:1280,height:920},deviceScaleFactor:1,acceptDownloads:true});
   if(backend==='canvas')await ctx.addInitScript(()=>{const o=HTMLCanvasElement.prototype.getContext;HTMLCanvasElement.prototype.getContext=function(t,...a){return t==='webgl2'?null:o.call(this,t,...a)}});
   const page=await ctx.newPage(),errors=[];page.on('pageerror',e=>errors.push(e.message));
   await page.goto(base+'/'+variant+'/gallery.html');await ready(page);
   assert.equal(await page.locator('#status').textContent(),backend==='webgl'?'WebGL 2':'Совместимый 3D-режим');
   await page.locator('#v11').click();
   await page.screenshot({path:path.join(root,backend+'-'+variant+'-desktop.png'),fullPage:true});
   const perf=await page.evaluate(()=>{
    const gl=canvas.getContext('webgl2'),px=new Uint8Array(4),phase=[],drawMs=[];
    stage.style.width='840px';stage.style.height='420px';size();
    for(let i=0;i<10;i++){let t=performance.now();setFlagPhase(i*.7);const a=performance.now()-t;t=performance.now();draw();if(gl){gl.finish();gl.readPixels(0,0,1,1,gl.RGBA,gl.UNSIGNED_BYTE,px)}const b=performance.now()-t;if(i>=3){phase.push(a);drawMs.push(b)}}
    const dimensions=[canvas.width,canvas.height];stage.style.width='';stage.style.height='';setFlagPhase(null);size();return {phase,drawMs,dimensions};
   });
   assert(perf.phase.every(Number.isFinite)&&perf.drawMs.every(Number.isFinite));
   report.push({backend,variant,phaseMedian:median(perf.phase),drawMedian:median(perf.drawMs),...perf});
   if(variant==='after'){
    await page.click('#flagPlay');await page.waitForFunction(()=>flagRunning&&flagPhase>.05);await page.click('#flagPlay');const pause=await page.evaluate(()=>flagPhase);await page.waitForTimeout(150);assert.equal(await page.evaluate(()=>flagPhase),pause);
    await page.click('#flagPlay');await page.waitForFunction(old=>flagRunning&&Math.abs(flagPhase-old)>.01,pause);
    const cap=await page.evaluate(()=>{stage.style.width='1060px';size();return [canvas.width,canvas.height]});
    if(backend==='canvas')assert(cap[0]<=840&&cap[1]<=840);
    await page.click('#flagReset');assert(await page.evaluate(()=>!flagRunning&&flagPhase===null&&meshes.slice(1,5).every((m,i)=>m.p.every((v,k)=>v===flagRest[i].p[k])&&m.n.every((v,k)=>v===flagRest[i].n[k]))));
    const restored=await page.evaluate(()=>{size();const d=[canvas.width,canvas.height];stage.style.width='';return d});
    if(backend==='canvas')assert(restored[0]>cap[0]);
    const roots=await page.evaluate(()=>{let ok=true;for(let i=0;i<12;i++){setFlagPhase(i*Math.PI/6);for(let f=0;f<4;f++){const m=meshes[f+1],r=flagRest[f];ok&&=m.p.slice(0,864).every((x,k)=>x===r.p[k])&&m.n.slice(0,864).every((x,k)=>x===r.n[k])&&m.p.slice(22320,22323).every((x,k)=>x===r.p[22320+k])&&m.n.every(Number.isFinite)}}setFlagPhase(null);return ok});
    assert(roots);
    await page.locator('.extras summary').click();await page.click('#poster');assert(await page.locator('#flagPlay').isDisabled());await page.click('#poster');
    for(const v of [11,12]){await page.click('#v'+v);const ev=page.waitForEvent('download');await page.click('#download');const dl=await ev;const h=crypto.createHash('sha256').update(fs.readFileSync(await dl.path())).digest('hex');assert.equal(h,v===11?'2a37fa10846f0c9db832f74b1d8503d6e741b2c390a3bfef967dd7dfb3d0a224':'3ccced781937a2ac54d92ab56211575f6bc1d87427ef20ff6609e03d88c3ceb2')}
    if(backend==='webgl'){await page.click('#v11');await page.click('#flagPlay');await page.evaluate(()=>canvas.getContext('webgl2').getExtension('WEBGL_lose_context').loseContext());await page.waitForFunction(()=>document.querySelector('#status').textContent==='Совместимый 3D-режим');assert(await page.evaluate(()=>!flagRunning));await page.click('#flagReset');}
    report.push({backend,controls:true,roots,cap,restored,contextLoss:backend==='webgl'?'passed':'not applicable',exports:2});
   }
   assert.deepEqual(errors,[]);await ctx.close();
  }
 }
 for(const viewport of [{width:1280,height:920},{width:390,height:844},{width:844,height:390}]){
  const label=viewport.width+'x'+viewport.height,ctx=await browser.newContext({viewport,deviceScaleFactor:1,hasTouch:viewport.width!==1280});
  const page=await ctx.newPage(),errors=[];page.on('pageerror',e=>errors.push(e.message));
  // Capture before/after actual shell at identical viewport; show gallery in both.
  for(const variant of ['before','after']){
    await page.goto(base+'/'+variant+'/index.html');await page.click('#art');
    const f=page.frameLocator('#exhibit');await f.locator('#flagPlay:not([disabled])').waitFor();
    await page.screenshot({path:path.join(root,'shell-'+variant+'-'+label+'.png')});
    if(variant==='after'){
      const box=await page.evaluate(()=>({w:innerWidth,scroll:document.documentElement.scrollWidth}));
      const inside=await f.locator('body').evaluate(b=>({w:innerWidth,scroll:document.documentElement.scrollWidth,stage:b.querySelector('#stage').getBoundingClientRect().width,button:b.querySelector('#flagPlay').getBoundingClientRect().height}));
      assert(box.w===box.scroll&&inside.w===inside.scroll&&inside.stage<=inside.w&&inside.button>=42,JSON.stringify({box,inside}));
      await f.locator('#flagPlay').click();await f.locator('#flagPlay[aria-pressed=true]').waitFor();await f.locator('#flagReset').click();
      await page.click('#compact');assert(await page.locator('body').evaluate(b=>b.classList.contains('presentation')));await page.click('#compact');assert(!(await page.locator('body').evaluate(b=>b.classList.contains('presentation'))));
      await page.evaluate(()=>{document.documentElement.requestFullscreen=()=>Promise.reject(Error('test denial'))});
      await page.click('#present');await page.locator('#screenStatus').filter({hasText:'не разрешил'}).waitFor();assert(!(await page.locator('body').evaluate(b=>b.classList.contains('presentation'))));
      // Try genuine native fullscreen on desktop separately and record actual support.
      let native='not tested on mobile viewport';
      if(viewport.width===1280){
        await page.evaluate(()=>{delete document.documentElement.requestFullscreen});
        await page.click('#present');await page.waitForTimeout(250);
        native=await page.evaluate(()=>!!document.fullscreenElement)?'entered':'denied by browser';
        if(native==='entered'){assert.equal(await page.locator('#present').getAttribute('aria-pressed'),'true');await page.click('#present');await page.waitForFunction(()=>!document.fullscreenElement)}
      }
      await page.click('#science');await f.locator('#view').waitFor({timeout:60000});
      await page.click('#art');await f.locator('#flagPlay:not([disabled])').waitFor();
      report.push({viewport:label,box,inside,navigation:true,compact:true,fullscreenDenial:true,native});
    }
  }
  assert.deepEqual(errors,[]);await ctx.close();
 }
 // Actual single-file preview from file://, same shell/controls.
 const page=await browser.newPage({viewport:{width:1280,height:920}}),errors=[];page.on('pageerror',e=>errors.push(e.message));
 await page.goto(pathToFileURL(path.join(root,'portrait-v014-rc2-stage4.html')).href);
 const f=page.frameLocator('#exhibit');await f.locator('#flagPlay:not([disabled])').waitFor();await f.locator('#flagPlay').click();await f.locator('#flagPlay[aria-pressed=true]').waitFor();await f.locator('#flagReset').click();
 await page.click('#science');await f.locator('#view').waitFor();await page.click('#art');await f.locator('#flagPlay:not([disabled])').waitFor();await f.locator('.extras summary').click();await f.locator('a[href="flagella-motion.html"]').click();await f.locator('#play').waitFor();await f.locator('a[href="gallery.html"]').click();await f.locator('#flagPlay:not([disabled])').waitFor();assert.deepEqual(errors,[]);report.push({standalone:true});
 console.log('RC2_UI_AUDIT='+JSON.stringify(report));fs.writeFileSync(path.join(root,'ui-audit.json'),JSON.stringify(report,null,2));
}finally{await browser.close()}
})().catch(e=>{console.error(e.message);process.exitCode=1});
