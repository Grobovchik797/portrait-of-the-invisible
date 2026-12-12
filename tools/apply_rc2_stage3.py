#!/usr/bin/env python3
"""RC2 stage 3: reversible shared shear of the four display-only flagella."""
from pathlib import Path
import hashlib,sys
p=Path(sys.argv[1])
raw=p.read_bytes()
def blob(b): return hashlib.sha1(f'blob {len(b)}\0'.encode()+b).hexdigest()
assert blob(raw)=='96f5b599197010a532ad1da1491d3c531549c556','Expected tested stage 2'
lines=raw.splitlines(keepends=True)
assert len(lines)==20
protected=lines[3]
assert hashlib.sha256(protected).hexdigest()=='cebce3295a4f103c4721552fca3fdcc5105b690ecef7c38f40b1396409e5de0d'
s=raw.decode('utf-8')
def replace(old,new):
    global s
    assert s.count(old)==1, f'Nonunique or absent anchor: {old[:120]}'
    s=s.replace(old,new,1)
replace('<button id="spin" aria-pressed="false">Автовращение</button>', '<button id="spin" aria-pressed="false">Вращать модель</button><button id="flagPlay" aria-pressed="false">Оживить жгутики</button><button id="flagReset" disabled>Вернуть жгутики</button>')
replace('<div class="desc">','<p id="flagNote" style="margin:8px 0;color:#b9d8d5;font-size:13px" role="status">Жгутики неподвижны. Нажмите «Оживить жгутики», чтобы увидеть условное движение четырёх оболочек непосредственно на модели. Это учебная анимация, не измеренная кинематика вращения филамента.</p><div class="desc">')
motion=r"""
const flagRest=meshes.slice(1,5).map(m=>({p:new Float32Array(m.p),n:new Float32Array(m.n)}));
const flagStart=1.85, flagRamp=.65, flagWave=2*Math.PI/1.65, flagPeriod=3800;
let flagPhase=null,flagRunning=false,flagRevision=0,flagClock=0,flagLastDraw=0;
const flagReduced=matchMedia('(prefers-reduced-motion: reduce)');
/* Shared, invertible continuous shear (x,y,z)->(x,y+dy(x),z+dz(x)).
   The body and proximal rings are outside its support. Recompute normals
   via inverse transpose, always from immutable stage-2 copies. */
function setFlagPhase(phase){
  flagPhase=phase===null?null:((phase%(2*Math.PI))+2*Math.PI)%(2*Math.PI);
  const a=flagPhase;
  for(let f=0;f<4;f++){
    const m=meshes[f+1],rest=flagRest[f];
    if(a===null){m.p.set(rest.p);m.n.set(rest.n);continue}
    for(let i=0;i<rest.p.length;i+=3){
      const x=rest.p[i],t=Math.max(0,Math.min(1,(x-flagStart)/flagRamp));
      if(t===0){m.p.set(rest.p.subarray(i,i+3),i);m.n.set(rest.n.subarray(i,i+3),i);continue}
      const w=t*t*(3-2*t),dw=t<1?6*t*(1-t)/flagRamp:0;
      const theta=flagWave*(x-flagStart)-a,sn=Math.sin(theta),cs=Math.cos(theta);
      const dy=.19*w*sn,dz=.14*w*cs;
      const dyp=.19*(dw*sn+w*flagWave*cs),dzp=.14*(dw*cs-w*flagWave*sn);
      m.p[i]=x;m.p[i+1]=rest.p[i+1]+dy;m.p[i+2]=rest.p[i+2]+dz;
      const ny=rest.n[i+1],nz=rest.n[i+2],nx=rest.n[i]-dyp*ny-dzp*nz,L=Math.hypot(nx,ny,nz)||1;
      m.n[i]=nx/L;m.n[i+1]=ny/L;m.n[i+2]=nz/L;
    }
  }
  flagRevision++;dirty=true;
}
function flagUI(){
  const available=!poster&&!!engine&&!engine.startsWith('3D недоступно');
  $('flagPlay').disabled=!available;
  $('flagReset').disabled=!available||flagPhase===null&&!flagRunning;
  $('flagPlay').setAttribute('aria-pressed',String(flagRunning));
  $('flagPlay').textContent=flagRunning?'Пауза жгутиков':flagPhase===null?'Оживить жгутики':'Продолжить движение';
  $('flagNote').textContent=(flagRunning?'Движение включено. ':flagPhase===null?'Жгутики неподвижны. ':'Движение на паузе. ')+'Условная волна четырёх оболочек с неподвижными основаниями. Скорость и амплитуда художественные; это не точное вращение внутреннего филамента. Исходный GLB статичен.';
}
function stopFlags(restore=false){flagRunning=false;flagLastDraw=0;if(restore)setFlagPhase(null);flagUI()}
function toggleFlags(){
  if(flagRunning){stopFlags();return}
  if(poster||!engine||engine.startsWith('3D недоступно'))return;
  if(flagPhase===null){flagClock=0;setFlagPhase(0)}else flagClock=flagPhase*flagPeriod/(2*Math.PI);
  flagRunning=true;flagLastDraw=0;flagUI();
}
document.addEventListener('visibilitychange',()=>{if(document.hidden)stopFlags()});
window.addEventListener('pagehide',()=>stopFlags());
flagReduced.addEventListener?.('change',e=>{if(e.matches)stopFlags()});
""".strip().replace('\n',' ')
replace('meshes=visualMeshes(originalMeshes);','meshes=visualMeshes(originalMeshes);'+motion)
replace('const gpu=meshes.map(m=>{','const gpu=meshes.map((m,i)=>{const dynamic=i>=1&&i<=4,buffers={};')
replace('gl.bufferData(gl.ARRAY_BUFFER,a,gl.STATIC_DRAW);let loc=','gl.bufferData(gl.ARRAY_BUFFER,a,dynamic&&(name==="p"||name==="n")?gl.DYNAMIC_DRAW:gl.STATIC_DRAW);buffers[name]=b;let loc=')
replace('return {vao,count:m.f.length,type:m.f instanceof Uint32Array?gl.UNSIGNED_INT:gl.UNSIGNED_SHORT}','return {vao,count:m.f.length,type:m.f instanceof Uint32Array?gl.UNSIGNED_INT:gl.UNSIGNED_SHORT,dynamic,buffers,m,revision:-1}')
replace('gl.bindVertexArray(g.vao);gl.drawElements(gl.TRIANGLES,g.count,g.type,0)','gl.bindVertexArray(g.vao);if(g.dynamic&&g.revision!==flagRevision){for(const key of ["p","n"]){gl.bindBuffer(gl.ARRAY_BUFFER,g.buffers[key]);gl.bufferSubData(gl.ARRAY_BUFFER,0,g.m[key])}g.revision=flagRevision}gl.drawElements(gl.TRIANGLES,g.count,g.type,0)')
replace('e.preventDefault();spin=false;fallback();dirty=true','e.preventDefault();spin=false;stopFlags();fallback();dirty=true')
replace('function reset(){yaw=pitch=0;zoom=1;center.splice(0,3,1.4,0,-.42);dirty=true}','function reset(){stopFlags(true);yaw=pitch=0;zoom=1;center.splice(0,3,1.4,0,-.42);dirty=true}')
replace("$(id).disabled=poster;dirty=true}","$(id).disabled=poster;flagUI();dirty=true}")
replace('Прямое движение жгутиков пока не добавлено.','Движение жгутиков — условная обратимая волна, не биофизическая симуляция.')
replace("$('poster').onclick=()=>{poster=!poster;update()};","$('poster').onclick=()=>{stopFlags(true);poster=!poster;update()};$('flagPlay').onclick=toggleFlags;$('flagReset').onclick=()=>stopFlags(true);")
replace('function frame(t){requestAnimationFrame(frame);let dt=Math.min(100,t-last);last=t;if(poster||!size())return;if(spin&&!dragging){yaw+=dt*.00045;dirty=true}if(dirty){dirty=false;draw()}}','function frame(t){requestAnimationFrame(frame);let dt=Math.min(100,t-last);last=t;if(poster||!size()||document.hidden)return;if(spin&&!dragging){yaw+=dt*.00045;dirty=true}if(flagRunning){flagClock=(flagClock+dt)%flagPeriod;const interval=engine==="WebGL 2"?33:100;if(t-flagLastDraw>=interval){flagLastDraw=t;setFlagPhase(flagClock*2*Math.PI/flagPeriod)}}if(dirty){dirty=false;draw()}}')
out=s.encode('utf-8')
assert out.splitlines(keepends=True)[3]==protected and len(out.splitlines())==20
p.write_bytes(out)
print('RC2_STAGE3_BLOB='+blob(out))
