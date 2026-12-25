// What a computer can say about music it cannot hear. Three parts: the notes against measured pianos, an hour of every mood, and real sound out of a browser.
//   node --test planner/test/sound.test.mjs        (about a minute, no speakers used)
import test,{before,after,describe} from 'node:test';import assert from 'node:assert/strict';import fs from 'node:fs';
import {studio,asWindow} from './shoot.mjs';
await import('../web/sound.worker.js');
const {Composer,MOODS,PLACES,NEEDS,KEYS,Manners,moodFor,placesFor}=await import('../web/sound.js'),{make,wave}=globalThis.DriftKitchen;
const RATE=48000,dB=x=>20*Math.log10(Math.max(x,1e-9)),bake=n=>make(n,RATE),NAME=m=>['C','C#','D','D#','E','F','F#','G','G#','A','A#','B'][m%12]+(m/12-1|0);

// ---- tools
/** Strength of one frequency in a window, by Goertzel with a Hann window. */
function tone(x,f,at,n,rate){const w=2*Math.PI*f/rate;let re=0,im=0;for(let i=0;i<n;i++){const h=.5-.5*Math.cos(2*Math.PI*i/n),v=(x[at+i]||0)*h;re+=v*Math.cos(w*i);im+=v*Math.sin(w*i)}return 4*Math.hypot(re,im)/n}
/** The partial near k times f0: a string is stiff, so it lies a little higher. */
const partial=(x,rate,f0,k,at,secs)=>{let best=0;for(let c=-4;c<=60;c+=4)best=Math.max(best,tone(x,f0*k*2**(c/1200),at*rate|0,secs*rate|0,rate));return best};
/** 10 to 90 % of the first rise, seconds. */
function rise(x,rate){const n=Math.round(.002*rate),e=[];for(let i=0;i+n<.12*rate;i+=n){let s=0;for(let j=0;j<n;j++)s=Math.max(s,Math.abs(x[i+j]));e.push(s)}const top=Math.max(...e);return .002*(e.findIndex(a=>a>=.9*top)-e.findIndex(a=>a>=.1*top)+1)}
/** Loudness as television measures it (ITU-R BS.1770, integrated, gated), in LUFS. */
export function loudness(L,R){
  const two=(x,b0,b1,b2,a1,a2)=>{const y=new Float32Array(x.length);let p=0,q=0,r=0,s=0;for(let i=0;i<x.length;i++){const v=b0*x[i]+b1*p+b2*q-a1*r-a2*s;q=p;p=x[i];s=r;r=v;y[i]=v}return y},k=x=>two(two(x,1.53512485958697,-2.69169618940638,1.19839281085285,-1.69065929318241,.73248077421585),1,-2,1,-1.99004745483398,.99007225036621);
  const a=k(L),b=k(R),n=.4*RATE|0,h=.1*RATE|0,p=[];for(let i=0;i+n<=a.length;i+=h){let s=0;for(let j=0;j<n;j++)s+=a[i+j]**2+b[i+j]**2;p.push(s/n)}const l=e=>-.691+10*Math.log10(e+1e-12),mean=q=>q.reduce((u,v)=>u+v,0)/Math.max(1,q.length),one=p.filter(e=>l(e)>-70),two_=one.filter(e=>l(e)>l(mean(one))-10);return two_.length?l(mean(two_)):-Infinity}
