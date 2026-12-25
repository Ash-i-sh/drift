// Bills as letters: envelopes on a heap, held down by a smooth stone. The next one to pay lies on top; a paid one is folded and slides away.
import {PI,TAU,mix,clamp,smooth,seeded,rgb,soft} from './draw.js';
import {still,pixels,noise,cloudy,hashOf} from './sill.js';
const W=200,H=132,PAPER=[[250,247,240],[216,182,134],[253,245,228],[205,221,236],[250,236,196],[222,230,206]];
/** One envelope of paper with fibres, a window or a flap, a stamp and its postmark. */
function envelope(seed,z){
  const kind=seed%6,base=PAPER[kind],back=kind===1||kind===4,r=seeded(seed),art=pixels(W+4,H+4,z,(x,y)=>{
    const X=x-2,Y=y-2,q=6,dx=Math.max(q-X,X-(W-q),0),dy=Math.max(q-Y,Y-(H-q),0),o=clamp((q-Math.hypot(dx,dy))*z+.5);if(o<=0)return null;const f=noise(x*1.7+seed,y*.32)-.5,g=noise(x*.9+9,y*2.6)-.5,l=1.03-.085*(X/W*.5+Y/H*.7)+.035*f+.028*g+.02*(cloudy(x/50+seed,y/50,3)-.5),e=Math.min(X,Y)<1.1?1.05:Math.max(X-W+1.6,Y-H+1.6)>0?.80:1;return[base[0]*l*e,base[1]*l*e,base[2]*l*e,o]}),g=art.getContext('2d');g.scale(z,z);g.translate(2,2);g.lineJoin='round';
  if(back){   // The back, with its flap and a paper seal
    for(const [a,b] of [[[0,H],[W*.40,H*.50]],[[W,H],[W*.60,H*.50]]]){g.strokeStyle='#6b4a2430';g.lineWidth=1.2;g.beginPath();g.moveTo(...a);g.lineTo(...b);g.stroke()}g.save();g.shadowColor='#4a301466';g.shadowBlur=5*z;g.shadowOffsetY=2*z;const q=g.createLinearGradient(0,0,0,H*.62);q.addColorStop(0,rgb(base.map(v=>v*1.0)));q.addColorStop(1,rgb(base.map(v=>v*1.05)));g.fillStyle=q;g.beginPath();g.moveTo(5,1);g.lineTo(W-5,1);g.lineTo(W*.54,H*.57);g.quadraticCurveTo(W*.5,H*.62,W*.46,H*.57);g.closePath();g.fill();g.restore();
    g.save();g.translate(W*.5,H*.50);g.fillStyle='#a8382c';g.shadowColor='#3a0f0a80';g.shadowBlur=3*z;g.shadowOffsetY=1.5*z;g.beginPath();for(let n=0;n<=28;n++){const a=n*TAU/28,k=12.5+1.3*Math.sin(n*2.7+seed);g[n?'lineTo':'moveTo'](Math.cos(a)*k,Math.sin(a)*k)}g.fill();g.restore();g.strokeStyle='#7c2118';g.lineWidth=1.6;g.beginPath();g.arc(W*.5,H*.5,8,0,TAU);g.stroke();g.strokeStyle='#e48a78';g.lineWidth=1.2;g.beginPath();g.arc(W*.5-.6,H*.5-.8,10.6,PI*.95,PI*1.6);g.stroke()}
  else{
    if(kind===2){g.save();g.beginPath();g.roundRect(0,0,W,H,6);g.roundRect(6,6,W-12,H-12,3);g.clip('evenodd');for(let n=-8;n<40;n++){g.fillStyle=['#c8453a','#fdf5e4','#2f5fa3','#fdf5e4'][(n+40)%4];g.beginPath();g.moveTo(n*11,0);g.lineTo(n*11+11,0);g.lineTo(n*11-33,H);g.lineTo(n*11-44,H);g.fill()}g.restore()}
    // The window with the address behind it, only strokes
    g.fillStyle='#00000018';g.beginPath();g.roundRect(17,H*.50-1,84,41,4);g.fill();g.fillStyle='#fdfdfb';g.beginPath();g.roundRect(18,H*.50,82,39,3.4);g.fill();g.fillStyle='#8b8f98';for(const [n,l] of [[0,52],[1,64],[2,38]]){g.beginPath();g.roundRect(25,H*.50+8+n*8.6,l-8*r(),2.6,1.3);g.fill()}const q=g.createLinearGradient(18,0,100,40);q.addColorStop(0,'#ffffff90');q.addColorStop(.5,'#cfe0ee38');q.addColorStop(1,'#ffffff50');g.fillStyle=q;g.beginPath();g.roundRect(18,H*.50,82,39,3.4);g.fill();
    // The stamp: a hill and a sun, with its perforated edge, and the mark of the post
    g.save();g.translate(W-46,12);g.rotate(.03);g.fillStyle='#fffdf6';g.shadowColor='#0003';g.shadowBlur=2*z;g.fillRect(0,0,33,39);g.shadowColor='transparent';g.globalCompositeOperation='destination-out';for(let n=0;n<=8;n++)for(const [x,y] of [[n*33/8,0],[n*33/8,39]]){g.beginPath();g.arc(x,y,1.25,0,TAU);g.fill()}for(let n=1;n<9;n++)for(const x of [0,33]){g.beginPath();g.arc(x,n*39/9,1.25,0,TAU);g.fill()}g.globalCompositeOperation='destination-over';g.fillStyle=rgb(base.map(v=>v*.97));g.fillRect(-2,-2,37,43);g.globalCompositeOperation='source-over';
    const sky=[['#f6b45c','#f7dba4','#2f7d6d'],['#6db0d8','#d6ebf2','#4f8a48'],['#e98a72','#fbd9b4','#5a4a86']][seed%3],s=g.createLinearGradient(0,4,0,35);s.addColorStop(0,sky[0]);s.addColorStop(1,sky[1]);g.fillStyle=s;g.fillRect(4,4,25,31);g.fillStyle='#fff6d8';g.beginPath();g.arc(20,14,4,0,TAU);g.fill();g.fillStyle=sky[2];g.beginPath();g.moveTo(4,35);g.lineTo(4,26);g.quadraticCurveTo(12,18,18,25);g.quadraticCurveTo(24,20,29,24);g.lineTo(29,35);g.fill();g.restore();
    g.strokeStyle='#3b414f70';g.lineWidth=1.5;g.beginPath();g.arc(W-60,34,15,0,TAU);g.stroke();g.lineWidth=1;g.beginPath();g.arc(W-60,34,10.5,0,TAU);g.stroke();for(let n=0;n<4;n++){g.beginPath();for(let k=0;k<=20;k++)g[k?'lineTo':'moveTo'](W-118+k*2.2,24+n*6+1.7*Math.sin(k*.9))}for(let n=0;n<4;n++){g.beginPath();for(let k=0;k<=20;k++)g[k?'lineTo':'moveTo'](W-120+k*2.2,25+n*6+1.6*Math.sin(k*.9));g.stroke()}}
  return{c:still(art),w:W+4,h:H+4,plain:rgb(base.map(v=>v*.90))};
}
/** A pebble from a river, with a white vein around it. */
const pebble=z=>{const w=112,h=84;return{c:still(pixels(w,h,z,(x,y)=>{const u=(x-w/2)/50,v=(y-h/2)/35,q=Math.pow(Math.pow(Math.abs(u),2.3)+Math.pow(Math.abs(v+.05*u),2.3),1/2.3),o=clamp((1-q)*36*z+.5);if(o<=0)return null;const nz=Math.pow(Math.max(0,1-Math.pow(q,2.6)),.5),l=Math.hypot(u*.8,v*.9,nz)||1,nx=u*.8/l,ny=v*.9/l,n=nz/l,dot=Math.max(0,-.5*nx-.58*ny+.64*n),sp=.42*Math.pow(Math.max(0,-.30*nx-.36*ny+.88*n),30)*255,t=cloudy(u*2.2+4,v*2.6+3,4),grain=.12*(noise(x*2.4,y*2.4)-.5),d=Math.abs(v*.78-u*.46+.10+.26*(noise(u*2.4+2,v*2.4)-.5)),vein=smooth((.085-d)/.05)*.85,vein2=smooth((.03-Math.abs(v*.7-u*.5-.34+.2*(noise(u*3+7,v*3)-.5)))/.02)*.5,k=.36+.80*dot+grain;const c=[mix(104,132,t),mix(114,140,t),mix(124,146,t)].map((a,j)=>mix(a,[236,232,222][j],Math.max(vein,vein2)));return[c[0]*k+sp,c[1]*k+sp,c[2]*k+sp,o]})),w,h}};

