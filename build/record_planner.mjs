// Films and pictures of the planner for the website and the README, taken from the real page with the stand-in for Drift behind it.
//   node build/record_planner.mjs                     everything: tour.mp4, tour-phone.mp4, their posters, the stills, media/planner.webp
//   node build/record_planner.mjs tour | stills [name ...]     the film with its poster, or the still pictures
//   node build/record_planner.mjs film | cut | readme          films only; cuts tour.mp4 and tour.jpg from the last film; planner.webp from it
//   node build/record_planner.mjs phone                       tour-phone.mp4 and its poster: upright, and close enough to read on a small screen
//   node build/record_planner.mjs look | look-phone OUTDIR [scene ...]     some scenes at half the size, with a sheet of their frames, to work on them
// The page tells its time by requestAnimationFrame, timers, animations and Date. While this films, all of them go on only when the next picture is
// wanted, so a slow or busy computer gives the same smooth film. Nothing real is in the pictures: the day, the names and the sums are invented.
import {spawn,spawnSync} from 'node:child_process';import fs from 'node:fs';import path from 'node:path';import os from 'node:os';
import {studio,asWindow} from '../planner/test/shoot.mjs';
const FFMPEG=process.env.FFMPEG||(fs.existsSync('C:/ffmpeg/bin/ffmpeg.exe')?'C:/ffmpeg/bin/ffmpeg.exe':'ffmpeg'),HOME=path.resolve(import.meta.dirname,'..'),SITE=path.join(HOME,'website/assets/planner'),MEDIA=path.join(HOME,'media/planner.webp');
const W=1600,H=1000,FPS=30,clamp=(x,a=0,b=1)=>Math.min(b,Math.max(a,x)),mix=(a,b,t)=>a+(b-a)*t;
/** The way a hand or a good camera moves: no jerk at the start, none at the end. */
const soft=u=>{u=clamp(u);return u*u*u*(10-15*u+6*u*u)};
const master=path.join(os.tmpdir(),'drift-planner-tour');

// ---- the day in the pictures
const T=(id,text,mins,more={})=>({id,text,mins,...more}),day='2026-12-23',on=(date,at)=>({date,at,spot:{date,at}});
const FILM={habits:true,
  meetings:[{key:'m:10aa',title:'Stand-up',at:540,mins:15,join:true},{key:'m:2b90',title:'Design review',at:840,mins:60,join:true},{key:'m:e41a',title:'School concert',at:1080,mins:90,join:false}],
  tasks:[T('b2a6640f1d','Send the draft',30,on(day,660)),T('0b77d1c9e2','Water the plants',10,on(day,1020)),T('5d3a90be17','Call Meera about Sunday',15,on(day,960)),
    T('1c6de8f350','Book the train',20,on('2026-12-24',600)),T('7e1f04c2aa','Paint the shelf',90,on('2026-12-24',900)),T('66b1f0a9cd','Wrap the presents',45,on('2026-12-24',1140)),
    T('a90f31d276','Long walk by the river',90,on('2026-12-25',960)),T('4f0c2a91be','Bake for Sunday',45,on('2026-12-26',900)),T('90ce7a4117','Fix the bike',30,on('2026-12-27',660)),
    T('d41b7e90c5','Library books back',10,on('2026-12-28',780)),T('38f5a1c60b','Wash the curtains',60,on('2026-12-28',1020)),T('c81e5fa034','Renew the passport',30,{date:'2027-01-08',at:1080,deadline:true})]};

