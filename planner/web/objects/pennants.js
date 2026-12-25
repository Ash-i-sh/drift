// A habit on its card: its kite with a bow in the tail for every day in a row, and the last four weeks as pennants on two strings.
import {PI,TAU,mix,clamp,smooth,seeded,soft,blendHex,hex,rgb} from './draw.js';
import {gust} from '../gust.js';
import {netOf,sway,look,loom} from './cloth.js';
const SLOTS=14,NODES=13,BOWS=12;
const EDGE={diamond:[[0,-.5],[.5,-.16],[0,.5],[-.5,-.16]],rokkaku:[[0,-.5],[.44,-.28],[.44,.28],[0,.5],[-.44,.28],[-.44,-.28]],delta:[[0,-.5],[.56,.40],[0,.24],[-.56,.40]],drop:[[0,-.5],[.38,-.38],[.46,-.16],[.30,.14],[0,.5],[-.30,.14],[-.46,-.16],[-.38,-.38]]},BARS={diamond:[[0,-.5,0,.5],[-.5,-.16,.5,-.16]],rokkaku:[[0,-.5,0,.5],[-.44,-.28,.44,-.28],[-.44,.28,.44,.28]],delta:[[0,-.5,0,.24],[-.30,.0,.30,.0]],drop:[[0,-.5,0,.5],[-.46,-.16,.46,-.16]]};
/** The outline of a kite, one high, its cloth drawn in a little between the ends of the wood. */
function outline(g,shape,k=1){
  const p=EDGE[shape],n=p.length;g.beginPath();g.moveTo(p[0][0]*k,p[0][1]*k);for(let j=0;j<n;j++){const [a,b]=p[j],[c,d]=p[(j+1)%n],low=shape==='delta'&&(j===1||j===2),pull=shape==='drop'?1.05:low?1:.955;g.quadraticCurveTo((a+c)/2*pull*k,((b+d)/2*pull+(low?.07:0))*k,c*k,d*k)}g.closePath();
}
/** Its two colours: quarters, a band, stripes from the nose, or stripes across. */
function colours(g,c1,c2,shape){
  g.fillStyle=c1;g.fillRect(-1,-1,2,2);g.fillStyle=c2;g.beginPath();
  if(shape==='diamond'){g.rect(0,-1,-1,.84);g.rect(0,-.16,1,1)}else if(shape==='rokkaku')g.rect(-1,-.13,2,.26);else if(shape==='delta')for(const s of[-1,1])for(const [a,b] of[[.20,.40],[.60,.80]]){g.moveTo(0,-.5);g.lineTo(s*a*.62,.52);g.lineTo(s*b*.62,.52);g.closePath()}else for(const y of[-.30,-.04,.22])g.rect(-1,y,2,.13);g.fill();
}
/** One kite, drawn once in this size: cloth with its two colours, light from the upper left, seams, stitches and wood behind it. */
export function kitePicture([c1,c2,shape],size,z,night=false){
  const pad=size*.16,c=document.createElement('canvas');c.width=c.height=Math.ceil((size+2*pad)*z);const g=c.getContext('2d');g.scale(z,z);g.translate(size/2+pad,size/2+pad);g.scale(size,size);if(night){c1=blendHex(c1,'#1a253a',.14);c2=blendHex(c2,'#4a5878',.26)}
  g.lineCap='round';g.strokeStyle='#5d3d22';g.lineWidth=.026;g.beginPath();for(const [a,b,q,d] of BARS[shape]){const x=(q-a)*.035,y=(d-b)*.035;g.moveTo(a-x,b-y);g.lineTo(q+x,d+y)}if(shape==='delta'){g.moveTo(0,-.5);g.lineTo(.575,.425);g.moveTo(0,-.5);g.lineTo(-.575,.425)}g.stroke();
  g.save();outline(g,shape);g.clip();colours(g,c1,c2,shape);
  // Each half leans another way, so each has its own light
  for(const s of[-1,1]){const q=g.createLinearGradient(0,0,s*.52,s<0?-.1:.16);if(s<0){q.addColorStop(0,'#ffffff00');q.addColorStop(.55,'#ffffff4d');q.addColorStop(1,'#ffffff14')}else{q.addColorStop(0,'#10203a33');q.addColorStop(.5,'#10203a14');q.addColorStop(1,'#10203a3d')}g.fillStyle=q;g.fillRect(s<0?-1:0,-1,1,2)}
  const fall=g.createLinearGradient(0,-.5,0,.5);fall.addColorStop(0,'#ffffff3d');fall.addColorStop(.45,'#ffffff00');fall.addColorStop(1,'#10203a30');g.fillStyle=fall;g.fillRect(-1,-1,2,2);
  const r=seeded(c1.charCodeAt(2)*31+shape.length);for(let n=0;n<9;n++){const a=r()*TAU,x=Math.cos(a),y=Math.sin(a),q=.2+.2*r();g.strokeStyle=n%2?'#ffffff30':'#10203a1c';g.lineWidth=.018+.02*r();g.beginPath();g.moveTo(x*.07,-.08+y*.07);g.quadraticCurveTo(x*q*.6+.03*(r()-.5),-.08+y*q*.6,x*q,-.08+y*q);g.stroke()}
  g.strokeStyle='#10203a4d';g.lineWidth=.022;g.beginPath();for(const [a,b,q,d] of BARS[shape]){g.moveTo(a,b);g.lineTo(q,d)}g.stroke();g.strokeStyle='#ffffff40';g.lineWidth=.007;g.beginPath();for(const [a,b,q,d] of BARS[shape]){g.moveTo(a-.012,b-.012);g.lineTo(q-.012,d-.012)}g.stroke();
  outline(g,shape);g.strokeStyle='#10203a30';g.lineWidth=.085;g.stroke();g.strokeStyle='#ffffffb8';g.lineWidth=.008;g.setLineDash([.022,.018]);outline(g,shape,.925);g.stroke();g.restore();return{c,half:size/2+pad};
}
// ---- the same things as real cloth, when there is a graphics card: the sail bellies between its wood, and every pennant has its own fold
const canvasOf=(w,h,z=1)=>{const c=document.createElement('canvas');c.width=Math.ceil(w*z);c.height=Math.ceil(h*z);const g=c.getContext('2d');g.scale(z,z);return[c,g]};
/** Small creases as directions, one picture for a use: high(x, y) -> how high. */
const crease=(w,h,high)=>{const [c,g]=canvasOf(w,h),d=g.createImageData(w,h);for(let y=0;y<h;y++)for(let x=0;x<w;x++){const n=(y*w+x)*4,k=high(x/w,y/h);d.data[n]=128-clamp((high((x+1)/w,y/h)-k)*2.4,-1,1)*127;d.data[n+1]=128-clamp((high(x/w,(y+1)/h)-k)*2.4,-1,1)*127;d.data[n+2]=128+clamp(k*.3,-1,1)*127;d.data[n+3]=255}g.putImageData(d,0,0);c.raw=true;return c};
const sails=new Map,SAIL=100,EDGEM=4,wood=(g,shape)=>{for(const [a,b,q,d] of [...BARS[shape],...(shape==='delta'?[[0,-.5,.56,.40],[0,-.5,-.56,.40]]:[])]){const l=Math.hypot(q-a,d-b),x=(q-a)/l,y=(d-b)/l,o=.035,t=.013;g.moveTo(a-x*o-y*t,b-y*o+x*t);g.lineTo(q+x*o-y*t,d+y*o+x*t);g.lineTo(q+x*o+y*t,d+y*o-x*t);g.lineTo(a-x*o+y*t,b-y*o-x*t);g.closePath()}};
/** The net of a sail, one for each shape. */
function sailNet(shape){let n=sails.get(shape);if(!n)sails.set(shape,n=netOf({w:SAIL*1.2,h:SAIL*1.08,pegs:[.5],taut:true},g=>{g.save();g.translate(SAIL*.6,SAIL*.54);g.scale(SAIL,SAIL);outline(g,shape);wood(g,shape);g.restore()},()=>0,EDGEM));return n}
/** The cloth of a sail without any light: two colours, the fine squares of kite silk, tape along the edge, stitches, and the wood that shows through. */
function sailArt([c1,c2,shape]){
  const w=SAIL*1.2+2*EDGEM,h=SAIL*1.08+2*EDGEM,[c,g]=canvasOf(w,h,4);g.translate(SAIL*.6+EDGEM,SAIL*.54+EDGEM);g.scale(SAIL,SAIL);g.fillStyle='#8a5d34';g.beginPath();wood(g,shape);g.fill();g.save();outline(g,shape);g.clip();colours(g,c1,c2,shape);
  g.lineWidth=.0035;g.strokeStyle='#ffffff2e';g.beginPath();for(let n=-30;n<=30;n++){const q=n*.023;g.moveTo(q,-1);g.lineTo(q,1);g.moveTo(-1,q);g.lineTo(1,q)}g.stroke();g.strokeStyle='#3a24123d';g.lineWidth=.026;g.beginPath();for(const [a,b,q,d] of BARS[shape]){g.moveTo(a,b);g.lineTo(q,d)}g.stroke();
  outline(g,shape);g.strokeStyle=rgb(hex(blendHex(c1,'#10203a',.36)),.55);g.lineWidth=.075;g.stroke();g.strokeStyle='#fffffff0';g.lineWidth=.009;g.setLineDash([.022,.018]);outline(g,shape,.93);g.stroke();g.setLineDash([]);
  // Leather where the wood pushes against the cloth
  for(const [a,b,q,d] of BARS[shape])for(const [x,y] of [[a,b],[q,d]]){g.fillStyle='#6b4527';g.beginPath();g.arc(x,y,.045,0,TAU);g.fill()}g.restore();
  return{base:c,folds:crease(132,120,(u,v)=>{const x=(u-.5)*1.2,y=(v-.5)*1.1+.16,a=Math.atan2(y,x),d=Math.hypot(x,y);return 1.1*Math.sin(a*9+1.4*Math.sin(d*9))*smooth(d*4)*(1-.5*d)+.5*Math.sin(x*21+y*13)+.4*Math.sin(y*29-x*9)})};
}
/** Three pieces of pennant cloth beside each other: done, not done, not known. */
let ruffle;function flagArt(c1,plain,some){
  const w=32,h=56,[c,g]=canvasOf(w*3,h,3);[c1,plain,some].forEach((q,n)=>{const deep=blendHex(q,'#10203a',n===1?.28:.34);g.save();g.translate(n*w,0);g.beginPath();g.rect(0,0,w,h);g.clip();g.fillStyle=q;g.fillRect(0,0,w,h);g.lineWidth=.3;g.globalAlpha=.16;g.strokeStyle='#ffffff';g.beginPath();for(let y=0;y<h;y+=1.3){g.moveTo(0,y);g.lineTo(w,y)}g.stroke();g.strokeStyle=deep;g.beginPath();for(let x=0;x<w;x+=1.3){g.moveTo(x,0);g.lineTo(x,h)}g.stroke();g.globalAlpha=1;
    g.fillStyle=rgb(hex(deep),n===1?.40:.62);g.fillRect(0,0,w,5.2);g.fillStyle=n===1?'#7d8993d8':rgb(hex(deep),.40);g.fillRect(0,0,n===1?3.4:2.6,h);g.fillRect(w-(n===1?3.4:2.6),0,4,h);g.strokeStyle=n===1?'#7d8993':'#ffffffa8';g.lineWidth=.8;g.setLineDash([2.4,2]);g.beginPath();g.moveTo(5.4,6);g.lineTo(5.4,h);g.moveTo(w-5.4,6);g.lineTo(w-5.4,h);g.stroke();g.restore()});
  return{base:c,folds:ruffle||(ruffle=crease(96,56,(u,v)=>.7*Math.sin(u*TAU*6+v*3+1.2*Math.sin(v*7))+.4*Math.sin(u*TAU*9-v*8)))};
}
const ROWS=6,COLS=3,FLAG=[...Array(ROWS-1).keys()].flatMap(j=>[0,1].flatMap(i=>{const a=j*COLS+i;return[a,a+1,a+COLS,a+1,a+COLS+1,a+COLS]}));
/** One net for all pennants of a card, 28 of them. */
const flagNet=()=>{const F=ROWS*COLS,N=28*F;return{net:{N,uv:new Float32Array(N*2),tris:Uint16Array.from({length:28*FLAG.length},(_,n)=>FLAG[n%FLAG.length]+F*Math.floor(n/FLAG.length))},P:new Float32Array(N*3),D:new Float32Array(N*3),O:new Float32Array(N)}};
/** The soft shadow of the same kite. */
function shadowPicture(shape,size,z){const pad=size*.3,c=document.createElement('canvas');c.width=c.height=Math.ceil((size+2*pad)*z);const g=c.getContext('2d');g.scale(z,z);g.shadowColor='#12283c';g.shadowBlur=size*.13*z;g.shadowOffsetX=4000*z;g.translate(size/2+pad-4000,size/2+pad);g.scale(size,size);outline(g,shape,.92);g.fill();return{c,half:size/2+pad}}
function bowPicture(colour,size,z){const c=document.createElement('canvas');c.width=c.height=Math.ceil(size*2.6*z);const g=c.getContext('2d');g.scale(z,z);g.translate(size*1.3,size*1.3);g.scale(size,size);for(const s of[-1,1]){const q=g.createLinearGradient(0,-.5,s*.4,.6);q.addColorStop(0,blendHex(colour,'#ffffff',.38));q.addColorStop(.5,colour);q.addColorStop(1,blendHex(colour,'#10203a',.34));g.fillStyle=q;g.beginPath();g.moveTo(0,0);g.quadraticCurveTo(s*.45,-.16,s,-.56);g.quadraticCurveTo(s*1.16,0,s,.56);g.quadraticCurveTo(s*.45,.16,0,0);g.fill();g.strokeStyle='#10203a2e';g.lineWidth=.08;g.beginPath();g.moveTo(s*.18,0);g.lineTo(s*.8,-.14);g.moveTo(s*.18,.02);g.lineTo(s*.74,.2);g.stroke()}g.fillStyle=blendHex(colour,'#10203a',.24);g.beginPath();g.roundRect(-.2,-.24,.4,.48,.14);g.fill();return{c,half:size*1.3}}

