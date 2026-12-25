// Books seen from their backs: the ones of this year on a shelf, where they stand, lean and lie, and the ones that come next in a pile.
// Every back is lit thread by thread once and kept. A book has its place, its lean and its weight, and moves there on springs.
import {PI,mix,clamp,smooth,hex,soft} from './draw.js';
import {pixels,noise,cloudy,still,sheet,hashOf} from './sill.js';
import {plank} from './jars.js';
import {CLOTH,FOIL} from './book.js';
const lum=c=>c.map(v=>{v/=255;return v<.03928?v/12.92:Math.pow((v+.055)/1.055,2.4)}).reduce((s,v,n)=>s+v*[.2126,.7152,.0722][n],0),INKS=[hex(FOIL),hex('#24160c')],FACE='"Sitka Heading","Sitka Text",Georgia,serif';
/** The words on a back: pale gold on dark cloth, brown on light cloth. */
const inkOn=c=>{const l=lum(c),k=INKS.map(i=>{const m=lum(i);return(Math.max(l,m)+.05)/(Math.min(l,m)+.05)});return k[0]>=4.6||k[0]>=k[1]?FOIL:'#24160c'};
/** How a book was bound: always the same for the same book. Cloth with raised cords, cloth with a paper label, a paper jacket with a band, a thin paperback. */
const binding=b=>{const s=hashOf(b.id+b.title);return{s,kind:(b.pages&&b.pages<200)?3:s%3,hue:b.hue%12,tall:.76+.24*((s>>>5)%100)/100}};
const GOLD=hex('#e8c469'),PRINT=[120,60,44];
/** One back. w: how thick, h: how long. lying: it lies on its side, thick is then up and down. */
function back({w,h,book,lying=false,z,night}){
  const {s,kind,hue}=binding(book),base=hex(CLOTH[hue]).map(v=>kind===3?mix(v,238,.30):kind===2?mix(v,20,.08):v),other=hex(CLOTH[(hue+4+s%4)%12]),paper=hex('#f3e8cf'),k0=night?.64:1,round=[.86,.80,.55,.30][kind],cords=kind===0?lying?[.07,.16,.84,.93]:[.13,.30,.72,.88]:[],lines=kind===1?[.045,.06,.94,.955]:kind===0?[.05,.95]:[],band=kind===2?[[.80,.93],[.06,.075]]:kind===3?[[.0,.05]]:[],W=lying?h:w,H=lying?w:h;
  const c=pixels(W,H,z,(x,y)=>{
    const u=lying?(y/w)*2-1:(x/w)*2-1,v=lying?x/h:y/h,X=lying?y:x,Y=lying?x:y;let nx=u*round+(Math.abs(u)>.86?Math.sign(u)*(Math.abs(u)-.86)*3*(1-round):0),gv=0,col=base,foil=0,rough=.5*(noise(X*1.4,Y*.42+s%50)-.5)+.5*(noise(X*.42+9,Y*1.4)-.5);if(kind>=2)rough*=.28;
    for(const q of cords){const d=(v-q)*h/3.4;if(Math.abs(d)<1)gv-=Math.sin(d*PI)*.62;if(Math.abs(Math.abs(d)-1.7)<.32)foil=1}for(const q of lines)if(Math.abs(v-q)*h<.85)foil=1;for(const [a,b] of band)if(v>a&&v<b)col=other;
    // A label of paper, glued on
    let lab=0;if(kind===1&&!lying&&v>.12&&v<.27&&Math.abs(u)<.80){lab=1;col=paper;const e=Math.hypot(u*w/2,(v-.195)*h),r0=Math.min(w*.17,6)*(.72+.28*Math.cos(6*Math.atan2((v-.195)*h,u*w/2)));if(Math.abs(e-r0)<.65||Math.abs(v-.135)*h<.5||Math.abs(v-.255)*h<.5)col=PRINT}if(kind===3){const cr=Math.min(Math.abs(u-.22),Math.abs(u+.30))*w;if(cr<.8)rough-=.10*(noise(Y*.12,s%9)>.55?1:0)}
    const end=Math.min(v,1-v)*h;if(end<2.4)gv+=(v<.5?-1:1)*(2.4-end)*.22;const wear=smooth((3.5-end)/3.5)*.16*noise(X*.5,Y*.5+3),n=Math.sqrt(1+nx*nx+gv*gv),a=[nx/n,gv/n,1/n],L=lying?a[2]*.80-a[0]*.52-a[1]*.26:a[2]*.80-a[0]*.46-a[1]*.36,gl=Math.pow(clamp(L*1.02),kind>=2?22:9)*(kind>=2?.24:.10);
    let l=(.40+.74*Math.max(0,L))*(1+rough*(lab?.12:.30))+wear+(cloudy(X/26+s%31,Y/60,3)-.5)*.12;l*=1-.38*smooth((Math.abs(u)-.80)/.20);const o=clamp((1-Math.abs(u))*w/2*z+.35)*clamp(Math.min(v,1-v)*h*z+.4);
    if(foil&&!lab){const q=.88*(.62+.62*Math.max(0,L));l*=.12;return[(col[0]*l+GOLD[0]*q)*k0,(col[1]*l+GOLD[1]*q)*k0,(col[2]*l+GOLD[2]*q)*k0,o]}return[(col[0]*l+255*gl)*k0,(col[1]*l+255*gl)*k0,(col[2]*l+255*gl)*k0,o]});
  const g=c.getContext('2d');g.scale(z,z);
  // The title, where there is room to read it
  const top=kind===0?lying?.20:.33:kind===1&&!lying?.31:kind===2?.10:.09,room=(kind===0?lying?.60:.36:kind===2?.66:kind===1&&!lying?.60:.80)*h;g.font=`600 100px ${FACE}`;const mid=top*h+room/2,size=Math.min(w*(lying?.40:.50),lying?21:17,room*98/(g.measureText(book.title).width||1));g.font=`600 ${size}px ${FACE}`;
  if(size>=12.4&&w>=19){g.save();lying?g.translate(mid,w/2+.5):(g.translate(w/2,mid),g.rotate(PI/2));g.textAlign='center';g.textBaseline='middle';const ink=inkOn(base.map(v=>v*.92*k0)),lit=ink===FOIL;g.fillStyle=lit?'rgba(0,0,0,.45)':'rgba(255,255,255,.35)';g.fillText(book.title,.5,1);g.fillStyle=night&&lit?'#efd9a0':ink;g.fillText(book.title,0,0);g.restore()}
  else if(kind!==1||lying){g.save();lying?g.translate(mid,w/2):g.translate(w/2,mid);g.strokeStyle=inkOn(base);g.globalAlpha=.8;g.lineWidth=1.1;const q=Math.min(w*.22,9);g.beginPath();for(let k=0;k<=40;k++){const a=k/40*2*PI,e=q*(.72+.28*Math.cos(a*6));g[k?'lineTo':'moveTo'](Math.cos(a)*e,Math.sin(a)*e)}g.stroke();g.restore()}
  return{c:still(c),w:W,h:H};
}
const spring=(o,k,to,dt,f=150,d=17)=>{const v='v'+k;o[v]=(o[v]||0)+((to-o[k])*f-(o[v]||0)*d)*dt;o[k]+=o[v]*dt};

