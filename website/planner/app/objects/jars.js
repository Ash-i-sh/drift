// Money kept for something: glass jars on a board of oak. The coins in them are bodies with a length, a thickness and a weight: they fall, knock, slide and lie on each other.
// Glass, metal, cloth, cork and wood are lit point by point once and kept; a frame only moves them.
import {PI,TAU,mix,clamp,smooth,seeded,table,hex,soft} from './draw.js';
import {pixels,noise,cloudy,still,hashOf,sheet} from './sill.js';
const unit=l=>{const n=Math.hypot(...l);return l.map(v=>v/n)},LIGHT=unit([-.46,-.62,.64]);

// ---- metal: gold, old gold, silver, copper. The same coins lie in the jars, stand in the stacks and leave the purse
const METALS=[['#4d2a06','#a9691a','#e6ad3c','#ffe394','#fffbea'],['#472506','#96571a','#d0912d','#f7d078','#fff6dc'],['#3d3c3e','#817e7c','#bfbab2','#ece8df','#ffffff'],['#46190a','#974925','#cc7c50','#f5bb95','#fff0e4']].map(l=>l.map(hex));
const lit=(stops,k)=>{k=clamp(k)*(stops.length-1);const n=Math.min(stops.length-2,k|0),f=k-n,a=stops[n],b=stops[n+1];return[a[0]+(b[0]-a[0])*f,a[1]+(b[1]-a[1])*f,a[2]+(b[2]-a[2])*f]};
/** How high the metal stands at a place of the face: the rim, a ring of beads, two waves. */
const raised=(u,v,fine)=>{const p=Math.hypot(u,v);let h=smooth((p-.79)/.06)*smooth((1.01-p)/.06);for(const o of [-.19,.19]){const d=Math.abs(v-o+.13*Math.sin(u*6.6));if(d<.11&&Math.abs(u)<.52)h=Math.max(h,.9*smooth((.11-d)/.07)*clamp((.52-Math.abs(u))/.08))}
  if(fine&&p>.62&&p<.78){const a=Math.atan2(v,u)*30/TAU,k=(a-Math.round(a))*TAU/30*.70;h=Math.max(h,.6*smooth((.045-Math.hypot(k,p-.70))/.03))}return h};
/** One coin: q is how much of its face one sees (1 from the front, 0 from the edge), a how it is turned, thick its edge. Without face only the edge, for coins inside a stack. */
export function strike({R,z=1,tone=0,q=1,a=0,dim=1,thick=.19}){
  const s=Math.sqrt(1-q*q),t=R*thick*s+.5,ry=R*q,W=2*R+3,H=2*ry+t+3,cx=W/2,cy=ry+1.5,ca=Math.cos(a),sa=Math.sin(a),L=[LIGHT[0]*ca+LIGHT[1]*sa,LIGHT[1]*ca-LIGHT[0]*sa,LIGHT[2]],stops=METALS[tone],fine=R*z>30,E=.035;
  const shine=(x,y,k)=>{const l=Math.hypot(x,y,k)||1;x/=l;y/=l;k/=l;const d=x*L[0]+y*L[1]+k*L[2],g=2*k*x*L[0]+2*k*y*L[1]+(2*k*k-1)*L[2];return .17+.33*Math.max(0,d)+.33*smooth(g*.5+.5)+.42*Math.pow(Math.max(0,g),16)};
  const c=pixels(W,H,z,(x,y)=>{
    const u=(x-cx)/R;if(Math.abs(u)>1.04)return null;const c=Math.sqrt(Math.max(0,1-u*u)),low=cy+ry*c,o=clamp((y-cy+ry*c)*z+.5)*clamp((low+t-y)*z+.5)*clamp((1-Math.abs(u))*R*z*2+.3);if(o<=0)return null;const face=clamp((low-y)*z+.5);let k=0;
    if(face>0){const v=clamp((y-cy)/(ry||1),-1,1),hu=(raised(u+E,v,fine)-raised(u-E,v,fine))/(2*E)*.115,hv=(raised(u,v+E,fine)-raised(u,v-E,fine))/(2*E)*.115;k+=face*(shine(-hu,-s-hv*q+.10*v*q,q-hv*s+.02)*1+.05*(noise(u*9+tone*7,v*9+3)-.5)-.05*smooth((Math.hypot(u,v)-.70)/.09)*smooth((.80-Math.hypot(u,v))/.05))}
    if(face<1){const e=Math.asin(clamp(u,-1,1)),w=.42*Math.sin(e*Math.max(16,R*1.05));k+=(1-face)*(shine(u+w,q*c,s*c+.1)*.86-.10*clamp((y-low)/t))}
    const m=lit(stops,k);return[m[0]*dim,m[1]*dim,m[2]*dim,o]});
  return{c:still(c),w:c.width/z,h:c.height/z,up:cy};
}
/** Keeps the coins that were struck once: coin(R, tone, q, a). Nearby views share one picture. */
export function mint(z=1,dim=1){const kept=new Map,Q=[.24,.34,.45,.56,.68,.80,.92];return(R,tone,q,a=0,dark=1)=>{let n=0;for(let k=1;k<Q.length;k++)if(Math.abs(Q[k]-q)<Math.abs(Q[n]-q))n=k;const turn=((Math.round(a/(PI/6))%6)+6)%6,key=((Math.round(R*2)*8+n)*8+turn)*8+tone+(dark<1?.5:0);let c=kept.get(key);if(!c){const b=turn>3?turn-6:turn;kept.set(key,c=strike({R,z,tone,q:Q[n],a:b*PI/6,dim:dim*dark}))}return c}}

