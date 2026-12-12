const {chromium}=require('playwright');
const path=require('node:path');
const {pathToFileURL}=require('node:url');
(async()=>{
 const browser=await chromium.launch({headless:true,args:['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader']});
 const results=[];
 try{
 for(const viewport of [{width:1000,height:760},{width:360,height:780}]){
 const context=await browser.newContext({viewport,reducedMotion:'reduce'});
 const page=await context.newPage(),errors=[];
 page.on('pageerror',e=>errors.push(e.message));
 await page.goto(pathToFileURL(path.resolve('flagella-motion.html')).href);
 const helix=page.locator('#helix'),play=page.locator('#play');
 const initial=await helix.getAttribute('d');
 await page.waitForTimeout(100);const idle=initial===await helix.getAttribute('d');
 await play.click();
 await page.waitForFunction(initial=>document.getElementById('helix').getAttribute('d')!==initial,initial);
 const moved=await helix.getAttribute('d');
 await play.click();const stopped=await helix.getAttribute('d');
 await page.waitForTimeout(120);
 const paused=stopped===await helix.getAttribute('d');
 await page.click('#reset');
 const reset=initial===await helix.getAttribute('d');
 const fixed=initial.startsWith('M98.00 145.00')&&moved.startsWith('M98.00 145.00')&&initial.trim().endsWith('L504.00 145.00')&&moved.trim().endsWith('L504.00 145.00');
 const responsive=await page.evaluate(()=>document.documentElement.scrollWidth===window.innerWidth);
 await page.locator('a[href="gallery.html"]').click();
 await page.waitForFunction(()=>document.querySelector('#status')?.textContent!=='Загрузка…');
 const link=page.locator('a[href="flagella-motion.html"]');
 const linked=(await link.count())===1&&(await link.getAttribute('target'))==='_blank';
 const engine=await page.locator('#status').textContent();
 const pass=idle&&paused&&reset&&fixed&&responsive&&linked&&!errors.length&&engine==='WebGL 2';
 results.push({viewport,idle,moved:moved!==initial,paused,reset,fixed,responsive,linked,engine,errors,pass});
 await context.close();
 }
 }finally{await browser.close();console.log('SCHEMATIC_SUMMARY='+JSON.stringify(results));}
 if(results.length!==2||results.some(r=>!r.pass))process.exitCode=1;
})().catch(e=>{console.error(e.message);process.exitCode=1});
