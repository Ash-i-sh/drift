// Birthdays: one long cake, a twisted candle for each person. The nearer the day, the larger the flame; one that is blown out smokes.
import {PI,TAU,mix,clamp,smooth,seeded,rgb,soft} from './draw.js';
import {still,pixels,noise,cloudy,hashOf} from './sill.js';
const WAX=[[[244,238,226],[226,92,96]],[[244,238,226],[74,150,172]],[[250,226,150],[238,140,62]],[[244,238,226],[126,170,92]],[[250,214,220],[186,92,150]],[[226,236,244],[84,104,178]]];
/** How large a flame is: a birthday today is a whole one, one in a year still a small one. */
export const flameOf=days=>mix(1,.30,Math.pow(clamp(days/366),.46));
/** The cake: golden sponge with cream and jam between, a white glaze that ran down its side, on a plate. */
function cakeArt(w,z){
  const R=w/2-16,ry=Math.min(27,R*.13),tall=Math.min(62,R*.34),W=w,H=ry*2+tall+26,cx=w/2,top=ry+4,run=a=>7+15*Math.pow(noise(a*5.4+20,3),1.5)+7*smooth((noise(a*13+4,9)-.52)*4);
  const c=pixels(W,H,z,(x,y)=>{
    const u=(x-cx)/R,v=(y-top)/ry,q=u*u+v*v,edge=Math.abs(u)<1?Math.sqrt(1-u*u):0,front=top+ry*edge;
    const pu=(x-cx)/(R+14),py=(y-(top+tall+3))/(ry*1.16),pq=Math.sqrt(pu*pu+py*py);let o,l;
    if(q<=1){const d=1-Math.sqrt(q),n=cloudy(x/34,y/9,3)-.5;l=1.02+.05*n-.10*u-.05*v+.10*Math.exp(-d*26)-(d<.03?.10:0);return[252*l,240*l,226*l]}
    if(Math.abs(u)<=1&&y>=top&&y<front+tall){
      const a=Math.asin(clamp(u,-1,1)),s=(y-front)/tall,px=y-front,drip=run(a),nx=Math.sin(a),nz=Math.cos(a),dot=(Math.max(0,-.48*nx+.80*nz)+.16)*(.46+.54*Math.pow(nz,.55))+.10*Math.max(0,nx-.86)/.14;o=clamp((R-Math.abs(x-cx))*z+.2)*clamp((front+tall-y)*z+.5);
      if(px<drip){const e=(drip-px)/drip,b=Math.max(0,1-(drip-px)/3.4),r=Math.max(0,1-px/5);l=(.60+.44*dot)*(1+.16*r-.24*b)+.03*(noise(x*.4,y*.4)-.5);const sp=80*Math.pow(Math.max(0,1-Math.abs(a+.55)*3.2),2)*smooth(e*3)*(1-r);return[250*l+sp,234*l+sp,218*l+sp,o]}
      const under=Math.max(0,1-(px-drip)/5)*.34,n=noise(x*.95,y*.95),m=noise(x*.33+7,y*.33),t=s+.018*(noise(x*.09,2)-.5),cream=Math.abs(t-.60)<.052,jam=!cream&&t>.60&&t<.715;l=(.44+.62*dot)*(1-under)*(s>.94?.76:1);
      if(cream)return[250*l*(1+.06*(n-.5)),234*l,208*l,o];if(jam){const g=.80+.5*n;return[176*l*g,40*l*g,52*l*g,o]}const pore=n>.70?.80:1,k=l*pore*(.92+.2*m);return[230*k,172*k,98*k,o]}
    if(pq<=1){const e=1-pq;l=(.74+.20*Math.max(0,-pu*.5-py*.2+.6))*(e<.045?1.16:e<.10?.80:1)-Math.max(0,1-Math.abs(pq-.90)*9)*.10;const line=Math.abs(e-.13)<.016;o=clamp(e*70*z);return line?[88*l,120*l,150*l,o]:[234*l,232*l,228*l,o]}
    const py2=(y-(top+tall+6))/(ry*1.16),pq2=Math.sqrt(pu*pu+py2*py2);if(pq2<=1&&py2>0){l=.52+.2*(1-pu);return[214*l,210*l,206*l,clamp((1-pq2)*70*z)]}return null});
  return{c:still(c),w:W,h:H,cx,top,ry,tall,R};
}
/** One candle, twisted, a little see through where the flame stands on it. */
function waxArt(k,tall,z){const w=22,R=5.6,[a,b]=WAX[k];return{c:still(pixels(w,tall+8,z,(x,y)=>{const u=(x-w/2)/R;if(y<4){const d=Math.hypot(u,(y-4)/2.2);if(d>1)return null;const l=1.12-.1*u;return[a[0]*l,a[1]*l,a[2]*l]}const rough=1+.05*(noise(y*.5,k)-.5);if(Math.abs(u)>rough||y>tall+4)return null;const t=Math.asin(clamp(u,-1,1)),n=((t*1.55+y*.135)%PI+PI)%PI/PI,s=smooth((.24-Math.abs(n-.5))*10+.5),c=a.map((v,j)=>mix(v,b[j],s)),l=(.46+.66*Math.max(0,-.5*Math.sin(t)+.80*Math.cos(t)))*(1-.12*Math.abs(Math.sin(n*PI*2))),sp=70*Math.pow(Math.max(0,1-Math.abs(t+.5)*2.8),3),o=clamp((rough-Math.abs(u))*R*z+.3);return[c[0]*l+sp,c[1]*l+sp,c[2]*l+sp,o]})),w,h:tall+8}}
const berry=(kind,z)=>{const r=kind?6.6:5.2;return{r,c:still(pixels(18,18,z,(x,y)=>{const u=(x-9)/r,v=(y-9)/r,q=u*u+v*v;if(q>1)return null;const nz=Math.sqrt(1-q),bump=kind?.28*Math.sin(u*9+Math.round(v*3)*1.6)*Math.sin(v*9.4):0,l=.30+.86*Math.max(0,-.5*u-.62*v+.56*nz)+bump*.5,sp=150*Math.pow(Math.max(0,-.42*u-.52*v+.74*nz),26),c=kind?[206,40,62]:[66,72,132];return[c[0]*l+sp,c[1]*l+sp,c[2]*l+sp,clamp((1-Math.sqrt(q))*r*z+.3)]}))}};

