// The washing line of the week: a rope that runs over two wheels and bends under what hangs on it, cloth that really hangs,
// ribbons that are tied on, wooden pegs, two posts, the hand that carries a piece, and the basket for what has no day yet.
import {PI,TAU,mix,clamp,smooth,seeded,rgb,hex,blend,blendHex,soft} from './draw.js';
import {TIGHT,AIR,heaped,netOf,sway,put,shift,blow,hang,loom,band,star as folded} from './cloth.js';
const Q=3,M=5,NODES=7,FALL=1500;   // Q: picture points for one point of the page. M: room around a cloth in its picture.
const hash=s=>{let h=2166136261;for(const c of String(s))h=Math.imul(h^c.charCodeAt(0),16777619);h=Math.imul(h^h>>>13,0x5bd1e995);return(h^h>>>15)>>>0};
const sheetOf=(w,h,q=Q)=>{const c=document.createElement('canvas');c.width=Math.max(1,Math.ceil(w*q));c.height=Math.max(1,Math.ceil(h*q));const g=c.getContext('2d');g.scale(q,q);return[c,g]};

// ---- what hangs there. The longer something takes, the larger the piece.
const TONES=[['#ee8a70','#fde6dc'],['#f0b84c','#fff4d8'],['#4faea2','#e0f4ee'],['#6d9fd9','#e8f1fd'],['#a78cd2','#f2eafc'],['#8cba60','#f1f8e2'],['#e58ba9','#ffe9f1'],['#f4e7d2','#cf8558'],['#54749f','#e1eaf6']];
const SHAPES={sock:[40,72,[.45]],cloth:[62,60,[.09,.91]],shirt:[96,90,[.29,.71]],trousers:[62,114,[.14,.86]],towel:[64,126,[.10,.90]],sheet:[118,138,[.05,.5,.95]],ribbon:[30,60,[]],star:[46,64,[]],tag:[44,64,[.5]]};
/** The piece for a thing: {id, kind: todo meeting due day, mins} -> {shape, w, h, pegs, tone, print, seed, key} */
export function lookOf({id='',kind='todo',mins=30}){
  const n=hash(id),shape=kind==='meeting'?'ribbon':kind==='day'?'star':kind==='due'?'tag':mins<=10?'sock':mins<=20?'cloth':mins<=45?(n%5===3?'trousers':'shirt'):mins<=75?'towel':'sheet',[w,h0,pegs]=SHAPES[shape];
  const h=shape==='ribbon'?Math.round((44+30*clamp(mins/60)+26*clamp((mins-60)/90))/4)*4:h0,tone=kind==='meeting'||kind==='day'||kind==='due'?0:(n>>>5)%TONES.length,print=(n>>>11)%4,seed=(n>>>17)%3;return{shape,w,h,pegs,tone,print,seed,key:[shape,h,tone,print,seed].join()};
}
/** How the cloth lies in folds: they run down, fan out from the pegs and hang in a bow between them. */
function folds({w,h,pegs,seed,shape}){
  const r=seeded(seed*31+shape.length*7+3),a=[r()*TAU,r()*TAU,r()*TAU,r()*TAU],f=w>100?[2.3,3.9,6.1]:w>50?[1.5+r()*.4,2.6+r()*.5,4.3]:[1,1.8,3],asp=h/w;
  return(u,v)=>{
    const s=u+.035*Math.sin(v*4.2+a[3]);let z=smooth(v*1.35+.06)*(.50*Math.cos(TAU*f[0]*s+a[0])+.36*Math.cos(TAU*f[1]*s+a[1])+.12*Math.cos(TAU*f[2]*s+a[2]));
    for(const q of pegs){const x=u-q,y=v*asp+.015,d=Math.hypot(x,y);z+=.62*Math.cos(Math.atan2(x,y)*6.4+a[1]*.2)*Math.exp(-d*3.6)}
    for(let n=1;n<pegs.length;n++){const p=pegs[n-1],b=pegs[n],k=(u-p)/(b-p);if(k>0&&k<1){const bow=4*k*(1-k),y=v*asp;z+=.40*bow*Math.cos((y-.16*bow)*26)*Math.exp(-y*5.2)}}
    return z;
  };
}
// ---- the outlines, in points from the upper left corner of the piece
const OUT={
  /** A square piece: it hangs a little between the pegs, and its lower edge follows the folds. */
  square(g,{w,h,pegs},z,hem=2.6){
    if(z===flat){g.beginPath();g.roundRect(0,0,w,h,1.4);return}
    const top=x=>{const u=x/w;let y=0;if(u<pegs[0])y=(pegs[0]-u)*w*.42;else if(u>pegs.at(-1))y=(u-pegs.at(-1))*w*.42;else for(let n=1;n<pegs.length;n++){const k=(u-pegs[n-1])/(pegs[n]-pegs[n-1]);if(k>=0&&k<=1)y=4*k*(1-k)*w*(pegs[n]-pegs[n-1])*.095}return y},N=26,side=(v,o)=>o*(1.6*Math.sin(PI*v)+.7*z(o>0?0:1,v));
    g.beginPath();for(let n=0;n<=N;n++)g[n?'lineTo':'moveTo'](w*n/N,top(w*n/N));for(let n=1;n<=10;n++)g.lineTo(w+side(n/10,-1),mix(top(w),h-hem+hem*z(1,1),n/10));for(let n=N;n>=0;n--)g.lineTo(w*n/N,h-hem+hem*z(n/N,1));for(let n=9;n>0;n--)g.lineTo(side(n/10,1),mix(top(0),h-hem+hem*z(0,1),n/10));g.closePath();
  },
  shirt(g,{w,h},z){const p=(x,y)=>[x*w,y*h],c=(...a)=>g.bezierCurveTo(...p(a[0],a[1]),...p(a[2],a[3]),...p(a[4],a[5]));const neck=z===flat?.045:.15;g.beginPath();g.moveTo(...p(.375,.015));c(.42,neck,.58,neck,.625,.015);c(.69,.03,.75,.05,.79,.10);c(.88,.20,.95,.33,.985,.455);c(.94,.50,.88,.525,.825,.53);c(.80,.45,.775,.40,.755,.36);c(.765,.55,.76,.78,.772,.96);for(let n=0;n<=14;n++){const u=mix(.772,.228,n/14);g.lineTo(u*w,h*.965+2*z(u,1))}c(.24,.78,.235,.55,.245,.36);c(.225,.40,.20,.45,.175,.53);c(.12,.525,.06,.50,.015,.455);c(.05,.33,.12,.20,.21,.10);c(.25,.05,.31,.03,.375,.015);g.closePath()},
  trousers(g,{w,h},z){const p=(x,y)=>[x*w,y*h];g.beginPath();g.moveTo(...p(.07,.01));g.quadraticCurveTo(...p(.5,.045),...p(.93,.01));g.bezierCurveTo(...p(.99,.22),...p(.98,.6),...p(.945,.975));for(let n=0;n<=6;n++){const u=mix(.945,.575,n/6);g.lineTo(u*w,h*.98+1.6*z(u,1))}g.bezierCurveTo(...p(.555,.72),...p(.54,.52),...p(.5,.38));g.bezierCurveTo(...p(.46,.52),...p(.445,.72),...p(.425,.975));for(let n=0;n<=6;n++){const u=mix(.425,.055,n/6);g.lineTo(u*w,h*.98+1.6*z(u,1))}g.bezierCurveTo(...p(.02,.6),...p(.01,.22),...p(.07,.01));g.closePath()},
  sock(g,{w,h}){const p=(x,y)=>[x*w,y*h];g.beginPath();g.moveTo(...p(.20,.015));g.quadraticCurveTo(...p(.45,.045),...p(.70,.015));g.bezierCurveTo(...p(.70,.25),...p(.66,.42),...p(.69,.54));g.bezierCurveTo(...p(.75,.64),...p(.99,.70),...p(.985,.85));g.bezierCurveTo(...p(.97,.985),...p(.78,1.0),...p(.60,.985));g.bezierCurveTo(...p(.42,.975),...p(.20,.94),...p(.155,.80));g.bezierCurveTo(...p(.12,.66),...p(.23,.52),...p(.215,.36));g.closePath()},
  tag(g,{w,h}){g.beginPath();g.moveTo(w*.26,h*.03);g.lineTo(w*.74,h*.03);g.lineTo(w*.97,h*.20);g.lineTo(w*.95,h*.97);g.lineTo(w*.05,h*.985);g.lineTo(w*.03,h*.20);g.closePath()},
};
const flat=()=>0,shapeOf=(g,l,z)=>(OUT[l.shape]||OUT.square)(g,l,z);
/** Threads, seams and prints: what makes it a shirt, a towel or a sock. */
function print(g,l,a,b,deep){
  const {w,h,shape,print:p,seed}=l,r=seeded(seed+9),bar=(y,t,c)=>{g.fillStyle=c;g.fillRect(-4,y,w+8,t)},post=(x,t,c)=>{g.fillStyle=c;g.fillRect(x,-4,t,h+8)},pick=c=>a==='#f4e7d2'?b:c;
  const stitch=(fn,c=rgb(hex(deep),.55))=>{g.strokeStyle=c;g.lineWidth=.7;g.setLineDash([2.2,1.5]);g.beginPath();fn();g.stroke();g.setLineDash([])};
  if(shape==='shirt'){
    if(p===0)for(let y=h*.12;y<h;y+=10.5)bar(y,4.6,pick(b));if(p===2)for(let y=h*.1,n=0;y<h;y+=9,n++)for(let x=(n%2)*4.5+2;x<w;x+=9){g.fillStyle=pick(b);g.beginPath();g.arc(x,y,1.35,0,TAU);g.fill()}
    // The inside of the back shows in the neck. Then the seams of the sleeves, the band of the neck and the hem.
    g.fillStyle=blendHex(a,'#26203a',.36);g.beginPath();g.ellipse(w*.5,h*.005,w*.128,h*.115,0,0,PI);g.fill();g.strokeStyle=blendHex(p===0||p===2?b:a,'#ffffff',.25);g.lineWidth=2.4;g.beginPath();g.ellipse(w*.5,h*.005,w*.136,h*.125,0,0,PI);g.stroke();
    if(p===1){g.fillStyle=blendHex(a,b,.45);g.beginPath();g.roundRect(w*.565,h*.33,w*.125,h*.15,2);g.fill();stitch(()=>g.roundRect(w*.575,h*.34,w*.105,h*.13,1.5))}
    if(p===3){g.save();g.beginPath();g.rect(0,h*.36,w*.2,h*.3);g.rect(w*.8,h*.36,w*.2,h*.3);g.clip();g.lineWidth=5;g.strokeStyle=b;g.beginPath();g.moveTo(w*-.01,h*.44);g.lineTo(w*.19,h*.525);g.moveTo(w*1.01,h*.44);g.lineTo(w*.81,h*.525);g.stroke();g.restore();bar(h*.33,3,b);bar(h*.375,3,b)}
    g.strokeStyle=rgb(hex(deep),.34);g.lineWidth=.9;g.beginPath();g.moveTo(w*.79,h*.10);g.quadraticCurveTo(w*.735,h*.24,w*.755,h*.37);g.moveTo(w*.21,h*.10);g.quadraticCurveTo(w*.265,h*.24,w*.245,h*.37);g.stroke();stitch(()=>{g.moveTo(w*.22,h*.925);g.lineTo(w*.78,h*.925)});
  }else if(shape==='trousers'){
    bar(-1,h*.055,blendHex(a,b,.18));g.strokeStyle=rgb(hex(deep),.42);g.lineWidth=1;g.beginPath();g.moveTo(0,h*.056);g.lineTo(w,h*.056);g.moveTo(w*.5,h*.056);g.lineTo(w*.5,h*.38);g.moveTo(w*.14,h*.06);g.quadraticCurveTo(w*.17,h*.15,w*.02,h*.19);g.moveTo(w*.86,h*.06);g.quadraticCurveTo(w*.83,h*.15,w*.98,h*.19);g.stroke();
    g.fillStyle='#e9c98a';g.beginPath();g.arc(w*.5,h*.031,1.9,0,TAU);g.fill();stitch(()=>{g.moveTo(w*.03,h*.935);g.lineTo(w*.45,h*.935);g.moveTo(w*.55,h*.935);g.lineTo(w*.97,h*.935);g.moveTo(w*.53,h*.07);g.quadraticCurveTo(w*.62,h*.2,w*.51,h*.27)},'#f4d9a0aa');
  }else if(shape==='sock'){
    if(p%2===0)for(let y=h*.17;y<h*.62;y+=8.4)bar(y,4,pick(b));g.fillStyle=p===1?blendHex(a,deep,.35):b;g.beginPath();g.ellipse(w*.98,h*.86,w*.24,h*.20,-.3,0,TAU);g.fill();g.beginPath();g.ellipse(w*.12,h*.84,w*.23,h*.14,.5,0,TAU);g.fill();
    g.save();g.beginPath();g.rect(-2,-2,w+4,h*.125);g.clip();bar(-2,h*.125,blendHex(a,b,.55));for(let x=w*.18;x<w*.74;x+=2.6)post(x,.8,rgb(hex(deep),.24));g.restore();bar(h*.122,.8,rgb(hex(deep),.3));
  }else if(shape==='cloth'){
    if(p===0){for(let x=5;x<w;x+=12)post(x,6,rgb(hex(b),.62));for(let y=4;y<h;y+=12)bar(y,6,rgb(hex(b),.62))}
    if(p===1){bar(h*.10,2.4,b);bar(h*.86,2.4,b);post(w*.10,2.4,b);post(w*.86,2.4,b)}
    if(p===2)for(let y=7,n=0;y<h;y+=9,n++)for(let x=(n%2)*5+4;x<w;x+=10){g.fillStyle=b;g.beginPath();g.arc(x,y,1.6,0,TAU);g.fill()}
    if(p===3)for(let x=4;x<w;x+=8.5)post(x,3,b);
    stitch(()=>{g.moveTo(3,h-6.4);g.lineTo(w-3,h-6.4);g.moveTo(3.2,3);g.lineTo(3.2,h-4);g.moveTo(w-3.2,3);g.lineTo(w-3.2,h-4)});
  }else if(shape==='towel'){
    const y=h*.72;if(p===3)for(let x=5;x<w;x+=10)post(x,4,b);bar(y,3,b);bar(y+5.5,8,b);bar(y+16,3,b);if(p===1){bar(h*.13,3,b);bar(h*.18,1.6,b)}if(p===0)for(let x=-2;x<w;x+=6){g.fillStyle=a;g.beginPath();g.moveTo(x,y+12);g.lineTo(x+3,y+7);g.lineTo(x+6,y+12);g.fill()}
    bar(h-7,9,b);g.strokeStyle=rgb(hex(deep),.4);g.lineWidth=.8;g.beginPath();for(let x=1;x<w;x+=2.4){g.moveTo(x,h-6.4);g.lineTo(x+(r()-.5),h+2)}g.stroke();
  }else if(shape==='sheet'){
    if(p%2===0)for(let x=7;x<w;x+=19){post(x,6,rgb(hex(b),.75));post(x+8,1.6,rgb(hex(b),.75))}else for(let y=13,n=0;y<h;y+=17,n++)for(let x=(n%2)*10+7;x<w;x+=20){g.fillStyle=b;for(let k=0;k<5;k++){g.beginPath();g.ellipse(x+2.6*Math.cos(k*TAU/5),y+2.6*Math.sin(k*TAU/5),2,2,0,0,TAU);g.fill()}g.fillStyle='#f2c14e';g.beginPath();g.arc(x,y,1.4,0,TAU);g.fill()}
    bar(h-15,1.4,rgb(hex(deep),.28));stitch(()=>{g.moveTo(2,h-12.6);g.lineTo(w-2,h-12.6)});
  }else if(shape==='tag'){
    g.strokeStyle='#8a5a2c55';g.lineWidth=1;g.beginPath();for(const y of [.46,.58,.70]){g.moveTo(w*.18,h*y);g.lineTo(w*(y>.6?.6:.82),h*y)}g.stroke();g.fillStyle='#c8553f';g.beginPath();g.arc(w*.5,h*.30,w*.095,0,TAU);g.fill();
  }
}
/** The weave: threads both ways, hardly seen, but without them it is plastic. */
const weave=(g,w,h,deep)=>{g.globalAlpha=.10;g.lineWidth=.34;g.strokeStyle='#ffffff';g.beginPath();for(let y=0;y<h+4;y+=1.4){g.moveTo(-2,y);g.lineTo(w+2,y)}g.stroke();g.strokeStyle=deep;g.beginPath();for(let x=0;x<w+2;x+=1.4){g.moveTo(x,-2);g.lineTo(x,h+4)}g.stroke();g.globalAlpha=1};
// ---- what the graphics card needs: the net of a piece, and its picture without any light, because light is worked out anew in every moment
const HOLD={sock:[.32,.58]},SOFT=new Set(['sock','cloth','shirt','trousers','towel','sheet']),nets=new Map,dyed=new Map,netFor=l=>{const k=l.shape+l.seed;let n=nets.get(k);if(!n)nets.set(k,n=netOf({...l,pegs:HOLD[l.shape]||l.pegs,stiff:l.shape==='sock'?120:0},g=>shapeOf(g,l,flat),lies(l),M));return n};
/** How deep its folds are in points: they grow towards the hem. A sock is round, as if a foot were still in it. */
const lies=l=>{const z=folds(l),deep={cloth:4.2,shirt:5,trousers:3.4,towel:4.6,sheet:7}[l.shape];return l.shape==='sock'?(u,v)=>7*Math.sqrt(Math.max(0,1-(2*(u-(v<.55?.44:.55))/(v<.55?.62:1))**2)):(u,v)=>z(u,v)*deep*(.35+.65*smooth(v*1.4))};
/** {base: the dyed and printed cloth, folds: the small creases as directions}, made once for each look. */
function dye(l){
  let o=dyed.get(l.key);if(o)return o;const {w,h,shape}=l,[a,b]=shape==='tag'?['#e7c793','#fff0d2']:TONES[l.tone],deep=blendHex(a,'#1d1a3a',.55),[c,g]=sheetOf(w+2*M,h+2*M),z=folds(l),r=seeded(l.seed*7+w),wave=Array.from({length:6},()=>[(r()-.5)*.9,.25+r()*.5,r()*TAU,.10+.12*r()]);
  g.translate(M,M);g.save();shapeOf(g,l,flat);g.clip();g.fillStyle=a;g.fillRect(-M,-M,w+2*M,h+2*M);print(g,l,a,b,deep);weave(g,w,h,deep);shapeOf(g,l,flat);g.lineWidth=2;g.strokeStyle=rgb(hex(deep),.20);g.stroke();g.restore();if(shape==='tag'){g.globalCompositeOperation='destination-out';g.beginPath();g.arc(w*.5,h*.115,2.4,0,TAU);g.fill();g.globalCompositeOperation='source-over'}
  const f=document.createElement('canvas'),W=f.width=Math.ceil(w+2*M),H=f.height=Math.ceil(h+2*M),q=f.getContext('2d'),d=q.createImageData(W,H),high=(x,y)=>{let n=1.5*z((x-M)/w,(y-M)/h);for(const [u,v,p,k] of wave)n+=k*Math.sin(x*u+y*v*.5+p+1.6*Math.sin(y*.06+p));return n};
  for(let y=0;y<H;y++)for(let x=0;x<W;x++){const n=(y*W+x)*4,k=high(x,y);d.data[n]=128-clamp((high(x+1,y)-k)*2.6,-1,1)*127;d.data[n+1]=128-clamp((high(x,y+1)-k)*2.6,-1,1)*127;d.data[n+2]=128+clamp(k*.42,-1,1)*127;d.data[n+3]=255}q.putImageData(d,0,0);f.raw=true;
  o={base:c,folds:f};dyed.set(l.key,o);if(dyed.size>150)dyed.delete(dyed.keys().next().value);return o;
}
const arts=new Map;
/** The picture of a piece, made once: {base, light, dark, shade, w, h}. light and dark are the folds a moment later, laid over it while it moves. */
export function artOf(l,night=false){
  const key=l.key+night;let o=arts.get(key);if(o)return o;const {w,h,shape}=l,[a,b]=shape==='tag'?['#e7c793','#fff0d2']:TONES[l.tone],deep=blendHex(a,'#1d1a3a',.55),z=folds(l),[c,g]=sheetOf(w+2*M,h+2*M);
  g.translate(M,M);
  if(shape==='ribbon')satin(g,l);else if(shape==='star')star(g,l);else{
    g.save();shapeOf(g,l,z);g.clip();const q=g.createLinearGradient(0,0,w*.7,h);q.addColorStop(0,blendHex(a,'#ffffff',.16));q.addColorStop(.6,a);q.addColorStop(1,blendHex(a,'#3a2a5a',.10));g.fillStyle=q;g.fillRect(-M,-M,w+2*M,h+2*M);print(g,l,a,b,deep);
    weave(g,w,h,deep);
    const [dark,light]=relief(l,z,shape==='tag'?.35:1);g.globalCompositeOperation='multiply';g.drawImage(dark,0,0,w,h);g.globalCompositeOperation='screen';g.drawImage(light,0,0,w,h);g.globalCompositeOperation='source-over';
    // Light falls from the upper left: that edge is bright, the other one turns away.
    shapeOf(g,l,z);g.lineWidth=2.6;g.strokeStyle=rgb(hex(deep),.30);g.save();g.translate(-.9,-1);g.stroke();g.restore();g.strokeStyle='#ffffff66';g.lineWidth=1.6;g.save();g.translate(.7,.8);g.stroke();g.restore();g.restore();
    if(shape==='towel'){g.strokeStyle=blendHex(b,deep,.12);g.lineWidth=1.1;g.beginPath();for(let x=2;x<w-1;x+=2.6){const y=h-2.6+2.6*z(x/w,1);g.moveTo(x,y-1);g.lineTo(x+.5*Math.sin(x),y+3.4)}g.stroke()}
    if(shape==='tag'){g.fillStyle='#fff9';g.beginPath();g.arc(w*.5,h*.115,2.6,0,TAU);g.fill()}
  }
  if(night){g.globalCompositeOperation='source-atop';const q=g.createLinearGradient(0,0,0,h);q.addColorStop(0,'#1a214f55');q.addColorStop(1,'#141a42a8');g.fillStyle=q;g.fillRect(-M,-M,w+2*M,h+2*M);g.globalCompositeOperation='source-over'}
  const over=n=>{const [k,q]=sheetOf(w+2*M,h+2*M,1);q.drawImage(c,0,0,w+2*M,h+2*M);q.globalCompositeOperation='source-in';if(shape==='star'||shape==='ribbon'){q.fillStyle=n?'#ffffff':'#1b1f4a';q.fillRect(0,0,w+2*M,h+2*M);return k}q.drawImage(relief({...l,seed:l.seed+5},folds({...l,seed:l.seed+5}),1.5,true)[n],M,M,w,h);return k};
  const [s,e]=sheetOf(w+40,h+40,.75);e.filter='blur(5px)';e.drawImage(c,20-M,20-M,w+2*M,h+2*M);e.filter='none';e.globalCompositeOperation='source-in';e.fillStyle=night?'#03071c':'#26476a';e.fillRect(0,0,w+40,h+40);
  o={base:c,dark:over(0),light:over(1),shade:s,w,h};arts.set(key,o);if(arts.size>150)arts.delete(arts.keys().next().value);return o;
}
/** Folds as light and shadow, two small pictures: [dark for multiply, light for screen]. flat: without colour of its own, to lay over a moving piece. */
function relief({w,h},z,k=1,flat=false){
  const W=Math.ceil(w/2),H=Math.ceil(h/2),out=[0,1].map(()=>{const c=document.createElement('canvas');c.width=W;c.height=H;return c}),[d,l]=out.map(c=>c.getContext('2d').createImageData(W,H)),row=Array.from({length:H+1},(_,y)=>Float32Array.from({length:W+1},(_,x)=>z(x/W,y/H)));
  for(let y=0;y<H;y++)for(let x=0;x<W;x++){const a=row[y][x],n=(y*W+x)*4,b=k*(((row[y][x+1]-a)*W/w*4.6+(row[y+1][x]-a)*H/h*2.4)+.10*a-.03),t=clamp(Math.abs(b));d.data[n]=flat?24:52;d.data[n+1]=flat?22:40;d.data[n+2]=flat?66:96;l.data[n]=l.data[n+1]=l.data[n+2]=255;d.data[n+3]=b<0?t*(flat?150:160):0;l.data[n+3]=b>0?t*(flat?190:120):0}
  out[0].getContext('2d').putImageData(d,0,0);out[1].getContext('2d').putImageData(l,0,0);return out;
}
/** A ribbon of satin, tied around the rope: it stays where it is. */
const SATIN=['#0d4a45','#1f8478','#7fd6c6'];
function satin(g,{w,h}){
  const c=SATIN,tail=(x0,x1,len,turn)=>{const W=8.6,pts=[];for(let n=0;n<=16;n++){const v=n/16;pts.push([mix(x0,x1,v)+turn*Math.sin(v*5.2)*2.2,8+v*(len-8),W*(.62+.38*smooth(v*3))*(1-.16*Math.abs(Math.sin(v*5.2+.6)))])}g.beginPath();pts.forEach(([x,y,q],n)=>g[n?'lineTo':'moveTo'](x-q/2,y));const e=pts.at(-1);g.lineTo(e[0]-e[2]/2,e[1]+1);g.lineTo(e[0],e[1]-5);g.lineTo(e[0]+e[2]/2,e[1]+1);for(const [x,y,q] of [...pts].reverse())g.lineTo(x+q/2,y);g.closePath();
    const q=g.createLinearGradient(0,8,0,len);for(let n=0;n<=8;n++){const s=.5+.5*Math.sin(n/8*9.4*len/70+(turn>0?0:2));q.addColorStop(n/8,s<.5?blendHex(c[0],c[1],s*2):blendHex(c[1],c[2],(s-.5)*1.1))}g.fillStyle=q;g.fill();g.strokeStyle='#0a3a3655';g.lineWidth=.6;g.stroke();g.strokeStyle='#ffffff55';g.lineWidth=.7;g.beginPath();pts.forEach(([x,y,q],n)=>g[n?'lineTo':'moveTo'](x-q*.32,y));g.stroke()};
  tail(w*.52,w*.70,h*.86,1);tail(w*.48,w*.32,h,-1);knot(g,w);
}
/** Its two loops and the knot between them. */
function knot(g,w){
  const c=SATIN;for(const s of [-1,1]){g.save();g.translate(w/2,5);g.scale(s,1);const q=g.createLinearGradient(0,-6,13,7);q.addColorStop(0,c[1]);q.addColorStop(.45,c[2]);q.addColorStop(1,c[0]);g.fillStyle=q;g.beginPath();g.moveTo(1,-1);g.bezierCurveTo(5,-9,14.5,-9,13.5,-1);g.bezierCurveTo(13.5,6,6,6.5,1,2);g.closePath();g.fill();g.fillStyle='#0a3a3690';g.beginPath();g.moveTo(3,0);g.bezierCurveTo(6,-4,10.5,-4,10,-.4);g.bezierCurveTo(9.6,2.6,6,2.8,3,0);g.fill();g.restore()}
  const q=g.createLinearGradient(w/2-4,0,w/2+4,9);q.addColorStop(0,c[2]);q.addColorStop(.5,c[1]);q.addColorStop(1,c[0]);g.fillStyle=q;g.beginPath();g.roundRect(w/2-3.8,.2,7.6,9.4,3);g.fill();
}
/** A folded paper star on a thread, for a day that has a name of its own. */
function star(g,{w,h}){
  const R=w*.46,x=w/2,y=h-R;g.strokeStyle='#8a6a3a';g.lineWidth=.9;g.beginPath();g.moveTo(x,0);g.lineTo(x,y-R);g.stroke();for(let j=0;j<10;j++){const a=-PI/2+j*TAU/10,b=a+TAU/10,ra=j%2?R*.47:R,rb=j%2?R:R*.47;g.beginPath();g.moveTo(x,y);g.lineTo(x+ra*Math.cos(a),y+ra*Math.sin(a));g.lineTo(x+rb*Math.cos(b),y+rb*Math.sin(b));g.closePath();const lit=Math.cos((a+b)/2+PI*.75)*.5+.5;g.fillStyle=blendHex(j%2?'#d99022':'#e9ab38','#fff0b8',lit*.85);g.fill();g.strokeStyle=g.fillStyle;g.lineWidth=.4;g.stroke()}
}
let pegs={},knots={};const KNOT=[34,20],knotOf=night=>knots[night]??=(()=>{const [w,h]=KNOT,[c,g]=sheetOf(w,h,4);g.translate(0,3);knot(g,w);if(night){g.globalCompositeOperation='source-atop';g.fillStyle='#141a4288';g.fillRect(0,-3,w,h)}return c})();
const PEG=[11,27],pegOf=night=>pegs[night]??=(()=>{
  const [w,h]=PEG,[c,g]=sheetOf(w,h,4),q=g.createLinearGradient(1,0,w-1,0);q.addColorStop(0,'#a9743e');q.addColorStop(.25,'#efc896');q.addColorStop(.62,'#d8a366');q.addColorStop(1,'#87572b');g.fillStyle=q;g.beginPath();g.moveTo(2.4,1.4);g.quadraticCurveTo(5.5,.2,8.6,1.4);g.lineTo(9.8,11);g.lineTo(9,25.4);g.quadraticCurveTo(5.5,27.4,2,25.4);g.lineTo(1.2,11);g.closePath();g.fill();
  g.strokeStyle='#7a4c2466';g.lineWidth=.5;g.beginPath();for(const x of [3.4,5,7.2]){g.moveTo(x,2);g.quadraticCurveTo(x+.6,12,x-.2,25.4)}g.stroke();g.fillStyle='#6b421f55';g.beginPath();g.ellipse(5.5,19.4,4.2,1.3,0,0,TAU);g.fill();
  for(const y of [9.6,11.6,13.4]){g.strokeStyle='#5c6670';g.lineWidth=1.5;g.beginPath();g.moveTo(.6,y);g.quadraticCurveTo(5.5,y+1.5,10.4,y);g.stroke();g.strokeStyle='#e9eff3';g.lineWidth=.6;g.beginPath();g.moveTo(1.6,y-.3);g.quadraticCurveTo(5,y+.9,7,y+.6);g.stroke()}
  if(night){g.globalCompositeOperation='source-atop';g.fillStyle='#141a4266';g.fillRect(0,0,w,h)}return c})();