// ---- wood
/** A board seen a little from above: its upper side, then its front edge. */
export function plank(w,top,front,z,{seed=1,dark='#a4703f',light='#e2b985',night=false}={}){
  const a=hex(dark),b=hex(light),q=night?.62:1;
  return still(pixels(w,top+front,z,(x,y)=>{const up=y<top,d=up?Math.pow(y/top,1.3)*3:3+(y-top)/front*1.1,warp=noise(x/310+seed,d*.7)*2.2,k=.60*cloudy(x/260+seed*3,d*3.4+warp,4)+.22*noise(x/64+seed,y*.80+warp*3)+.18*noise(x/15,y*1.7+seed),pore=smooth((noise(x/34+9,y*1.5+seed)-.76)/.16)*.10,f=up?mix(.88,1.10,y/top)-.22*Math.pow(1-clamp(y/5),2):y-top<1.6?1.30:mix(.86,.62,(y-top)/front),l=(f-pore)*q,j=clamp((k-.22)*1.5);return[mix(a[0],b[0],j)*l*(night?.92:1),mix(a[1],b[1],j)*l,mix(a[2],b[2],j)*l*(night?1.1:1)]}));
}

// ---- glass
const SHAPES=[[[0,.86],[.025,.95],[.07,1],[.70,1],[.79,.965],[.86,.80],[.905,.70],[.94,.70],[1,.70]],[[0,.66],[.03,.75],[.14,.90],[.34,1],[.52,.99],[.70,.88],[.82,.73],[.90,.645],[1,.64]],[[0,.90],[.025,.97],[.06,1],[.77,1],[.835,.95],[.885,.83],[.915,.79],[1,.79]]].map(table);
const PRINT=['#9c2f3f','#1f6f68','#b27a12'];
/** What stands before the coins: the wall of the glass, its foot and its rim, and a paper label that goes round with it. */
function glass({R,tall,shape,seed,night,label=true}){return z=>{
  const half=v=>SHAPES[shape](v)*R,ry=.075,W=2*R+10,H=tall+R*ry*2+12,cx=W/2,base=H-R*ry-5,paper=hex(night?'#d8cbae':'#fdf6e4'),ink=hex(PRINT[seed%3]);
  const c=pixels(W,H,z,(x,y)=>{
    let v=(base-y)/tall,r=half(clamp(v)),u=0,n=0;for(let k=0;k<4;k++){u=clamp((x-cx)/r,-1,1);n=Math.sqrt(1-u*u);v=(base+ry*r*n-y)/tall;r=half(clamp(v))}
    const o=clamp((r-Math.abs(x-cx))*z+.5)*clamp(v*tall*z+.5)*clamp((1-v)*tall*z+.5);if(o<=0)return null;v=clamp(v);const p=v*tall,d=(half(Math.min(1,v+.02))-half(Math.max(0,v-.02)))/(.04*tall);
    // The label: paper around the belly, its corners a little rubbed
    if(label){const th=Math.asin(u)*r,hw=R*.70,y0=tall*LABEL,y1=y0+HIGH(tall),ex=hw-Math.abs(th),ey=Math.min(p-y0,y1-p),q=5,e=(ex<q&&ey<q?q-Math.hypot(q-ex,q-ey):Math.min(ex,ey))+.5*(noise(x*.6+seed,y*.6)-.5);if(e>-4){const line=Math.max(clamp(1-Math.abs(e-6)*1.5),.55*clamp(1-Math.abs(e-9)*2)),f=(.80+.22*n-.09*u)*(1+.035*(noise(x*1.1,y*.5+seed)-.5)+.03*(noise(x*.4,y*2)-.5)),pa=clamp(e*z+.5);if(pa>=1)return[mix(paper[0],ink[0],line*.75)*f,mix(paper[1],ink[1],line*.75)*f,mix(paper[2],ink[2],line*.75)*f,o];if(pa<=0){if(e>-4&&th>-hw)return shade(.20*(1+e/4))}else return[paper[0]*f*.95,paper[1]*f*.95,paper[2]*f*.95,o*pa]}}
    function shade(more){
      // Two lights, one over the other: dark where the wall is seen edge on, bright where the window is mirrored
      const au=Math.abs(u),wall=r-Math.abs(x-cx),fine=smooth((2.0-wall)/1.2),crisp=smooth(1.35-Math.abs(wall-3.4)/1.7),edge=Math.pow(au,7),line=smooth((au-.90)/.05)*smooth((.985-au)/.03),dark=clamp(.46*fine+.24*line*(1-crisp)+.10*edge+(more||0)+(p<9?.20*smooth((9-p)/4)*smooth(p/3):0)+(v>.885&&v<.915?.16:0));
      const pane=smooth((u+.80)/.05)*smooth((-.52-u)/.06)*smooth((v-.13)/.05)*smooth((.79-v)/.07)*(Math.abs(v-.52)<.012?.3:1),slim=smooth((u+.44)/.02)*smooth((-.39-u)/.02)*smooth((v-.20)/.06)*smooth((.74-v)/.10),far=smooth((u-.70)/.05)*smooth((.86-u)/.05)*smooth((v-.16)/.12)*smooth((.74-v)/.12);
      const lean=Math.max(0,d)*smooth((-.1-u)/.3)*smooth((u+.85)/.2),rim=v>.915?.30+.45*smooth((v-.975)/.02)+.35*smooth((-.35-u)/.2)*smooth((u+.75)/.2):0,foot=p<12?.36*smooth((12-p)/5)*smooth((p-3)/5)+.30*smooth((2.6-p)/2):0;
      const light=clamp((.05+.70*crisp*(1-.45*smooth(u))+.20*Math.pow(au,16)+.20*Math.pow(au,5))*(1-.8*fine)+.52*pane*(.55+.45*v)+.34*slim+.26*far+.9*lean+rim+foot),k=night?.62:1,a=light*k,al=1-(1-a)*(1-dark*.8);if(al<=.004)return null;const s=dark*.8*(1-a);return[((night?214:255)*a+24*s)/al,((night?232:255)*a+52*s)/al,(255*a+44*s)/al,al*o];
    }
    return shade(0)});
  return{c:still(c),w:W,h:H,cx,base};
}}
/** What stands behind the coins: the far wall and the far side of the rim. */
function back({R,tall,shape,night}){return z=>{
  const half=v=>SHAPES[shape](v)*R,ry=.075,W=2*R+10,H=tall+R*ry*2+12,cx=W/2,base=H-R*ry-5,c=sheet(W*z,H*z),g=c.getContext('2d');g.scale(z,z);g.beginPath();for(let n=0;n<=40;n++){const v=n/40;g[n?'lineTo':'moveTo'](cx-half(v)+1,base-v*tall)}for(let n=40;n>=0;n--){const v=n/40;g.lineTo(cx+half(v)-1,base-v*tall)}g.ellipse(cx,base,half(0),half(0)*ry,0,0,PI);g.closePath();
  const q=g.createLinearGradient(0,base-tall,0,base),w=night?'190,215,235':'255,255,255';q.addColorStop(0,`rgba(${w},${night?.05:.22})`);q.addColorStop(.6,`rgba(${w},${night?.08:.34})`);q.addColorStop(1,`rgba(${w},${night?.05:.20})`);g.fillStyle=q;g.fill();
  g.strokeStyle=`rgba(${w},${night?.45:.9})`;g.lineWidth=2;const N=half(1);g.beginPath();g.ellipse(cx,base-tall,N-1,N*ry*1.9,0,PI,TAU);g.stroke();return{c:still(c),w:W,h:H,cx,base};
}}
// ---- what closes a jar
/** A cork, pressed from bark. */
const corkArt=(N,k=1)=>z=>{const w=2*N+6,h=N*.86,cx=w/2,ry=N*.13;return{c:still(pixels(w,h,z,(x,y)=>{
  const top=y<ry*2.1,b=h-ry-2,hw=u=>N*mix(.99,.88,clamp((u-ry)/(b-ry))),U=(x-cx)/hw(y),n=Math.sqrt(Math.max(0,1-U*U)),inTop=Math.pow((x-cx)/(N*.99),2)+Math.pow((y-ry-1)/ry,2)<=1,o=inTop?1:clamp((1-Math.abs(U))*N*z+.3)*clamp((b+ry*n-y)*z+.5)*(y>ry?1:0);if(o<=0)return null;
  const s=cloudy(x/7,y/7,3),hole=smooth((noise(x*.42+5,y*.42+2)-.73)/.09)*.34;let l=(inTop?1.08+.10*((cx-x)/N):.62+.34*n-.20*U)*(1+.34*(s-.5)-hole);l*=k;return[206*l,158*l,106*l,o]})),w,h,cx,sit:h*.44}};
