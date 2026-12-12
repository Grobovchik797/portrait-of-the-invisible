// Extract actual animated positions at 12 phases from the renderer, no DOM or GL needed.
const fs=require('fs'),vm=require('vm');const [file,output]=process.argv.slice(2);
const lines=fs.readFileSync(file,'utf8').split('\n');
const context={atob,TextDecoder,console,document:{getElementById:()=>({}),addEventListener:()=>{}},window:{addEventListener:()=>{}},matchMedia:()=>({addEventListener:()=>{}})};
vm.createContext(context);vm.runInContext(lines.slice(3,8).join('\n'),context);
vm.runInContext('globalThis.result=Array.from({length:13},(_,i)=>{setFlagPhase(i===0?null:(i-1)*Math.PI/6);return meshes.slice(1,5).map(m=>({p:Array.from(m.p),f:i===0?Array.from(m.f):null}));});',context);
fs.writeFileSync(output,JSON.stringify(context.result));
