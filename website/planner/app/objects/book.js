// The book of now: bound in cloth, open on its two stacks of paper, seen from a chair. Every sheet is a strip of paper that bends while it is turned.
// All of it stands in one small room with one eye: x to the right, y towards the reader, z up; a page is one wide.
import {PI,mix,clamp,smooth,seeded,hex,rgb} from './draw.js';
import {pixels,noise,cloudy,still,sheet,hashOf} from './sill.js';
import {print,flat,wrap} from './print.js';
/** Twelve cloths, one for every hue of a book. The shelf and the pile use them too. */
export const CLOTH=['#a83a34','#c1622a','#c9922c','#6f8a3a','#2f7a58','#1f7378','#2d6a9a','#3c4f94','#6a4a92','#96437c','#b24a5e','#7a5538'];
/** The colour of what is stamped on a cloth: pale gold. */
export const FOIL='#f6e2ab';
export const ROOM={high:.745,board:.026,lip:.050};   // Half the height of the binding, its thickness, and how far the edge of the stand rises before it
const E=.96,SE=Math.sin(E),CE=Math.cos(E),D=5,PH=1.40,H=PH/2,M=.045,B=.026,N=54,K=14,FAN=.26;
/** The eye of this room: x, y, z -> a point of the picture. The stand below the book uses it too. */
export const view=(U,cx,cy)=>(x,y,z)=>{const s=U/(1-(y*CE+z*SE)/D);return[cx+x*s,cy+(y*SE-z*CE)*s]};
const shape=(g,l)=>{g.beginPath();for(const [n,p] of l.entries())g[n?'lineTo':'moveTo'](p[0],p[1]);g.closePath()};
/** How the paper of a stack of this height lies: steep out of the fold, over a soft hill, flat to its edge. */
const lie=(()=>{const kept=new Map;return h=>{const k=Math.round(h*400);let a=kept.get(k);if(a)return a;const X=[0],Z=[.010];let x=0,z=.010;for(let n=1;n<=N;n++){const u=n/N,q=.012+h*(1-Math.exp(-u*9.5))+.052*Math.sin(PI*Math.pow(u,.5))*(1-u*.35),d=q-z;x+=Math.sqrt(Math.max(.12/N/N,1/N/N-d*d));z=q;X.push(x);Z.push(z)}kept.set(k,a={x:X,z:Z});return a}})();
const at=(l,s)=>{const k=clamp(s)*(l.length-1),n=Math.min(l.length-2,k|0);return l[n]+(l[n+1]-l[n])*(k-n)};

