import {PI,TAU,mix,clamp,seeded,blend,soft} from './draw.js';
const LID=['#f3a24f','#4fb3a2','#6f93e6','#ea7f9c','#a283da','#8fbf5a'];
/** A box with one lid for each part of the day. Closed: it is still to come and lies inside. Open: it was taken.
    S.parts: how many, S.taken: a number whose bits say which, S.foot: room for the names below, S.box(w,h) -> {x,y,w,h}. places() -> [[x, width]] for the buttons above it. */
export function pillbox(S){
  const r=seeded(17),A=.62,C=.785,all=[];let B=null,U=100,D=100,cx=0,base=0,n=0,W=0,T=0,hot=-1,jog=0,vj=0,idle=0,key='',first=true;
  const make=j=>({a:0,v:0,open:false,p:{x:0,y:0,vy:0,vx:0,s:0,o:1,on:true,t:0},wait:0,s:r()*TAU,k:j%3});
  // x to the right, y up, z towards the eye; seen from a little above
  const P=(x,y,z)=>{const q=1+z*.00055;return[cx+x*q,base-(y*C-z*A)*q]};
  function lay(w,h){B=S.box?.(w,h)||{x:0,y:0,w,h};n=clamp(S.parts||1,1,6);const k=[w,h,B.x,B.y,B.w,B.h,n,S.foot].join();if(k===key)return;key=k;W=w;T=h;idle=0;while(all.length<n)all.push(make(all.length));all.length=n;U=Math.min((B.h-14-(S.foot||0))/2.02,(B.w-24)/(n<2?1.5:n+.16),150);D=U*.98;cx=B.x+B.w/2;base=B.y+B.h-10-(S.foot||0)-D*A*.5}
  const wide=()=>n<2?U*1.45:U,left=j=>(j-n/2)*wide();
  /** A shape through these points with soft corners. */
  const round=(g,p,e)=>{g.beginPath();for(let j=0;j<p.length;j++){const a=p[(j+p.length-1)%p.length],b=p[j],c=p[(j+1)%p.length],la=Math.hypot(a[0]-b[0],a[1]-b[1])||1,lc=Math.hypot(c[0]-b[0],c[1]-b[1])||1,ea=Math.min(e,la/2),ec=Math.min(e,lc/2),x=[b[0]+(a[0]-b[0])/la*ea,b[1]+(a[1]-b[1])/la*ea],y=[b[0]+(c[0]-b[0])/lc*ec,b[1]+(c[1]-b[1])/lc*ec];g[j?'lineTo':'moveTo'](...x);g.quadraticCurveTo(b[0],b[1],...y)}g.closePath()};
  // ---- what lies inside: a tablet, a capsule, a drop of oil
  function pill(g,k,R,a,o){g.save();g.globalAlpha=o;g.rotate(a);let q;
    if(k===0){g.fillStyle='#b9c3cf';g.beginPath();g.ellipse(0,R*.20,R*.78,R*.60,0,0,TAU);g.fill();q=g.createLinearGradient(-R*.6,-R*.6,R*.6,R*.6);q.addColorStop(0,'#ffffff');q.addColorStop(1,'#dfe6ee');g.fillStyle=q;g.beginPath();g.ellipse(0,-R*.02,R*.78,R*.58,0,0,TAU);g.fill();g.strokeStyle='#a8b4c2';g.lineWidth=R*.07;g.beginPath();g.moveTo(-R*.66,-R*.06);g.lineTo(R*.66,-R*.02);g.stroke();g.strokeStyle='#ffffff';g.lineWidth=R*.05;g.beginPath();g.moveTo(-R*.64,R*.02);g.lineTo(R*.64,R*.06);g.stroke()}
    else if(k===1){g.rotate(-.32);const H=R*.40,l=R*1.02;for(const [s,c0,c1] of [[1,'#fff7e8','#d8c3a0'],[-1,'#ff8a6a','#b93a26']]){q=g.createLinearGradient(0,-H,0,H);q.addColorStop(0,blend(c0,'#ffffff',.4));q.addColorStop(.45,c0);q.addColorStop(1,c1);g.fillStyle=q;g.beginPath();g.moveTo(0,-H);g.lineTo(s*(l-H),-H);g.arc(s*(l-H),0,H,-PI/2,PI/2,s<0);g.lineTo(0,H);g.closePath();g.fill()}g.fillStyle='#8e2a1a55';g.fillRect(-R*.06,-H,R*.06,2*H);g.strokeStyle='rgba(255,255,255,.85)';g.lineWidth=R*.09;g.lineCap='round';g.beginPath();g.moveTo(-l*.72,-H*.48);g.lineTo(l*.62,-H*.48);g.stroke()}
    else{q=g.createRadialGradient(-R*.24,-R*.22,R*.05,0,0,R*.95);q.addColorStop(0,'#fff0b0');q.addColorStop(.35,'#f9be45');q.addColorStop(.8,'#dd8a1b');q.addColorStop(1,'#b0610f');g.fillStyle=q;g.beginPath();g.ellipse(0,0,R*.92,R*.56,.12,0,TAU);g.fill();g.fillStyle='rgba(255,236,170,.55)';g.beginPath();g.ellipse(R*.22,R*.22,R*.42,R*.16,.12,0,TAU);g.fill();g.fillStyle='rgba(255,255,255,.88)';g.beginPath();g.ellipse(-R*.36,-R*.22,R*.22,R*.09,-.35,0,TAU);g.fill()}
    g.restore()}
  return{places(){return B?all.map((_,j)=>[cx+left(j),wide()]):[]},get hot(){return hot},
    point(x,y,on){if(!B)return;const X=x*W;hot=on&&y*T>B.y?all.findIndex((_,j)=>X>=cx+left(j)&&X<cx+left(j)+wide()):-1;idle=0},
    step(dt,t,w,h){
      lay(w,h);let busy=hot>=0;
      for(const [j,a] of all.entries()){const taken=!!((S.taken||0)>>j&1),p=a.p;if(first){a.open=taken;a.a=taken?1.92:0;p.on=!taken;p.o=taken?0:1}
        if(taken!==a.open){a.open=taken;a.t=0;idle=0;if(taken){a.wait=0;vj+=.8}else{p.on=true;p.o=1;p.y=U*1.5;p.vy=0;p.vx=0;p.x=0;p.s=0;a.wait=.62}}
        a.t=(a.t||0)+dt;a.wait=Math.max(0,a.wait-dt);const want=a.open||a.wait>0?1.92:hot===j?.24:0;a.v+=((want-a.a)*150-a.v*(want>1?11:15))*dt;a.a+=a.v*dt;if(a.a<0){a.a=0;if(a.v<-1.2){vj+=.25}a.v*=-.28}
        if(a.open&&p.on&&a.t>.20){if(p.t===0){p.vy=U*6.6;p.vx=(j-(n-1)/2)*U*.10;p.t=1}p.vy-=U*13*dt;p.y+=p.vy*dt;p.x+=p.vx*dt;p.s+=5.5*dt;if(p.vy<U*1.7)p.o=Math.max(0,p.o-dt*4.6);if(p.o<=0){p.on=false;p.t=0;p.y=0}}
        else if(!a.open&&p.on){p.vy-=U*15*dt;p.y+=p.vy*dt;p.s*=Math.exp(-dt*6);if(p.y<0){p.y=0;p.vy=p.vy<-U*.8?-p.vy*.30:0}p.t=0}
        if(Math.abs(a.v)>.004||Math.abs(want-a.a)>.003||a.open&&p.on||p.y>.2)busy=true}
      first=false;vj+=(-jog*190-vj*12)*dt;jog+=vj*dt;if(Math.abs(vj)>.002||Math.abs(jog)>.0005)busy=true;idle=busy?0:idle+dt},
    quiet:()=>idle>.4,
    paint(g,w,h,t){
      const H=U*.60,X0=left(0),X1=left(n-1)+wide(),W2=(X1-X0)/2,z0=-D/2,z1=D/2,wall=U*.055;soft(g,cx+U*.06,base+D*A*.5+3,W2*1.24+U*.1,U*.20,'#20344a',S.night?.55:.40);g.save();g.translate(cx,base);g.scale(1+jog*.02,1-jog*.05);g.translate(-cx,-base);
      const lid=(j,a)=>{const x0=left(j)+wall*.55,x1=left(j)+wide()-wall*.55,R=D*1.0,th=a.a,q=u=>[u*R*Math.cos(th),u*R*Math.sin(th)],at=(x,u,up=0)=>{const [z,y]=q(u);return P(x,H+y+up*Math.cos(th)+1,z0+z-up*Math.sin(th))},c=LID[j%6],inner=th>PI*.42;
        const e=U*.10,edge=U*.06,lo=[at(x0,0),at(x1,0),at(x1,1),at(x0,1)],hi=[at(x0,0,edge),at(x1,0,edge),at(x1,1,edge),at(x0,1,edge)];
        // the rim that gives the lid its thickness, the clear plate, and the tongue one lifts it by
        const tb=x=>at(x,1.10,edge*.4),m=(x0+x1)/2,tw=U*.13;round(g,[at(m-tw,.97,edge*.4),at(m+tw,.97,edge*.4),tb(m+tw*.8),tb(m-tw*.8)],U*.04);g.fillStyle=blend(c,'#3a2440',.18,.95);g.fill();
        round(g,lo,e);g.fillStyle=blend(c,'#2b2140',.22,.62);g.fill();round(g,hi,e);const [ax,ay]=hi[0],[bx,by]=hi[2],l=g.createLinearGradient(ax,ay,bx,by);l.addColorStop(0,blend(c,'#ffffff',inner?.22:.50,.74));l.addColorStop(.5,blend(c,'#ffffff',.08,.70));l.addColorStop(1,blend(c,'#3a2140',.12,.80));g.fillStyle=l;g.fill();g.strokeStyle=blend(c,'#ffffff',.62,.95);g.lineWidth=1.6;g.stroke();
        const p=(u,v)=>at(mix(x0,x1,u),v,edge);round(g,[p(.13,.14),p(.87,.14),p(.87,.86),p(.13,.86)],e*.7);g.strokeStyle='rgba(255,255,255,.34)';g.lineWidth=1.2;g.stroke();g.fillStyle='rgba(255,255,255,.12)';g.fill();
        g.fillStyle='rgba(255,255,255,.50)';round(g,[p(.18,.20),p(.42,.20),p(.27,.80),p(.18,.80)],e*.5);g.fill();g.fillStyle='rgba(255,255,255,.26)';round(g,[p(.50,.20),p(.56,.20),p(.41,.80),p(.35,.80)],e*.3);g.fill()};
      for(const [j,a] of all.entries())if(a.a>PI*.42)lid(j,a);
      // the box: frosted, with a hinge along its back
      const top=[P(X0,H,z0),P(X1,H,z0),P(X1,H,z1),P(X0,H,z1)],front=[P(X0,H,z1),P(X1,H,z1),P(X1-U*.03,0,z1),P(X0+U*.03,0,z1)];let q=g.createLinearGradient(0,top[0][1],0,top[2][1]);q.addColorStop(0,'#e3ebf2');q.addColorStop(1,'#ffffff');round(g,[top[0],top[1],front[1],front[2],front[3],front[0]],U*.11);g.fillStyle='#dbe5ee';g.fill();round(g,top,U*.10);g.fillStyle=q;g.fill();
      for(const [j,a] of all.entries()){const x0=left(j)+wall,x1=left(j)+wide()-wall,o=[P(x0,H,z0+wall),P(x1,H,z0+wall),P(x1,H,z1-wall),P(x0,H,z1-wall)],c=LID[j%6],fy=P(0,U*.05,z0+wall)[1];
        g.save();round(g,o,U*.08);g.clip();q=g.createLinearGradient(0,o[0][1],0,fy);q.addColorStop(0,blend('#f4f8fb',c,.10));q.addColorStop(1,blend('#c3d0dc',c,.16));g.fillStyle=q;g.fillRect(x0+cx-U,o[0][1]-4,wide()+2*U,U*2);
        const f0=P(x0+U*.05,U*.05,z0+wall),f1=P(x1-U*.05,U*.05,z0+wall),f2=P(x1-U*.02,U*.05,z1),f3=P(x0+U*.02,U*.05,z1);q=g.createLinearGradient(0,f0[1],0,o[2][1]);q.addColorStop(0,blend('#b9c7d4',c,.16));q.addColorStop(1,blend('#dbe4ec',c,.10));g.fillStyle=q;g.beginPath();g.moveTo(...f0);g.lineTo(...f1);g.lineTo(...f2);g.lineTo(...f3);g.fill();
        g.fillStyle='rgba(60,84,108,.20)';g.beginPath();g.moveTo(...o[0]);g.lineTo(...f0);g.lineTo(...f3);g.lineTo(o[0][0],o[2][1]+U);g.fill();g.fillStyle='rgba(255,255,255,.34)';g.beginPath();g.moveTo(...o[1]);g.lineTo(...f1);g.lineTo(...f2);g.lineTo(o[1][0],o[2][1]+U);g.fill();
        const p=a.p,[mx,my]=P(left(j)+wide()/2,U*.12,z1*.02);if(p.on&&p.y<U*.55){soft(g,mx+U*.03,my+U*.13,U*.36,U*.13,'#2c4258',.42*(1-p.y/U));for(const [dx,dy,k,s] of n<2?[[-.38,.04,0,1],[.36,.02,2,1],[0,-.02,1,1]]:[[0,0,a.k,1.12]]){g.save();g.translate(mx+dx*U,my+dy*U-p.y*C);pill(g,k,U*.255*s,p.s+dx,p.o);g.restore()}}
        g.restore();round(g,o,U*.08);g.strokeStyle='#ffffff';g.lineWidth=2.4;g.stroke();g.strokeStyle='rgba(70,96,122,.30)';g.lineWidth=.9;g.stroke()}
      round(g,front,U*.07);q=g.createLinearGradient(0,front[0][1],0,front[2][1]);q.addColorStop(0,'#fbfdff');q.addColorStop(.35,'#e6eef5');q.addColorStop(1,'#b3c3d2');g.fillStyle=q;g.fill();g.save();g.clip();
      for(const [j,a] of all.entries()){const c=LID[j%6],[ax,ay]=P(left(j)+wide()/2,H*.5,z1);if(a.p.on&&!a.open)soft(g,ax,ay+U*.02,U*.30,U*.17,a.k===0?'#8fa3b6':a.k===1?'#d8654c':'#e8a436',.13);soft(g,ax,ay-H*.34,U*.42,U*.13,c,.18);if(j){const u=P(left(j),H,z1),v=P(left(j),0,z1);g.strokeStyle='rgba(84,108,132,.42)';g.lineWidth=1.4;g.beginPath();g.moveTo(...u);g.lineTo(...v);g.stroke();g.strokeStyle='rgba(255,255,255,.85)';g.lineWidth=1.2;g.beginPath();g.moveTo(u[0]+1.6,u[1]);g.lineTo(v[0]+1.6,v[1]);g.stroke()}}
      g.fillStyle='rgba(255,255,255,.75)';g.fillRect(front[0][0],front[0][1]+2,2*W2+20,2.2);q=g.createLinearGradient(front[0][0],0,front[1][0],0);q.addColorStop(0,'rgba(255,255,255,.65)');q.addColorStop(.10,'rgba(255,255,255,0)');q.addColorStop(.9,'rgba(70,96,122,0)');q.addColorStop(1,'rgba(70,96,122,.22)');g.fillStyle=q;g.fillRect(front[0][0],front[0][1],2*W2+20,U);g.restore();
      for(const [j] of all.entries()){const [x,y]=P(left(j)+wide()/2,H*.90,z1);g.fillStyle='rgba(76,100,124,.28)';g.beginPath();g.roundRect(x-U*.10,y-1,U*.20,U*.05,U*.025);g.fill()}
      for(let j=0;j<n;j++){const y=P(0,H+2,z0)[1];for(const u of [.26,.74]){const x=P(left(j)+wide()*u,H,z0)[0];q=g.createLinearGradient(0,y-4,0,y+4);q.addColorStop(0,'#ffffff');q.addColorStop(1,'#9fb1c2');g.fillStyle=q;g.beginPath();g.roundRect(x-U*.10,y-3.4,U*.20,6.8,3.2);g.fill()}}
      for(const [j,a] of all.entries())if(a.a<=PI*.42)lid(j,a);
      for(const [j,a] of all.entries()){const p=a.p;if(p.on&&p.y>=U*.55){const [mx,my]=P(left(j)+wide()/2,U*.12,z1*.02);for(const [dx,k] of n<2?[[-.38,0],[.36,2],[0,1]]:[[0,a.k]]){g.save();g.translate(mx+dx*U+p.x,my-p.y*C);pill(g,k,U*.285,p.s+dx,p.o);g.restore()}}}
      g.restore();if(S.night){g.save();g.globalCompositeOperation='source-atop';g.fillStyle='rgba(16,26,46,.14)';g.fillRect(0,0,w,h);g.restore()}
    }};
}