// ---- time that waits
function hold(){
  const G=globalThis,raf=G.requestAnimationFrame.bind(G),clock=performance.now.bind(performance),Day=Date,base=new Day(2026,11,23,9,20).getTime(),frames=new Map,timers=new Map,known=new WeakMap;let t=1000,ids=1e6,live=true;
  performance.now=()=>t;G.Date=class extends Day{constructor(...a){a.length?super(...a):super(base+t)}static now(){return Math.round(base+t)}};
  G.requestAnimationFrame=fn=>{frames.set(++ids,fn);return ids};G.cancelAnimationFrame=id=>{frames.delete(id)};
  const later=(fn,ms,every,args)=>{timers.set(++ids,{id:ids,fn,args,at:t+Math.max(0,+ms||0),every});return ids};
  G.setTimeout=(fn,ms,...a)=>later(fn,ms,0,a);G.setInterval=(fn,ms,...a)=>later(fn,ms,Math.max(4,+ms||0),a);G.clearTimeout=G.clearInterval=id=>{timers.delete(id)};
  /** An animation that has just begun goes on in the time of the page from now on. When our time waits, it has not moved yet, however long the computer needed. */
  const catchUp=a=>{a.pause();const now=live?+a.currentTime||0:0;known.set(a,now);a.currentTime=now},grab=()=>{for(const a of document.getAnimations())if(a.playState!=='finished'&&!known.has(a))catchUp(a)};
  (function watch(){raf(()=>{if(!live)grab();watch()})})();
  /** ms further: the timers that are due, one picture, and every transition and animation by the same step. */
  async function pass(ms){
    const end=t+ms,safe=(fn,...a)=>{try{fn(...a)}catch(e){console.error(e)}};
    for(;;){let a=null;for(const b of timers.values())if(b.at<=end&&(!a||b.at<a.at||b.at===a.at&&b.id<a.id))a=b;if(!a)break;t=Math.max(t,a.at);if(a.every)a.at=t+a.every;else timers.delete(a.id);safe(a.fn,...a.args);await null}
    t=end;for(const [id,fn] of [...frames])if(frames.delete(id)){safe(fn,t);await null}
    for(const a of document.getAnimations()){if(a.playState==='finished')continue;const at=known.get(a);if(at===undefined)catchUp(a);else{const next=at+ms;known.set(a,next);if(next>=(a.effect?.getComputedTiming().endTime??0))a.finish();else a.currentTime=next}}await null;
  }
  (async()=>{let last=clock();while(live){await new Promise(r=>raf(r));const now=clock();for(let left=Math.min(50,now-last);live&&left>0;left-=1000/60)await pass(Math.min(left,1000/60));last=now}})();
  // The pointer: the one of the other films. It lies over everything and nobody can press it.
  let hand=null,ring=null;const SVG=ARROW;
  function show(x,y,o,press,wave){
    if(!hand){hand=document.createElement('div');hand.popover='manual';hand.style.cssText='position:fixed;inset:0 auto auto 0;margin:0;border:0;padding:0;width:0;height:0;overflow:visible;background:none;pointer-events:none;z-index:99999';
      ring=document.createElement('div');ring.style.cssText='position:absolute;left:-26px;top:-26px;width:52px;height:52px;border-radius:50%;background:#ffffff66;box-shadow:0 0 0 1.5px #ffffffd9,0 0 0 2.5px #1b283026';const arrow=document.createElement('div');arrow.style.cssText='position:absolute;transform-origin:0 0;filter:drop-shadow(0 2px 3px #0b1a2459)';arrow.innerHTML=SVG;hand.append(ring,arrow);document.body.append(hand);hand.showPopover()}
    hand.style.transform=`translate(${x}px,${y}px)`;hand.style.opacity=o;hand.lastChild.style.transform=`scale(${1-.15*press})`;ring.style.opacity=wave<=0||wave>=1?0:(1-wave)*(1-wave);ring.style.transform=`scale(${.25+.85*(1-(1-wave)**3)})`;
  }
  G.hold={stop(){live=false},show,grab,async go(n=1,ms=1000/60){for(let k=0;k<n;k++)await pass(ms);return t},get time(){return t}};
}
const arrow=()=>{const s=fs.readFileSync(path.join(process.env.DRIFT_TOOLS||path.join(HOME,'toolchain'),'icons/assets/fill/cursor-fill.svg'),'utf8'),part=(c,x,y,w)=>s.replace('<svg ',`<svg width="${w}" height="${w}" style="position:absolute;left:${x}px;top:${y}px" `).replaceAll('currentColor',c);return JSON.stringify(part('#101014',-6.9,-5.7,36)+part('#ffffff',-5,-3.7,32.2))};

/** The page, ready, with every page of it made once, and its time in our hands. */
async function open({w=W,h=H,dpr=2,data=FILM,at=560,pages=[]}={}){
  const t=await studio({gpu:true});
  try{
    const p=await t.page('',{url:t.url+'/web/index.html',w,h,dpr,init:`(${hold})()`.replace('SVG=ARROW',()=>'SVG='+arrow())+';'+asWindow('full',JSON.stringify(data))});
    await p.until('document.documentElement.dataset.ready==="yes"',60000);await p.until('planner.ctx.scene.living',40000);await p.eval(`fake.drift.at(${at})`);
    for(const a of pages){await p.eval(`planner.ctx.go("${a}")`);await p.until(`document.documentElement.dataset.page==="${a}"`,30000);await p.wait(a==='goals'||a==='year'?3500:1500)}
    await p.eval('planner.ctx.go("today")');await p.wait(1200);await p.eval('hold.stop()');await p.wait(100);return{t,p};
  }catch(e){await t.close();throw e}
}

