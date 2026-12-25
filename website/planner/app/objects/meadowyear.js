// The year as a strip of real meadow: every day a stem with its seed head, rooted in turf that lies on the card. The pointer is the wind.
import {PI,TAU,mix,clamp,smooth,seeded,blend,blendHex,soft} from './draw.js';
import {turf,tufts,seasons,OVER,SIDE} from './turf.js';
import {balloon,TALL} from './balloons.js';
/** The colours of the lenses, from little to much. By day the ripest is the deepest, by night the brightest. */
export const TONES={
  did:{day:['#dfcc80','#e6c051','#dea136','#cd7f25','#ad5a1c'],night:['#77705a','#9c8850','#c4a04a','#e8bc55','#ffe092']},
  mood:{day:['#6d86ad','#9fa6d8','#e6b450','#ee8263','#e0577f'],night:['#7f9ac6','#a9b0e6','#f0c25e','#f79274','#f06d92']},
  sleep:{day:['#cdbfe2','#ada5e0','#868bd8','#5c67c2','#39449a'],night:['#5d5a7a','#7c78ae','#9c9fe0','#bcc0f8','#e6e8ff']},
  habits:{day:['#c6da9c','#9fc877','#6cab55','#3f8a4a','#1f6444'],night:['#566a50','#739558','#93c46a','#b2e480','#d8fca8']},
  focus:{day:['#b2dcdb','#82c4c9','#48a3b0','#278095','#195a70'],night:['#4c6973','#5f95a1','#73c0ca','#93e4e8','#cafcfb']},
};
/** A day without a word about it. */
export const NONE={day:'#b9ad8d',night:'#5f6b74'};
const sheet=(w,h)=>{const c=document.createElement('canvas');c.width=Math.max(1,Math.ceil(w));c.height=Math.max(1,Math.ceil(h));return c},lit=(c,k)=>blendHex(c,'#fffaea',k),deep=(c,k,night)=>blendHex(c,night?'#0b1230':'#40260f',k);

