// Wishes: shown at once, taken back when Drift says no, never flickering in between. Then the same against the whole stand-in.
import test from 'node:test';import assert from 'node:assert/strict';
import {createLink} from '../web/link.js';import {createState,couldWait,fitsAt,skyNow} from '../web/state.js';
import {createFake} from './fake.js';import {fixture} from './fixture.js';
const pipe=()=>{const sent=[];let tell;return{sent,post:m=>sent.push(m),listen:fn=>{tell=fn;return()=>{}},say:m=>tell(m)}};
const sleep=ms=>new Promise(r=>setTimeout(r,ms));
const rows=done=>[{id:'a',text:'One',done},{id:'b',text:'Two',done:false}];
const start=()=>{const p=pipe(),l=createLink(p),s=createState(l,{grace:40}),log=[];p.say({t:'all',v:1,rev:1,topics:{tasks:rows(false),water:{now:3,goal:8}}});s.on((t,names)=>log.push([names.join(),t.tasks[0].done,t.water.now]));log.length=0;return{p,l,s,log}};
const tick=(s,on=true)=>s.wish('task.tick',{id:'a',on},t=>{t.tasks.find(a=>a.id==='a').done=on});

test('a wish shows at once, and nothing flickers until the topic arrives',async()=>{
  const {p,l,s,log}=start(),w=tick(s);assert.equal(s.get().tasks[0].done,true);assert.deepEqual(log,[['tasks',true,3]]);assert.equal(l.get('tasks')[0].done,false,'the real data stays untouched');
  p.say({t:'reply',n:1,ok:true,data:{undo:'u1'}});assert.deepEqual(await w,{undo:'u1'});assert.equal(s.get().tasks[0].done,true);
  p.say({t:'topic',rev:2,name:'tasks',data:rows(true)});assert.equal(s.get().tasks[0].done,true);assert.equal(log.length,1,'the same content is not told twice');l.close();
});
test('a refusal takes it back and says why',async()=>{
  const {p,l,s,log}=start(),said=[];s.onRefused(e=>said.push(e.say));const w=tick(s);p.say({t:'reply',n:1,ok:false,error:'gone',say:'That one is no longer there.'});
  await assert.rejects(w,e=>e.error==='gone');assert.equal(s.get().tasks[0].done,false);assert.deepEqual(said,['That one is no longer there.']);assert.deepEqual(log.map(a=>a[1]),[true,false]);l.close();
});
test('two wishes: one refused, the other stays',async()=>{
  const {p,l,s}=start(),a=tick(s),b=s.wish('water',{by:1},t=>{t.water.now++});assert.equal(s.get().water.now,4);
  p.say({t:'reply',n:1,ok:false,error:'bad',say:''});await assert.rejects(a);assert.equal(s.get().water.now,4);assert.equal(s.get().tasks[0].done,false);
  p.say({t:'reply',n:2,ok:true,data:{now:4}});await b;p.say({t:'topic',rev:2,name:'water',data:{now:4,goal:8}});assert.equal(s.get().water.now,4,'not counted twice');l.close();
});
test('news from the notch in between does not lose the wish',async()=>{
  const {p,l,s}=start(),w=tick(s);p.say({t:'topic',rev:2,name:'tasks',data:[{id:'c',text:'New in the notch',done:false},...rows(false)]});
  assert.equal(s.get().tasks.length,3);assert.equal(s.get().tasks.find(a=>a.id==='a').done,true);p.say({t:'reply',n:1,ok:true,data:{}});await w;l.close();
});
test('when Drift changed nothing, the wish ends by itself',async()=>{
  const {p,l,s}=start(),w=tick(s);p.say({t:'reply',n:1,ok:true,data:{}});await w;await sleep(80);assert.equal(s.get().tasks[0].done,false,'back to what Drift says');l.close();
});
test('done but not saved is done',async()=>{
  const {p,l,s}=start(),w=tick(s);p.say({t:'reply',n:1,ok:false,error:'unsaved',say:'Not saved. The disk may be full.',data:{undo:'u4'}});assert.deepEqual(await w,{undo:'u4'});assert.equal(s.get().tasks[0].done,true);l.close();
});
test('a patch that no longer fits is skipped, not thrown',async()=>{
  const {p,l,s}=start(),w=tick(s);p.say({t:'topic',rev:2,name:'tasks',data:[{id:'b',text:'Two',done:false}]});assert.equal(s.get().tasks.length,1);p.say({t:'reply',n:1,ok:false,error:'gone',say:''});await assert.rejects(w);l.close();
});