/** S: {list() -> [{id, in}] the nearest first, at(k, w) -> x of its name, base(h) -> where the cake ends} */
export function candles(S){
  const flames=[],puffs=[],art=new Map,r=seeded(8);let last=null,wind=0,first=true,shown='';const pic=(key,make)=>{let a=art.get(key);if(!a)art.set(key,a=make());return a};
  function sync(w){const l=(S.list?.()||[]).slice(0,6),key=l.map(a=>a.id).join();if(key!==shown){shown=key;const old=new Map(flames.map(a=>[a.id,a]));flames.length=0;l.forEach((a,k)=>flames.push(old.get(a.id)||{id:a.id,x:null,now:first?flameOf(a.in):0,q:0,v:0,p:r()*9,out:0,hue:0}))}
    const used=new Set;l.forEach((a,k)=>{const f=flames[k];f.want=flameOf(a.in);f.to=S.at?S.at(k,w):w*(k+.5)/l.length;f.x??=f.to;let c=hashOf(a.id)%WAX.length;while(used.has(c)&&used.size<WAX.length)c=(c+1)%WAX.length;used.add(c);f.hue=c})}
  const seat=(w,h)=>{const wide=Math.min(w-44,540),z=wide*.5-16,ry=Math.min(27,z*.13),tall=Math.min(62,z*.34),base=(S.base?.(h)??h-76),y=base-(ry*2+tall+20);return{wide,y,top:y+ry+4,ry}},high=h=>clamp((S.base?.(h)??h-76)*.24,44,74);
  function flame(g,x,y,f,t){
    const s=f.now*(1+.05*Math.sin(t*9+f.p*7)+.035*Math.sin(t*17+f.p*3));if(s<.03)return;const H=50*s,B=H*.235,q=f.q+.05*Math.sin(t*2.3+f.p),tx=x+q*H,ty=y-H;g.save();g.globalCompositeOperation='lighter';soft(g,x+q*H*.4,y-H*.42,H*2.5,H*2.5,'#ff9a3c',.26);soft(g,x+q*H*.4,y-H*.42,H*1.0,H*1.1,'#ffcf86',.30);g.globalCompositeOperation='source-over';
    const drop=(k,up,c)=>{g.fillStyle=c;g.beginPath();g.moveTo(x,y+2);g.bezierCurveTo(x-B*1.5*k,y-H*.06,x-B*1.02*k+q*H*.30,y-H*.46*up,mix(x,tx,up),y-H*up);g.bezierCurveTo(x+B*1.02*k+q*H*.30,y-H*.46*up,x+B*1.5*k,y-H*.06,x,y+2);g.fill()};
    let c=g.createLinearGradient(0,ty,0,y+2);c.addColorStop(0,'rgba(255,120,30,.10)');c.addColorStop(.22,'rgba(255,150,46,.86)');c.addColorStop(.62,'rgba(255,206,104,.96)');c.addColorStop(.90,'rgba(255,170,80,.70)');c.addColorStop(1,'rgba(70,110,255,.42)');drop(1,1,c);c=g.createLinearGradient(0,y-H*.78,0,y);c.addColorStop(0,'rgba(255,240,190,.10)');c.addColorStop(.34,'rgba(255,249,222,.96)');c.addColorStop(.74,'rgba(255,238,178,.90)');c.addColorStop(1,'rgba(255,190,110,0)');drop(.60,.78,c);g.restore();
  }
  return{flames,puffs,
    /** Its birthday was wished for: the flame goes out, and a small one comes back for the next year. */
    blow(id){const f=flames.find(a=>a.id===id);if(!f)return;f.out=1.9;f.now=0;f.puff=1.2},
    point(x,y,on){if(on&&last){wind+=clamp((x-last[0])*9,-1.2,1.2);S.X=x}last=on?[x,y]:null},
    step(dt,t,w,h){sync(w);first=false;wind*=Math.exp(-dt*3);const {top}=seat(w,h),C=high(h);for(const f of flames){f.x+=(f.to-f.x)*(1-Math.exp(-dt*6));f.out=Math.max(0,f.out-dt);f.now+=((f.out?0:f.want)-f.now)*(1-Math.exp(-dt*(f.out?14:2.6)));f.v+=((wind*2.2+.10*Math.sin(t*1.3+f.p*2)-f.q)*60-f.v*7)*dt;f.q=clamp(f.q+f.v*dt,-.8,.8);if(f.puff>0){f.puff-=dt;if(r()<dt*26)puffs.push({x:f.x,y:top-C-4,v:22+14*r(),l:0,p:r()*9,s:.7+.6*r()})}}for(let n=puffs.length;n--;){const p=puffs[n];p.l+=dt;p.y-=p.v*dt;p.x+=Math.sin(p.y*.09+p.p)*9*dt+wind*20*dt;if(p.l>2.2)puffs.splice(n,1)}},
    paint(g,w,h,t){
      if(!flames.length)return;const z=(g.getTransform().a||1),{wide,y,top,ry}=seat(w,h),C=high(h),x0=(w-wide)/2,cake=pic(`c${Math.round(wide)}|${z}`,()=>cakeArt(Math.round(wide),z)),lit=flames.reduce((n,f)=>n+f.now,0)/flames.length;
      g.globalCompositeOperation='lighter';soft(g,w/2,top-C,w*.62,h*.40,'#c2603a',.10+.20*lit);g.globalCompositeOperation='source-over';soft(g,w/2,y+cake.h-10,wide*.52,18,'#07020c',.62);g.drawImage(cake.c,x0,y,cake.w,cake.h);
      const p=seeded(5);for(let n=0;n<Math.round(wide/22);n++){const X=mix(x0+34,x0+wide-34,(n+.5)/Math.round(wide/22)+.012*(p()-.5)),e=(X-w/2)/(wide/2-16),b=pic('b'+(n*7%3?1:0)+z,()=>berry(n*7%3?1:0,z)),Y=top-ry*Math.sqrt(1-e*e)*.52+(n%2)*3;soft(g,X+2,Y+5,8,3.4,'#6b3c2a',.34);g.drawImage(b.c,X-9,Y-9,18,18)}
      // The light of the flames on the glaze, then the candles in it
      g.save();g.beginPath();g.ellipse(w/2,top,wide/2-17,ry-1,0,0,TAU);g.clip();g.fillStyle='rgba(92,40,58,.44)';g.fillRect(0,top-ry,w,ry*2);g.globalCompositeOperation='lighter';for(const f of flames)soft(g,f.x,top+4,84*f.now+10,24*f.now+4,'#ffb060',.80*f.now);g.restore();
      for(const f of flames){const a=pic(`w${f.hue}|${Math.round(C)}|${z}`,()=>waxArt(f.hue,Math.round(C),z)),Y=top+5;soft(g,f.x+3,Y+1,11,3.6,'#5b2a22',.5);g.drawImage(a.c,f.x-a.w/2,Y-a.h+3,a.w,a.h);const head=Y-a.h+7;g.save();g.globalCompositeOperation='lighter';soft(g,f.x,head+7,7,15,'#ff9440',.62*f.now);g.restore();g.strokeStyle='#2a1812';g.lineWidth=1.5;g.lineCap='round';g.beginPath();g.moveTo(f.x,head);g.quadraticCurveTo(f.x+.4,head-4,f.x+1.4+f.q*3,head-7);g.stroke();if(f.now<.1&&f.out){g.fillStyle='#ff7a3a';g.beginPath();g.arc(f.x+1.4,head-7,1.3,0,TAU);g.fill()}flame(g,f.x+.8,head-3,f,t)}
      for(const a of puffs)soft(g,a.x,a.y,(5+13*a.l)*a.s,(6+15*a.l)*a.s,'#d9d2e4',.20*(1-a.l/2.2));
    }};
}
