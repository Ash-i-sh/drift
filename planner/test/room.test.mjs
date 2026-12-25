// Only a few test browsers at once on this computer, and what a run that was stopped by force left behind is cleared away.
import test from 'node:test';import assert from 'node:assert/strict';import fs from 'node:fs';import os from 'node:os';import path from 'node:path';import {spawn} from 'node:child_process';
import {room} from './room.mjs';
const nap=ms=>new Promise(r=>setTimeout(r,ms)),fresh=()=>fs.mkdtempSync(path.join(os.tmpdir(),'drift-room-')),alive=id=>{try{process.kill(id,0);return true}catch{return false}};
const sleeper=(...words)=>spawn(process.execPath,['-e','setTimeout(()=>{},60000)',...words],{stdio:'ignore'}),ended=p=>p.exitCode!==null||p.signalCode?Promise.resolve():new Promise(r=>p.once('exit',r));
test('the third waits until one of two is ready',async t=>{
  const dir=fresh();t.after(()=>fs.rmSync(dir,{recursive:true,force:true}));const a=await room({dir,most:2}),b=await room({dir,most:2});let in3=false;
  const third=room({dir,most:2,pause:20}).then(r=>{in3=true;return r});await nap(150);assert.equal(in3,false);a.leave();const c=await third;assert.equal(in3,true);b.leave();c.leave();assert.deepEqual(fs.readdirSync(dir),[]);
});
test('it says so when no place becomes free',async t=>{
  const dir=fresh();t.after(()=>fs.rmSync(dir,{recursive:true,force:true}));const a=await room({dir,most:1});await assert.rejects(room({dir,most:1,pause:20,patience:120}),/other test browsers/);a.leave();
});
test('the place of a run that is dead is free again, and its browser is closed',async t=>{
  const dir=fresh(),profile=path.join(dir,'..','planner-shoot-left'+process.pid),left=sleeper(profile),dead=sleeper();t.after(()=>{left.kill();fs.rmSync(dir,{recursive:true,force:true})});
  const gone=dead.pid;dead.kill();await ended(dead);fs.writeFileSync(path.join(dir,'0'),JSON.stringify({pid:gone,chrome:left.pid,profile}));
  const a=await room({dir,most:1,pause:20});await Promise.race([ended(left),nap(3000)]);assert.equal(alive(left.pid),false);a.leave();
});
test('a number that now belongs to another program is left alone',async t=>{
  const dir=fresh(),other=sleeper('something else'),dead=sleeper();t.after(()=>{other.kill();fs.rmSync(dir,{recursive:true,force:true})});
  const gone=dead.pid;dead.kill();await ended(dead);fs.writeFileSync(path.join(dir,'0'),JSON.stringify({pid:gone,chrome:other.pid,profile:path.join(dir,'planner-shoot-x')}));
  const a=await room({dir,most:1,pause:20});await nap(200);assert.equal(alive(other.pid),true);a.leave();
});
test('the place of a run that still works is respected',async t=>{
  const dir=fresh(),busy=sleeper();t.after(()=>{busy.kill();fs.rmSync(dir,{recursive:true,force:true})});fs.writeFileSync(path.join(dir,'0'),JSON.stringify({pid:busy.pid}));
  await assert.rejects(room({dir,most:1,pause:20,patience:150}),/other test browsers/);assert.equal(alive(busy.pid),true);
});
test('when nobody can tell whose browser it is, the place is not given away',async t=>{
  const dir=fresh(),profile=path.join(dir,'..','planner-shoot-slow'+process.pid),left=sleeper(profile),dead=sleeper();t.after(()=>{left.kill();fs.rmSync(dir,{recursive:true,force:true})});
  const gone=dead.pid;dead.kill();await ended(dead);fs.writeFileSync(path.join(dir,'0'),JSON.stringify({pid:gone,chrome:left.pid,profile}));let slow=true;const look=()=>slow?'':profile;
  await assert.rejects(room({dir,most:1,pause:20,patience:200,look}),/other test browsers/);assert.equal(alive(left.pid),true);assert.equal(JSON.parse(fs.readFileSync(path.join(dir,'0'),'utf8')).chrome,left.pid);
  slow=false;const a=await room({dir,most:1,pause:20,look});assert.equal(alive(left.pid),false);a.leave();
});
test('no new browser while the computer is short of memory',async t=>{
  const dir=fresh();t.after(()=>fs.rmSync(dir,{recursive:true,force:true}));let left=1e9,in1=false;const free=()=>left;
  await assert.rejects(room({dir,pause:20,patience:120,free}),/GB of memory are free/);const p=room({dir,pause:20,free}).then(a=>{in1=true;return a});await nap(120);assert.equal(in1,false);left=16e9;(await p).leave();
});