// ---- the seed heads. Each stands on 0,0 and is about 150 high; the light comes from the upper left
const WIDE=120,HIGH=224,FOOT=212,LONG=[138,128,176,104,168],REACH=[166,146,174,100,186];
const HEADS=[
  /** An ear of wheat: two rows of full grains and long awns. */
  (g,c,r,night)=>{
    g.lineCap='round';g.strokeStyle=deep(c,.12,night);g.lineWidth=3;g.beginPath();g.moveTo(0,3);g.lineTo(0,-16);g.stroke();for(let j=0;j<11;j++)for(const s of [-1,1]){const y=-12-j*10.6,k=1-j*.035;g.strokeStyle=blend(lit(c,.34),c,r()*.5,.78);g.lineWidth=1.25;g.beginPath();g.moveTo(s*5*k,y-6);g.quadraticCurveTo(s*(9+6*k),y-34,s*(13+9*k+r()*4),y-62-r()*14);g.stroke()}
    const grain=(x,y,a,k,m)=>{g.save();g.translate(x,y);g.rotate(a);g.scale(k,k);const q=g.createLinearGradient(-6,-9,6,7);q.addColorStop(0,lit(c,.52+m));q.addColorStop(.42,lit(c,.08));q.addColorStop(1,deep(c,.40,night));g.fillStyle=q;g.beginPath();g.moveTo(0,9);g.bezierCurveTo(-8.4,4,-6.6,-8,0,-13.5);g.bezierCurveTo(6.6,-8,8.4,4,0,9);g.fill();g.strokeStyle=deep(c,.34,night)+'66';g.lineWidth=.8;g.beginPath();g.moveTo(0,8);g.quadraticCurveTo(1.6,-2,0,-12);g.stroke();g.restore()};
    for(let j=0;j<11;j++){const y=-10-j*10.6,k=1.04-j*.034;grain(6.8*k,y-4,.42,k,-.12);grain(-6.8*k,y,-.42,k,.04);if(j%2===0)grain(0,y-3,0,k*.92,.10)}grain(0,-128,0,.74,.08)},
  /** A bulrush: the brown velvet stick with its dry point. */
  (g,c,r,night)=>{
    const st=g.createLinearGradient(-3,0,3,0);st.addColorStop(0,lit(c,.3));st.addColorStop(1,deep(c,.35,night));g.fillStyle=st;g.beginPath();g.moveTo(-2.4,2);g.lineTo(-1.6,-24);g.lineTo(1.6,-24);g.lineTo(2.4,2);g.fill();g.beginPath();g.moveTo(-2.1,-106);g.lineTo(-.5,-146);g.lineTo(.5,-146);g.lineTo(2.1,-106);g.fill();
    const q=g.createLinearGradient(-11,0,11,0);q.addColorStop(0,deep(c,.18,night));q.addColorStop(.28,lit(c,.42));q.addColorStop(.55,c);q.addColorStop(1,deep(c,.52,night));g.fillStyle=q;g.beginPath();g.roundRect(-10.5,-112,21,92,10);g.fill();
    for(let n=0;n<240;n++){const u=r()*2-1,y=-28-r()*76;g.fillStyle=r()<.5?blend(lit(c,.6),c,r(),.42*(1-u*.7)):blend(deep(c,.5,night),c,r(),.40);g.fillRect(u*9.4,y,1.1,1.9)}},
  /** A plume of reed, all fine hair, that hangs a little to one side. */
  (g,c,r,night)=>{
    const at=t=>[2+16*t*t,-172*t+6*t*t];g.lineCap='round';g.strokeStyle=deep(c,.2,night);g.lineWidth=2.2;g.beginPath();g.moveTo(0,2);g.quadraticCurveTo(2,-90,18,-166);g.stroke();
    for(let n=0;n<210;n++){const t=.10+.88*Math.pow(r(),.86),s=r()<.40?-1:1,[x,y]=at(t),l=(11+42*(1-t)*Math.min(1,t*3.4))*(.62+.5*r()),up=.28+.42*r(),X=x+s*l*(.42+.3*r()),Y=y-l*up+l*.30;g.strokeStyle=blend(s<0?lit(c,.46):c,s<0?c:deep(c,.32,night),r()*.8,.62);g.lineWidth=1.5-t*.5;g.beginPath();g.moveTo(x,y);g.quadraticCurveTo(x+s*l*.30,y-l*.62,X,Y);g.stroke()}},
  /** A hare's tail: soft and round. */
  (g,c,r,night)=>{
    g.strokeStyle=deep(c,.12,night);g.lineWidth=3;g.beginPath();g.moveTo(0,3);g.lineTo(0,-20);g.stroke();const q=g.createRadialGradient(-7,-66,3,1,-52,44);q.addColorStop(0,lit(c,.62));q.addColorStop(.5,c);q.addColorStop(1,deep(c,.30,night));g.fillStyle=q;g.beginPath();g.moveTo(0,-14);g.bezierCurveTo(-23,-20,-22,-72,0,-92);g.bezierCurveTo(22,-72,23,-20,0,-14);g.fill();g.lineCap='round';
    for(let n=0;n<430;n++){const a=r()*TAU,d=Math.sqrt(r()),x=Math.cos(a)*16*d,y=-52+Math.sin(a)*34*d,l=9+11*r(),o=Math.atan2(y+34,x*1.7),m=(x+y*.35+18)/40;g.strokeStyle=m<.1+r()*.5?blend(lit(c,.66),c,r()*.6,.62):blend(c,deep(c,.34,night),r(),.52);g.lineWidth=1;g.beginPath();g.moveTo(x,y);g.quadraticCurveTo(x+Math.cos(o)*l*.6,y+Math.sin(o)*l*.4-l*.3,x+Math.cos(o)*l*.75,y+Math.sin(o)*l*.5-l*.72);g.stroke()}},
  /** Quaking oats: thin twigs with small hanging lanterns. */
  (g,c,r,night)=>{
    g.lineCap='round';const drop=(x,y,a,k)=>{g.save();g.translate(x,y);g.rotate(a);g.scale(k,k);const q=g.createLinearGradient(-6,0,6,16);q.addColorStop(0,lit(c,.5));q.addColorStop(.5,c);q.addColorStop(1,deep(c,.36,night));g.fillStyle=q;g.beginPath();g.moveTo(0,-1);g.bezierCurveTo(-9.5,4,-8,16,0,22);g.bezierCurveTo(8,16,9.5,4,0,-1);g.fill();g.strokeStyle=lit(c,.7)+'99';g.lineWidth=1;g.beginPath();for(const y of [6,11,16]){g.moveTo(-4.6,y-1);g.quadraticCurveTo(0,y+2.4,4.6,y-1)}g.stroke();g.restore()};
    g.strokeStyle=deep(c,.16,night);g.lineWidth=1.7;g.beginPath();g.moveTo(0,2);g.quadraticCurveTo(-1,-80,5,-160);g.stroke();
    const all=[];for(let j=0;j<10;j++){const y=-22-j*14,s=j%2?1:-1,l=(39-j*2.5)*(.8+.3*r()),x=j*.5,X=x+s*l,Y=y-l*.42+7*r();g.strokeStyle=blend(deep(c,.1,night),c,.4,.95);g.lineWidth=1.05;g.beginPath();g.moveTo(x,y);g.quadraticCurveTo(x+s*l*.55,y-l*.86,X,Y);g.stroke();all.push([X,Y,s*.16,1.02-j*.045]);if(j<7)all.push([x+s*l*.50,y-l*.44,s*.1,.80-j*.03])}all.push([5,-168,0,.72]);for(const a of all)drop(...a)},
];
const bare=(g,c,r,night)=>{const q=g.createLinearGradient(-4,0,4,0);q.addColorStop(0,lit(c,.4));q.addColorStop(1,deep(c,.22,night));g.fillStyle=q;for(let j=0;j<7;j++){const s=j%2?1:-1;g.save();g.translate(s*2.4,-8-j*10);g.rotate(s*.24);g.beginPath();g.ellipse(0,-6,2.7,9,0,0,TAU);g.fill();g.restore()}};
const painted=new Map;
/** All heads of one lens on one sheet, once large and once small, so that a far one stays clean. A column for a kind, a row for a tone, the first for nothing. */
function headsOf(lens,night,z){
  const key=[lens,night,z].join();if(painted.has(key))return painted.get(key);const tones=[NONE[night?'night':'day'],...TONES[lens][night?'night':'day']];
  const one=k=>{const c=sheet(WIDE*HEADS.length*k,HIGH*tones.length*k),g=c.getContext('2d');tones.forEach((tone,row)=>HEADS.forEach((draw,col)=>{g.save();g.scale(k,k);g.beginPath();g.rect(col*WIDE,row*HIGH,WIDE,HIGH);g.clip();g.translate(col*WIDE+WIDE/2-(col===2?8:0),row*HIGH+FOOT);(row?draw:bare)(g,tone,seeded(col*31+7),night);g.restore()}));return{c,k}};
  const out={big:one(Math.min(1.7,.84*z)),small:one(Math.min(1.5,.38*z))};painted.set(key,out);return out;
}
/** A small flower seen a little from above: 'birthday' coral, 'holiday' cornflower blue, 'entry' buttercup. R is its half width. */
export function flower(g,R,kind,seed=1){
  const r=seeded(seed*17+3),petal=(n,L,W,c1,c2,c3,notch,turn=0,flat=.80)=>{for(let j=0;j<n;j++){const a=j*TAU/n+turn+(r()-.5)*.10,l=L*(.93+.12*r());g.save();g.scale(1,flat);g.rotate(a);const q=g.createLinearGradient(0,0,0,-l);q.addColorStop(0,c1);q.addColorStop(.42,c2);q.addColorStop(1,c3);g.fillStyle=q;g.beginPath();g.moveTo(0,0);g.bezierCurveTo(-W*.9,-l*.34,-W*1.12,-l*.86,-W*.46,-l);g.quadraticCurveTo(0,-l*(1-notch),W*.46,-l);g.bezierCurveTo(W*1.12,-l*.86,W*.9,-l*.34,0,0);g.fill();g.strokeStyle='#ffffff3d';g.lineWidth=R*.022;g.beginPath();g.moveTo(0,-l*.25);g.lineTo(0,-l*.86);g.moveTo(-W*.3,-l*.4);g.lineTo(-W*.4,-l*.84);g.stroke();g.restore()}};
  const eye=(k,c1,c2,dots)=>{const q=g.createRadialGradient(-R*k*.3,-R*k*.35,0,0,0,R*k);q.addColorStop(0,c1);q.addColorStop(1,c2);g.fillStyle=q;g.beginPath();g.ellipse(0,0,R*k,R*k*.82,0,0,TAU);g.fill();for(let n=0;n<dots;n++){const a=n*2.4,d=R*k*.86*Math.sqrt((n+.5)/dots);g.fillStyle=n%2?'#fff3b8':'#b9730f';g.beginPath();g.arc(Math.cos(a)*d,Math.sin(a)*d*.82,R*.034,0,TAU);g.fill()}};
  if(kind==='birthday'){petal(8,R,R*.37,'#a8234f','#ee5f7d','#ffb3b4',.10,.2);eye(.25,'#ffe27a','#e39a1f',16)}
  else if(kind==='holiday'){petal(11,R,R*.24,'#27368f','#3e66d8','#93b4ff',.26,.1);petal(9,R*.62,R*.17,'#2d2a86','#5a5fd6','#a99bf2',.2,.4);eye(.17,'#8a6be0','#3a2a86',9)}
  else{petal(5,R*.94,R*.52,'#c98a10','#f5c02e','#ffe88a',.03,.3);eye(.22,'#fff0a0','#cf8f16',12)}
}
const blooms=new Map;
/** The same flower painted once, in two sizes and three slightly different ones, for the field where many stand. */
function bloom(kind,n,small,z){const key=[kind,n%3,small,z].join();let c=blooms.get(key);if(!c){const R=(small?15:40)*Math.min(2,z);c=sheet(R*2.2,R*2.2);const g=c.getContext('2d');g.translate(R*1.1,R*1.1);flower(g,R,kind,n%3);blooms.set(key,c)}return c}

