// Lists: a school slate in a frame of beech. What is ticked is wiped with the felt, and its trace stays until the list is cleared.
import {PI,TAU,mix,clamp,smooth,seeded,rgb,soft} from './draw.js';
import {still,sheet,pixels,noise,cloudy,hashOf} from './sill.js';
export const FRAME=16,LEDGE=34;
/** The slate and its frame for one size. */
function boardArt(w,h,z,night){
  const c=sheet(w*z,h*z),g=c.getContext('2d'),q=.5,k=night?.84:1;g.scale(z,z);g.imageSmoothingQuality='high';
  const stone=pixels(w,h,q,(x,y)=>{const n=cloudy(x/120,y/90,5)-.5,s=cloudy((x+y*.42)/170+5,(y-x*.16)/26,4)-.5,d=noise(x*.9,y*.9)-.5,l=(1.06-.18*(y/h))*(1+.22*n)*k,m=Math.max(0,s)*34*k;return[44*l+m+5*d,57*l+m+5*d,62*l+m*1.02+5*d]});g.drawImage(stone,0,0,w,h);
  const r=seeded(3);g.lineCap='round';for(let n=0;n<26;n++){const x=r()*w,y=r()*h,a=-.3+.4*r(),l=20+60*r();g.strokeStyle=`rgba(226,236,236,${.02+.03*r()})`;g.lineWidth=.6+r();g.beginPath();g.moveTo(x,y);g.lineTo(x+Math.cos(a)*l,y+Math.sin(a)*l);g.stroke()}
  // The frame: four pieces, the grain runs along each. The lowest one is a ledge for the chalk
  const beech=(x,y,ww,hh,up)=>{const p=pixels(ww,hh,Math.min(z,1.5),(a,b)=>{const u=up?b:a,v=up?a:b,V=up?ww:hh,m=v/V,i=noise(u/90+x,v*.55+y),f=noise(u/14,v*2.6+x),e=up?1:1,l=(m<.10?1.16:m>.90?.74:1.05-.13*m)*(1+.16*(i-.5)+.10*(f-.5))*k*e;return[222*l,184*l,134*l]});g.drawImage(p,x,y,ww,hh)};
  const B=LEDGE;for(const [a,b,c,d] of [[FRAME,FRAME,w-2*FRAME,12],[FRAME,FRAME,9,h-FRAME-B]]){const s=c>d?g.createLinearGradient(0,b,0,b+d):g.createLinearGradient(a,0,a+c,0);s.addColorStop(0,'rgba(4,10,12,.56)');s.addColorStop(1,'rgba(4,10,12,0)');g.fillStyle=s;g.fillRect(a,b,c,d)}
  beech(0,0,FRAME,h,true);beech(w-FRAME,0,FRAME,h,true);beech(0,0,w,FRAME,false);beech(0,h-B,w,B,false);g.strokeStyle='#5a381a80';g.lineWidth=1;g.strokeRect(FRAME-.5,FRAME-.5,w-2*FRAME+1,h-FRAME-B+1);
  const s=g.createLinearGradient(0,h-B-9,0,h-B);s.addColorStop(0,'rgba(4,10,12,0)');s.addColorStop(1,'rgba(4,10,12,.42)');g.fillStyle=s;g.fillRect(FRAME,h-B-9,w-2*FRAME,9);const d=g.createLinearGradient(0,h-B,0,h);d.addColorStop(0,'rgba(255,244,220,.34)');d.addColorStop(.26,'rgba(255,244,220,.05)');d.addColorStop(.30,'rgba(60,30,6,.26)');d.addColorStop(.42,'rgba(60,30,6,.02)');d.addColorStop(1,'rgba(60,30,6,.20)');g.fillStyle=d;g.fillRect(0,h-B,w,B);
  return still(c);
}
const chalk=(l,c,z)=>still(pixels(l+4,14,z,(x,y)=>{const u=(y-7)/5,e=Math.min(x-1,l+3-x);if(Math.abs(u)>1||e<0)return null;const n=noise(x*.8,y*.8)-.5,k=(.62+.52*Math.sqrt(1-Math.pow(u*.8+.3,2)))*(1+.13*n)*(e<1.6?.92:1),o=clamp((1-Math.abs(u))*5*z+.2)*clamp(e*z*(1+.7*n));return[c[0]*k,c[1]*k,c[2]*k,o]}));
/** The felt: a soft grey pad under a handle of wood. */
const feltArt=z=>still(pixels(74,30,z,(x,y)=>{const top=y<15,r=5,X=Math.max(r-x+1,x-(73-r),0),o=clamp((r+.5-Math.hypot(X,Math.max(0,top?r-y:y-(30-r))))*z);if(o<=0)return null;if(top){const l=(1.18-.040*y)*(1+.14*(noise(x/22,y*.9)-.5));return[176*l,112*l,62*l,o]}const n=noise(x*1.5,y*.34)-.5,l=(1.0-.030*(y-15))*(1+.40*n);return[(y>25?172:98)*l,(y>25?178:104)*l,(y>25?178:112)*l,o]}));
/** What the felt leaves: thin streaks of chalk dust, denser at its edges. */
const traceArt=(seed,z)=>still(pixels(320,34,z,(x,y)=>{const v=(y-17+3*(noise(x/60+seed,2)-.5)*2)/13,e=1-Math.pow(Math.abs(v),3.2);if(e<=0)return null;const s=noise(x/70+seed,y*.62+seed),f=noise(x/11,y*1.6+seed),end=smooth(x/22)*smooth((320-x)/34),a=(.10+.26*s*s+.12*Math.max(0,f-.55)+.10*Math.pow(Math.abs(v),4))*Math.min(1,e*3)*end;return[214,226,226,a]}));

