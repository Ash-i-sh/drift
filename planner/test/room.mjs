/** Room for a test browser. Each Chrome needs up to 2 GB, and several people and programs test on this computer at once, so only a few run at the same time.
    room({most, patience, need}) -> {mine({chrome, profile}), leave()}. One small file for each place says who sits there. When that run is dead, its place is free and the browser it left is closed. */
import fs from 'node:fs';import os from 'node:os';import path from 'node:path';import {execFileSync} from 'node:child_process';
const nap=ms=>new Promise(r=>setTimeout(r,ms));
const alive=id=>{try{process.kill(id,0);return true}catch(e){return e.code==='EPERM'}};
const words=id=>{try{return process.platform==='win32'?execFileSync('powershell.exe',['-NoProfile','-Command',`(Get-CimInstance Win32_Process -Filter 'ProcessId=${+id}').CommandLine`],{encoding:'utf8',windowsHide:true,timeout:20000}):execFileSync('ps',['-o','command=','-p',String(+id)],{encoding:'utf8'})}catch{return''}};
/** Closes what a dead run left, and says whether it is really gone. Only when the number still belongs to the browser with that profile: numbers are given out again.
    A computer that is too busy to tell whose it is gets asked again later; until then the place stays taken. */
function clear({chrome,profile},look){
  if(!chrome||!profile||!alive(chrome))return true;const w=look(chrome);if(!w)return!alive(chrome);if(!w.includes(profile))return true;
  try{process.platform==='win32'?execFileSync('taskkill.exe',['/PID',String(+chrome),'/T','/F'],{stdio:'ignore',windowsHide:true,timeout:20000}):process.kill(chrome,'SIGKILL')}catch{}
  for(let n=0;n<50&&alive(chrome);n++)Atomics.wait(new Int32Array(new SharedArrayBuffer(4)),0,0,100);return!alive(chrome);
}
export async function room({most=3,patience=300000,pause=500,dir=path.join(os.tmpdir(),'drift-test-room'),look=words,free=os.freemem,need=4e9}={}){
  fs.mkdirSync(dir,{recursive:true});const end=Date.now()+patience;
  for(;;){
    const enough=free()>=need;   // Below 4 GB nobody gets one more: the computer belongs to the person who works on it.
    for(let n=0;enough&&n<most;n++){
      const file=path.join(dir,String(n));
      try{fs.writeFileSync(file,JSON.stringify({pid:process.pid}),{flag:'wx'})}catch{
        let who;try{who=JSON.parse(fs.readFileSync(file,'utf8'))}catch{try{if(Date.now()-fs.statSync(file).mtimeMs<10000)continue}catch{continue}who={}}   // Somebody is just writing it.
        if(who.pid&&alive(who.pid))continue;
        const old=`${file}.${process.pid}.${n}`;try{fs.renameSync(file,old)}catch{continue}   // Only one of several gets it.
        let now={};try{now=JSON.parse(fs.readFileSync(old,'utf8'))}catch{}
        if(now.pid&&alive(now.pid)){try{fs.renameSync(old,file)}catch{}continue}
        if(!clear(now,look)){try{fs.renameSync(old,file)}catch{}continue}
        fs.rmSync(old,{force:true});n--;continue;
      }
      const leave=()=>{process.off('exit',leave);try{if(JSON.parse(fs.readFileSync(file,'utf8')).pid===process.pid)fs.unlinkSync(file)}catch{}};process.on('exit',leave);
      return{mine:more=>fs.writeFileSync(file,JSON.stringify({pid:process.pid,...more})),leave};
    }
    if(Date.now()>end)throw Error(free()<need?`Only ${(free()/1e9).toFixed(1)} GB of memory are free, so no test browser was opened`:`${most} other test browsers were busy for ${Math.round(patience/1000)} s`);await nap(pause);
  }
}