/** A cloth over the rim, held by a string, for a jar that is full. */
const clothArt=(N,seed)=>z=>{const w=2.8*N,up=N*.34,h=up+N*.86,cx=w/2,col=[hex(PRINT[seed%3]),hex('#fff8ea')],ry=.15;const c=pixels(w,h,z,(x,y)=>{
  const X=x-cx,Y=y-up;let l,gx,gy,o;const wide=N*1.07;
  if(Y<ry*wide*Math.sqrt(Math.max(0,1-Math.pow(X/wide,2)))){const k=Math.pow(X/wide,2)+Math.pow(Y/(Y<0?up*.96:ry*wide),2);o=clamp((1-k)*N*.35*z);if(o<=0)return null;gx=X*1.06;gy=Y*(Y<0?1.7:3);l=1.07-.13*X/wide+.16*(-Y/up)-.10*Math.pow(Math.abs(X/wide),6);l-=.05*Math.sin(X*.23+Math.sin(Y*.3))*k}
  else{const k0=clamp(Y/(N*.66)),hw=N*(1.05+.26*k0),u=X/hw;if(Math.abs(u)>=1.02)return null;const n=Math.sqrt(Math.max(0,1-u*u)),th=Math.asin(clamp(u,-1,1)),f=Math.sin(th*8.5+seed),fall=Y-ry*N*n,k=fall/(N*.52),hem=N*(.50+.05*f+.03*Math.sin(th*17));o=clamp((hem-fall)*z+.5)*clamp((1-Math.abs(u))*hw*z+.4);if(o<=0)return null;gx=th*N*1.12;gy=fall+N*.5;l=(.74+.30*n-.12*u)*(1+.20*f*smooth(k*1.6))*(1-.30*smooth((.10-Math.abs(k-.10))/.09))}
  const q=N*.20,A=((gx/q)%2+2)%2<1,B=((gy/q)%2+2)%2<1,t=A&&B?1:A||B?.5:0,weave=1+.05*Math.sin(x*2.6)+.05*Math.sin(y*2.6);return[0,1,2].map(j=>mix(col[1][j],col[0][j],t)*l*weave).concat(o)}),g=c.getContext('2d');g.scale(z,z);
  // The string and its bow
  const s=(w0,cc,fn)=>{g.strokeStyle=cc;g.lineWidth=w0;g.lineCap='round';g.beginPath();fn();g.stroke()},y0=up+N*.075,arc=o=>()=>g.ellipse(cx,y0+o,N*1.055,N*ry,0,.02,PI-.02);for(const o of [0,2.6]){s(3,'#6a4420',arc(o+.7));s(2.1,'#dcc394',arc(o));}
  const b=y0+N*ry+1.4;for(const [w0,cc,d] of [[3.2,'#6a4420',.9],[2.2,'#e3cda0',0]])s(w0,cc,()=>{for(const k of [-1,1]){g.moveTo(cx,b+d);g.bezierCurveTo(cx+k*N*.16,b-N*.20+d,cx+k*N*.44,b-N*.10+d,cx+k*N*.34,b+N*.05+d);g.bezierCurveTo(cx+k*N*.26,b+N*.12+d,cx+k*N*.12,b+N*.04+d,cx,b+d);g.moveTo(cx,b+d);g.quadraticCurveTo(cx+k*N*.10,b+N*.14+d,cx+k*N*.20,b+N*.30+d)}});const q=g.createRadialGradient(cx-1,b-1,.5,cx,b,4);q.addColorStop(0,'#fff0cc');q.addColorStop(1,'#a97f48');g.fillStyle=q;g.beginPath();g.arc(cx,b,3.4,0,TAU);g.fill();return{c:still(c),w,h,cx,sit:up}};