// ---- cloth that hangs: a chain of points from the pegs down, each as heavy as the next, moved by air and by its own weight
function make(look,k=1){return{s:loom()&&SOFT.has(look.shape)?sway(netFor(look)):null,look,k,K:k,X:new Float64Array(NODES),Y:new Float64Array(NODES),Z:new Float64Array(NODES),U:new Float64Array(NODES),V:new Float64Array(NODES),W:new Float64Array(NODES),x:0,tx:0,vx:0,ax:0,ay:0,av:0,au:0,held:0,grip:1,seen:1,lit:0,state:'hang',batch:0,slope:0,phase:hash(look.key)%628/100}}
const long=p=>p.look.h*p.k,plumb=(p,x,y)=>{const s=long(p)/(NODES-1);p.rest=0;for(let j=0;j<NODES;j++){p.X[j]=x;p.Y[j]=y+j*s;p.Z[j]=p.U[j]=p.V[j]=p.W[j]=0}if(p.s){put(p.s,x,y,p.k);spine(p)}};
/** The middle of real cloth, for everybody who asks where the piece is. */
const spine=p=>{const {P,net}=p.s;for(let j=0;j<NODES;j++){const i=net.spine[j]*3;p.X[j]=P[i];p.Y[j]=P[i+1];p.Z[j]=P[i+2]}};
/** Where its pegs are: beside each other on the rope, close together in a hand. */
const pinsOf=(p,x,y,rope)=>{const l=p.s.net.pegs,out=p.pin?.length===2*l.length?p.pin:p.pin=new Float32Array(2*l.length),w=p.look.w*p.k*TIGHT*(1-.70*p.held);for(let n=0;n<l.length;n++){const X=x+(l[n]-.5)*w;out[2*n]=X;out[2*n+1]=rope?rope(X)-1:y+Math.abs(l[n]-.5)*w*.12}return out};
/** The whole piece to another place, without a swing. */
export const move=(p,x,y)=>{for(let j=0;j<NODES;j++){p.X[j]+=x;p.Y[j]+=y}if(p.s)shift(p.s,x,y)};
const still=(p,x,y)=>{const far=Math.abs(x-(p.lx??1e9))+Math.abs(y-(p.ly??1e9))+Math.abs(p.k-(p.lk??0))*40;p.lx=x;p.ly=y;p.lk=p.k;if(far>.02)p.rest=0;return ++p.rest>36};
/** A piece that did not hang on the line before, out of the basket. */
export const piece=(look,x,y)=>{const p=make(look,.8);plumb(p,x,y);return p};
/** Where the hand goes, most of the cloth goes with it at once: air holds back the rest. */
const along=(p,x,y,q=.72)=>{if(p.s)shift(p.s,x*q,y*q);for(let j=1;j<NODES;j++){p.X[j]+=x*q;p.Y[j]+=y*q}};
const A=new Float64Array(NODES),B=new Float64Array(NODES),C=new Float64Array(NODES);
/** One small step. fx, fz: the air at its lower end, across and towards us. */
function hangOn(p,ax,ay,h,fx,fz){
  const {X,Y,Z,U,V,W}=p,s=long(p)/(NODES-1),calm=p.look.shape==='ribbon'?3:2.2;
  for(let j=1;j<NODES;j++){const q=.35+.65*j/(NODES-1),stay=Math.exp(-h*(calm+(Math.abs(U[j])+Math.abs(W[j]))/170));A[j]=X[j];B[j]=Y[j];C[j]=Z[j];U[j]=clamp((U[j]+fx*q*h)*stay,-2600,2600);V[j]=clamp((V[j]+FALL*h)*stay,-2600,2600);W[j]=clamp((W[j]+(fz*q-Z[j]*5)*h)*stay,-1500,1500);X[j]+=U[j]*h;Y[j]+=V[j]*h;Z[j]+=W[j]*h}
  X[0]=ax;Y[0]=ay;Z[0]=0;
  for(let n=0;n<4;n++)for(let j=1;j<NODES;j++){const x=X[j]-X[j-1],y=Y[j]-Y[j-1],z=Z[j]-Z[j-1],d=Math.sqrt(x*x+y*y+z*z)||1,o=(d-s)/d*(j===1?1:.5);X[j]-=x*o;Y[j]-=y*o;Z[j]-=z*o;if(j>1){X[j-1]+=x*o;Y[j-1]+=y*o;Z[j-1]+=z*o}}
  // Cloth does not break in the middle: every part follows the one above a little. Paper does not bend at all.
  const firm=p.look.shape==='star'||p.look.shape==='tag'?1:.24;
  for(let j=2;j<NODES;j++){X[j]+=(2*X[j-1]-X[j-2]-X[j])*firm;Y[j]+=(2*Y[j-1]-Y[j-2]-Y[j])*firm;Z[j]+=(2*Z[j-1]-Z[j-2]-Z[j])*firm*.7;const x=X[j]-X[j-1],y=Y[j]-Y[j-1],z=Z[j]-Z[j-1],d=Math.sqrt(x*x+y*y+z*z)||1;X[j]=X[j-1]+x/d*s;Y[j]=Y[j-1]+y/d*s;Z[j]=Z[j-1]+z/d*s}
  for(let j=1;j<NODES;j++){U[j]=(X[j]-A[j])/h;V[j]=(Y[j]-B[j])/h;W[j]=(Z[j]-C[j])/h}
}
/** A value of the chain, softly from point to point. */
const curve=(a,v)=>{const q=clamp(v)*(NODES-1),i=Math.min(NODES-2,q|0),u=q-i,p0=a[Math.max(0,i-1)],p1=a[i],p2=a[i+1],p3=a[Math.min(NODES-1,i+2)];return .5*((2*p1)+(p2-p0)*u+(2*p0-5*p1+4*p2-p3)*u*u+(3*p1-p0-3*p2+p3)*u*u*u)};
const tint=(...l)=>l.map(c=>Float32Array.from(hex(c),v=>v/255)),TEAL=tint(...SATIN),GOLD=tint('#b8741a','#f0b544','#fff2bd'),CARD={N:NODES*2,uv:Float32Array.from({length:NODES*4},(_,n)=>n%4===0?0:n%4===2?1:(n>>2)/(NODES-1)),tris:Uint16Array.from({length:(NODES-1)*6},(_,n)=>(n/6|0)*2+[0,1,2,1,3,2][n%6])};
/** What the graphics card draws for a piece: cloth, the two tails of a ribbon, a folded star, a paper tag. dx, dy: where its canvas begins. */
function drawn(p,t,dx=0,dy=0,out=[]){
  const {look,k,X,Y,Z}=p,all={x:dx,y:dy,seen:clamp(p.seen),lit:p.lit};if(p.s){out.push({s:p.s,art:dye(look),...all});return out}
  if(look.shape==='ribbon'){for(const s of [1,-1]){const len=s>0?.86:1,w=p.phase+s*1.4,open=v=>(1.2+5.6*v+1.9*Math.sin(v*5.2+w))*s*k;const own=s>0?'a':'b';out.push({kind:1,rows:14,tint:TEAL,...all,points:(p.tails||(p.tails={}))[own]=band(v=>curve(X,v*len)+open(v)+dx,v=>curve(Y,v*len)+4*k*(1-v)+dy,v=>s*.30+(1.05*Math.sin(v*4.4+w+t*1.1)+(Z[NODES-1]-Z[0])*.012)*smooth(v*1.8+.12),v=>(3+1.7*smooth(v*3))*k,14,p.tails[own])})}return out}
  if(look.shape==='star'){const R=look.w*.46*k,v=1-R/long(p);out.push({kind:2,tint:GOLD,...all,points:folded(curve(X,v)+dx,curve(Y,v)+dy,R,.30+.55*Math.sin(t*.7+p.phase)*(p.air??1),Math.atan2(X[0]-X[NODES-1],Y[NODES-1]-Y[0]))});return out}
  // A tag of stiff paper: a flat card that turns a little on its peg.
  const c=p.card||(p.card={net:CARD,P:new Float32Array(NODES*6),D:new Float32Array(NODES*6),O:new Float32Array(NODES*2)}),a=.34*Math.sin(t*1.3+p.phase)*(p.air??1)-.10,ca=Math.cos(a),sa=Math.sin(a),half=look.w*k/2,e=X[NODES-1]-X[0],f=Y[NODES-1]-Y[0],q=Z[NODES-1]-Z[0],l=Math.hypot(e,f)||1,tx=e/l,ty=f/l;
  for(let j=0;j<NODES;j++)for(const s of [0,1]){const i=(j*2+s)*3,u=(s*2-1)*half;c.P[i]=X[j]+u*ca*ty;c.P[i+1]=Y[j]-u*ca*tx;c.P[i+2]=Z[j]+u*sa;c.D[i]=-sa*ty;c.D[i+1]=sa*tx-q/l*.8;c.D[i+2]=ca}
  out.push({s:c,art:dye(look),rough:.12,...all});return out;
}
/** The thread of a star, the bow of a ribbon: what is drawn by hand around it. */
function around(g,p,night,late,dx=0,dy=0){
  const {X,Y,look,k}=p;g.globalAlpha=clamp(p.seen);if(look.shape==='star'&&!late){g.strokeStyle=night?'#a99a86':'#8a6a3a';g.lineWidth=1;g.beginPath();g.moveTo(X[0]+dx,Y[0]+dy);g.lineTo(curve(X,1-2*look.w*.46*k/long(p))+dx,curve(Y,1-2*look.w*.46*k/long(p))+1+dy);g.stroke()}
  if(look.shape==='ribbon'&&late){const [w,h]=KNOT,s=k*1.02;g.save();g.translate(X[0]+dx,Y[0]+dy);g.rotate(p.slope*.7);g.scale(s,s);g.drawImage(knotOf(night),-w/2,-7.4,w,h);g.restore()}g.globalAlpha=1;
}
/** Draws it in slices from the top down, for a computer without a graphics card, so it bends like cloth. z: device points for one point. */
function drape(g,z,p,night,dx=0,dy=0,shadow=false){
  const o=artOf(p.look,night),m=shadow?20:M,img=shadow?o.shade:o.base,tw=img.width,th=img.height,H=o.h,stiff=p.look.shape==='star'||p.look.shape==='tag',N=shadow||stiff?1:p.held>.02?30:clamp(Math.round(long(p)/8),6,18),k=p.k*(1+.05*p.lit),one=p.look.pegs.length<2,{X,Y,Z}=p,at=[];
  for(let n=0;n<=N;n++){
    const v=(n/N*(H+2*m)-m)/H,q=clamp(v)*(NODES-1),i=Math.min(NODES-2,q|0),u=q-i,c=a=>{const p0=a[Math.max(0,i-1)],p1=a[i],p2=a[i+1],p3=a[Math.min(NODES-1,i+2)];return .5*((2*p1)+(p2-p0)*u+(2*p0-5*p1+4*p2-p3)*u*u+(3*p1-p0-3*p2+p3)*u*u*u)};const d=a=>{const p0=a[Math.max(0,i-1)],p1=a[i],p2=a[i+1],p3=a[Math.min(NODES-1,i+2)];return .5*((p2-p0)+2*(2*p0-5*p1+4*p2-p3)*u+3*(3*p1-p0-3*p2+p3)*u*u)};let x=c(X),y=c(Y);const zz=c(Z),e=d(X),f=d(Y),l=Math.hypot(e,f)||1;
    if(v<0||v>1){const o=(v<0?v:v-1)*H*p.k;x+=e/l*o;y+=f/l*o}
    // Held in the hand it falls together at the top. On two pegs its rows stay as the rope runs, on one it turns with its own weight.
    const pinch=shadow?1-.2*p.held:1-p.held*(.46*Math.exp(-Math.max(0,v)*3.4)+.06),half=(o.w+2*m)*k/2*pinch*(1+zz/620),turn=one?1:mix(.10,1,p.held),sx=half*mix(1,f/l,turn),sy=half*(turn*-e/l+p.slope*(1-turn)*(1-.8*clamp(v)));at.push(x+dx,y+dy,sx,sy,d(Z)/(long(p)/(NODES-1)),v);
  }
  const sh=th/N;
  for(let n=0;n<N;n++){const j=n*6,sx=(at[j+2]+at[j+8])/2,sy=(at[j+3]+at[j+9])/2,x0=at[j]-sx,y0=at[j+1]-sy,x1=at[j+6]-sx,y1=at[j+7]-sy,more=n<N-1?p.held>.02?Math.min(sh*2.2,(N-1-n)*sh):Math.min(sh*.4,7):0;
    g.setTransform(z*2*sx/tw,z*2*sy/tw,z*(x1-x0)/sh,z*(y1-y0)/sh,z*x0,z*y0);g.drawImage(img,0,n*sh,tw,sh+more,0,0,tw,sh+more);if(shadow)continue;
    const b=at[j+4]*1.25+.30*p.lit*(1-at[j+5]*.5);if(Math.abs(b)>.05){const t=b>0?o.light:o.dark,q=t.width/tw,a=g.globalAlpha;g.globalAlpha=a*Math.min(one&&p.look.shape!=='sock'?.42:.85,Math.abs(b));g.drawImage(t,0,n*sh*q,t.width,(sh+more)*q,0,0,tw,sh+more);g.globalAlpha=a}}
  g.setTransform(z,0,0,z,0,0);
}
/** A small picture of the piece, to stand beside its words. */
export function picture(canvas,l,night=false){
  const m=loom();if(m&&SOFT.has(l.shape)){const w=canvas.width,h=canvas.height,g=canvas.getContext('2d'),s=sway(netFor(l)),k=Math.min(w/(l.w*1.10),h/(l.h*1.13));put(s,w/2,h*.02+k*l.h*.04,k);g.setTransform(1,0,0,1,0,0);g.clearRect(0,0,w,h);m.draw(g,[{s,x:0,y:0,art:dye(l),rough:.7}],w,h,1,{night,shadow:[2.4,4],dark:.36,blur:1.3});return}
  const o=artOf(l,night),w=canvas.width,h=canvas.height,g=canvas.getContext('2d'),W=o.w+2*M,H=o.h+2*M,k=Math.min(w/W,h/H);g.setTransform(1,0,0,1,0,0);g.clearRect(0,0,w,h);g.imageSmoothingQuality='high';g.drawImage(o.base,(w-W*k)/2,(h-H*k)/2,W*k,H*k)}

