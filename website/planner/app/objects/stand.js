// What the open book leans on: a reading stand of walnut with an edge that holds the book, on a desk of oak along the foot of the card.
// It never moves, so it is lit once, point by point, and kept. The book lies between its back and its edge.
import {mix,clamp,smooth,hex,soft} from './draw.js';
import {pixels,noise,cloudy,still,sheet} from './sill.js';
import {plank} from './jars.js';
import {view,ROOM} from './book.js';
const DARK=hex('#5e3519'),LIGHT=hex('#b27a48'),WIDE=1.135,TOP=-ROOM.high-.085,ARCH=.105,LOW=ROOM.high+.012,THICK=.064,DROP=.085;
/** How high the desk is: its upper side and its front. */
export const DESK=[26,18];
/** Walnut with the grain along the board. l: how light this place is. */
const wood=(x,y,seed,l)=>{const warp=noise(x/190+seed,y/70)*2.6+.5*noise(x/60,y/40+seed),k=clamp(.54*cloudy(x/230+seed*3,y/11+warp,4)+.26*noise(x/70+seed,y/2.4+warp*4)+.20*noise(x/26,y/1.15+seed)),j=clamp((k-.26)*1.75),pore=smooth((noise(x/30+9,y/1.3+seed)-.76)/.14)*.13,q=l-pore;return[mix(DARK[0],LIGHT[0],j)*q,mix(DARK[1],LIGHT[1],j)*q,mix(DARK[2],LIGHT[2],j)*q]};