/** S: {book: {id, title, by, pages, at, hue}|null, closed: it lies there unopened, box(w,h) -> {x, y, w} its middle and its width, to(w,h) -> [x,y] where it flies when it is done, done(id): it has arrived there, night}. */
export function book(S){
  const r=seeded(5),art=new Map;let w=0,h=0,z=1,dark=false,B_=null,P=null,U=1,cx=0,cy=0,me=null,k=1,side=1,off=[0,0,1,1],page=0,goal=0,left=0,right=0,fly=[],todo=[],peek={dir:1,t:0,to:1,far:0},sway=0,swayV=0,time=0,baseKey='',baseArt=null,quick=1,set=false,ready=false,ink=null,inkKey='';
  const seed=()=>hashOf(me?.id||'')%9973,even=n=>Math.max(0,n-n%2),thick=()=>clamp(.09+(me?.pages||240)/320*.115,.11,.27),pic=(id,make)=>{let a=art.get(id);if(!a)art.set(id,a=make());return a},paper=()=>dark?[226,206,168]:[253,246,229],tone=(c,l)=>rgb([c[0]*l,c[1]*l,c[2]*l]),key_=(n,s,spare)=>`page${spare?'x':''}${n}|${s}|${seed()}|${Math.round(U)}`,keep_=(n,s,spare)=>pic(key_(n,s,spare),()=>{const l=[...art.keys()].filter(k=>k.startsWith('page'));for(const k of l.slice(0,-22))art.delete(k);return flat(n,s,U*z,seed(),!spare)}),SPARE=[[31,1,1],[32,-1,1],[33,1,1],[34,-1,1],[35,1,1],[36,-1,1]],plate=(n,s)=>{const e=even(goal);if(fly.length<3||n===e||n===e+1||art.has(key_(n,s)))return keep_(n,s);return keep_(...SPARE[(n>>1)%3*2+(s>0?0:1)])},leafy=l=>{const c=paper(),q=Math.min(1,l);return rgb([c[0]*l*mix(1.04,1,q),c[1]*l*mix(.98,1,q),c[2]*l*mix(.84,1,q)])},part=n=>me?.pages?clamp(n/me.pages):clamp(n/(n+160));
  const grain=()=>pic('grain',()=>{const c=pixels(180,180,1,(x,y)=>{const v=.5*noise(x*.9,y*.9)+.5*cloudy(x/18,y/18,3);return[96,70,38,clamp((v-.42)*.17)]});return c}),weave=()=>pic('weave',()=>pixels(120,120,1,(x,y)=>{const a=Math.sin(x*PI/1.5),b=Math.sin(y*PI/1.5),v=.5+.24*a*b+.20*(cloudy(x/5,y/5,3)-.5);return v>.5?[255,255,255,(v-.5)*.42]:[0,0,0,(.5-v)*.55]}));
  /** Prints one page beforehand, while all is still: the next ones to be turned, then the spare ones. */
  const warm=()=>{if(!me||S.closed||k<1||fly.length||todo.length)return false;const e=even(goal),last=me.pages||1e6;for(const [n,s,spare] of [[e+1,1],[e+2,-1],[e+3,1],[e-1,1],[e,-1],[e-2,-1],...SPARE])if(n>0&&(spare||n<=last)&&!art.has(key_(n,s,spare))){keep_(n,s,spare);return true}return false};
  /** Puts what was there quietly in its place, without a movement. */
  const lay=b=>{me=b?{...b}:null;fly=[];peek.t=0;peek.far=0;page=goal=left=right=b?S.closed?0:b.at:0;k=S.closed?0:1;side=1;off=[0,0,1,1]};
  /** Turns the pages to this one: at most eight sheets, one after the other. */
  function turn(to){to=Math.max(0,to);const a=even(goal),b=even(to),n=Math.min(8,Math.ceil(Math.abs(b-a)/2));goal=to;if(!n){if(!fly.length)page=left=right=to;return}const d=b>a?1:-1,from=fly.length?Math.max(0,...fly.map(f=>f.wait)):-.09;let p=a;for(let j=1;j<=n;j++){const q=j===n?b:even(Math.round(a+(b-a)*j/n)),f={d,t:d>0?0:1,wait:from+.09*j/quick,a:d>0?p:q,b:d>0?q:p,end:j===n?to:q,up:false};if(j===1&&!fly.length&&peek.t>.01&&peek.dir===d)f.t=d>0?peek.t:1-peek.t;fly.push(f);p=q}peek.t=0;peek.far=0}
  const wait=(T,fn)=>{let t=0;return dt=>{t+=dt;fn?.(clamp(t/T));return t>=T}},calm=()=>!fly.length;
  /** Another book: the one before is closed and carried to the shelf or aside, then the new one comes and is opened. */
  function change(b,done){
    if(me){const mine=me;if(k>.5){todo.push(()=>{quick=1.7;turn(done?me.pages||goal+18:0);side=done?-1:1;return true},calm);todo.push(wait(.46,t=>{k=1-smooth(t)}))}
      if(done){let to;todo.push(wait(.62,t=>{to??=S.to?.(w,h)||[w*.8,60];const e=smooth(t);off=[(to[0]-cx)*e*e+30*Math.sin(PI*e),(to[1]-cy)*e-60*Math.sin(PI*e),mix(1,.17,e),t>.82?(1-t)/.18:1]}),()=>{S.done?.(mine.id);return true})}else todo.push(wait(.30,t=>{off=[w*.30*t*t,30*t*t,1,1-t]}))}
    todo.push(()=>{me=b?{...b}:null;page=goal=left=right=0;k=0;side=1;quick=1.5;return true});if(b)todo.push(wait(.40,t=>{const e=1-Math.pow(1-t,3);off=[0,-70*(1-e),1,Math.min(1,t*2.4)]}),()=>{off=[0,0,1,1];return true});
  }
  const unfold=()=>todo.push(wait(.55,t=>{k=smooth(t)}),()=>{quick=1.4;if(me)turn(me.at);return true},calm,()=>{quick=1;return true});

  // ---- the parts
  /** A board of the binding: r0..r1 from the hinge, turned by angle a around it. Outside is cloth with a stamped frame, inside is paper. */
  function board(g,a,zh,dir,title){
    const ca=Math.cos(a)*dir,sa=Math.sin(a),R=1+M,y0=-H-M,y1=H+M,p=(r,y,t=0)=>P(r*ca-sa*t*dir,y,zh+r*sa+Math.cos(a)*t),out=a<PI/2,c=hex(CLOTH[me.hue%12]),lum=(dark?.66:1)*(.70+.34*Math.max(0,Math.cos(a)*.84+(out?1:-1)*-sa*dir*-.40));
    const edge=[p(0,y1),p(R,y1),p(R,y1,B),p(0,y1,B)];g.fillStyle=tone(c,lum*.56);shape(g,edge);g.fill();const f=(r,y)=>p(r,y,a<PI/2?B:0),u=[f(0,y0),f(R,y0),f(R,y1),f(0,y1)];
    if(a<PI/2+.02){const G=g.createLinearGradient(u[0][0],u[0][1],u[2][0],u[2][1]);G.addColorStop(0,tone(c,lum*1.22));G.addColorStop(.5,tone(c,lum));G.addColorStop(1,tone(c,lum*.80));g.fillStyle=G;shape(g,u);g.fill();g.save();shape(g,u);g.clip();g.fillStyle=g.createPattern(weave(),'repeat');g.fillRect(cx-3*U,cy-3*U,6*U,6*U);
      // The groove beside the spine and the stamped frame
      const line=(o,wd,l)=>{g.strokeStyle=o;g.lineWidth=wd;g.beginPath();l.forEach((q,n)=>g[n?'lineTo':'moveTo'](q[0],q[1]));g.stroke()};line('rgba(0,0,0,.34)',U*.022,[f(.075,y0),f(.075,y1)]);line('rgba(255,255,255,.20)',U*.006,[f(.092,y0),f(.092,y1)]);
      for(const [m,wd] of [[.075,.0075],[.095,.0030]]){const F=[f(.10+m,y0+m),f(R-m,y0+m),f(R-m,y1-m),f(.10+m,y1-m),f(.10+m,y0+m)];g.translate(0,1);line('rgba(0,0,0,.35)',U*wd,F);g.translate(0,-1);line(FOIL,U*wd,F)}
      if(title){const o=f(.57,0),e=f(.77,0),d=f(.57,.2);g.transform((e[0]-o[0])/.2,(e[1]-o[1])/.2,(d[0]-o[0])/.2,(d[1]-o[1])/.2,o[0],o[1]);letters(g,title)}else{const o=f(.57,0),v=U*.055;line(FOIL,U*.004,Array.from({length:49},(_,n)=>{const a=n/48*2*PI,e=v*(1+.30*Math.cos(a*8));return[o[0]+Math.cos(a)*e,o[1]+Math.sin(a)*e*SE]}))}g.restore()}
    else{const l=(dark?.70:1)*(.72+.26*-Math.cos(a)),G=g.createLinearGradient(u[0][0],0,u[1][0],0),e=c.map((v,n)=>mix(v,[244,234,212][n],.62));G.addColorStop(0,tone(e,l*.74));G.addColorStop(.25,tone(e,l));G.addColorStop(1,tone(e,l*.95));g.fillStyle=G;shape(g,u);g.fill()}
  }
  /** The title on the cover, as large as it fits, in lines. */
  function letters(g,title){
    const words=title.split(/\s+/);let size=.135,l=[];for(;size>.05;size-=.008){g.font=`400 ${size*100}px "Sitka Display",Georgia,serif`;l=[''];for(const t of words){const n=l.at(-1)?l.at(-1)+' '+t:t;if(g.measureText(n).width/100<=.66)l[l.length-1]=n;else if(l.at(-1))l.push(t);else l[l.length-1]=t}if(l.length*size*1.15<.80&&l.every(t=>g.measureText(t).width/100<=.68))break}
    g.scale(.01,.01);g.textAlign='center';g.textBaseline='middle';for(const [o,c] of [[1.1,'rgba(0,0,0,.45)'],[0,FOIL]]){g.fillStyle=c;l.forEach((t,n)=>g.fillText(t,0,(n-(l.length-1)/2)*size*115-size*18+o))}
  }
  /** One stack of paper: its front edge, its slanted outer edge, then the page on top. */
  function stack(g,s,hh,n,face=true){
    const a=lie(hh),c=paper(),l=N,top=(i,y)=>P(s*a.x[i],y,a.z[i]),out=a.x[l]+hh*FAN;
    const q=[];for(let i=0;i<=l;i+=2)q.push(top(i,H));q.push(P(s*out,H,0),P(0,H,0));const G=g.createLinearGradient(P(0,H,0)[0],0,P(s*out,H,0)[0],0);G.addColorStop(0,tone(c,.52));G.addColorStop(.18,tone(c,.80));G.addColorStop(1,tone(c,s<0?.86:.76));g.fillStyle=G;shape(g,q);g.fill();
    if(hh>.004){const o=[top(l,-H),top(l,H),P(s*out,H,0),P(s*out,-H,0)];g.fillStyle=tone(c,s<0?.92:.70);shape(g,o);g.fill()}
    g.lineWidth=Math.max(.5,U*.0022);const many=Math.max(1,Math.round(hh*110));for(let j=1;j<many;j++){const f=j/many,b=lie(hh*f),x=i=>s*(b.x[i]+hh*(1-f)*FAN*(i/l));g.strokeStyle=`rgba(104,74,40,${.20+.22*((j*37)%5)/4})`;g.beginPath();for(let i=0;i<=l;i+=3){const p=P(x(i),H,b.z[i]*f);g[i?'lineTo':'moveTo'](p[0],p[1])}const e=P(x(l),-H,b.z[l]*f);g.lineTo(e[0],e[1]);g.stroke()}
    if(!face)return;
    const lit=i=>{const p=Math.max(0,i-1),n=Math.min(l,i+1),dx=a.x[n]-a.x[p],dz=a.z[n]-a.z[p],L=Math.hypot(dx,dz);return Math.min(1.02,(.58+.48*(s*dz/L*.44+dx/L*.86))*(1-.50*Math.exp(-i/l*(s<0?13:10)))*(s<0?1:.985))};
    for(let i=0;i<l;i++){const e=i<l-1?.7*s:0,p=[top(i,-H),top(i+1,-H),top(i+1,H),top(i,H)],y=(p[0][1]+p[3][1])/2,x0=(p[0][0]+p[3][0])/2,x1=(p[1][0]+p[2][0])/2,m=(p[3][0]-p[0][0])/(p[3][1]-p[0][1]),G=g.createLinearGradient(x0,y,x0+(x1-x0)/(1+m*m),y-(x1-x0)*m/(1+m*m));G.addColorStop(0,leafy(lit(i)));G.addColorStop(1,leafy(lit(i+1)));p[1][0]+=e;p[2][0]+=e;g.fillStyle=G;shape(g,p);g.fill()}
    const o=[];for(let i=0;i<=l;i+=2)o.push(top(i,-H));for(let i=l;i>=0;i-=2)o.push(top(i,H));g.fillStyle=g.createPattern(grain(),'repeat');shape(g,o);g.fill();if(n>0)inked(g,s,hh,n,true);
  }
  /** The print of a page that lies on its stack. */
  function inked(g,s,hh,n,sharp){const a=lie(hh),F=(x,v)=>{const u=s>0?x:1-x;return P(s*at(a.x,u),-H+v*PH,at(a.z,u))};if(n>0)sharp?print(g,F,n,s,U,seed()):wrap(g,plate(n,s),F,14,()=>true,6)}
  /** Boards and stacks as they lie. */
  function base(g,hl,hr){
    const c=hex(CLOTH[me.hue%12]),l=dark?.66:1;for(const s of [-1,1]){const y=H+M,q=[P(0,-y,0),P(s*(1+M),-y,0),P(s*(1+M),y,0),P(0,y,0)],G=g.createLinearGradient(q[0][0],0,q[1][0],0);G.addColorStop(0,tone(c,l*.6));G.addColorStop(1,tone(c,l*(s<0?1.12:.92)));g.fillStyle=G;shape(g,q);g.fill();g.fillStyle=tone(c,l*.52);shape(g,[P(0,y,0),P(s*(1+M),y,0),P(s*(1+M),y,-B),P(0,y,-B)]);g.fill();g.strokeStyle='rgba(255,255,255,.28)';g.lineWidth=1;g.beginPath();g.moveTo(...P(0,y,0));g.lineTo(...P(s*(1+M),y,0));g.stroke()}
    stack(g,-1,hl,0);stack(g,1,hr,0);
    const f=[P(-.03,-H,.03),P(.03,-H,.03),P(.03,H,.03),P(-.03,H,.03)],G=g.createLinearGradient(f[3][0],0,f[2][0],0);G.addColorStop(0,'rgba(60,40,24,0)');G.addColorStop(.5,'rgba(52,34,20,.55)');G.addColorStop(1,'rgba(60,40,24,0)');g.fillStyle=G;shape(g,f);g.fill();
  }
  /** The shadow on the table: soft and to the right, for the light comes from the upper left; dark where the boards touch. */
  function shadow(g,x0,x1){
    const f=n=>Math.round(n*12)/12,a=f(x0),b=f(x1),W=3.2*U,Hh=2.3*U,p=pic(`shade${a}|${b}`,()=>{for(const k of [...art.keys()].filter(k=>k.startsWith('shade')).slice(0,-14))art.delete(k);const c=sheet(W*z/2,Hh*z/2),q=c.getContext('2d'),V=view(U,W/2,Hh*.47),y=H+M,at=(dx,dy,m)=>[[a-m,-y-m],[b+m,-y-m],[b+m,y+m],[a-m,y+m]].map(([x,y])=>{const p=V(x,y,-B);return[p[0]+dx,p[1]+dy]});q.scale(z/2,z/2);for(const [bl,o,dx,dy,m] of [[11,dark?.6:.46,U*.040,U*.030,-.02],[3.5,dark?.7:.50,U*.010,2,-.004]]){q.filter=`blur(${bl*z/2}px)`;q.fillStyle=dark?`rgba(0,0,0,${o})`:`rgba(34,16,4,${o})`;shape(q,at(dx,dy,m));q.fill()}q.filter='none';return still(c)});
    const m=P((x0+x1)/2,0,-B)[0]-view(U,0,0)((x0+x1)/2,0,-B)[0];g.drawImage(p,m-W/2,cy-Hh*.47,W,Hh);
  }
  /** A silk ribbon out of the fold: over the edge of the stand, and then it hangs. It swings a little after every page. */
  function ribbon(g){
    const e=ROOM.high,l=dark?.72:1,c=hex(me.hue<2||me.hue>9?'#1f6a70':'#a5222f'),W=U*.034,way=[[.004,H-.05,.052],[.006,e-.01,.058],[.010,e+.030,ROOM.lip+.012],[.014,e+.078,ROOM.lip+.004]].map(p=>P(...p)),top=way.at(-1),long=U*.165,pts=[...way];for(let n=1;n<=8;n++){const u=n/8;pts.push([top[0]+sway*u*u*U*.12+Math.sin(u*2.6)*U*.012,top[1]+long*u*(1-.10*Math.abs(sway)*u)])}
    const side=(o,dx,dy)=>pts.map((p,n)=>{const q=pts[Math.min(pts.length-1,n+1)],r=pts[Math.max(0,n-1)],x=q[0]-r[0],y=q[1]-r[1],k=Math.hypot(x,y)||1;return[p[0]+y/k*o*W/2+dx,p[1]-x/k*o*W/2+dy]}),path=(dx,dy)=>{const a=side(1,dx,dy),b=side(-1,dx,dy).reverse(),m=[(a.at(-1)[0]+b[0][0])/2,(a.at(-1)[1]+b[0][1])/2-W*.42];g.beginPath();[...a,m,...b].forEach((q,n)=>g[n?'lineTo':'moveTo'](q[0],q[1]));g.closePath()};
    g.fillStyle=dark?'rgba(0,0,0,.34)':'rgba(40,20,6,.30)';path(U*.014,U*.012);g.fill();const G=g.createLinearGradient(0,pts[0][1],0,pts.at(-1)[1]),y=n=>clamp((pts[n][1]-pts[0][1])/(pts.at(-1)[1]-pts[0][1]));for(const [n,q] of [[0,.55],[1,.95],[2,1.42],[3,1.20],[5,.80],[8,1.04],[11,.86]])G.addColorStop(y(n),tone(c,l*q));g.fillStyle=G;path(0,0);g.fill();
    g.strokeStyle=`rgba(255,214,200,${dark?.16:.30})`;g.lineWidth=.8;for(const o of [-.78,.78]){g.beginPath();side(o,0,0).forEach((q,n)=>g[n?'lineTo':'moveTo'](q[0],q[1]));g.stroke()}
  }
  /** Where a sheet is at time t of its way, at its upper and its lower edge: it is lifted at the lower corner, bows, and lies down on air. */
  function bent(t,hl,hr){
    const L=lie(hl),R=lie(hr),way=t=>{const w=smooth(Math.min(t,1-t)/.2),th=PI*(t<.5?2*t*t*(1-.28)+.28*t:1-(2*(1-t)*(1-t)*.72+.28*(1-t))),c=1.55*Math.cos(PI*t)*Math.pow(Math.sin(PI*t),.6),X=[0],Z=[.012];let x=0,z=.012;for(let i=1;i<=K;i++){const s=(i-.5)/K,f=th+c*(s-.42);x+=Math.cos(f)/K;z+=Math.sin(f)/K;const u=i/K,S=t<.5?R:L,sg=t<.5?1:-1,rx=sg*at(S.x,u),rz=at(S.z,u)+.003,X_=mix(rx,x,w),fl=at(X_>=0?R.z:L.z,Math.abs(X_));X.push(X_);Z.push(Math.max(mix(rz,z,w),Math.abs(X_)<1?fl+.003:.004))}return{x:X,z:Z}},d=.055*Math.sin(PI*t);return[way(clamp(t-d)),way(clamp(t+d))]};
  function leaf(g,f,hl,hr,few){
    const [a,b]=bent(f.t,hl,hr),T=a.x.map((x,i)=>P(x,-H,a.z[i])),Q=b.x.map((x,i)=>P(x,H,b.z[i])),front=[];
    // The shadow it throws on the paper below
    const lift=Math.sin(PI*f.t);for(const [m,o] of [[.80,.22],[.40,.20]]){const pt=(l,y)=>{const x=clamp(l.x[K]+l.z[K]*m,-1,1),q=lie(x<0?hl:hr);return P(x,y,at(q.z,Math.abs(x)))};const m0=P(0,0,.03),e0=pt(a,-H),e1=pt(b,H),ex=(e0[0]+e1[0])/2-m0[0],G=g.createLinearGradient(m0[0],0,m0[0]+(ex||1),0),q=o*few*Math.min(1,lift*2);G.addColorStop(0,`rgba(58,38,18,${q})`);G.addColorStop(.55,`rgba(58,38,18,${q*.8})`);G.addColorStop(1,'rgba(58,38,18,0)');g.fillStyle=G;shape(g,[P(0,-H,.03),e0,e1,P(0,H,.03)]);g.fill()}
    const lit=(i,s)=>{const p=Math.max(0,i-1),n=Math.min(K,i+1),dx=a.x[n]-a.x[p]+b.x[n]-b.x[p],dz=a.z[n]-a.z[p]+b.z[n]-b.z[p],l=Math.hypot(dx,dz)||1,d=(dz*.44+dx*.80)/l*s;return Math.min(1.02,(.68+.34*Math.max(0,d)+.12*Math.max(0,-d))*(1-.42*Math.exp(-i/K*8)))};
    for(let i=0;i<K;i++){const A=T[i],C=T[i+1],F=Q[i+1],J=Q[i],up=(C[0]-A[0])*(J[1]-A[1])-(C[1]-A[1])*(J[0]-A[0])>0,s=up?1:-1,x0=(A[0]+J[0])/2,y0=(A[1]+J[1])/2,x1=(C[0]+F[0])/2,y1=(C[1]+F[1])/2,ex=J[0]-A[0],ey=J[1]-A[1],e2=ex*ex+ey*ey||1,k=((x1-x0)*ey-(y1-y0)*ex)/e2,G=g.createLinearGradient(x0,y0,x0+ey*k,y0-ex*k);front.push(up);G.addColorStop(0,leafy(lit(i,s)));G.addColorStop(1,leafy(lit(i+1,s)));g.fillStyle=G;const e=C[0]>A[0]?.8:-.8;shape(g,i<K-1?[A,[C[0]+e,C[1]],[F[0]+e,F[1]],J]:[A,C,F,J]);g.fill()}
    const F=(s,v)=>{const x=mix(at(a.x,s),at(b.x,s),v),zz=mix(at(a.z,s),at(b.z,s),v);return P(x,-H+v*PH,zz)};for(const [n,s] of [[f.a+1,1],[f.b,-1]])if(n>0&&(!me.pages||n<=me.pages)&&front.some(u=>u===s>0))wrap(g,plate(n,s),(x,v)=>F(s>0?x:1-x,v),K,i=>front[s>0?i:K-1-i]===s>0,few<.6?4:few<.8?5:7);
    g.strokeStyle=dark?'rgba(255,236,196,.55)':'rgba(140,112,72,.55)';g.lineWidth=.9;g.beginPath();g.moveTo(...T[K]);g.lineTo(...Q[K]);g.stroke();
  }
  return{
    page:()=>page,flying:()=>fly.length+todo.length,open:()=>k,turn,shown:()=>me?.id||'',box:()=>B_,
    /** The middle and the size of the open pages, for a hand that wants to turn one. */
    place:()=>({x:cx,y:cy,w:2*U,h:PH*SE*U}),
    /** 1 over the right page, -1 over the left one, 0 beside the book. */
    side(x,y){if(!P||!me||k<1||todo.length)return 0;const d=Math.abs(y-cy)<PH*SE*U*.52&&Math.abs(x-cx)<U*1.04;return d?x>cx?1:-1:0},
    point(x,y,on){const s=on?this.side(x*w,y*h):0;if(fly.length)return;const can=s>0?!me.pages||goal<me.pages:s<0?goal>1:0;peek.far=0;if(can){peek.to=s;peek.far=mix(.12,.27,clamp((Math.abs(x*w-cx)/U-.4)/.6))}},
    /** What lies over the edge of the stand. */
    over(g){if(me&&P&&k>=1&&!off[0]&&!off[1])ribbon(g)},
    quiet(){const b=S.book;return(ready||!me||S.closed)&&dark===!!S.night&&(b?.id||'')===(me?.id||'')&&(!b||S.closed===(k<.5)&&(S.closed||b.at===goal)&&b.pages===me.pages&&b.hue===me.hue&&b.title===me.title)&&!fly.length&&!todo.length&&Math.abs(peek.t-peek.far)<.002&&(peek.to===peek.dir||!peek.far)&&Math.abs(sway)<.2&&Math.abs(swayV)<.3},
    step(dt,t,W,Hh){
      if(W!==w||Hh!==h){w=W;h=Hh;baseKey='';P=null}time=t;const b=S.book;const q=S.box(w,h);if(!P||q.x!==B_.x||q.y!==B_.y||q.w!==B_.w){B_=q;U=q.w/2.30;cx=q.x;cy=q.y;P=view(U,cx,cy);baseKey=''}
      if(!set){set=true;lay(b)}else if(!todo.length){if((b?.id||'')!==(me?.id||'')){change(b,S.finished===me?.id);if(b&&!S.closed)unfold()}else if(b){const was=me;me={...b};if(S.closed!==(k<.5)){if(S.closed){turn(0);todo.push(calm,wait(.46,t=>{k=1-smooth(t)}))}else unfold()}else if(!S.closed&&b.at!==goal)turn(b.at);if(was.pages!==b.pages||was.hue!==b.hue||was.title!==b.title)baseKey=''}}
      for(let n=0;n<4&&todo.length;n++){if(todo[0](n?0:dt))todo.shift();else break}
      if(fly.length){for(const f of fly){if((f.wait-=dt)>0)continue;if(!f.up){f.up=true;if(f.d>0)right=f.b;else left=f.a;swayV+=f.d*-1.1}const p=f.d>0?f.t:1-f.t,v=(.75+1.15*Math.sin(PI*clamp(p*.9+.05)))*1.36*quick*(fly.length<3?.80:1);f.t+=f.d*v*dt}
        for(const f of fly.filter(f=>f.d>0?f.t>=1:f.t<=0)){if(f.d>0)left=f.b;else right=f.a;page=f.end}fly=fly.filter(f=>f.d>0?f.t<1:f.t>0);if(!fly.length)page=left=right=goal}
      else{if(peek.to!==peek.dir&&peek.t<.01)peek.dir=peek.to;peek.t+=((peek.to===peek.dir?peek.far:0)-peek.t)*(1-Math.exp(-dt*9))}
      ready=!warm();swayV+=((.12*Math.sin(t*.7)+.06*Math.sin(t*1.9+1)-sway)*70-swayV*4.5)*dt;sway=clamp(sway+swayV*dt,-1.5,1.5);
    },
    paint(g){
      const Z=g.getTransform().a||1;if(Z!==z||dark!==!!S.night){z=Z;dark=!!S.night;art.clear();baseKey=''}if(!me||!P)return;const T=thick(),lift=!fly.length&&peek.t>.006;g.save();g.globalAlpha=off[3];if(off[0]||off[1]||off[2]!==1){g.translate(cx+off[0],cy+off[1]);g.scale(off[2],off[2]);g.translate(-cx,-cy)}
      if(k>=1){let L=even(left),R=even(right),a=null;if(lift){a=peek.dir>0?{t:peek.t,a:R,b:R+2}:{t:1-peek.t,a:L-2,b:L};if(peek.dir>0)R+=2;else L-=2}const hl=T*part(L),hr=T*(1-part(R)),calm_=!fly.length,fine=calm_?300:70,key=[Math.round(hl*fine),Math.round(hr*fine),fine].join(),right_=me.pages&&R>=me.pages?0:R+1,said=[L,right_,calm_,key].join();
        const W=2.5*U,Hh=1.75*U,onto=(c,fn)=>{if(!c||c.width!==Math.round(W*z)||c.height!==Math.round(Hh*z))c=sheet(W*z,Hh*z);const q=c.getContext('2d');q.setTransform(1,0,0,1,0,0);q.clearRect(0,0,c.width,c.height);q.setTransform(z,0,0,z,(W/2-cx)*z,(Hh*.47-cy)*z);fn(q);return c};
        if(key!==baseKey){baseKey=key;baseArt=onto(baseArt,q=>base(q,hl,hr));inkKey=''}if(said!==inkKey){inkKey=said;ink=onto(ink,q=>{inked(q,-1,hl,L,calm_);inked(q,1,hr,right_,calm_)})}
        shadow(g,-1-M,1+M);for(const c of [baseArt,ink])g.drawImage(c,cx-1.25*U,cy-1.75*U*.47,2.5*U,1.75*U);const all=fly.filter(f=>f.up),few=1/Math.sqrt(Math.max(1,all.length));for(const f of [...all.filter(f=>f.t<.5).sort((a,b)=>a.t-b.t),...all.filter(f=>f.t>=.5).sort((a,b)=>b.t-a.t)])leaf(g,f,hl,hr,few);if(a)leaf(g,a,hl,hr,1)}
      else{   // Being opened or closed: one board turns around the spine
        const X=side*-.5*(1-smooth(k)),keep=P;P=(x,y,z)=>keep(x+X,y,z);const s=side,c=hex(CLOTH[me.hue%12]),l=dark?.66:1,al=PI*smooth(k),zh=mix(T+.006,0,k*k);shadow(g,s>0?-(1+M)*Math.max(0,-Math.cos(al)):-1-M,s>0?1+M:(1+M)*Math.max(0,-Math.cos(al)));
        const y=H+M,q=[P(0,-y,0),P(s*(1+M),-y,0),P(s*(1+M),y,0),P(0,y,0)];g.fillStyle=tone(c,l*.86);shape(g,q);g.fill();g.fillStyle=tone(c,l*.5);shape(g,[P(0,y,0),P(s*(1+M),y,0),P(s*(1+M),y,-B),P(0,y,-B)]);g.fill();
        g.fillStyle=tone(c,l*.24);shape(g,[P(0,y,0),P(s*.06,H,0),P(s*.06,H,T),P(0,y,T)]);g.fill();if(k<.02)block(g,s,T);else stack(g,s,T,s>0?1:0,k>.02);
        if(k<.6){const o=1-smooth(k/.6),b0=P(0,y,-B),b1=P(0,y,zh+B),W=U*.055*s;g.globalAlpha=off[3]*o;const G=g.createLinearGradient(0,b1[1],0,b0[1]);G.addColorStop(0,tone(c,l*1.05));G.addColorStop(1,tone(c,l*.42));g.fillStyle=G;g.beginPath();g.moveTo(...b1);g.bezierCurveTo(b1[0]-W,b1[1]+2,b0[0]-W,b0[1]-2,...b0);g.closePath();g.fill();g.globalAlpha=off[3]}
        board(g,al,zh,s,s>0?me.title:'');P=keep}
      g.restore();
    }};
  /** The paper between two closed boards. */
  function block(g,s,T){const c=paper(),q=[P(0,H,0),P(s*1,H,0),P(s*1,H,T),P(0,H,T)],G=g.createLinearGradient(0,q[2][1],0,q[0][1]);G.addColorStop(0,tone(c,.66));G.addColorStop(.3,tone(c,.88));G.addColorStop(1,tone(c,.74));g.fillStyle=G;shape(g,q);g.fill();g.lineWidth=Math.max(.5,U*.002);for(let j=1;j<T*110;j++){g.strokeStyle=`rgba(104,74,40,${.18+.24*((j*37)%5)/4})`;g.beginPath();g.moveTo(...P(0,H,j/110));g.lineTo(...P(s,H,j/110));g.stroke()}const d=g.createLinearGradient(q[0][0],0,P(s*.12,H,0)[0],0);d.addColorStop(0,'rgba(26,16,10,.85)');d.addColorStop(1,'rgba(26,16,10,0)');g.fillStyle=d;shape(g,q);g.fill()}
}