/** One long take. Every wish (the hand, the camera, a press) lies in time, and play(seconds) lets time go on and takes the pictures. */
class Take{
  constructor(p,sink,{half=false,quality=96,w=W,h=H}={}){Object.assign(this,{p,sink,half,quality,w,h,n:0,kept:0,at:[1180,1080],seen:0,press:0,wave:1,cam:{x:W/2,y:H/2,z:1},glides:[],marks:[]})}
  /** fn(0..1) over so many seconds, beginning now. */
  over(secs,fn,ease=soft){const g={from:this.n/FPS,secs,fn,ease};this.glides.push(g);return g}
  /** The camera goes to this middle and this nearness. It never looks over the edge of the window. */
  look(x,y,z,secs){const a={...this.cam},c=this.cam;this.glides=this.glides.filter(g=>!g.cam);const g=this.over(secs,u=>{c.z=Math.exp(mix(Math.log(a.z),Math.log(z),u));const k=Math.abs(z-a.z)<.01?u:(1/c.z-1/a.z)/(1/z-1/a.z),vx=this.w/2/c.z,vy=this.h/2/c.z;c.x=clamp(mix(a.x,x,k),vx,W-vx);c.y=clamp(mix(a.y,y,k),vy,H-vy)});g.cam=true}
  /** The same by edges: from this left to this right, the top there. The edges lie in the gaps between cards, so no word is cut while the picture rests. */
  frame(left,right,top){const z=this.w/(right-left);return{x:(left+right)/2,y:top+this.h/2/z,z}}
  fit(edges,secs){const {x,y,z}=this.frame(...edges);this.look(x,y,z,secs)}
  /** The hand goes there: quicker at first than at the end, in a slight bow, as an arm turns in its elbow. */
  hand(to,secs,bow=.06){const a=this.at,[dx,dy]=[to[0]-a[0],to[1]-a[1]],d=Math.hypot(dx,dy)||1,s=secs??clamp(.24+.105*Math.log2(d/46+1),.25,.95);this.glides=this.glides.filter(g=>!g.hand);const g=this.over(s,u=>{const v=soft(1-(1-u)**1.22),b=Math.sin(Math.PI*v)*bow;this.at=[a[0]+dx*v-dy*b,a[1]+dy*v+dx*b]},u=>u);g.hand=true;return s}
  /** Along these points, with the speed of somebody who strokes over something. */
  stroke(points,secs){const P=[this.at,...points];this.glides=this.glides.filter(g=>!g.hand);const g=this.over(secs,u=>{const q=mix(soft(u),u,.35)*(P.length-1),n=Math.min(P.length-2,Math.floor(q)),t=q-n,c=k=>P[clamp(n+k,0,P.length-1)];this.at=[0,1].map(i=>{const [a,b,d,e]=[c(-1)[i],c(0)[i],c(1)[i],c(2)[i]];return .5*(2*b+(d-a)*t+(2*a-5*b+4*d-e)*t*t+(3*b-a-3*d+e)*t*t*t)})},u=>u);g.hand=true}
  async mouse(type,more={}){await this.p.send('Input.dispatchMouseEvent',{type,x:this.at[0],y:this.at[1],...more})}
  async down(){this.over(.09,u=>this.press=u);this.held=true;await this.mouse('mousePressed',{button:'left',buttons:1,clickCount:1})}
  async up(){this.over(.16,u=>this.press=1-u);this.over(.5,u=>this.wave=u,u=>u);this.held=false;await this.mouse('mouseReleased',{button:'left',clickCount:1});await this.p.eval('hold.grab()')}
  async click(rest=.1){await this.down();await this.play(rest);await this.up()}
  /** Where something is, in the page. */
  async spot(sel,fx=.5,fy=.5){const b=await this.p.eval(s=>{const e=document.querySelector(s);if(!e)return null;const b=e.getBoundingClientRect();return[b.x,b.y,b.width,b.height]},sel);if(!b)throw Error('nothing is called '+sel);return[b[0]+b[2]*fx,b[1]+b[3]*fy]}
  do(code){return this.p.eval(code)}
  /** A hard cut: to this page at this minute of the day, and what it takes to stand there quietly is not filmed. */
  async cut(page,minute,set=()=>{},more=()=>{}){
    this.glides=[];this.press=0;this.wave=1;await this.do(`fake.drift.at(${minute})`);await more();await this.do(`planner.ctx.go("${page}")`);await this.do('hold.go(30)');
    for(let n=0;n<8;n++){await this.do('hold.go(75)');await this.p.wait(30)}await this.do('document.getElementById("pages").scrollTop=0');await set();await this.play(.2,false)
  }
  async play(secs,keep=true){
    const end=this.n+Math.round(secs*FPS);
    while(this.n<end){
      for(const half of [.5,1]){const now=(this.n+half)/FPS;for(const g of this.glides)g.fn(g.ease(clamp((now-g.from)/g.secs)));this.glides=this.glides.filter(g=>now<g.from+g.secs);if(this.seen>.02)await this.mouse('mouseMoved',this.held?{button:'left',buttons:1}:{});await this.p.eval(`hold.show(${this.at[0].toFixed(2)},${this.at[1].toFixed(2)},${this.seen.toFixed(3)},${this.press.toFixed(3)},${this.wave.toFixed(3)});hold.go(1)`)}
      this.n++;if(keep){this.kept++;await this.sink(await this.picture())}
    }
  }
  /** The part the camera sees. Twice as large as the film, so that letters and grass are calm when they become small. */
  async picture(format='jpeg'){const {w:FW,h:FH}=this,z=Math.max(FW<W?0:1,+this.cam.z.toFixed(6)),near=(v,len,all)=>clamp(Math.round((v-len/2)*1e3)/1e3,0,all-len),w=Math.floor(FW/z*1e3)/1e3,h=Math.floor(FH/z*1e3)/1e3,r=await this.p.send('Page.captureScreenshot',{format,...(format==='jpeg'?{quality:this.quality}:{}),optimizeForSpeed:true,clip:{x:near(this.cam.x,w,W),y:near(this.cam.y,h,H),width:w,height:h,scale:z*(this.half?.25:1)}});return Buffer.from(r.data,'base64')}
}

