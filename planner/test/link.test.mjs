// The link between page and Drift. A tiny pipe stands in for the window, so every message can be looked at.
import test from 'node:test';import assert from 'node:assert/strict';
import {createLink} from '../web/link.js';
const pipe=()=>{const sent=[];let tell;return{sent,post:m=>sent.push(m),listen:fn=>{tell=fn;return()=>{tell=null}},say:m=>tell?.(m)}};
const all=(rev,topics={tasks:[{id:'a',done:false}],water:{now:3,goal:8}})=>({t:'all',v:1,rev,topics});
const sleep=ms=>new Promise(r=>setTimeout(r,ms));

test('it says hello first, and is live only after everything has arrived',()=>{
  const p=pipe(),l=createLink(p),seen=[];l.onLive(v=>seen.push(v));
  assert.deepEqual(p.sent[0],{t:'hello',v:1});assert.equal(l.live(),false);
  p.say(all(4));assert.equal(l.live(),true);assert.deepEqual(seen,[true]);assert.equal(l.get('water').now,3);l.close();
});
test('a topic reaches the one who asked for it, also when it was there before',()=>{
  const p=pipe(),l=createLink(p),a=[],b=[];p.say(all(4));
  const off=l.on('water',v=>a.push(v.now));l.on('*',(v,name)=>b.push(name));
  assert.deepEqual(a,[3]);p.say({t:'topic',rev:5,name:'water',data:{now:4,goal:8}});assert.deepEqual(a,[3,4]);assert.deepEqual(b,['tasks','water','water']);
  off();p.say({t:'topic',rev:6,name:'water',data:{now:5,goal:8}});assert.deepEqual(a,[3,4]);assert.equal(l.get('water').now,5);l.close();
});
test('a lower rev is ignored',()=>{
  const p=pipe(),l=createLink(p);p.say(all(9));p.say({t:'topic',rev:8,name:'water',data:{now:1,goal:8}});assert.equal(l.get('water').now,3);
  p.say(all(2,{water:{now:0,goal:8}}));assert.equal(l.get('water').now,3);l.close();
});
test('an answer finds its question, whatever the order',async()=>{
  const p=pipe(),l=createLink(p);p.say(all(1));const a=l.call('task.tick',{id:'a',on:true}),b=l.call('water',{by:1}),[x,y]=p.sent.slice(-2);
  assert.deepEqual(x,{t:'do',n:1,do:'task.tick',id:'a',on:true});assert.equal(y.n,2);
  p.say({t:'reply',n:2,ok:true,data:{now:4}});p.say({t:'reply',n:1,ok:true,data:{undo:'u1'}});
  assert.deepEqual(await a,{undo:'u1'});assert.deepEqual(await b,{now:4});l.close();
});
test('a refusal carries the reason and the sentence',async()=>{
  const p=pipe(),l=createLink(p);p.say(all(1));const a=l.call('task.tick',{id:'zz',on:true});p.say({t:'reply',n:1,ok:false,error:'gone',say:'That one is no longer there.'});
  await assert.rejects(a,e=>e.error==='gone'&&e.say==='That one is no longer there.');l.close();
});
test('no answer in time is late, and Drift counts as away until it speaks again',async()=>{
  const p=pipe(),l=createLink({...p,wait:40});p.say(all(1));const live=[];l.onLive(v=>live.push(v));
  await assert.rejects(l.call('water',{by:1}),e=>e.error==='late');assert.equal(l.live(),false);
  p.say({t:'reply',n:1,ok:true,data:{now:4}});assert.equal(l.live(),true);assert.deepEqual(live,[true,false,true]);l.close();
});
test('a late answer still counts, and the same question asked again meanwhile is the same question',async()=>{
  const p=pipe(),l=createLink({...p,wait:40}),undos=[];p.say(all(1));l.onDone((what,args,data)=>undos.push(data.undo));const spend=v=>l.call('spend.add',{amount:v}),n=()=>p.sent.at(-1).n;
  const late=await spend(240).catch(e=>e);assert.equal(late.error,'late');const again=spend(240);assert.equal(n(),1,'Drift does the same number only once');const other=spend(60);assert.equal(n(),2);
  p.say({t:'reply',n:1,ok:true,data:{undo:'u1'}});assert.deepEqual(await again,{undo:'u1'});p.say({t:'reply',n:1,ok:true,data:{undo:'u1'}});p.say({t:'reply',n:2,ok:true,data:{undo:'u2'}});await other;const next=spend(240);assert.equal(n(),3,'after the answer it is a new question');
  const e=await next.catch(e=>e);p.say({t:'reply',n:3,ok:true,data:{undo:'u3'}});assert.deepEqual(await e.later,{undo:'u3'});assert.deepEqual(undos,['u1','u2','u3']);
  const no=await spend(1).catch(e=>e);p.say({t:'reply',n:4,ok:false,error:'full',say:'No room.'});await assert.rejects(no.later,e=>e.say==='No room.');l.close();
});
test('there and back again while Drift is slow ends where one wanted it, and what is added is still added once',async()=>{
  const p=pipe(),l=createLink({...p,wait:40}),late=(...a)=>l.call(...a).catch(e=>e),n=()=>p.sent.at(-1).n;p.say(all(1));const mood=value=>late('track.set',{id:'mood',value});await mood(5);const two=mood(1),again=mood(5);assert.equal(n(),3,'Drift has to hear it after the other one');await Promise.all([two,again]);
  mood(5);assert.equal(n(),3,'the last question is still the same question');const add=()=>late('list.add',{id:'l1',text:'Milk'});await add();late('list.add',{id:'l1',text:'Tea'});add();assert.equal(n(),4,'one milk is enough');
  const pay=()=>late('home.done',{id:'h21'});await pay();await late('home.done',{id:'h22'});pay();assert.equal(n(),6,'a bill is paid once');const go=()=>late('week.move',{id:'a',date:'2026-12-28'});await go();late('list.add',{id:'l1',text:'Rice'});go();assert.equal(n(),8,'something else is no other day');l.close();
});
test('what must not stop half way waits for Drift and goes on where it was',async()=>{
  const p=pipe(),l=createLink({...p,wait:30});p.say(all(1));let told=0;const both=l.patiently(async()=>[await l.call('task.edit',{id:'a'}),await l.call('task.mins',{id:'a'})],()=>told++);await sleep(100);assert.ok(told>1);assert.equal(l.live(),false);
  assert.deepEqual([...new Set(p.sent.filter(m=>m.t==='do').map(m=>m.n+m.do))],['1task.edit']);p.say({t:'reply',n:1,ok:true,data:{undo:'u1'}});await sleep(5);assert.equal(p.sent.at(-1).do,'task.mins');p.say({t:'reply',n:2,ok:true,data:{undo:'u2'}});assert.deepEqual(await both,[{undo:'u1'},{undo:'u2'}]);
  await assert.rejects(l.call('water',{by:1}),e=>e.error==='late');l.close();
});
test('hello is said again while nobody answers, never afterwards',async()=>{
  const p=pipe(),l=createLink({...p,again:20});await sleep(70);const n=p.sent.length;assert.ok(n>=2,'said '+n);p.say(all(1));await sleep(70);assert.equal(p.sent.length,n);l.close();
});
test('fields cannot replace the envelope, and a line over 64 KB is not sent',async()=>{
  const p=pipe(),l=createLink(p);p.say(all(1));l.call('look.set',{t:'x',n:99,do:'evil',theme:'dark'}).catch(()=>{});assert.deepEqual(p.sent.at(-1),{t:'do',n:1,do:'look.set',theme:'dark'});
  const before=p.sent.length;await assert.rejects(l.call('read',{text:'x'.repeat(70000)}),e=>e.error==='bad');assert.equal(p.sent.length,before);l.close();
});
test('nonsense from outside does no harm, and words for the window travel as plain strings',()=>{
  const p=pipe(),l=createLink(p),w=[];l.onWindow(v=>w.push(v));for(const m of [null,3,'x',{},{t:'topic'},{t:'reply',n:77,ok:true},{t:'all',rev:1}])p.say(m);
  assert.equal(l.live(),false);p.say({window:'Maximized'});assert.deepEqual(w,['Maximized']);l.window('min');assert.equal(p.sent.at(-1),'min');l.close();
});
test('who listens to answers hears every undo',async()=>{
  const p=pipe(),l=createLink(p),h=[];p.say(all(1));l.onDone((what,args,data)=>h.push([what,args.id,data.undo]));const a=l.call('task.remove',{id:'a'});p.say({t:'reply',n:1,ok:true,data:{undo:'u3'}});await a;assert.deepEqual(h,[['task.remove','a','u3']]);l.close();
});
test('one bad listener does not silence the others',()=>{
  const p=pipe(),l=createLink({...p,report:()=>{}}),a=[];l.on('water',()=>{throw Error('x')});l.on('water',v=>a.push(v.now));p.say(all(1));assert.deepEqual(a,[3]);l.close();
});
