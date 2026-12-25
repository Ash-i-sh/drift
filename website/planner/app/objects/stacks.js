// Months as stacks of coins one can compare. The coins fall one after the other, a stack sways when somebody passes, and a cord runs at the height that was planned.
import {TAU,clamp,seeded,soft} from './draw.js';
import {strike} from './jars.js';
const Q=.36,THICK=.27;
/** What one coin stands for: a round sum, so small that the tallest stack is as high as the room, and no coin too small to be seen as one. */
const worth=(most,room,R)=>{for(let k=1;k<1e10;k*=10)for(const n of [1,2,5]){const tall=most/(n*k);if(tall<=26&&room/(tall*THICK*.93)>=R*.62)return n*k}return 1e10};
/** S: {list() -> [{id, sum, plan}], night, hot: the id somebody looks at, told(): one coin stands for something else now}. at(x) -> which stack is there. */
export function stacks(S){
  const r=seeded(12),all=new Map;let w=0,h=0,key='',each=1,g0=null,rest=0,last=null,face=null,z=1,dark=null,hot='',first=true;
  const side=()=>S.side||0,lay=()=>{const l=S.list(),wide=(w-2*side())/Math.max(1,l.length),most=Math.max(1,...l.map(a=>Math.max(a.sum,a.plan||0))),R0=Math.min(46,wide*.34),room=h-18-R0*Q*2,was=each;each=worth(most,room,R0);const R=Math.max(12,Math.min(R0,room/((most/each)*THICK*.93+.01)));if(was!==each)S.told?.();return{l,wide,R,step:R*THICK*Math.sqrt(1-Q*Q),base:h-R*Q-8}};
  const sign=()=>[w,h,S.list().map(a=>[a.id,a.sum,a.plan]).join('|')].join('#');
  function sync(){
    const k=sign();if(k===key)return;key=k;rest=0;g0=lay();const ids=new Set;
    g0.l.forEach((a,n)=>{ids.add(a.id);let s=all.get(a.id);if(!s)all.set(a.id,s={coins:[],lean:0,v:0,out:[]});s.x=side()+g0.wide*(n+.5);s.plan=a.plan;const to=a.sum>0?Math.max(1,Math.round(a.sum/each)):0;while(s.coins.length>to){const c=s.coins.pop();s.out.push({...c,y:s.coins.length*g0.step+c.y,v:260,t:0})}
      while(s.coins.length<to){const j=s.coins.length;s.coins.push({dx:(r()-.5)*g0.R*.13,a:(r()-.5)*.02,tone:r()<.62?0:r()<.86?1:3,y:h+60+(first?j*16+n*46:30+j*2),v:0,on:false})}});
    for(const id of all.keys())if(!ids.has(id))all.delete(id);first=false;
  }
  return{at:x=>g0?g0.l[clamp(Math.floor((x*w-side())/g0.wide),0,g0.l.length-1)]?.id:'',get worth(){return each},count:id=>all.get(id)?.coins.length||0,
    quiet(){return rest>.5&&hot===S.hot&&dark===!!S.night&&key===sign()},
    point(x,y,on){if(on&&last&&g0){const d=clamp((x-last[0])*w,-24,24),X=x*w;for(const s of all.values()){const top=g0.base-s.coins.length*g0.step;if(Math.abs(s.x-X)<g0.R*1.5&&y*h>top-20){s.v+=d*.05*clamp((g0.base-y*h)/(g0.base-top+1)+.2);rest=0}}}last=on?[x,y]:null},
    step(dt,t,W,H){w=W;h=H;sync();let e=0;for(const s of all.values()){s.v+=(-s.lean*95-s.v*3.4)*dt;s.lean+=s.v*dt;let below=0;for(const c of s.coins){if(!c.on||c.y>0){c.v+=2600*dt;c.y-=c.v*dt;if(c.y<=below){if(c.v>300&&!c.on){s.v+=(r()-.5)*.5;c.y=below;c.v*=-.12}else{c.y=0;c.v=0}c.on=true;if(c.y<0)c.y=0}e+=c.y>0?1:0}below=Math.max(0,c.y)}
        for(let n=s.out.length;n--;){const c=s.out[n];c.t+=dt;c.v+=900*dt;c.y+=c.v*dt;if(c.t>.6)s.out.splice(n,1)}e+=Math.abs(s.v)*.4+Math.abs(s.lean)*3+s.out.length}rest=e<.02?rest+dt:0},
    paint(g){
      if(!g0)return;const Z=g.getTransform().a||1,{R,step,base,wide,l}=g0;if(Z!==z||dark!==!!S.night||face?.R!==R){z=Z;dark=!!S.night;const c=dark?.82:1;face={R,all:[0,1,2,3].map(tone=>strike({R,z,tone,q:Q,a:0,dim:c,thick:THICK}))}}hot=S.hot;
      // The cord that shows the plan, held by a pin wherever it changes
      const lines=l.map((a,n)=>a.plan?{x0:side()+n*wide+2,x1:side()+(n+1)*wide-2,y:base-a.plan/each*step}:null),pins=[];const pin=(x,y)=>pins.push([x,y]);g.lineCap='round';
      for(let n=0;n<lines.length;n++){const a=lines[n];if(!a)continue;const before=lines[n-1];if(!before||Math.abs(before.y-a.y)>.5)pin(a.x0,a.y);if(!lines[n+1]||Math.abs(lines[n+1].y-a.y)>.5)pin(a.x1,a.y);const x1=lines[n+1]&&Math.abs(lines[n+1].y-a.y)<=.5?a.x1+4:a.x1;for(const [c,lw,d] of [[dark?'rgba(0,0,0,.5)':'rgba(20,40,60,.22)',3,2.4],[dark?'#4f9c93':'#1f6f68',2.6,0],[dark?'rgba(200,255,246,.55)':'rgba(190,240,232,.75)',1,-.6]]){g.strokeStyle=c;g.lineWidth=lw;g.setLineDash(d<0?[2.5,3.5]:[]);g.beginPath();g.moveTo(a.x0,a.y+d);g.lineTo(x1,a.y+d);g.stroke()}g.setLineDash([])}
      for(const [n,a] of l.entries()){const s=all.get(a.id);if(!s)continue;const count=s.coins.length,lain=clamp(s.coins.filter(c=>c.on).length/4);if(count){if(lain){soft(g,s.x+R*.5,base+step*.6,R*1.5,R*.50,dark?'#000000':'#1d3550',.42*lain);soft(g,s.x+2,base+step*.8,R*1.1,R*.42,dark?'#000000':'#142840',.5*lain)}}else{g.strokeStyle=dark?'rgba(255,255,255,.35)':'rgba(30,60,90,.35)';g.lineWidth=1.6;g.setLineDash([4,5]);g.beginPath();g.ellipse(s.x,base,R,R*Q,0,0,TAU);g.stroke();g.setLineDash([])}
        s.coins.forEach((c,j)=>{const p=face.all[c.tone],k=j/22,x=s.x+c.dx+s.lean*R*.9*k*k*2.2,y=base-(j+1)*step-(c.y||0);if(y<-R*2)return;g.drawImage(p.c,x-p.w/2,y-p.up,p.w,p.h)});
        for(const c of s.out){const p=face.all[c.tone];g.globalAlpha=clamp(1-c.t/.6);g.drawImage(p.c,s.x+c.dx-p.w/2,base-c.y-step-p.up,p.w,p.h);g.globalAlpha=1}}
      for(const [x,y] of pins){soft(g,x+1.5,y+3,7,4,'#0c1c2c',.4);const q=g.createRadialGradient(x-1.6,y-1.8,.4,x,y,4.6);q.addColorStop(0,'#fffbe2');q.addColorStop(.4,'#e8b64c');q.addColorStop(1,'#8a5714');g.fillStyle=q;g.beginPath();g.arc(x,y,4.4,0,TAU);g.fill()}
    }};
}
