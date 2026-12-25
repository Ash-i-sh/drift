import {PI,TAU,mix,clamp,smooth,seeded,rgb,blend,soft} from './draw.js';
/** A linen cloth that lies over what is private. on: whether it lies there. It is lifted by its middle and falls back by itself. */
export function cloth(on=true){
  let c=on?0:1,v=0,sway=0,vs=0;const A=120,Q=18,wave=a=>Math.sin(a*8.2+.6)+.45*Math.sin(a*15+2);
  // light over the folds, the same wherever the cloth is
  const lit=(a,u)=>{const d=(wave(a+.05)-wave(a-.05))*4.6*clamp((u-.25)/.6);return clamp(.30-.52*Math.sin(a+.35)-.22*u-d*.15+.34*(1-u)*(1-u),-1,1)},tone=l=>l>0?blend('#b7a0dc','#fdf9ff',l*.92):blend('#b7a0dc','#4c3576',-l*.86),tones=Array.from({length:A},(_,i)=>Array.from({length:Q/3+1},(_,j)=>tone(lit(((i+.5)/A-.5)*PI*.985,j*3/Q))));
  return{get off(){return clamp(c)},get still(){return Math.abs(v)<.004&&Math.abs(vs)<.004},push(d){vs+=d},
    step(dt,covered){const to=covered?0:1;v+=((to-c)*(covered?34:15)-v*(covered?8.6:6.4))*dt;c+=v*dt;if(c<-.02){c=-.02;v*=-.2}vs+=(-sway*52-vs*5)*dt+v*.5*dt;sway+=vs*dt},
    /** Over something round with this middle and half width. floor: where the hem would touch the ground. */
    paint(g,x,y,R,floor,night){
      const k=clamp(c),o=1-smooth((k-.62)/.36);if(o<=.004)return;const up=smooth(k*1.12),P=[],low=floor-y;
      for(let i=0;i<=A;i++){const a=(i/A-.5)*PI*.985,row=[];for(let j=0;j<=Q;j++){const u=j/Q,b=Math.min(1.2,u*2.35),h=clamp((u-.51)/.49),w=R*1.07*Math.sin(b)+R*.34*Math.pow(h,1.3),f=wave(a)*R*.055*Math.pow(clamp((u-.3)/.7),1.2),slim=1-.70*up*(1-.30*u),lag=smooth(clamp(up*1.7-u*.7));
          row.push([x+(Math.sin(a)*w+f*Math.cos(a))*slim+sway*R*.5*u*u,y-R*1.07*Math.cos(b)+h*(low+R*1.07*Math.cos(1.2)-R*.02)+Math.cos(a)*R*.13*h+f*.35*h-lag*R*3.1-(1-u)*up*R*.55,a,u])}P.push(row)}
      g.save();g.globalAlpha=o;soft(g,x,floor+R*.06,R*1.7,R*.20,'#2a1740',.40*(1-up));
      // narrow strips of cloth that run down with the folds, so that nothing has an edge
      for(let i=0;i<A;i++){const l=P[i],r=P[i+1],y0=l[0][1],y1=l[Q][1],q=g.createLinearGradient(0,y0,0,Math.max(y0+1,y1));tones[i].forEach((c,j)=>q.addColorStop(clamp((l[j*3][1]-y0)/(y1-y0||1)),c));
        const z=i<A-1?.9:0;g.fillStyle=q;g.beginPath();for(let j=0;j<=Q;j++)g[j?'lineTo':'moveTo'](l[j][0],l[j][1]);for(let j=Q;j>=0;j--)g.lineTo(r[j][0]+z,r[j][1]);g.closePath();g.fill()}
      // small stars sewn into it, and the hem
      g.fillStyle='rgba(255,250,232,.80)';for(let j=3;j<Q-1;j+=3)for(let i=10+(j/3%2)*10;i<A-6;i+=20){const [px,py,a]=P[i][j],w=Math.max(.18,Math.cos(a)),s=R*.040;g.beginPath();for(let n=0;n<8;n++){const e=n*PI/4,k=n%2?s*.36:s;g[n?'lineTo':'moveTo'](px+Math.sin(e)*k*w,py-Math.cos(e)*k)}g.fill()}
      for(const [j,w,c] of [[Q,2.6,'#fff7e6'],[Q-2,1,'#fff7e6b0']]){g.strokeStyle=c;g.lineWidth=w;g.lineJoin='round';g.lineCap='round';g.beginPath();P.forEach((r,i)=>g[i?'lineTo':'moveTo'](r[j][0],r[j][1]));g.stroke()}
      if(night){g.fillStyle='rgba(20,12,40,.18)';g.beginPath();P.forEach((r,i)=>g[i?'lineTo':'moveTo'](r[Q][0],r[Q][1]));for(let j=Q;j>=0;j--)g.lineTo(P[A][j][0],P[A][j][1]);for(let j=0;j<=Q;j++)g.lineTo(P[0][j][0],P[0][j][1]);g.fill()}
      g.restore()}};
}
/** Any other thing under the same cloth, while S.covered. Nothing of it is drawn before the cloth is taken away. */
export function veiled(it,S){
  const c=cloth(!!S.covered);let idle=0,was=null;
  return{it,point(x,y,on){if(on){c.push(.02);idle=0}if(!S.covered)it.point?.(x,y,on)},hit:(x,y)=>S.covered?null:it.hit?.(x,y),
    step(dt,t,w,h){if(was!==S.covered){was=S.covered;idle=0}c.step(dt,S.covered);if(!S.covered||c.off>.02)it.step?.(dt,t,w,h);idle=c.still?idle+dt:0},quiet:()=>idle>.3&&(S.covered||!!it.quiet?.()),
    paint(g,w,h,t){const B=S.box?.(w,h)||{x:0,y:0,w,h},R=Math.min(B.w*.34,B.h*.26);if(c.off>.02){g.save();g.globalAlpha=smooth(c.off*1.6);it.paint(g,w,h,t);g.restore()}c.paint(g,B.x+B.w/2,B.y+B.h-R*1.5,R,B.y+B.h-R*.28,S.night)}};
}
/** One's own moon: a lamp of milky glass whose light grows and wanes with the days of the cycle. S.day: 1.. or null, S.length: how long one is, S.marks: the days of this one that were marked, S.covered, S.box, S.night. */
export function moon(S){
  const c=cloth(!!S.covered),q0=seeded(23);let B=null,R=0,N=0,ball=null,face=null,phase=-1,want=0,idle=0,seen='',glow=0,first=true;
  // ---- the ground of the moon: seas and craters, worked out once for each size
  function form(){
    N=Math.round(R*3.2);const D=[],rnd=seeded(6);for(let n=0;n<46;n++){const z=1-2*rnd(),a=rnd()*TAU,s=Math.sqrt(1-z*z);D.push([s*Math.cos(a),s*Math.sin(a),Math.abs(z),n<4?.15+.07*rnd():.03+.09*rnd()*rnd()])}const seas=[[-.34,-.30,.88,.44],[.20,-.42,.88,.32],[.42,-.05,.90,.30],[-.52,.12,.84,.34],[-.10,.52,.84,.22]];
    ball=new Float32Array(N*N*4);for(let j=0;j<N;j++)for(let i=0;i<N;i++){const k=(j*N+i)*4,x=(i+.5)/N*2-1,y=(j+.5)/N*2-1,rr=x*x+y*y;if(rr>1){ball[k+3]=0;continue}const z=Math.sqrt(1-rr);let tone=1,bx=0,by=0;
      for(const [sx,sy,sz,s] of seas){const d=Math.acos(clamp(x*sx+y*sy+z*sz,-1,1))/s+.14*Math.sin(x*9+sy*20)*Math.cos(y*8+sx*13);tone-=.20*smooth(1.25-d)}
      for(const [px,py,pz,s] of D){const dt=x*px+y*py+z*pz;if(dt<.94)continue;const d=Math.acos(clamp(dt,-1,1))/s;if(d<1.35){const rim=Math.exp(-Math.pow((d-1)/.17,2)),dip=d<1?-(1-d*d):0;tone+=.05*rim+.09*dip;const f=(rim*(d<1?1:-1)*.55-dip*.25)*.30;bx+=(x-px)*f/s;by+=(y-py)*f/s}}
      tone+=.030*Math.sin(x*21+2*Math.sin(y*13))*Math.sin(y*19+2*Math.sin(x*11))+.022*Math.sin(x*47+y*31)*Math.sin(y*43-x*27);const l=Math.hypot(x+bx,y+by,z);ball[k]=(x+bx)/l;ball[k+1]=(y+by)/l;ball[k+2]=z/l;ball[k+3]=tone}
    face=document.createElement('canvas');face.width=face.height=N}
  function light(p){
    phase=p;const g=face.getContext('2d'),im=g.createImageData(N,N),o=im.data,a=p*TAU,lx=Math.sin(a),lz=-Math.cos(a),n=S.night;
    for(let k=0;k<N*N*4;k+=4){const tone=ball[k+3];if(!tone)continue;const i=(k/4)%N,j=(k/4/N)|0,x=(i+.5)/N*2-1,y=(j+.5)/N*2-1,rr=x*x+y*y,z=Math.sqrt(Math.max(0,1-rr)),d=ball[k]*lx+ball[k+2]*lz+.02,l=S.day==null?.0:smooth((d+.10)/.42),lim=.72+.28*z,am=clamp(.40-.34*(x*.62+y*.66)+.10*z);
      const dr=mix(n?64:128,n?120:214,am)*(.86+.14*tone),dg=mix(n?52:108,n?104:196,am)*(.86+.14*tone),db=mix(n?96:158,n?152:226,am)*(.88+.12*tone),hr=255*lim*(.68+.32*tone)+6,hg=(244*lim)*(.62+.38*tone),hb=(206*lim)*(.50+.50*tone);
      o[k]=mix(dr,hr,l);o[k+1]=mix(dg,hg,l);o[k+2]=mix(db,hb,l);o[k+3]=255*clamp((1-Math.sqrt(rr))*N*.5)}
    g.putImageData(im,0,0)}
  const small=(g,x,y,s,p,lit,dark)=>{const a=p*TAU,k=Math.cos(a),right=Math.sin(a)>=0;g.fillStyle=dark;g.beginPath();g.arc(x,y,s,0,TAU);g.fill();g.fillStyle=lit;g.beginPath();g.arc(x,y,s,-PI/2,PI/2,!right);g.ellipse(x,y,Math.abs(k)*s,s,0,PI/2,-PI/2,right?k>0:k<0);g.fill()};
  return{point(x,y,on){if(on){c.push(.015);if(S.covered)idle=0}},
    step(dt,t,w,h){
      B=S.box?.(w,h)||{x:0,y:0,w,h};const size=Math.max(24,Math.min(B.w*.300,B.h*.245));if(Math.abs(size-R)>.5){R=size;form();phase=-1}
      const L=Math.max(20,S.length||28),to=S.day==null?.5:((S.day-1)%L)/L,k=[to,S.day,S.night,S.covered,S.marks?.join()].join();if(k!==seen){seen=k;idle=0;if(first||S.covered)want=to;first=false}
      if(!S.covered||c.off>.02){want+=(to-want)*(1-Math.exp(-dt*3.4));const p=Math.abs(to-want)<.002?to:want;if(Math.abs(p-phase)>.0015||phase<0)light(p)}
      glow+=((S.day==null?0:(1-Math.cos(want*TAU))/2)-glow)*(1-Math.exp(-dt*4));c.step(dt,S.covered);idle=c.still&&Math.abs(to-want)<.002?idle+dt:0},
    quiet:()=>idle>1.2,
    paint(g,w,h,t){
      const cx=B.x+B.w/2,cy=B.y+B.h*.47,foot=cy+R*1.36,o=smooth(c.off*1.5),L=Math.round(clamp(S.length||28,20,40));
      if(o>.01){g.save();g.globalAlpha=o;soft(g,cx,cy,R*(1.9+.5*glow),R*(1.9+.5*glow),'#fff3cc',(S.night?.30:.62)*(.25+.75*glow));
        // the days of this cycle, one small moon for each
        const far=R*1.56,here=S.day==null?-9:(S.day-1)%L,all=L+(here<0?0:1.3),one=Math.min(R*.092,far*4.28/all*.40);for(let n=0;n<L;n++){const now=n===here,a=-PI/2-2.14+4.28*(n+.5+(here<0||n<here?0:now?.65:1.3))/all,x=cx+Math.cos(a)*far,y=cy+Math.sin(a)*far,mark=S.marks?.includes(n+1),s=now?one*1.7:one;if(now){g.strokeStyle=S.night?'#ffffff':'#4a2f78';g.lineWidth=1.8;g.beginPath();g.arc(x,y,s+3.2,0,TAU);g.stroke()}small(g,x,y,s,n/L,mark?'#f0587f':S.night?'#fff3cf':'#ffffff',mark?'#c93f6c':S.night?'#5a4682':'#9a83c4')}
        // the wooden foot it stands on
        soft(g,cx+R*.12,foot+R*.05,R*1.15,R*.17,'#2a1740',.44);const wood=(x0,x1)=>{const q=g.createLinearGradient(x0,0,x1,0);q.addColorStop(0,'#6a3f1f');q.addColorStop(.3,'#dba065');q.addColorStop(.55,'#b67640');q.addColorStop(1,'#5b3417');return q};
        g.lineCap='round';for(const s of [-1,1]){g.strokeStyle=wood(cx-R*.9,cx+R*.9);g.lineWidth=R*.13;g.beginPath();g.moveTo(cx+s*R*.70,foot);g.quadraticCurveTo(cx+s*R*.30,cy+R*1.02,cx+s*R*.80,cy+R*.70);g.stroke()}
        g.drawImage(face,cx-R,cy-R,2*R,2*R);g.strokeStyle='rgba(255,255,255,.55)';g.lineWidth=1.2;g.beginPath();g.arc(cx,cy,R-.6,PI*.95,PI*1.62);g.stroke();
        g.fillStyle=wood(cx-R*.75,cx+R*.75);g.beginPath();g.ellipse(cx,cy+R*1.02,R*.50,R*.10,0,0,PI);g.quadraticCurveTo(cx-R*.40,cy+R*.90,cx-R*.52,cy+R*.86);g.quadraticCurveTo(cx,cy+R*1.10,cx+R*.52,cy+R*.86);g.closePath();g.fill();g.strokeStyle='#ffe0b466';g.lineWidth=1.3;g.beginPath();g.moveTo(cx-R*.50,cy+R*.88);g.quadraticCurveTo(cx,cy+R*1.115,cx+R*.50,cy+R*.88);g.stroke();
        g.strokeStyle=wood(cx-R*.4,cx+R*.4);g.lineWidth=R*.14;g.beginPath();g.moveTo(cx,cy+R*1.08);g.lineTo(cx,foot+R*.03);g.stroke();g.restore()}
      c.paint(g,cx,cy,R,foot,S.night)}};
}
