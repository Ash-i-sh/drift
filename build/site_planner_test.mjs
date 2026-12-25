// The demo of the planner on the website, as a visitor meets it: plain files under a sub path, in a real browser, without Drift.
//   python build/site_planner.py && node --test build/site_planner_test.mjs
import test from 'node:test';import assert from 'node:assert/strict';import http from 'node:http';import fs from 'node:fs';import path from 'node:path';import {spawnSync} from 'node:child_process';import {fileURLToPath,pathToFileURL} from 'node:url';
import {openBrowser} from '../planner/test/shoot.mjs';
const HOME=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'..'),SITE=path.join(HOME,'website'),SUB='/some/where/',PAGES=['today','week','habits','health','goals','home','money','books','journal','calm','year','settings'];
const TYPES={html:'text/html; charset=utf-8',js:'text/javascript; charset=utf-8',css:'text/css; charset=utf-8',jpg:'image/jpeg',png:'image/png',webp:'image/webp',woff2:'font/woff2',mp4:'video/mp4'};

// ---- a plain web server, which can also be gone. film: whether it has the film of the planner.
let gone=false,film=true;const asked=[],lost=[];
const server=http.createServer((q,r)=>{
  if(gone){lost.push(q.url);return q.socket.destroy()}const p=decodeURIComponent(new URL(q.url,'http://a').pathname);asked.push(p);if(!film&&p.includes('/tour'))return r.writeHead(404).end();
  const at=path.join(SITE,p.startsWith(SUB)?p.slice(SUB.length):'..')+(p.endsWith('/')?'/index.html':'');if(!at.startsWith(SITE)||!fs.statSync(at,{throwIfNoEntry:false})?.isFile())return r.writeHead(404).end();
  r.writeHead(200,{'content-type':TYPES[path.extname(at).slice(1)]||'application/octet-stream'});fs.createReadStream(at).pipe(r);
});
await new Promise(r=>server.listen(0,'127.0.0.1',r));const origin=`http://127.0.0.1:${server.address().port}`,DEMO=origin+SUB+'planner/';
const browser=await openBrowser().catch(e=>{server.close();throw e});test.after(async()=>{await browser.close();server.closeAllConnections();server.close()});
/** A clock that stands at this moment when the page opens, and goes on from there. */
const clock=when=>`{const D=Date,off=new D(${JSON.stringify(when)}).getTime()-D.now();globalThis.shift=0;globalThis.Date=class extends D{constructor(...a){a.length?super(...a):super(D.now()+off+shift)}static now(){return D.now()+off+shift}}}`;
const READY='document.documentElement.dataset.ready==="yes"&&!document.documentElement.dataset.wait&&!!globalThis.planner';
async function open(hash='',{when='2026-12-24T10:20',w=1440,h=900,zone='',motion='reduce',from=browser}={}){const p=await from.page({w,h,motion,init:when?clock(when):'',timeout:60000});if(zone)await p.send('Emulation.setTimezoneOverride',{timezoneId:zone});await p.goto(DEMO+hash,null);await p.until(READY);return p}
const drift=(p,code)=>p.eval(`(t=>${code})(fake.drift.topics())`),till=(p,code)=>p.until(`(t=>${code})(fake.drift.topics())`,15000);
const clean=p=>{assert.deepEqual(p.errors,[]);assert.deepEqual(p.requests.filter(u=>!u.startsWith(origin+SUB)&&!/^(data|blob|about):/.test(u)),[],'asked elsewhere')};

