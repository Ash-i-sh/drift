// The stand-in at the end of a line, for build/planner_same_test.py, which asks it and Drift itself the same things and compares every word. One JSON message in a line, one answer for each.
//   {start:{date,now,...}} a new one with these things   {clock:[date,minute]} the time goes on   {past:{id,title,days,mins}} what was done on days before   {do,m} a command   {topics:1} everything it tells
import {createInterface} from 'node:readline';import {createFake} from './fake.js';import {fixture} from './fixture.js';
let drift=null,time=0;Date.now=()=>time;   // The same clock for both, also for the ten seconds of the limit and the minute of the journal.
const say=v=>process.stdout.write(JSON.stringify(v)+'\n'),day=()=>drift.model().date;
const ASK={
  start(a){drift?.stop();drift=createFake(fixture('empty',a)).drift;return 1},
  clock([date,min]){for(let n=0;day()<date&&n<800;n++)drift.midnight();drift.at(min);return day()},
  past({id,title,days,mins}){const M=drift.model();M.did[id]=[...new Set([...(M.did[id]||[]),...days])].sort();for(const iso of days){const d=M.log[iso]??={done:0,focus:0,rest:0,line:''};(d.list??=[]).push({id,title,at:540,mins});d.done=d.list.length}return 1},
  topics(){return drift.topics()},
};
for await(const text of createInterface({input:process.stdin})){
  const m=JSON.parse(text);if(m.time)time=m.time;
  try{const k=Object.keys(ASK).find(k=>k in m);say(k?ASK[k](m[k]):{ok:drift.act(m.do,m.m)})}catch(e){say(e.code?{no:e.code,say:e.say||''}:{no:'broken',say:String(e.stack).slice(0,600)})}
}
drift?.stop();