// ---- the tour, scene by scene. Each begins where the one before it ended, and each can be filmed alone.
const rail=p=>`#rail [data-page="${p}"]`;
/** To another page by its name at the left, as somebody would. */
async function turn(f,page){f.look(W/2,H/2,1,.62);const s=f.hand(await f.spot(rail(page)),undefined,.05);await f.play(Math.max(s,.5)-.02);await f.click(.07)}
/** The note with Undo stays for eight seconds. In a film of half a minute it goes when it has been read. */
const read=(f,secs)=>f.over(secs,()=>{},u=>{if(u>=1)f.do('delete document.getElementById("note").dataset.on');return u});
const ALL=[0,W,0],SCENES={
  /** The whole window first, as on the poster. Then nearer, to the kites and the habits. */
  async morning(f){
    await f.do('hold.go(840)');f.seen=0;f.cam=f.frame(...ALL);f.at=[1150,1040];await f.play(1);f.over(.25,u=>f.seen=u);
    f.hand(await f.spot('#page-today .tile:nth-child(2)',.78,.24),1.05);await f.play(1.15);
    await f.click();read(f,1.5);await f.play(.3);f.fit([108,1441,34],1.5);f.hand([846,898],.8);await f.play(2.2);
  },
  async water(f){
    f.fit([849,1589,459],1);const s=f.hand(await f.spot('#page-today .water .go',.5,.55),.72);await f.play(s+.06);await f.click();await f.play(.4);f.hand([1088,812],.6);await f.play(1.25);
  },
  async week(f){
    await turn(f,'week');f.fit([108,1339,34],1.5);f.stroke([[190,330],[300,372],[420,400]],.75);await f.play(.72);
    f.stroke([[640,425],[900,440],[1130,425],[1290,405]],1.9);await f.play(2.1);
  },
  async goals(f){
    const step='#page-goals .goal:nth-of-type(1) .steps .next .ticker';await f.cut('goals',630,()=>{f.at=[430,965];f.cam=f.frame(...ALL)});
    f.hand(await f.spot(step),.55);await f.play(.62);await f.click();read(f,1);f.fit([598,1600,8],1.05);await f.play(.4);f.hand([360,950],.8);await f.play(2.4);
  },
  async home(f){
    await f.cut('home',745,()=>{f.at=[930,830];f.cam=f.frame(108,1580,14)});
    f.fit([500,1589,32],1.5);f.hand([1120,634],.55);await f.play(.6);await f.click();read(f,1.2);await f.play(.12);f.hand([1330,770],.8);await f.play(2.85);
  },
  async calm(f){
    await f.cut('calm',831,()=>{f.at=[420,820];f.cam=f.frame(...ALL)});
    f.hand(await f.spot('#page-calm .begin'),.5);await f.play(.6);await f.down();await f.play(.1);await f.up();await f.do('planner.made.calm.then(v=>v.raw.jump(9.8))');f.look(800,480,1.12,3.6);f.over(.5,u=>f.seen=1-u);await f.play(3.6);
  },
  async year(f){
    await f.cut('year',960,()=>{f.seen=1;f.at=[215,470];f.cam=f.frame(108,1581,0)});
    f.stroke([[430,478],[700,452],[950,478],[1200,455],[1330,470]],2.7);await f.play(2.75);
  },
  /** Night falls over the page, and at the end stands the whole window, as at the beginning. */
  async evening(f){
    await f.cut('today',1000,()=>{f.seen=0;f.cam=f.frame(108,1441,0)},()=>dusk(f));await nightfall(f,96,()=>f.fit(ALL,2.4),66);await f.play(2);
  },
};
/** What is done by the evening. The next task then stays the same while the hours pass, and its name stays short. */
const dusk=f=>f.do("fake.drift.water(1);fake.drift.water(1);for(const id of ['5d3a90be17','0b77d1c9e2'])fake.drift.tick(id)");
/** From the afternoon to the night, and one habit after the other is done on the way. */
async function nightfall(f,frames,move,at){
  const kites=await f.do('planner.ctx.state.get().life.habits.filter(a=>!a.done&&a.due).map(a=>a.id)');
  for(let n=0;n<frames;n++){if(n===at)move?.();if(n%22===0&&kites.length)await f.do(`fake.drift.tick('${kites.shift()}')`);await f.do(`fake.drift.at(${Math.round(1000+n*250/frames)})`);await f.play(1/FPS)}
}
/** The tour for a phone: 4:5, so close that a card fills the screen. Each scene is filmed on its own. */
const TALL={w:800,h:1000},PHONE={
  async morning(f){
    await f.do('planner.ctx.go("today")');await f.do('hold.go(840)');f.cam=f.frame(905,1255,44);await f.play(.7);f.fit([306,650,548],1);await f.play(.75);f.at=[560,930];f.over(.2,u=>f.seen=u);const s=f.hand(await f.spot('#page-today .tile:nth-child(2)',.78,.24),.7);await f.play(s+.15);
    await f.click();read(f,.1);await f.play(.35);f.over(.3,u=>f.seen=1-u);f.fit([905,1255,44],1.1);await f.play(3);
  },
  async water(f){
    await f.cut('today',600,()=>{f.seen=1;f.at=[1150,860];f.cam=f.frame(858,1210,482)});f.hand(await f.spot('#page-today .water .go',.5,.55),.45);await f.play(.55);await f.click();await f.play(.3);f.hand([1130,900],.5);await f.play(1.5);
  },
  async week(f){
    await f.cut('week',620,()=>{f.seen=1;f.at=[190,330];f.cam=f.frame(182,630,140)});f.stroke([[300,372],[420,400],[600,420]],1.7);await f.play(2.4);
  },
  async goals(f){
    await f.cut('goals',630,()=>{f.seen=0;f.cam=f.frame(598,1078,44)},()=>f.do('document.querySelector("#page-goals .goal:nth-of-type(1) .steps .next .ticker").click()'));f.fit([1090,1570,44],2.6);await f.play(3);
  },
  async home(f){
    await f.cut('home',745,()=>{f.seen=1;f.at=[1290,700];f.cam=f.frame(880,1360,80)});f.hand([1120,634],.45);await f.play(.5);await f.click();read(f,.1);await f.play(.1);f.hand([1300,720],.6);await f.play(2.9);
  },
  async calm(f){
    await f.cut('calm',831,()=>{f.seen=0;f.cam=f.frame(860,1500,60)},()=>{});await f.do('document.querySelector("#page-calm .begin").click()');await f.do('planner.made.calm.then(v=>v.raw.jump(9.8))');await f.play(.6,false);await f.play(3);
  },
  async evening(f){
    await f.cut('today',1000,()=>{f.seen=0;f.cam=f.frame(905,1255,44)},()=>dusk(f));f.fit([849,1589,0],3.4);await nightfall(f,84);await f.play(1.6);
  },
};
const ffmpeg=(args,...say)=>{const r=spawnSync(FFMPEG,['-y','-hide_banner','-loglevel','error',...args.map(String)],{encoding:'utf8',maxBuffer:1e8});if(r.status)throw Error('ffmpeg: '+(r.stderr||r.error));return r.stdout};
/** Takes the scenes at half the size and lays every nth frame on a sheet. */
async function look(dir,names,from=SCENES,shape={}){
  fs.mkdirSync(dir,{recursive:true});const every=+(process.env.EVERY||6),want=names.length?names:Object.keys(from),{t,p}=await open({pages:want.filter(n=>n!=='morning'&&n!=='water'&&n!=='evening')});
  try{const f=new Take(p,null,{half:true,quality:90,...shape});f.seen=1;f.at=[900,700];
    for(const name of want){const out=path.join(dir,name);fs.rmSync(out,{recursive:true,force:true});fs.mkdirSync(out);let n=0;f.sink=b=>fs.writeFileSync(path.join(out,String(n++).padStart(4,'0')+'.jpg'),b);const a=Date.now();await from[name](f);
      ffmpeg(['-i',path.join(out,'%04d.jpg'),'-vf',`select=not(mod(n\\,${every})),scale=${shape.w?240:480}:-1,tile=${shape.w?8:4}x${Math.ceil(n/every/(shape.w?8:4))}:padding=6`,'-frames:v',1,path.join(dir,name+'.jpg')]);console.log(name,n,'frames',(n/FPS).toFixed(1)+' s of film in',Math.round((Date.now()-a)/1000)+' s')}
    for(const e of p.errors)console.log(e.slice(0,400));
  }finally{await t.close()}
}
// ---- what comes out of it
const EXACT='lanczos+accurate_rnd+full_chroma_int+full_chroma_inp',size=file=>fs.statSync(file).size,mb=n=>(n/1e6).toFixed(2)+' MB',MASTER=path.join(master,'tour.mkv'),MARKS=path.join(master,'marks.json');
/** The tour as one take, kept almost without loss in a temporary folder: everything else is cut from it. */
async function film(){
  fs.mkdirSync(master,{recursive:true});const {t,p}=await open({pages:['week','goals','home','calm','year']});
  const out=spawn(FFMPEG,['-y','-hide_banner','-loglevel','error','-f','image2pipe','-framerate',FPS,'-c:v','mjpeg','-i','-','-vf',`scale=${W}:${H}:flags=${EXACT}:in_range=full:in_color_matrix=bt601:out_range=tv:out_color_matrix=bt709,format=yuv444p10le`,'-c:v','libx264','-preset','veryfast','-crf','6','-threads','4','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-color_range','tv',MASTER].map(String),{stdio:['pipe','inherit','inherit']}),ended=new Promise((y,n)=>out.on('close',c=>c?n(Error('ffmpeg ended with '+c)):y()));
  try{
    const began=Date.now(),f=new Take(p,b=>new Promise((y,n)=>out.stdin.write(b,e=>e?n(e):y())));
    for(const [name,scene] of Object.entries(SCENES)){const from=f.kept;await scene(f);f.marks.push([name,from,f.kept]);console.log(name,((f.kept-from)/FPS).toFixed(1)+' s,',Math.round((Date.now()-began)/1000)+' s of work')}
    out.stdin.end();await ended;fs.writeFileSync(MARKS,JSON.stringify(f.marks));for(const e of p.errors)console.log('the page said',e.slice(0,400));
  }finally{await t.close()}
}
/** tour.mp4 for the website, in two passes so that it surely stays below six megabytes, and its poster. */
function tour(){
  fs.mkdirSync(SITE,{recursive:true});const marks=JSON.parse(fs.readFileSync(MARKS)),frames=marks.at(-1)[2],secs=frames/FPS,file=path.join(SITE,'tour.mp4'),rate=Math.floor(Math.min(1600,5.6e6*8/secs/1000)),log=path.join(master,'pass');
  const common=['-c:v','libx264','-preset','veryslow','-b:v',rate+'k','-maxrate',rate*2.2+'k','-bufsize',rate*4+'k','-pix_fmt','yuv420p','-profile:v','high','-g',FPS*4,'-x264-params','aq-mode=3:aq-strength=0.9:deblock=0,0','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-color_range','tv','-vf',`scale=flags=${EXACT}`,'-threads',4,'-an','-passlogfile',log];
  ffmpeg(['-i',MASTER,...common,'-pass',1,'-f','null','-']);ffmpeg(['-i',MASTER,...common,'-pass',2,'-movflags','+faststart',file]);
  ffmpeg(['-ss',(marks[0][1]+POSTER)/FPS,'-i',MASTER,'-frames:v',1,'-vf',`scale=flags=${EXACT}:out_range=full:out_color_matrix=bt601,format=yuvj420p`,'-q:v',3,path.join(SITE,'tour.jpg')]);
  console.log('tour.mp4',secs.toFixed(1)+' s',mb(size(file)),'tour.jpg',Math.round(size(path.join(SITE,'tour.jpg'))/1000)+' KB');if(size(file)>6e6||secs<24||secs>32)throw Error('the tour is too large, too short or too long');
}
/** tour-phone.mp4: the same page, the same day, filmed upright. */
async function phone(){
  fs.mkdirSync(master,{recursive:true});fs.mkdirSync(SITE,{recursive:true});const raw=path.join(master,'phone.mkv'),file=path.join(SITE,'tour-phone.mp4'),{t,p}=await open({pages:['week','goals','home','calm']}),out=spawn(FFMPEG,['-y','-hide_banner','-loglevel','error','-f','image2pipe','-framerate',FPS,'-c:v','mjpeg','-i','-','-vf',`scale=720:900:flags=${EXACT}:in_range=full:in_color_matrix=bt601:out_range=tv:out_color_matrix=bt709,format=yuv444p10le`,'-c:v','libx264','-preset','veryfast','-crf','6','-threads','4','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-color_range','tv',raw].map(String),{stdio:['pipe','inherit','inherit']}),ended=new Promise((y,n)=>out.on('close',c=>c?n(Error('ffmpeg ended with '+c)):y()));
  let kept=0;try{const f=new Take(p,b=>new Promise((y,n)=>out.stdin.write(b,e=>e?n(e):y())),TALL);for(const scene of Object.values(PHONE))await scene(f);kept=f.kept;out.stdin.end();await ended;for(const e of p.errors)console.log('the page said',e.slice(0,400))}finally{await t.close()}
  ffmpeg(['-i',raw,'-c:v','libx264','-preset','veryslow','-crf',25,'-maxrate','1500k','-bufsize','3000k','-pix_fmt','yuv420p','-profile:v','high','-g',FPS*4,'-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-color_range','tv','-vf',`scale=flags=${EXACT}`,'-threads',4,'-an','-movflags','+faststart',file]);
  ffmpeg(['-i',raw,'-frames:v',1,'-vf',`scale=flags=${EXACT}:out_range=full:out_color_matrix=bt601,format=yuvj420p`,'-q:v',4,path.join(SITE,'tour-phone.jpg')]);console.log('tour-phone.mp4',(kept/FPS).toFixed(1)+' s',mb(size(file)));if(size(file)>3.6e6)throw Error('the film for phones is too large');
}
/** The moving picture of the README: the best moments of the tour, 820 wide. */
function readme(){
  const marks=Object.fromEntries(JSON.parse(fs.readFileSync(MARKS)).map(([n,a,b])=>[n,{a,b}])),cuts=MOMENTS.map(([n,from,secs])=>[marks[n].a+Math.round(from*FPS),marks[n].a+Math.round((from+secs)*FPS)]);
  for(const q of [78,72,66,60,54,48]){
    ffmpeg(['-i',MASTER,'-vf',`select='${cuts.map(([a,b])=>`between(n,${a},${b-1})`).join('+')}',setpts=N/${FPS}/TB,fps=15,scale=820:-2:flags=${EXACT}`,'-c:v','libwebp_anim','-q:v',q,'-compression_level',6,'-preset','picture','-loop',0,'-an','-threads',4,MEDIA]);
    if(size(MEDIA)<4.8e6){console.log('planner.webp',cuts.reduce((x,[a,b])=>x+(b-a)/FPS,0).toFixed(1)+' s, quality',q,mb(size(MEDIA)));return}
  }throw Error('planner.webp stays above five megabytes');
}
/** The pages as pictures. Each one is a moment at which something moves: at which minute, what happened before, how long it rests, and what a hand does then. */
const away=async f=>{f.at=[1597,997];await f.mouse('mouseMoved')},WORDS=['Woke before the alarm. The street was still.','Called Amma about the recipe.','A slow walk by the lake, with tea in a flask.','The draft is almost done. One more look tomorrow.','','Meera comes on Sunday. Bake the lemon cake.'].join('\\n');
const STILLS={
  today:{at:620,before:'fake.drift.tick("9f21d07c3e");fake.drift.water(1)',rest:14},
  week:{at:600,rest:2,then:async f=>{f.at=[1592,330];f.seen=.03;f.stroke([[1460,385],[1200,395],[980,380],[700,300]],1.3);await f.play(1.35,false)}},
  habits:{at:620,rest:9},health:{at:620,rest:6},goals:{at:630,rest:9},
  home:{at:690,rest:3,then:async f=>{f.at=[1120,634];await f.click();await away(f);await f.play(1.35,false);await f.do('delete document.getElementById("note").dataset.on');await f.play(.35,false)}},
  money:{at:690,rest:6},journal:{at:1000,before:`fake.drift.journal("${WORDS}")`,rest:6},
  calm:{at:831,rest:3,then:async f=>{f.at=[1240,600];f.seen=.03;f.stroke([[1130,360],[1010,330]],.5);await f.play(1.7,false)}},
  year:{at:960,rest:3,then:async f=>{f.at=[640,470];f.seen=.03;f.stroke([[860,470],[1020,462]],.9);await f.play(.95,false)}},
  night:{page:'today',at:1235,before:'for(const a of planner.ctx.state.get().life.habits)if(!a.done&&a.due)fake.drift.tick(a.id);fake.drift.water(1);fake.drift.water(1)',rest:16},
};
async function stills(names=Object.keys(STILLS),dir=SITE){
  fs.mkdirSync(dir,{recursive:true});const {t,p}=await open({pages:['week','habits','health','goals','home','money','journal','calm','year']});
  try{for(const name of names){
    const {page=name,at,before='',rest,then}=STILLS[name],f=new Take(p,()=>{});await away(f);await f.cut(page,at,()=>{},()=>f.do(before));await f.do(`hold.go(${rest*60})`);await then?.(f);await f.do('hold.show(0,0,0,0,1)');
    const png=path.join(os.tmpdir(),`drift-still-${process.pid}.png`),file=path.join(dir,name+'.webp');fs.writeFileSync(png,await f.picture('png'));
    for(let q=88;q>=60;q-=2){ffmpeg(['-i',png,'-vf',`scale=${W}:${H}:flags=lanczos`,'-c:v','libwebp','-q:v',q,'-compression_level',6,'-preset','picture','-frames:v',1,'-threads',4,file]);if(size(file)<216e3){console.log(name+'.webp','quality',q,Math.round(size(file)/1000)+' KB');break}}
    fs.rmSync(png,{force:true});if(size(file)>220e3)throw Error(name+'.webp is too large');
  }for(const e of p.errors)console.log('the page said',e.slice(0,400))}finally{await t.close()}
}
/** The frame of the poster, counted from the start, and the moments for the README: scene, from this second, so many seconds. */
const POSTER=0,MOMENTS=[['morning',2.1,2.6],['week',2,1.3],['goals',2.2,1.1],['calm',2.9,1.4],['evening',.6,2.2]];
const [what='all',...rest]=process.argv.slice(2);
if(what==='look')await look(rest[0],rest.slice(1));
if(what==='look-phone')await look(rest[0],rest.slice(1),PHONE,TALL);
if(what==='film'||what==='tour'||what==='all')await film();
if(what==='cut'||what==='tour'||what==='all')tour();
if(what==='readme'||what==='all')readme();
if(what==='phone'||what==='all')await phone();
if(what==='stills'||what==='all')await stills(rest.length?rest:undefined);
