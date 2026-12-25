// Settings: every choice stands beside a picture of what it does, and what one changes shows at once.
// First the pictures (small pages, a pinwheel, wooden letters, a bowl, a cloth), then the page.
import {el,button,card,chips,mark,pack,rows} from '../ui.js';
import {W} from '../words.js';
import ICONS from '../icons.js';
import {KITES} from '../kites.js';
import {gust} from '../gust.js';
import {createSpring} from '../springs.js';
import {sign,lin,fill} from '../plus.js';
import {PI,TAU,mix,clamp,smooth,seeded,soft,blendHex,rgb} from '../objects/draw.js';
import {sheet,noise,cloudy,pixels,turned} from '../objects/sill.js';
import {kitePicture} from '../objects/pennants.js';
import {carafe} from '../objects/carafe.js';
import {hourglass} from '../objects/hourglass.js';
import {mobile} from '../objects/mobile.js';
import {blobs} from '../objects/blobs.js';
import {coins} from '../objects/coins.js';
import {plants} from '../objects/plants.js';
import {seeds} from '../objects/seeds.js';
import {reeds} from '../objects/reeds.js';
import {chest,wood,heart} from '../objects/chest.js';
const put=(e,t)=>{t=String(t??'');if(e.textContent!==t)e.textContent=t},mix3=(a,b,k)=>[a[0]+(b[0]-a[0])*k,a[1]+(b[1]-a[1])*k,a[2]+(b[2]-a[2])*k],stroke=(g,c,w,path)=>{g.strokeStyle=c;g.lineWidth=w;g.beginPath();path(g);g.stroke()},clock=()=>performance.now()/1000;