/** S: {list() -> [{id}] what is still to pay, the next one first, box(w, h) -> {x, y, w, h}, night, hot: the one somebody looks at} */
export function letters(S){
  const it=[],away=[],art=new Map,r=seeded(3);let first=true,rest=0,last=null,stone={x:0,y:0,z:0,v:0,a:0,va:0},shown='',hot='';const now=()=>(S.list?.()||[]).map(a=>a.id).join()+(S.night?1:0);
  /** No two of them look alike, and the front of a letter is seen more often than its back. */
  const lookOf=(id,old)=>{const used=new Set([...old.values(),...it].map(a=>a.look%6));let n=hashOf(id)%18;for(let k=0;k<6&&used.has(n%6);k++)n=(n+5)%18;return n};
  const pic=(key,make)=>{let a=art.get(key);if(!a)art.set(key,a=make());return a},place=(k,n,id)=>{const s=k%2?1:-1,q=((hashOf(id)%100)/100-.5)*.05;return{a:k?s*(.05+.055*Math.min(4,k))+q:-.035+q*.5,x:k?s*(5+4*Math.min(3,k)):0,y:-13*Math.min(5,k)+(n>1?10:0)}};
  function sync(){const l=S.list?.()||[],key=now();if(hot!==S.hot){hot=S.hot;rest=0}if(key===shown)return;shown=key;rest=0;for(let n=it.length;n--;)if(!l.some(a=>a.id===it[n].id)){const a=it.splice(n,1)[0];if(!first){away.push({...a,t:0});stone.v=-150}}
    const old=new Map(it.map(a=>[a.id,a]));it.length=0;l.slice(0,7).forEach((a,k)=>{const p=place(k,l.length,a.id);let e=old.get(a.id);if(!e){e={id:a.id,look:lookOf(a.id,old),x:first?p.x:260,y:p.y,a:first?p.a:.5,vx:0,vy:0,va:0,up:0};if(!first)stone.v=-150}e.to=p;it.push(e)})}
  const scale=(w,h)=>{const b=S.box?.(w,h)||{x:0,y:0,w,h};return{x:b.x+b.w/2,y:b.y+b.h*.57,k:Math.min(b.w/262,b.h/212)}};
  return{letters:it,away,stone,
    point(x,y,on){if(on&&last){const d=clamp((x-last[0])*30,-3,3);if(d){for(const a of it)a.va+=d*(.5+r()*.6)*.32;rest=0}}last=on?[x,y]:null},
    /** Which letter lies under this place. */
    hit(x,y){const q=S.size;if(!q)return null;const c=scale(...q);for(const a of it){const X=(x-c.x)/c.k-a.x,Y=(y-c.y)/c.k-a.y+a.up,u=X*Math.cos(a.a)+Y*Math.sin(a.a),v=-X*Math.sin(a.a)+Y*Math.cos(a.a);if(Math.abs(u)<W/2&&Math.abs(v)<H/2)return a.id}return null},
    quiet(){return rest>.6&&!first&&hot===S.hot&&now()===shown},
    step(dt,t,w,h){S.size=[w,h];sync();let e=0;for(const a of it){a.vx+=((a.to.x-a.x)*70-a.vx*13)*dt;a.vy+=((a.to.y-a.y)*70-a.vy*13)*dt;a.va+=((a.to.a-a.a)*60-a.va*8)*dt;a.x+=a.vx*dt;a.y+=a.vy*dt;a.a+=a.va*dt;const up=S.hot===a.id?1:0;a.up+=(up*(a===it[0]?7:17)-a.up)*(1-Math.exp(-dt*10));e+=Math.abs(a.vx)+Math.abs(a.vy)+Math.abs(a.va)*40+Math.abs(up*(a===it[0]?7:17)-a.up)}
      stone.v+=(stone.z>0?1100:0)*-dt*-1;stone.z-=stone.v*dt;if(stone.z<=0){stone.z=0;if(stone.v>60)stone.v*=-.22;else stone.v=0}stone.va+=((it.length?0:.2)-stone.a)*30*dt-stone.va*6*dt;stone.a+=stone.va*dt;for(let n=away.length;n--;)if((away[n].t+=dt)>1.5)away.splice(n,1);e+=Math.abs(stone.v)+stone.z+away.length*9;rest=e<.5?rest+dt:0},
    paint(g,w,h){
      const {x,y,k}=scale(w,h),z=(g.getTransform().a||1)*Math.max(1,k),dark=S.night;first=false;g.save();g.translate(x,y);g.scale(k,k);
      const one=(a,o=1)=>{const p=pic('e'+a.look+z,()=>envelope(a.look,z));g.save();g.globalAlpha=o;g.translate(a.x,a.y-a.up);g.rotate(a.a);g.save();g.rotate(-a.a);g.shadowColor='transparent';g.restore();g.fillStyle=dark?'#0000003d':'#5b1f1326';for(const q of [7,4.5,2])g.fillRect(-W/2+q*.4+a.up*.2,-H/2+q+a.up*.3,W,H);g.drawImage(p.c,-p.w/2,-p.h/2,p.w,p.h);g.restore()};
      soft(g,6,H*.52,W*.62,26,'#3a120b',.22);
      // A paid one comes out from under the stone, is folded once and goes
      for(const a of away)if(a.t<.34)one({...a,x:a.x+70*smooth(a.t/.34),y:a.y-10*smooth(a.t/.34),up:0});
      for(const a of [...it].reverse())one(a);
      for(const a of away){if(a.t<.34)continue;const p=pic('e'+a.look+z,()=>envelope(a.look,z)),f=smooth((a.t-.34)/.42),out=Math.pow(clamp((a.t-.72)/.7),2),X=a.x+70+out*420,Y=a.y-10-26*f+out*30;g.save();g.translate(X,Y);g.rotate(a.a*(1-f)+.10*f+.35*out);g.fillStyle=dark?'#00000050':'#5b1f1330';g.fillRect(-W/2+5,8,W,H/2);const q=p.c.width/p.w;g.drawImage(p.c,0,p.h/2*q,p.c.width,p.h/2*q,-p.w/2,0,p.w,p.h/2);const c=Math.cos(PI*f*.985);g.save();g.scale(1+.05*Math.sin(PI*f),c);if(c>0){g.drawImage(p.c,0,0,p.c.width,p.h/2*q,-p.w/2,-p.h/2,p.w,p.h/2);g.fillStyle=`rgba(40,20,10,${.26*(1-c)})`;g.fillRect(-W/2,-H/2,W,H/2)}else{g.fillStyle=p.plain;g.beginPath();g.roundRect(-W/2,-H/2,W,H/2,[6,6,0,0]);g.fill();g.fillStyle=`rgba(255,255,255,${.16*-c})`;g.fillRect(-W/2,-H/2,W,H/2)}g.restore();g.restore()}
      const s=pic('stone'+z,()=>pebble(z)),l=stone.z,sx=it.length?46:0,sy=it.length?it[0].y+30:20;soft(g,sx+10+l*.4,sy+20+l*.5,54+l*.4,27+l*.2,dark?'#000000':'#3a1a10',.44-.004*l);g.translate(sx,sy-l);g.rotate(-.12+stone.a);g.drawImage(s.c,-s.w/2,-s.h/2,s.w,s.h);g.restore();
    }};
}