const glows=new Map;
/** A round light, painted once: from the middle outwards, softer and softer. */
function glow(c){let s=glows.get(c);if(!s){s=sheet(192,192);const g=s.getContext('2d'),q=g.createRadialGradient(96,96,0,96,96,96);for(let n=0;n<=12;n++)q.addColorStop(n/12,blend(c,c,0,Math.pow(1-n/12,2.2)));g.fillStyle=q;g.fillRect(0,0,192,192);glows.set(c,s)}return s}
const shine=(g,x,y,rx,ry,c,o)=>{const a=g.globalAlpha;g.globalAlpha=a*clamp(o);g.drawImage(glow(c),x-rx,y-ry,rx*2,ry*2);g.globalAlpha=a};

/** S.days: 365 or 366 of {v: 0..1 how tall, tone: -1..4, flower: '' 'birthday' 'holiday', ahead}, S.lens: a name in TONES, S.today: the day or -1,
    S.ships: the goals that sailed, {id, day, cloth}. Each flies over its day.
    S.top(), S.foot(): pixels at the top and at the bottom that belong to words, S.inset(): pixels at the right that a card takes, S.night, S.lat: the latitude of the place, S.motion.
    month(first, days) spreads a month over the whole width, month() shows all. hot: the day under the hand, hold(n) marks one, pick(n) also plucks it. */