/** S: {list() -> [{id, title, pages, hue}] the oldest first, box(w,h) -> {x, y, w, tall}: the left end of the board, its upper edge, its length, the room above it, night, hot(id) says which one the pointer touches}. */
export function shelf(S){
  let w=0,h=0,z=1,dark=false,all=[],B=null,key='',shown='',hot='',art=new Map,t0=0;const pic=(k,make)=>{let a=art.get(k);if(!a)art.set(k,a=make());return a};
  /** Who stands, who leans, who lies: three lie on each other now and then, the last one leans on the others. */
  function order(list){
    const T=B.tall,raw=list.map(b=>{const q=binding(b);return{b,q,t:clamp(15+(b.pages||220)*.078,22,54),h:T*mix(.70,1,(q.tall-.76)/.24)}});let f=1.25,out=[];
    for(let go=0;go<12;go++){out=[];let x=16,n=0,since=0,prev=null;const base=raw.length;while(n<base){const left=base-n;if(since>=4&&left>=4&&f>.42&&raw[n].q.s%2===0||since>=6&&left>=4&&f>.42){const three=raw.slice(n,n+3).sort((a,b)=>b.h-a.h);let y=0,long=Math.min(three[0].h*.94,T*.94);for(const [j,a] of three.entries()){const W=Math.min(a.h*.94,long-j*3),t=a.t*f;out.push({a,lie:true,x:x+3+(long-W)*(((a.q.s>>>3)%10)/10),y,t,len:W,to:0});y+=t}x+=long+9;n+=3;since=0;prev={h:y,lie:true};continue}
        const a=raw[n],t=a.t*f,lean=n===base-1&&base>1||prev?.lie&&left>1&&raw[n].q.s%3!==0?.17+.05*((a.q.s>>>7)%10)/10:0,d=!lean?0:prev.h<a.h*Math.cos(lean)?prev.h*Math.tan(lean):a.h*Math.sin(lean);x+=d;out.push({a,lie:false,x,y:0,t,len:a.h,to:-lean});x+=lean?t/Math.cos(lean)+1:t+.6;since++;prev={h:a.h,lie:false,lean};n++}
      if(x<=B.w-14)break;f*=clamp((B.w-14)/x,.6,.97)}
    return out;
  }
  const sign=(l=S.list())=>l.map(b=>b.id+b.hue+b.pages+b.title).join('|');
  function sync(){const list=S.list(),k=[w,h,B.x,B.y,B.w,B.tall].join(),l=sign(list);if(k===key&&l===shown)return;const first=!shown&&!all.length||k!==key,old=new Map(all.map(o=>[o.id,o]));key=k;shown=l;
    all=order(list).map((p,n)=>{const o=first?null:old.get(p.a.b.id),at={id:p.a.b.id,b:p.a.b,q:p.a.q,lie:p.lie,t:p.t,len:p.len,tx:p.x,ty:p.y,ta:p.to,x:p.x,y:p.y,a:p.to,up:0,fall:0,o:1};if(o&&o.lie===p.lie)Object.assign(at,{x:o.x,y:o.y,a:o.a,up:o.up,vx:o.vx,va:o.va});else if(!first&&!o)Object.assign(at,{y:p.y+74,a:0,o:0,wait:.0,vy:0});return at})}
  const spotOf=o=>{const x=B.x+o.x,y=B.y-o.y;return o.lie?{x:x+o.len/2,y:y-o.t/2}:{x:x+Math.sin(o.a)*o.len/2+Math.cos(o.a)*o.t/2,y:y-Math.cos(o.a)*o.len/2+Math.sin(o.a)*o.t/2}};
  const find=(x,y)=>{for(let n=all.length;n--;){const o=all[n],dx=x-B.x-o.x,dy=y-B.y+o.y;if(o.lie){if(dx>=0&&dx<=o.len&&dy<=0&&dy>=-o.t)return o}else{const c=Math.cos(-o.a),s=Math.sin(-o.a),X=dx*c-dy*s,Y=dx*s+dy*c;if(X>=0&&X<=o.t&&Y<=0&&Y>=-o.len)return o}}return null};
  function ground(){
    const c=sheet(w*z,h*z),g=c.getContext('2d'),x=B.x,y=B.y,W=B.w;g.scale(z,z);
    if(dark){const q=g.createRadialGradient(x+W*.5,-30,10,x+W*.5,-30,W*.75);q.addColorStop(0,'rgba(255,206,130,.20)');q.addColorStop(.6,'rgba(255,190,110,.06)');q.addColorStop(1,'rgba(255,190,110,0)');g.fillStyle=q;g.fillRect(0,0,w,h)}
    else{g.save();g.filter=`blur(${8*z}px)`;g.fillStyle='rgba(255,255,250,.42)';g.transform(1,0,-.42,1,0,0);const p=Math.min(150,W*.17),x0=x+W*.40;for(const k of [0,1,2])for(const m of [0,1])g.fillRect(x0+k*(p+16),-20+m*(y*.62+10),p,y*.62);g.restore()}
    // The board hangs on the wall and throws its shadow there
    g.save();g.filter=`blur(${11*z}px)`;g.fillStyle=dark?'rgba(0,0,0,.6)':'rgba(24,44,60,.34)';g.fillRect(x+14,y+16,W-6,26);g.restore();const board=plank(W,12,17,z,{seed:9,night:dark});g.save();g.beginPath();g.roundRect(x,y-7,W,29,[3,3,5,5]);g.clip();g.drawImage(board,x,y-7,W,29);
    const q=g.createLinearGradient(x+W-5,0,x+W,0);q.addColorStop(0,'rgba(30,14,2,0)');q.addColorStop(1,'rgba(30,14,2,.4)');g.fillStyle=q;g.fillRect(x+W-5,y-7,5,29);g.restore();return still(c);
  }
  /** An empty board has only its end of brass, until the first book leans on it. */
  function brass(g){const x=B.x+22,y=B.y,T=Math.min(74,B.tall*.5),q=g.createLinearGradient(x,0,x+13,0);q.addColorStop(0,'#fff0b8');q.addColorStop(.35,'#d9a441');q.addColorStop(1,'#7c4d12');soft(g,x+30,y+1,34,4,'#1e0d02',.4);g.globalAlpha=dark?.8:1;g.fillStyle='#8c5a18';g.beginPath();g.roundRect(x,y-3.5,50,4,2);g.fill();g.fillStyle=q;g.beginPath();g.roundRect(x,y-T,13,T,[6.5,6.5,1,1]);g.fill();g.fillStyle='rgba(255,255,255,.5)';g.fillRect(x+3,y-T+8,1.6,T-14);g.globalAlpha=1}
  return{
    count:()=>all.length,spots:()=>all.map(o=>({id:o.id,...spotOf(o)})),spot:id=>{const o=all.find(o=>o.id===id);return o?spotOf(o):null},
    /** Where the next finished book will stand: the middle of the free place. */
    free:()=>{const last=all.at(-1);return B?[B.x+(last?Math.min(B.w-30,last.tx+last.t+30):40),B.y-B.tall*.45]:null},
    hit:(x,y)=>B?find(x,y)?.id||'':'',
    point(x,y,on){const id=on&&B?find(x*w,y*h)?.id||'':'';if(id!==hot){hot=id;S.hot?.(id)}},
    quiet(){return dark===!!S.night&&shown===sign()&&all.every(o=>Math.abs(o.x-o.tx)+Math.abs(o.y-o.ty)<.05&&Math.abs(o.a-o.ta)<.0005&&o.o===1&&Math.abs(o.up-(o.id===hot?1:0))<.004)},
    step(dt,t,W,H){
      const q=S.box(W,H);if(W!==w||H!==h||!B||q.x!==B.x||q.y!==B.y||q.w!==B.w){w=W;h=H;B=q;art=new Map([...art].filter(([k])=>!k.startsWith('ground')))}sync();
      for(const [n,o] of all.entries()){spring(o,'x',o.tx,dt);spring(o,'up',o.id===hot?1:0,dt,260,26);if(o.o<1||o.y>o.ty+.01||o.vy){o.o=Math.min(1,o.o+dt*4);o.vy=(o.vy||0)-1500*dt;o.y+=o.vy*dt;if(o.y<=o.ty){o.y=o.ty;if(Math.abs(o.vy)>70){for(const p of all)if(p!==o&&Math.abs(p.tx-o.tx)<160)p.va=(p.va||0)-.5*(p.tx<o.tx?1:-1)*(p.lie?0:1);o.vy*=-.16}else o.vy=0}}else{spring(o,'a',o.ta,dt,120,11);if(!o.lie&&o.ta===0&&o.a>.03)o.a=.03}}
    },
    paint(g){
      const Z=g.getTransform().a||1;if(Z!==z||dark!==!!S.night){z=Z;dark=!!S.night;art.clear()}if(!B||S.none)return;g.drawImage(pic('ground'+key+dark,ground),0,0,w,h);if(!all.length)brass(g);
      g.save();g.globalAlpha=1;for(const o of all){const x=B.x+o.x,e=o.lie?o.len:o.t;if(o.y<30)soft(g,x+e/2+4,B.y+1,e*.62+4,4.5,'#1e0d02',.5*o.o)}g.restore();
      for(const o of [...all].sort((a,b)=>(a.id===hot?1:0)-(b.id===hot?1:0))){const p=pic([o.id,o.b.hue,o.b.pages,o.b.title,o.t.toFixed(1),o.len.toFixed(1),o.lie].join('|'),()=>back({w:o.t,h:o.len,book:o.b,lying:o.lie,z,night:dark})),x=B.x+o.x,y=B.y-o.y,u=o.up;g.save();g.globalAlpha=o.o;g.translate(x,y);g.rotate(o.a);const W=p.w,H=p.h,sc=1+.05*u;if(u>.01){soft(g,W/2+5*u,-H/2+7*u,W*.62+16,H*.60+10,'#10202c',.42*u)}g.translate(W/2,-u*4);g.scale(sc,sc);g.translate(-W/2,-H);g.drawImage(p.c,0,0,W,H);
        // Where two backs meet it is dark
        if(!o.lie&&u<.5){const q=g.createLinearGradient(0,0,5,0);q.addColorStop(0,'rgba(14,6,0,.38)');q.addColorStop(1,'rgba(14,6,0,0)');g.fillStyle=q;g.fillRect(0,0,5,H)}g.restore()}
    }};
}

