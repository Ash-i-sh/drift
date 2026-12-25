import {PI,TAU,mix,clamp,smooth,seeded,hex,blend,soft} from './draw.js';
const sheet=(w,h,z=2)=>{const c=document.createElement('canvas');c.width=Math.max(1,Math.ceil(w*z));c.height=Math.max(1,Math.ceil(h*z));const g=c.getContext('2d');g.scale(z,z);return[c,g]};
/** Fourteen nights as folded paper stars with a light inside, on threads from one branch: the longer the sleep, the longer the thread. The last night is the moon.
    S.nights: 14 of {hours or null}, S.goal hours, S.pick: the one that was taken, S.resting: nothing written down yet, S.box(w,h) -> {x,y,w,h}, S.last: how much wider the place of the moon is.
    take(j,x,y) puts one into the hand, drop() lets it go. */
export function nights(S){
  const N=14,r=seeded(12),it=Array.from({length:N},()=>({x:0,y:0,vx:0,vy:0,l:0,lit:0,big:1,f:(r()-.5)*.7,vf:0,s:r()*TAU})),sky=Array.from({length:44},()=>[r(),r()*.9,r(),r()*TAU]);
  let W=0,H=0,key='',B=null,R=20,cols=[],by=62,tilt=0,vt=0,hot=-1,held=-1,hand=[0,0],last=null,wood=null,back=null,tints=new Map,face=null;
  const lamp=new Map,glow=c=>{if(!lamp.has(c)){const [k,g]=sheet(128,128,1),q=g.createRadialGradient(64,64,0,64,64,64);q.addColorStop(0,blend(c,c,0,.62));q.addColorStop(.22,blend(c,c,0,.34));q.addColorStop(.5,blend(c,c,0,.11));q.addColorStop(1,blend(c,c,0,0));g.fillStyle=q;g.fillRect(0,0,128,128);lamp.set(c,k)}return lamp.get(c)};
  const long=h=>h==null?.13:.20+.80*clamp((h-4)/5.6),lineAt=u=>7*Math.sin(u*2.5+.5)+3.4*Math.sin(u*8.2+1)-1.6*Math.sin(u*17),at=(x)=>{const u=(x-B.x)/B.w;return[x,by+lineAt(u)+(u-.5)*B.w*tilt]};
  // ---- the branch, once for each width: bark, knots, twigs with leaves, and the cords it hangs on
  function branch(){
    const w=B.w+60,[c,g]=sheet(w,150),X=u=>30+u*B.w,mid=u=>75+lineAt(u),th=u=>mix(9.5,4.2,smooth(u))*(1+.16*Math.sin(u*31)+.10*Math.sin(u*57+2)),q0=seeded(5);
    const leaf=(x,y,a,l,k)=>{g.save();g.translate(x,y);g.rotate(a);const c1=blend('#5f8a86','#8d86bd',k*.8),c2=blend('#a9cbb8','#b8addf',k*.8);for(const [s,f] of [[-1,c1],[1,c2]]){g.fillStyle=f;g.beginPath();g.moveTo(0,0);g.quadraticCurveTo(l*.45,s*l*.36,l,0);g.quadraticCurveTo(l*.5,s*l*.04,0,0);g.fill()}g.strokeStyle='#ffffff40';g.lineWidth=.7;g.beginPath();g.moveTo(0,0);g.lineTo(l*.94,0);g.stroke();g.restore()};
    const twig=(u,dir,l,n)=>{const x=X(u),y=mid(u),q=[];g.strokeStyle='#7c6590';g.lineCap='round';for(let j=0;j<=14;j++){const v=j/14;q.push([x+l*v*.92,y+dir*(l*.62*Math.sin(v*1.35)+th(u)*.4)+Math.sin(v*5+u*9)*2])}for(let j=1;j<q.length;j++){g.lineWidth=mix(3.4,1,j/14);g.beginPath();g.moveTo(...q[j-1]);g.lineTo(...q[j]);g.stroke()}for(let j=0;j<n;j++){const p=q[Math.min(14,3+Math.round(j*11/n))],s=j%2?1:-1;leaf(p[0],p[1],dir*.55+s*(.7+.25*q0()),13+7*q0(),q0())}leaf(...q[14],dir*.7,17,q0())};
    const cord=g.createLinearGradient(0,B.y>40?4:-90,0,B.y>40?62:-80);cord.addColorStop(0,'#cfc4ea00');cord.addColorStop(1,'#cfc4ea');for(const u of [.115,.875]){g.strokeStyle=cord;g.lineWidth=1.7;g.beginPath();g.moveTo(X(u),mid(u));g.lineTo(X(u)+(u<.5?9:-9),-2);g.stroke()}
    twig(.045,-1,54,5);twig(.33,-1,44,4);twig(.60,-1,58,6);twig(.80,-1,36,3);twig(.965,1,30,3);
    const path=()=>{g.beginPath();for(let j=0;j<=160;j++){const u=j/160*1.03-.015;g[j?'lineTo':'moveTo'](X(u),mid(u)-th(u))}for(let j=160;j>=0;j--){const u=j/160*1.03-.015;g.lineTo(X(u),mid(u)+th(u)*(.92+.05*Math.sin(u*70)))}g.closePath()};
    path();let q=g.createLinearGradient(0,62,0,90);q.addColorStop(0,'#b9a5cf');q.addColorStop(.32,'#846c98');q.addColorStop(.66,'#4e3b63');q.addColorStop(1,'#8d6a6c');g.fillStyle=q;g.fill();g.save();path();g.clip();
    for(let n=0;n<230;n++){const u=q0(),l=.012+.05*q0(),o=(q0()*2-1)*.86;g.strokeStyle=q0()<.55?`rgba(36,22,54,${.16+.3*q0()})`:`rgba(226,208,240,${.08+.2*q0()})`;g.lineWidth=.6+.8*q0();g.beginPath();for(let j=0;j<=6;j++){const v=u+l*j/6;g[j?'lineTo':'moveTo'](X(v),mid(v)+o*th(v)+Math.sin(v*90)*.5)}g.stroke()}
    for(const [u,o] of [[.21,.1],[.47,-.2],[.70,.25],[.91,0]]){const x=X(u),y=mid(u)+o*8;for(let k=4;k;k--){g.strokeStyle=k%2?'#35234ab0':'#a48fbc90';g.lineWidth=1;g.beginPath();g.ellipse(x,y,k*2.4,k*1.25,.12,0,TAU);g.stroke()}g.fillStyle='#2b1c3e';g.beginPath();g.ellipse(x,y,2.2,1.3,0,0,TAU);g.fill()}
    g.restore();for(const u of [.115,.875])for(let k=-2;k<=2;k++){g.strokeStyle=k%2?'#efe6ff':'#c0b2de';g.lineWidth=1.7;g.beginPath();g.moveTo(X(u)+k*2-1,mid(u)-th(u)-.8);g.quadraticCurveTo(X(u)+k*2+1.6,mid(u),X(u)+k*2,mid(u)+th(u)+.6);g.stroke()}
    for(let j=0;j<N;j++){const u=(cols[j]-B.x)/B.w,x=X(u);g.strokeStyle='#e9e3ffd9';g.lineWidth=1.1;for(const k of [-1.2,.6]){g.beginPath();g.moveTo(x+k-.6,mid(u)-th(u)-.5);g.quadraticCurveTo(x+k+1.2,mid(u),x+k*.4,mid(u)+th(u));g.stroke()}}
    wood=c;
  }
  // ---- the sky behind, once for each size; no star stands where the words are
  const words=(x,y,w,h)=>B.x>w*.2?x<B.x-10&&(y<h*.52||y>h*.80):y<B.y-6&&x<w*.8;
  function heaven(w,h){const [c,g]=sheet(w,h,1),q=seeded(77);g.globalCompositeOperation='lighter';for(let n=0;n<26;n++){const u=n/25,x=mix(B.x-w*.1,w*1.05,u),y=h*(.86-.62*u)+Math.sin(u*9)*h*.05;soft(g,x,y,w*.13,h*.17,n%3?'#6f63c8':'#a06ab0',.075)}for(let n=0;n<230;n++){const u=q(),e=q()+q()-1,x=mix(-w*.02,w*1.04,u),y=h*(.90-.66*u)+e*h*.42;if(words(x,y,w,h))continue;g.fillStyle=`rgba(224,226,255,${.10+.34*q()*q()})`;g.beginPath();g.arc(x,y,.35+.65*q(),0,TAU);g.fill()}back=c}
  // ---- the moon: paper over wire, a light inside, a little star in its arm
  function crescent(){
    const q0=seeded(9),L=R*1.62,[c,g]=sheet(L*2.6,L*2.6),m=L*1.3;g.translate(m,m);const out=()=>{g.beginPath();g.arc(0,0,L,PI*.30,PI*1.62);g.arc(L*.47,-L*.10,L*.80,PI*1.56,PI*.385,true);g.closePath()};
    out();let q=g.createRadialGradient(-L*.52,L*.02,L*.05,-L*.2,0,L*1.05);q.addColorStop(0,'#fffdf0');q.addColorStop(.42,'#ffeeb8');q.addColorStop(.8,'#f6cd74');q.addColorStop(1,'#dd9f4a');g.fillStyle=q;g.fill();g.save();out();g.clip();
    for(let n=0;n<70;n++){const a=PI*(.3+1.32*q0()),d=L*(.4+.6*q0()),x=Math.cos(a)*d,y=Math.sin(a)*d,s=L*(.10+.14*q0());g.fillStyle=q0()<.5?'#fffbe22e':'#c98b3a1c';g.beginPath();for(let k=0;k<6;k++)g[k?'lineTo':'moveTo'](x+Math.cos(k*TAU/6+q0()*.6)*s,y+Math.sin(k*TAU/6)*s*.7);g.fill()}
    for(const [x,y,s] of [[-.72,-.24,.125],[-.60,.30,.095],[-.36,-.70,.085],[-.42,.70,.07],[-.84,.10,.05]]){g.fillStyle='#c98a3a52';g.beginPath();g.ellipse(x*L,y*L,s*L,s*L*.92,0,0,TAU);g.fill();g.strokeStyle='#fffbe6b0';g.lineWidth=1.2;g.beginPath();g.arc(x*L+1,y*L+1,s*L,PI*.02,PI*.62);g.stroke();g.strokeStyle='#9a5f2255';g.beginPath();g.arc(x*L,y*L,s*L,PI*1.0,PI*1.6);g.stroke()}
    g.strokeStyle='#b9782f50';g.lineWidth=1;for(let k=1;k<7;k++){const a=PI*(.30+k*.19);g.beginPath();g.moveTo(Math.cos(a)*L,Math.sin(a)*L);g.quadraticCurveTo(Math.cos(a+.05)*L*.7,Math.sin(a+.05)*L*.7,Math.cos(a+.16)*L*.45,Math.sin(a+.16)*L*.45);g.stroke()}g.restore();
    out();q=g.createLinearGradient(-L,-L,L*.4,L);q.addColorStop(0,'#ffffffe6');q.addColorStop(.5,'#ffe9b0a0');q.addColorStop(1,'#a8641f99');g.strokeStyle=q;g.lineWidth=1.5;g.stroke();face={c,L,m};
  }
  // ---- one star: ten folds in front and ten behind, turned round its thread, lighter where a fold looks at the moon
  const tint=(lit,hot_)=>{const k=Math.round(clamp(lit)*8)+(hot_?20:0);if(!tints.has(k))tints.set(k,hot_?['#fffef2','#ffeaa6','#ffd27c','#f0a95c']:['#fffbe8','#ffe9b8','#dccbf2','#a497e2'].map((c,n)=>{const a=hex(c),b=hex(['#a79fd6','#8d85c4','#6e67a8','#575192'][n]);return'#'+a.map((v,i)=>Math.round(mix(b[i],v,.12+.88*k/8)).toString(16).padStart(2,'0')).join('')}));return tints.get(k)};
  const P=Array.from({length:10},(_,j)=>{const a=-PI/2+j*PI/5,d=j%2?.475:1;return[Math.cos(a)*d,Math.sin(a)*d]}),D=.44;
  function star(g,R,f,lit,hot_){
    const c=Math.cos(f),s=Math.sin(f),X=(x,z)=>(x*c+z*s)*R,Z=(x,z)=>-x*s+z*c,[c0,c1,c2,c3]=tint(lit,hot_),cx=X(0,Z(0,1)>0?D:-D),q=g.createRadialGradient(cx*.7,0,0,cx*.4,0,R);q.addColorStop(0,c0);q.addColorStop(.26,c1);q.addColorStop(.62,c2);q.addColorStop(1,c3);
    const holes=[],folds=[[],[]];g.lineJoin='round';
    for(const side of [-1,1]){const d=D*side,tip=X(0,d);
      for(let j=0;j<10;j++){const a=P[j],b=P[(j+1)%10],ax=a[0],ay=a[1],bx=b[0];   // The way this fold looks.
        const nx=D*(b[1]-ay),ny=D*(ax-bx),nz=side*(ax*b[1]-ay*bx),l=Math.hypot(nx,ny,nz),wz=(nz*c-nx*s)/l,wx=(nx*c+nz*s)/l,wy=ny/l;if(wz<=.015)continue;
        const x1=X(ax,0),x2=X(bx,0),y1=ay*R,y2=b[1]*R;g.beginPath();g.moveTo(tip,0);g.lineTo(x1,y1);g.lineTo(x2,y2);g.closePath();g.fillStyle=q;g.fill();
        const e=clamp(-.62*wx-.66*wy+.30*wz,-1,1);g.fillStyle=e>0?`rgba(255,255,255,${.34*e})`:`rgba(52,34,104,${-.46*e})`;g.fill();
        folds[j%2].push(tip,x1,y1);
        if(lit>.05)for(const [u,v] of [[.40,.30],[.58,.22],[.30,.52]]){const w=1-u-v;if(j%2===0)holes.push(tip*w+x1*u+x2*v,y1*u+y2*v);else holes.push(tip*w+x1*v+x2*u,y1*v+y2*u)}
      }}
    for(const [l,c,z] of [[folds[1],'rgba(70,48,130,.30)',.8],[folds[0],'rgba(255,255,255,.60)',1]]){g.strokeStyle=c;g.lineWidth=z;g.beginPath();for(let n=0;n<l.length;n+=3){g.moveTo(l[n],0);g.lineTo(l[n+1],l[n+2])}g.stroke()}
    g.fillStyle=`rgba(255,252,228,${.35+.6*lit})`;const h=R*.034;g.beginPath();for(let n=0;n<holes.length;n+=2){g.moveTo(holes[n]+h,holes[n+1]);g.arc(holes[n],holes[n+1],h,0,TAU)}g.fill();
  }
  function lay(w,h){
    B=S.box?.(w,h)||{x:0,y:0,w,h};const k=[w,h,B.x,B.y,B.w,B.h].join();if(k===key)return;const first=!W;key=k;W=w;H=h;const last_=S.last||1.7,one=B.w/(N-1+last_);cols=Array.from({length:N},(_,j)=>B.x+one*(j<N-1?j+.5:N-1+last_/2));R=clamp(one*.445,9,B.h*.085);by=B.y+Math.min(66,B.h*.16);branch();heaven(w,h);crescent();
    for(const [j,a] of it.entries()){const [x,y]=at(cols[j]);a.x=x+(first?18*(r()-.5):0);a.y=y+(first?B.h*.10:a.l);a.vx=a.vy=0}
  }
  const deep=()=>B.y+B.h-(S.foot??54)-R*1.3-by;
  return{get hot(){return hot},get held(){return held},
    hit(x,y){let best=-1,far=1e9;it.forEach((a,j)=>{const d=Math.hypot(a.x-x,a.y-y)-(j===N-1?R*.9:0);if(d<far){far=d;best=j}});return far<R*1.5?best:-1},
    column(x){return B&&x>=B.x?clamp(cols.findIndex((c,j)=>x<(j<N-1?(c+cols[j+1])/2:1e9)),0,N-1):-1},
    take(j,x,y){held=j;hand=[x,y]},drop(){if(held>=0){const a=it[held];a.vx=clamp(a.vx,-900,900);a.vy=clamp(a.vy,-900,900)}held=-1},
    point(x,y,on){if(!B)return;const X=x*W,Y=y*H;if(on&&last){const dx=clamp((X-last[0])*7,-210,210),dy=clamp((Y-last[1])*3,-90,90);it.forEach((a,j)=>{if(j===held)return;const d=Math.hypot(a.x-X,(a.y-Y)*.8)/(R*2.1);if(d<3){const k=Math.exp(-d*d);a.vx+=dx*k*.5;a.vy+=dy*k*.4;a.vf+=dx*k*.03}})}last=on?[X,Y]:null;hand=[X,Y];hot=on&&X>=B.x?this.column(X):-1},
    step(dt,t,w,h){
      lay(w,h);const most=deep();let turn=0;
      for(const [j,a] of it.entries()){const n=S.nights[j]||{hours:null},want=S.resting?.46+.25*Math.sin(j*2.1):long(n.hours),lit=n.hours==null||S.resting?0:clamp(.45+.55*n.hours/(S.goal||8)),on=j===held||hot===j||S.pick===j;
        a.l+=(most*want-a.l)*(1-Math.exp(-dt*2.6));a.lit+=(lit-a.lit)*(1-Math.exp(-dt*3));a.big+=((j===held?1.34:on?1.2:n.hours==null&&!S.resting?.62:1)-a.big)*(1-Math.exp(-dt*9));
        for(let k=0;k<3;k++){const q=dt/3,[ax,ay]=at(cols[j]);
          if(j===held){const far=a.l*1.22,dx=hand[0]-ax,dy=hand[1]-ay,d=Math.hypot(dx,dy)||1,m=Math.min(1,far/d),e=1-Math.exp(-q*20),ox=a.x,oy=a.y;a.x+=(ax+dx*m-a.x)*e;a.y+=(ay+dy*m-a.y)*e;a.vx=(a.x-ox)/q;a.vy=(a.y-oy)/q;turn+=(cols[j]-B.x-B.w/2)/B.w*Math.max(0,d-a.l)*.004*q}
          else{a.vx+=(20*Math.sin(t*.52+a.s)+9*Math.sin(t*1.21+a.s*2.3))*q;a.vy+=980*q;const f=Math.exp(-q*1.35);a.vx*=f;a.vy*=f;a.x+=a.vx*q;a.y+=a.vy*q;const dx=a.x-ax,dy=a.y-ay,d=Math.hypot(dx,dy)||1;if(d>a.l){const ux=dx/d,uy=dy/d,o=a.vx*ux+a.vy*uy;a.x-=ux*(d-a.l);a.y-=uy*(d-a.l);if(o>0){a.vx-=ux*o*1.12;a.vy-=uy*o*1.12}}}}
        a.vf+=(-a.f*2.4-a.vf*.75+.55*Math.sin(t*.37+a.s*3)+(j===held?a.vx*.02:a.vx*.006))*dt;a.f+=a.vf*dt;turn+=(cols[j]-B.x-B.w/2)/B.w*(j===held?0:a.vx*.00002)*dt}
      vt+=(-tilt*46-vt*3.2)*dt+turn*18;tilt=clamp(tilt+vt*dt,-.035,.035)},
    paint(g,w,h,t){
      g.drawImage(back,0,0,w,h);for(const [x,y,s,f] of sky){const o=.16+.66*s*Math.pow(.5+.5*Math.sin(t*(.5+s)+f),2),X=x*w,Y=y*h,q=.6+1.1*s;if(words(X,Y,w,h))continue;g.fillStyle=`rgba(236,236,255,${o})`;g.beginPath();g.arc(X,Y,q,0,TAU);g.fill();if(s>.86){g.strokeStyle=`rgba(236,236,255,${o*.55})`;g.lineWidth=.8;g.beginPath();g.moveTo(X-5,Y);g.lineTo(X+5,Y);g.moveTo(X,Y-5);g.lineTo(X,Y+5);g.stroke()}}
      // how long a night is meant to be
      if(!S.resting&&S.goal){const y=by+deep()*long(S.goal)+R*.2;g.fillStyle='rgba(206,210,242,.42)';for(let x=B.x+4;x<B.x+B.w;x+=9){g.fillRect(x,y,2.4,1.2)}g.fillStyle='#ced2f2';g.font='13px "Segoe UI Variable Text","Segoe UI",sans-serif';g.textAlign='right';g.fillText(`${+S.goal.toFixed(1)} h`,B.x+B.w,(S.nights[N-1]?.hours??0)>S.goal?y-10:y+18)}
      g.globalCompositeOperation='lighter';for(const [j,a] of it.entries()){if(a.lit<.03)continue;const m=j===N-1,q=R*(m?6.2:3.7)*a.big,k=a.lit*(.93+.07*Math.sin(t*2.1+a.s*4));g.globalAlpha=k*(m?.62:hot===j||S.pick===j||held===j?.85:.56);g.drawImage(glow(m||hot===j||S.pick===j||held===j?'#ffd98a':'#c9b2ff'),a.x-q,a.y-q,2*q,2*q)}g.globalAlpha=1;g.globalCompositeOperation='source-over';
      for(const [j,a] of it.entries()){const [x,y]=at(cols[j]),d=Math.hypot(a.x-x,a.y-y),slack=Math.max(0,a.l-d),m=(a.x+x)/2+slack*.35*(j%2?1:-1)+a.vx*.012,on=j===held||S.pick===j,top=j===N-1&&!S.resting&&S.nights[j]?.hours!=null?R*1.55:R*a.big*.98,ux=(a.x-x)/(d||1),uy=(a.y-y)/(d||1);g.strokeStyle=on?'rgba(255,238,196,.95)':'rgba(222,224,255,.62)';g.lineWidth=on?1.5:1.1;g.beginPath();g.moveTo(x,y+3);g.quadraticCurveTo(m,(a.y+y)/2+slack*.5,a.x-ux*top,a.y-uy*top);g.stroke()}
      g.save();g.translate(B.x+B.w/2,by);g.rotate(Math.atan(tilt));g.drawImage(wood,-B.w/2-30,-75,B.w+60,150);g.restore();
      const order=[...it.keys()].sort((a,b)=>it[a].big-it[b].big);
      for(const j of order){const a=it[j],[x,y]=at(cols[j]),n=S.nights[j]||{},lean=Math.atan2(a.x-x,Math.max(8,a.y-y));g.save();g.translate(a.x,a.y);g.rotate(-lean);
        if(j===N-1&&n.hours!=null&&!S.resting){const k=face.c.width/2,q=.9+.1*Math.cos(a.f);g.save();g.rotate(-.10+.05*a.f);g.scale(q*(.92+.08*a.big),.92+.08*a.big);g.drawImage(face.c,-face.m,-face.m,k,k);g.strokeStyle='rgba(255,240,205,.8)';g.lineWidth=.9;const sx=face.L*.36,sy=-face.L*.10,sw=Math.sin(t*1.1+a.s)*.10-lean*.6;g.translate(sx*.55,-face.L*.80);g.rotate(sw);g.beginPath();g.moveTo(0,0);g.lineTo(0,face.L*.52);g.stroke();g.translate(0,face.L*.72);star(g,R*.42,a.f*1.6+.3,1,true);g.restore()}
        else{const q=R*a.big;g.fillStyle='rgba(240,232,255,.9)';g.beginPath();g.arc(0,-q*1.02,1.8,0,TAU);g.fill();star(g,q,a.f,S.resting?.16:a.lit,(hot===j||S.pick===j||held===j)&&a.lit>.1)}
        g.restore()}
    }};
}