// ---- a small bird. It sits where a day is free, looks around, and flies off when somebody comes near
function bird(S,air){
  let on=false,x=0,y=0,u=0,v=0,tx=0,face=1,turn=1,head=0,want=0,wait=0,flap=0,seen=0,hop=0,hv=0,away=0;const r=seeded(77);
  return{get there(){return on&&!air()&&hop<1},get x(){return x},
    /** Where it may sit, or null: then it leaves. */
    step(dt,t,at,rope,near,W){
      if(away>0)away-=dt;const may=at!=null&&away<=0&&!near;if(!on&&may){on=true;tx=at;face=turn=at<W/2?-1:1;x=at-face*250;y=Math.max(34,rope(at)-30);u=v=0;air(true);if(S.still){x=at;y=rope(at);air(false)}}
      if(!on){seen=0;return}
      if(may&&Math.abs(at-tx)>30&&!air()){tx=at;air(true)}else if(may)tx=at;
      if(!may&&!away){away=S.still?0:4.5;air(true);if(S.still){on=false;return}}
      if(air()){
        flap+=dt*(away>0?58:46);if(away>0){u+=(turn*560-u)*dt*4.5;v+=(-34-v)*dt*3;x+=u*dt;y=Math.max(33,y+v*dt);seen-=dt*(Math.abs(x-tx)>90?2.4:.5);if(seen<=0){on=false;air(false)}}
        else{const X=tx-x,Y=rope(tx)-(Math.abs(X)>26?16:0)-y;u+=(X*26-u*9.4)*dt;v+=(Y*40-v*11)*dt;x+=u*dt;y+=v*dt;seen=Math.min(1,seen+dt*2.6);if(Math.abs(X)>6)turn=Math.sign(X);if(Math.abs(X)<2.5&&Math.abs(rope(tx)-y)<3){air(false);return 1}}
      }else{x+=(tx-x)*Math.min(1,dt*8);seen=Math.min(1,seen+dt*3);wait-=dt;if(wait<0&&!S.still){wait=S.night?6:.7+2.6*r();const q=r();if(q<.42)want=(r()-.5)*.9;else if(q<.62)turn*=-1;else if(q<.8&&!S.night)hv=74}hv-=420*dt;hop=Math.max(0,hop+hv*dt);if(!hop)hv=Math.max(0,hv);y=rope(x)-2}
      face+=(turn-face)*Math.min(1,dt*13);head+=(want-head)*Math.min(1,dt*15);
    },
    paint(g,k,t,slope){
      if(!on||seen<=0)return;const fly=air(),night=S.night,s=k*(Math.abs(face)<.25?.25*Math.sign(face||1):face),puff=S.still?0:.35*Math.sin(t*2.1),c=(a,b)=>blendHex(a,'#181d4a',night?.46+(b||0):0),fill=(q,fn)=>{g.fillStyle=q;g.beginPath();fn();g.fill()};
      g.save();g.globalAlpha=clamp(seen);g.translate(x,y-hop);g.rotate(fly?-.12*Math.sign(face):slope*.6);g.scale(s,k);const q=(x0,y0,x1,y1,a,b)=>{const l=g.createLinearGradient(x0,y0,x1,y1);l.addColorStop(0,c(a));l.addColorStop(1,c(b));return l};
      if(!fly){g.strokeStyle=c('#7a4a3a');g.lineWidth=1.1;g.lineCap='round';g.beginPath();g.moveTo(-.6,-4);g.lineTo(-1.2,.6+hop*.4);g.moveTo(3,-4);g.lineTo(3.2,.6+hop*.4);g.stroke()}
      // Tail, body, breast, head.
      fill(q(-22,-6,-6,-9,'#5d4a45','#8b6a55'),()=>{const e=fly?2:0;g.moveTo(-7,-11);g.lineTo(-21.5,-5.6-e);g.lineTo(-20.6,-2.6-e);g.lineTo(-6,-5.4);g.closePath()});
      fill(q(-4,-20,2,-1,'#a07a5e','#e9d6bd'),()=>{g.moveTo(-10,-8.4);g.bezierCurveTo(-7.4,-15,-1.5,-20.4,5,-22);g.bezierCurveTo(13,-22,15.2,-14,12.4,-8.6-puff);g.bezierCurveTo(9.6,-3,3,-1.6+puff*.4,-2,-2.4);g.bezierCurveTo(-7,-3.4,-10,-5.6,-10,-8.4)});
      fill(q(5,-20,10,-5,'#ef8a5c','#f2b48c'),()=>{g.moveTo(6.4,-20);g.bezierCurveTo(13.6,-20,15,-13.6,12.4,-8.8-puff);g.bezierCurveTo(10.6,-5.4,7,-4.6,4.4,-6.4);g.bezierCurveTo(3.4,-11,3.6,-16,6.4,-20)});
      g.save();g.translate(8.2,-20.6);g.rotate(head*.45);fill(c('#d99a3a'),()=>{g.moveTo(5.4,-3.1);g.lineTo(10.6,-1.3);g.lineTo(5.4,.7);g.closePath()});fill(q(-3,-7,2,6,'#a98466','#7f6350'),()=>g.ellipse(0,-1.6,6.7,6.3,0,0,TAU));fill(c('#ee8558'),()=>{g.moveTo(1,-3.6);g.bezierCurveTo(4,-5.4,6.8,-3.6,6.6,-.8);g.bezierCurveTo(6,3.4,2,4.8,-.6,4.4);g.bezierCurveTo(-1,1,-.6,-1.8,1,-3.6)});
      if(night&&!fly){g.strokeStyle='#0d1030';g.lineWidth=1;g.beginPath();g.arc(2.2,-3,1.5,.2,PI-.2);g.stroke()}else{fill('#1b1622',()=>g.arc(2.3,-2.8,1.35,0,TAU));fill('#ffffff',()=>g.arc(1.9,-3.3,.45,0,TAU))}g.restore();
      // The wing: folded on the back, or beating.
      if(fly){const b=Math.sin(flap);fill(q(-6,-12-16*b,4,-10,'#6d5449','#a9836a'),()=>{g.moveTo(6,-14);g.bezierCurveTo(3,-16-12*b,-3,-17-24*b,-13,-14-28*b);g.quadraticCurveTo(-12,-12-14*b,-7,-10-3*b);g.quadraticCurveTo(1,-8,6,-14)})}
      else{fill(q(-8,-15,3,-7,'#7d6152','#98755d'),()=>{g.moveTo(5,-15.6);g.bezierCurveTo(1,-18,-6,-14.5,-14.6,-6.4);g.bezierCurveTo(-7,-5.6,3.4,-6.4,5,-15.6)});g.strokeStyle=c('#e2c7a6');g.lineWidth=.8;g.beginPath();g.moveTo(-9.6,-9);g.quadraticCurveTo(-2,-8.6,1.8,-12.2);g.moveTo(-6.6,-11.6);g.quadraticCurveTo(-1.4,-11,2,-14);g.stroke()}
      g.restore();
    }};
}

