#!/usr/bin/env python3
"""RC2 stage 2: guarded, display-only material/relief and flagellar readability."""
from pathlib import Path
import hashlib, sys

p=Path(sys.argv[1])
raw=p.read_bytes()
def blob(b): return hashlib.sha1(f'blob {len(b)}\0'.encode()+b).hexdigest()
assert blob(raw)=='1bb785bd1527f3d5718031e71239e56e6f5f96d6','Expected tested RC1 gallery'
lines=raw.splitlines(keepends=True)
assert len(lines)==20
protected=lines[3]
assert hashlib.sha256(protected).hexdigest()=='cebce3295a4f103c4721552fca3fdcc5105b690ecef7c38f40b1396409e5de0d'
s=raw.decode('utf-8')
def replace(old,new):
    global s
    assert s.count(old)==1, f'Nonunique or absent anchor: {old[:80]}'
    s=s.replace(old,new,1)

replace('Рабочая сборка · 0.12','V0.14-RC2 · художественный прототип')
replace('Искусство выживания · научно-художественная реконструкция','Художественная реконструкция · исследуйте форму и поверхность')
replace('0.11 · Портрет</button>','Бактерия</button>')
replace('0.12 · Среда обитания</button>','Среда желудка</button>')
replace('Готовый рендер</button>','Исходный рендер</button>')
replace('id="v11" aria-pressed="false"','id="v11" aria-pressed="true"')
replace('id="v12" aria-pressed="true"','id="v12" aria-pressed="false"')
replace('<button id="reset">Сброс ракурса</button>','<button id="detail">Поверхность крупно</button><button id="reset">Общий вид</button>')
replace('>Скачать GLB</a>','>Исходный GLB</a>')
replace('background:radial-gradient(ellipse at 50% 43%,#214047,#101d28 50%,#080e15)','background:radial-gradient(ellipse at 46% 41%,#18383e 0%,#101e28 48%,#070d14 100%)')
replace('height:clamp(350px,58vh,680px)','height:clamp(350px,62vh,740px)')
replace('let canvas=$(\x27canvas\x27),ver=12','let canvas=$(\x27canvas\x27),ver=11')
# A fresh copy of the visual mesh is derived from existing mesh data.
# The topology of each tube is checked before magnifying its diameter.
visual = r"""
const originalMeshes=scene.meshes;
function visualMeshes(src){
  function noise(x,y,z){
    const ix=Math.floor(x),iy=Math.floor(y),iz=Math.floor(z);
    const smooth=t=>t*t*(3-2*t),fx=smooth(x-ix),fy=smooth(y-iy),fz=smooth(z-iz);
    const hash=(a,b,c)=>{let h=Math.imul(a,374761393)^Math.imul(b,668265263)^Math.imul(c,1597334677);h=Math.imul(h^(h>>>13),1274126177);return ((h^(h>>>16))>>>0)/4294967295;};
    const mix=(a,b,t)=>a+(b-a)*t;
    return mix(mix(mix(hash(ix,iy,iz),hash(ix+1,iy,iz),fx),mix(hash(ix,iy+1,iz),hash(ix+1,iy+1,iz),fx),fy),mix(mix(hash(ix,iy,iz+1),hash(ix+1,iy,iz+1),fx),mix(hash(ix,iy+1,iz+1),hash(ix+1,iy+1,iz+1),fx),fy),fz);
  }
  const clamp=(n,lo,hi)=>Math.max(lo,Math.min(hi,n));
  const result=src.map((m,i)=>{
    if(i>4)return m;
    const p=new Float32Array(m.p),n=new Float32Array(m.n),c=new Uint8Array(m.c);
    if(i===0){
      for(let k=0,j=0;k<p.length;k+=3,j+=4){
        const x=p[k],y=p[k+1],z=p[k+2];
        const a=noise(x*6,y*6,z*6),b=noise(x*17,y*17,z*17),d=noise(x*37,y*37,z*37);
        /* Keep the polar attachment region unchanged geometrically. */
        const taper=1-clamp((x-1.10)/.30,0,1);
        const relief=(.026*(a-.5)+.013*(b-.5)+.005*(d-.5))*taper;
        p[k]+=relief*n[k];p[k+1]+=relief*n[k+1];p[k+2]+=relief*n[k+2];
        const t=clamp(.24+.54*a+.25*b+.13*d,0,1);
        c[j]=Math.round(23+78*t);c[j+1]=Math.round(66+137*t);c[j+2]=Math.round(75+122*t);
      }
      /* Smooth normals from displaced triangles; preserve orientation. */
      n.fill(0);
      for(let j=0;j<m.f.length;j+=3){const a=m.f[j]*3,b=m.f[j+1]*3,d=m.f[j+2]*3,ux=p[b]-p[a],uy=p[b+1]-p[a+1],uz=p[b+2]-p[a+2],vx=p[d]-p[a],vy=p[d+1]-p[a+1],vz=p[d+2]-p[a+2],nx=uy*vz-uz*vy,ny=uz*vx-ux*vz,nz=ux*vy-uy*vx;for(const k of [a,b,d]){n[k]+=nx;n[k+1]+=ny;n[k+2]+=nz}}
      for(let k=0;k<n.length;k+=3){const l=Math.hypot(n[k],n[k+1],n[k+2]);if(l<1e-12){n.set(m.n.subarray(k,k+3),k);continue}const sign=n[k]*m.n[k]+n[k+1]*m.n[k+1]+n[k+2]*m.n[k+2]<0?-1:1;for(let a=0;a<3;a++)n[k+a]*=sign/l;}
    } else {
      if(p.length!==7442*3||m.f.length!==44640)throw Error('Unexpected flagellar mesh');
      const rings=310,steps=24,cs=[];
      for(let r=0;r<rings;r++){const v=[0,0,0];for(let q=0;q<steps;q++)for(let a=0;a<3;a++)v[a]+=p[(r*steps+q)*3+a]/steps;cs.push(v)}
      const near=(v,k)=>Math.hypot(v[0]-p[k*3],v[1]-p[k*3+1],v[2]-p[k*3+2]);
      if(near(cs[0],7440)>1e-5||near(cs[309],7441)>1e-5)throw Error('Unexpected cap ordering');
      for(let j=0;j<m.f.length;j+=3){const f=[m.f[j],m.f[j+1],m.f[j+2]];const q=f.filter(v=>v<7440).map(v=>Math.floor(v/24));if(Math.max(...q)-Math.min(...q)>1||f.includes(7440)&&q.some(v=>v!==0)||f.includes(7441)&&q.some(v=>v!==309))throw Error('Unexpected ring connectivity');}
      for(let r=0;r<rings;r++){const v=cs[r];const t=clamp((r-12)/32,0,1);const gain=1+.8*t*t*(3-2*t);for(let q=0;q<steps;q++){const k=(r*steps+q)*3,j=(r*steps+q)*4;for(let a=0;a<3;a++)p[k+a]=v[a]+gain*(p[k+a]-v[a]);const shade=.92+.08*Math.sin(r*.11+i);c[j]=Math.round(240*shade);c[j+1]=Math.round(202*shade);c[j+2]=Math.round(130*shade);}}
      /* Recompute normals for the wider display tube. */
      n.fill(0);
      for(let j=0;j<m.f.length;j+=3){const a=m.f[j]*3,b=m.f[j+1]*3,d=m.f[j+2]*3,ux=p[b]-p[a],uy=p[b+1]-p[a+1],uz=p[b+2]-p[a+2],vx=p[d]-p[a],vy=p[d+1]-p[a+1],vz=p[d+2]-p[a+2],nx=uy*vz-uz*vy,ny=uz*vx-ux*vz,nz=ux*vy-uy*vx;for(const k of [a,b,d]){n[k]+=nx;n[k+1]+=ny;n[k+2]+=nz}}
      for(let k=0;k<n.length;k+=3){const l=Math.hypot(n[k],n[k+1],n[k+2]);if(l<1e-12){n.set(m.n.subarray(k,k+3),k);continue}const sign=n[k]*m.n[k]+n[k+1]*m.n[k+1]+n[k+2]*m.n[k+2]<0?-1:1;for(let a=0;a<3;a++)n[k+a]*=sign/l;}
    }
    return {...m,p,n,c};
  });
  return result;
}
meshes=visualMeshes(originalMeshes);
""".strip().replace('\n',' ')
replace('center=[1.4,0,-.42];','center=[1.4,0,-.42];'+visual)
replace('function scale(w,h){return zoom*Math.min(w/8.35,h/5.0)}','function scale(w,h){return zoom*(ver===11?1.32:1)*Math.min(w/8.35,h/5.0)}')
replace('function reset(){yaw=pitch=0;zoom=1;dirty=true}','function reset(){yaw=pitch=0;zoom=1;center.splice(0,3,1.4,0,-.42);dirty=true}')
replace("'0.11 · Изолированный портрет':'0.12 · Среда обитания'","'Бактерия · крупный портрет':'Бактерия в среде желудка'")
replace("'Клетка и четыре полярных жгутика.'","'Четыре полярных жгутика. Художественный рельеф и увеличенная толщина жгутиков помогают рассмотреть форму; это не измеренные размеры.'")
replace("['reset','minus','plus','spin']","['reset','minus','plus','spin','detail']")
replace("motionLink.textContent='Схема вращения жгутика'","motionLink.textContent='Как работает жгутик?'")
replace('Художественная 3D-реконструкция. Цвета и фактура условны. GLB статичен; схема движения отдельная.','RC2: рельеф поверхности и толщина жгутиков условны; геометрия исходного GLB не изменена. Исходный GLB и исходный рендер не содержат художественной доработки. Прямое движение жгутиков пока не добавлено.')
replace("$('reset').onclick=reset;","$('reset').onclick=reset;$('detail').onclick=()=>{select(11);center.splice(0,3,0,0,0);zoom=2;dirty=true};")
out=s.encode('utf-8')
assert out.splitlines(keepends=True)[3]==protected
assert len(out.splitlines())==20
p.write_bytes(out)
print('RC2_BLOB='+blob(out))