/** Power per octave band, in dB. */
function octaves(x){const N=8192,sum={};for(const f of [63,125,250,500,1000,2000,4000,8000])sum[f]=0;const re=new Float64Array(N),im=new Float64Array(N);for(let at=RATE;at+N<x.length;at+=N*8){for(let i=0;i<N;i++){re[i]=x[at+i]*(.5-.5*Math.cos(2*Math.PI*i/N));im[i]=0}fft(re,im);for(const f in sum)for(let b=Math.ceil(f/Math.SQRT2*N/RATE);b<f*Math.SQRT2*N/RATE;b++)sum[f]+=re[b]**2+im[b]**2}return Object.fromEntries(Object.entries(sum).map(([f,e])=>[f,10*Math.log10(e+1e-20)]))}
function fft(re,im){const n=re.length;for(let i=1,j=0;i<n;i++){let b=n>>1;for(;j&b;b>>=1)j^=b;j^=b;if(i<j){[re[i],re[j]]=[re[j],re[i]];[im[i],im[j]]=[im[j],im[i]]}}for(let m=2;m<=n;m<<=1){const a=-2*Math.PI/m;for(let k=0;k<m/2;k++){const c=Math.cos(a*k),s=Math.sin(a*k);for(let i=k;i<n;i+=m){const j=i+m/2,x=re[j]*c-im[j]*s,y=re[j]*s+im[j]*c;re[j]=re[i]-x;im[j]=im[i]-y;re[i]+=x;im[i]+=y}}}}

describe('one note, against samples of real pianos',()=>{
  const keys=KEYS.filter((_,i)=>i%3===1);
  for(const m of keys)test(`${NAME(m)}: felt attack, a strong ground tone, a top that dies first`,()=>{
    const {ch:[x],rate}=bake('piano:'+m),f=wave(m),early=[1,2,3,4,5,6].map(k=>k*f<rate*.45?partial(x,rate,f,k,.06,.18):0),r=rise(x,rate);
    assert.ok(r>=.004&&r<=.045,`rises in ${(r*1000).toFixed(0)} ms; real ones take 4 to 41`);
    assert.ok(dB(early[0]/Math.max(...early))>-3,'the ground tone leads: '+early.map(e=>dB(e/early[0]).toFixed(0)));
    const high=[6,7,8].filter(k=>k*f<5000);for(const k of high){const a=partial(x,rate,f,k,.04,.1),b=partial(x,rate,f,k,.34,.1),c=partial(x,rate,f,1,.04,.1),d=partial(x,rate,f,1,.34,.1);assert.ok(dB(a/b)>dB(c/d)+1,`partial ${k} falls ${dB(a/b).toFixed(1)} dB in .3 s, the ground tone ${dB(c/d).toFixed(1)}`)}
    const peak=x.reduce((a,b)=>Math.max(a,Math.abs(b)),0);assert.ok(peak>.05&&peak<=1.2);assert.ok(Math.abs(x.at(-1))<.004,'it ends in silence');assert.ok(Math.abs(x[0])<.004,'and begins in it');
  });
  test('two notes of one key are never the same recording played twice as loud: near keys lend each other their sound',()=>assert.ok(KEYS.length>=16&&KEYS.every((k,i)=>!i||k-KEYS[i-1]<=4)));
  test('steady noises close without a seam',()=>{for(const name of ['pink','drops','flame','meadow'].filter(n=>NEEDS&&n)){const b=bake(name),x=b.ch[0],n=x.length;let step=0,s=0;for(let i=1;i<n;i++){const d=Math.abs(x[i]-x[i-1]);step=Math.max(step,d)}s=Math.abs(x[0]-x[n-1]);assert.ok(s<=step,`${name}: jump ${s.toFixed(4)} at the seam, ${step.toFixed(4)} elsewhere`);const e=(a,b)=>{let q=0;for(let i=a;i<b;i++)q+=x[i]**2;return Math.sqrt(q/(b-a))},w=RATE/5|0;assert.ok(Math.abs(dB(e(0,w)/e(n-w,n)))<7,name+' is as loud at its end as at its beginning')}});
});