export function meadowyear(S){
  const N=S.days.length,r=seeded(2026),F=()=>new Float32Array(N),a=F(),v=F(),b=F(),u=F(),H=F(),V=F(),z=F(),lean=F(),nod=F(),off=F(),turn=F(),x=F(),y=F(),X=F(),Y=F(),T=F(),W=F(),K=F(),inn=F(),see=F(),tone=new Int8Array(N).fill(-1),kind=new Uint8Array(N),skin=Array(N).fill(S.lens),C=96,wind=new Float32Array(C),next=new Float32Array(C),LAYERS=6,layer=Array.from({length:LAYERS},()=>[]);
  for(let n=0;n<N;n++){z[n]=S.days[n].flower||n===S.today?.80+.18*r():clamp(((n*.618034+.13)%1)+(r()-.5)*.10);lean[n]=-.035+.21*r()*r()+(r()-.5)*.12;if(n===S.today)lean[n]=.03;lean[n]-=.16*Math.pow(clamp(n/N*2-1,0,1),3);off[n]=r()-.5;turn[n]=r()*TAU;kind[n]=(Math.sin(n*.057+1)*1.3+Math.sin(n*.021+4)*1.2+2.4+(r()-.5)*2.6+5)%5;tone[n]=S.days[n].tone;inn[n]=1;nod[n]=(lean[n]<-.02?-1:1)*(.06+.20*r())*[1,.15,.7,.45,1.1][kind[n]]}
  [...z.keys()].sort((p,q)=>z[p]-z[q]).forEach(n=>layer[Math.min(LAYERS-1,z[n]*LAYERS|0)].push(n));
  const weeds=Array.from({length:LAYERS},(_,l)=>Array.from({length:Math.round(24+6*l)},(_,j)=>({p:(j+r())/(24+6*l),z:(l+r())/LAYERS,k:r()*6|0,s:.55+.55*r(),f:r()<.5?-1:1,t:r()*TAU})).sort((a,b)=>a.z-b.z));
  let hot=-1,held=-1,open=null,span=[.5/N,1/N],spd=[0,0],inset=0,insetv=0,grow=0,sweep=2,last=null,hand=null,size=[1,1],floor=null,under=null,fade=1,still=0,due='',tuft=null,made='',months=null,Z=1,far=0,G=1,D=1,soil=20,X0=0,X1=1,tall=1,q=0,big=null,small=null,worn='',brush=null;const dyes=new Map,fleet=new Map;const air=[],seeds=[],wings=['#fbe9a0','#ffffff'].map((c,j)=>({c,x:-1,y:0,v:0,w:0,to:-1,sit:0,rest:1+j*4,f:j*2,a:0,k:1-.14*j}));
  const goal=()=>open?[(.5-open[0])/open[1],1/open[1]]:[.5/N,1/N],px=(n,k=z[n])=>{const m=X0+(span[0]+span[1]*n+off[n]*span[1]*.5*(1-q))*(X1-X0);return mix((X0+X1)/2,m,mix(mix(.955,1,k),1,q))},blow=(p,t)=>{const i=clamp(p)*(C-1),j=i|0;return mix(wind[j],wind[Math.min(C-1,j+1)],i-j)+.020+.105*Math.pow(Math.max(0,Math.sin(p*5.4-t*.72)+.42*Math.sin(p*11-t*1.3+1)),1.6)*(.65+.35*Math.sin(t*.11))};
  /** Where everything stands at this moment. */
  function place(w,h){
    size=[w,h];const pad=w<700?26:44;far=h*.5;D=clamp((h-S.top()-S.foot())*.20,34,92);soil=Math.round(clamp((h-S.top()-S.foot())*.078,18,40));G=h-S.foot()-soil-10;X0=pad;X1=Math.max(X0+120,w-pad-inset);q=clamp((span[1]-1/N)/(1/31-1/N));tall=Math.max(60,G-S.top()-mix(26,58,q));
    const gap=(X1-X0)*span[1],year=.34*clamp((X1-X0)/N/3.9,.55,1.25),month=.88*clamp((X1-X0)/31/45,.34,1.1);
    for(let n=0;n<N;n++){const d=S.days[n],k=mix(z[n],.62+.38*z[n],q),s=mix(.60,1,k),on=n===hot||n===held;x[n]=px(n);y[n]=G-5-(D-9)*(1-k);const all=H[n]*tall*(d.ahead&&!d.flower?mix(.56,.95,q)*(.8+.4*z[n]):s),A=lean[n]*mix(1,.7,q)+a[n];K[n]=mix(year,month,q)*s*(.70+.30*d.v)*(on?1.12:1)*(.12+.88*smooth(H[n]/Math.max(.05,d.v)));const l=d.flower?all:d.ahead?all:Math.max(all*.46,all-(tone[n]<0?80:REACH[kind[n]])*K[n]*.86);W[n]=mix(1.35*clamp(gap/3.9,.7,1.25),2.9*clamp(gap/45,.45,1.1),q)*s;X[n]=x[n]+l*A*(1-A*A*.16);Y[n]=y[n]-l*(1-.42*A*A);T[n]=A*1.18+lean[n]*.7+nod[n]*d.v+b[n];see[n]=inn[n]*(q>0?clamp((x[n]-X0+12)/16)*clamp((X1+12-x[n])/16):1)}
  }
  /** Two butterflies. They look for a flower or a tall head, sit there for a while, and leave when the hand or the wind comes near. */
  function flit(dt,t,w){
    for(const m of wings){
      if(m.x<0&&X1>2){m.x=mix(X0,X1,r());m.y=G-tall*(.5+.4*r())}const there=n=>n>=0&&n<N&&inn[n]>.8&&X[n]>X0-10&&X[n]<X1+10&&(S.days[n].flower||S.days[n].v>.5)&&H[n]>.2,tip=n=>{const l=S.days[n].flower?mix(5,12,q):LONG[kind[n]]*K[n]*.72;return[X[n]+Math.sin(T[n])*l,Y[n]-Math.cos(T[n])*l]};
      const fright=hand&&Math.hypot(hand[0]-m.x,hand[1]-m.y)<64;if(m.sit>0){m.sit-=dt;if(!there(m.to)||fright||m.sit<=0||Math.abs(v[m.to])>1.5){m.sit=0;m.to=-1;m.rest=1.2+2.5*r();m.w=-70;m.v=(r()-.5)*90}else{[m.x,m.y]=tip(m.to);m.v=m.w=0;m.f+=dt*(1.3+Math.sin(t*.7+m.k*9));continue}}
      m.rest-=dt;if(m.rest<=0&&!there(m.to)){for(let k=0;k<26;k++){const n=open?open[0]+(r()*open[1]|0):r()*N|0;if(there(n)&&(S.days[n].flower||r()<.12)&&Math.abs(X[n]-m.x)<w*.45){m.to=n;break}}if(m.to<0)m.rest=1}
      const [gx,gy]=there(m.to)?tip(m.to):[clamp(m.x+Math.sin(t*.35+m.k*20)*160,X0+20,X1-20),G-tall*(.66+.16*Math.sin(t*.27+m.k*7))],dx=gx-m.x,dy=gy-m.y,d=Math.hypot(dx,dy)||1,s=Math.min(78,18+d*.9);m.v+=((dx/d)*s-m.v)*dt*2.2+(Math.sin(t*3.1+m.k*11)*150+blow(clamp((m.x-X0)/(X1-X0)),t)*160)*dt;m.w+=((dy/d)*s-m.w)*dt*2.2+Math.sin(t*5.3+m.k*17)*230*dt;if(fright){m.v+=Math.sign(m.x-hand[0]||1)*420*dt;m.w-=330*dt}
      m.x+=m.v*dt;m.y=clamp(m.y+m.w*dt,S.top()+6,G-30);m.f+=dt*(17+4*Math.sin(t*2+m.k));m.a+=(clamp(m.v/90,-.6,.6)-m.a)*dt*4;if(there(m.to)&&d<5)m.sit=5+7*r()}
  }
  const wing=(g,m)=>{const open_=Math.abs(Math.cos(m.f)),R=mix(8,12.5,q)*m.k;g.save();g.translate(m.x,m.y);g.rotate(m.a+.25);for(const s of [-1,1]){g.save();g.scale(s*(.36+.64*open_),1);const c=g.createRadialGradient(0,0,0,0,0,R*1.35);c.addColorStop(0,blendHex(m.c,'#b98f2e',.34));c.addColorStop(.5,m.c);c.addColorStop(1,blendHex(m.c,'#c9a13a',s<0?.16:.36));g.fillStyle=c;g.beginPath();g.moveTo(0,-R*.1);g.bezierCurveTo(R*.3,-R*1.15,R*1.25,-R*1.2,R*1.18,-R*.55);g.bezierCurveTo(R*1.1,-R*.1,R*.5,R*.04,0,R*.06);g.fill();g.beginPath();g.moveTo(0,0);g.bezierCurveTo(R*.6,0,R*1.02,R*.32,R*.78,R*.78);g.bezierCurveTo(R*.5,R*1.05,R*.12,R*.6,0,R*.22);g.fill();g.fillStyle='#6b4a1a66';g.beginPath();g.arc(R*.74,-R*.52,R*.10,0,TAU);g.fill();g.restore()}g.strokeStyle='#7a6444';g.lineCap='round';g.lineWidth=R*.15;g.beginPath();g.moveTo(0,-R*.30);g.lineTo(0,R*.42);g.stroke();g.lineWidth=.5;g.beginPath();g.moveTo(0,-R*.34);g.quadraticCurveTo(-R*.1,-R*.7,-R*.28,-R*.85);g.moveTo(0,-R*.34);g.quadraticCurveTo(R*.1,-R*.7,R*.28,-R*.85);g.stroke();g.restore()};
  const near=(p,o)=>{if(o<S.top()-6||o>G+soil+6)return-1;let best=-1,m=1e9;const lo=open?open[0]:0,hi=open?open[0]+open[1]:N;for(let n=lo;n<hi;n++){const t=clamp((y[n]-o)/Math.max(1,y[n]-Y[n])),w=x[n]+(X[n]-x[n])*t*t,up=Math.max(0,Y[n]-LONG[kind[n]]*K[n]-o),e=Math.abs(p-w)+up*(open?.02:.30)+(1-z[n])*(open?0:3.2);if(e<m){m=e;best=n}}return m<(open?1e8:46)?best:-1};
  const kick=(n,f)=>{v[n]+=f;u[n]-=f*.4};
  const stem=(g,n)=>{const w=W[n],cx=x[n]+(X[n]-x[n])*.13,cy=mix(y[n],Y[n],.58);g.moveTo(x[n]-w,y[n]);g.quadraticCurveTo(cx-w*.8,cy,X[n]-w*.42,Y[n]);g.lineTo(X[n]+w*.42,Y[n]);g.quadraticCurveTo(cx+w*.8,cy,x[n]+w,y[n])};
  const blade=(g,n,f,s,l)=>{const cx=x[n]+(X[n]-x[n])*.13,cy=mix(y[n],Y[n],.58),e=1-f,p=e*e*x[n]+2*e*f*cx+f*f*X[n],o=e*e*y[n]+2*e*f*cy+f*f*Y[n],w=Math.max(1.5,W[n]*1.7),k=a[n]*l*.8,c=.55+.28*Math.sin(turn[n]*3),A=p+s*l*.17+k*.35,B=o-l*.66,E=p+s*l*(.34+.40*c)+k,Q=o-l*(1.02-.34*c);g.moveTo(p,o+w);g.quadraticCurveTo(A-s*w*.9,B,E,Q);g.quadraticCurveTo(A+s*w*1.1,B+w*1.2,p,o-w*.6)};
  const sprout=(g,n)=>{const l=Math.max(2,y[n]-Y[n]),w=W[n]*1.15,k=a[n]*l*1.4;for(const [s,m] of [[-1,.86],[1,1]]){const E=x[n]+s*l*mix(.24,.36,q)+k,Q=y[n]-l*m;g.moveTo(x[n]-w,y[n]);g.quadraticCurveTo(x[n]+s*l*.02-w*.6,y[n]-l*.7,E,Q);g.quadraticCurveTo(x[n]+s*l*.10+w*1.2,y[n]-l*.44,x[n]+w,y[n])}};
  let heads='',held_=null;const headsFor=lens=>{if(lens!==heads){heads=lens;const A=headsOf(lens,!!S.night,Z);held_=mix(.34,.88,q)>.46?A.big:A.small}return held_};
  function top(g,n,k=1){const d=S.days[n];if(d.flower){const R=mix(10.5,27,q)*mix(.8,1,z[n])*clamp((X1-X0)/N/3.9,.62,1.25)*k*clamp(H[n]*3);g.setTransform(Z,0,0,Z,Z*X[n],Z*Y[n]);g.rotate(T[n]*.8);g.drawImage(bloom(d.flower,n,R<18,Z),-R*1.1,-R*1.1,R*2.2,R*2.2);return}
    if(d.ahead)return;const P=headsFor(skin[n]),c=Math.cos(T[n])*K[n]*k*Z,s=Math.sin(T[n])*K[n]*k*Z,w=WIDE*P.k,h=HIGH*P.k,i=kind[n];g.setTransform(c,s,-s,c,Z*X[n],Z*Y[n]);g.drawImage(P.c,i*w,(tone[n]+1)*h,w,h,-WIDE/2+(i===2?8:0),-FOOT,WIDE,HIGH)}
  const paint1=(n,night)=>{const l=TONES[skin[n]][night?'night':'day'];return tone[n]<0?NONE[night?'night':'day']:l[tone[n]]};
  return{
    days:S.days,ships:()=>[...fleet.values()].map(b=>({day:b.day,x:b.x,R:b.R,top:b.y-TALL*b.R})),get hot(){return hot},get held(){return held},get open(){return open},get wide(){return q},get box(){return[X0,X1,G+soil]},get season(){return months},
    /** The stem of a day on the card: where it is rooted, where its head begins. */
    at:n=>({x:x[n],y:y[n],X:X[n],Y:Y[n],tone:tone[n],tall:H[n]}),
    month(first,days){open=days?[first,days]:null;hot=-1},hold(n){held=n??-1},
    /** Plucks a stem: it springs back and lets a few seeds go. */
    pick(n){held=n;if(n<0||n>=N)return;kick(n,5.4);const d=S.days[n];for(let j=1;j<4;j++){if(n-j>=0)kick(n-j,2.2/j);if(n+j<N)kick(n+j,2.2/j)}if(!d.ahead)for(let j=0;j<7;j++)seeds.push({x:X[n]+(r()-.5)*8,y:Y[n]-LONG[kind[n]]*K[n]*(.3+.6*r()),v:16+34*r(),w:-20-26*r(),a:r()*TAU,s:r()*TAU,o:1,c:paint1(n,S.night)})},
    hit:near,
    point(p,o,on){const [w,h]=size;if(!on){hot=-1;last=hand=null;return}hand=[p*w,o*h];if(last!=null){const d=clamp((p-last)*46,-2.4,2.4),i=clamp((p*w-X0)/(X1-X0))*(C-1);for(let j=Math.max(0,i-12|0);j<Math.min(C,i+13);j++)wind[j]=clamp(wind[j]+d*.34*Math.exp(-Math.pow((j-i)/4.4,2)),-.85,.85)}last=p;hot=near(...hand)},
    step(dt,t){
      grow+=dt;still+=dt;fade=Math.min(1,fade+dt*2.8);const to=goal();for(const j of [0,1]){spd[j]+=((to[j]-span[j])*74-spd[j]*16.4)*dt;span[j]+=spd[j]*dt}insetv+=((S.inset()-inset)*82-insetv*17.4)*dt;inset+=insetv*dt;
      // The wind runs on to the right after the hand has gone, spreads and dies down.
      const go=dt*C*.17;for(let j=0;j<C;j++){const i=clamp(j-go,0,C-1),k=i|0;next[j]=mix(wind[k],wind[Math.min(C-1,k+1)],i-k)}for(let j=0;j<C;j++)wind[j]=(next[j]*.86+.07*(next[Math.max(0,j-1)]+next[Math.min(C-1,j+1)]))*Math.exp(-dt*1.75);
      if(sweep<1.3)sweep+=dt*1.25;const lens=S.lens;
      for(let n=0;n<N;n++){
        const d=S.days[n],p=clamp(span[0]+span[1]*n,-.2,1.2);if((tone[n]!==d.tone||skin[n]!==lens)&&(sweep>=1.3||p<sweep)){if(skin[n]!==lens)kick(n,1.5);tone[n]=d.tone;skin[n]=lens}
        const wake=smooth((grow-.10-.75*n/N)*3),want=wake*d.v;V[n]+=((want-H[n])*62-V[n]*10.5)*dt;H[n]=Math.max(0,H[n]+V[n]*dt);inn[n]+=((!open||n>=open[0]&&n<open[0]+open[1]?1:0)-inn[n])*(1-Math.exp(-dt*10));
        const w=mix(7.4,4.7,d.v)*mix(1,.86,q),ww=w*w,f=blow(p,t)*(.8+.35*Math.sin(turn[n]))+.018*Math.sin(t*2.6+turn[n])+.012*Math.sin(t*5.1+turn[n]*3);let A=ww*f;
        if(hand&&n!==hot){const e=(x[n]-hand[0])/mix(24,34,q),o=hand[1]>Y[n]-30?1:0;if(o&&Math.abs(e)<3)A+=ww*(e<0?-1:1)*.20*Math.exp(-e*e)}
        A+=-ww*a[n]-w*.43*v[n];v[n]+=A*dt;a[n]=clamp(a[n]+v[n]*dt,-.92,.92);u[n]+=(-86*b[n]-5.2*u[n]-.55*A)*dt;b[n]=clamp(b[n]+u[n]*dt,-.7,.7)}
      const [w,h]=size,many=S.night?11:12;while(air.length<many)air.push({x:r(),y:r(),s:r()*TAU,k:.5+r(),o:r()});for(const p of air){const f=blow(p.x,t);p.x+=(S.night?.004*Math.sin(t*.37+p.s):.010+f*.09)*p.k*dt*1.6;p.y+=(S.night?.018*Math.sin(t*.51+p.s*2):.010*Math.sin(t*.8+p.s)-.004)*dt*2;if(hand){const e=p.x*w-hand[0],i=p.y*far+S.top()-hand[1],m=Math.hypot(e,i);if(m<70&&m>1){p.x+=e/m*dt*.10;p.y+=i/m*dt*.10}}if(p.x>1.03)p.x=-.03;if(p.x<-.04)p.x=1.02;p.y=clamp(p.y,.02,1)}
      if(!S.night)flit(dt,t,w);
      for(const a of S.ships||[]){let b=fleet.get(a.id);if(!b){b=balloon(a.cloth);b.halo=false;b.roam=.35;b.lift=b.to=1;b.fade=1;fleet.set(a.id,b)}b.day=a.day;b.kind=a.cloth;b.R=mix(15,30,q)*clamp(tall/300,.7,1.15);b.home=X[a.day];if(!b.x||Math.abs(b.x-b.home)>b.R*3)b.x=b.home;b.step(dt,t);b.y=Math.max(S.top()*.42+TALL*b.R,Y[a.day]-b.R*.5)+b.R*.16*Math.sin(t*.5+b.seed)}for(const id of fleet.keys())if(!(S.ships||[]).some(a=>a.id===id))fleet.delete(id);
      for(let n=seeds.length;n--;){const p=seeds[n],f=blow(clamp((p.x-X0)/(X1-X0)),t);p.v+=((30+f*190)-p.v)*dt*1.4;p.w+=(11*Math.sin(t*2.1+p.s)+4-p.w)*dt*1.1;p.x+=p.v*dt;p.y+=p.w*dt;p.a+=dt*(.6+Math.sin(t*1.7+p.s));p.o-=dt*.30;if(p.o<=0||p.x>w+20)seeds.splice(n,1)}
    },
    /** The colours changed: they run through the field like a gust from the left. */
    turn(now){sweep=now?2:0;if(!now)for(let j=0;j<14;j++)wind[j]=Math.min(1,wind[j]+.55)},
    paint(g,w,h,t){
      Z=g.getTransform().a||1;place(w,h);heads='';const night=!!S.night,lat=S.lat??20,skin_=[Z,night,lat].join();if(skin_!==made){made=skin_;months=seasons(lat,night);tuft=tufts(Z,night,months)}
      // The ground is painted anew for another month, another width, another light, and the new one comes up through the old one.
      const goalW=Math.max(120,w-2*X0-S.inset())+2*SIDE,part=[Math.round(goalW),open?Math.min(11,Math.floor((open[0]+15)/N*12)):-1],form_=[skin_,Math.round(D),soil,Math.round(w)].join();
      if(!floor||floor.form!==form_||floor.part!==part.join()){if(floor&&S.motion!==false&&floor.form!==form_&&still<.14){if(due!==form_){due=form_;still=0}}else{under=S.motion===false?null:floor;fade=under?0:1;floor={...turf(goalW,D,soil,Z,night,part[1]<0?months:[months[part[1]]]),z:Z,form:form_,part:part.join()}}}
      const form=[g===brush,night,G,D,tall,q.toFixed(4)].join();if(form!==worn||g!==brush){worn=form;brush=g;dyes.clear()}
      const now=S.today,glad={x:0,y:0};if(now>=0){const e=S.days[now].flower||tone[now]<0?0:LONG[kind[now]]*K[now]*.5;glad.x=X[now]+Math.sin(T[now])*e;glad.y=Y[now]-Math.cos(T[now])*e}
      if(night){const p=seeded(8);for(let n=0;n<64;n++){const X=p()*w,Y=p()*(G-D)*.72,k=p(),f=p()*TAU;if(X<w*.46&&Y<S.top()||Y>S.top()*.4&&X>w*.5&&Y<S.top()*.9)continue;g.fillStyle=`rgba(226,234,255,${(.12+.42*k*(.5+.5*Math.sin(t*(.4+k)+f))).toFixed(3)})`;g.beginPath();g.arc(X,Y,.5+.9*k,0,TAU);g.fill()}}
      // The light of today: a low sun behind its stem, by night the moon.
      const Rs=mix(19,32,q)*clamp(tall/300,.62,1.2);if(now>=0&&inn[now]>.02){const k=inn[now]*smooth(H[now]*4),X=glad.x,Y=glad.y,b=.93+.07*Math.sin(t*.9);shine(g,X,Y,Rs*5.4,Rs*5.4,night?'#a9bcff':'#ffd45e',(night?.30:.62)*k*b);shine(g,X,Y,Rs*2.3,Rs*2.3,night?'#e8ecff':'#ffe48a',(night?.40:.85)*k);g.globalAlpha=k;const s=g.createRadialGradient(X-Rs*.25,Y-Rs*.3,Rs*.1,X,Y,Rs);s.addColorStop(0,night?'#fffdf0':'#fffbe0');s.addColorStop(.72,night?'#f1ebcf':'#fff0ae');s.addColorStop(1,night?'#d9d3b8':'#ffd965');g.fillStyle=s;g.beginPath();g.arc(X,Y,Rs,0,TAU);g.fill();g.globalAlpha=1}
      // The ground, and the wind that runs over it as light.
      const want=X1-X0+2*SIDE+80,left=X0-SIDE-40,lay=(f,o)=>{const W=f.c.width/f.z,near_=Math.abs(W-want)<2;g.globalAlpha=o;g.drawImage(f.c,near_?Math.round(left*Z)/Z:left,Math.round((G-f.D-OVER)*Z)/Z,near_?W:want,f.c.height/f.z);g.globalAlpha=1};if(under&&fade<1){lay(under,1);lay(floor,smooth(fade))}else{under=null;lay(floor,1)}
      const wave=g.createLinearGradient(X0,0,X1,0),c=night?'#a8dcec':'#fffbd2';for(let n=0;n<=18;n++)wave.addColorStop(n/18,blend(c,c,0,clamp((blow(n/18,t)-.035)*(night?1.5:2.6),0,.46)));const in_=Math.min(38,(X1-X0)*.032);g.save();g.globalCompositeOperation='soft-light';g.fillStyle=wave;g.beginPath();g.moveTo(X0-SIDE,G);g.quadraticCurveTo(X0-SIDE+in_*.4,G-D+7,X0-SIDE+in_,G-D+5);g.lineTo(X1+SIDE-in_,G-D+5);g.quadraticCurveTo(X1+SIDE-in_*.4,G-D+7,X1+SIDE,G);g.closePath();g.fill();g.restore();
      if(now>=0&&inn[now]>.02)shine(g,x[now]+4,y[now]+3,mix(62,110,q),mix(13,20,q),night?'#ffe6a8':'#fff6b8',(night?.55:.95)*inn[now]);
      const row=open&&q>.5?part[1]:-1;
      for(let l=0;l<LAYERS;l++){
        const deep_=(l+.5)/LAYERS,k=mix(deep_,.62+.38*deep_,q),s=mix(.60,1,k),haze=mix(mix(.62,1,smooth(deep_*1.25)),1,q);g.globalAlpha=haze;
        const ks=mix(.60,1.0,q)*s*clamp((X1-X0)/1300,.72,1.1);for(const [j,p] of weeds[l].entries()){const all=j%2?smooth(q*3):1,m=row<0?Math.min(11,p.p*12|0):row;if(all<.05)continue;const X=X0-6+p.p*(X1-X0+12),Y=G-4-(D-9)*(1-mix(p.z,.62+.38*p.z,q)),f=(blow(p.p,t)+.03*Math.sin(t*2+p.t))*.95,e=ks*p.s*1.15*all;g.setTransform(Z*e*p.f,0,-Z*e*f,Z*e,Z*X,Z*Y);g.drawImage(tuft.c,p.k*tuft.w*tuft.k,m*tuft.h*tuft.k,tuft.w*tuft.k,tuft.h*tuft.k,-tuft.w/2,-tuft.h+4,tuft.w,tuft.h)}g.setTransform(Z,0,0,Z,0,0);
        // Shadows on the turf, only where one can see them.
        if(q>.4&&l>1){g.fillStyle=night?'rgba(2,8,20,.13)':'rgba(44,70,24,.085)';for(const n of layer[l])if(see[n]>.5)for(const e of [1.25,1,.72,.42]){g.beginPath();g.ellipse(x[n]+15*e,y[n]+1.5,20*e*(.4+S.days[n].v),4.4*e,.04,0,TAU);g.fill()}}
        const by=G-5-(D-9)*(1-k),grad=(name,from,make)=>{const id=l+name;let e=dyes.get(id);if(!e){const c=make();e=g.createLinearGradient(0,by,0,by-tall*s*.80);e.addColorStop(0,from);e.addColorStop(.26,blendHex(from,c,.35));e.addColorStop(.72,c);dyes.set(id,e)}return e},base=night?'#28514b':'#5f8a3a',ink=night?'#335f57':'#7da84c';
        const groups=new Map,put=(key,n)=>{key+='/'+Math.ceil(see[n]*6);(groups.get(key)||groups.set(key,[]).get(key)).push(n)};for(const n of layer[l]){if(see[n]<.03)continue;const d=S.days[n];if(!d.ahead&&H[n]>.16)put('~',n)}for(const n of layer[l]){if(see[n]<.03)continue;const d=S.days[n];put(d.ahead&&!d.flower?'+':d.flower?'*':skin[n]+tone[n],n)}
        // Leaves first, then the stems, each colour in one stroke of the brush.
        for(const [name,all] of groups){
          const key=name.split('/')[0],full=haze*Math.min(1,+name.split('/')[1]/6);g.globalAlpha=full;
          if(key==='~'){g.fillStyle=grad(key,base,()=>blendHex(ink,night?'#7fae9a':'#b9cf78',.5));g.beginPath();for(const n of all){const l=Math.min((y[n]-Y[n])*.48,mix(64,132,q)*s);blade(g,n,.16+.10*off[n],turn[n]>PI?1:-1,l);if(H[n]>.36&&(n%2||q>.3))blade(g,n,.36+.10*off[n],turn[n]>PI?-1:1,l*.86)}g.globalAlpha=full*.92;g.fill();continue}
          if(key==='+'){const e=g.createLinearGradient(0,by+4,0,by-tall*s*.2);e.addColorStop(0,night?'#2f6a58':'#6aa53f');e.addColorStop(.4,night?'#58a585':'#8fca55');e.addColorStop(1,night?'#a5ecbe':'#bfe67c');g.fillStyle=e;g.beginPath();for(const n of all)sprout(g,n);g.fill();continue}
          const c=key==='*'?(night?'#5f9a78':'#5f9a45'):paint1(all[0],night);g.fillStyle=grad(key,base,()=>blendHex(c,key==='*'?c:deep(c,.4,night),.22));g.beginPath();for(const n of all)stem(g,n);g.fill();
          if(q>.35){g.strokeStyle=blend(lit(c,.7),c,.2,.55*q);g.lineWidth=1;g.beginPath();for(const n of all){const cx=x[n]+(X[n]-x[n])*.13,cy=mix(y[n],Y[n],.58),o=W[n]*.45;g.moveTo(x[n]-o,y[n]-8);g.quadraticCurveTo(cx-o,cy,X[n]-o*.4,Y[n])}g.stroke()}
        }
        // Grass in front of each foot, once a month is so near that one sees where a stem comes out of the ground.
        if(q>.4&&row>=0)for(const n of layer[l])if(see[n]>.1){const e=ks*.44*smooth(q*2-.8),f=blow((x[n]-X0)/(X1-X0),t)*.8;g.globalAlpha=see[n];g.setTransform(Z*e*1.25,0,-Z*e*f,Z*e,Z*x[n],Z*(y[n]+5));g.drawImage(tuft.c,(n*5%6)*tuft.w*tuft.k,row*tuft.h*tuft.k,tuft.w*tuft.k,tuft.h*tuft.k,-tuft.w/2,-tuft.h+4,tuft.w,tuft.h)}
        for(const n of layer[l])if(see[n]>.03&&n!==hot&&n!==held){g.globalAlpha=haze*see[n];top(g,n)}g.globalAlpha=1;g.setTransform(Z,0,0,Z,0,0);
      }
      // Today shines, and the day under the hand or on the card stands before the others.
      if(now>=0&&inn[now]>.03&&X[now]){const k=inn[now],R=mix(26,50,q);if(!night)shine(g,glad.x,glad.y,R,R*1.1,'#fff3b0',.42*k);g.globalAlpha=k;top(g,now,1.08);g.globalAlpha=1;g.setTransform(Z,0,0,Z,0,0)}
      for(const n of [held,hot]){if(n<0||n>=N||inn[n]<.4)continue;const e=S.days[n].flower||S.days[n].ahead?0:LONG[kind[n]]*K[n]*.5,hx=X[n]+Math.sin(T[n])*e,hy=Y[n]-Math.cos(T[n])*e,R=mix(26,54,q),c=S.days[n].ahead&&!S.days[n].flower?(night?'#8fdcae':'#6fb544'):S.days[n].flower?(night?'#7cc096':'#4c8a38'):paint1(n,night);shine(g,hx,hy,R*2.4,R*2.8,night?'#cfe0ff':'#ffffff',(night?.34:.95)*mix(1,.5,q));
        const w0=W[n],m=night?lit(c,.25):deep(c,.34,night),v0=g.createLinearGradient(0,y[n],0,y[n]-44);v0.addColorStop(0,blend(night?'#28514b':'#5f8a3a',m,.1,0));v0.addColorStop(.5,blend(night?'#28514b':'#5f8a3a',m,.6,1));v0.addColorStop(1,m);W[n]*=mix(1.75,1.12,q);g.fillStyle=v0;g.beginPath();S.days[n].ahead&&!S.days[n].flower?sprout(g,n):stem(g,n);g.fill();W[n]=w0;top(g,n,mix(1.7,1.22,q));g.setTransform(Z,0,0,Z,0,0)}
      // What is in the air: down in the light by day, fireflies by night, and seeds that were plucked.
      const lx=X0-10,wx=X1-X0+20;for(const p of air){const X=lx+p.x*wx,Y=S.top()+p.y*(G-S.top()-12);if(night){const k=Math.pow(Math.max(0,Math.sin(t*.8*p.k+p.s*3)),2.2);if(k>.02){shine(g,X,Y,17,17,'#ffe58c',.75*k);g.fillStyle=`rgba(255,247,205,${k.toFixed(3)})`;g.beginPath();g.arc(X,Y,1.6,0,TAU);g.fill()}}else{const R=3+2*p.k;shine(g,X,mix(Y,G,.35),R,R,'#fff3c0',.8+.2*Math.sin(t+p.s))}}if(!night)for(const m of wings)if(m.x>0)wing(g,m);
      for(const b of fleet.values())if(inn[b.day]>.05&&b.y){b.fade=clamp(inn[b.day]*1.4);b.paint(g,t,night,Z,S.motion===false)}
      g.lineCap='round';const fine=mix(.58,1,q);for(const p of seeds){g.setTransform(Z*fine,0,0,Z*fine,Z*p.x*(1-fine),Z*p.y*(1-fine));const o=clamp(p.o*2.2),c=Math.cos(p.a*.4-1.2),s=Math.sin(p.a*.4-1.2);g.strokeStyle=night?`rgba(236,240,255,${(.8*o).toFixed(3)})`:blend(p.c,'#8a7a55',.35,.85*o);g.lineWidth=.9;g.beginPath();for(let j=-2;j<=2;j++){const e=p.a*.4-1.2+j*.42;g.moveTo(p.x,p.y);g.lineTo(p.x+Math.cos(e)*8,p.y+Math.sin(e)*8)}g.moveTo(p.x,p.y);g.lineTo(p.x-c*7,p.y-s*7);g.stroke();g.fillStyle=blend(p.c,'#3a2410',night?0:.4,o);g.beginPath();g.ellipse(p.x-c*9,p.y-s*9,3.2,1.6,p.a*.4-1.2,0,TAU);g.fill()}g.setTransform(Z,0,0,Z,0,0);
    },
  };
}