// ---- the line
/** S: {night, still, side: from the edge to a wheel, mode: 'week' or 'day', day: the open one, last: the one before it, from, to: its minutes, count: how many days, wide: the share of each, perch: the day where the bird sits}. All places in points of the canvas. */
export function line(S){
  const all=new Map,N=96,y=new Float64Array(N+1),v=new Float64Array(N+1),load=new Float64Array(N+1),r=seeded(4);let W=0,H=0,x0=0,x1=1,y0=44,R=14,dx=1,batch=0,roll=0,from=0,past=1,hot='',ghost=null,items=[],first=true,time=0,lost=0,side=0,air=false;const guest=bird(S,q=>q===undefined?air:air=q);const hand={x:0,y:0,px:0,py:0,u:0,v:0,on:false};
  const K=()=>clamp((x1-x0)/(S.count||7)/164,.42,1.6),low=(l,k)=>Math.min(k,Math.max(.4,(H-y0-R-46)/l.h)),ropeAt=x=>{const q=clamp((x-x0)/dx,0,N),i=Math.min(N-1,q|0);return y0+mix(y[i],y[i+1],q-i)},slope=x=>(ropeAt(x+14)-ropeAt(x-14))/28,far=()=>W+40,weight=p=>({sock:.03,cloth:.045,shirt:.075,trousers:.09,towel:.12,sheet:.17,ribbon:.018,star:.012,tag:.02})[p.look.shape]*(x1-x0)*Math.min(1.3,p.k/K());
  /** The places of everything: side by side in its day, or at its hour when one day is open. Where there is little room, pieces get smaller and then overlap. */
  function places(){
    const k=K(),list=[...items];if(ghost)list.push({...ghost,key:'*',ghost:true});const out=new Map,w=a=>a.look.w*k,room=x1-x0;
    if(S.mode==='day'){
      const all=list.filter(a=>a.day===S.day).sort((a,b)=>(a.at??1e4)-(b.at??1e4)||a.n-b.n),at=a=>a.at==null?1:clamp((a.at-S.from)/(S.to-S.from)),want=all.map(a=>x0+10+(room-20)*at(a));let big=clamp(room/Math.max(1,all.reduce((n,a)=>n+w(a)+10,0)),.6,1.7),X;
      // As large as the room allows, but every piece stays near its hour.
      for(;;big-=.08){const half=all.map(a=>w(a)*big/2);X=[...want];for(let n=0;n<60;n++){for(let j=1;j<all.length;j++){const need=(half[j]+half[j-1])*.86+2,d=need-(X[j]-X[j-1]);if(d>0){X[j]+=d/2;X[j-1]-=d/2}}for(let j=0;j<all.length;j++)X[j]=clamp(X[j],x0+half[j]+4,x1-half[j]-4)}if(big<.8||all.every((a,j)=>a.at==null||Math.abs(X[j]-clamp(want[j],x0+half[j]+4,x1-half[j]-4))<46))break}
      all.forEach((a,j)=>out.set(a.key,[X[j],low(a.look,k*big)]));return out;
    }
    const days=S.count||7,wide_=S.wide?.length===days?S.wide:Array(days).fill(1),part=room/wide_.reduce((a,b)=>a+b,0);let left=x0;
    for(let d=0;d<days;d++){
      const col=part*wide_[d],a0=d?0:R*.9,a1=d<days-1?0:R*.9,inner=col-14-a0-a1,mid=left+(col+a0-a1)/2;left+=col;const all=list.filter(a=>a.day===d).sort((a,b)=>(a.at??1e4)-(b.at??1e4)||a.n-b.n);if(!all.length)continue;const sum=all.reduce((n,a)=>n+w(a),0),gap=9*k,need=sum+gap*(all.length-1),q=clamp(inner/(need*(all.length>1?.88:1)),.80,1.5),wide=sum*q,free=inner-wide,step=all.length>1?Math.min(free/(all.length-1),26*k):0;let x=mid-(wide+step*(all.length-1))/2;
      for(const a of all){const b=w(a)*q;out.set(a.key,[x+b/2,low(a.look,k*q)]);x+=b+step}
    }return out;
  }
  function lay(now=false){const at=places();for(const [key,p] of all){if(p.state==='gone'||p.batch!==batch)continue;const a=at.get(key);if(!a){continue}p.tx=a[0];p.K=a[1];if(now){p.x=p.tx;p.k=p.K;p.vx=0}}if(ghost)ghost.x=at.get('*')?.[0]}
  function fit(w,h){W=w;H=h;const s=side=S.side;R=clamp(s*.24,8,15);y0=S.top??16+2*R;x0=s;x1=w-s;dx=(x1-x0)/N;for(const p of all.values())p.moved=true;lay(true);for(const p of all.values())if(p.state==='hang')plumb(p,p.x,ropeAt(p.x));if(first){for(let n=0;n<900;n++)rope(1/240);first=false}}
  function rope(h){
    // Tension grows with the length of the line, so a wave needs the same second from post to post on every window.
    const L=x1-x0,T=1.25*L*L,g=205,die=Math.exp(-h*1.5);
    for(let j=1;j<N;j++){const m=dx+load[j];v[j]=(v[j]+(T*(y[j-1]+y[j+1]-2*y[j])/dx+m*g)/m*h)*die}for(let j=1;j<N;j++){v[j]+=(v[j-1]+v[j+1]-2*v[j])*Math.min(.22,h*22);y[j]+=v[j]*h}
  }
  /** The middle of a day on the line. */
  const middle=d=>{const n=S.count||7,l=S.wide?.length===n?S.wide:Array(n).fill(1),all=l.reduce((a,b)=>a+b,0);return x0+(x1-x0)*(l.slice(0,d).reduce((a,b)=>a+b,0)+l[d]/2)/all};
  const push=(x,f,wide=2)=>{const q=Math.round((x-x0)/dx);for(let j=-wide;j<=wide;j++)if(q+j>0&&q+j<N)v[q+j]+=f*(1-Math.abs(j)/(wide+1))};
  return{
    get W(){return W},get hot(){return hot},set hot(k){hot=k||''},get pieces(){return all},
    /** What hangs there now. how: '' (one thing changed), 'turn' with dir (another week), 'open' and 'back' (one day alone, all days). */
    set(list,how='',dir=1){
      items=list.map((a,n)=>({...a,n,look:lookOf(a)}));
      // Another week: what hangs here runs off with the rope. Who turns back at once meets the same pieces again.
      if(how==='turn'){const old=[...all];all.clear();batch+=dir;for(const [key,p] of old)all.set(p.state==='gone'?key:p.batch===batch?p.name:p.name+'~'+p.batch,p);from=roll;past=S.still?1:0}
      const at=W?places():new Map,keep=new Set(items.map(a=>a.key));
      for(const a of items){
        let p=all.get(a.key);if(S.mode==='day'&&a.day!==S.day){if(p&&p.state!=='gone'){p.state='out';p.tx=a.day<S.day?-far()*.25:W+far()*.25}continue}const [x,k]=at.get(a.key)||[0,1];
        if(p&&p.state!=='gone'){if(p.look.key!==a.look.key){const x=p.X[0],y=p.Y[0],q=make(a.look,k);p.look=a.look;p.s=q.s;p.K=k;plumb(p,x,y)}if(p.state==='out')p.state='hang';p.tx=x;p.K=k;continue}
        p=make(a.look,k);p.batch=batch;p.x=p.tx=x;p.K=k;p.name=a.key;all.set(a.key,p);
        if(how==='back'){p.x=a.day<S.last?-60:W+60;plumb(p,p.x,y0)}else if(how||!W){plumb(p,x+(p.batch-roll)*far(),W?ropeAt(x):y0);for(let j=1;j<NODES;j++)p.U[j]=-40-20*r();if(p.s)blow(p.s,-60-60*r(),40)}else{p.state='fall';p.seen=0;p.ax=x;p.ay=ropeAt(x)-70;p.av=0;plumb(p,x,p.ay)}p.moved=!W;
      }
      for(const [key,p] of all)if(p.batch===batch&&!keep.has(key)&&p.state!=='gone'&&!key.includes('~')){if(p.state==='out')continue;p.state='gone';p.ax=p.X[0];p.ay=p.Y[0];p.av=-60;all.delete(key);all.set(key+'~g'+ ++lost,p);push(p.x,-90)}
      if(W)lay(false);
    },
    /** Room for a piece that is held over this place: {day, at, look} or null. */
    ghost(a){if(!a&&!ghost)return;ghost=a?{...a,n:99}:null;if(W)lay()},
    /** Into the hand: the piece leaves the line, which jumps up without it. */
    take(key){const p=all.get(key);if(!p)return null;all.delete(key);items=items.filter(a=>a.key!==key);push(p.x,-150*Math.min(1,weight(p)/((x1-x0)*.07)));lay();return p},
    /** Out of the hand, at a place of the canvas. It goes over the rope, falls on it, and the bounce runs along. */
    give(key,p,x,yy,vx=0,vy=0){const old=all.get(key);if(old)all.delete(key);if(old){p.tx=old.tx;p.K=old.K;p.look=old.look}p.batch=batch;p.state='fly';p.age=0;p.ax=x;p.ay=yy;p.au=clamp(vx,-900,900);p.av=clamp(vy,-900,900);p.grip=0;p.seen=1;p.name=key;all.set(key,p)},
    has:key=>all.has(key),
    hit(x,yy){let best='',near=1e9;for(const [key,p] of all){if(p.state==='gone'||p.batch!==batch)continue;const w=Math.max(12,p.look.w*p.k/2+3);for(let j=0;j<NODES;j++){const d=Math.abs(x-p.X[j]);if(d<w&&Math.abs(yy-p.Y[j])<long(p)/NODES+9&&d-(p.look.shape==='ribbon'?14:0)<near){near=d-(p.look.shape==='ribbon'?14:0);best=key}}}return best},
    /** A breath of air for one piece, when its words are touched. */
    nudge(key,f=260){const p=all.get(key);if(p&&p.state==='hang'){if(p.s)blow(p.s,f*.8,-Math.abs(f)*.8);for(let j=1;j<NODES;j++){p.U[j]+=f*j/NODES*(j%2?.9:1);p.W[j]+=f*.7*j/NODES}}},
    where(key){const p=all.get(key);return p?[p.X[0],p.Y[0]]:null},
    point(x,yy,on){const X=x*W,Y=yy*H;if(!on){hand.on=false;return}if(!hand.on){hand.px=X;hand.py=Y;hand.on=true}hand.x=X;hand.y=Y},
    step(dt,t,w,h){
      if(w!==W||h!==H||S.side!==side)fit(w,h);if(!dt)return;time=t;hot&&!all.has(hot)&&(hot='');
      if(past<1){past=Math.min(1,past+dt/1.2);const q=past*past*past*(past*(6*past-15)+10),old=roll;roll=mix(from,batch,q);const d=(old-roll)*far();for(const p of all.values())if(p.state==='hang'||p.state==='out')along(p,d,0,.62)}else roll=batch;
      const n=Math.max(1,Math.ceil(dt/.0085)),e=dt/n,ease=o=>1-Math.exp(-dt*o);if(hand.on&&dt>0){hand.u+=((hand.x-hand.px)/dt-hand.u)*ease(24);hand.v+=((hand.y-hand.py)/dt-hand.v)*ease(24);hand.px=hand.x;hand.py=hand.y}else{hand.u*=1-ease(12);hand.v*=1-ease(12)}
      // The rope feels a hand that crosses it.
      if(hand.on&&Math.abs(hand.y-ropeAt(hand.x))<26&&Math.abs(hand.v)>40)push(hand.x,clamp(hand.v,-900,900)*dt*3.2,3);
      const seat=past<1||S.mode==='day'||!(S.perch>=0)?null:middle(S.perch),scare=hand.on&&Math.abs(hand.x-guest.x)<74&&Math.abs(hand.y-ropeAt(guest.x)+14)<56||!!ghost&&ghost.day===S.perch;if(guest.step(dt,t,seat,ropeAt,scare,W))push(guest.x,70);
      load.fill(0);let sum=0;if(guest.there){const i=clamp(Math.round((guest.x-x0)/dx),1,N-1);load[i]+=.035*(x1-x0)}for(const p of all.values())if(p.state==='hang')sum+=p.w_=weight(p);const cap=Math.min(1,(x1-x0)*2.6/Math.max(1,sum));
      for(const p of all.values()){if(p.state!=='hang')continue;const X=p.X[0],u=p.look.pegs.length>1?[X-p.look.w*p.k*.4,X+p.look.w*p.k*.4]:[X];for(const x of u){const q=(x-x0)/dx,i=Math.floor(q);if(i<1||i>N-2)continue;const m=p.w_*cap/u.length;load[i]+=m*(1-q+i);load[i+1]+=m*(q-i)}}
      for(let k=0,m=Math.max(1,Math.ceil(dt/.0042));k<m;k++)rope(dt/m);
      for(const [key,p] of [...all]){
        p.k+=(p.K-p.k)*ease(9);p.lit+=((key===hot?1:0)-p.lit)*ease(12);p.held+=(0-p.held)*ease(p.state==='fly'?4:9);
        if(p.state==='gone'){p.seen-=dt*2.1;p.av+=1500*dt;p.ay+=p.av*dt;p.grip=Math.max(0,p.grip-dt*7);if(p.seen<=0){all.delete(key);continue}}
        else if(p.state==='fly'){p.age+=dt;const X=p.tx,Y=ropeAt(X)-26,ox=p.ax,oy=p.ay;p.au+=((X-p.ax)*120-p.au*20)*dt;p.av+=((Y-p.ay)*120-p.av*20)*dt;p.ax+=p.au*dt;p.ay+=p.av*dt;along(p,p.ax-ox,p.ay-oy);if(Math.abs(X-p.ax)<9&&p.ay<Y+10||p.age>1){p.state='fall';p.av=Math.max(0,p.av)}}
        else if(p.state==='fall'){p.seen=Math.min(1,p.seen+dt*5);const ox=p.ax,oy=p.ay;p.av+=1700*dt;p.ay+=p.av*dt;p.ax+=(p.tx-p.ax)*ease(14);along(p,p.ax-ox,p.ay-oy);const Y=ropeAt(p.ax);if(p.ay>=Y){p.state='hang';p.x=p.ax;p.vx=0;p.grip=0;push(p.x,p.av*clamp(weight(p)/((x1-x0)*.07),.45,1.6)*1.5,2)}}
        else{const c=p.state==='out'?6:0;p.vx=clamp(p.vx+((p.tx-p.x)*(c?26:70)-p.vx*(c?10:15.5))*dt,-1300,1300);p.x+=p.vx*dt;along(p,p.vx*dt,0,.55);p.grip=Math.min(1,p.grip+dt*5);p.seen=Math.min(1,p.seen+dt*5);if(p.state==='out'&&(p.x<-80||p.x>W+80)){all.delete(key);continue}}
        const X=p.state==='hang'||p.state==='out'?p.x+(p.batch-roll)*far():p.ax,Y=p.state==='hang'||p.state==='out'?ropeAt(X)-1:p.ay;if(p.batch!==batch&&past>=1||Math.abs(X-W/2)>W*1.6){all.delete(key);continue}p.slope=p.state==='hang'?slope(X):p.slope*.9;
        if(p.moved){plumb(p,X,Y);p.moved=false}
        // The wind of the day comes from the left and passes along the line. The hand is a wind of its own.
        const puff=S.still?0:.5+.5*Math.sin(t*.31-X*.0011),light=p.look.shape==='ribbon'?1.5:p.look.shape==='star'?1.2:1;let fx=S.still?0:light*(46*puff*puff+34*Math.sin(t*1.25-X*.006+p.phase*.4)+18*Math.sin(t*2.7-X*.012+p.phase)),fz=S.still?0:light*(150*puff*Math.sin(t*1.7-X*.005+p.phase*.5)+90*Math.sin(t*2.9-X*.01+p.phase));
        if(hand.on||Math.abs(hand.u)>20){const m=long(p)*.55,d=((X-hand.x)/(p.look.w*p.k*.5+46))**2+Math.max(0,Math.abs(hand.y-Y-m)-m)**2/1600;if(d<6){const q=Math.exp(-d);fx+=clamp(hand.u,-2200,2200)*q*3.1*light;fz+=(Math.abs(hand.u)+Math.abs(hand.v))*q*1.4}}
        p.air=S.still?0:1;if(!p.s||!loom()){for(let k=0;k<n;k++)hangOn(p,X,Y,e,fx,fz);continue}
        // Real cloth feels the air at every point: a slow gust, a ripple that runs through it, and the hand, which presses a hollow into it.
        if(S.still&&still(p,X,Y))continue;const gust=S.still?0:(40+95*puff*puff)*Math.sin(t*1.15-X*.0042+p.phase*.35)+46*Math.sin(t*2.6-X*.009+p.phase),side_=S.still?0:(54*puff+42*Math.sin(t*.9-X*.005+p.phase*.4))*(.4+puff),small=S.still?0:20+48*puff,near=hand.on||Math.abs(hand.u)+Math.abs(hand.v)>20,hu=clamp(hand.u,-1500,1500),press=Math.min(900,Math.abs(hand.u)+Math.abs(hand.v));
        hang(p.s,p.state==='gone'?null:pinsOf(p,X,Y,p.state==='hang'||p.state==='out'?ropeAt:null),p.k,dt,(x,y)=>{AIR[0]=side_;AIR[1]=gust+small*Math.sin(t*4.1+x*.045-y*.052+p.phase);if(near){const a=x-hand.x,b=y-hand.y,d=(a*a+b*b)/3000;if(d<5){const q=Math.exp(-d);AIR[0]+=hu*q*.9;AIR[1]-=press*q*.75}}});spine(p);
      }
    },
    paint(g,w,h){
      if(!W)return;const z=g.getTransform().a,night=!!S.night,list=[...all].sort((a,b)=>(a[0]===hot)-(b[0]===hot)||a[1].X[0]-b[1].X[0]),path=(oy=0)=>{g.beginPath();g.moveTo(x0-R*.2,y0+oy);for(let j=1;j<N;j++)g.quadraticCurveTo(x0+j*dx,y0+y[j]+oy,x0+(j+.5)*dx,y0+(y[j]+y[j+1])/2+oy);g.lineTo(x1+R*.2,y0+oy)};
      // Shadows on the calm ground behind: the light comes from the upper left.
      g.lineCap='round';g.save();g.translate(9,15);path();g.strokeStyle=night?'#02061a40':'#2b4a6a14';g.lineWidth=5;g.stroke();g.restore();const m=loom(),seen=list.map(a=>a[1]).filter(p=>p.X[0]>-120&&p.X[0]<w+120);if(!m)for(const p of seen){g.globalAlpha=(night?.42:.17)*p.seen;drape(g,z,p,night,10,16,true)}g.globalAlpha=1;
      // The rope that comes back over the top of the wheels. At night small lamps hang on it.
      const up=y0-2*R,bow=x=>{const q=(x-x0)/(x1-x0);return up+4*q*(1-q)*(5+.18*(y[N>>1]||0))};g.beginPath();g.moveTo(x0,up);g.quadraticCurveTo((x0+x1)/2,2*bow((x0+x1)/2)-up,x1,up);g.strokeStyle=night?'#6d6484':'#b79d78';g.lineWidth=2;g.stroke();
      if(night){const n=Math.max(4,Math.round((x1-x0)/86));for(let j=0;j<n;j++){const x=x0+(j+.5)*(x1-x0)/n,Y=bow(x)+7,f=.86+.14*Math.sin(time*1.3+j*2.1);soft(g,x,Y+2,30,23,'#ffcf7a',.34*f);g.fillStyle='#2a2440';g.fillRect(x-1.6,Y-6.5,3.2,4.5);g.fillStyle=blend('#ffe9b0','#ffffff',.5*f);g.beginPath();g.ellipse(x,Y+1,3.1,4.3,0,0,TAU);g.fill()}}
      // The rope itself, twisted from strands that run along when the week turns.
      path(1.1);g.strokeStyle=night?'#2c2438':'#6d4d2a';g.lineWidth=5;g.stroke();path();g.strokeStyle=night?'#a08e8c':'#d9b98a';g.lineWidth=3.8;g.stroke();const run=((-roll*far())%7+7)%7;g.beginPath();for(let x=x0+run;x<x1;x+=7){const Y=ropeAt(x);g.moveTo(x-1.5,Y+1.7);g.lineTo(x+1.7,Y-1.7)}g.strokeStyle=night?'#4d4252':'#8a6335';g.lineWidth=1.1;g.stroke();path(-1.2);g.strokeStyle=night?'#e8d5b84d':'#fff1d38c';g.lineWidth=.9;g.stroke();
      // One day alone: wool is wound around the rope where a habit has its time.
      if(S.mode==='day'&&past>=1)for(const [at,mins] of S.wool||[]){const u=m=>x0+10+(x1-x0-20)*clamp((m-S.from)/(S.to-S.from)),a=u(at),n=Math.max(4,Math.round((u(at+mins)-a)/3.1));g.lineCap='round';for(let j=0;j<n;j++){const x=a+j*3.1,Y=ropeAt(x);for(const [c,t,o] of [[night?'#1d1838':'#5b2b52',4.2,.5],[night?'#7d6699':'#b9679f',3.1,0],[night?'#a48ec0':'#e3a3cd',1,-.8]]){g.strokeStyle=c;g.lineWidth=t;g.beginPath();g.moveTo(x-1.1+o,Y+4.2);g.lineTo(x+1.1+o,Y-4.2);g.stroke()}}}
      if(ghost?.x!=null){const l=ghost.look,k=K();for(const u of l.pegs.length?l.pegs:[.5]){const x=ghost.x+(u-.5)*l.w*k;peg(g,x,ropeAt(x),slope(x),k,night,.55)}}
      if(m){for(const p of seen)around(g,p,night,false);const all=[];for(const p of seen)drawn(p,time,0,0,all);m.draw(g,all,w,h,z,{night});for(const p of seen)around(g,p,night,true)}
      for(const p of seen){if(!m){g.globalAlpha=clamp(p.seen);drape(g,z,p,night);g.globalAlpha=1}if(p.grip>0&&p.state!=='fall'&&p.state!=='fly'){const s=mix(p.k,K(),.45);for(const u of p.look.pegs){const x=p.X[0]+(u-.5)*p.look.w*p.k*(m?TIGHT:1),q=1-p.grip;peg(g,x,ropeAt(x)-q*16,p.slope,s,night,clamp(p.seen)*(1-q))}}}
      guest.paint(g,clamp(K()*1.25,.72,1.35),time,slope(guest.x));
      for(const [X,s] of [[x0,-1],[x1,1]]){arm(g,X,y0-R,R,s,S.side*.5,night);wheel(g,X,y0-R,R,-roll*far()/R,night)}
      // Below, the shadow of a long piece fades out and is never cut.
      g.save();g.globalCompositeOperation='destination-out';const q=g.createLinearGradient(0,h-15,0,h);q.addColorStop(0,'#0000');q.addColorStop(1,'#000');g.fillStyle=q;g.fillRect(0,h-15,w,15);g.restore();
    },
  };
}
const peg=(g,x,y,slope,k,night,a=1)=>{const [w,h]=PEG,s=clamp(k,.55,1.15)*.92;g.save();g.globalAlpha=a;g.translate(x,y);g.rotate(slope*.8);g.scale(s,s);g.fillStyle=night?'#02061a55':'#2a1a3a30';g.beginPath();g.ellipse(2.2,6,5,11,0,0,TAU);g.fill();g.drawImage(pegOf(night),-w/2,-h*.52,w,h);g.restore()};
/** The iron arm between post and wheel. */
function arm(g,x,y,R,s,far,night){const q=g.createLinearGradient(0,y-4,0,y+5);q.addColorStop(0,night?'#8d86a8':'#c9d1d7');q.addColorStop(.4,night?'#4a4666':'#77838d');q.addColorStop(1,night?'#1f1c33':'#3a434b');g.strokeStyle=q;g.lineCap='round';g.lineWidth=R*.38;g.beginPath();g.moveTo(x+s*far,y-1);g.lineTo(x,y);g.stroke();g.lineWidth=R*.24;g.beginPath();g.moveTo(x+s*far,y+R*1.5);g.quadraticCurveTo(x+s*far*.45,y+R*1.3,x+s*R*.3,y+R*.3);g.stroke()}
/** A wheel of iron and brass, turned by the rope. */
function wheel(g,x,y,R,a,night){
  g.save();g.translate(x,y);soft(g,4,6,R*1.5,R*1.5,night?'#02061a':'#2a1a10',.34);const ring=(r,t,c1,c2)=>{const q=g.createLinearGradient(-r,-r,r,r);q.addColorStop(0,c1);q.addColorStop(1,c2);g.strokeStyle=q;g.lineWidth=t;g.beginPath();g.arc(0,0,r,0,TAU);g.stroke()};
  ring(R*.92,R*.30,night?'#9a93b4':'#e6ebee',night?'#2c2a44':'#59646e');ring(R*.80,R*.10,'#2c343c','#aab4bc');g.save();g.rotate(a);g.strokeStyle=night?'#7e7796':'#8d99a3';g.lineWidth=R*.15;g.beginPath();for(let j=0;j<5;j++){g.moveTo(0,0);g.lineTo(R*.76*Math.cos(j*TAU/5),R*.76*Math.sin(j*TAU/5))}g.stroke();g.restore();
  const q=g.createRadialGradient(-R*.1,-R*.12,0,0,0,R*.34);q.addColorStop(0,'#fff0b8');q.addColorStop(.5,'#e0a93c');q.addColorStop(1,'#8c5c14');g.fillStyle=q;g.beginPath();g.arc(0,0,R*.32,0,TAU);g.fill();g.restore();
}
/** A post of old wood. S: {night, top: where it begins}. It never moves, so it is drawn once and again when the light changes. */
export function post(S,seed=1){
  let done='';return{quiet:()=>done===String(!!S.night)+S.top,step(){},paint(g,w,h){
    done=String(!!S.night)+S.top;const r=seeded(seed*17),x=w/2,t=clamp(w*.20,9,13),y=S.top;let q=g.createLinearGradient(x+t,0,Math.min(w,x+t*2.6),0);q.addColorStop(0,S.night?'#02061a66':'#2b4a6a30');q.addColorStop(1,S.night?'#02061a00':'#2b4a6a00');g.fillStyle=q;for(let k=0;k<12;k++){g.globalAlpha=(k+1)/12;g.fillRect(x+t,y+10+k*4,w,k<11?4:h)}g.globalAlpha=1;q=g.createLinearGradient(x-t,0,x+t,0);q.addColorStop(0,'#7a4d2a');q.addColorStop(.22,'#cf9c68');q.addColorStop(.5,'#b07c4a');q.addColorStop(1,'#5b3519');g.fillStyle=q;g.beginPath();g.moveTo(x-t,y+5);g.quadraticCurveTo(x-t,y,x-t+5,y-2);g.quadraticCurveTo(x,y-7,x+t-5,y-2);g.quadraticCurveTo(x+t,y,x+t,y+5);g.lineTo(x+t*1.08,h+4);g.lineTo(x-t*1.08,h+4);g.closePath();g.fill();
    g.save();g.clip();for(let n=0;n<13;n++){const u=x-t+2*t*r(),a=r()*3;g.strokeStyle=r()<.7?'#4a2a1230':'#f3cf9a2e';g.lineWidth=.6+r()*1.1;g.beginPath();g.moveTo(u,y-8);for(let Y=y;Y<h+20;Y+=24)g.lineTo(u+1.7*Math.sin(Y*.018+a),Y);g.stroke()}for(let n=0;n<Math.max(2,h/190);n++){const X=x+(r()-.5)*t,Y=y+60+r()*(h-y-80);for(let k=3;k>0;k--){g.strokeStyle='#4a2a124d';g.lineWidth=.9;g.beginPath();g.ellipse(X,Y,1.6*k,3.4*k,0,0,TAU);g.stroke()}g.fillStyle='#3d210d88';g.beginPath();g.ellipse(X,Y,1.7,3,0,0,TAU);g.fill()}g.fillStyle='#ffe9c44d';g.fillRect(x-t,y-3,2*t,3);
    if(S.night){const n=g.createLinearGradient(0,y,0,h);n.addColorStop(0,'#14194266');n.addColorStop(1,'#101638b0');g.fillStyle=n;g.fillRect(0,0,w,h+8)}g.restore();
  }};
}