describe('an hour of every mood',()=>{
  const HARD=new Set([1,13,25]);
  for(const mood of Object.keys(MOODS))test(mood,()=>{
    const c=new Composer(77+mood.length,mood),bars=[];while(c.time<3600)bars.push(c.next());const all=bars.flatMap(b=>b.notes).sort((a,b)=>a.at-b.at),end=bars.at(-1).at+bars.at(-1).secs,min=end/60;
    let hard=0,two=0;for(let i=0;i<all.length;i++){let mild=0;for(let j=Math.max(0,i-40);j<i;j++){const a=all[j],b=all[i],o=Math.min(a.at+a.d,b.at+b.d)-Math.max(a.at,b.at),d=Math.abs(a.m-b.m);if(o>.22){if(HARD.has(d))hard++;if(d===11||d===6||d===2&&Math.min(a.m,b.m)<54)mild++}}if(mild>1)two++}
    assert.equal(hard,0,'no two notes that rub');assert.ok(two<=12,`two sharp intervals at once ${two} times in ${all.length} notes`);
    const sig=bars.map(b=>b.notes.map(n=>n.m+'@'+Math.round(n.b*4)).sort().join()),last=new Map();let again=0;bars.forEach((b,i)=>{if(i&&b.notes.length+bars[i-1].notes.length>5){const s=sig[i-1]+'|'+sig[i];if(last.has(s)&&b.at-last.get(s)<600)again++;last.set(s,b.at)}});assert.equal(again,0,'no two bars that come again within ten minutes');
    const chords=new Map();let same=0;for(let i=3;i<bars.length;i++){const s=[0,1,2,3].map(k=>bars[i-k].chord).join();if(new Set(s.split(',')).size>1)chords.set(s,(chords.get(s)||0)+1)}for(const n of chords.values())same=Math.max(same,n);
    const gaps=[];for(let i=1;i<all.length;i++)gaps.push(all[i].at-all[i-1].at);const quiet=gaps.filter(g=>g>2.4).reduce((a,b)=>a+b,0)/end;assert.ok(quiet>.15&&quiet<.7,`nothing new for more than 2.4 s in ${Math.round(quiet*100)} % of the time`);assert.ok(Math.max(...gaps)<40,'never so long that it seems to have ended');
    const rate=all.length/min;assert.ok(rate>45&&rate<115,`${rate.toFixed(0)} notes a minute`);assert.ok(all.every(n=>n.m>=34&&n.m<=90),'nothing booms or squeaks');
    // Hands, not a machine: the same place in the bar is never struck at quite the same moment, nor as hard.
    const place=all.filter(n=>n.part==='sing'),off=place.map(n=>{const b=bars.find(a=>n.at>=a.at-.2&&n.at<a.at+a.secs+.2);return b?(n.at-b.at)/b.secs:0}).map(v=>v*16-Math.round(v*16)),spread=Math.sqrt(off.reduce((a,b)=>a+b*b,0)/off.length);assert.ok(spread>.008,'timing breathes: '+spread.toFixed(4));
    const v=all.map(n=>n.v),mean=v.reduce((a,b)=>a+b)/v.length;assert.ok(Math.sqrt(v.reduce((a,b)=>a+(b-mean)**2,0)/v.length)>.04,'soft and less soft');assert.ok(Math.max(...v)<.85,'never loud');
  });
  test('two days begin with different music, one day with the same',()=>{const one=s=>{const c=new Composer(s,'morning');return Array.from({length:12},()=>c.next().notes.map(n=>n.m).join()).join('|')};assert.equal(one(5),one(5));assert.notEqual(one(5),one(6))});
  test('the mood follows the hour and the rain',()=>assert.deepEqual([4,9,14,19,23].map(h=>moodFor(h)).concat(moodFor(14,true)),['night','morning','afternoon','evening','night','rain']));
});