/** S: {rows() -> [{id, x, y, w, h, done}] in pixels of the canvas, night} */
export function slate(S){
  const traces=new Map,dust=[],art=new Map,r=seeded(6);let first=true,felt=null,at=null,rest=0,sweep=0,shown='';const pic=(key,make)=>{let a=art.get(key);if(!a)art.set(key,a=make());return a},home=(w,h)=>[w-FRAME-92,h-LEDGE-19];
  return{traces,quiet:()=>rest>.5&&!first,wake(){rest=0},
    /** The whole slate is wiped once: the ticked ones go. */
    wipe(){sweep=.001;rest=0},
    step(dt,t,w,h){
      const l=S.rows?.()||[],ids=new Set,key=l.map(a=>a.id+(a.done?1:0)+Math.round(a.y)).join();if(key!==shown){shown=key;rest=0}let e=0,job=null;
      for(const a of l)if(a.done){ids.add(a.id);let q=traces.get(a.id);if(!q)traces.set(a.id,q={k:first?1:0,o:1,seed:hashOf(a.id)%50});q.at=a;q.off=false;if(q.k<1){q.k=Math.min(1,q.k+dt/.42);job=q}}for(const [id,q] of traces)if(!ids.has(id)){q.off=true;q.o-=dt*3;e++;if(q.o<=0||first)traces.delete(id)}
      const [X,Y]=home(w,h);at??=[X,Y];if(sweep){sweep+=dt/.75;if(sweep>=1)sweep=0}const to=sweep?[mix(FRAME,w-90,smooth(sweep*1.15)),mix(h*.34,h*.52,.5+.5*Math.sin(sweep*17))]:job?[job.at.x+job.at.w*job.k-36,job.at.y+job.at.h/2-16]:[X,Y],s=1-Math.exp(-dt*(job||sweep?30:7));at[0]+=(to[0]-at[0])*s;at[1]+=(to[1]-at[1])*s;const d=Math.hypot(to[0]-at[0],to[1]-at[1]);
      if((job||sweep)&&r()<dt*50)dust.push({x:at[0]+30*r()+20,y:at[1]+24,v:10,l:0,s:.5+r()});for(let n=dust.length;n--;){const p=dust[n];p.l+=dt;p.v+=120*dt;p.y+=p.v*dt;p.x+=6*dt*(r()-.5);if(p.l>1)dust.splice(n,1)}e+=d+dust.length+(job||sweep?9:0);rest=e<.4?rest+dt:0;
    },
    paint(g,w,h){
      first=false;const z=g.getTransform().a||1,night=!!S.night,b=pic(`${w}|${h}|${z}|${night}`,()=>{for(const k of art.keys())if(k.includes('|'))art.delete(k);return boardArt(w,h,z,night)});g.drawImage(b,0,0,w,h);const inner=h-LEDGE;
      for(const q of traces.values()){const a=q.at;if(!a||a.y+a.h<FRAME||a.y>inner)continue;const p=pic('t'+q.seed+z,()=>traceArt(q.seed,1.5)),W=a.w*smooth(q.k);if(W<2)continue;g.save();g.beginPath();g.rect(FRAME,FRAME,w-2*FRAME,inner-FRAME);g.clip();g.globalAlpha=.8*Math.max(0,q.o);g.drawImage(p,0,0,p.width*Math.max(.05,W/a.w),p.height,a.x,a.y+a.h/2-17,W,34);g.restore()}
      const Y=h-LEDGE+2;for(const [x,l,c,a] of [[34,44,[250,250,246],0],[86,30,[250,190,196],.05],[126,22,[250,226,146],-.04]]){soft(g,x+l/2,Y+5,l*.56,4,'#3a200a',.40);g.save();g.translate(x,Y-8);g.rotate(a);g.drawImage(pic('c'+l+z,()=>chalk(l,c,z)),0,0,l+4,14);g.restore()}
      const f=pic('f'+z,()=>feltArt(z)),[hx,hy]=home(w,h),up=Math.hypot(at[0]-hx,at[1]-hy)>3;soft(g,at[0]+37,at[1]+(up?26:29),40,up?9:5,up?'#04090b':'#3a200a',.42);g.save();g.translate(at[0]+37,at[1]+15);g.rotate(up?-.07:0);g.drawImage(f,-37,-15,74,30);g.restore();g.fillStyle='#e6eeee';for(const p of dust){g.globalAlpha=.5*(1-p.l);g.fillRect(p.x,p.y,1.5*p.s,1.5*p.s)}g.globalAlpha=1;
    }};
}