test('the demo is up to date with the planner',()=>{
  const r=spawnSync(process.env.PYTHON||(process.platform==='win32'?path.join(HOME,'toolchain/py/python.exe'):'python3'),[path.join(HOME,'build/site_planner.py'),'--check'],{encoding:'utf8'});assert.equal(r.status,0,r.stdout+r.stderr+(r.error||''));
});
test('its words are plain, and nothing in it names another address',()=>{
  const files=fs.readdirSync(path.join(SITE,'planner'),{recursive:true}).map(String).filter(a=>/\.(js|css|html)$/.test(a)&&!a.includes('three'));assert.ok(files.length>80);
  for(const a of files){const t=fs.readFileSync(path.join(SITE,'planner',a),'utf8');for(const m of t.matchAll(/(?:https?:)?\/\/[a-z0-9-]+\.[a-z]{2,}[^\s'"`)]*/gi))assert.match(m[0],/^http:\/\/www\.w3\.org\//,a);if(!/^(app|drift)/.test(a))assert.doesNotMatch(t,/[\u2013\u2014]/,a)}
});
test('the example fits every day of the coming years, at any hour',async()=>{
  const {example}=await import(pathToFileURL(path.join(SITE,'planner/example.js'))),{createFake}=await import(pathToFileURL(path.join(SITE,'planner/drift/fake.js')));let n=0;
  for(const start of ['2026-12-20','2028-02-20','2031-12-20'])for(let d=0;d<370;d+=start<'2027'?1:9)for(const min of [[5,380,1439][d%3],560+(d*37)%800]){
    const now=new Date(start+'T00:00');now.setDate(now.getDate()+d);now.setMinutes(min);const m=example(now),f=createFake(m);f.drift.at(min);const t=f.drift.topics(),iso=t.day.date,at=`${iso} ${min}`,text=JSON.stringify(t);n++;
    assert.doesNotMatch(text,/NaN|undefined|Infinity/,at);assert.ok(t.day.marks.filter(a=>a.kind==='done').every(a=>a.at<=min),'done before its time, '+at);assert.ok(m.done.every(a=>a[2]<=min),at);
    const busy=m.meetings.slice().sort((a,b)=>a.at-b.at);busy.forEach((a,k)=>assert.ok(!k||busy[k-1].at+busy[k-1].mins<=a.at,'two meetings at once, '+at));
    assert.equal(t.week.days[0].date,iso,at);assert.ok(t.week.days.filter(a=>a.marks.length).length>=6,'an empty week, '+at);assert.ok(Object.keys(m.log).length>330,at);assert.ok(t.days.length>5,at);assert.equal(t.money.months.length,6,at);assert.ok(t.money.months.slice(0,5).every(a=>a.spent>30000&&a.spent<50000),'money, '+at);
    assert.ok(Object.keys(m.log).every(a=>a<=iso)&&Object.keys(m.track).every(a=>a<=iso)&&m.money.spends.every(a=>a.date<=iso),'something from tomorrow, '+at);assert.ok(t.home.bills===undefined||t.home.bills.length>2,at);
  }
  assert.ok(n>800);
});
test('all twelve pages open, and nothing goes wrong',async()=>{
  const p=await open('',{motion:''});for(const a of PAGES){await p.click(`#rail [data-page="${a}"]`);await p.until(`document.documentElement.dataset.page==="${a}"`);await p.wait(400);assert.ok(await p.eval(`document.getElementById("page-${a}").innerText.length>60`),a);assert.equal(await p.eval('location.hash'),a==='today'&&!await p.eval('location.hash')?'':'#'+a);assert.match(await p.eval('document.title'),/the planner of Drift$/)}
  assert.equal(await p.eval('planner.ctx.stage.broken()'),0);clean(p);await p.close();
});
test('every address opens its own page at once',async()=>{for(const a of PAGES.slice(1)){const p=await open('#'+a);assert.equal(await p.eval('document.documentElement.dataset.page'),a);assert.equal(await p.eval('location.hash'),'#'+a);clean(p);await p.close()}
  const p=await open('#nothing');assert.equal(await p.eval('document.documentElement.dataset.page'),'today');await p.eval('location.hash="#money"');await p.until('document.documentElement.dataset.page==="money"');clean(p);await p.close()});
test('a habit, a glass of water, a task, a line in the journal and a bill work, and a reload starts anew',async()=>{
  const p=await open(),out=await drift(p,'t.life.out[0]'),glasses=await drift(p,'t.water.now');
  await p.click('#page-today .tile[aria-pressed=false]');await till(p,`t.life.out[0]===${out+1}`);await p.click('#page-today .water .go');await till(p,`t.water.now===${glasses+1}`);
  await p.click('#rail .plus');await p.until('document.querySelector("dialog[open] input")');await p.type('Call Ruth tomorrow at 5 pm');await p.until('document.querySelector(".understood").textContent.length>3');await p.key('Enter');await till(p,'t.tasks.some(a=>/Call Ruth/i.test(a.text)&&a.date==="2026-12-25"&&a.at===1020)');
  await p.click('#rail [data-page=journal]');await p.until('document.querySelector("#page-journal [placeholder=\\"One line for this day\\"]")');await p.wait(500);await p.click('#page-journal [placeholder="One line for this day"]');await p.type('Tea with Ruth');await p.key('Enter');await till(p,'t.journal.line==="Tea with Ruth"||JSON.stringify(t).includes("Tea with Ruth")');
  await p.click('#rail [data-page=home]');await p.until('document.querySelector("#page-home .bills button[aria-pressed=false], #page-home .bills .ticker")');await p.wait(500);const paid=()=>drift(p,'JSON.stringify(t.money.bills.map(a=>a.say))'),was=await paid();await p.click('#page-home .bills .ticker');await p.until('/paid/i.test(document.body.innerText)');await p.until(`JSON.stringify(fake.drift.topics().money.bills.map(a=>a.say))!==${JSON.stringify(was)}`);
  assert.deepEqual(await p.eval('[localStorage.length,sessionStorage.length,document.cookie]'),[0,0,'']);clean(p);
  await p.send('Page.reload');await p.wait(300);await p.until(READY);assert.deepEqual(await drift(p,'[t.life.out[0],t.water.now,t.tasks.some(a=>/Ruth/.test(a.text)),JSON.stringify(t).includes("Tea with Ruth")]'),[out,glasses,false,false]);assert.equal(await paid(),was);clean(p);await p.close();
});
test('every button of every page gets an answer',async()=>{
  const p=await open('',{motion:''});await p.eval('globalThis.told=[];planner.link.onDone(what=>told.push(what));globalThis.failed=[];addEventListener("unhandledrejection",e=>failed.push(String(e.reason?.message||e.reason?.error||e.reason)))');let n=0;
  for(const a of PAGES){
    await p.eval(`planner.ctx.go("${a}")`);await p.until(`document.documentElement.dataset.page==="${a}"`);await p.wait(300);const all=await p.eval(`document.querySelectorAll("#page-${a} button").length`);
    for(let k=0;k<Math.min(all,90);k++){
      const did=await p.eval(async({a,k})=>{const b=document.querySelectorAll(`#page-${a} button`)[k];if(!b||b.disabled||!b.offsetWidth)return false;b.click();await new Promise(r=>setTimeout(r,70));const d=document.querySelector('dialog[open]');if(d){d.dispatchEvent(new Event('cancel',{cancelable:true}));if(d.open)d.close()}return true},{a,k});n+=did;
      if(await p.eval(`document.documentElement.dataset.page!=="${a}"`)){await p.eval(`planner.ctx.go("${a}")`);await p.until(`document.documentElement.dataset.page==="${a}"`)}
    }
  }
  assert.ok(n>200,n+' buttons');const told=new Set(await p.eval('told'));assert.ok(told.size>15,[...told].join(' '));assert.deepEqual(await p.eval('failed'),[]);assert.equal(await p.eval('planner.ctx.stage.broken()'),0);clean(p);await p.close();
});
test('focus runs, and a finished one counts',async()=>{const p=await open('',{when:'2026-12-24T10:50'}),was=await drift(p,'t.life.list.find(a=>a.id==="focus").now');await p.click('#page-today .focus .go');await till(p,'t.timer.until>0');await p.until('/^2[45]:/.test(document.querySelector("#page-today .clock").textContent)');await p.eval('shift=26*60000');await till(p,'!t.timer.until');await till(p,`t.life.list.find(a=>a.id==="focus").now===${was+25}`);await p.until('/Focus complete/.test(document.getElementById("note").textContent)');clean(p);await p.close()});
test('midnight brings the next day',async()=>{const p=await open('',{when:'2026-12-31T23:58'});await p.eval('shift=5*60000');await till(p,'t.day.date==="2027-01-01"&&t.water.now===0');await p.until('/Friday 1 January/.test(document.querySelector("#page-today .hello").innerText)');clean(p);await p.close()});
test('days, hours and places of all kinds',async()=>{
  for(const [when,zone,words] of [['2027-02-28T03:10','','Good night'],['2028-02-29T07:05','','Good morning'],['2027-07-04T14:30','America/Los_Angeles','Good afternoon'],['2031-05-31T21:50','Pacific/Auckland','Good '],['2026-12-25T00:01','Asia/Tokyo','Good night']]){
    // The clock of the page is set for the zone of this computer, and the browser is then moved to another one: whatever it is there, the page has to show that day.
    const p=await open('',{when,zone});const here=await p.eval('(d=>[`${d.getFullYear()}-${String(d.getMonth()+1).padStart(2,"0")}-${String(d.getDate()).padStart(2,"0")}`,d.getHours()*60+d.getMinutes()])(new Date())');assert.equal(await drift(p,'t.day.date'),here[0]);assert.ok(Math.abs(await p.eval('planner.state.minute()')-here[1])<2,`${when} ${zone}`);
    if(!zone)assert.match(await p.eval('document.querySelector(".hello h1").textContent'),RegExp('^'+words));assert.ok(await drift(p,'t.day.marks.length>5'));for(const a of ['week','money','year']){await p.eval(`planner.ctx.go("${a}")`);await p.until(`document.documentElement.dataset.page==="${a}"`)}clean(p);await p.close()}
});
test('once loaded it needs no connection',async()=>{
  const p=await open();await p.until('document.documentElement.dataset.whole==="yes"',60000);lost.length=0;gone=true;
  try{for(const a of PAGES.slice(1)){await p.eval(`planner.ctx.go("${a}")`);await p.until(`document.documentElement.dataset.page==="${a}"`);await p.wait(150)}assert.ok(await p.eval('new Promise((yes,no)=>{const w=new Worker(demoKitchen);w.onerror=e=>no(Error(e.message));setTimeout(()=>{w.terminate();yes(true)},400)})'));assert.deepEqual(lost,[]);clean(p)}finally{gone=false}await p.close();
});
test('one quiet bar says what this is, covers nothing and can be closed',async()=>{
  for(const [w,h] of [[2560,1300],[1440,900],[1041,800],[1000,800],[820,1100],[700,900],[600,900]])for(const a of ['','#week','#calm']){
    const p=await open(a,{w,h});const b=await p.eval('(()=>{const r=e=>{const b=e.getBoundingClientRect();return[b.left,b.top,b.right,b.bottom]},d=document.getElementById("demo"),t=d.querySelector("p");return{bar:r(d),rail:r(document.getElementById("rail")),page:r(document.getElementById("pages")),fits:t.scrollWidth<=t.clientWidth+1&&t.scrollHeight<=44,say:t.innerText,links:[...d.querySelectorAll("a")].filter(e=>e.offsetWidth).map(e=>e.href)}})()');
    assert.ok(b.bar[0]>=b.rail[2]&&b.bar[3]<=b.page[1]+1&&b.bar[2]<=w,`the bar lies on the page at ${w} ${JSON.stringify(b)}`);assert.ok(b.fits,`the words of the bar are cut at ${w}`);assert.match(b.say,/^Demo.*stays in this tab/);assert.deepEqual(b.links,[origin+SUB+'#planner',origin+SUB+'#download']);
    assert.deepEqual(await p.overlaps(),[],`${w}${a}`);const c=(await p.contrast('#demo')).filter(a=>a.ratio<4.5);assert.deepEqual(c,[]);clean(p);await p.close()}
  const p=await open();await p.click('#demo-shut');assert.equal(await p.eval('!!document.getElementById("demo")'),false);await p.wait(300);assert.ok(await p.eval('document.getElementById("pages").getBoundingClientRect().top')<20);clean(p);await p.close();
});
test('nothing of the window frame is shown, and in the evening it is dark and can be read',async()=>{const p=await open('',{when:'2026-12-24T20:40'});assert.equal(await p.eval('[...document.querySelectorAll(".edge")].filter(e=>e.offsetWidth).length'),0);assert.ok(await p.eval('document.documentElement.hasAttribute("data-night")'));assert.deepEqual((await p.contrast('#demo')).filter(a=>a.ratio<4.5),[]);clean(p);await p.close()});
test('without WebGL a picture of the meadow stands there, and the rest works',async()=>{for(const [hour,name] of [['06:20','night|dusk'],['10:20','day'],['17:50','dusk'],['21:00','night']]){const p=await open('',{when:'2026-12-24T'+hour});await p.until('document.documentElement.dataset.picture!=null');for(const a of ['today','habits']){await p.eval(`planner.ctx.go("${a}")`);await p.until(`document.documentElement.dataset.page==="${a}"`);assert.match(await p.eval(`getComputedStyle(document.querySelector("#page-${a} [data-plain]")).backgroundImage`),RegExp(`(${name})\\.webp`));await p.wait(500);assert.deepEqual((await p.contrast(`#page-${a} .hero`)).filter(a=>a.ratio<a.need),[],hour);assert.deepEqual(await p.eval(`(a=>{const s=document.querySelector("#page-${a} .flock"),h=fake.drift.topics().life.habits;return[s.offsetHeight>0,s.querySelectorAll(":scope>:not([hidden])").length===h.length,s.querySelectorAll("[data-up]").length===h.filter(b=>b.done).length]})("${a}")`),[true,true,true],'the kites on '+a)}clean(p);await p.close()}});
test('a habit that is ticked sends its kite up in that picture too',async()=>{const p=await open();await p.until('document.documentElement.dataset.picture!=null');const up=()=>p.eval('document.querySelectorAll("#page-today .flock [data-up]").length'),n=await up();await p.click('#page-today .habits .tile[aria-pressed=false]');await p.until(`document.querySelectorAll("#page-today .flock [data-up]").length===${n+1}`,15000);clean(p);await p.close()});
test('with a graphics card the meadow lives',async()=>{const strong=await openBrowser({gpu:true});try{const p=await open('',{from:strong,motion:''});await p.until('planner.ctx.scene.living',100000);await p.until('!document.querySelector("#page-today .hero").hasAttribute("data-plain")',60000);clean(p);await p.close()}finally{await strong.close()}});
test('a phone gets the film first, and the planner when somebody wants it',async()=>{
  const has=fs.existsSync(path.join(SITE,'assets/planner/tour-phone.jpg'));for(const [w,h] of [[340,700],[390,844],[599,900]]){
    const p=await browser.page({w,h,motion:'reduce',init:clock('2026-12-24T10:20'),timeout:60000});await p.goto(DEMO,null);await p.until('document.readyState==="complete"');await p.wait(300);assert.ok(await p.eval('document.getElementById("gate").offsetHeight>0'));assert.equal(await p.eval('!!globalThis.planner'),false);assert.equal(await p.eval('!document.getElementById("tour").hidden'),has);assert.ok(p.requests.every(u=>!u.includes('/app/three/')),'the planner is loaded before anybody asked for it');
    assert.ok(await p.eval('document.documentElement.scrollWidth<=innerWidth'));assert.deepEqual((await p.contrast('#gate')).filter(a=>a.ratio<a.need),[]);await p.click('#anyway');await p.until(READY);assert.equal(await p.eval('document.getElementById("gate").offsetHeight'),0);assert.ok(await p.eval('(e=>e.scrollWidth<=e.clientWidth+1)(document.getElementById("pages"))'),'wider than the screen at '+w);
    assert.ok(await p.eval('(t=>t.scrollHeight<=44&&t.scrollWidth<=t.clientWidth+1)(document.querySelector("#demo p"))'),'the bar at '+w);await p.click('#page-today .water .go');await till(p,'t.water.now===3');assert.deepEqual(p.errors.filter(e=>has||!e.includes('/tour')),[]);await p.close()}
});
test('without the film the phone still gets a whole page',async()=>{film=false;try{const p=await browser.page({w:390,h:844});await p.goto(DEMO,null);await p.until('document.readyState==="complete"');await p.wait(300);assert.deepEqual(await p.eval('[document.getElementById("tour").hidden,document.getElementById("film").hidden,document.getElementById("anyway").offsetHeight>40]'),[true,true,true]);await p.close()}finally{film=true}});
test('when it cannot start, it says so',async()=>{const p=await browser.page({w:1440,h:900,init:'Object.defineProperty(globalThis,"structuredClone",{value:()=>{throw Error("not here")}})'});await p.goto(DEMO,null);await p.until('document.documentElement.dataset.gate!=null');assert.match(await p.eval('document.getElementById("gate").innerText'),/This browser cannot show the demo/);assert.equal(await p.eval('document.getElementById("anyway").offsetHeight'),0);await p.close()});