// ---- where everything stands
export const BOARD=[30,20];
/** The jars side by side on their board: {board, foot, all:[{x, wide, base, R, tall}]}. big: 0..1, how large a jar is among the others. */
export function seats(w,h,n,{foot=156,head=96,big=[]}={}){
  const side=w<520?8:18,wide=(w-2*side)/n,board=h-foot-BOARD[0]-BOARD[1],base=board+BOARD[0]*.56,most=base-head-Math.min(46,(base-head)*.16);
  return{side,board,foot,all:Array.from({length:n},(_,k)=>{const tall=Math.min(most,wide*1.16)*mix(.84,1,big[k]??.5),R=Math.min(tall*.38,wide*.42);return{x:side+wide*(k+.5),wide,base,R,tall}})};
}
/** How many stand beside each other in a card of this width. */
export const fits=w=>clamp(Math.floor((w-(w<520?16:36))/(w<520?160:206)),1,6);
/** The place of the words on a label, in pixels of the card. */
const LABEL=.46,HIGH=tall=>Math.min(66,tall*.27);   // above half, so that the coins show how full it is
export const tagOf=s=>{const H=HIGH(s.tall),r=s.R*.70;return{x:s.x-Math.sin(r/s.R)*s.R+9,y:s.base-s.tall*LABEL-H+s.R*.05+7,w:2*Math.sin(r/s.R)*s.R-18,h:H-14}};

