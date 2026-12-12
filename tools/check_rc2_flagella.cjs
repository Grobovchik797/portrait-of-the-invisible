const {chromium}=require('playwright'),fs=require('fs'),path=require('path'),assert=require('node:assert/strict'),{pathToFileURL}=require('url'),crypto=require('crypto');
const root=process.argv[2];
(async()=>{
 const b=await chromium.launch({headless:true,args:['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader']});
 const reports=[];
 try{
 for(const backend of ['webgl','canvas']){
  const ctx=await b.newContext({viewport:{width:1280,height:920},acceptDownloads:true,reducedMotion:'reduce'});
  if(backend==='canvas')await ctx.addInitScript(()=>{const o=HTMLCanvasElement.prototype.getContext;HTMLCanvasElement.prototype.getContext=function(t,...a){return t==='webgl2'?null:o.call(this,t,...a)}});
  const page=await ctx.newPage(),errors=[];page.on('pageerror',e=>errors.push(e.message));
  await page.goto(pathToFileURL(path.resolve('gallery.html')).href);
  await page.waitForFunction(()=>document.querySelector('#status').textContent!=='Загрузка…');
  assert.equal(await page.locator('#status').textContent(),backend==='webgl'?'WebGL 2':'Совместимый 3D-режим');
  const audit=await page.evaluate(()=>{
    const eq=(a,b)=>a.length===b.length&&a.every((v,i)=>v===b[i]);
    const original=meshes.map(m=>({p:m.p.slice(),n:m.n.slice(),c:m.c.slice(),f:m.f.slice()}));
    const fixed=flagRest.map(r=>Math.max(...Array.from({length:12*24},(_,i)=>r.p[i*3])));
    const max=[0,0,0,0],normalError=[0,0,0,0];let roots=true,staticMeshes=true,finite=true;
    const ringRisk=[];
    function proxy(){
      const rings=meshes.slice(1,5).map(m=>Array.from({length:310},(_,r)=>{
        const c=[0,0,0];for(let q=0;q<24;q++)for(let a=0;a<3;a++)c[a]+=m.p[(r*24+q)*3+a]/24;
        let rad=0;for(let q=0;q<24;q++){let k=(r*24+q)*3;rad=Math.max(rad,Math.hypot(m.p[k]-c[0],m.p[k+1]-c[1],m.p[k+2]-c[2]))}
        return [...c,rad];
      }));
      let min=Infinity,overlap=0;
      for(let i=0;i<4;i++)for(let j=i+1;j<4;j++)for(const a of rings[i])for(const b of rings[j]){
        const d=Math.hypot(a[0]-b[0],a[1]-b[1],a[2]-b[2])-a[3]-b[3];min=Math.min(min,d);if(d<0)overlap++;
      }
      return {min,overlap};
    }
    ringRisk.push({phase:null,...proxy()});
    const initialHash=flagRest.map(r=>r.p.slice());
    for(let k=0;k<12;k++){
      setFlagPhase(k*Math.PI/6);
      if(k%2===0)ringRisk.push({phase:k*Math.PI/6,...proxy()});
      for(let f=0;f<4;f++){
        const m=meshes[f+1],r=flagRest[f];
        roots&&=eq(m.p.slice(0,12*24*3),r.p.slice(0,12*24*3))&&eq(m.n.slice(0,12*24*3),r.n.slice(0,12*24*3))&&eq(m.p.slice(7440*3,7441*3),r.p.slice(7440*3,7441*3));
        for(let i=0;i<m.p.length;i+=3){max[f]=Math.max(max[f],Math.hypot(m.p[i]-r.p[i],m.p[i+1]-r.p[i+1],m.p[i+2]-r.p[i+2]));const L=Math.hypot(m.n[i],m.n[i+1],m.n[i+2]);finite&&=Number.isFinite(L)&&Number.isFinite(m.p[i+1])&&Number.isFinite(m.p[i+2]);normalError[f]=Math.max(normalError[f],Math.abs(L-1))}
      }
      for(let i=0;i<meshes.length;i++){const m=meshes[i],r=original[i];staticMeshes&&=eq(m.f,r.f)&&eq(m.c,r.c)&&(i>=1&&i<=4||eq(m.p,r.p)&&eq(m.n,r.n))}
    }
    setFlagPhase(0);const phase0=meshes.slice(1,5).map(m=>m.p.slice());
    setFlagPhase(2*Math.PI);const loop=meshes.slice(1,5).every((m,i)=>eq(m.p,phase0[i]));
    setFlagPhase(null);
    const reset=meshes.slice(1,5).every((m,i)=>eq(m.p,initialHash[i])&&eq(m.n,flagRest[i].n));
    return {fixed,max,normalError,roots,staticMeshes,finite,loop,reset,ringRisk};
  });
  assert(audit.roots&&audit.staticMeshes&&audit.finite&&audit.loop&&audit.reset&&audit.fixed.every(x=>x<1.85)&&audit.max.every(x=>x>.18&&x<.25)&&audit.normalError.every(x=>x<.002),JSON.stringify(audit));
  assert.equal(await page.evaluate(()=>flagPhase),null);
  await page.click('#flagPlay');await page.waitForFunction(()=>flagRunning&&flagPhase>.05);
  await page.click('#flagPlay');const pause=await page.evaluate(()=>flagPhase);await page.waitForTimeout(300);
  assert.equal(await page.evaluate(()=>flagPhase),pause);
  await page.click('#flagPlay');await page.waitForFunction(old=>flagRunning&&Math.abs(flagPhase-old)>.05,pause);
  await page.click('#flagReset');assert(await page.evaluate(()=>!flagRunning&&flagPhase===null));
  // Browser pagehide and reduced-motion change: no unrequested motion.
  await page.click('#flagPlay');await page.evaluate(()=>window.dispatchEvent(new Event('pagehide')));assert(await page.evaluate(()=>!flagRunning));
  await page.click('#flagReset');
  await page.emulateMedia({reducedMotion:'no-preference'});await page.click('#flagPlay');await page.emulateMedia({reducedMotion:'reduce'});await page.waitForFunction(()=>!flagRunning);
  await page.click('#flagReset');
  await page.click('#flagPlay');await page.click('#poster');assert(await page.evaluate(()=>!flagRunning&&flagPhase===null));assert(await page.locator('#flagPlay').isDisabled());
  await page.click('#poster');await page.click('#flagPlay');await page.click('#v12');assert(await page.evaluate(()=>!flagRunning&&flagPhase===null));
  for(const [v,view,y,p] of [[11,'portrait',0,0],[11,'side',.85,.22],[12,'habitat',.75,.25]]){
    await page.evaluate(({v,y,p})=>{stage.style.height='534px';select(v);yaw=y;pitch=p;zoom=1;size();draw();dirty=true},{v,y,p});
    for(const [name,phase] of [['rest',null],['0',0],['90',Math.PI/2],['180',Math.PI],['270',3*Math.PI/2]]){
      await page.evaluate(phase=>{setFlagPhase(phase);flagUI();draw();dirty=true},phase);
      await page.waitForTimeout(100);
      await page.locator('#stage').screenshot({path:path.join(root,backend+'-'+view+'-'+name+'.png')});
    }
  }
  await page.click('#flagReset');
  for(const v of [11,12]){await page.click('#v'+v);const ev=page.waitForEvent('download');await page.click('#download');const dl=await ev;const h=crypto.createHash('sha256').update(fs.readFileSync(await dl.path())).digest('hex');assert.equal(h,v===11?'2a37fa10846f0c9db832f74b1d8503d6e741b2c390a3bfef967dd7dfb3d0a224':'3ccced781937a2ac54d92ab56211575f6bc1d87427ef20ff6609e03d88c3ceb2')}
  assert.deepEqual(errors,[]);
  reports.push({backend,audit,controls:'play/pause/resume/reset/poster/scene/pagehide/reduced-motion',exports:2});
  await ctx.close();
 }
 console.log('RC2_MOTION_AUDIT='+JSON.stringify(reports));
 fs.writeFileSync(path.join(root,'audit.json'),JSON.stringify(reports,null,2));
 }finally{await b.close()}
})().catch(e=>{console.error(e.message);process.exitCode=1});