// ---- the hand: a small canvas that goes where the pointer goes, with the piece hanging from it
/** S: {night, still}. take(piece, x, y) and let() -> the piece with its speed. Places are points of the window, the canvas is as large as reach says. */
export function carrying(S,canvas){
  let p=null,x=0,y=0,gx=0,gy=0,gu=0,gv=0,wx=0,wy=0,time=0;const size=()=>canvas.clientWidth||420;
  return{get piece(){return p},get at(){return[gx,gy]},get speed(){return[gu,gv]},quiet:()=>!p,
    /** ox, oy: where the canvas it hung on begins in the window. */
    take(piece,X,Y,ox=0,oy=0){p=piece;move(p,ox,oy);gx=p.X[0];gy=p.Y[0];gu=gv=0;x=X;y=Y;p.state='held';p.k0=p.k},
    move(X,Y){x=X;y=Y},
    let(){const q=p;p=null;const g=canvas.getContext('2d');g.save();g.setTransform(1,0,0,1,0,0);g.clearRect(0,0,canvas.width,canvas.height);g.restore();return q},
    step(dt){
      if(!p||!dt)return;time+=dt;const n=Math.max(1,Math.ceil(dt/.0085)),e=dt/n,ease=o=>1-Math.exp(-dt*o);p.held+=(1-p.held)*ease(10);p.k+=(clamp(p.K*1.12,1,1.35)-p.k)*ease(9);p.lit+=(0-p.lit)*ease(8);p.slope*=.8;p.grip=0;
      for(let k=0;k<n;k++){const ox=gx,oy=gy;gu+=((x-gx)*900-gu*52)*e;gv+=((y-gy)*900-gv*52)*e;gx+=gu*e;gy+=gv*e;if(p.s&&loom())continue;along(p,gx-ox,gy-oy,.5);hangOn(p,gx,gy,e,0,S.still?0:Math.abs(gu)*.35)}
      if(p.s&&loom()){const u=S.still?0:gu*.10;hang(p.s,pinsOf(p,gx,gy,null),p.k,dt,(x,y)=>{AIR[0]=0;AIR[1]=S.still?0:26*Math.sin(time*3+x*.05-y*.04)+u});spine(p)}
      const s=size();wx=Math.round(gx-s/2);wy=Math.round(gy-s*.28);canvas.style.transform=`translate(${wx}px,${wy}px)`;
    },
    paint(g){if(!p)return;const z=g.getTransform().a,m=loom();if(m){const s=size();around(g,p,S.night,false,-wx,-wy);m.draw(g,drawn(p,time,-wx,-wy),s,s,z,{night:!!S.night,shadow:[15,25],dark:.24});around(g,p,S.night,true,-wx,-wy);return}g.globalAlpha=.20;drape(g,z,p,S.night,-wx+16,-wy+26,true);g.globalAlpha=1;drape(g,z,p,S.night,-wx,-wy)},
  };
}