/** S: {kite: [colour, second colour, shape], days: 28 of 'done' 'open' 'rest' 'none' 'some', the last is today, row, up: done today, night, blank: no habit yet}.
    hot: the day under the pointer or -1, over: whether the pointer is on the kite. */
export function pennants(S,seed=1){
  const r=seeded(seed*77+5),lines=[0,1].map(()=>({y:new Float32Array(SLOTS+1),v:new Float32Array(SLOTS+1),a:new Float32Array(SLOTS),w:new Float32Array(SLOTS),f:Float32Array.from({length:SLOTS},()=>r()*TAU)})),grown=new Float32Array(28).fill(1),was=Array(28).fill('');
  const tail=Array.from({length:NODES},()=>({x:0,y:0,px:0,py:0}));let kx=0,ky=0,vx=0,vy=0,turn=0,tv=0,lift=S.up?1:0,last=null,mouse=null,W=0,H=0,art=null,hot=-1,over=false,began=false,blow=.12,own=null;
  const layout=(w,h)=>{const L=clamp(w*.27,86,136),wide=S.kite[2]==='delta',K=Math.min(L*.75,h*.36,102)*(wide?.92:1);return{L,K,cx:L*.5+(wide?2:6),rest:wide?-.24:-.42,cy:22+K*.56,x0:L+12,x1:w-24,y:[h-198,h-117],slot:(w-24-L-12)/(SLOTS+1)}};
  const pictures=(K,z)=>{const key=[S.kite,K|0,z,!!S.night].join();if(art?.key!==key){const c=S.night?blendHex(S.kite[0],'#1a253a',.14):S.kite[0],d=S.night?blendHex(S.kite[1],'#4a5878',.2):S.kite[1];art={key,kite:kitePicture(S.kite,K,z,S.night),shade:shadowPicture(S.kite[2],K,z),bows:[bowPicture(c,K*.095,z),bowPicture(blendHex(d,c,.16),K*.095,z)]}}return art};
  /** Where the string hangs at u (0..1), without the wind. */
  const sag=(o,u)=>o.slot*.92*4*u*(1-u),foot=o=>o.K*(S.kite[2]==='delta'?.24:.5);
  return{get hot(){return hot},get over(){return over},
    point(x,y,on){if(!on||!W){last=mouse=null;hot=-1;over=false;return}const X=x*W,Y=y*H,o=layout(W,H),dx=last?clamp(X-last[0],-30,30):0,dy=last?clamp(Y-last[1],-30,30):0;last=mouse=[X,Y];hot=-1;over=Math.hypot(X-o.cx-kx,Y-o.cy-ky)<o.K*.5;if(Math.hypot(X-o.cx,Y-o.cy)<o.K*.8){vx+=dx*5;vy+=dy*5;tv+=dx*.05}
      lines.forEach((l,s)=>{for(let n=0;n<SLOTS;n++){const u=(n+1)/(SLOTS+1),px=o.x0+(o.x1-o.x0)*u,py=o.y[s]+sag(o,u)+o.slot*.6,d=Math.hypot(X-px,(Y-py)*.8),near=Math.exp(-d*d/(o.slot*o.slot*1.7));l.w[n]+=dx*near*.55;l.v[n]+=dy*near*3;l.v[n+1]+=dy*near*3;if(Math.abs(X-px)<o.slot*.5&&Math.abs(Y-py)<o.slot*1.1)hot=s*SLOTS+n}});if(hot>=0&&(S.days[hot]||'none')==='none')hot=-1},
    step(dt,t,w,h){W=w;H=h;const o=layout(w,h);blow+=(gust(t+seed*3.7)-blow)*(1-Math.exp(-dt*3));const wind=.35+blow*1.5;
      S.days.forEach((d,n)=>{if(was[n]!==d){if(began&&d==='done'){grown[n]=0;lines[n>=SLOTS?1:0].w[n%SLOTS]+=5}else grown[n]=1;was[n]=d}grown[n]+=(1-grown[n])*(1-Math.exp(-dt*4.5))});
      lines.forEach((l,s)=>{for(let q=0;q<2;q++){for(let n=1;n<SLOTS;n++){l.v[n]+=((l.y[n-1]+l.y[n+1]-2*l.y[n])*260-l.y[n]*22)*dt/2;l.v[n]*=Math.exp(-dt*1.5)}for(let n=1;n<SLOTS;n++)l.y[n]+=l.v[n]*dt/2}
        for(let n=1;n<SLOTS;n++)l.v[n]+=Math.sin(t*1.9-n*.75+s*2.1+seed)*wind*16*dt;for(let n=0;n<SLOTS;n++){l.w[n]+=(-(l.a[n]-.16*wind)*46-l.w[n]*2.7+Math.sin(t*(2.7+.5*Math.sin(l.f[n]))-n*.62+l.f[n]*.4)*wind*3.4)*dt;l.a[n]=clamp(l.a[n]+l.w[n]*dt,-1.15,1.15)}});
      // The kite: up in the wind when today is done, else it hangs low and waits
      const before=lift;lift+=((S.up?1:0)-lift)*(1-Math.exp(-dt*3.2));if(S.up&&before<.02&&began)vy-=150;const tx=lift*(4*Math.sin(t*.9+seed)+2*Math.sin(t*1.7+seed*2))*(.5+wind),ty=mix(o.K*.15,-1,lift)+lift*3*Math.sin(t*1.25+seed)*(.5+wind);vx+=((tx-kx)*34-vx*4.4)*dt;vy+=((ty-ky)*34-vy*4.4)*dt;kx+=vx*dt;ky+=vy*dt;tv+=((mix(o.rest,.10*Math.sin(t*1.1+seed),lift)+vx*.004-turn)*42-tv*5)*dt;turn+=tv*dt;
      const long=Math.max(40,h-46-(o.cy+foot(o))),part=long/(NODES-1),x0=o.cx+kx-Math.sin(turn)*foot(o),y0=o.cy+ky+Math.cos(turn)*foot(o);if(!began||Math.abs(tail[0].x-x0)>w*.4)tail.forEach((a,n)=>{a.x=a.px=x0+2*Math.sin(n*.8+seed);a.y=a.py=y0+n*part});began=true;
      const e=Math.exp(-dt*1.6);tail.forEach((a,n)=>{if(!n){a.x=a.px=x0;a.y=a.py=y0;return}const mx=(a.x-a.px)*e,my=(a.y-a.py)*e;a.px=a.x;a.py=a.y;const push=mouse&&Math.hypot(mouse[0]-a.x,mouse[1]-a.y)<20?(a.x-mouse[0])*22:0;a.x+=mx+(Math.sin(t*2.6-n*.85+seed)*wind*mix(26,90,lift)*Math.min(1,n/4)-(a.x-o.cx)*2.4+push)*dt*dt*4;a.y+=my+560*dt*dt});
      for(let q=0;q<9;q++)for(let n=1;n<NODES;n++){const a=tail[n-1],b=tail[n],dx=b.x-a.x,dy=b.y-a.y,d=Math.hypot(dx,dy)||1,k=(d-part)/d;if(n===1){b.x-=dx*k;b.y-=dy*k}else{a.x+=dx*k*.5;a.y+=dy*k*.5;b.x-=dx*k*.5;b.y-=dy*k*.5}}},
    paint(g,w,h,t){
      const o=layout(w,h),z=Math.min(2,g.getTransform().a||1),A=pictures(o.K,z),night=S.night,[lr,lg,lb]=hex(S.kite[0]),dim=lr*.3+lg*.59+lb*.11<100,c1=night?dim?blendHex(S.kite[0],'#a9cdf4',.42):blendHex(S.kite[0],'#1a253a',.10):S.kite[0],c1h=hex(c1),light=rgb(hex(blendHex(c1,'#ffffff',night?.16:.30))),deep=rgb(hex(blendHex(c1,'#10203a',.30))),plain=night?'#46536f':'#fffdf7',edge=night?'#ffffff40':'#1b283052',m=loom();
      // Where the strings run and every pennant hangs in this moment
      const sets=lines.map((l,s)=>{const at=q=>{const n=Math.min(SLOTS-1,Math.max(0,Math.floor(q))),f=clamp(q-n),u=(q+.5)/(SLOTS+1);return[o.x0+(o.x1-o.x0)*u,o.y[s]+sag(o,u)+mix(l.y[n],l.y[n+1],f)*Math.min(1,u*12,(1-u)*12)]},cloth=[],R=o.slot*.46,tall=Math.min(o.slot*2,54);
        for(let n=0;n<SLOTS;n++){const d=S.days[s*SLOTS+n]||'none';if(d==='none'||d==='rest')continue;const k=.25+.75*grown[s*SLOTS+n],now=s*SLOTS+n===27?1.22:1,[ax,ay]=at(n+.5-.46*now),[bx,by]=at(n+.5+.46*now),mx=(ax+bx)/2,my=(ay+by)/2,a=l.a[n],T=tall*k*now,f=Math.sin(t*5.2+l.f[n]-n*.5)*R*.16*(.5+blow*2),x=mx+Math.sin(a)*T,y=my+Math.cos(a)*T;cloth.push({n,d,ax,ay,bx,by,mx,my,x,y,f,T,a,now:s*SLOTS+n===27,ph:l.f[n]*.55-1.7+a*1.5+.45*Math.sin(t*2.3+l.f[n]),q:Math.sin(a*2.1+Math.sin(t*3.1+l.f[n])*.6)})}
        return{l,s,at,cloth}});
      const shape=(p,dx=0,dy=0)=>{const ux=(p.mx+p.x)/2,uy=(p.my+p.y)/2;g.moveTo(p.ax+dx,p.ay+dy);g.quadraticCurveTo(p.ax*.42+ux*.58+p.f+dx,p.ay*.42+uy*.58+dy,p.x+dx,p.y+dy);g.quadraticCurveTo(p.bx*.42+ux*.58+p.f+dx,p.by*.42+uy*.58+dy,p.bx+dx,p.by+dy);g.closePath()};
      const X=o.cx+kx,Y=o.cy+ky,far=mix(.05,.12,lift)*o.K;
      tailOf(A,X,Y,far);if(m)real();else{for(const e of sets)flat(e);g.save();g.translate(X,Y);g.rotate(turn);g.scale(1+.022*Math.sin(t*2.1+seed)*lift,1);if(over)g.scale(1.04,1.04);g.drawImage(A.kite.c,-A.kite.half,-A.kite.half,2*A.kite.half,2*A.kite.half);g.restore()}
      for(const e of sets)string(e);

      /** The tail and its bows, and the shadow of the kite on the card: farther away the higher it flies. */
      function tailOf(A,X,Y,far){
        g.save();g.globalAlpha=mix(.30,.20,lift)*(night?1.5:1);g.translate(X+far,Y+far*1.5);g.rotate(turn);g.drawImage(A.shade.c,-A.shade.half,-A.shade.half,2*A.shade.half,2*A.shade.half);g.restore();
        const path=()=>{g.beginPath();g.moveTo(tail[0].x,tail[0].y);for(let n=1;n<NODES-1;n++)g.quadraticCurveTo(tail[n].x,tail[n].y,(tail[n].x+tail[n+1].x)/2,(tail[n].y+tail[n+1].y)/2);g.lineTo(tail[NODES-1].x,tail[NODES-1].y)};g.lineCap='round';g.save();g.translate(3,4);path();g.strokeStyle=night?'#00061255':'#12283c1f';g.lineWidth=3;g.stroke();g.restore();path();g.strokeStyle=deep;g.lineWidth=2.4;g.stroke();path();g.strokeStyle=light;g.lineWidth=1;g.stroke();
        const many=Math.min(BOWS,S.row||0);for(let n=0;n<many;n++){const q=(n+.9)*(NODES-1)/(BOWS+.3),j=Math.min(NODES-2,Math.floor(q)),a=tail[j],b=tail[j+1],f=q-j,B=A.bows[n%2];g.save();g.translate(mix(a.x,b.x,f),mix(a.y,b.y,f));g.rotate(Math.atan2(b.y-a.y,b.x-a.x)-PI/2+.16*Math.sin(t*3+n*1.7));g.drawImage(B.c,-B.half,-B.half,2*B.half,2*B.half);g.restore()}
      }
      /** The sail and all pennants as cloth with its own light, in one picture of the graphics card. */
      function real(){
        const key=[S.kite,!!night].join();if(own?.key!==key){own={...own,key,art:flagArt(c1,night?plain:'#f4f1ea',blendHex(c1,night?'#2a3550':'#fffaf0',.58)),silk:sailArt([night?blendHex(S.kite[0],'#1a253a',.06):S.kite[0],night?blendHex(S.kite[1],'#4a5878',.12):S.kite[1],S.kite[2]]),sail:sway(sailNet(S.kite[2]))};own.flags||=flagNet()}
        const {flags,sail}=own,uv=flags.net.uv;let i=0;for(const {cloth} of sets)for(const p of cloth)hangs(p,p.d==='done'?0:p.d==='some'?2:1);flags.net.count=i/(ROWS*COLS)*FLAG.length;
        /** A pennant hangs from its hem to its tip, and one fold runs through it. */
        function hangs(p,panel){const {P,D}=flags,ux=(p.mx+p.x)/2,uy=(p.my+p.y)/2,deep=o.slot*.30*(.75+blow);for(let j=0;j<ROWS;j++){const v=j/(ROWS-1),a=(1-v)*(1-v),b=2*v*(1-v),e=v*v,xa=a*p.ax+b*(p.ax*.42+ux*.58+p.f)+e*p.x,ya=a*p.ay+b*(p.ay*.42+uy*.58)+e*p.y,xb=a*p.bx+b*(p.bx*.42+ux*.58+p.f)+e*p.x,yb=a*p.by+b*(p.by*.42+uy*.58)+e*p.y,r=.30+.70*v,wide=Math.max(o.slot*.55,Math.abs(xb-xa));for(let k=0;k<COLS;k++,i++){const u=k/(COLS-1),A=u*3.1+p.ph,dz=deep*r*3.1*Math.cos(A)/wide,dy=.30*Math.sin(v*3.4+p.ph*.7)-.12,n=1/Math.hypot(dz,dy,1);P[3*i]=mix(xa,xb,u);P[3*i+1]=mix(ya,yb,u);P[3*i+2]=0;D[3*i]=-dz*n;D[3*i+1]=dy*n;D[3*i+2]=n;uv[2*i]=(panel+.06+.88*u)/3;uv[2*i+1]=.01+v*.95}}}
        // The sail: its wings lean back, it bellies between the wood, and its edge flutters
        const {net,P}=sail,k=o.K*(over?1.04:1),yaw=lift*(.34*Math.sin(t*.8+seed)+.12*Math.sin(t*1.9+seed*2))+clamp(vx*.004,-.5,.5)-.10,cy=Math.cos(yaw),sy=Math.sin(yaw),ct=Math.cos(turn),st=Math.sin(turn),full=(.10+.09*blow+.02*Math.sin(t*2.3+seed))*(.55+.45*lift),bars=BARS[S.kite[2]].slice(1).map(b=>b[1]);
        for(let n=0;n<net.N;n++){const x=net.X[n]/SAIL-.6,y=net.Y[n]/SAIL-.54,a=Math.abs(x);let held=1;for(const b of bars)held-=.62*Math.exp(-((y-b)**2)/.006);const zz=-.26*a+full*Math.sin(PI*Math.min(1,a*2.1))*held*(1-.5*Math.abs(y))+.022*(.4+lift)*Math.sin(y*17+x*6-t*8+seed)*smooth(a*2.4+Math.max(0,y)-.35),u=x*cy+zz*sy,v=y;P[3*n]=X+(u*ct-v*st)*k;P[3*n+1]=Y+(u*st+v*ct)*k;P[3*n+2]=(zz*cy-x*sy)*k}
        look(sail);m.draw(g,[{s:flags,x:0,y:0,art:own.art,rough:.5},{s:sail,x:0,y:0,art:own.silk,rough:.42,shade:false}],w,h,z,{night:night?.38:0,shadow:[3,5],dark:.29,blur:1.5});
      }
      /** The same pennants drawn flat, for a computer without a graphics card. */
      function flat({s,cloth}){
        g.fillStyle=night?'#00061238':'#12283c1f';g.beginPath();for(const p of cloth)shape(p,3,5);g.fill();
        for(const p of cloth){const done=p.d==='done',some=p.d==='some';g.beginPath();shape(p);g.fillStyle=done?c1:some?rgb(c1h,.42):plain;g.fill();
          // A fold runs down the cloth: light on one side of it, shade on the other
          const m=.5+.26*p.q,cx=mix(p.ax,p.bx,m),cy=mix(p.ay,p.by,m),side=(x,y,c,al)=>{g.globalAlpha=al;g.fillStyle=c;g.beginPath();g.moveTo(cx,cy);g.lineTo(x,y);g.quadraticCurveTo(x*.42+(p.mx+p.x)/2*.58+p.f,y*.42+(p.my+p.y)/2*.58,p.x,p.y);g.quadraticCurveTo((cx+p.x)/2+p.f*1.6,(cy+p.y)/2,cx,cy);g.fill()};
          if(done){side(p.ax,p.ay,light,.75);side(p.bx,p.by,deep,.42)}else if(!some)side(p.bx,p.by,night?'#0d1526':'#8fa1ad',night?.34:.20);g.globalAlpha=1;if(!done){g.beginPath();shape(p);g.strokeStyle=edge;g.lineWidth=1;g.stroke()}}
      }
      /** The string over the hems, a wooden bead for a day off, a pin at each end, and a line around today and around the day that is meant. */
      function string({s,at,cloth}){
        for(const p of cloth)if(p.now||hot===s*SLOTS+p.n){g.beginPath();shape(p);g.strokeStyle=p.now?night?'#f0f4f7':'#1b2830':deep;g.lineWidth=p.now?1.6:1.4;g.lineJoin='round';g.stroke()}
        g.beginPath();for(let n=0;n<=SLOTS+1;n++){const [x,y]=at(n-.5);g[n?'lineTo':'moveTo'](x,y)}g.strokeStyle=night?'#d8c7a8':'#8a6a48';g.lineWidth=2.2;g.lineJoin=g.lineCap='round';g.stroke();g.strokeStyle='#ffffff66';g.lineWidth=.8;g.stroke();
        if(!m)for(const p of cloth){g.beginPath();g.moveTo(p.ax,p.ay+1);g.lineTo(p.bx,p.by+1);g.strokeStyle=p.d==='done'?deep:p.d==='some'?rgb(c1h,.7):edge;g.lineWidth=3;g.lineCap='butt';g.stroke()}
        for(let n=0;n<SLOTS;n++)if(S.days[s*SLOTS+n]==='rest'){const [x,y]=at(n+.5),q=Math.min(4.6,o.slot*.19);const c=g.createRadialGradient(x-q*.35,y-q*.4,q*.1,x,y,q);c.addColorStop(0,'#f3dbb6');c.addColorStop(.6,'#b98a58');c.addColorStop(1,'#7c5532');g.fillStyle='#12283c26';g.beginPath();g.arc(x+2,y+3,q,0,TAU);g.fill();g.fillStyle=c;g.beginPath();g.arc(x,y,q,0,TAU);g.fill();if(hot===s*SLOTS+n){g.strokeStyle=night?'#fff':'#1b2830';g.lineWidth=1.2;g.stroke()}}
        for(const x of[o.x0,o.x1]){const y=o.y[s];soft(g,x+2,y+3,7,6,'#12283c',.32);const c=g.createRadialGradient(x-1.6,y-2,.4,x,y,5.2);c.addColorStop(0,'#f6dcb4');c.addColorStop(.55,'#c2925c');c.addColorStop(1,'#7f5732');g.fillStyle=c;g.beginPath();g.arc(x,y,5,0,TAU);g.fill()}
      }
    }};
}
