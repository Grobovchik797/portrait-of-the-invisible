const {chromium}=require('playwright');
const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto');
const {pathToFileURL}=require('node:url');
const out=path.resolve(process.argv[2]), baseline=path.resolve(process.argv[3]);
const metadata=JSON.parse(fs.readFileSync(path.join(out,'glb.json')));
const hash=b=>crypto.createHash('sha256').update(b).digest('hex');
(async()=>{
const browser=await chromium.launch({headless:true,args:['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader']});
const results=[];
try{
for(const [version,file] of [['before',baseline],['after',path.resolve('gallery.html')]]) {
for(const backend of ['webgl','canvas']) {
const context=await browser.newContext({viewport:{width:1000,height:760},deviceScaleFactor:1,acceptDownloads:true});
if(backend==='canvas') await context.addInitScript(()=>{const original=HTMLCanvasElement.prototype.getContext;HTMLCanvasElement.prototype.getContext=function(type,...args){return type==='webgl2'?null:original.call(this,type,...args)}});
const page=await context.newPage(),errors=[],warnings=[];
page.on('pageerror',e=>errors.push(e.message.slice(0,250)));
page.on('console',m=>{if(m.type()==='error'||m.type()==='warning')warnings.push(m.text().slice(0,250))});
await page.goto(pathToFileURL(file).href,{waitUntil:'load'});
await page.waitForFunction(()=>document.querySelector('#status').textContent!=='Загрузка…',{timeout:15000});
const engine=await page.locator('#status').textContent();
const expected=backend==='webgl'?'WebGL 2':'Совместимый 3D-режим';
if(engine!==expected) {results.push({version,backend,engine,pass:false,errors,warnings});await context.close();continue;}
for(const ver of [11,12]){
await page.click('#v'+ver);
for(const [angle,y,p] of [['front',0,0],['side',.85,.22],['reverse',2.1,-.25]]){
const stats=await page.evaluate(({y,p,backend})=>{
 yaw=y;pitch=p;zoom=1;size();const w=canvas.width,h=canvas.height;const start=performance.now();draw();
 let pixels;
 if(backend==='webgl'){const gl=canvas.getContext('webgl2');gl.finish();pixels=new Uint8Array(w*h*4);gl.readPixels(0,0,w,h,gl.RGBA,gl.UNSIGNED_BYTE,pixels);if(gl.getError()!==gl.NO_ERROR)throw Error('GL error');}
 else pixels=canvas.getContext('2d').getImageData(0,0,w,h).data;
 const ms=performance.now()-start;let visible=0,saturated=0,sum=0,minX=w,maxX=-1,minY=h,maxY=-1;
 for(let i=0;i<pixels.length;i+=4){if(!pixels[i+3])continue;visible++;const x=(i/4)%w,rawY=Math.floor(i/4/w),py=backend==='webgl'?h-1-rawY:rawY;minX=Math.min(minX,x);maxX=Math.max(maxX,x);minY=Math.min(minY,py);maxY=Math.max(maxY,py);const r=pixels[i],g=pixels[i+1],b=pixels[i+2];if(Math.max(r,g,b)>=254)saturated++;sum+=(r+g+b)/3;}
 dirty=true;return {w,h,visible,saturated,mean:visible?+(sum/visible).toFixed(2):0,bounds:[minX,minY,maxX,maxY],ms:+ms.toFixed(2)};
},{y,p,backend});
await page.evaluate(()=>new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve))));
await page.locator('#stage').screenshot({path:path.join(out,version+'-'+backend+'-'+ver+'-'+angle+'.png')});
results.push({version,backend,ver,angle,...stats,pass:stats.visible>100});
}
const event=page.waitForEvent('download');
await page.click('#download');
const dl=await event, downloaded=await dl.path();
const matches=hash(fs.readFileSync(downloaded))===metadata[ver===11?'OLD':'DATA'].sha256;
results.push({version,backend,ver,exportMatches:matches,pass:matches});
}
await page.click('#poster');const poster=await page.locator('#image').evaluate(i=>i.complete&&i.naturalWidth>0);
await page.click('#poster');await page.click('#plus');const zoomed=await page.evaluate(()=>zoom>1);
await page.click('#reset');const resetOK=await page.evaluate(()=>yaw===0&&pitch===0&&zoom===1);
results.push({version,backend,poster,zoomed,resetOK,errors,warnings,pass:poster&&zoomed&&resetOK&&!errors.length});
await context.close();
}
}
}finally{await browser.close();fs.writeFileSync(path.join(out,'browser.json'),JSON.stringify(results,null,2));console.log('BROWSER_SUMMARY='+JSON.stringify(results));}
if(!results.length||results.some(r=>!r.pass))process.exitCode=1;
})().catch(e=>{console.error(e.message);process.exitCode=1});