// ---- the basket
/** S: {night, list() -> looks, x: its middle as a part of the canvas, foot: how far above the lower edge it stands, size(w, h): how wide it is}. drop() when something falls in, hot: which one is meant. */
export function basket(S){
  let art=null,made='',sq=0,sv=0,hot=-1,last=null,rock=0,rv=0;const up=[],bits=new Map;
  /** Wicker: strands that go over and under the stakes, darker to the sides because it is round. */
  function weave(w,h,night){
    const [c,g]=sheetOf(w+60,h+70,2),X=30,Y=34,rim=w*.105,low=.80,wide=v=>mix(1,low,Math.pow(v,1.25))*w/2,cx=X+w/2,foot=.62;g.save();
    g.beginPath();g.moveTo(cx-wide(0),Y);for(let n=0;n<=20;n++)g.lineTo(cx-wide(n/20),Y+h*n/20);for(let n=0;n<=24;n++){const a=PI-PI*n/24;g.lineTo(cx+wide(1)*Math.cos(a),Y+h+rim*foot*Math.sin(a))}for(let n=20;n>=0;n--)g.lineTo(cx+wide(n/20),Y+h*n/20);g.ellipse(cx,Y,w/2,rim,0,0,PI);g.closePath();g.fillStyle='#5d3514';g.fill();g.clip();
    const rows=Math.round(h/9.5),N=13;for(let j=0;j<=rows+2;j++)for(let n=-1;n<=N;n++){
      const v=(j+.5)/rows,half=wide(Math.min(1,v)),a=(n+(j%2)*.5)/N*PI,b=(n+1.12+(j%2)*.5)/N*PI,xa=cx-half*Math.cos(clamp(a,0,PI)),xb=cx-half*Math.cos(clamp(b,0,PI));if(xb-xa<1)continue;const mid=(xa+xb)/2,bow=q=>rim*(v>1?foot:mix(1,foot,v))*Math.sin(q),ya=Y+h*v+bow(clamp(a,0,PI)),yb=Y+h*v+bow(clamp(b,0,PI)),t=h/rows*.60,side=(mid-cx)/half,lit=clamp(.80-.55*(side+.35)**2);
      const q=g.createLinearGradient(mid,(ya+yb)/2-t,mid,(ya+yb)/2+t);q.addColorStop(0,blend('#8a5a2a','#f2cd92',lit));q.addColorStop(.45,blend('#6f421a','#d9a45f',lit));q.addColorStop(1,blend('#3f220a','#8f5c2a',lit));g.fillStyle=q;g.beginPath();g.moveTo(xa,ya);g.bezierCurveTo(mix(xa,xb,.25),mix(ya,yb,.25)-t*1.25,mix(xa,xb,.75),mix(ya,yb,.75)-t*1.25,xb,yb);g.bezierCurveTo(mix(xa,xb,.75),mix(ya,yb,.75)+t*1.05,mix(xa,xb,.25),mix(ya,yb,.25)+t*1.05,xa,ya);g.fill();
    }g.restore();
    // Two pictures: what lies behind the cloth, and what lies before it. Each has its half of the braided rim.
    const [b,k]=sheetOf(w+60,h+70,2);k.fillStyle='#3d210c';k.beginPath();k.ellipse(cx,Y,w/2,rim,0,0,TAU);k.fill();
    for(const [s,far] of [[k,true],[g,false]]){for(let j=0;j<=44;j++){const a=far?PI+PI*j/44:PI-PI*j/44,x=cx+(w/2+3)*Math.cos(a),y=Y+rim*Math.sin(a),lit=clamp(.86-.5*((x-cx)/(w/2)+.35)**2)*(far?.6:1),q=s.createLinearGradient(0,-6,0,6);s.save();s.translate(x,y);s.rotate(Math.cos(a)*(far?.30:-.30)+(j%2?.42:-.42));q.addColorStop(0,blend('#8a5a2a','#ffdfa8',lit));q.addColorStop(.5,blend('#6f421a','#d8a058',lit));q.addColorStop(1,blend('#3a1f08','#7d4d20',lit));s.fillStyle=q;s.beginPath();s.ellipse(0,0,w*.036,5,0,0,TAU);s.fill();s.restore()}
      if(night){s.globalCompositeOperation='source-atop';s.fillStyle='#12183a88';s.fillRect(0,0,w+60,h+70)}}
    return{front:c,back:b,w,h,X,Y,cx,rim};
  }
  /** A crumpled piece, as it lies among others. */
  function heap(l,night){
    const key=l.key+night;if(bits.has(key))return bits.get(key);const [a,b]=TONES[l.tone],w=92,h=64,[c,g]=sheetOf(w,h,2),m=loom();if(m&&SOFT.has(l.shape)){const {s,x0,x1,y0}=heaped(netFor(l),l.seed+l.tone),k=(w-6)/(x1-x0);for(let i=0;i<s.P.length;i+=3){s.P[i]=(s.P[i]-x0)*k+3;s.P[i+1]=(s.P[i+1]-y0)*k+3;s.P[i+2]*=k}m.draw(g,[{s,x:0,y:0,art:dye(l),rough:.8}],w,h,2,{night,shadow:[1,1.6],dark:.4,blur:1});bits.set(key,c);return c}const r=seeded(hash(l.key)%997),z=folds({...l,w:92,h:64,pegs:[.3,.72],seed:l.seed+2,shape:'cloth'});g.beginPath();const n=7,pts=Array.from({length:n+1},(_,j)=>{const q=j/n;return[3+(w-6)*q,h*.62-h*.54*Math.pow(Math.sin(PI*mix(.04,.96,q)),.62)+(j>0&&j<n?(j%2?-1:1)*(2+r()*4.5):0)]});g.moveTo(3,h);g.lineTo(...pts[0]);for(let j=1;j<n;j++)g.quadraticCurveTo(...pts[j],(pts[j][0]+pts[j+1][0])/2,(pts[j][1]+pts[j+1][1])/2);g.lineTo(...pts[n]);g.lineTo(w-3,h);g.lineTo(6,h);g.closePath();g.save();g.clip();g.fillStyle=a;g.fillRect(0,0,w,h);
    g.save();g.translate(w/2,h/2);g.rotate(-.5+r());g.translate(-w,-h);g.fillStyle=l.tone===7?b:rgb(hex(b),.8);if(l.print!==1)for(let x=0;x<2*w;x+=l.print===0?12:16)g.fillRect(x,-10,l.print===3?3:6,3*h);g.restore();const [d,li]=relief({w,h},z,1.5);g.globalCompositeOperation='multiply';g.drawImage(d,0,0,w,h);g.globalCompositeOperation='screen';g.drawImage(li,0,0,w,h);g.globalCompositeOperation='source-over';
    const q=g.createLinearGradient(0,0,0,h);q.addColorStop(0,'#ffffff30');q.addColorStop(.4,'#ffffff00');q.addColorStop(1,'#2a183a90');g.fillStyle=q;g.fillRect(0,0,w,h);if(night){g.fillStyle='#12183a88';g.fillRect(0,0,w,h)}g.restore();bits.set(key,c);return c;
  }
  return{get hot(){return hot},set hot(n){hot=n},drop(){sv+=5.5;rv+=1.1},shake(f=.6){rv+=f},
    point(x,yy,on){if(on&&last!=null){const d=Math.abs(x-(S.x??.5));if(d<.3)rv+=clamp((x-last)*9,-.5,.5)}last=on?x:null},
    step(dt){sv+=(-sq*150-sv*11)*dt;sq+=sv*dt;rv+=(-rock*70-rv*5)*dt;rock+=rv*dt;const l=S.list();for(let n=0;n<Math.max(l.length,up.length);n++)up[n]=(up[n]||0)+((n===hot?1:0)-(up[n]||0))*(1-Math.exp(-dt*11))},
    paint(g,w,h){
      const size=S.size(w,h),night=!!S.night,key=size+'|'+night;if(key!==made){made=key;art=weave(size,size*.52,night)}const {front,back,X,Y,cx,rim,h:tall}=art,x=(S.x??.5)*w,floor=h-S.foot,l=S.list().slice(0,14),fw=front.width/2,fh=front.height/2;
      soft(g,x+6,floor+1,size*.58,size*.10,night?'#02061a':'#23401a',.42);g.save();g.translate(x,floor);g.rotate(rock*.045);g.scale(1+sq*.02,1-sq*.045);g.translate(-cx,-(Y+tall+rim*.62));g.drawImage(back,0,0,fw,fh);
      const k=size/250,rowsOf=[5,4,3,2],spots=[];let left=l.length,row=0;const R=[];while(left>0&&row<4){const n=Math.min(left,rowsOf[row]);R.push(n);left-=n;row++}
      // The pile: the back ones first, higher the more there are.
      let i=0;const base=Y+rim*.55;R.reverse().forEach((n,a)=>{const lift=(R.length-1-a);for(let j=0;j<n;j++){const u=n===1?0:(j/(n-1)-.5);spots.push([cx+u*size*(loom()?.52:.60),base-lift*size*.10-(1-Math.abs(u)*1.4)*size*.03,i++])}});
      // What lies in it does not show outside of it.
      g.save();g.beginPath();g.moveTo(cx-size/2+2,Y-size);g.lineTo(cx-size/2+2,Y);g.ellipse(cx,Y,size/2-2,rim,0,PI,0,true);g.lineTo(cx+size/2-2,Y-size);g.closePath();g.clip();
      for(const [a,b,n] of spots){const it=l[l.length-1-n],e=l.length-1-n,c=heap(it,night),big=l.length<3?1.35:1.08,W=(loom()?126:112)*k*big,H=W*.77;g.save();g.translate(a,b+(loom()?6*k:0)-20*k*(up[e]||0));g.rotate((n%2?.10:-.12)+.05*Math.sin(n*3));g.drawImage(c,-W/2,-H*.60,W,H);g.restore()}
      g.restore();g.drawImage(front,0,0,fw,fh);g.restore();
    }};
}