/** The harvest of a year: twelve stalks bound with twine, one for each month, as tall as what was done in it. S.months: 12 of 0..1 or -1 for one that has not come. */
export function sheaf(S){
  const r=seeded(77),it=Array.from({length:12},(_,j)=>({u:(j-5.5)/5.5,a:0,v:0,h:0,k:[0,2,0,4,1,0,3,0,2,0,4,0][j],s:r()*TAU,z:r(),X:0,Y:0,T:0})),order=[...it].sort((p,q)=>p.z-q.z);let hot=-1,last=null,box=[1,1],held=0;const straw=Array.from({length:26},()=>({u:r()*2-1,l:.55+.45*r(),s:r()*TAU,t:r()}));
  return{get hot(){return hot},hit(){return hot},
    point(x,y,on){if(on&&last!=null)held=clamp(held+(x-last)*30,-1.5,1.5);last=on?x:null;hot=-1;if(on){let m=34;for(const [j,a] of it.entries()){if(S.months[j]<0)continue;const d=Math.hypot(a.X-x*box[0],(a.Y-y*box[1])*.55);if(d<m){m=d;hot=j}}}},
    step(dt,t){held*=Math.exp(-dt*2.4);for(const [j,a] of it.entries()){a.h+=((S.months[j]<0?0:.42+.58*S.months[j])-a.h)*(1-Math.exp(-dt*2.6));a.v+=(-a.a*30-a.v*2.6+held*3.4*(1-.3*Math.abs(a.u))+.35*Math.sin(t*.8+a.s)+.2*Math.sin(t*1.7+a.s*2)+(hot===j?1.2*Math.sign(a.u||1):0))*dt;a.a+=a.v*dt}},
    paint(g,w,h,t){box=[w,h];const Z=g.getTransform().a||1,night=!!S.night,A=headsOf('did',night,Z).big,B=S.box(w,h),cx=B.x,base=B.y,U=B.tall,tie=base-U*.30,tones=TONES.did[night?'night':'day'];
      soft(g,cx+U*.05,base+2,U*.42,U*.055,night?'#02060f':'#5a3b10',.42);g.lineCap='round';
      // The cut ends below the twine, and short straw all around.
      for(const s of straw){const X=cx+s.u*U*.155*(1+.3*s.t),q=g.createLinearGradient(0,tie,0,base);q.addColorStop(0,night?'#8d6f3c':'#d2a552');q.addColorStop(1,night?'#5c4726':'#9a6a26');g.strokeStyle=q;g.lineWidth=U*.0125;g.beginPath();g.moveTo(cx+s.u*U*.045,tie);g.lineTo(X,base-U*.02*(1-s.u*s.u)-U*.012*s.t);g.stroke();const L=U*.34*s.l,a=s.u*.62+.02*Math.sin(t+s.s)+held*.03;g.strokeStyle=night?'#7f8a5a':'#c6b35f';g.lineWidth=U*.009;g.beginPath();g.moveTo(cx+s.u*U*.04,tie);g.quadraticCurveTo(cx+s.u*U*.05+Math.sin(a)*L*.4,tie-L*.6,cx+Math.sin(a)*L*1.25,tie-Math.cos(a)*L);g.stroke()}
      for(const a of order){const j=it.indexOf(a);if(a.h<.02)continue;const f=a.u*.60,A0=f+a.a*.11,L=U*.60*a.h,x0=cx+a.u*U*.05,X=x0+Math.sin(A0)*L,Y=tie-Math.cos(A0*.92)*L,on=hot===j,n=clamp(Math.floor(Math.max(0,S.months[j])*4.99),0,4),c=tones[n],q=g.createLinearGradient(x0,tie,X,Y);a.X=X+Math.sin(A0*1.3)*U*.09;a.Y=Y-U*.10;a.T=A0*1.3+a.a*.05;q.addColorStop(0,night?'#6f6a3c':'#b9a24a');q.addColorStop(1,deep(c,.12,night));g.strokeStyle=q;g.lineWidth=U*.0135;g.beginPath();g.moveTo(x0,tie);g.quadraticCurveTo(x0+Math.sin(f*.6)*L*.5,tie-L*.55,X,Y);g.stroke();
        const k=U*.00152*(.86+.24*a.h)*(on?1.14:1),cos=Math.cos(a.T)*k*Z,sin=Math.sin(a.T)*k*Z,ww=WIDE*A.k,hh=HIGH*A.k;if(on)soft(g,a.X,a.Y,U*.16,U*.19,'#fffbe0',night?.30:.8);g.setTransform(cos,sin,-sin,cos,Z*X,Z*Y);g.drawImage(A.c,a.k*ww,(n+1)*hh,ww,hh,-WIDE/2+(a.k===2?8:0),-FOOT,WIDE,HIGH);g.setTransform(Z,0,0,Z,0,0)}
      // Twine, wound three times, with a bow.
      for(let n=0;n<4;n++){const y=tie-U*.024+n*U*.0165,q=g.createLinearGradient(cx-U*.07,0,cx+U*.07,0);q.addColorStop(0,'#e9cfa0');q.addColorStop(.4,'#c79c5e');q.addColorStop(1,'#6f4a20');g.strokeStyle=q;g.lineWidth=U*.0165;g.beginPath();g.moveTo(cx-U*.062,y-U*.004);g.quadraticCurveTo(cx,y+U*.024,cx+U*.062,y-U*.004);g.stroke();g.strokeStyle='#5a3a1855';g.lineWidth=1;g.beginPath();for(let k=-4;k<=4;k++){const X=cx+k*U*.013;g.moveTo(X-1.6,y+U*.012-Math.abs(k)*U*.0012);g.lineTo(X+1.6,y+U*.002-Math.abs(k)*U*.0012)}g.stroke()}
      g.strokeStyle='#b98a4c';g.lineWidth=U*.011;const sway=a=>it[5].a*.06+a;for(const s of [-1,1]){g.beginPath();g.moveTo(cx+U*.012,tie+U*.018);g.bezierCurveTo(cx+s*U*.11,tie-U*.055+sway(0)*U,cx+s*U*.15,tie+U*.05,cx+U*.012,tie+U*.018);g.stroke();g.beginPath();g.moveTo(cx+U*.012,tie+U*.02);g.quadraticCurveTo(cx+s*U*.03+U*.012,tie+U*.10,cx+s*U*.065+U*.012,tie+U*.155+s*U*.01);g.stroke()}g.fillStyle='#d9b070';g.beginPath();g.ellipse(cx+U*.012,tie+U*.018,U*.014,U*.012,0,0,TAU);g.fill();
    }};
}