/** S: {list() -> [{id, part: 0..1, big: 0..1}] the jars on this board, free: true for an empty one at the end, foot, night}. count(id): how many coins lie in it. */
export function jars(S){
  const r=seeded(23),art=new Map,motes=Array.from({length:22},()=>({x:r(),y:r(),s:.6+r()*1.3,w:r()*TAU,v:.3+r()*.7}));let all=[],w=0,h=0,key='',place=null,G=1700,last=null,coin=null,dark=null,z=1,glint=null,rest=1;
  const pic=(k,make)=>{k+='|'+z;let a=art.get(k);if(!a)art.set(k,a=make(z));return a},full=a=>a.part>=1;
  // ---- one coin more
  const disc=(j,x,y,back)=>{const q=r()<.20?.62+.3*r():.26+.32*r(),R=j.R*(.185+.03*r()),rr=Math.max(R*.16,q*R*.84+R*.05),c={x,y,a:(r()-.5)*1.1,vx:0,vy:0,va:0,px:x,py:y,pa:0,R,q,see:q,r:rr,l:Math.max(0,R-rr),z:back?0:1,tone:r()<.52?0:r()<.62?1:r()<.6?2:3,air:0,up:0,spin:0,m:1,i:1/(R*R*.42)};return c};
  function wall(j,c){   // The inside of the glass: wide in the belly, round at the foot, narrow at the neck
    const top=j.base-j.tall,floor=j.base-j.R*(c.z?.035:.085)-2,k=Math.cos(c.a)*c.l,s=Math.sin(c.a)*c.l;
    for(let e=-1;e<2;e+=2){const rx=e*k,ry=e*s,x=c.x+rx,y=c.y+ry;if(y+c.r>floor)push(c,rx,ry+c.r,null,0,0,0,-1,y+c.r-floor);if(y<top)continue;const v=(j.base-y)/j.tall,hw=SHAPES[j.shape](v)*j.R*(c.z?.955:.90)-1.5,d=Math.abs(x-j.x)+c.r-hw;if(d>0){const g=x>j.x?-1:1,b=clamp((SHAPES[j.shape](Math.min(1,v+.02))-SHAPES[j.shape](Math.max(0,v-.02)))*j.R/(.04*j.tall),-1.2,1.2),n=Math.hypot(1,b);push(c,rx-g*c.r,ry,null,0,0,g/n,(b>0?-b:-b)/n,d/n)}}
  }
  /** Two bodies, or a body and the glass, are moved apart where they touch, and rub on each other there. n points from B to A. */
  function push(A,ax,ay,B,bx,by,nx,ny,d){
    const ca=ax*ny-ay*nx,cb=B?bx*ny-by*nx:0,wa=A.m+A.i*ca*ca,wb=B?B.m+B.i*cb*cb:0,k=d/(wa+wb);A.x+=nx*k*A.m;A.y+=ny*k*A.m;A.a+=ca*k*A.i;if(B){B.x-=nx*k*B.m;B.y-=ny*k*B.m;B.a-=cb*k*B.i}
    const tx=-ny,ty=nx,mx=A.x-A.px-(A.a-A.pa)*ay-(B?B.x-B.px-(B.a-B.pa)*by:0),my=A.y-A.py+(A.a-A.pa)*ax-(B?B.y-B.py+(B.a-B.pa)*bx:0),ta=ax*ty-ay*tx,tb=B?bx*ty-by*tx:0,wt=A.m+A.i*ta*ta+(B?B.m+B.i*tb*tb:0),f=clamp((mx*tx+my*ty)/wt,-k*.42,k*.42);A.x-=tx*f*A.m;A.y-=ty*f*A.m;A.a-=ta*f*A.i;if(B){B.x+=tx*f*B.m;B.y+=ty*f*B.m;B.a+=tb*f*B.i}
    if(!A.hit)A.hit=1;if(B)B.hit=1;
  }
  function touch(A,B){
    const R=A.r+B.r,test=(P,ex,ey,Q,flip)=>{const qx=Math.cos(Q.a)*Q.l,qy=Math.sin(Q.a)*Q.l,px=P.x+ex,py=P.y+ey,dx=px-Q.x,dy=py-Q.y,L=Q.l*Q.l,t=L?clamp((dx*qx+dy*qy)/L,-1,1):0,cx=dx-qx*t,cy=dy-qy*t,d2=cx*cx+cy*cy;if(d2>=R*R)return;const d=Math.sqrt(d2)||.01,nx=d2<.0001?0:cx/d,ny=d2<.0001?-1:cy/d;push(P,ex-nx*P.r,ey-ny*P.r,Q,qx*t+nx*Q.r,qy*t+ny*Q.r,nx,ny,R-d)};
    let k=Math.cos(A.a)*A.l,s=Math.sin(A.a)*A.l;test(A,k,s,B);test(A,-k,-s,B);k=Math.cos(B.a)*B.l;s=Math.sin(B.a)*B.l;test(B,k,s,A);test(B,-k,-s,A);
  }
  function sim(j,dt,calm=0){
    const l=j.body,n=l.length;for(const c of l){c.px=c.x;c.py=c.y;c.pa=c.a;c.hit=0;c.was=c.vy;if(c.up)continue;c.vy+=G*dt;c.x+=c.vx*dt;c.y+=c.vy*dt;c.a+=c.va*dt}
    const near=[];for(let i=0;i<n;i++){const A=l[i];if(A.up)continue;for(let k=i+1;k<n;k++){const B=l[k];if(B.up||B.z!==A.z)continue;const dx=A.x-B.x,dy=A.y-B.y,q=(A.R+B.R)*1.15;if(dx*dx+dy*dy<q*q)near.push(A,B)}}   // Who can touch whom in this step
    for(let it=0;it<4;it++){for(let i=0;i<near.length;i+=2){const A=near[i],B=near[i+1],dx=A.x-B.x,dy=A.y-B.y,q=A.R+B.R;if(dx*dx+dy*dy<q*q)touch(A,B)}for(const c of l)if(!c.up)wall(j,c)}
    let e=0;const damp=1-(1.2+calm)*dt;for(const c of l){if(c.up)continue;c.vx=(c.x-c.px)/dt*damp;c.vy=(c.y-c.py)/dt*damp;c.va=clamp((c.a-c.pa)/dt*damp*(c.hit?.975:1),-30,30);if(c.hit&&c.was>240&&c.vy<c.was*.4){c.vy-=c.was*.15;c.va+=(r()-.5)*5}if(c.hit&&c.air){c.air=0;c.vx+=(r()-.5)*60}e=Math.max(e,Math.abs(c.vx)+Math.abs(c.vy)+Math.abs(c.va)*c.R*.6)}return e;
  }
  /** Fills a jar at once, as if the coins had always lain there. */
  function fill(j,n){j.body=[];for(let k=0;k<n;k++){const row=k>>3;j.body.push(disc(j,j.x+(r()-.5)*j.R*1.35,Math.max(j.base-j.tall*.72,j.base-j.R*.2-row*j.R*.34-r()*8),k%2))}for(let k=0;k<210;k++){const e=sim(j,1/75,Math.max(0,k-90)*.09);if(k>70&&e<j.R*.12)break}const top=j.base-j.tall*.86;j.body=j.body.filter(c=>c.y>top);for(const c of j.body){c.vx=c.vy=c.va=0;c.see=c.q}j.still=9;j.pile=null}
  const room=j=>{let a=0;for(let v=.05;v<.70;v+=.05)a+=2*SHAPES[j.shape](v)*j.R*.92*j.tall*.05;return Math.round(2*a*.88/(PI*.52*Math.pow(j.R*.2,2)))};
  function sync(){
    const l=S.list?.()||[],n=l.length+(S.free?1:0),k=[w,h,S.foot,S.head,S.night?1:0,S.free?1:0,l.map(a=>a.id+Math.round(a.big*20)).join()].join('|');
    if(k!==key){const old=new Map(all.map(j=>[j.id,j])),fresh=!key||key.split('|').slice(0,4).join()!==k.split('|').slice(0,4).join();key=k;place=seats(w,h,Math.max(1,n),{foot:S.foot,head:S.head,big:[...l.map(a=>a.big),.35]});let before=-1;
      all=place.all.slice(0,n).map((s,m)=>{const a=l[m],id=a?.id||'',o=old.get(id),seed=hashOf(id||'free');let shape=a?seed%3:2;if(shape===before)shape=(shape+1)%3;before=shape;const j={...s,id,a,seed,shape,body:[],queue:0,wait:0,still:0,pile:null,lid:o?.lid||{up:0,v:0,kind:a&&full(a)?'cloth':'cork',hold:0}};j.room=room(j);if(a){j.n=a.part>0?Math.max(1,Math.round(j.room*Math.min(1,a.part))):0;j.part=a.part;const same=o&&!fresh&&Math.abs(o.R-j.R)<.01&&Math.abs(o.x-j.x)<.5&&o.shape===shape;if(same){Object.assign(j,{body:o.body,queue:o.queue,still:o.still,pile:o.pile,n:o.n,part:o.part})}else fill(j,j.n)}return j})}
    for(const j of all){if(!j.id)continue;const a=l.find(b=>b.id===j.id);if(!a)continue;j.a=a;if(a.part!==j.part){const more=a.part>j.part,to=Math.round(j.room*clamp(a.part));let d=to-j.n;if(more)d=Math.max(1,d);else d=Math.min(-1,d);if(a.part<=0)d=-j.n;j.part=a.part;j.n=Math.max(0,j.n+d);
      if(d>0){j.queue+=d;j.each=Math.min(.11,2/j.queue);j.wait=.26}else{let k=-d;const q=Math.min(j.queue,k);j.queue-=q;k-=q;for(const c of j.body.filter(c=>!c.up).sort((a,b)=>a.y-b.y).slice(0,k)){c.up=.001+.09*(k--%12);c.spin=4+r()*5}}j.still=0}}
  }
  // ---- the parts that do not move: light on the wall, the board, the shadow and the glow of every jar
  function ground(z){
    const c=sheet(w*z,h*z),g=c.getContext('2d'),n=S.night,b=place.board;g.scale(z,z);g.save();
    if(n){const q=g.createRadialGradient(w*.16,20,10,w*.16,20,w*.8);q.addColorStop(0,'rgba(255,206,130,.19)');q.addColorStop(.5,'rgba(255,190,110,.08)');q.addColorStop(1,'rgba(255,190,110,0)');g.fillStyle=q;g.fillRect(0,0,w,b)}
    else{g.beginPath();g.rect(0,0,w,b);g.clip();g.filter=`blur(${7*z}px)`;g.fillStyle='rgba(255,255,244,.46)';const p=Math.min(150,w*.15),x0=w*.42;g.transform(1,0,-.46,1,0,0);for(const k of [0,1,2])for(const m of [0,1])g.fillRect(x0+b*.4+k*(p+16),-10+m*(b*.44+12),p,b*.44);g.filter='none'}g.restore();
    // Under the board its shadow falls on the wall, on calm ground for the words
    const q=g.createLinearGradient(0,b+BOARD[0]+BOARD[1],0,b+BOARD[0]+BOARD[1]+26);q.addColorStop(0,n?'rgba(0,0,0,.42)':'rgba(40,58,18,.30)');q.addColorStop(1,'rgba(40,58,18,0)');g.fillStyle=q;g.fillRect(0,b+BOARD[0]+BOARD[1],w,26);
    g.drawImage(plank(w,BOARD[0],BOARD[1],z,{seed:4,night:n}),0,b,w,BOARD[0]+BOARD[1]);g.save();g.beginPath();g.rect(0,b,w,BOARD[0]);g.clip();
    for(const j of all){soft(g,j.x+j.R*.42,j.base+3,j.R*1.35,j.R*.15,'#2a1404',.50);soft(g,j.x,j.base+1,j.R*.98,j.R*.11,'#1a0c02',.55);if(j.id&&!n){soft(g,j.x+j.R*.75,j.base+5,j.R*.62,j.R*.055,'#fff2c0',.62);soft(g,j.x+j.R,j.base+3,j.R*.34,j.R*.03,'#ffffff',.55)}}g.restore();
    if(!n){const s=g.createLinearGradient(0,b-46,0,b);s.addColorStop(0,'rgba(56,80,28,0)');s.addColorStop(1,'rgba(56,80,28,.16)');g.fillStyle=s;g.fillRect(0,b-46,w,46)}return still(c);
  }
  const blot=()=>pic('blot',z=>{const c=sheet(64*z,40*z),g=c.getContext('2d');g.scale(z,z);soft(g,32,20,31,19,'#2a1602',.78);return{c:still(c)}});
  const draw=(g,c,j)=>{const p=coin(c.R,c.tone,c.see,c.a,c.z?1:.72),a=((c.a%PI)+PI*1.5)%PI-PI/2;g.save();g.translate(c.x,c.y);g.rotate(a);g.drawImage(p.c,-p.w/2,-p.up-(p.h-2*p.up)/2,p.w,p.h);g.restore()};
  /** All coins of a jar, what lies below first. Their shadows stay inside the glass, only a coin on its way in or out is seen above it. */
  function heap(g,j){const b=blot().c,top=j.base-j.tall,out=[];g.save();g.beginPath();for(let n=0;n<=24;n++){const v=n/24;g[n?'lineTo':'moveTo'](j.x-SHAPES[j.shape](v)*j.R*.985,j.base-v*j.tall)}for(let n=24;n>=0;n--){const v=n/24;g.lineTo(j.x+SHAPES[j.shape](v)*j.R*.985,j.base-v*j.tall)}g.ellipse(j.x,j.base,SHAPES[j.shape](0)*j.R*.985,j.R*.07,0,0,PI);g.clip();
    for(const layer of [0,1])for(const c of j.body.filter(c=>c.z===layer).sort((a,b)=>b.y-a.y)){if(c.y<top+c.R){out.push(c);continue}if(!c.up&&!c.air)g.drawImage(b,c.x-c.R*1.25,c.y-c.R*.45,c.R*2.6,c.R*1.55);draw(g,c,j)}g.restore();for(const c of out)draw(g,c,j)}
  /** The cork sits in the neck, behind the glass; the cloth lies over the rim. Lifted, a lid hangs beside the way of the coins. */
  const lid=(g,j,N)=>{const u=j.lid.up,a=j.lid.kind==='cloth'?pic('cloth'+Math.round(N*4)+j.seed%3,clothArt(N,j.seed%3)):pic('cork'+Math.round(N*4),corkArt(N*.93,dark?.80:1));g.save();g.translate(j.x+u*N*1.35,j.base-j.tall-u*j.R*.55);g.rotate(.42*u);g.drawImage(a.c,-a.cx,-a.sit,a.w,a.h);g.restore()};
  return{
    count:id=>{const j=all.find(j=>j.id===id);return j?j.n:0},where:()=>place,seats:()=>all,
    point(x,y,on){if(on&&last&&w){const X=x*w,Y=y*h,sx=X-last[0],sy=Y-last[1],v=Math.min(26,Math.hypot(sx,sy));for(const j of all)if(Math.abs(X-j.x)<j.R&&Y<j.base&&Y>j.base-j.tall){let any=false;for(const c of j.body)if(!c.up&&Math.hypot(c.x-X,c.y-Y)<j.R*.42){c.vy-=v*7*(.5+r());c.vx+=sx*5;c.va+=(r()-.5)*v*.5;any=true}if(any&&v>1){j.still=0;j.pile=null}}}last=on?[x*w,y*h]:null},
    step(dt,t,W,H){
      if(W!==w||H!==h){w=W;h=H;G=h*3.1}sync();rest=0;if(!(dt>0))return;   // drawn again without time passing, as when the window changes: nothing moves
      for(const m of motes){m.x+=(.006*Math.sin(t*.3+m.w)+.004)*m.v*dt;m.y+=(.007*Math.cos(t*.23+m.w)-.003)*m.v*dt;if(m.x>1)m.x-=1;if(m.y<0)m.y+=1;if(m.y>1)m.y-=1}
      for(const j of all){if(!j.id)continue;const L=j.lid;let busy=j.queue>0;
        if(j.queue&&(j.wait-=dt)<=0&&L.up>.6){j.queue--;j.wait=j.each;const N=SHAPES[j.shape](1)*j.R,c=disc(j,j.x+(r()-.5)*N*.7,j.base-j.tall-60-r()*30,j.body.length%2);c.vy=140;c.air=1;c.spin=7+r()*9;c.va=(r()-.5)*4;j.body.push(c);j.still=0}
        for(let n=j.body.length;n--;){const c=j.body[n];if(c.air){busy=true;c.see=c.y<j.base-j.tall*.9?Math.max(.24,Math.abs(Math.cos(c.y*.045+c.spin))):mix(c.see,c.q,.3)}else if(!c.up&&c.see!==c.q){c.see+=(c.q-c.see)*(1-Math.exp(-dt*22));if(Math.abs(c.see-c.q)<.02)c.see=c.q}
          if(c.up){busy=true;c.up+=dt;if(c.up<.34){c.vx=c.vy=0;continue}c.z=1;const k=c.up-.34,top=j.base-j.tall;c.vy-=(900+1500*k)*dt;c.x+=(j.x-c.x)*(1-Math.exp(-dt*(c.y>top?9:1)));c.y+=c.vy*dt;c.a+=c.spin*dt;c.see=Math.max(.24,Math.abs(Math.cos(k*c.spin*1.6)));if(c.y<top-j.R*2.2-30)j.body.splice(n,1)}}
        if(!busy&&full(j.a)!==(L.kind==='cloth')&&!L.hold)L.hold=.7;if(L.hold>0){L.hold=Math.max(0,L.hold-dt);busy=true;if(L.up>.86)L.kind=full(j.a)?'cloth':'cork'}
        const want=busy?1:0;L.v+=((want-L.up)*(want?90:70)-L.v*(want?14:9))*dt;L.up+=L.v*dt;if(L.up<0){L.up=0;L.v*=-.28;if(Math.abs(L.v)<.3)L.v=0}
        if(j.still<.35){let e=0;j.age=(j.age||0)+dt;for(let n=0;n<2;n++)e=sim(j,dt/2,Math.max(0,j.age-1.6)*7);j.still=e<j.R*.16&&!j.body.some(c=>c.up||c.air)?j.still+dt:0;j.pile=null}else j.age=0;
      }
      if(glint){glint.t+=dt;if(glint.t>.7)glint=null}else if(r()<dt*.7){const j=all[r()*all.length|0],c=j?.body[r()*j.body.length|0];if(c&&c.z&&!c.up&&Math.abs(c.y-(j.base-j.tall*.4))>j.tall*.17)glint={x:c.x-c.R*.4,y:c.y-c.R*.25*c.q,t:0,s:c.R}}
    },
    paint(g){
      const Z=g.getTransform().a||1;if(Z!==z||dark!==!!S.night){z=Z;dark=!!S.night;art.clear();coin=mint(z,dark?.80:1);for(const j of all)j.pile=null}if(!place)return;coin??=mint(z,1);const floor=pic('ground'+key,z=>{for(const k of [...art.keys()])if(k.startsWith('ground'))art.delete(k);return{c:ground(z)}});g.drawImage(floor.c,0,0,w,h);
      if(!dark){g.fillStyle='#fffdf0';for(const m of motes){const x=(.36+.62*m.x)*w,y=m.y*place.board;g.globalAlpha=.55*Math.sin(PI*m.y)*(.5+.5*Math.sin(m.w+m.x*20));if(g.globalAlpha>.03){g.beginPath();g.arc(x,y,m.s,0,TAU);g.fill()}}g.globalAlpha=1}
      for(const j of all){
        const k=[j.shape,Math.round(j.R),Math.round(j.tall),dark].join(),bk=pic('back'+k,back({...j,night:dark})),fr=pic('front'+k+j.seed%3+(j.seed%97),glass({...j,seed:j.seed%97,night:dark})),N=SHAPES[j.shape](1)*j.R,x=j.x-bk.cx,y=j.base-bk.base;if(!j.id)g.globalAlpha=.86;g.drawImage(bk.c,x,y,bk.w,bk.h);
        if(j.id){const l=j.lid;if(l.kind!=='cloth')lid(g,j,N);
          if(j.still>=.35&&!j.body.some(c=>c.up)){if(!j.pile&&j.body.length){const W=2*j.R+12,H=j.tall+16,c=sheet(W*z,H*z),q=c.getContext('2d');q.scale(z,z);q.translate(W/2-j.x,H-8-j.base);heap(q,j);j.pile={c:still(c),x:j.x-W/2,y:j.base-H+8,w:W,h:H}}if(j.pile)g.drawImage(j.pile.c,j.pile.x,j.pile.y,j.pile.w,j.pile.h)}else heap(g,j);
          g.drawImage(fr.c,x,y,fr.w,fr.h);if(l.kind==='cloth')lid(g,j,N)}
        else{g.drawImage(fr.c,x,y,fr.w,fr.h);const s=tagOf(j);g.strokeStyle='#4a3a22';g.lineWidth=2.6;g.lineCap='round';g.beginPath();g.moveTo(j.x-10,s.y+s.h/2);g.lineTo(j.x+10,s.y+s.h/2);g.moveTo(j.x,s.y+s.h/2-10);g.lineTo(j.x,s.y+s.h/2+10);g.stroke();g.globalAlpha=1}
      }
      if(glint&&!dark){const k=Math.sin(PI*glint.t/.7);soft(g,glint.x,glint.y,glint.s*.55*k+.1,glint.s*.55*k+.1,'#ffffff',.95*k)}
    }};
}