/** S: {box(w,h) -> {x, y, w, desk}: the middle and the width of the open book and the upper edge of the desk, night}. */
export function stand(S){
  let w=0,h=0,z=1,dark=false,B=null,art=new Map;const pic=(k,make)=>{let a=art.get(k);if(!a)art.set(k,a=make());return a},U=()=>B.w/2.30;
  /** The back: a board with a gentle bow at the top, leaning away from us, its edge caught by the light. */
  function board(){
    const u=U(),W=2.8*u,Hh=2.1*u,cx=W/2,cy=Hh*.52,P=view(u,cx,cy),c=sheet(W*z,Hh*z),g=c.getContext('2d'),k=dark?.60:1,out=(m=0)=>{g.beginPath();for(let n=0;n<=40;n++){const s=n/20-1,q=Math.abs(s),y=TOP+m-ARCH*Math.pow(Math.cos(s*Math.PI/2),2)*(1-.2*q)+.05*Math.pow(q,14),p=P(s*(WIDE-m),y,-ROOM.board);g[n?'lineTo':'moveTo'](p[0],p[1])}for(const s of [1,-1]){const p=P(s*(WIDE-m),LOW+.05,-ROOM.board);g.lineTo(p[0],p[1])}g.closePath()};
    g.scale(z,z);g.save();g.filter=`blur(${u*.055*z}px)`;g.translate(u*.085,u*.06);g.fillStyle=dark?'rgba(0,0,0,.55)':'rgba(24,40,58,.34)';out(.02);g.fill();g.restore();   // Its shadow on the wall
    // The thickness of the board, then its face
    g.fillStyle=dark?'#231308':'#4f2c14';g.save();g.translate(u*.007,u*.006);out();g.fill();g.restore();const a=P(-WIDE,TOP-ARCH,0),b=P(WIDE,LOW,0),x0=Math.min(a[0],P(-WIDE,LOW,0)[0]),fw=(b[0]-x0)*1.01,fh=b[1]-a[1]+u*.1;
    // A frame of four rails around a sunken panel, each with its own grain
    const inner=(m=0)=>{g.beginPath();for(let n=0;n<=30;n++){const q=n/15-1,p=P(q*(WIDE-.135-m),TOP+.125+m-ARCH*.62*Math.pow(Math.cos(q*Math.PI/2),2),-ROOM.board);g[n?'lineTo':'moveTo'](p[0],p[1])}for(const q of [1,-1]){const p=P(q*(WIDE-.135-m),LOW-.09-m,-ROOM.board);g.lineTo(p[0],p[1])}g.closePath()};
    const grain=(seed,up,l,s,on)=>pixels(fw*s,fh*s,z,(x,y)=>{x/=s;y/=s;if(!on(x/fw,y/fh))return null;return wood(up?y+300:x,up?(x-(x<fw/2?0:fw))*1.05+y*(x<fw/2?.16:-.16):y,seed,(l-.24*(y/fh)-.14*(x/fw))*k)}),lay=(art,clip)=>{g.save();out();g.clip();clip?.();if(clip)g.clip();g.drawImage(art,x0,a[1]-u*.02,fw,fh);g.restore()},edge=(l,c,wd)=>{g.strokeStyle=c;g.lineWidth=wd;g.beginPath();l.forEach((q,n)=>{const p=P(q[0],q[1],-ROOM.board);g[n?'lineTo':'moveTo'](p[0],p[1])});g.stroke()};
    lay(grain(5,false,1.20,.8,(u,v)=>v<.24||v>.80));lay(grain(23,true,1.14,.8,u=>Math.abs(u-.5)>.33),()=>{g.beginPath();for(const q of [-1,1])[[WIDE+.05,TOP+.02],[WIDE-.135,TOP+.125],[WIDE-.135,LOW+.1],[WIDE+.05,LOW+.1]].forEach(([x,y],n)=>{const p=P(q*x,y,-ROOM.board);g[n?'lineTo':'moveTo'](p[0],p[1])})});g.save();out(.006);g.clip();for(const q of [-1,1])edge([[q*(WIDE+.01),TOP],[q*(WIDE-.135),TOP+.125]],'rgba(28,12,2,.55)',1.1);g.restore();
    lay(grain(41,false,.92,.5,(u,v)=>v>.08),()=>inner());g.save();inner();g.clip();g.filter=`blur(${u*.022*z}px)`;g.strokeStyle='rgba(20,8,0,.75)';g.lineWidth=u*.075;g.translate(u*.018,u*.022);inner(-.02);g.stroke();g.restore();
    g.lineJoin='round';const sweep=(o0,o1)=>{const G=g.createLinearGradient(x0,0,x0+fw,fh);G.addColorStop(0,o0);G.addColorStop(1,o1);return G};g.strokeStyle=sweep(`rgba(255,222,170,${dark?.26:.66})`,'rgba(255,222,170,.08)');g.lineWidth=1.6;out(.004);g.stroke();g.strokeStyle=sweep('rgba(26,10,0,.60)',`rgba(255,220,170,${dark?.18:.42})`);g.lineWidth=1.2;inner();g.stroke();
    return{c:still(c),x:cx,y:cy,w:W,h:Hh};
  }
  /** The edge the book stands on: we see its rounded upper side and its front. */
  function lip(){
    const u=U(),P=view(u,0,0),a=P(-WIDE-.02,LOW,ROOM.lip),b=P(WIDE+.02,LOW+THICK,ROOM.lip),c0=P(WIDE+.02,LOW+THICK,-DROP),W=2*Math.max(b[0],c0[0])+8,top=b[1]-a[1],front=c0[1]-b[1],Hh=top+front+4,k=dark?.60:1,rad=Math.min(9,front*.4);
    const c=pixels(W,Hh,z,(x,y)=>{
      const half=y<top?mix(-a[0],b[0],y/top):b[0],e=half-Math.abs(x-W/2),f=y-2,all=top+front;let r=1;if(e<rad){const d=f<rad*.7?rad*.7-f:f>all-rad?f-(all-rad):0;r=clamp(rad-Math.hypot(rad-e,d)+.5)}const o=clamp(e*z+.5)*clamp(f*z+.5)*clamp((all-f)*z+.5)*r;if(o<=0)return null;
      const n=(f-top)/front,l=f<top?mix(.92,1.22,smooth(f/top)):n<.10?1.34:n>.86?mix(.80,.46,(n-.86)/.14):mix(1.02,.80,n),q=wood(x*.9,f*1.5+40,11,(l-.10*(x/W-.5)-.25*smooth((5-e)/5))*k),gl=f>=top-1&&n<.16?14*k*noise(x/40,3):0;return[q[0]+gl,q[1]+gl*.8,q[2]+gl*.5,o]});
    return{c:still(c),x:W/2,y:-a[1]+2,w:W,h:Hh,foot:a[1]+top+front};
  }
  /** The desk, the feet of the stand and the shadow of it all. */
  function desk(){
    const u=U(),L=pic('lip',lip),hh=DESK[0]+DESK[1],up=90,c=sheet(w*z,(hh+up)*z),g=c.getContext('2d'),n=dark,y=B.desk;g.scale(z,z);g.translate(0,up-y);const dim=g.createLinearGradient(0,y-46,0,y);dim.addColorStop(0,'rgba(24,44,60,0)');dim.addColorStop(1,n?'rgba(0,0,0,.30)':'rgba(24,44,60,.13)');g.fillStyle=dim;g.fillRect(0,y-46,w,46);
    g.drawImage(plank(w,...DESK,z,{seed:12,night:n}),0,y,w,hh);g.save();g.beginPath();g.rect(0,y,w,DESK[0]);g.clip();soft(g,B.x+u*.16,y+DESK[0]*.55,u*1.42,DESK[0]*.95,'#1e0d02',.62);g.restore();
    // Two turned feet carry the edge
    const y0=B.y+L.foot-3,y1=y+DESK[0]*.50,k=n?.60:1;for(const s of [-.80,.80]){const x=B.x+s*u,r=u*.050,H=y1-y0;soft(g,x+4,y1+1,r*1.7,4,'#160800',.75);const f=pixels(2*r+4,H+6,z,(px,py)=>{const v=clamp(py/H),q=r*(.62+.38*Math.sin(clamp((v-.18)/.82)*Math.PI*.86+.12)),e=(px-r-2)/q;if(Math.abs(e)>1.05)return null;const b=H+2.2*Math.sqrt(Math.max(0,1-e*e)),m=Math.sqrt(Math.max(0,1-e*e)),o=clamp((1-Math.abs(e))*q*z+.4)*clamp((b-py)*z+.5);if(o<=0)return null;const q2=wood(px*3,py*.7,17,(.42+.66*m-.34*e+.5*Math.pow(clamp(1-Math.abs(e+.42)*3),2))*k*(1-.5*smooth((.16-v)/.16)));return[...q2,o]});g.drawImage(f,x-r-2,y0,2*r+4,H+6)}
    return{c:still(c),y:y-up,h:hh+up};
  }
  return{
    quiet:()=>dark===!!S.night&&!!B,
    step(dt,t,W,H){const q=S.box(W,H);if(W!==w||H!==h||!B||q.x!==B.x||q.y!==B.y||q.w!==B.w||q.desk!==B.desk){w=W;h=H;B=q;art.clear()}},
    /** Everything behind the book. */
    behind(g){const Z=g.getTransform().a||1;if(Z!==z||dark!==!!S.night){z=Z;dark=!!S.night;art.clear()}if(!B||B.w<40)return;const a=pic('board',board),d=pic('desk',desk);g.drawImage(d.c,0,d.y,w,d.h);g.drawImage(a.c,B.x-a.x,B.y-a.y,a.w,a.h)},
    /** The edge in front of it, with the shadow it throws on the paper. */
    before(g){if(!B||B.w<40)return;const a=pic('lip',lip);g.drawImage(a.c,B.x-a.x,B.y-a.y,a.w,a.h)},
    size:()=>B&&{...B,foot:pic('lip',lip).foot},
  };
}