// Against the stand-in for the whole of Drift.
const whole=(kind='normal',more)=>{const f=createFake(fixture(kind),more),l=createLink(f),s=createState(l,{grace:60});return{f,d:f.drift,l,s}};
/** Until the page shows exactly what Drift has. This computer may be busy, so no fixed pause. */
const even=async(d,s)=>{for(let n=0;n<400;n++){await sleep(8);const a=d.topics(),b=s.get();if(Object.keys(a).every(k=>JSON.stringify(a[k])===JSON.stringify(b[k])))return}throw Error('the page never caught up: '+Object.keys(d.topics()).filter(k=>JSON.stringify(d.topics()[k])!==JSON.stringify(s.get()[k])))};
const live=async l=>{for(let n=0;n<500&&!l.live();n++)await sleep(4)};
test('stand-in: every topic of the design is there',async()=>{
  for(const kind of ['normal','full','empty']){const {f,l,s}=whole(kind);await live(l);
    assert.deepEqual(Object.keys(s.get()).sort(),['books','day','days','goals','home','journal','life','lines','look','meetings','money','saved','sky','song','tasks','timer','water','week','year']);
    const t=s.get(),d=t.day;assert.equal(d.date,'2026-12-23');assert.equal(d.now,460);assert.equal(d.from,420);assert.equal(d.to,1380);assert.equal(d.greeting,'Good morning');
    const noon=new Date(2026,11,23,12)/1e3,today=t.meetings.filter(a=>Math.abs(a.start-noon)<43200);assert.equal(today.length,{normal:3,full:8,empty:0}[kind]);assert.equal(t.meetings.length>today.length,kind!=='empty','those of the days to come are told too');assert.equal(t.tasks.filter(a=>!a.done).length,{normal:4,full:10,empty:0}[kind]);
    assert.equal(d.say,{normal:'Five things have a time today. The first is Team call at 09:30.',full:'Twelve things have a time today. The first is Stand-up at 09:00.',empty:'Nothing has a time today.'}[kind]);assert.equal(t.year.lights.length,365);assert.equal(t.year.today,356);assert.equal(t.year.left,8);assert.ok(Math.abs(t.sky.sun.height-6)<.3,'sun '+t.sky.sun.height);l.close();f.drift.stop()}
});
test('stand-in: 100 quick ticks on both sides end the same',async()=>{
  const {d,l,s}=whole('full');await live(l);const ids=s.get().tasks.map(a=>a.id),jobs=[];
  for(let n=0;n<100;n++){const id=ids[n%ids.length],on=n%3>0;if(n%2)d.tick(id,on);else jobs.push(s.wish('task.tick',{id,on},t=>{t.tasks.find(a=>a.id===id).done=on}).catch(()=>{}))}
  await Promise.all(jobs);await even(d,s);const real=Object.fromEntries(d.topics().tasks.map(a=>[a.id,a.done]));assert.deepEqual(Object.fromEntries(s.get().tasks.map(a=>[a.id,a.done])),real);l.close();d.stop();
});
test('stand-in: write, plan, move on, wait, remove, and undo each',async()=>{
  const {d,l,s}=whole('empty');await live(l);const r=await l.call('read',{text:'Send the invoice at 18:30, 45 min'});assert.equal(r.title,'Send the invoice');assert.equal(r.at,1110);assert.equal(r.mins,45);assert.equal(r.say,'Today at 18:30, 45 min');
  const a=await l.call('task.add',{text:'Fix the bike',mins:60});await even(d,s);assert.equal(s.get().day.list.length,1);assert.equal(s.get().day.marks.length,0);
  await l.call('task.place',{id:a.id,date:'2026-12-23',at:600});await even(d,s);assert.equal(s.get().day.marks[0].at,600);
  d.at(630);await even(d,s);assert.equal(s.get().day.marks[0].at,600,'under way, so it stays');d.at(661);await even(d,s);const m=s.get().day.marks[0];assert.equal(m.at,665);assert.equal(m.movedFrom,600);assert.equal(m.late,false);assert.match(s.get().day.say,/^Fix the bike has moved on from 10:00\./);
  const w=await l.call('task.wait',{ids:[a.id],until:'2026-12-24'});await even(d,s);assert.equal(s.get().day.list.length,0);await l.call('undo',{token:w.undo});await even(d,s);assert.equal(s.get().day.list.length,1);
  const x=await l.call('task.remove',{id:a.id});await assert.rejects(l.call('task.tick',{id:a.id,on:true}),e=>e.error==='gone');await l.call('undo',{token:x.undo});await l.call('task.tick',{id:a.id,on:true});await even(d,s);
  assert.equal(s.get().day.done,1);assert.equal(s.get().day.marks[0].kind,'done');assert.equal(s.get().day.marks[0].at,661);l.close();d.stop();
});
test('stand-in: the same message twice adds once, and nonsense is refused',async()=>{
  const {f,d,l,s}=whole('empty');await live(l);const got=[];f.listen(m=>got.push(m));for(let n=0;n<2;n++)f.post({t:'do',n:900,do:'task.add',text:'Once'});await even(d,s);assert.equal(d.topics().tasks.length,1);assert.equal(got.filter(m=>m.n===900).length,2);
  for(const [what,args,error] of [['fly',{},'unknown'],['task.mins',{id:d.topics().tasks[0].id,mins:4},'bad'],['task.add',{text:'  '},'bad'],['task.place',{id:'x',date:'2026-12-23',at:600},'gone'],['task.wait',{ids:[],until:'2026-12-23'},'bad'],['undo',{token:'u999'},'gone']])await assert.rejects(l.call(what,args),e=>e.error===error,what);l.close();d.stop();
});
test('stand-in: midnight, a full disk and silence',async()=>{
  const {d,l,s}=whole('normal',{wait:60});await live(l);const id=s.get().tasks.find(a=>!a.done).id;await l.call('task.tick',{id,on:true});d.midnight();await even(d,s);const t=s.get();assert.equal(t.day.date,'2026-12-24');assert.equal(t.day.done,0);assert.equal(t.year.today,357);assert.ok(t.year.lights[356]>0);
  d.unsaved(true);const data=await s.wish('water',{by:1},x=>{x.water.now++});assert.ok(data);await even(d,s);assert.equal(s.get().saved.ok,false);d.unsaved(false);await even(d,s);assert.equal(s.get().saved.ok,true);
  l.close();d.stop();const q=createFake(fixture('normal')),k=createLink({...q,wait:50});await live(k);q.drift.silent(true);await assert.rejects(k.call('water',{by:1}),e=>e.error==='late');k.close();q.drift.stop();
});
test('what could wait: never a meeting, never something due today, the longest first',async()=>{
  const {d,l,s}=whole('full');await live(l);const rows=couldWait(s.get()),today=s.get().tasks.filter(a=>a.date==='2026-12-23').map(a=>a.id);assert.ok(rows.length>2);assert.ok(rows.every(a=>!today.includes(a.id)&&a.on));assert.deepEqual(rows.map(a=>a.mins),rows.map(a=>a.mins).sort((a,b)=>b-a));l.close();d.stop();
});
test('the sky for the meadow: the forecast of this moment, and nothing invented without one',async()=>{
  const {d,l,s}=whole('normal');await live(l);const now=d.now(),v=skyNow(s.get().sky,now);assert.ok(v.cloud>=0&&v.cloud<=1);assert.ok(v.wind.speed>0);assert.equal(v.sun.height,s.get().sky.sun.height);
  const none=skyNow({known:false,sun:{height:20,compass:180},hours:[]},now);assert.equal(none.rain,0);assert.equal(none.snow,0);assert.ok(none.cloud>.2&&none.cloud<.5);
  const wet=skyNow({known:true,sun:{height:20,compass:180},hours:[{t:now-1800,cloud:.4,rain:0,snow:0,wind:2,from:350,temp:9,wet:.8},{t:now+1800,cloud:.8,rain:2,snow:0,wind:6,from:10,temp:9,wet:.9}]},now);assert.ok(Math.abs(wet.cloud-.6)<1e-6);assert.ok(wet.rain>0&&wet.rain<1);assert.equal(wet.wind.from,0);l.close();d.stop();
});
test('does it fit: minutes to the next thing, and a thing is never in its own way',()=>{
  const day={marks:[{kind:'meeting',at:570,mins:15},{kind:'todo',id:'a',at:600,mins:45},{kind:'done',at:700,mins:30},{kind:'meeting',at:870,mins:60}]};
  assert.deepEqual(fitsAt(day,645,45),{ok:true,free:225});assert.deepEqual(fitsAt(day,585,45),{ok:false,free:15});assert.deepEqual(fitsAt(day,585,45,'a'),{ok:true,free:285});assert.deepEqual(fitsAt(day,575,5),{ok:false,free:0});assert.deepEqual(fitsAt(day,1400,60),{ok:false,free:40});
});