describe('beside other sound',()=>{
  const M=o=>new Manners(o),spot={app:'music'},call={app:'call',call:true};
  test('nothing starts by itself',()=>{const m=M();assert.equal(m.opened(0).music,null);m.hears(null,1);assert.equal(m.opened(2).music,null)});
  test('another player starts: ours leaves, and comes back after it has been gone five seconds',()=>{const m=M();m.hears(null,0);m.music_('afternoon',1);const s=m.hears(spot,10);assert.equal(s.music,null);assert.equal(s.fade,1.2);m.hears(null,60);assert.equal(m.now(62).music,null,'the gap between two songs is not an ending');m.hears(spot,63);m.hears(null,90);assert.equal(m.now(94).music,null);assert.equal(m.now(95.1).music,'afternoon')});
  test('after half an hour it stays away',()=>{const m=M();m.hears(null,0);m.music_('afternoon',1);m.hears(spot,10);m.hears(null,2000);assert.equal(m.now(2006).music,null);assert.equal(m.now(3000).music,null)});
  test('pressing Piano here plays, says that something else plays too, and leaves it alone',()=>{const m=M();m.hears(spot,0);const s=m.music_('evening',5);assert.equal(s.beside,true);assert.equal('pause' in s,false);assert.equal(s.music,'evening');assert.equal(m.hears(spot,5.5).music,'evening','both were wanted');m.hears(null,7);assert.equal(m.now(8).music,'evening');assert.equal(m.hears(spot,90).music,null,'pressed play over there later: they win')});
  test('rain lies under their music only when asked, and lower',()=>{const m=M();m.hears(spot,0);const s=m.scene_(['rain'],1);assert.deepEqual(s.scene,['rain']);assert.equal(s.level,.5);const n=M();n.hears(null,0);n.scene_(['rain'],1);assert.equal(n.hears(spot,2).scene,null)});
  test('a call silences everything, even the ticks',()=>{const m=M();m.hears(null,0);m.music_('afternoon',1);m.scene_(['fire'],1);const s=m.hears(call,2);assert.deepEqual([s.music,s.scene,s.touch],[null,null,'none']);assert.equal(m.music_('afternoon',3).music,null)});
  test('small sounds carry no note while their music plays',()=>{const m=M();assert.equal(m.hears(spot,0).touch,'plain');assert.equal(m.hears(null,1).touch,'full')});
  test('stopped by hand stays stopped',()=>{const m=M();m.hears(null,0);m.music_('afternoon',1);m.music_(null,5);m.hears(spot,6);m.hears(null,7);assert.equal(m.now(60).music,null)});
});