// ---- the small pages: what light, dark and by the hour look like
const PW=720,PH=430,HERO=[78,14,628,206],LOOKS=[{ground:'#e3ebee',paper:'#fbfcfa',ink:'#1b2830',soft:'#46555f',hi:'#0f2836',water:['#d9f0f1','#93cfda','#0f2c38'],sand:['#fbebc6','#eec787','#3a2708']},{ground:'#0e1626',paper:'#1a253a',ink:'#f0f4f7',soft:'#b3c0cc',hi:'#ffffff',water:['#12444f','#0c2d3d','#e8f8fa'],sand:['#5a4118','#352409','#fff3da']}];
/** The meadow of a small page, painted point by point once: air, clouds, hills, grass. */
function land(z,night){
  const [,,w,h]=HERO,RISE=[[.50,.13,.0105,3],[.60,.12,.0125,14],[.72,.10,.0085,27]],line=RISE.map(([y,a,f,s])=>Float32Array.from({length:Math.ceil(w*z)+1},(_,i)=>h*(y+a*(cloudy(i/z*f+s,s*1.7,3)-.5)*2))),SKY=night?[[9,17,48],[30,43,100],[92,98,152]]:[[58,130,198],[134,192,230],[226,238,236]],LAND=night?[[34,46,88],[24,50,62],[20,44,46]]:[[134,174,190],[112,166,94],[98,160,60]];
  const c=pixels(w,h,z,(x,y)=>{
    const t=clamp(y/(h*.58));let col=t<.55?mix3(SKY[0],SKY[1],t/.55):mix3(SKY[1],SKY[2],(t-.55)/.45);const i=Math.round(x*z-.5);
    if(y<line[0][i]+2){const band=smooth((x-210)/190)*(1-.55*smooth((y/h-.34)/.16))+.16,n=cloudy(x*.0115,y*.031+5,5),q=smooth((n-.46)/.17)*band;if(q>.01){const lit=clamp(.60+(n-cloudy((x-8)*.0115,(y-6)*.031+5,4))*3.6);col=mix3(col,night?mix3([26,36,82],[132,142,196],lit):mix3([176,198,220],[255,255,253],lit),q*(night?.62:.95))}}
    for(let k=0;k<3;k++){const y0=line[k][i],a=clamp((y-y0)*z+.5);if(!a)continue;const d=(y-y0)/(h-y0),patch=cloudy(x*.016+k*9,y*.055+k*21,3)-.5,blade=noise(x*(.32+.2*k),y*(.10+.05*k)+k*40)-.5,lean=line[k][Math.max(0,i-6)]-line[k][Math.min(line[k].length-1,i+6)],l=1.04-.26*d+patch*.62+blade*(.10+.10*k)+clamp(lean*.02,-.14,.16)+.18*Math.exp(-(y-y0)/3.4);
      let g=LAND[k];g=night?[g[0]*l+10*Math.exp(-(y-y0)/5),g[1]*l+16*Math.exp(-(y-y0)/5),g[2]*l+26*Math.exp(-(y-y0)/5)]:mix3([g[0]*l,g[1]*l,g[2]*l],[206*l,206*l,92*l],clamp(patch*.9+.10)*(k/2));if(k===0)g=mix3(g,SKY[2],night?.30:.40);col=mix3(col,g,a)}
    return[col[0],col[1],col[2],1]});
  const g=c.getContext('2d'),r=seeded(9);g.scale(z,z);const at=(k,x)=>line[k][clamp(Math.round(x*z),0,line[k].length-1)];
  if(night){for(let n=0;n<74;n++){const x=r()*w,y=r()*h*.46;if(Math.hypot(x-592,y-40)<34)continue;fill(g,`rgba(236,240,255,${.35+.6*r()})`,g=>g.arc(x,y,.45+.75*r()*r(),0,TAU))}soft(g,592,40,70,70,'#aebcff',.42);const m=g.createRadialGradient(585,33,2,592,40,18);m.addColorStop(0,'#fffef2');m.addColorStop(1,'#d9d6c2');fill(g,m,g=>g.arc(592,40,16,0,TAU));for(const [x,y,q] of [[587,35,3.4],[598,43,2.6],[590,47,2],[598,32,1.7]])fill(g,'#a9a99a59',g=>g.arc(x,y,q,0,TAU))}
  else{soft(g,592,38,86,86,'#fff3c4',.85);soft(g,592,38,26,26,'#ffffff',1);fill(g,'#fffdf0',g=>g.arc(592,38,12,0,TAU))}
  // Woods on the hills, each crown from many leaves, dark below and lit from the upper left.
  const tree=(x,y,R)=>{soft(g,x+R*.5,y+R*.1,R*1.6,R*.30,night?'#050b18':'#29482b',.5);fill(g,night?'#0d1a20':'#57402a',g=>g.rect(x-R*.08,y-R*.7,R*.16,R*.75));for(let j=0;j<46;j++){const a=r()*TAU,d=Math.sqrt(r())*R*.78,X=x+Math.cos(a)*d,Y=y-R*1.15+Math.sin(a)*d*.86,l=clamp(.5-(Math.cos(a)*.5+Math.sin(a)*.8)*d/R*.72+(r()-.5)*.3)*(.35+.65*j/46);fill(g,rgb(night?mix3([12,26,38],[52,84,104],l):mix3([38,84,44],[158,196,84],l)),g=>g.arc(X,Y,R*(.17+.15*r()),0,TAU))}};
  for(const [x,R,k] of [[34,7,0],[49,9,0],[63,7,0],[262,6,0],[274,8,0],[401,7,0],[415,6,0],[590,9,0],[606,7,0],[128,13,1],[150,17,1],[176,12,1],[470,12,1],[489,16,1],[598,20,1]])tree(x,at(k,x)+R*.35+(k?5:2),R);
  // The nearest grass, and flowers in it.
  g.lineCap='round';for(let n=0;n<1100;n++){const q=Math.pow(r(),.8),x=r()*w,y=mix(at(2,x)+6,h+4,q),l=2.4+7*q,b=(r()-.4)*l*.7,c=night?mix3([16,40,44],[60,96,110],r()*r()):mix3([58,118,36],[178,208,92],r());stroke(g,rgb(c,.75),.45+.65*q,g=>{g.moveTo(x,y);g.quadraticCurveTo(x+b*.2,y-l*.6,x+b,y-l)})}
  for(let n=0;n<150;n++){const q=Math.pow(r(),.65),x=r()*w,y=mix(at(2,x)+9,h-2,q),s=.7+2.1*q,c=['#e8513a','#ffffff','#f6c83e','#5d7ee0','#ee8fb2'][r()*5|0];g.globalAlpha=night?.42:1;fill(g,night?blendHex(c,'#2a3a78',.55):blendHex(c,'#5a1c12',.24),g=>g.ellipse(x+s*.2,y+s*.25,s,s*.72,0,0,TAU));fill(g,night?blendHex(c,'#5a6cb0',.5):c,g=>g.ellipse(x,y,s*.94,s*.66,0,0,TAU));if(q>.4)fill(g,c==='#ffffff'?'#f0b52e':'#3a1a14',g=>g.arc(x,y,s*.26,0,TAU))}g.globalAlpha=1;return c;
}
/** Everything on such a page that does not move. */
function still(z,night){
  const c=sheet(PW*z,PH*z),g=c.getContext('2d'),C=LOOKS[night?1:0],[hx,hy,hw,hh]=HERO,box=(x,y,w,h,r,f)=>{g.save();g.shadowColor=night?'#0008':'#1c334040';g.shadowBlur=14*z;g.shadowOffsetY=6*z;fill(g,f,g=>g.roundRect(x,y,w,h,r));g.restore()};g.scale(z,z);g.fillStyle=C.ground;g.fillRect(0,0,PW,PH);
  box(14,14,50,PH-28,20,C.paper);['today','week','habits','home','journal','calm'].forEach((n,j)=>{const s=ICONS[n]||'',line=/stroke="currentColor"/.test(s),y=26+j*44;if(!j)fill(g,'#1f7a70',g=>g.roundRect(20,y,38,36,12));g.save();g.translate(28,y+7);g.scale(22/256,22/256);g.strokeStyle=g.fillStyle=j?C.soft:'#ffffff';g.lineWidth=16;g.lineCap=g.lineJoin='round';for(const [,d] of s.matchAll(/ d="([^"]+)"/g)){const p=new Path2D(d);line?g.stroke(p):g.fill(p)}g.restore()});fill(g,C.ink,g=>g.arc(39,PH-40,17,0,TAU));stroke(g,night?'#16222b':'#ffffff',2.4,g=>{g.moveTo(32,PH-40);g.lineTo(46,PH-40);g.moveTo(39,PH-47);g.lineTo(39,PH-33)});
  box(hx,hy,hw,hh,22,C.paper);g.save();g.beginPath();g.roundRect(hx,hy,hw,hh,22);g.clip();g.drawImage(land(z,night),hx,hy,hw,hh);g.restore();g.fillStyle=C.hi;g.font='400 39px "Sitka Display","Sitka",Georgia,serif';g.textBaseline='alphabetic';g.fillText(night?'Good evening':'Good morning',hx+24,hy+52);
  const y=236,h=PH-14-y,face=(x,w,f,ink,title)=>{box(x,y,w,h,20,Array.isArray(f)?lin(g,x,y,x+w*.2,y+h,f[0],f[1]):f);g.fillStyle=ink;g.font='400 23px "Sitka Display","Sitka",Georgia,serif';g.fillText(title,x+16,y+31)};face(78,300,C.paper,C.ink,'Habits');face(392,150,C.water,C.water[2],'Water');face(556,150,C.sand,C.sand[2],'Focus');
  [[0,1],[1,0],[2,1],[4,0]].forEach(([n,on],j)=>{const x=92+(j%2)*138,Y=y+44+(j>>1)*62,k=KITES[n];fill(g,blendHex(C.paper,k[0],on?.46:.17),g=>g.roundRect(x,Y,130,54,14));const p=kitePicture(k,30,z*2,night);g.drawImage(p.c,x+25-p.half,Y+27-p.half,p.half*2,p.half*2);fill(g,rgb(night?[240,244,247]:[27,40,48],.62),g=>{g.roundRect(x+48,Y+19,[42,50,36,46][j],5,2.5);g.roundRect(x+48,Y+30,[26,30,24,20][j],4,2)});if(on)fill(g,'#1f7a70',g=>g.arc(x+113,Y+16,8,0,TAU));else stroke(g,blendHex(k[0],night?'#f0f4f7':'#1b2830',.3),1.6,g=>g.arc(x+113,Y+16,7.4,0,TAU));if(on){g.lineCap='round';stroke(g,'#ffffff',2,g=>{g.moveTo(x+109.4,Y+16.3);g.lineTo(x+112,Y+18.9);g.lineTo(x+116.8,Y+13.6)})}});return c;
}
/** Three small pages with one life: the same water, the same sand and the same kites, by day, by night, and both. */
function pages(){
  const jug=carafe({level:.66}),sand=hourglass({}),kept=new Map,live={at:-1,k:0,jug:sheet(1,1),sand:sheet(1,1)},K=[[0,372,66,44,455,196],[1,452,112,34,500,200],[2,506,50,40,540,198],[4,584,104,33,592,196]];sand.left=.7;sand.speed=1/90;let blow=0,push=0;
  const base=(z,night)=>{const key=(night?'n':'d')+Math.round(z*200);if(!kept.has(key)){if(kept.size>5)kept.clear();kept.set(key,still(z,night))}return kept.get(key)},wings=(z,night)=>{const key=(night?'N':'D')+Math.round(z*200);if(!kept.has(key))kept.set(key,K.map(a=>kitePicture(KITES[a[0]],a[3],z*1.6,night)));return kept.get(key)};
  /** One step for all three, however many of them are seen. */
  const go=(t,dt,z)=>{if(live.at===t&&live.k===z)return;live.at=t;live.k=z;push*=Math.exp(-dt*1.2);blow+=((.35+.9*gust(clock()))*(1+push)-blow)*(1-Math.exp(-dt*2));if(!sand.running||sand.left<.03)sand.start();for(const [c,it,w,h] of [[live.jug,jug,300,350],[live.sand,sand,260,306]]){const W=Math.round(150*z),H=Math.round(180*z);if(c.width!==W||c.height!==H){c.width=W;c.height=H}const g=c.getContext('2d');g.setTransform(1,0,0,1,0,0);g.clearRect(0,0,W,H);g.setTransform(W/w,0,0,H/h,0,0);for(let j=0;j<2;j++)it.step(dt/2,t,w,h);it.paint(g,w,h,t)}};
  function page(g,w,z,t,night){
    g.drawImage(base(z,night),0,0,w,w*PH/PW);g.save();g.scale(w/PW,w/PW);const P=wings(z,night);g.save();g.translate(HERO[0],HERO[1]);g.lineCap='round';
    K.forEach(([n,bx,by,size,ex,ey],j)=>{const x=bx+(9*Math.sin(t*.53+j*2.1)+6*Math.sin(t*1.1+j))*(.5+.5*blow)+7*blow,y=by+6*Math.sin(t*.71+j*1.7)*(.6+.4*blow)-6*blow,a=.20+.13*Math.sin(t*.9+j*2.6)*(.5+blow),k=KITES[n];stroke(g,night?'#c6d2ff66':'#ffffffb8',.8,g=>{g.moveTo(x,y+size*.1);g.quadraticCurveTo(mix(x,ex,.42)-7,mix(y,ey,.62)+9-6*blow,ex,ey)});
      let X=x-Math.sin(a)*size*.55,Y=y+Math.cos(a)*size*.55;for(let i=0;i<9;i++){const d=1.75-.55*blow+.62*Math.sin(t*3.1-i*.75+j)*(.25+.09*i),nx=X+Math.cos(d)*size*.105,ny=Y+Math.sin(d)*size*.105;stroke(g,i%2?k[1]:k[0],size*(.062-.003*i),g=>{g.moveTo(X,Y);g.lineTo(nx,ny)});X=nx;Y=ny}
      g.save();g.translate(x,y);g.rotate(a);const p=P[j];g.drawImage(p.c,-p.half,-p.half,p.half*2,p.half*2);g.restore()});g.restore();g.drawImage(live.jug,422,266,122,150);g.drawImage(live.sand,556,236,150,180);g.restore();
  }
  const zoom=(g,w)=>g.canvas.width/PW;
  return kind=>{let q=.5,v=0,to=null,t0=-9,veil=null,here=0;const it={
    /** Day and night once across the page, to show what it means. */
    sweep(t){t0=t},point(x,y,on){to=on?clamp(x,.06,.94):null;if(on)push=Math.min(1.4,push+.06)},
    step(dt,t){here=dt;if(kind!=='auto')return;const u=(t-t0)/3.4,want=u<1?(u<.42?mix(1.1,-.1,smooth(u/.42)):mix(-.1,.5,smooth((u-.42)/.58))):to??(.5+.035*Math.sin(t*.42));v+=((want-q)*(u<1?90:26)-v*(u<1?19:9.5))*dt;q+=v*dt},
    paint(g,w,h,t){const z=zoom(g,w);go(t,here,z);if(kind!=='auto')return page(g,w,z,t,kind==='dark');
      page(g,w,z,t,false);const W_=g.canvas.width,H_=g.canvas.height;if(!veil||veil.width!==W_||veil.height!==H_)veil=sheet(W_,H_);const n=veil.getContext('2d'),X=q*w,c=Math.cos(.30),s=Math.sin(.30),band=(g,b,...stops)=>{const p=g.createLinearGradient(X-c*b,h/2-s*b,X+c*b,h/2+s*b);stops.forEach((a,j)=>p.addColorStop(j/(stops.length-1),a));return p};n.setTransform(1,0,0,1,0,0);n.globalCompositeOperation='source-over';n.clearRect(0,0,W_,H_);n.setTransform(W_/w,0,0,W_/w,0,0);page(n,w,z,t,true);n.globalCompositeOperation='destination-in';n.fillStyle=band(n,w*.075,'#0000','#000');n.fillRect(0,0,w,h);
      g.save();g.globalCompositeOperation='soft-light';g.fillStyle=band(g,w*.17,'#ff9a4600','#ff8a4680','#ff7a4600');g.fillRect(0,0,w,h);g.restore();g.drawImage(veil,0,0,w,h);g.save();g.globalCompositeOperation='overlay';g.fillStyle=band(g,w*.10,'#ff8a5000','#f0785038','#c65a8a00');g.fillRect(0,0,w,h);g.restore()},
  };return it}
}

// ---- a pinwheel: paper that really turns. The wind and the pointer push it, the air slows it down; the light stays where it is.
function pinwheel(S){
  let a=.3,om=0,last=null,sway=0,sv=0,bend=0,shade=null;const N=6,INK=[['#e8553f','#ffe2c4'],['#f2ab27','#fff3d2'],['#1c9a8e','#d6f3ea'],['#3f7fd0','#dcebff'],['#8a57b8','#f0e0ff'],['#e27aa0','#ffe6ee']];
  const at=(R,q)=>[Math.cos(q)*R,Math.sin(q)*R],LIGHT=-2.25;
  const vane=(g,R,q,[c1,c2],o,fast)=>{const l=Math.cos(q+.5-LIGHT),dark=blendHex(c1,'#1c1030',.10+.20*(.5-.5*l)),lit=blendHex(c1,'#ffffff',.10+.26*(.5+.5*l)),A=at(R,q),F=at(R*.70,q+.93),M=at(R*.97,q+.42),I=at(R*.40,q+1.02);g.globalAlpha=o;
    fill(g,lin(g,A[0],A[1],F[0],F[1],lit,c1,dark),g=>{g.moveTo(0,0);g.lineTo(A[0],A[1]);g.quadraticCurveTo(M[0],M[1],F[0],F[1]);g.quadraticCurveTo(I[0],I[1],0,0)});
    const T=at(R*.60,q+.30),U=at(R*.50,q+.62),B=at(R*.20,q+.60);if(!fast)fill(g,'#1c103040',g=>{g.moveTo(0,0);g.quadraticCurveTo(T[0]*1.06,T[1]*1.06,A[0],A[1]);g.quadraticCurveTo(U[0]*1.16,U[1]*1.16,B[0],B[1]);g.closePath()});
    fill(g,lin(g,A[0],A[1],B[0],B[1],blendHex(c2,'#ffffff',.5),blendHex(c2,c1,.10+.14*(.5-.5*l)),blendHex(c2,'#5a3c5a',.26)),g=>{g.moveTo(0,0);g.lineTo(A[0],A[1]);g.quadraticCurveTo(U[0],U[1],B[0],B[1]);g.quadraticCurveTo(B[0]*.5,B[1]*.5,0,0)});
    if(fast)return g.globalAlpha=1;for(let n=1;n<4;n++){const p=at(R*(.28+.17*n),q+.13+.03*n);fill(g,rgb([1,3,5].map(i=>parseInt(c1.slice(i,i+2),16)),.6),g=>g.arc(p[0],p[1],R*(.017+.006*n),0,TAU))}stroke(g,'#ffffff99',.9,g=>{g.moveTo(0,0);g.lineTo(A[0],A[1])});g.globalAlpha=1};
  return{get speed(){return om},spin(v){om+=v},point(x,y,on){if(on&&last&&S.wind()>0){const [cx,cy]=S.hub,dx=x-last[0],dy=y-last[1],rx=x-cx,ry=(y-cy)*S.tall,r=Math.hypot(rx,ry);if(r<.6)om=clamp(om+(rx*dy*S.tall-ry*dx)/(r*r+.02)*5.4,-24,24)}last=on?[x,y]:null},
    step(dt,t){const w=S.wind(),b=w*(.55+3.1*gust(clock()));om+=((b*3.3)-om)*(1-Math.exp(-dt*(w?.75:2.6)));if(!w&&Math.abs(om)<.02)om=0;a+=om*dt;sv+=(-(sway-b*.012)*60-sv*3.4)*dt;sway+=sv*dt;bend+=(b-bend)*(1-Math.exp(-dt*1.6))},quiet:()=>false,
    paint(g,w,h,t){const cx=w*S.hub[0],cy=h*S.hub[1],R=S.size(w,h),foot=[cx-R*.06,h-24];S.tall=h/w;
      // Its shadow on the wall behind, soft and to the lower right.
      if(shade?.R!==R){const c=sheet(R*2.5,R*2.5),s=c.getContext('2d');s.filter=`blur(${(R*.035).toFixed(1)}px)`;s.translate(c.width/2,c.height/2);for(let n=0;n<N;n++){const q=n*TAU/N,A=at(R*1.01,q),M=at(R*.99,q+.42),F=at(R*.72,q+.93);fill(s,'#16264a',g=>{g.moveTo(0,0);g.lineTo(A[0],A[1]);g.quadraticCurveTo(M[0],M[1],F[0],F[1]);g.closePath()})}shade={R,c}}
      g.save();g.globalAlpha=S.night?.46:.24;g.translate(cx+R*.20,cy+R*.26);g.rotate(a);g.drawImage(shade.c,-R*1.25,-R*1.25,R*2.5,R*2.5);g.restore();soft(g,cx+R*.2,cy+R*.26,R*1.25,R*1.25,'#16264a',S.night?.22:.10);
      const st=g=>{g.moveTo(cx-R*.035,cy);g.quadraticCurveTo(cx-R*.05+bend*3,mix(cy,foot[1],.5),foot[0]-R*.045,foot[1]);g.lineTo(foot[0]+R*.045,foot[1]);g.quadraticCurveTo(cx+R*.045+bend*3,mix(cy,foot[1],.5),cx+R*.035,cy);g.closePath()};// It stands in a turned wooden foot.
      const fx=foot[0],fy=foot[1],fw=R*.36;soft(g,fx+6,fy+9,fw*1.5,11,'#16264a',S.night?.6:.34);fill(g,lin(g,fx-fw,0,fx+fw,0,'#8a5426','#e6b379','#b9783f','#64391a'),g=>{g.ellipse(fx,fy+6,fw,fw*.24,0,0,PI);g.lineTo(fx-fw,fy);g.ellipse(fx,fy,fw,fw*.24,0,PI,0,true);g.closePath()});fill(g,lin(g,fx-fw,fy-6,fx+fw,fy+8,'#f6d3a2','#cf935a','#a76a35'),g=>g.ellipse(fx,fy,fw,fw*.24,0,0,TAU));stroke(g,'#8a542680',1,g=>g.ellipse(fx,fy,fw*.62,fw*.15,0,0,TAU));soft(g,fx+3,fy+1,R*.14,R*.05,'#2a1408',.6);
      fill(g,lin(g,cx-R*.06,0,cx+R*.05,0,'#8a5a2e','#efc48c','#c08a52','#6d4320'),st);
      g.save();g.translate(cx+sway*R,cy);const step=clamp(om/60*.62,-.4,.4),copies=Math.min(7,Math.max(1,Math.ceil(R*Math.abs(step)/2.2)));for(let c=0;c<copies;c++){const o=copies===1?1:c===0?1:1/(c+1);g.save();const q=a-step*c/copies;for(let n=0;n<N;n++)vane(g,R,q+n*TAU/N,INK[n],o,c<copies-1);g.restore()}
      soft(g,2,4,R*.17,R*.15,'#2a1410',.5);const b=g.createRadialGradient(-R*.03,-R*.035,R*.008,0,0,R*.092);b.addColorStop(0,'#fffbe0');b.addColorStop(.4,'#f2c65c');b.addColorStop(1,'#8f5d16');fill(g,b,g=>g.arc(0,0,R*.085,0,TAU));g.restore()}};
}

// ---- two wooden letters, as printers had them. The chosen one hops.
function letter(S){
  let art=null,key='';const y=createSpring({k:240,c:12,eps:.05}),r=createSpring({k:190,c:9,eps:.001});
  return{hop(){y.v=0;y.vel=-190;r.vel=2.2},quiet:()=>!!art&&S.key()===key&&y.still()&&r.still(),step(dt){y.to=0;r.to=0;y.step(dt);r.step(dt);if(y.v>0){y.v=0;y.vel=-y.vel*.34;r.vel*=.4}},
    paint(g,w,h){const s=Math.min(S.size,h-16),z=g.canvas.width/w,d=s*.13;key=S.key();const k=[s,z,key].join();
      if(art?.k!==k){const c=pixels(s+d,s+d,z,(x,y)=>{const e=(x0,y0,x1,y1)=>clamp((x-x0)*z+.5)*clamp((x1-x)*z+.5)*clamp((y-y0)*z+.5)*clamp((y1-y)*z+.5),fy=y-d,front=e(0,d,s,s+d);if(front){const n=Math.min(x,s-x,fy,s-fy),edge=clamp(1-n/(s*.05)),up=Math.min(x,fy)<Math.min(s-x,s-fy),q=wood(x*1.1+S.seed*40,fy*1.1,S.seed,[228,186,132]),l=1.02-.16*(x+fy)/(2*s)+(up?.20:-.24)*edge;return[q[0]*l,q[1]*l,q[2]*l,front]}
          const u=x-(d-y),top=y<d?clamp((u)*z+.5)*clamp((s-u)*z+.5)*clamp(y*z+.5):0;if(top){const q=wood(u*1.1+S.seed*40,y*3+90,S.seed+3,[246,212,162]);return[q[0]*1.06,q[1]*1.06,q[2]*1.06,top]}const v=y-(d-(x-s)),side=x>=s?clamp(v*z+.5)*clamp((s-v)*z+.5)*clamp((s+d-x)*z+.5):0;if(side){const q=heart((x-s)*2.6,v,S.seed+5,[158,112,68]);return[q[0],q[1],q[2],side]}return null}),
        p=c.getContext('2d');p.scale(z,z);p.font=`400 ${s*.92}px "Sitka Display","Sitka",Georgia,serif`;p.textAlign='center';p.textBaseline='alphabetic';const X=s*.5,Y=d+s*.72;p.fillStyle='#fff0d4b0';p.fillText('a',X+1.1,Y+1.4);p.fillStyle='#3a1f0c';p.fillText('a',X-.8,Y-1);p.fillStyle=lin(p,0,d+s*.2,s*.5,d+s,S.on()?'#1f8478':'#5b4634',S.on()?'#0f544c':'#33251a');p.fillText('a',X,Y);art={k,c,w:s+d}}
      const x=(w-art.w)/2,b=h-8,lift=clamp(-y.v/26);soft(g,w/2+4,b-1,art.w*(.62+.10*lift),7+2*lift,'#2a1a0c',.46-.22*lift);g.save();g.translate(x+s/2,b-s/2+y.v);g.rotate(r.v*.10);g.drawImage(art.c,-s/2,-s/2-d,art.w,art.w);g.restore()}};
}

// ---- a singing bowl: brass, water in it, and a stick that strikes it
function bowl(S){
  let art=null,amp=0,t0=0,T=0;const arm=createSpring({k:120,c:11,eps:.002});arm.to=arm.v=0;let hit=false;
  return{/** much: 0..1. The stick comes down, and rings run over the water. */ring(much){S.much=much;hit=true;arm.vel=-7},tremble(much){amp=Math.max(amp,much*.5);t0=T-.12},quiet:()=>!!art&&amp<.004&&arm.still()&&!hit,
    step(dt,t){T=t;arm.step(dt);if(hit&&arm.v>.0&&arm.vel>0){hit=false;amp=.35+.65*S.much;t0=t;arm.vel*=-.25}amp*=Math.exp(-dt*.85)},
    paint(g,w,h){const z=g.canvas.width/w,R=Math.min(w*.234,h*.40),tall=R*.86,tilt=.30,cx=w*S.at[0],base=h*S.at[1],k=[R|0,z].join();
      if(art?.k!==k){const half=v=>R*(.40+.60*Math.pow(Math.sin(clamp(v*1.04+.02)*PI*.5),.72))*(v>.90?1+.03*Math.sin((v-.90)/.10*PI):1),b=turned({w:R*2.3,h:tall+R*.5,tall,half,tilt,z,skin:(a,v)=>{const beat=noise(a*9+4,v*7)-.5,line=Math.abs(v-.74)<.012||Math.abs(v-.67)<.008?.72:1;return{c:mix3([196,136,50],[232,180,86],clamp(.5+beat*.8)),gloss:.85,sharp:20,u:beat*.16,v:(noise(a*11,v*9+30)-.5)*.16,shade:line}}});art={k,...b}}
      const x=cx-art.w/2,y=base-art.h+3,ty=y+art.base-tall,A=R*1.0,B=R*tilt,shiver=amp*Math.sin(T*46)*.9;soft(g,cx+R*.16,base-2,R*1.05,R*.17,'#1c1206',.55);
      // The cushion under it.
      fill(g,lin(g,cx-R*.8,0,cx+R*.8,0,'#a43c34','#d9644f','#8c2c2a','#5f1c20'),g=>{g.ellipse(cx,base-R*.06,R*.74,R*.19,0,0,TAU)});fill(g,lin(g,0,base-R*.24,0,base,'#ef8a70','#c04a3c'),g=>g.ellipse(cx,base-R*.11,R*.66,R*.14,0,0,TAU));soft(g,cx,base-R*.12,R*.46,R*.10,'#3a0c0c',.6);
      g.drawImage(art.c,x+shiver*.5,y-R*.07,art.w,art.h);const Y=ty-R*.07;fill(g,lin(g,cx-A,Y,cx+A,Y,'#5a3a10','#b27f2c','#f3cf7a'),g=>g.ellipse(cx,Y,A*.975,B*.96,0,0,TAU));
      g.save();g.beginPath();g.ellipse(cx,Y+B*.10,A*.90,B*.84,0,0,TAU);g.clip();const q=g.createLinearGradient(cx-A,Y-B,cx+A,Y+B);q.addColorStop(0,S.night?'#5f94a6':'#a9dbe4');q.addColorStop(.5,S.night?'#2b6274':'#5fb1c2');q.addColorStop(1,'#1c5a6c');g.fillStyle=q;g.fillRect(cx-A,Y-B*1.2,A*2,B*2.6);
      const age=T-t0;for(let n=1;n<15;n++){const u=n/15,on=clamp((age*1.5-u)*5)*amp,v=Math.sin(u*30-T*15)*on;if(Math.abs(v)<.02)continue;stroke(g,v>0?`rgba(255,255,255,${v*.8})`:`rgba(12,52,66,${-v*.6})`,1.5,g=>g.ellipse(cx,Y+B*.10,A*.90*u,B*.84*u,0,0,TAU))}soft(g,cx-A*.36,Y-B*.18,A*.42,B*.34,'#ffffff',.62);g.restore();
      stroke(g,lin(g,cx-A,0,cx+A,0,'#fff6cf','#e9bd62','#8f5d16','#f3cf7a'),R*.045,g=>g.ellipse(cx,Y,A*.985,B*.975,0,0,TAU));
      // The stick, with leather at its end.
      g.save();g.translate(cx+R*1.62,Y-R*.52);g.rotate(-.62+arm.v*.5);g.translate(-R*.02,0);g.lineCap='round';for(let n=0;n<9;n++)soft(g,mix(-R*.58,R*.62,n/8)+R*.10,R*.20,R*.17,R*.10,'#1c1206',.20);stroke(g,lin(g,0,-R*.06,0,R*.06,'#e8b87e','#a96c36','#5f3614'),R*.115,g=>{g.moveTo(-R*.62,0);g.lineTo(R*.66,0)});stroke(g,lin(g,0,-R*.09,0,R*.09,'#7c4a3a','#54281e','#2c100c'),R*.19,g=>{g.moveTo(-R*.62,0);g.lineTo(-R*.30,0)});stroke(g,'#ffffff40',R*.03,g=>{g.moveTo(-R*.6,-R*.05);g.lineTo(R*.6,-R*.035)});g.restore()}};
}

// ---- a cloth over the jar, while the amounts are hidden: threads with a weight, held by the lid
function cloth(S){
  const N=17;let pts=null,down=0,W0=0;const jar=S.jar;
  const lay=(w,h)=>{const jw=Math.min(w*.50,h*.44),jh=jw*1.12;return{cx:Math.max(w*.66,w-jw/2-18-w*.02),top:h-46-jh-jw*.16,w:jw,h:jh}};
  return{get count(){return jar.count},set(n){jar.set(n)},quiet:()=>false,point:(...a)=>{if(!S.hidden())jar.point?.(...a);else if(pts&&a[2])for(const p of pts)p.v+=(.5-a[0])*6*p.k},
    step(dt,t,w,h){jar.step?.(dt,t,w,h);down+=((S.hidden()?1:0)-down)*(1-Math.exp(-dt*(S.hidden()?5:4)));if(!pts||W0!==w){W0=w;pts=Array.from({length:N},(_,n)=>({x:0,v:0,k:.5+.5*Math.sin(n*2.3)**2}))}for(const [n,p] of pts.entries()){const l=pts[n-1]||p,r=pts[n+1]||p;p.v+=((l.x+r.x-2*p.x)*60-p.x*34-p.v*3.6+.5*Math.sin(t*1.1+n*.6)+(1-down)*down*60*(n/N-.5))*dt;p.x+=p.v*dt}},
    paint(g,w,h,t){jar.paint(g,w,h,t);if(down<.01)return;const b=lay(w,h),z=g.canvas.width/w,half=b.w*.60,high=b.top-b.w*.04-(1-down)*h*.62,long=b.h+b.w*.20,edge=(n,q=1)=>{const u=n/(N-1)*2-1,p=pts[n],x=b.cx+u*half*(1.10+.03*Math.sin(n*1.9))+p.x*.6,y=high+long*(.985+.022*Math.sin(n*1.6+1)-.10*u*u)+p.x*.2;return[b.cx+(x-b.cx)*(.80+.20*q),high+(y-high)*q]},
        /** Along the hem from one side to the other, round as cloth falls. */
        along=(g,q,back)=>{for(let j=0;j<N;j++){const n=back?N-1-j:j,p=edge(n,q),m=edge(back?Math.max(0,n-1):Math.min(N-1,n+1),q);if(!j&&!back)g.moveTo(p[0],p[1]);g.quadraticCurveTo(p[0],p[1],(p[0]+m[0])/2,(p[1]+m[1])/2)}};
      g.save();g.globalAlpha=clamp(down*1.6);soft(g,b.cx+6,high+long+2,half*1.1,8,'#1c2a10',.4);const body=g=>{g.moveTo(b.cx-half*.62,high+4);g.quadraticCurveTo(b.cx,high-b.w*.09,b.cx+half*.62,high+4);const r=edge(N-1);g.bezierCurveTo(b.cx+half*.92,high+long*.12,r[0]-3,high+long*.5,r[0],r[1]);along(g,1,true);const l=edge(0);g.bezierCurveTo(l[0]+3,high+long*.5,b.cx-half*.92,high+long*.12,b.cx-half*.62,high+4)};
      fill(g,lin(g,b.cx-half,0,b.cx+half,0,'#f4eee0','#fffdf6','#e6dcc6','#c9bc9f'),body);g.beginPath();body(g);g.clip();
      // Folds that fall from the lid to the hem, stripes that follow them, and the weave.
      for(let n=1;n<N-1;n+=2){const p=edge(n),x0=b.cx+(p[0]-b.cx)*.50,m=(p[0]-b.cx)*.96;const w1=b.w*(.050+.022*Math.sin(n*3.1));fill(g,lin(g,p[0]-w1,0,p[0]+w1,0,'#8f7f5c00','#8f7f5c70','#ffffff00'),g=>{g.moveTo(x0,high+long*.10);g.quadraticCurveTo(b.cx+m-w1,high+long*.5,p[0]-w1,p[1]+8);g.lineTo(p[0]+w1,p[1]+8);g.quadraticCurveTo(b.cx+m+w1*.4,high+long*.5,x0,high+long*.10)})}
      for(const [q,o,wd] of [[.80,.9,b.w*.045],[.88,.9,b.w*.018]])stroke(g,`rgba(196,74,58,${o})`,wd,g=>along(g,q));g.globalAlpha*=.10;stroke(g,'#6b5c3a',.5,g=>{for(let y=high-10;y<high+long+10;y+=2.6){g.moveTo(b.cx-half*1.3,y);g.lineTo(b.cx+half*1.3,y)}for(let x=b.cx-half*1.3;x<b.cx+half*1.3;x+=2.6){g.moveTo(x,high-10);g.lineTo(x,high+long+10)}});g.restore()}};
}

// ---- three kites in a row, for the small card of the habits
const flock=S=>{const kept=new Map,kite=(n,size,z)=>{const key=[n,size,z,S.night].join();if(!kept.has(key)){if(kept.size>9)kept.clear();kept.set(key,kitePicture(KITES[n],size,z,S.night))}return kept.get(key)};return{step(){},paint(g,w,h,t){const z=g.canvas.width/w;[[0,.52,.44,.40],[1,.70,.60,.34],[2,.87,.38,.38]].forEach(([n,x,y,s],j)=>{const size=h*s*1.25,p=kite(n,Math.round(size),z),a=.18+.10*Math.sin(t*.9+j*2);g.save();g.translate(w*x+3*Math.sin(t*.6+j),h*y+3*Math.sin(t*.8+j*2));g.rotate(a);stroke(g,KITES[n][0],2,g=>{g.moveTo(0,size*.5);g.quadraticCurveTo(-5+4*Math.sin(t*2+j),size*.68,2,size*.86)});g.drawImage(p.c,-p.half,-p.half,p.half*2,p.half*2);g.restore()})}}};
/** A small real picture of a kind, standing quietly. */
const stands=(kind,size)=>{const c=sign(kind,size);return{c}};

// ---- the bell one hears when the loudness changes
function bell(volume){
  const A=globalThis.AudioContext;if(!A)return;const a=new A,out=a.createGain(),t=a.currentTime+.02;out.gain.value=volume*volume*.5;out.connect(a.destination);
  for(const [f,v,d] of [[1,.5,3.4],[2.74,.24,2.2],[2.76,.18,2.4],[5.2,.10,1.2],[8.3,.05,.6]]){const o=a.createOscillator(),g=a.createGain();o.frequency.value=233*f;g.gain.setValueAtTime(0,t);g.gain.linearRampToValueAtTime(v,t+.008);g.gain.exponentialRampToValueAtTime(.0004,t+d);o.connect(g).connect(out);o.start(t);o.stop(t+d)}setTimeout(()=>a.close().catch(()=>{}),4200);
}

// ==== the page
const THEMES=[['auto','By the hour'],['light','Light'],['dark','Dark']],SKIES=[['','The hour it is'],['first','First light'],['golden','Golden evening'],['night','Night']];
const LEVELS=[['auto','By itself','Drift looks at this computer and chooses.'],['high','Everything','Wind, grass and light, as rich as they can be.'],['low','A little','Everything moves, in simpler pictures. Good on battery.'],['still','Still','Nothing moves. Every picture stands.']];
const CARDS=[['habits','Habits','paper',6,12],['water','Water','water',3,6],['focus','Focus','sand',3,6],['day','Your day','paper',4,6],['sleep','Sleep','night',5,6],['feel','How you feel','blush',3,6],['jar','Savings','leaf',3,6],['plants','Plants','mist',5,6],['breathe','Breathe','sky',4,6],['year','Your year','paper',12,12]];
const SIGN={water:'glass',sleep:'moon',mood:'mood',energy:'energy',focus:'sand',rest:'seed',reading:'pages',movement:'shoe',medicine:'pill',money:'spend',without:'candle',journal:'note'};
const KEYS=[[['Any letter'],'Write something down'],[['Ctrl','N'],'Write something down, wherever you are'],[['Ctrl','1'],'Today. The other numbers open the pages below it'],[['Ctrl','Z'],'Take the last thing back'],[['Esc'],'Back to Today'],[['E'],'Change the habit or the plant you are on'],[['Page Up'],'The week before. Page Down is the week after'],[['Tab'],'From one thing to the next, and Enter presses it']];
export function create(root,ctx){
  const {state,stage,scene}=ctx,get=()=>state.get(),night={get night(){return ctx.isNight()}},set=(v,fn)=>ctx.act('look.set',v,fn||(t=>Object.assign(t.look,v))).catch(()=>{});let off=[],count=0;
  /** A switch with its words: the whole line can be pressed. */
  const toggle=(name,fn)=>{const id=`set${++count}`,root=el('div','line'),b=el('button','switch','',{type:'button',role:'switch','aria-checked':'false',id,'aria-describedby':id+'h'}),l=el('label','',name,{for:id}),h=el('small','','',{id:id+'h'});l.append(h);root.append(l,b);b.addEventListener('click',()=>fn(b.getAttribute('aria-checked')!=='true'));return{root,b,set(on,say){b.setAttribute('aria-checked',String(!!on));put(h,say)}}};
  /** The picture of a card stands between its heading and its choices, whatever room these need. */
  const stand_=c=>{const g=el('span','grow');g.append(c.canvas);return g};
  const top=el('div','top'),head=el('div');head.append(el('h1','','Settings'),el('p','','What you change shows at once.'));top.append(head);

  // ---- light and dark
  const light=card({cls:'paper w12 light',label:'Light and dark'}),three=el('div','three','',{role:'group','aria-label':'Light and dark'}),make=pages(),looks={};light.root.append(three);
  for(const [k,name] of THEMES){const b=el('button','look','',{type:'button','data-theme':k,'aria-pressed':'false'}),view=el('span','view'),c=el('canvas','','',{'aria-hidden':'true'}),words=el('span','words'),small=el('small'),it=make(k);view.append(c);words.append(el('b','',name),small);b.append(view,words,mark());three.append(b);looks[k]={b,small,it,spot:stage.add(c,it,{every:2,owner:b})};b.addEventListener('click',()=>{if(k==='auto')it.sweep(stage.time);set({theme:k})})}

  // ---- the meadow
  const land=card({cls:'paper w8 land',title:'The meadow'}),view=el('div','view','',{role:'img','aria-label':'The meadow as Today shows it'}),hours=chips(SKIES,'',v=>set({sky:v}),'The light of the meadow'),told=el('p','told'),pair=el('div','pair'),weather=toggle('Weather of the place',on=>set({weather:on})),festive=toggle('Festive days',on=>set({festive:on}));land.root.prepend(view);land.head.append(told);pair.append(weather.root,festive.root);land.body.append(hours.root,pair);
  view.addEventListener('pointermove',e=>{const b=view.getBoundingClientRect();scene.point((e.clientX-b.x)/b.width,(e.clientY-b.y)/b.height,true)});view.addEventListener('pointerleave',()=>scene.point(0,0,false));

  // ---- movement
  const wind=card({cls:'sky w4 wind',title:'Movement',thing:true}),wheel=pinwheel({hub:[.52,.44],tall:1,size:(w,h)=>Math.min(w*.36,h*.40),wind:()=>!ctx.motion||get().look.level==='still'?0:get().look.level==='low'?.45:get().look.level==='high'?1.35:1,...night,get night(){return ctx.isNight()}}),levels=chips(LEVELS.map(a=>[a[0],a[1]]),'auto',v=>{set({level:v});if(v==='high')wheel.spin(9)},'How much moves');wind.body.append(stand_(wind),levels.root);stage.add(wind.canvas,wheel);

  // ---- which cards Today shows
  const what=card({cls:'paper w8 what',title:'What Today shows',say:'Press a card to leave it out.'}),board=el('div','board','',{role:'group','aria-label':'Cards on Today'}),out=el('div','out','',{role:'group','aria-label':'Left out'}),none=el('p','none','Nothing is left out'),aside=el('h3','','Left out'),bits={};what.body.append(board,aside,out);
  const LIVE={habits:()=>flock({get night(){return ctx.isNight()}}),water:()=>carafe({level:.62,box:(w,h)=>({x:w*.76,y:h-30,tall:h*.76})}),focus:()=>{const s=hourglass({box:(w,h)=>({x:w*.76,y:h*.5,tall:h*.68})});s.left=.62;return s},sleep:()=>mobile({hours:[7.5,6.6,8.1,7.1,6.2,7.9,7.4],days:Array(7).fill('')}),feel:()=>blobs({mood:3,only:{x:.74,y:.54,r:.30}}),jar:()=>coins({count:12}),plants:()=>{const l=[{name:'a',dry:.1},{name:'b',dry:.1}];return plants({list:()=>l,get night(){return ctx.isNight()}})},breathe:()=>seeds({get night(){return ctx.isNight()}}),year:()=>reeds({days:Array.from({length:190},(_,n)=>({done:clamp(.95*cloudy(n*.35,3,2)+.35*noise(n*1.7,8)-.1),mood:[1,2,3,3,2,4][Math.floor(cloudy(n*.09,9,2)*4+noise(n*2.3,5)*2.4)%6]})),today:400,get night(){return ctx.isNight()}})};
  for(const [k,name,cls] of CARDS){const b=el('button',`bit ${cls}`,'',{type:'button','data-card':k,'aria-pressed':'true'}),t=el('span','name',name);let thing=null;if(LIVE[k]){const c=el('canvas','','',{'aria-hidden':'true'}),box=c.getBoundingClientRect.bind(c);b.append(c);c.getBoundingClientRect=()=>{const r=box(),z=c.currentCSSZoom||1;return{x:r.x,y:r.y,width:c.offsetWidth*z,height:c.offsetHeight*z}};/* Its true size, also while the card flies. */thing=stage.add(c,scaled(LIVE[k](),SCALE[k],SINK[k]),{every:3,owner:b})}else b.append(stands('task',74).c);b.append(t,mark());bits[k]={b,name,thing};b.addEventListener('click',()=>{const h=new Set(ctx.look.hidden||[]);if(lead(k))return ctx.go('health',{id:lead(k)});h.has(k)?h.delete(k):h.add(k);set({hidden:CARDS.map(a=>a[0]).filter(a=>h.has(a))})})}
  /** Sleep and mood follow what one keeps track of: when that is off, the way leads there. */
  const lead=k=>{const id={sleep:'sleep',feel:'mood'}[k];return id&&!get().life?.list.find(a=>a.id===id)?.on?id:''};let laid='';
  function lay(){
    const hidden=new Set(ctx.look.hidden||[]),small=(what.root.clientWidth||900)<620,gone=k=>hidden.has(k)||!!lead(k),key=small+[...CARDS].map(a=>gone(a[0])?a[0]+lead(a[0]):'').join();if(key===laid)return;const first=!laid;laid=key;const zoom=board.currentCSSZoom||1,was=new Map(Object.values(bits).map(({b})=>[b,b.getBoundingClientRect()])),held=document.activeElement,byKey=held?.dataset?.card&&held.matches(':focus-visible');
    for(const [k] of CARDS){const {b,name}=bits[k],o=gone(k);(o?out:board).append(b);b.setAttribute('aria-pressed',String(!o));b.setAttribute('aria-label',lead(k)?`${name}. You do not write it down. Open Health to begin`:name);b.title=lead(k)?'Not written down yet. Open Health':o?'Put it back on Today':'Leave it out';b.style.gridColumn=''}
    pack(CARDS.filter(a=>!gone(a[0])).map(a=>[bits[a[0]].b,a[small?4:3]]));none.remove();if(!out.children.length)out.append(none);if(held?.dataset?.card)held.focus({preventScroll:true});
    // With the keys the page follows the card to where it went.
    if(byKey){const r=held.getBoundingClientRect(),low=r.bottom+26-innerHeight,high=r.top-26;if(low>0||high<0)document.getElementById('pages')?.scrollBy({top:(low>0?low:high)/zoom,behavior:ctx.motion?'smooth':'auto'})}
    if(first||!ctx.motion)return;for(const {b} of Object.values(bits)){const n=b.getBoundingClientRect(),o=was.get(b);if(!o.width||!n.width||Math.abs(o.x-n.x)+Math.abs(o.y-n.y)+Math.abs(o.width-n.width)<1)continue;const far=(o.top<out.getBoundingClientRect().top)!==(n.top<out.getBoundingClientRect().top),x=(o.x-n.x)/zoom,y=(o.y-n.y)/zoom,X=o.width/n.width,Y=o.height/n.height;b.style.zIndex=far?3:1;
      b.animate(far?[{transform:`translate(${x}px,${y}px) scale(${X},${Y})`},{transform:`translate(${x*.55}px,${y*.72-26}px) scale(${mix(X,1,.4)},${mix(Y,1,.4)}) rotate(${n.top>o.top?3:-3}deg)`,offset:.42},{transform:'none'}]:[{transform:`translate(${x}px,${y}px) scale(${X},${Y})`},{transform:'none'}],{duration:far?560:420,easing:'cubic-bezier(.3,1.18,.4,1)'}).onfinish=()=>{b.style.zIndex=''}}
  }

  // ---- how large the words are
  const type=card({cls:'wood w4 type',title:'Size of the words'}),two=el('div','two','',{role:'group','aria-label':'Size of the words'}),sizes=[];type.body.append(two);let pin=null;
  for(const [v,name,px,seed] of [[false,'Usual',92,2],[true,'Larger',124,4]]){const b=el('button','size','',{type:'button','aria-pressed':'false'}),c=el('canvas','','',{'aria-hidden':'true'}),on=()=>(ctx.look.big===true)===v,it=letter({size:px,seed,on,key:()=>String(on())});b.append(c,el('b','',name),mark());two.append(b);sizes.push([v,b,it,stage.add(c,it,{owner:b})]);b.addEventListener('click',()=>{pin={b,y:b.getBoundingClientRect().top};it.hop();set({big:v})})}

  // ---- how loud the sounds of Calm are
  const loud=card({cls:'sand w4 loud',title:'Loudness',thing:true}),ring=bowl({at:[.43,.94],much:.8,get night(){return ctx.isNight()}}),slide=el('input','','',{type:'range',min:5,max:100,step:5,'aria-label':'How loud the sounds are'}),hear=button('Hear it',()=>strike(),{kind:'soft'}),bar=el('div','bar');bar.append(slide,hear);loud.body.append(stand_(loud),bar);stage.add(loud.canvas,ring);let saving=0,mine=-1e4,soon=0;
  const level=()=>+slide.value/100,said=()=>{const v=+slide.value;slide.style.setProperty('--v',`${(v-5)/95*100}%`);slide.setAttribute('aria-valuetext',`${v} of 100`);loud.say(get().song?.call?'Quiet while you are in a call.':`For music, places and the bell: ${v<30?'very soft':v<60?'soft':v<85?'clear':'full'}.`)};
  const strike=()=>{ring.ring(level());if(!get().song?.call)bell(level());said()},keep=()=>{clearTimeout(saving);saving=0;const volume=+level().toFixed(2);set({sound:{volume}},t=>{t.look.sound={...t.look.sound,volume}})};
  slide.addEventListener('input',()=>{mine=performance.now();said();ring.tremble(level());clearTimeout(saving);saving=setTimeout(keep,250)});slide.addEventListener('change',()=>{keep();clearTimeout(soon);soon=setTimeout(strike,140)});

  // ---- money
  const cash=card({cls:'leaf w4 cash',title:'Money',thing:true}),jar=cloth({jar:coins({count:0}),hidden:()=>!!(get().money?.on&&get().money.hide)}),pay=v=>ctx.act('money.set',v,t=>Object.assign(t.money,v)).then(r=>r).catch(()=>{}),on=toggle('Keep track of money',v=>pay({on:v})),hide=toggle('Hide the amounts',v=>pay({hide:v})),UNITS=['\u20b9','$','\u20ac','\u00a3'],units=el('div','units','',{role:'group','aria-label':'The sign of your money'}),more=el('div','more');stage.add(cash.canvas,scaled(jar,[],22));
  const other=()=>ctx.sheet({title:'The sign of your money',say:'As it should stand before or behind every sum.',fields:[{key:'unit',label:'Sign or short word',max:8,value:UNITS.includes(get().money.unit)?'':get().money.unit,placeholder:'CHF'}],async onSave(v){if(!v.unit)throw{say:'Write a sign first.'};await ctx.act('money.set',{unit:v.unit})}});
  more.append(units,hide.root);cash.body.append(stand_(cash),on.root,more);

  // ---- what one keeps track of
  const track=card({cls:'paper w4 track',title:'What you keep track of'}),shelf=el('div','shelf'),all=button('Choose in Health',()=>ctx.go('health'),{kind:'soft'});track.body.append(shelf);track.root.append((f=>(f.append(all),f))(el('footer')));
  const stand=a=>{const b=el('button','stand','',{type:'button'}),t=el('span');b.append(a.private?sign('bead',54):sign(SIGN[a.id]||'bead',54),t);let now=a;b.addEventListener('click',()=>ctx.go('health',{id:now.id}));return{root:b,set(a){now=a;put(t,a.private?'Private':a.name)}}};

  // ---- where everything lies
  const here=card({cls:'wood w4 here',title:'Only on this computer',thing:true}),lies=el('p','lies'),asks=el('p','asks');here.body.append(stand_(here),lies,asks);stage.add(here.canvas,chest({at:.5,wide:.86}));

  // ---- keys
  const keys=card({cls:'paper w12 keys',title:'Keys'}),list=el('dl','keylist');keys.body.append(list);for(const [k,say] of KEYS){const d=el('div'),t=el('dt');k.forEach(a=>t.append(el('kbd','',a)));d.append(t,el('dd','',say));list.append(d)}

  root.append(top,light.root,land.root,wind.root,what.root,type.root,loud.root,cash.root,track.root,here.root,keys.root);
  const next=()=>{const y=get().year;const m=(y?.marks||[]).filter(a=>a.day>=y.today&&a.kind==='holiday').sort((a,b)=>a.day-b.day)[0];return m?`${m.name} is ${m.day===y.today?'today':m.day===y.today+1?'tomorrow':'on '+W.date(W.dayOf(y.year,m.day)).replace(/^\w+ /,'')}.`:''};
  function show(t,names,whole){
    const has=(...n)=>whole||n.some(a=>names.includes(a)),l=t.look;
    if(whole)scene.attach(view,{view:'wide'}).then(()=>scene.kites((get().life?.habits||[]).map(a=>a.done).concat(Array(8).fill(false)).slice(0,8),true));
    if(has('look','sky','year')){
      const theme=l.theme||'auto',sky=SKIES.some(a=>a[0]===l.sky)?l.sky:'',level=l.level==='mid'?'high':l.level||'auto',place=t.sky?.known&&t.sky.place;for(const [k] of THEMES)looks[k].b.setAttribute('aria-pressed',String(k===theme));put(looks.auto.small,sky?'It follows the light of the meadow':`Light by day, dark from about ${W.clock(t.sky?.dark||(t.sky?.down||1110)+35)}`);put(looks.light.small,'Light at every hour');put(looks.dark.small,'Dark at every hour');
      hours.set(sky);put(told,sky?`It stays ${{first:'first light',golden:'a golden evening',night:'night'}[sky]}, whatever the clock says.`:'Its light goes with the sun.');weather.set(l.weather!==false,l.weather===false?'Always fair weather':place?`As it is in ${place}`:'As soon as Drift knows your place');festive.set(l.festive!==false,l.festive===false?'Today greets you as always':`Today names holidays and birthdays. ${next()}`.trim());
      levels.set(level);const less=matchMedia('(prefers-reduced-motion:reduce)').matches;wind.say(l.motion===false?'Movement is switched off in Drift itself.':less?'This computer asks for less movement, so nothing moves.':LEVELS.find(a=>a[0]===level)[2]);
      for(const [v,b,,spot] of sizes){b.setAttribute('aria-pressed',String((l.big===true)===v));if(!ctx.motion)spot.poke()}
      if(!saving&&performance.now()-mine>600){const v=Math.round((l.sound?.volume??.8)*20)*5;if(+slide.value!==v||whole)slide.value=v}said();
      if(pin){const y=pin.b.getBoundingClientRect().top-pin.y,p=document.getElementById('pages');pin=null;if(Math.abs(y)>1&&p)p.scrollTop+=y}
    }
    if(has('song'))said();if(has('look','life'))lay();
    if(has('money')){const m=t.money||{};on.set(m.on,m.on?'What you spend, save and pay':'Off. Nothing about money is shown');hide.set(m.hide,m.hide?'Hidden until you press them':'Everybody at your screen can read them');more.hidden=!m.on;cash.say(m.on?m.hide?'The jar has a cloth over it.':`Sums are written with ${m.unit||UNITS[0]}`:'');jar.set(m.on?16:0);
      const u=m.unit||'',own=u&&!UNITS.includes(u);units.replaceChildren(chips([...UNITS.map(a=>[a,a]),...(own?[[u,u]]:[])],u,v=>pay({unit:v}),'The sign of your money').root);units.firstChild.append((b=>(b.addEventListener('click',other),b))(el('button','chip',own?'Change it':'Another',{type:'button'})))}
    if(has('life')){const l=(t.life?.list||[]).filter(a=>a.on);rows(shelf,l,a=>a.id,stand);track.say(l.length?`${W.things(l.length)}. Press one to see it.`:'Nothing yet. Choose what you want to write down.')}
    if(whole){const mac=document.documentElement.dataset.host==='mac';lies.replaceChildren('Everything you write lies in one folder: ',el('code','',mac?'Library/Application Support/Drift':'AppData\\Local\\Drift'),'. Copy it, and you have all of it twice.')}
    if(has('sky','look')||whole)put(asks,t.sky?.known&&t.sky.place?`For the forecast Drift asks for the weather of ${t.sky.place}. Nothing you write goes along.`:'There is no account, and nothing you write goes anywhere.');
  }
  return{show,hide(){for(const f of off)f();off=[];scene.detach(view);clearTimeout(soon);if(saving)keep()},resize(){lay()}};
}
/** A thing made for a large card, drawn on a small one: it gets the room it is used to. A room with true shows as much of it as fits, from the left. sink: how far its foot lies below the edge. */
const SCALE={water:[240,250],focus:[230,190],sleep:[420,260],feel:[250,190],jar:[210,220],plants:[430,250],breathe:[300,230],year:[1100,230,true]},SINK={year:40};
function scaled(it,room=[],sink=0){let k=1;const fit=(w,h)=>{k=!room[0]?1:room[2]?h/room[1]:Math.min(w/room[0],h/room[1]);return[room[2]?Math.max(w/k,room[0]):w/k,h/k+sink]};return{point:(...a)=>it.point?.(...a),hit:(...a)=>it.hit?.(...a),step(dt,t,w,h){const [W,H]=fit(w,h),n=Math.max(1,Math.round(dt*60));for(let j=0;j<n;j++)it.step?.(dt/n,t,W,H)},paint(g,w,h,t){const [W,H]=fit(w,h);g.save();g.scale(k,k);it.paint(g,W,H,t);g.restore()}}}