// ---- the pile of what comes next
/** How much height a book of the pile takes. The words beside it take the same. */
export const thickness=b=>Math.round(clamp(46+(b.pages||240)*.075,62,84));
/** S: {list() -> [{id, title, pages, hue}] the next one on top, drag: null | {id, dy}, foot: the board below, moved(id, dy): so far is a book from its place, night}. */
export function pile(S){
  let w=0,h=0,z=1,dark=false,art=new Map,all=new Map,first=true;const pic=(k,make)=>{let a=art.get(k);if(!a)art.set(k,a=make());return a},FOOT=26;
  return{
    quiet(){return!S.drag&&dark===!!S.night&&S.list().map(b=>b.id+b.title+b.pages).join()===[...all.values()].map(o=>o.b.id+o.b.title+o.b.pages).join()&&[...all.values()].every(o=>Math.abs(o.y-o.to)<.08&&Math.abs(o.vy||0)<.5&&o.o===1&&o.up<.004)},where:id=>all.get(id),
    step(dt,t,W,H){
      if(W!==w){art.clear();first=true}w=W;h=H;const l=S.list(),k=clamp(h/Math.max(1,l.reduce((n,b)=>n+thickness(b),0)+FOOT),.2,1.6),seen=new Set;let y=0;
      for(const [n,b] of l.entries()){const q=binding(b),t=thickness(b)*k,to=y+t;y=to;seen.add(b.id);let o=all.get(b.id);if(!o){o={y:first?to:to-50-n*8,o:first?1:0,up:0,a:0};all.set(b.id,o)}Object.assign(o,{b,to,t,len:w*mix(.80,.97,(q.tall-.76)/.24),dx:((q.s>>>9)%100/100-.5)*w*.05});const held=S.drag?.id===b.id;
        o.o=Math.min(1,o.o+dt*5);if(held){o.y=to+S.drag.dy;o.vy=0;spring(o,'up',1,dt,300,28)}else{spring(o,'up',0,dt,220,24);spring(o,'y',to,dt,230,21)}const off=(o.y-to)/k;if(off!==o.off){o.off=Math.abs(off)<.1?0:off;S.moved?.(b.id,o.off)}}
      for(const id of [...all.keys()])if(!seen.has(id))all.delete(id);all=new Map(l.map(b=>[b.id,all.get(b.id)]));first=false;
    },
    paint(g){
      const Z=g.getTransform().a||1;if(Z!==z||dark!==!!S.night){z=Z;dark=!!S.night;art.clear()}const l=[...all.values()].sort((a,b)=>a.up-b.up||b.to-a.to);if(!l.length)return;const y0=Math.max(...l.map(o=>o.to));
      soft(g,w/2+8,y0+24,w*.56,9,'#2a1c08',dark?.6:.34);const board=pic('board'+w,()=>plank(w,9,13,z,{seed:21,night:dark}));g.save();g.beginPath();g.roundRect(0,y0-5,w,22,[2,2,5,5]);g.clip();g.drawImage(board,0,y0-5,w,22);g.restore();soft(g,w/2+4,y0+1,w*.47,3.5,'#1e0d02',.6);
      for(const o of l){const p=pic([o.b.id,o.b.hue,o.b.title,o.b.pages,Math.round(o.t*2),Math.round(o.len)].join('|'),()=>back({w:o.t,h:o.len,book:o.b,lying:true,z,night:dark})),x=(w-o.len)/2+o.dx,u=o.up;g.save();g.globalAlpha=o.o;if(u>.01)soft(g,w/2+3*u,o.y+10*u,o.len*.50,o.t*.50,'#1c1204',.45*u);g.translate(x+o.len/2,o.y-o.t/2);g.rotate(-.012*u);g.scale(1+.025*u,1+.025*u);g.drawImage(p.c,-o.len/2,-o.t/2,o.len,o.t);if(u<.5){const q=g.createLinearGradient(0,-o.t/2,0,-o.t/2+6);q.addColorStop(0,'rgba(14,6,0,.42)');q.addColorStop(1,'rgba(14,6,0,0)');g.fillStyle=o.to-o.t>2?q:'rgba(0,0,0,0)';g.fillRect(-o.len/2,-o.t/2,o.len,6)}g.restore()}
    }};
}