describe('out of a real browser',()=>{
  let t,p;before(async()=>{t=await studio();p=await t.page('',{url:t.url+'/web/index.html',init:asWindow('normal')});
    await p.eval(`(async()=>{const {Kit,Engine,MOODS,PLACES,NEEDS,placesFor}=await import('/web/sound.js'),place=(...n)=>({kinds:Object.keys(placesFor(n)),run:e=>e.scene(placesFor(n),2,0)}),mix=(...n)=>({kinds:['music',...Object.keys(placesFor(n))],run:e=>{e.scene(placesFor(n),2,0);e.play('evening',0)}});
      const CASES={...Object.fromEntries(Object.keys(MOODS).map(m=>['piano-'+m,{kinds:['music'],run:e=>e.play(m,0)}])),...Object.fromEntries(Object.keys(PLACES).map(p=>[p,place(p)])),cosy:mix('rain','fire'),all:mix('rain','waves','fire','night'),nothing:{kinds:[],run(){}}},kits={},b64=c=>{const u=new Uint8Array(c.buffer,c.byteOffset,c.byteLength);let s='';for(let i=0;i<u.length;i+=32768)s+=String.fromCharCode(...u.subarray(i,i+32768));return btoa(s)};
      window.render=async(name,secs,{lite=false,seed=7}={})=>{const c=CASES[name],kit=kits[lite]??=new Kit(48000,{lite});await kit.need([...new Set(c.kinds.flatMap(k=>NEEDS[k]))]);const o=new OfflineAudioContext(2,secs*48000,48000),e=new Engine(o,kit,{seed,wind:300});e.volume(1,.001);c.run(e);e.fill(secs);const b=await o.startRendering();return{L:b64(b.getChannelData(0)),R:b64(b.getChannelData(1)),mb:kit.bytes/1e6}}})()`)});after(()=>t.close());
  const listen=async(name,secs,o={})=>{const m=await p.eval(`render(${JSON.stringify(name)},${secs},${JSON.stringify(o)})`),f=k=>{const b=Buffer.from(m[k],'base64');return new Float32Array(b.buffer.slice(b.byteOffset,b.byteOffset+b.length))};return{...m,L:f('L'),R:f('R')}};
  const peak=x=>{let p=0;for(const v of x)p=Math.max(p,Math.abs(v));return dB(p)};
  /** A click is one sample that jumps where its neighbours do not. */
  const clicks=x=>{let n=0;for(let i=64;i<x.length-64;i++){const d=Math.abs(x[i]-2*x[i-1]+x[i-2]);if(d>.05){let q=0;for(let j=-60;j<60;j++)if(Math.abs(j)>3)q+=Math.abs(x[i+j]-2*x[i+j-1]+x[i+j-2]);if(d>40*q/113)n++}}return n};
  // Twenty seconds each: longer than the longest loop (pink, drops and flame last 16.4 s, the meadow too), so every seam is in it.
  for(const name of [...Object.keys(MOODS).map(m=>'piano-'+m),...Object.keys(PLACES),'cosy'])test(name+' is soft, warm and clean',async()=>{
    const a=await listen(name,20),l=loudness(a.L,a.R),o=octaves(a.L),top=Math.max(...Object.values(o));assert.ok(l>-26&&l<-18,`${l.toFixed(1)} LUFS`);assert.ok(peak(a.L)<-3&&peak(a.R)<-3,'peak '+peak(a.L).toFixed(1));
    assert.ok(o[8000]<top-18,'no hiss: '+JSON.stringify(Object.fromEntries(Object.entries(o).map(([f,e])=>[f,Math.round(e-top)]))));if(name.startsWith('piano'))assert.ok(o[4000]<top-20&&o[125]>top-12,'warm, not glassy: '+JSON.stringify(Object.fromEntries(Object.entries(o).map(([f,e])=>[f,Math.round(e-top)]))));
    assert.equal(clicks(a.L)+clicks(a.R),0,'no clicks');let dc=0;for(const v of a.L)dc+=v;assert.ok(Math.abs(dc/a.L.length)<.002,'centred');
  });
  test('two evenings never sound the same',async()=>{for(const name of ['piano-evening','rain','waves','fire','night']){const a=await listen(name,6,{seed:11}),b=await listen(name,6,{seed:12});let ab=0,aa=0,bb=0;for(let i=0;i<a.L.length;i++){ab+=a.L[i]*b.L[i];aa+=a.L[i]**2;bb+=b.L[i]**2}assert.ok(Math.abs(ab/Math.sqrt(aa*bb))<.4,`${name}: ${(ab/Math.sqrt(aa*bb)).toFixed(2)}`)}});
  test('a note rings on in the room after the key has come up',async()=>{const k=await p.eval(`(async()=>{const {Kit,Engine,NEEDS}=await import('/web/sound.js'),kit=new Kit(48000);await kit.need(NEEDS.music);const o=new OfflineAudioContext(2,48000*5,48000),e=new Engine(o,kit,{seed:3});e.volume(1,.001);e.rooms();for(const q of [e.music.gain,e.musicRoom.gain])q.value=1;e.key({m:60,v:.5,at:.1,d:1.2});const b=(await o.startRendering()).getChannelData(0),rms=(a,z)=>{let s=0;for(let i=a*48000|0;i<z*48000;i++)s+=b[i]**2;return 10*Math.log10(s/((z-a)*48000)+1e-12)};return[rms(.15,.5),rms(1,1.25),rms(2.4,2.8),rms(4,4.6)]})()`);assert.ok(k[0]-k[1]>2&&k[0]-k[1]<16,'it fades while it is held: '+k.map(v=>v.toFixed(0)));assert.ok(k[1]-k[2]>6&&k[1]-k[2]<44,'the room carries it a little: '+k.map(v=>v.toFixed(0)));assert.ok(k[3]<k[0]-40,'and then it is still: '+k.map(v=>v.toFixed(0)))});
  test('everything at once stays under the ceiling',async()=>{const a=await listen('all',10);assert.ok(peak(a.L)<=-2.9&&peak(a.R)<=-2.9,'peak '+peak(a.L).toFixed(1));assert.ok(loudness(a.L,a.R)<-17)});
  test('a place has its own loudness',async()=>{const q=await p.eval(`import('/web/sound.js').then(({placesFor:f})=>[f(['rain']),f({rain:.5}),f({rain:0}),f({rain:.4,fire:1,nonsense:1}),f(null)])`);assert.deepEqual(q,[{rain:1},{rain:.5},{},{rain:.4*.82,fire:.82},{}])});
  test('nothing chosen is nothing at all',async()=>{const a=await listen('nothing',3);assert.ok(peak(a.L)<-90)});
  test('a small laptop gets a lighter kitchen',async()=>{const a=await listen('piano-evening',8,{lite:true}),b=await p.eval('render("piano-evening",8)');assert.ok(a.mb<b.mb*.75,`${a.mb.toFixed(0)} MB instead of ${b.mb.toFixed(0)}`)});
  test('the player starts, tells of its notes, fades in time, rests and gives back',async()=>{
    const got=await p.eval(`(async()=>{const {Player,placesFor}=await import('/web/sound.js'),s=new Player({volume:.5,seed:4});let made=0;const old=Worker;globalThis.Worker=class extends old{constructor(...a){super(...a);made++}};
      const wait=n=>new Promise(r=>setTimeout(r,n)),notes=[];let over=0;s.notes(n=>notes.push(n));s.events(e=>{if(e.kind==='over')over++});await s.follow({music:'morning',scene:placesFor({rain:.7}),level:1,touch:'full',fade:.3});let loud=0;for(let i=0;i<60&&(loud<.02||!notes.length);i++){await wait(100);loud=Math.max(loud,s.heard('piano')+s.heard('rain'))}const n=notes.length,secs=notes[0]?.secs>0;
      await s.rest({music:'night',musicLevel:.3,scene:{wind:.2},breath:1},.5);const kept=[s.playing,s.places];await s.rest(null);
      s.until(3);await wait(1500);const low=s.engine.duck.gain.value;for(let i=0;i<60&&!over;i++)await wait(100);const ended=[s.playing,s.places,s.left()];await wait(2800);const back=s.engine.duck.gain.value;
      await s.rest({music:'evening',musicLevel:.3,scene:{wind:.2},breath:1},.5);const during=s.playing;await s.rest(null);const later=s.playing;
      await s.follow({music:'morning',scene:null,level:1,touch:'none',fade:1.2});await s.follow({music:null,scene:null,level:1,touch:'none',fade:1.2});const t0=s.ctx.currentTime;let quiet=99;for(let i=0;i<200&&quiet===99;i++){await wait(50);const h=s.engine.heard();if(h.low+h.mid+h.high<.05)quiet=s.ctx.currentTime-t0}await s.stop(.5);s.end();return{made,loud,n,secs,kept,low,over,ended,back,during,later,quiet}})()`);
    assert.ok(got.made>=1,'worker files start under the content policy of the page');assert.ok(got.loud>.02,'heard: '+got.loud);assert.ok(got.n>=1&&got.secs,'the picture is told about notes');assert.deepEqual(got.kept,['morning','{"rain":0.7}'],'a session leaves alone what somebody has chosen');assert.ok(got.low<.2,'it goes out slowly: '+got.low);assert.equal(got.over,1);assert.deepEqual(got.ended,[null,'{}',0]);assert.ok(got.back>.8,'and the next time it is loud again: '+got.back);assert.equal(got.during,'evening');assert.equal(got.later,null);assert.ok(got.quiet<6,'a fade leaves nothing after '+got.quiet.toFixed(1)+' s');
    const bad=p.errors.filter(e=>/sound|worker|Content Security/i.test(e));assert.deepEqual(bad,[]);
  });
  test('the page loads nothing from outside',()=>{for(const f of ['sound.js','sound.worker.js','gust.js'])assert.ok(!/https?:\/\//.test(fs.readFileSync(new URL('../web/'+f,import.meta.url),'utf8')),f)});
});
