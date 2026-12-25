// The dandelion of the calm page and the evening it stands in. Every parachute has its own hairs, its own small spring and its own way through the air.
import {PI,TAU,mix,clamp,smooth,seeded,hex,rgb,blend,blendHex,soft} from './draw.js';
const sheet=(w,h,z=1)=>{const c=document.createElement('canvas');c.width=Math.max(1,Math.ceil(w*z));c.height=Math.max(1,Math.ceil(h*z));const g=c.getContext('2d');g.scale(z,z);return[c,g]};
const FLAT=9,EVENING=['#fffaf0','#ffe6c4','#e9bfb4'],NIGHT=['#f6f9ff','#cfdafb','#93a2d6'];

// ---- one parachute: a ring of fine hairs on a short hub, seen at an angle (0 from the front, 1 from its edge)
function parachute(R,flat,colour,seed,z){
  const side=R*2.5,[c,g]=sheet(side,side,z),r=seeded(seed),a=flat*PI/2,sin=Math.sin(a),cos=Math.cos(a),H=Math.round(clamp(R*.72,26,52)*mix(1,.82,flat)),[cr,cg,cb]=hex(colour),ink=o=>`rgba(${cr},${cg},${cb},${o})`;
  g.translate(side/2,side/2);g.lineCap='round';g.globalCompositeOperation='lighter';
  const q=g.createRadialGradient(0,0,0,0,0,R);q.addColorStop(0,ink(.16));q.addColorStop(.22,ink(.035));q.addColorStop(.8,ink(.018));q.addColorStop(1,ink(0));g.save();g.scale(Math.max(.16,cos),1);g.fillStyle=q;g.beginPath();g.arc(0,0,R,0,TAU);g.fill();g.restore();
  for(let n=0;n<H;n++){
    const f=(n+.75*(r()-.5))*TAU/H,l=R*(.80+.22*r()),up=mix(.34,.60,flat)+mix(.34,.92,flat)*(r()-.5),at=u=>{const s=Math.sin(u*PI*.5)*.96,c1=up*(.35*u+.65*u*u);return[l*(c1*sin+s*cos*Math.cos(f)),l*s*Math.sin(f)]},near=.62+.38*Math.cos(f)*sin,[x1,y1]=at(.5),[x2,y2]=at(1),o=((.44+.40*r())*near+.08)*mix(1,.80,flat);
    g.strokeStyle=ink(o);g.lineWidth=.92;g.beginPath();g.moveTo(0,0);g.lineTo(x1,y1);g.stroke();g.lineWidth=.62;g.strokeStyle=ink(o*.92);g.beginPath();g.moveTo(x1,y1);g.lineTo(x2,y2);g.stroke();
    if(R>26){g.lineWidth=.45;g.strokeStyle=ink(o*.42);g.beginPath();for(const u of [.42,.6,.76,.9]){const [x,y]=at(u),d=Math.atan2(y2-y1,x2-x1),k=R*.05*(1.1-u*.5);for(const s of [-1,1]){g.moveTo(x,y);g.lineTo(x+k*Math.cos(d+s*.7),y+k*Math.sin(d+s*.7))}}g.stroke()}
  }
  g.fillStyle=ink(.85);g.beginPath();g.arc(0,0,Math.max(.8,R*.030),0,TAU);g.fill();return{c,side};
}

// ---- the evening behind it: calm ground at the side of the words, low light and a meadow out of focus at the other
/** Paints once. dark: the same place at night, under a moon. at: {x, y, R, wide} as place() says. */
export function evening(g,w,h,at,dark=false){
  const r=seeded(dark?5:4),{x,y,R,wide}=at,C=dark?{top:'#0d1433',mid:'#1b2450',low:'#2f3a72',edge:'#46538f',ground:['#1a2247','#0c1229'],side:'#10173a',light:'#b9c8ff',far:'#27315f',near:'#0c122b',rim:'#7f92d8'}:{top:'#33407a',mid:'#6d5c97',low:'#d98a86',edge:'#f6bd84',ground:['#7a5170','#2c2850'],side:'#343670',light:'#ffd69a',far:'#96657f',near:'#372e56',rim:'#ffc988'},hy=h*(wide?.80:.90);
  let q=g.createLinearGradient(0,0,0,hy);q.addColorStop(0,C.top);q.addColorStop(.42,C.mid);q.addColorStop(.86,C.low);q.addColorStop(1,C.edge);g.fillStyle=q;g.fillRect(0,0,w,h);
  if(dark)for(let n=0;n<130;n++){const a=r(),b=r()*.72;g.fillStyle=`rgba(226,233,255,${.10+.5*r()*r()})`;g.beginPath();g.arc(a*w,b*h,.5+.8*r(),0,TAU);g.fill()}
  const sx=x+R*(wide?.78:.5),sy=y+R*(dark?-.6:.78);soft(g,sx,sy,h*.95,h*.80,C.light,dark?.26:.50);soft(g,sx,sy,R*1.35,R*1.35,dark?'#dfe7ff':'#ffe3b0',dark?.22:.42);
  // Far trees and the meadow, as an eye sees them that looks at something near
  g.save();g.filter=`blur(${(h*.016).toFixed(1)}px)`;g.fillStyle=C.far;g.beginPath();g.moveTo(-40,h+40);for(let n=0;n<=40;n++){const u=n/40;g.lineTo(-40+u*(w+80),hy-h*(.030+.035*Math.sin(u*9+1)+.030*Math.sin(u*23)+.02*r()))}g.lineTo(w+40,h+40);g.fill();
  q=g.createLinearGradient(0,hy-h*.02,0,h);q.addColorStop(0,C.ground[0]);q.addColorStop(1,C.ground[1]);g.fillStyle=q;g.beginPath();g.moveTo(-40,h+40);for(let n=0;n<=30;n++){const u=n/30;g.lineTo(-40+u*(w+80),hy+h*(.018*Math.sin(u*7)+.012*r()))}g.lineTo(w+40,h+40);g.fill();g.restore();
  // Light caught by leaves far away: round, because the eye is not on it
  for(let n=0;n<30;n++){const X=sx+(r()+r()-1)*w*.36,Y=hy+h*(-.10+.21*r()),k=h*(.008+.026*r()*r()),o=(dark?.055:.13)*(.4+r())*clamp(1.15-1.6*Math.abs(X-sx)/w);if(X<w*(wide?.5:.04))continue;const q=g.createRadialGradient(X,Y,0,X,Y,k);q.addColorStop(0,blend(C.light,'#ffffff',.2,o*.75));q.addColorStop(.82,blend(C.light,'#ffffff',.35,o));q.addColorStop(1,blend(C.light,'#ffffff',.35,0));g.fillStyle=q;g.beginPath();g.arc(X,Y,k,0,TAU);g.fill()}
  g.save();g.lineCap='round';for(const [blur,count,tall,o] of [[h*.012,70,.16,.75],[h*.005,64,.20,.95],[h*.0022,26,.15,1]]){g.filter=`blur(${blur.toFixed(1)}px)`;for(let n=0;n<count;n++){const X=mix(-.02,1.02,r())*w,left=wide?smooth((X/w-.34)/.3):1,H=h*tall*(.35+.75*r())*(.35+.65*left),b=(r()-.5)*H*.8,Y=h+6,lit=clamp(1-Math.abs(X-sx)/(w*.34));g.strokeStyle=blend(C.near,C.rim,lit*lit*.75*r()*r(),o);g.lineWidth=h*(.004+.004*r());g.beginPath();g.moveTo(X,Y);g.quadraticCurveTo(X+b*.2,Y-H*.6,X+b,Y-H);g.stroke()}}g.restore();
  // The side of the words is one quiet colour
  q=wide?g.createLinearGradient(0,0,w*.68,0):g.createLinearGradient(0,0,0,h*.70);const s=hex(C.side);q.addColorStop(0,rgb(s,.97));q.addColorStop(.58,rgb(s,.93));q.addColorStop(.72,rgb(s,.68));q.addColorStop(.87,rgb(s,.24));q.addColorStop(1,rgb(s,0));g.fillStyle=q;g.fillRect(0,0,w,h);
  // A breath of grain, so that the long gradients show no steps
  const n=128,c=document.createElement('canvas');c.width=c.height=n;const G=c.getContext('2d'),im=G.createImageData(n,n);for(let i=0;i<im.data.length;i+=4){const v=r()<.5?0:255;im.data[i]=im.data[i+1]=im.data[i+2]=v;im.data[i+3]=1+4*r()}G.putImageData(im,0,0);g.save();const z=g.getTransform().a;g.setTransform(1,0,0,1,0,0);g.fillStyle=g.createPattern(c,'repeat');g.fillRect(0,0,w*z,h*z);g.restore();
}

/** Where the flower stands in a card of this size: beside the words when there is room, below them when there is not. */
export const place=(w,h)=>w>=820?{x:w*.685,y:h*.435,R:Math.min(h*.30,w*.205),wide:true}:{x:w*.5,y:h-Math.min(h*.265,w*.62),R:Math.min(h*.16,w*.30),wide:false};

/** The dandelion. open: 0 to 1, how far it has unfolded. lean: -1 to 1, to which side it bends. dusk: 0 evening to 1 night. let(n): so many parachutes go with the wind.
    S.wind() is the wind of the planner, 0 to 1; S.night whether the page is dark; S.sink 0 to 1: how far the light has gone down. */
export function field(S={}){
  const r=seeded(41),N=205,all=[],fly=[],motes=[],kit=new Map;let open=.7,want=null,lean=0,leanTo=0,tall=0,tallTo=0,dusk=S.night?1:0,duskTo=null,sway=0,sv=0,dip=0,dv=0,turn=0,last=null,push=[0,0,0,0],z=1,box=null,size=0,few=null,glow=0;
  for(let n=0;n<N;n++){const y=1-2*(n+.5)/N;if(y>.93)continue;const s=Math.sqrt(1-y*y),a=n*2.399963+.25*(r()-.5);all.push({x:Math.cos(a)*s,y:y+.03*(r()-.5),z:Math.sin(a)*s,l:.965+.06*r(),d:.90+.2*r(),k:n%3,q:.12+.76*r(),s:r()*TAU,grow:1,wait:0,go:0,ox:0,oy:0,vx:0,vy:0,at:null})}
  all.sort((a,b)=>a.z-b.z);for(let n=0;n<26;n++)motes.push({x:r(),y:r(),s:.6+1.5*r(),p:r()*TAU});
  const sprite=(R,flat,tone,k,night)=>{const f=Math.round(clamp(flat)*(FLAT-1)),key=`${f}|${tone}|${k}|${night?1:0}|${R}|${z}`;let v=kit.get(key);if(!v)kit.set(key,v=parachute(R,f/(FLAT-1),(night?NIGHT:EVENING)[tone],7+k*31+f*3,z));return v};
  /** The others stand farther away or nearer than the eye looks: made once, soft at every edge. */
  function others(h,night){
    const make=(R,blur)=>{const side=R*3.2,[c,g]=sheet(side,side,Math.min(1,z)),q=seeded(R|0);g.translate(side/2,side/2);const [a,b]=night?NIGHT:EVENING;soft(g,0,0,R*1.25,R*1.25,b,.60);g.lineWidth=Math.max(1,R*.018);for(let n=0;n<330;n++){const e=n*2.399963+.2*q(),s=Math.sqrt((n+.5)/330),l=R*(.14+.84*s+.04*q());g.strokeStyle=blend(a,b,q(),.10+.26*s);g.beginPath();g.moveTo(Math.cos(e)*l*.55,Math.sin(e)*l*.55);g.lineTo(Math.cos(e)*l,Math.sin(e)*l);g.stroke();const x=Math.cos(e)*l,y=Math.sin(e)*l;for(let j=-3;j<=3;j++){const d=e+j*.42;g.beginPath();g.moveTo(x,y);g.lineTo(x+Math.cos(d)*R*.16,y+Math.sin(d)*R*.16);g.stroke()}}soft(g,0,0,R*.24,R*.24,night?'#4a5284':'#8a5a42',.62);const [C,G]=sheet(side,side,Math.min(1,z));G.filter=`blur(${blur}px)`;G.drawImage(c,0,0,side,side);return{c:C,side,R}};
    return[make(h*.050,h*.0052),make(h*.074,h*.0080),make(h*.120,h*.017)];
  }
  const drop=a=>{fly.push({x:a.at[0],y:a.at[1],k:a.at[2],vx:14+10*r(),vy:-14-10*r(),a:a.at[3],w:(r()-.5)*2,z:1,vz:(r()-.42)*.075,s:r()*TAU,t:0,sort:a.k,q:a.q,far:0});a.grow=a.go=0;a.wait=5+9*r()};
  return{
    get open(){return open},set open(v){want=v},get lean(){return lean},set lean(v){leanTo=clamp(v,-1,1)},/** 0 to 1: how far it stretches upwards. */get tall(){return tall},set tall(v){tallTo=clamp(v,-1,1)},get dusk(){return dusk},set dusk(v){duskTo=v},get flying(){return fly.length},get bare(){return all.filter(a=>a.grow<.5).length},
    /** Gives it back to itself: it breathes a little on its own. */
    rest(){want=null;leanTo=tallTo=0;duskTo=null},/** Day or night at once, for a page that opens. */here(){dusk=S.night?1:0},
    /** n of them let go one after the other, the ripe ones at the side the wind goes to first. slow: one that takes its time, to be followed with the eyes. */
    let(n=1,slow=false){const ready=all.filter(a=>a.grow>.97&&!a.go&&a.at&&a.z>-.35).map(a=>[a,a.x*.7-a.y*.45+.4*a.z+.9*r()]).sort((a,b)=>b[1]-a[1]);let late=0;for(const [a] of ready.slice(0,n)){if(late)a.go=late;else drop(a);late+=.08+.30*r();if(slow)Object.assign(fly.at(-1),{far:1,vz:-.018})}return Math.min(n,ready.length)},
    point(x,y,on){if(on&&box){const X=x*box.w,Y=y*box.h;if(last){const dx=clamp((X-last[0])/box.R,-.6,.6),dy=clamp((Y-last[1])/box.R,-.6,.6);push=[X,Y,clamp(push[2]+dx*9,-9,9),clamp(push[3]+dy*9,-9,9)]}last=[X,Y]}else last=null},
    step(dt,t,w,h){
      const p=(S.place||place)(w,h),wind=S.wind?S.wind():.12+.1*Math.sin(t*.31)+.08*Math.sin(t*.83+1);box={...p,w,h};const own=.72+.16*Math.sin(t*TAU/9);
      open+=((want??own)-open)*(1-Math.exp(-dt*(want==null?1.6:7)));dusk+=((duskTo??(S.night?1:0))-dusk)*(1-Math.exp(-dt*.9));lean+=(leanTo-lean)*(1-Math.exp(-dt*2.2));tall+=(tallTo-tall)*(1-Math.exp(-dt*1.6));glow+=((S.sink??0)-glow)*(1-Math.exp(-dt*1.2));
      // The stem is one long spring: the wind bends it, the pointer pushes it, and it comes back in slow swings
      const air=wind*.55+.05*Math.sin(t*.7)+.03*Math.sin(t*1.9+1),near=last?Math.exp(-(((last[0]-p.x)**2+(last[1]-p.y)**2)/(p.R*1.5)**2)):0;sv+=((air*.42+lean*1.5+push[2]*near*.22-sway)*13-sv*1.9)*dt;sway+=sv*dt;dv+=((-.10*open+push[3]*near*.05-dip)*17-dv*2.6)*dt;dip+=dv*dt;turn+=(.26*Math.sin(t*.13)+sway*.35-turn)*(1-Math.exp(-dt*.8));push[2]*=Math.exp(-dt*5);push[3]*=Math.exp(-dt*5);
      for(const a of all){
        if(a.go>0&&(a.go-=dt)<=0)drop(a);if(a.wait>0)a.wait-=dt;else if(a.grow<1)a.grow=Math.min(1,a.grow+dt*(.055+.02*a.d));
        const gx=wind*(.55+.45*Math.sin(t*2.1+a.x*2.6+a.s*.35))*.9,gy=.20*wind*Math.sin(t*1.7+a.s);let fx=gx,fy=gy;if(last&&a.at){const dx=a.at[0]-last[0],dy=a.at[1]-last[1],d=dx*dx+dy*dy,k=Math.exp(-d/(p.R*.34)**2)*(a.z>-.2?1:.3);if(k>.01){const l=Math.sqrt(d)+1;fx+=k*(dx/l*1.6+push[2]*.42);fy+=k*(dy/l*1.6+push[3]*.42)}if(k>.55&&Math.hypot(push[2],push[3])>4.6&&a.grow>.97&&r()<dt*3.2)drop(a)}
        a.vx+=((fx*.10-a.ox)*70-a.vx*6.5)*dt;a.vy+=((fy*.10-a.oy)*70-a.vy*6.5)*dt;a.ox=clamp(a.ox+a.vx*dt,-.5,.5);a.oy=clamp(a.oy+a.vy*dt,-.5,.5);
      }
      if(want==null&&r()<dt*(.02+.5*Math.max(0,wind-.35)))this.let(1);
      // In the air: the hairs hold on to the wind, the seed hangs below and swings
      for(let n=fly.length;n--;){const f=fly[n];f.t+=dt;const u=f.x/w*5,v=f.y/h*4,rise=Math.exp(-f.t/7),ux=(f.far?34:46)+wind*(f.far?60:150)+26*Math.sin(v*1.7+t*.55+f.s)+14*Math.sin(u*2.3-t*.9),uy=-26*rise+9+22*Math.sin(u*1.3+t*.62+f.s*.7)+10*Math.sin(v*2.9+t*1.1)-(f.far?10:0),k=1-Math.exp(-dt*2.3),ax=(ux-f.vx)*k,ay=(uy-f.vy)*k;f.vx+=ax;f.vy+=ay;f.x+=f.vx*f.z*dt;f.y+=f.vy*f.z*dt;f.z=clamp(f.z*(1+f.vz*dt*1.4),.34,2.1);
        let to=-PI/2+clamp((ux-f.vx)*.011+.12*Math.sin(t*.9+f.s),-1,1),d=((f.a-to+PI)%TAU+TAU)%TAU-PI;f.w+=(-d*7.5-f.w*1.35)*dt;f.a+=f.w*dt;if(f.x>w+p.R||f.y<-p.R||f.y>h+p.R||f.z<=.35)fly.splice(n,1)}
    },
    paint(g,w,h,t){
      const m=g.getTransform().a,p=(S.place||place)(w,h),{x,y,R,wide}=p,disc=Math.round(R*.33);if(z!==m||size!==disc){z=m;size=disc;kit.clear();few=null}if(!few)few=[others(h,false),others(h,true)];
      const cx=x+sway*R*.62,cy=y+dip*R*.35+Math.abs(sway)*R*.10-tall*Math.min(R*.30,y-R*1.12),bx=x+R*(wide?.20:.05),k=.66+.35*open,night=dusk;
      // The light goes down behind it while the time passes, and stands close to the flower when it opens
      const sx=x+R*(wide?.78:.5),sy=y+R*mix(.78,-.6,night)+glow*(h*(wide?.86:.95)-y-R*.78)*(1-night),o=(.16+.34*open)*(1-.35*glow);soft(g,sx,sy,R*(1.0+.3*open),R*(1.0+.3*open),night>.5?'#c9d5ff':'#ffdf9e',o);soft(g,sx,sy,R*.42,R*.42,night>.5?'#f2f5ff':'#fff1cc',.95*(1-.25*glow));
      // Dust in the light
      for(const a of motes){const X=mix(wide?.44:.02,1,(a.x+t*.004*a.s)%1)*w,Y=((a.y+.03*Math.sin(t*.21+a.p)-t*.0016*a.s)%1+1)%1*h*.86,l=clamp(1-Math.hypot(X-sx,Y-sy)/(h*.8));if(l>.03){g.fillStyle=night>.5?`rgba(206,218,255,${.34*l*(.5+.5*Math.sin(t*.7+a.p))})`:`rgba(255,238,206,${.55*l*(.5+.5*Math.sin(t*.7+a.p))})`;g.beginPath();g.arc(X,Y,a.s,0,TAU);g.fill()}}
      // The others, out of focus
      const spots=wide?[[.905,.63,0,1.1],[.50,.795,0,.8],[.80,.80,1,.9],[.985,.40,2,1.5]]:[[.12,.90,0,.8],[.90,.84,1,1.1]];for(const [a,b,n,far] of spots){const s=sway*R*.30*far+Math.sin(t*.6+a*9)*R*.012,X=a*w+s,Y=b*h,tone=hex(blendHex('#7a5c68','#46568c',night)),up=few[0][n].R,q=g.createLinearGradient(0,Y+up*.10,0,Y+up*1.25);q.addColorStop(0,rgb(tone,0));q.addColorStop(1,rgb(tone,n>1?.075:.13));
        // Their stems are as soft as they are, and end somewhere in the down
        g.strokeStyle=q;g.lineCap='butt';g.beginPath();g.moveTo(a*w+h*.02,h+8);g.quadraticCurveTo(a*w+h*.02,mix(Y,h,.4),X,Y);for(let l=.35,e=n>1?.16:.28;l<2.3;l+=e){g.lineWidth=h*(.0065+.0050*n)*l;g.stroke()}
        for(const [j,o] of [[0,1-night],[1,night]])if(o>.02){const f=few[j][n];g.globalAlpha=o*(.82+.18*open);g.drawImage(f.c,X-f.side/2,Y-f.side/2,f.side,f.side)}g.globalAlpha=1}
      // The stem: a hollow tube with light in it
      const stem=()=>{g.beginPath();g.moveTo(bx,h+12);g.bezierCurveTo(bx+R*.05,mix(cy,h,.66),cx+sway*R*.10,mix(cy,h,.36),cx,cy+R*.05)},ink=(a,b)=>blend(a,b,night),W=Math.max(5,R*.062),long=(a,b)=>{const q=g.createLinearGradient(0,cy,0,h);q.addColorStop(0,a);q.addColorStop(1,b);return q};g.lineCap='butt';const hues=[[ink('#7a7647','#33416d'),ink('#5a3a48','#1f2950')],[ink('#c9bd78','#7d90c8'),ink('#a0666a','#42508a')]].map(a=>a.map(c=>'#'+c.match(/\d+/g).slice(0,3).map(v=>(+v).toString(16).padStart(2,'0')).join('')));
      // Round like a tube: from the dark side to the lit one in narrow steps, and light once more at its very edge
      for(let j=0;j<8;j++){const e=j/7;g.save();g.translate(W*.21*e,0);stem();g.strokeStyle=long(blendHex(hues[0][0],hues[1][0],e),blendHex(hues[0][1],hues[1][1],e));g.lineWidth=W*mix(1.06,.34,e);g.stroke();g.restore()}
      for(const [o_,wide_,a_,c] of [[.20,.13,.75,ink('#ffeab8','#d3defc')],[-.41,.10,.40,ink('#e8c79a','#93a6de')]]){g.save();g.translate(W*o_,0);stem();g.strokeStyle=c;g.globalAlpha=a_;g.lineWidth=W*wide_;g.stroke();g.restore()}
      // Every parachute where its spring holds it
      const ca=Math.cos(turn),sa=Math.sin(turn),core=R*.115,L=R*.80*k;for(const a of all){const X=a.x*ca+a.z*sa,Z=a.z*ca-a.x*sa,u=smooth(a.grow),l=L*a.l*mix(.30,1,u);let ax=X+a.ox*(1.2-.4*Math.abs(X)),ay=a.y+a.oy;const px=cx+ax*l,py=cy+ay*l,s=Math.hypot(ax,ay);a.at=[px,py,k*a.d*u,s>.02?Math.atan2(ay,ax):-PI/2];a.zz=Z;a.ss=Math.min(1,s);a.fl=Math.min(.95,Math.asin(a.ss)*2/PI);a.l1=a.x*.62+a.y*.55;a.u=u}
      const lines=(from,to,o,colour)=>{g.strokeStyle=colour;g.lineWidth=Math.max(.6,R*.0042);g.globalAlpha=o;g.beginPath();for(const a of all)if(a.zz>=from&&a.zz<to&&a.u>.04){const e=core*.9;g.moveTo(cx+Math.cos(a.at[3])*e*a.ss,cy+Math.sin(a.at[3])*e*a.ss);g.lineTo(a.at[0],a.at[1])}g.stroke();g.globalAlpha=1};
      const discs=(from,to,o)=>{for(const a of all){if(a.zz<from||a.zz>=to||a.u<.04)continue;const n=night>a.q,tone=clamp(Math.round(1-a.l1*1.25+(a.zz<-.2?.6:0)),0,2),v=sprite(disc,a.fl,tone,a.k,n),e=v.side*a.at[2]*(.66+.38*open),f=e*mix(.35,1,a.u);g.globalAlpha=o*(.56+.30*a.ss)*Math.min(1,a.u*2.5);const c=Math.cos(a.at[3]),s=Math.sin(a.at[3]);g.setTransform(m*c*e/v.side,m*s*e/v.side,-m*s*f/v.side,m*c*f/v.side,m*a.at[0],m*a.at[1]);g.drawImage(v.c,-v.side/2,-v.side/2,v.side,v.side)}g.setTransform(m,0,0,m,0,0);g.globalAlpha=1};
      const fine=ink('#ffe9cc','#c3cff5');lines(-2,-.05,.22,fine);discs(-2,-.05,.40);
      // The head they stand on: leaves turned down, a pale button, brown seeds
      g.fillStyle=ink('#5d6b3e','#2e3f63');for(let n=0;n<9;n++){const u=n/8*2-1,l=R*(.13+.03*Math.cos(n*2.1));g.beginPath();g.moveTo(cx+u*core*.75,cy+core*.55);g.quadraticCurveTo(cx+u*core*1.75,cy+core*.75,cx+u*core*1.55+sway*4,cy+core*.6+l);g.quadraticCurveTo(cx+u*core*1.05,cy+core*1.2,cx+u*core*.3,cy+core*.75);g.fill()}
      let q=g.createRadialGradient(cx+core*.3,cy+core*.1,core*.1,cx,cy,core);q.addColorStop(0,ink('#e9c48e','#a3b0de'));q.addColorStop(.55,ink('#a87849','#5a689c'));q.addColorStop(1,ink('#5a3a2a','#2b3663'));g.fillStyle=q;g.beginPath();g.ellipse(cx,cy+core*.12,core,core*.9,0,0,TAU);g.fill();
      for(const [part,width,colour] of [[0,1,ink('#4f301f','#1b2447')],[1,.42,ink('#c18a55','#6e7fb8')]]){g.strokeStyle=colour;g.lineWidth=Math.max(1,R*.020*width);g.lineCap='round';g.beginPath();for(const a of all)if(a.zz>-.25&&a.u>.3){const c=Math.cos(a.at[3])*a.ss,s=Math.sin(a.at[3])*a.ss,e=core*.62,f=core*(1.02+.30*a.ss),d=part*R*.004;g.moveTo(cx+c*e+d,cy+s*e+d);g.lineTo(cx+c*f+d,cy+s*f+d)}g.stroke()}
      lines(-.05,2,.40,fine);discs(-.05,.45,.92);discs(.45,2,1);
      // On the way
      for(const f of fly){const e=clamp((f.z-.35)*5)*Math.min(1,f.t*4),near=clamp((f.z-1.25)*1.6),n=night>f.q,v=sprite(disc,.80+.1*Math.sin(t*1.3+f.s),f.sort%2,f.sort,n),d=v.side*f.k*f.z*.98,c=Math.cos(f.a),s=Math.sin(f.a),l=R*.62*f.z*.62,X=f.x-c*l,Y=f.y-s*l;g.globalAlpha=e*(1-.35*near);g.strokeStyle=fine;g.lineWidth=Math.max(.7,R*.005*f.z);g.beginPath();g.moveTo(X,Y);g.quadraticCurveTo(mix(X,f.x,.5)+f.w*2,mix(Y,f.y,.5),f.x,f.y);g.stroke();
        g.save();g.translate(X,Y);g.rotate(f.a);g.fillStyle=ink('#5a3823','#27325c');g.beginPath();g.ellipse(-R*.030*f.z,0,R*.044*f.z,R*.0125*f.z,0,0,TAU);g.fill();g.fillStyle=ink('#d9a266','#8d9fdc');g.beginPath();g.ellipse(-R*.030*f.z,-R*.004*f.z,R*.034*f.z,R*.004*f.z,0,0,TAU);g.fill();g.restore();
        g.setTransform(m*c*d/v.side,m*s*d/v.side,-m*s*d/v.side,m*c*d/v.side,m*f.x,m*f.y);g.drawImage(v.c,-v.side/2,-v.side/2,v.side,v.side);g.setTransform(m,0,0,m,0,0)}g.globalAlpha=1;
    }};
}

// ==== the places one can hear: five small living pictures. S.on: whether it sounds. S.loud: 0 to 1, how loud. S.night: whether the page is dark.
const cloud=(n,cells,seed,rounds=4)=>{const r=seeded(seed),out=new Float32Array(n*n);let much=.5,sum=0;for(let o=0;o<rounds;o++,cells*=2,much/=2){const q=Float32Array.from({length:cells*cells},r);sum+=much;for(let y=0;y<n;y++){const v=y/n*cells,j=v|0,b=smooth(v-j),J=(j+1)%cells;for(let x=0;x<n;x++){const u=x/n*cells,i=u|0,a=smooth(u-i),I=(i+1)%cells;out[y*n+x]+=much*mix(mix(q[j*cells+i],q[j*cells+I],a),mix(q[J*cells+i],q[J*cells+I],a),b)}}}for(let k=0;k<out.length;k++)out[k]/=sum;return out};
/** Remakes what stands still only when size, sharpness or light have changed. */
const kept=make=>{let key='',v=null;return(g,w,h,...more)=>{const z=g.getTransform().a,k=[z,w,h,...more].join();if(k!==key){key=k;v=make(z,w,h,...more)}return v}};
const still=(w,h,z,draw)=>{const [c,g]=sheet(w,h,z);draw(g);return c};
const box=(g,x,y,w,h,r)=>{g.beginPath();g.roundRect(x,y,w,h,r)};
const slide=(g,x0,y0,x1,y1,...stops)=>{const q=g.createLinearGradient(x0,y0,x1,y1);stops.forEach((c,n)=>Array.isArray(c)?q.addColorStop(c[0],c[1]):q.addColorStop(n/(stops.length-1),c));return q};

// ---- rain on a window: drops that hang, grow heavy, run, swallow others and leave a clear way behind them
export function rain(S={}){
  const r=seeded(17),drops=[];let on=0,glass=null,G=null,W=0,H=0,z=0,dots=0,lens=null,dark=null,t0=0;const steam=Array.from({length:3},(_,n)=>n*2.1);
  const pane=(w,h)=>({X:Math.round(w*.095),Y:74,W:Math.round(w-2*Math.round(w*.095)),H:h-74-100});
  /** The garden behind the glass, out of focus. */
  const garden=(w,h,k,night)=>still(w,h,k,g=>{const q=seeded(3);g.fillStyle=night?slide(g,0,0,0,h,'#16233f','#2b3d5c','#1a2a35'):slide(g,0,0,0,h,'#b9cbd6','#d3dad6','#8fa79c');g.fillRect(0,0,w,h);g.filter=`blur(${w*.028}px)`;
    for(const [y,c,n] of night?[[.52,'#1d3040',7],[.70,'#132430',9]]:[[.50,'#8ba6a4',7],[.66,'#587d72',9]])for(let i=0;i<n;i++){g.fillStyle=c;g.beginPath();g.ellipse((i+.3+q()*.5)/n*w,h*(y+.14*q()),w*(.10+.07*q()),h*(.13+.10*q()),0,0,TAU);g.fill()}g.fillStyle=night?'#0e1c26':'#3f6156';g.fillRect(-9,h*.80,w+18,h);
    g.filter=`blur(${w*.012}px)`;for(const [x,y,s,c] of [[.74,.40,.055,'#ffcf82'],[.24,.55,.032,'#ffb870'],[.56,.63,.026,'#ffdca6'],[.88,.66,.030,'#ff9f6b'],[.10,.70,.024,'#ffd9a0']]){soft(g,x*w,y*h,s*w*3,s*w*3,c,night?.6:.4);g.fillStyle=blend(c,'#ffffff',.25,night?.95:.8);g.beginPath();g.arc(x*w,y*h,s*w,0,TAU);g.fill()}});
  const stands=kept((k,w,h,night)=>{const p=pane(w,h),f=w*.040,m=w*.022,wood=night?['#4d5a70','#2f3b50','#1d2738']:['#fffdf8','#eae3d6','#b9ab95'],bar=(g,x,y,a,b,up)=>{g.fillStyle=up?slide(g,x,0,x+a,0,wood[0],wood[1],wood[2]):slide(g,0,y,0,y+b,wood[0],wood[1],wood[2]);g.fillRect(x,y,a,b)};
    return{out:garden(p.W,p.H,k,night),front:still(w,h,k,g=>{const {X,Y,W,H}=p;
      g.save();g.shadowColor=night?'#0009':'#2b465a55';g.shadowBlur=20*k;g.shadowOffsetY=9*k;g.fillStyle=wood[1];g.beginPath();g.rect(X-f,Y-f,W+2*f,H+2*f);g.rect(X,Y,W,H);g.fill('evenodd');g.restore();
      g.save();g.beginPath();g.rect(X-f,Y-f,W+2*f,H+2*f);g.rect(X,Y,W,H);g.clip('evenodd');bar(g,X-f,Y-f,W+2*f,f);bar(g,X-f,Y+H,W+2*f,f);bar(g,X-f,Y-f,f,H+2*f,1);bar(g,X+W,Y-f,f,H+2*f,1);g.strokeStyle=rgb(hex(wood[2]),.5);g.lineWidth=.8;for(const [a,b,c,d] of [[X-f,Y-f,X,Y],[X+W+f,Y-f,X+W,Y],[X-f,Y+H+f,X,Y+H],[X+W+f,Y+H+f,X+W,Y+H]]){g.beginPath();g.moveTo(a,b);g.lineTo(c,d);g.stroke()}g.restore();
      const shade=(x,y,a,b)=>{g.save();g.shadowColor='#10222e66';g.shadowBlur=6*k;g.shadowOffsetX=2*k;g.shadowOffsetY=3*k;g.fillStyle=wood[1];g.fillRect(x,y,a,b);g.restore()};shade(X+W/2-m/2,Y,m,H);shade(X,Y+H*.40-m/2,W,m);bar(g,X,Y+H*.40-m/2,W,m);bar(g,X+W/2-m/2,Y,m,H,1);
      g.strokeStyle='#1022303d';g.lineWidth=1;g.strokeRect(X+.5,Y+.5,W-1,H-1);
      // The sill, and a cup of something warm
      const sy=Y+H+f,sh=h*.034;g.save();g.shadowColor=night?'#000a':'#2b465a66';g.shadowBlur=14*k;g.shadowOffsetY=7*k;g.fillStyle=wood[1];box(g,X-f-7,sy,W+2*f+14,sh,3);g.fill();g.restore();g.fillStyle=slide(g,0,sy,0,sy+sh,wood[0],wood[1],wood[2]);box(g,X-f-7,sy,W+2*f+14,sh,3);g.fill();
      const cx=X+W*.80,cw=w*.066,ch=h*.076,cy=sy+3;soft(g,cx,cy,cw*1.7,4,'#1c2d38',.42);g.strokeStyle=slide(g,cx,0,cx+cw*1.8,0,'#c9563d','#8e3322');g.lineWidth=w*.017;g.beginPath();g.ellipse(cx+cw*.98,cy-ch*.52,cw*.46,ch*.27,0,-PI*.55,PI*.6);g.stroke();
      g.fillStyle=slide(g,cx-cw,0,cx+cw,0,'#a43d2a','#e0705300','#8e3322');g.fillStyle=slide(g,cx-cw,0,cx+cw,0,[0,'#b04531'],[.28,'#e98163'],[.55,'#cf5b41'],[1,'#86301f']);g.beginPath();g.moveTo(cx-cw,cy-ch);g.lineTo(cx-cw*.94,cy-ch*.18);g.quadraticCurveTo(cx-cw*.88,cy,cx-cw*.55,cy);g.lineTo(cx+cw*.55,cy);g.quadraticCurveTo(cx+cw*.88,cy,cx+cw*.94,cy-ch*.18);g.lineTo(cx+cw,cy-ch);g.closePath();g.fill();
      g.fillStyle='#f3a68e';g.beginPath();g.ellipse(cx,cy-ch,cw,cw*.24,0,0,TAU);g.fill();g.fillStyle='#4c2415';g.beginPath();g.ellipse(cx,cy-ch+.6,cw*.86,cw*.17,0,0,TAU);g.fill()}),p}});
  /** A drop shows the garden upside down: that is what makes it look wet. */
  function lenses(k,night){return[0,1,2,3].map(n=>{const e=48,q=seeded(n+5),out=garden(e*2,e*2,1,night),shape=g=>{g.beginPath();for(let i=0;i<=26;i++){const a=i/26*TAU,l=e*.44*(1+.07*Math.sin(a*2+n)+.05*Math.sin(a*3+n*2.1))*(Math.sin(a)<0?.92:1);g[i?'lineTo':'moveTo'](e/2+l*Math.cos(a)*.95,e/2+l*Math.sin(a))}g.closePath()};
    return still(e,e,2,g=>{g.save();shape(g);g.clip();g.translate(e/2,e/2);g.scale(1,-1);g.drawImage(out,-e*.62+q()*4,-e*.62,e*1.24,e*1.24);g.setTransform(2,0,0,2,0,0);g.fillStyle=slide(g,0,0,0,e,[0,night?'#050d18b8':'#1c3140a8'],[.42,'#1c314026'],[.72,'#ffffff20'],[1,night?'#a9c4e8a0':'#ffffffd0']);g.fillRect(0,0,e,e);const v=g.createRadialGradient(e/2,e*.55,e*.24,e/2,e/2,e*.47);v.addColorStop(0,'#0000');v.addColorStop(1,'#0c1d2990');g.fillStyle=v;g.fillRect(0,0,e,e);g.restore();
      g.fillStyle='#fffffff0';g.beginPath();g.ellipse(e*.36,e*.27,e*.075,e*.050,-.6,0,TAU);g.fill();soft(g,e*.58,e*.80,e*.20,e*.07,'#ffffff',.75)})})}
  const dot=(x,y,e)=>{const v=lens[r()*4|0];G.globalAlpha=.55+.4*r();G.drawImage(v,x-e,y-e,2*e,2*e);G.globalAlpha=1};
  function wipe(x0,y0,x1,y1,e){G.globalCompositeOperation='destination-out';G.lineCap='round';G.lineWidth=e;G.beginPath();G.moveTo(x0,y0);G.lineTo(x1,y1+.01);G.stroke();G.globalCompositeOperation='source-over'}
  function go(dt,t,much){
    const s=W/230;for(dots+=dt*46*much;dots>1;dots--)dot(r()*W,r()*H,s*(.45+1.0*r()*r()));
    if(r()<dt*11*much&&drops.length<120)drops.push({x:r()*W,y:r()*H*.9,r:s*(1.4+2.5*r()*r()),v:0,k:r()*4|0,s:r()*9,b:0,n:0});
    for(const a of drops){
      if(a.gone)continue;const heavy=a.r/s-3.05-.5*Math.sin(a.s),aim=heavy>0?heavy*62*s*(.35+.65*Math.max(0,Math.sin(a.y*.055/s+a.s)))+6*s:0;a.v+=(aim-a.v)*(1-Math.exp(-dt*(aim>a.v?3:6)));a.n=Math.max(0,a.n-dt);
      if(a.v>1){const x=a.x,y=a.y;a.y+=a.v*dt;a.x+=Math.sin(a.y*.06/s+a.s*3)*a.v*dt*.16;wipe(x,y,a.x,a.y,a.r*1.55);a.r-=a.v*dt*.0065;a.b+=a.v*dt;if(a.b>s*(7+9*r())){a.b=0;dot(a.x+(r()-.5)*a.r*.7,a.y-a.r*1.9,s*(.6+.9*r()))}}
      for(const b of drops)if(b!==a&&!b.gone&&a.r>=b.r){const dx=a.x-b.x,dy=a.y-b.y,l=(a.r+b.r)*.86;if(dx*dx+dy*dy<l*l){a.r=Math.cbrt(a.r**3+b.r**3);a.x=mix(a.x,b.x,(b.r/a.r)**3*.5);a.n=.25;b.gone=true;wipe(b.x,b.y,b.x,b.y,b.r*1.8)}}
      if(a.y>H+a.r*2||a.r<s*.9)a.gone=true;
    }
    for(let n=drops.length;n--;)if(drops[n].gone)drops.splice(n,1);
    if(t-t0>.5){t0=t;if(much>.1){G.globalCompositeOperation='destination-out';G.fillStyle='rgba(0,0,0,.022)';G.fillRect(0,0,W,H);G.globalCompositeOperation='source-over'}}
  }
  function ready(w,h){const p=pane(w,h),k=z||1.5,night=!!S.night;if(p.W===W&&p.H===H&&glass&&glass.k===k&&dark===night)return;if(p.W<30||p.H<30)return;const fresh=!glass||p.W!==W||p.H!==H;W=p.W;H=p.H;lens=lenses(k,night);const [c,g]=sheet(W,H,k);if(!fresh)g.drawImage(glass,0,0,W,H);glass=c;c.k=k;G=g;dark=night;if(fresh){drops.length=0;for(let n=0;n<420;n++)dot(r()*W,r()*H,W/230*(.45+r()*r()));for(let n=0;n<900;n++)go(1/45,0,1);for(const a of drops)a.v=0}}
  return{
    quiet:()=>!S.on&&on<.004&&dark===!!S.night&&drops.every(a=>a.v<1),
    step(dt,t,w,h){ready(w,h);if(!glass)return;on+=((S.on?1:0)-on)*(1-Math.exp(-dt*1.5));go(dt,t,on*(.55+.8*(S.loud??.7)))},
    paint(g,w,h,t){
      const k=g.getTransform().a;if(z!==k){z=k;ready(w,h)}const {out,front,p}=stands(g,w,h,!!S.night),{X,Y}=p;if(!glass)return;g.save();g.beginPath();g.rect(X,Y,W,H);g.clip();g.translate(X,Y);g.drawImage(out,0,0,W,H);
      // What still falls out there
      if(on>.02){g.strokeStyle=S.night?'#cfe0ff':'#f7fbff';g.lineCap='round';for(let n=0;n<26;n++){const s=.6+.4*((n*.37)%1),x=((n*.6180+Math.floor(t*(1.5+s)+n*.31)*.381)%1)*W*1.1,y=((t*(1.5+s)+n*.31)%1)*(H*1.25)-H*.15;g.globalAlpha=on*.20*s;g.lineWidth=.7+s*.6;g.beginPath();g.moveTo(x,y);g.lineTo(x-H*.012,y+H*.11*s);g.stroke()}g.globalAlpha=1}
      g.fillStyle=slide(g,0,0,W,H,[0,'#ffffff30'],[.30,'#ffffff0a'],[.31,'#ffffff1c'],[.46,'#ffffff05'],[1,'#ffffff00']);g.fillRect(0,0,W,H);g.drawImage(glass,0,0,W,H);
      for(const a of drops){const l=1+clamp(a.v*.009,0,.55)+a.n*.4,e=a.r*(1.12-a.n*.3);g.globalAlpha=1;g.drawImage(lens[a.k],a.x-e,a.y-e*l*1.12,2*e,2*e*l*1.12)}g.restore();
      g.drawImage(front,0,0,w,h);const cx=X+W*.80,cy=Y+H+w*.040-h*.074;g.lineCap='round';for(const n of steam){const u=((t*.16+n*.34)%1),o=Math.sin(u*PI)*(.16+.16*on);if(o<.02)continue;g.beginPath();for(let i=0;i<=8;i++){const v=i/8,y=cy-(u*.75+v*.35)*h*.17;g[i?'lineTo':'moveTo'](cx+Math.sin(v*4+t*1.1+n)*w*.014*(.3+u+v),y)}for(const l of [17,12.5,9,6,3.5,1.6]){g.strokeStyle=`rgba(255,255,255,${o*.30})`;g.lineWidth=l*(.45+u);g.stroke()}}
    }};
}

// ---- the sea from above: a wave runs up the sand as far as its push carries it, and slides back down the slope
let LACE=null;
/** Foam as it lies on the water: a net with holes of every size. Made once. */
function lace(){
  if(LACE)return LACE;const n=256,m=74,q=seeded(9),pts=Array.from({length:m},()=>[q()*n,q()*n]),A=cloud(n,5,3),B=cloud(n,5,8),D=cloud(n,3,21),c=document.createElement('canvas');c.width=c.height=n;const g=c.getContext('2d'),im=g.createImageData(n,n),cell=32,grid=Array.from({length:64},()=>[]);
  for(const p of pts)grid[(p[1]/cell|0)*8+(p[0]/cell|0)].push(p);
  for(let y=0;y<n;y++)for(let x=0;x<n;x++){const k=y*n+x,X=x+(A[k]-.5)*46,Y=y+(B[k]-.5)*46;let a=1e9,b=1e9;const cx=Math.floor(X/cell),cy=Math.floor(Y/cell);for(let j=-2;j<=2;j++)for(let i=-2;i<=2;i++)for(const [px,py] of grid[((cy+j)%8+8)%8*8+((cx+i)%8+8)%8]){let dx=Math.abs(px-((X%n)+n)%n),dy=Math.abs(py-((Y%n)+n)%n);if(dx>n/2)dx=n-dx;if(dy>n/2)dy=n-dy;const d=dx*dx+dy*dy;if(d<a){b=a;a=d}else if(d<b)b=d}
    const e=Math.sqrt(b)-Math.sqrt(a),wide=1.2+13*smooth((D[k]-.38)*3.2),o=smooth(1.25-e/wide);im.data[k*4]=im.data[k*4+1]=im.data[k*4+2]=255;im.data[k*4+3]=255*o}
  g.putImageData(im,0,0);return LACE=c;
}
export function sea(S={}){
  const r=seeded(23),N=60,wet=new Float32Array(N+1),line=new Float32Array(N+1),lobes=[1,2,3,4].map(n=>({k:n*1.35+.5*r(),p:r()*TAU,q:0,a:.030/n**1.15}));let on=0,p=.42,v=0,fresh=.3,roll=[],own=2,last=-99,T=0,net=null;wet.fill(.42);
  const base=kept((k,w,h,night)=>({sand:still(w,h,k,g=>{const q=seeded(12);g.fillStyle=night?slide(g,0,0,0,h,'#5b4a38','#4a3a2d','#3a2e27'):slide(g,0,0,0,h,'#fbeccb','#f3d9a8','#e6c48d');g.fillRect(0,0,w,h);for(let n=0;n<w*h*.05;n++){g.fillStyle=q()<.55?`rgba(120,80,30,${.03+.10*q()})`:`rgba(255,250,232,${night?.05:.05+.30*q()})`;const e=.35+.5*q();g.fillRect(q()*w,q()*h,e,e)}
      // Long soft ridges the wind has made, and a few things the sea has left
      g.filter='blur(3px)';for(let n=0;n<7;n++){const y=h*(.20+.05*n);g.strokeStyle=n%2?night?'#d9b98a14':'#fff6df40':'#a9783a1f';g.lineWidth=5;g.beginPath();for(let i=0;i<=20;i++)g[i?'lineTo':'moveTo'](i/20*w,y+7*Math.sin(i*.5+n*1.7)+4*Math.sin(i*1.1+n));g.stroke()}g.filter='none';
      for(let n=0;n<13;n++){const x=q()*w,y=h*(.26+.22*q()),e=.8+1.7*q();g.fillStyle='#5c3d1a38';g.beginPath();g.ellipse(x+1.1,y+1.2,e*1.2,e*.8,0,0,TAU);g.fill();g.fillStyle=['#cbb79a','#a98f75','#e9ddca','#8f8078'][n%4];g.beginPath();g.ellipse(x,y,e*1.15,e*.8,q()*3,0,TAU);g.fill();g.fillStyle='#ffffff70';g.beginPath();g.ellipse(x-e*.3,y-e*.25,e*.4,e*.2,0,0,TAU);g.fill()}
if(night){g.fillStyle='#0b133a55';g.fillRect(0,0,w,h)}}),shell:still(w,h,k,g=>{
      // A scallop shell
      const x=w*.77,y=h*.285,e=w*.060;g.save();g.translate(x,y);g.rotate(-.35);g.fillStyle='#6b451a50';g.beginPath();g.ellipse(2.5,4,e*1.05,e*.82,0,0,TAU);g.fill();g.beginPath();g.moveTo(-e*.26,e*.80);for(let i=0;i<=8;i++){const a=PI*1.10+i/8*PI*.80,X=Math.cos(a)*e,Y=Math.sin(a)*e+e*.12,b=a-PI*.05;if(!i)g.lineTo(X,Y);else g.quadraticCurveTo(Math.cos(b)*e*1.13,Math.sin(b)*e*1.13+e*.12,X,Y)}g.lineTo(e*.26,e*.80);g.closePath();const f=g.createRadialGradient(0,e*.7,e*.1,0,e*.3,e*1.35);f.addColorStop(0,'#fff3ea');f.addColorStop(.5,'#f7c9b4');f.addColorStop(.75,'#ee9f8a');f.addColorStop(1,'#fbe0d2');g.fillStyle=f;g.fill();for(let i=0;i<=8;i++){const a=PI*1.10+i/8*PI*.80;g.strokeStyle=i%2?'#b75f4b55':'#ffffff8c';g.lineWidth=e*.055;g.beginPath();g.moveTo(Math.cos(a)*e*.14,e*.72);g.lineTo(Math.cos(a)*e*.95,Math.sin(a)*e*.95+e*.12);g.stroke()}g.restore();
      if(night){g.globalCompositeOperation='source-atop';g.fillStyle='#0b133a70';g.fillRect(0,0,w,h)}})}));
  const front=(x,t)=>{let y=p;for(const l of lobes)y+=l.a*(.5+2.4*Math.max(0,p-.38))*1.5*Math.sin(x*l.k+l.p+t*.05*l.k);return y};
  /** A wave comes in. size: 0.4 to 1. */
  function wave(size=.7){roll.push({u:0,s:size,p:r()*TAU});last=T}
  return{
    wave,quiet:()=>false,
    step(dt,t){T=t;on+=((S.on?1:0)-on)*(1-Math.exp(-dt*1.2));const loud=.7+.45*(S.loud??.7);own-=dt;if(own<0){own=S.on?6.5+3.5*r():5+2*r();if(!S.on)wave(.30+.1*r());else if(t-last>13)wave(.55+.4*r())}
      for(const a of roll){a.u+=dt/1.15;if(a.u>=1&&!a.done){a.done=true;v+=(.075+.155*a.s*loud);fresh=Math.max(fresh,.35+.65*a.s);for(const l of lobes)l.q+=(r()-.5)*2.2}}for(const l of lobes){const d=l.q*(1-Math.exp(-dt*.9));l.p+=d;l.q-=d}roll=roll.filter(a=>a.u<1.4);
      v+=(-(p-.40)*.62-v*.52-(v<0?0:.012))*dt;p=clamp(p+v*dt,.30,.72);fresh=Math.max(.22,fresh-dt*.10);
      for(let i=0;i<=N;i++){line[i]=front(i/N*3.1,t);wet[i]=Math.max(line[i],wet[i]-dt*(.006+.05*Math.max(0,wet[i]-line[i]-.05)))}},
    paint(g,w,h,t){
      const night=!!S.night,{sand,shell}=base(g,w,h,night),X=i=>i/N*w,Y=a=>h*(1-a);g.drawImage(sand,0,0,w,h);if(!net)net=lace();
      const path=(a,off=0,close=true)=>{g.beginPath();if(close)g.moveTo(-4,h+4);for(let i=0;i<=N;i++){const x=X(i),y=Y(a[i])+off;g[i||close?'lineTo':'moveTo'](x,y)}if(close){g.lineTo(w+4,h+4);g.closePath()}};
      // Sand that was under water a moment ago is dark, and holds a little of the sky
      let top=1;for(const a of wet)top=Math.min(top,Y(a)/h);for(const [o,c] of night?[[-2.5,'#1a151a26'],[-1,'#1a151a33'],[1,'#14142070']]:[[-3,'#8a5f2c16'],[-1.5,'#8a5f2c20'],[0,'#8a5f2c28'],[2,'#8b60304a']]){path(wet,o);g.fillStyle=c;g.fill()}path(wet,2);g.fillStyle=slide(g,0,top*h,0,h*.72,night?'#8fa6e000':'#e6f3f600',night?'#8fa6e03a':'#e3f3f866');g.fill();g.drawImage(shell,0,0,w,h);
      // The edge casts a small shadow; the water behind it goes from clear to deep
      g.lineJoin='round';path(line,-2.5,false);g.strokeStyle=night?'#00000030':'#6b451a2e';g.lineWidth=5;g.stroke();
      g.save();path(line);g.clip();const y0=Y(p)-h*.03;g.fillStyle=night?slide(g,0,y0,0,h,[0,'#7fb0c02e'],[.16,'#3b7a9180'],[.42,'#1d4f70e0'],[1,'#0b2443']):slide(g,0,y0,0,h,[0,'#c5ecea40'],[.13,'#8ad6d688'],[.34,'#3fb3bfdb'],[.68,'#1b8ba0'],[1,'#0d6480']);g.fillRect(0,0,w,h);
      // Light nets on the ground under clear water, then foam that thins out as the water leaves it behind
      const pat=g.createPattern(net,'repeat'),lay=(o,k,dx,dy,y1,y2)=>{if(o<.01||y2<=y1)return;pat.setTransform(new DOMMatrix([k,0,0,k*.8,dx,dy]));g.globalAlpha=o;g.fillStyle=pat;g.fillRect(0,y1,w,y2-y1)},drag=Y(p);
      g.globalCompositeOperation='soft-light';lay(night?.35:.8,.42,Math.sin(t*.23)*14,t*3.5,drag-20,h);lay(night?.2:.5,.62,-Math.sin(t*.19)*18,-t*2.6,drag+30,h);g.globalCompositeOperation='source-over';
      // Rolls still on their way
      for(const a of roll){const u=Math.min(1,a.u),y=mix(h*1.08,drag+h*.045,1-(1-u)**1.5),k=h*(.030+.034*a.s)*(.8+.6*u),o=smooth(a.u*2.4)*clamp((1.4-a.u)*2.5),at=x=>y+h*.014*Math.sin(x/w*4.2+a.p)+h*.005*Math.sin(x/w*11+a.p*2),band=(up,down)=>{g.beginPath();for(let x=-6;x<=w+6;x+=6)g[x<0?'moveTo':'lineTo'](x,at(x)-up(x));for(let x=w+6;x>=-6;x-=6)g.lineTo(x,at(x)+down(x));g.closePath()};
        for(const [d,q] of [[2.6,.10],[1.9,.13],[1.25,.16],[.7,.18]]){g.globalAlpha=o*q*(.7+a.s);g.fillStyle=night?'#041327':'#064a63';band(()=>0,()=>k*d);g.fill()}
        for(const [d,q] of [[2.1,.35],[1.35,.55],[.75,.9]]){g.save();band(x=>k*(.22+.07*Math.sin(x*.09+a.p)),x=>k*d*(.8+.2*Math.sin(x*.05+a.p*3)));g.clip();lay(o*q*(night?.6:1),.40,a.p*40,y*1.0,0,h);g.restore()}
        g.globalAlpha=o*(night?.7:.95);g.fillStyle=night?'#c3d3ee':'#ffffff';band(x=>k*(.26+.07*Math.sin(x*.09+a.p)),x=>k*(.10+.10*Math.sin(x*.13+a.p*3)+.06*Math.sin(x*.31+a.p)));g.fill()}
      const f=fresh*(.55+.45*Math.max(on,.4)),bright=night?.62:1;g.globalAlpha=1;
      for(const [wide,o,k,m] of [[h*.40,.16,.80,.35],[h*.29,.22,.72,.5],[h*.19,.38,.58,.62],[h*.12,.5,.5,.75],[h*.065,.95,.44,.85]]){g.save();g.beginPath();for(let i=0;i<=N;i++)g[i?'lineTo':'moveTo'](X(i),Y(line[i])-2);for(let i=N;i>=0;i--)g.lineTo(X(i),Y(line[i])+wide*(.80+.20*Math.sin(i*.17+wide+t*.2)));g.closePath();g.clip();lay(o*f*bright,k,Math.sin(t*.11+wide)*9,-p*h*m,0,h);g.restore()}
      g.restore();
      // The lip of the wave: thick here, thin there, with bubbles that have not burst yet
      g.globalAlpha=.55+.45*f;g.fillStyle=night?'#d3dff5':'#ffffff';g.beginPath();for(let i=0;i<=N;i++)g[i?'lineTo':'moveTo'](X(i),Y(line[i])-1.2-1.1*Math.sin(i*1.5+lobes[1].p*3));for(let i=N;i>=0;i--)g.lineTo(X(i),Y(line[i])+1.4+(2.2+4.2*f)*(.5+.5*Math.sin(i*.9+lobes[2].p*2))*(.6+.4*Math.sin(i*.4+1)));g.fill();
      for(let n=0;n<46;n++){const i=(n*.6180)%1*N,j=i|0,e=.5+1.5*((n*.37)%1),y=mix(Y(line[j]),Y(line[Math.min(N,j+1)]),i-j)+3+11*((n*.73)%1)*f;g.globalAlpha=(.35+.6*((n*.51)%1))*f*bright;g.beginPath();g.arc(X(i),y,e,0,TAU);g.fill()}g.globalAlpha=1;
    }};
}

// ---- a fire on stones. The flames are real air: a small field of it is warmed at the logs, rises, draws in the air beside it, curls, cools and goes out
export function fire(S={}){
  const r=seeded(31),W=50,H=72,M=2.4,FW=W*M,FH=Math.round(H*M),at=(x,y)=>y*W+x,grid=()=>new Float32Array(W*H),sparks=[],flame=document.createElement('canvas'),f=flame.getContext('2d');let u=grid(),v=grid(),u0=grid(),v0=grid(),q=new Float32Array(FW*FH),q0=new Float32Array(FW*FH);const P=grid(),D=grid(),C=grid();
  flame.width=FW;flame.height=FH;const im=f.createImageData(FW,FH),RED=[];let on=0,flare=0,lean=0,to=0,beat=1,smoke=0,late=0,T=0,cold=true;
  {const hot=[[0,[110,14,4],0],[.10,[170,30,6],.16],[.26,[224,70,12],.62],[.46,[250,124,26],.90],[.68,[255,182,64],.98],[.88,[255,222,130],1],[1,[255,242,200],1]];for(let i=0;i<256;i++){const h=i/255;let k=1;while(h>hot[k][0])k++;const [a,A,o]=hot[k-1],[b,B,e]=hot[k],m=(h-a)/(b-a);RED.push([...A.map((v,j)=>mix(v,B[j],m)),255*mix(o,e,m)])}}
  const place=(w,h)=>({x:w*.5,y:h-110,R:Math.min(w*.30,92)});
  function log(g,x0,y0,x1,y1,e,seed,night){
    const q=seeded(seed),l=Math.hypot(x1-x0,y1-y0);g.save();g.translate(x0,y0);g.rotate(Math.atan2(y1-y0,x1-x0));g.fillStyle=slide(g,0,-e,0,e,[0,'#8b4a26'],[.18,'#5e321d'],[.6,'#33190f'],[1,'#180b07']);g.beginPath();g.moveTo(0,-e);for(let i=1;i<=10;i++)g.lineTo(l*i/10,-e+(q()-.5)*e*.22);g.lineTo(l,e);for(let i=9;i>=0;i--)g.lineTo(l*i/10,e+(q()-.5)*e*.18);g.closePath();g.fill();
    for(let i=0;i<26;i++){const a=q()*l,y=(q()*2-1)*e*.9,b=l*(.05+.15*q());g.strokeStyle=q()<.4?`rgba(190,104,56,${.12+.25*q()})`:'#0c050366';g.lineWidth=.6+q();g.beginPath();g.moveTo(a,y);g.quadraticCurveTo(a+b/2,y+(q()-.5)*e*.4,Math.min(l,a+b),y+(q()-.5)*e*.2);g.stroke()}
    const v=g.createRadialGradient(l,0,0,l,0,e);v.addColorStop(0,'#c08a57');v.addColorStop(.7,'#94602f');v.addColorStop(1,'#4a2613');g.fillStyle=v;g.beginPath();g.ellipse(l,0,e*.42,e,0,0,TAU);g.fill();g.strokeStyle='#4a26138c';g.lineWidth=.8;for(const k of [.3,.52,.75]){g.beginPath();g.ellipse(l,0,e*.42*k,e*k,0,0,TAU);g.stroke()}g.restore()}
  const stone=(g,x,y,a,b,q,lit)=>{g.beginPath();const m=28,o=q()*TAU;for(let i=0;i<=m;i++){const c=i/m*TAU,l=1+.09*Math.sin(c*2+o)+.05*Math.sin(c*3+o*2)+.02*Math.sin(c*5+o);g[i?'lineTo':'moveTo'](x+Math.cos(c)*a*l,y+Math.sin(c)*b*l)}g.closePath();const v=g.createRadialGradient(x+lit*a*.6,y-b*.7,a*.1,x,y,a*1.35);v.addColorStop(0,'#b58f78');v.addColorStop(.35,'#7d655c');v.addColorStop(1,'#2b211f');g.fillStyle=v;g.fill();g.fillStyle='#ffffff10';for(let i=0;i<7;i++){g.beginPath();g.arc(x+(q()-.5)*a*1.3,y+(q()-.5)*b*1.1,.4+.7*q(),0,TAU);g.fill()}};
  const set=kept((k,w,h)=>{const {x,y,R}=place(w,h);return{back:still(w,h,k,g=>{const q=seeded(6);soft(g,x,y+R*.24,R*1.9,R*.55,'#0a0403',.75);for(let i=0;i<9;i++){const a=PI+(i+.5)/9*PI;stone(g,x+Math.cos(a)*R*1.18,y+Math.sin(a)*R*.26+2,R*.17,R*.13,q,-Math.cos(a))}g.fillStyle='#1a0e0a';g.beginPath();g.ellipse(x,y+3,R*1.02,R*.25,0,0,TAU);g.fill();log(g,x-R*.82,y-R*.02,x+R*.52,y-R*.40,R*.115,3);log(g,x+R*.80,y+R*.02,x-R*.46,y-R*.46,R*.105,8)}),
    front:still(w,h,k,g=>{const q=seeded(16);log(g,x-R*.66,y+R*.10,x+R*.72,y+R*.055,R*.125,5);for(let i=0;i<8;i++){const a=(i+.5)/8*PI;stone(g,x+Math.cos(a)*R*1.20,y+Math.sin(a)*R*.30+4,R*.185,R*.145,q,-Math.cos(a))}}),
    ember:still(w,h,k,g=>{const q=seeded(26);g.globalCompositeOperation='lighter';for(let i=0;i<34;i++){const a=(q()*2-1),X=x+a*R*.74,Y=y+R*(.02-.15*q()*(1-Math.abs(a)))+3,e=R*(.03+.06*q());soft(g,X,Y,e*2.2,e*1.5,'#ff5a1c',.55);soft(g,X,Y,e*.8,e*.55,'#ffc46a',.7)}for(let i=0;i<11;i++){const X=x+(q()*2-1)*R*.56,Y=y+R*(.02+.10*q());g.strokeStyle='#ff7a2ccc';g.lineWidth=.8+q();g.beginPath();g.moveTo(X,Y);g.lineTo(X+R*.05*(q()-.2),Y+R*.03*(q()-.5));g.lineTo(X+R*.12*q(),Y+R*.04*(q()-.5));g.stroke()}})}});
  const look=(F,w,h,x,y)=>{x=x<0?0:x>w-1.001?w-1.001:x;y=y<0?0:y>h-1.001?h-1.001:y;const i=x|0,j=y|0,a=x-i,b=y-j,k=j*w+i;return(F[k]*(1-a)+F[k+1]*a)*(1-b)+(F[k+w]*(1-a)+F[k+w+1]*a)*b};
  /** One thirtieth of a second of moving air. Row 0 lies at the logs. */
  function air(dt){
    T+=dt;const loud=.80+.32*(S.loud??.7),heat=on*loud*(1+.22*flare);
    for(let y=1;y<H-1;y++)for(let x=1;x<W-1;x++){const k=at(x,y),h=q[((y*M|0)*FW)+(x*M|0)];C[k]=(v[k+1]-v[k-1]-u[k+W]+u[k-W])*.5;v[k]+=dt*(h*235-v[k]*.6);u[k]+=dt*(lean*26*h+h*22*Math.sin(T*2.3+y*.16)*Math.sin(T*1.1+x*.11)-u[k]*.7)}
    for(let y=2;y<H-2;y++)for(let x=2;x<W-2;x++){const k=at(x,y),a=(Math.abs(C[k+1])-Math.abs(C[k-1]))*.5,b=(Math.abs(C[k+W])-Math.abs(C[k-W]))*.5,l=Math.hypot(a,b)+1e-4,e=dt*11*C[k];u[k]+=b/l*e;v[k]-=a/l*e}   // Small curls would be lost on so few points, so they get back what they lose.
    for(let y=1;y<H-1;y++)for(let x=1;x<W-1;x++){const k=at(x,y);D[k]=-.5*(u[k+1]-u[k-1]+v[k+W]-v[k-W]);P[k]*=.6}
    for(let n=0;n<11;n++)for(let y=1;y<H-1;y++)for(let x=1;x<W-1;x++){const k=at(x,y);P[k]+=1.6*((D[k]+P[k-1]+P[k+1]+P[k-W]+P[k+W])*.25-P[k])}   // Air cannot be pressed together: what goes up at the middle comes in from the sides.
    for(let y=1;y<H-1;y++)for(let x=1;x<W-1;x++){const k=at(x,y);u[k]-=.5*(P[k+1]-P[k-1]);v[k]-=.5*(P[k+W]-P[k-W])}
    for(let y=1;y<H-1;y++)for(let x=1;x<W-1;x++){const k=at(x,y),X=x-u[k]*dt,Y=y-v[k]*dt;u0[k]=look(u,W,H,X,Y);v0[k]=look(v,W,H,X,Y)}[u,u0]=[u0,u];[v,v0]=[v0,v];for(let x=0;x<W;x++)v[x]=v[at(x,1)]*.5;
    const cool=.70/Math.max(.35,loud);for(let y=0;y<FH;y++)for(let x=0,much=cool*(1+1.5*(y/FH)**2);x<FW;x++){const a=x/M,b=y/M,X=x-look(u,W,H,a,b)*dt*M,Y=y-look(v,W,H,a,b)*dt*M,h=look(q,FW,FH,X,Y);q0[y*FW+x]=h>.004?Math.max(0,h-dt*much*(.50+h*.62)):0}[q,q0]=[q0,q];
    for(let x=0;x<FW;x++){const e=(x+.5)/FW*2-1,w=1-(Math.abs(e+.02*Math.sin(T*3))/.56)**2;if(w<=0)continue;const s=heat*Math.sqrt(w)*(.80+.26*Math.sin(e*13+T*4.3)*Math.sin(e*7-T*3.1)+.20*Math.sin(e*23-T*8.7)*Math.sin(T*5.3+e*5));for(let y=0;y<9;y++){const k=y*FW+x;if(q[k]<s)q[k]+=(s-q[k])*.55}}
  }
  function burn(){const d=im.data;for(let y=0;y<FH;y++){const o=Math.min(1,.30+y*.09)*clamp((FH-y)/22);for(let x=0;x<FW;x++){const h=q[y*FW+x],k=((FH-1-y)*FW+x)*4;if(h<.012){d[k+3]=0;continue}const c=RED[Math.min(255,h*262|0)];d[k]=c[0];d[k+1]=c[1];d[k+2]=c[2];d[k+3]=c[3]*o}}f.putImageData(im,0,0)}
  return{
    /** A log cracks: the fire jumps and throws sparks. */
    pop(force=.6){flare=Math.min(1.6,flare+force*1.2);for(let i=0,m=5+force*13;i<m;i++)sparks.push({x:(r()-.5)*.7,y:.10+.2*r(),vx:(r()-.5)*1.1,vy:.9+1.5*r(),l:.7+1.1*r(),t:0,s:.7+1.1*r(),p:r()*TAU})},
    point(x,y,inside){to=inside?clamp((.5-x)*.9,-.45,.45):0},quiet:()=>false,
    step(dt,t){on+=((S.on?1:0)-on)*(1-Math.exp(-dt*(S.on?1.1:1.7)));flare*=Math.exp(-dt*2.2);lean+=(to*.6+.10*Math.sin(t*.41)+.06*Math.sin(t*1.13)-lean)*(1-Math.exp(-dt*2));late+=dt;if(on>.01||!cold){if(late>1/31){air(Math.min(late,1/24));late=0}cold=on<=.01&&q.every(h=>h<.02)}beat=1+.10*Math.sin(t*9.1)*Math.sin(t*3.7)+.07*Math.sin(t*13.7+1)+.22*flare;smoke+=((S.on?0:1)-smoke)*(1-Math.exp(-dt*.7));if(on>.5&&r()<dt*3)sparks.push({x:(r()-.5)*.6,y:.2+.4*r(),vx:(r()-.5)*.3,vy:.7+.7*r(),l:1+1.4*r(),t:0,s:.5+.7*r(),p:r()*TAU});
      for(let i=sparks.length;i--;){const a=sparks[i];a.t+=dt;a.vx+=((lean*.9+.55*Math.sin(t*3.1+a.p+a.y*5))-a.vx)*dt*1.6;a.vy+=(.62-a.vy)*dt*1.1;a.x+=a.vx*dt;a.y+=a.vy*dt;if(a.t>a.l)sparks.splice(i,1)}if(sparks.length>90)sparks.splice(0,sparks.length-90)},
    paint(g,w,h,t){
      const {x,y,R}=place(w,h),{back,front,ember}=set(g,w,h),lit=on*beat;burn();
      g.globalCompositeOperation='lighter';soft(g,x,y-R*.9,w*.85,h*.46,'#ff7a2a',.30*lit+.03);soft(g,x,y+R*.28,w*.72,R*.62,'#ff8a3a',.42*lit+.08);g.globalCompositeOperation='source-over';
      g.drawImage(back,0,0,w,h);g.globalCompositeOperation='lighter';g.globalAlpha=clamp(.42+.5*on+.14*Math.sin(t*1.7)*(1-on*.5));g.drawImage(ember,0,0,w,h);
      const fw=R*2.5,fh=Math.min(y-58,R*2.9);g.imageSmoothingQuality='high';g.globalAlpha=.30;g.drawImage(flame,x-fw*.60,y+R*.13-fh*1.05,fw*1.20,fh*1.08);g.globalAlpha=.94;g.globalCompositeOperation='source-over';g.drawImage(flame,x-fw/2,y+R*.10-fh,fw,fh);g.globalAlpha=1;g.globalCompositeOperation='source-over';g.drawImage(front,0,0,w,h);
      // The light of the fire on the wood and the stones in front of it
      g.save();g.globalCompositeOperation='lighter';g.globalAlpha=clamp(.12+.55*lit);g.drawImage(ember,0,0,w,h);soft(g,x,y+R*.06,R*1.25,R*.34,'#ff7a2c',.34*lit);g.restore();
      if(smoke>.05){g.lineCap='round';for(let i=0;i<22;i++){const v=(i/22+t*.05)%1,o=Math.sin(v*PI)*(1-v*.5)*.085*smoke;soft(g,x+Math.sin(v*5.2-t*.55)*R*.20*v+lean*R*v*1.2,y-R*.34-v*R*1.8,R*(.05+.20*v),R*(.10+.16*v),'#d9cdc8',o)}}
      g.globalCompositeOperation='lighter';for(const a of sparks){const o=clamp((a.l-a.t)*2)*(.65+.35*Math.sin(t*17+a.p)),X=x+a.x*R,Y=y-a.y*R*1.25;if(Y<56)continue;g.strokeStyle=`rgba(255,${170+60*o|0},${90+70*o|0},${o})`;g.lineWidth=a.s*1.25;g.lineCap='round';g.beginPath();g.moveTo(X,Y);g.lineTo(X-a.vx*R*.035,Y+a.vy*R*.045);g.stroke();soft(g,X,Y,a.s*4,a.s*4,'#ff8a30',.35*o)}g.globalCompositeOperation='source-over';
    }};
}

// ---- a night in the meadow: a moon, grass that moves in the dark, a cricket that lifts its wings when it sings, and small lights
export function night(S={}){
  const r=seeded(53),flies=Array.from({length:11},(_,n)=>({x:r(),y:.42+.40*r(),a:r()*TAU,s:.5+.6*r(),p:r()*TAU,b:0,z:.6+.7*r(),w:3+3*r(),n})),blades=[];let on=0,sing=0,T=0,nudge=0,last=null;
  for(let n=0;n<66;n++){const u=r();blades.push({x:u,l:.10+.20*r(),b:(r()-.5)*.8,w:.6+.8*r(),p:r()*TAU,o:0,v:0,z:n<38?0:1})}blades.sort((a,b)=>a.z-b.z);
  const scene=kept((k,w,h)=>({back:still(w,h,k,g=>{const q=seeded(77);g.fillStyle=slide(g,0,0,0,h,[0,'#10184a'],[.45,'#27307a'],[.74,'#4a4a9a'],[1,'#2a2c66']);g.fillRect(0,0,w,h);for(let n=0;n<74;n++){const x=q()*w,y=q()*h*.62;if(y<70&&x<w*.62)continue;g.fillStyle=`rgba(235,240,255,${.10+.55*q()**2})`;g.beginPath();g.arc(x,y,.35+.75*q(),0,TAU);g.fill()}
      const mx=w*.72,my=h*.27,R=w*.105;soft(g,mx,my,R*6,R*6,'#a9b8ff',.26);soft(g,mx,my,R*2.6,R*2.6,'#fff2d2',.40);const m=g.createRadialGradient(mx-R*.3,my-R*.35,R*.1,mx,my,R*1.05);m.addColorStop(0,'#fffdf2');m.addColorStop(.7,'#fbebc4');m.addColorStop(1,'#e7cf9c');g.fillStyle=m;g.beginPath();g.arc(mx,my,R,0,TAU);g.fill();g.save();g.beginPath();g.arc(mx,my,R,0,TAU);g.clip();for(const [a,b,e,o] of [[-.30,-.25,.30,.17],[.10,-.38,.20,.13],[.30,.02,.27,.15],[-.10,.22,.34,.12],[-.48,.15,.18,.12],[.18,.52,.20,.11]])soft(g,mx+a*R,my+b*R,e*R*1.5,e*R*1.3,'#8d7a5e',o*2.1);g.restore();
      // Hills, mist between them, and trees far away
      for(const [y,c,a,n] of [[.62,'#39408c',.030,5],[.69,'#2b3177',.036,3.4]]){g.fillStyle=c;g.beginPath();g.moveTo(0,h);for(let x=0;x<=w+4;x+=4)g.lineTo(x,h*(y+a*Math.sin(x/w*n+n)+a*.35*Math.sin(x/w*n*2.7)));g.lineTo(w,h);g.fill()}g.filter=`blur(${h*.022}px)`;g.fillStyle='#8f9be04d';g.beginPath();g.ellipse(w*.45,h*.735,w*.62,h*.030,0,0,TAU);g.fill();g.filter='none';
      const y=h*.70;for(let n=0;n<16;n++){const x=w*(n/15+.04*(q()-.5)),e=w*(.030+.030*q());g.fillStyle='#1d2358';for(let i=0;i<5;i++){g.beginPath();g.ellipse(x+(q()-.5)*e*1.6,y-e*(.3+q()*.9),e*(.5+.3*q()),e*(.5+.35*q()),0,0,TAU);g.fill()}}g.fillStyle=slide(g,0,h*.70,0,h,'#1c2259','#10143c','#0a0d2a');g.beginPath();g.moveTo(0,h);for(let x=0;x<=w+4;x+=4)g.lineTo(x,h*(.712+.010*Math.sin(x/w*6)));g.lineTo(w,h);g.fill()})}));
  /** One blade of grass, thick below and thin above, with the moon on its edge. */
  function blade(g,x,y,tx,ty,e,dark,rim,o){const mx=x+(tx-x)*.25,my=mix(y,ty,.62);g.fillStyle=dark;g.beginPath();g.moveTo(x-e,y);g.quadraticCurveTo(mx-e*.8,my,tx,ty);g.quadraticCurveTo(mx+e*.8,my,x+e,y);g.fill();g.strokeStyle=rim;g.globalAlpha=o;g.lineWidth=.8;g.beginPath();g.moveTo(x+e*.8,y);g.quadraticCurveTo(mx+e*.7,my,tx,ty);g.stroke();g.globalAlpha=1}
  function cricket(g,x,y,e,a,t){
    g.save();g.translate(x,y);g.rotate(a);g.lineCap='round';g.lineJoin='round';const body='#1a1430',lit='#c9d2ff',rub=sing>0?Math.sin(t*118)*Math.min(1,sing*9):0,leg=(pts,w,c=body)=>{g.strokeStyle=c;g.lineWidth=w;g.beginPath();pts.forEach(([X,Y],n)=>g[n?'lineTo':'moveTo'](X*e,Y*e));g.stroke()};
    for(const n of [0,1]){const s=Math.sin(t*(1.1+n*.4)+n*2)*.10;g.strokeStyle='#8f9ad8';g.lineWidth=.8;g.beginPath();g.moveTo(.86*e,-.42*e);g.bezierCurveTo((1.2+s)*e,(-.9-n*.1)*e,(1.75+s)*e,(-1.15+s-n*.18)*e,(2.35-n*.25+s)*e,(-.92+s*2-n*.34)*e);g.stroke()}
    leg([[.42,-.10],[.62,.02],[.70,.26]],e*.07);leg([[.10,-.06],[.22,.06],[.16,.27]],e*.07);leg([[-.72,-.16],[-1.35,-.02]],e*.05);leg([[-.72,-.20],[-1.32,-.16]],e*.04);
    const skin=g.createLinearGradient(0,-e*.62,0,e*.1);skin.addColorStop(0,'#7a78b8');skin.addColorStop(.25,'#3b3468');skin.addColorStop(1,'#130e26');g.fillStyle=skin;g.beginPath();g.ellipse(-.14*e,-.24*e,.70*e,.235*e,-.03,0,TAU);g.fill();g.beginPath();g.ellipse(.52*e,-.30*e,.24*e,.25*e,0,0,TAU);g.fill();g.beginPath();g.ellipse(.77*e,-.30*e,.185*e,.205*e,.2,0,TAU);g.fill();
    for(const n of [1,0]){g.save();g.translate(.40*e,-.42*e);g.rotate(.06+n*.05+(sing>0?.17:0)+rub*(n?.05:-.05));g.fillStyle=n?'#2f2a5c':slide(g,0,-e*.10,0,e*.25,'#9aa0dc','#4c4888','#2a2450');g.beginPath();g.moveTo(0,0);g.bezierCurveTo(-.35*e,-.16*e,-.95*e,-.10*e,-1.22*e,.10*e);g.bezierCurveTo(-.85*e,.20*e,-.30*e,.20*e,0,.10*e);g.fill();g.strokeStyle='#cdd5ff66';g.lineWidth=.6;for(let i=1;i<4;i++){g.beginPath();g.moveTo(-.06*e,.015*e*i);g.quadraticCurveTo(-.6*e,(-.07+.05*i)*e,-1.08*e,(.05+.025*i)*e);g.stroke()}g.restore()}
    leg([[-.30,-.14],[-.78,-.80]],e*.155);leg([[-.32,-.20],[-.79,-.83]],e*.045,'#8f97d6');leg([[-.78,-.80],[-1.02,.14],[-1.20,.20]],e*.062);
    g.fillStyle='#0a0818';g.beginPath();g.arc(.84*e,-.35*e,.055*e,0,TAU);g.fill();g.fillStyle='#fff';g.beginPath();g.arc(.86*e,-.37*e,.020*e,0,TAU);g.fill();g.strokeStyle=lit;g.globalAlpha=.7;g.lineWidth=.9;g.beginPath();g.ellipse(.77*e,-.30*e,.185*e,.205*e,.2,-2.5,-.5);g.stroke();g.beginPath();g.ellipse(.52*e,-.30*e,.24*e,.25*e,0,-2.3,-.9);g.stroke();g.restore()}
  return{
    /** who: 0 is the one that sits here, the others are somewhere in the grass. */
    chirp(who=0){if(!who){sing=.42;nudge+=.5}},point(x,y,inside){last=inside?[x,y]:null},quiet:()=>false,
    step(dt,t){T=t;on+=((S.on?1:0)-on)*(1-Math.exp(-dt*1.2));sing=Math.max(0,sing-dt);nudge*=Math.exp(-dt*3);const wind=.35+.35*Math.sin(t*.37)+.18*Math.sin(t*.93+1);
      for(const a of blades){const near=last?Math.exp(-(((last[0]-a.x)/.09)**2))*(last[1]>.55?1:0):0,aim=wind*(.6+.4*Math.sin(t*1.3+a.x*5+a.p*.2))*.34+near*(a.x<last?.[0]?-.7:.7);a.v+=((aim-a.o)*26-a.v*3.4)*dt;a.o+=a.v*dt}
      for(const f of flies){f.a+=dt*(1.1*Math.sin(t*.43*f.s+f.p)+.7*Math.sin(t*1.07+f.p*2));f.x+=Math.cos(f.a)*dt*.055*f.s;f.y+=Math.sin(f.a)*dt*.035*f.s+(.62-f.y)*dt*.05;if(f.x<.04)f.x+=(.06-f.x)*dt*3,f.a=0;if(f.x>.96)f.x-=(f.x-.94)*dt*3,f.a=PI;f.y=clamp(f.y,.36,.90);const c=(t+f.p*3)%f.w,b=c<1.5?Math.sin(c/1.5*PI)**1.5:0;f.b+=(b-f.b)*(1-Math.exp(-dt*9))}},
    paint(g,w,h,t){
      const {back}=scene(g,w,h);g.drawImage(back,0,0,w,h);const loud=.5+.7*(S.loud??.7),lights=()=>{g.globalCompositeOperation='lighter';for(const f of flies){const o=f.b*on*Math.min(1,loud*1.2-(f.n/14)*.3);if(o<.02)continue;const x=f.x*w,y=f.y*h,e=f.z*w*.012;soft(g,x,y,e*9,e*9,'#b7e04a',.30*o);soft(g,x,y,e*3,e*3,'#e2ff7a',.75*o);g.fillStyle=`rgba(255,255,214,${o})`;g.beginPath();g.arc(x,y,e*.62,0,TAU);g.fill()}g.globalCompositeOperation='source-over'};
      const grass=z=>{for(const a of blades)if(a.z===z){const x=a.x*w*1.06-w*.03,y=h+4,l=h*(z?a.l*.95+.04:a.l*.9+.17);blade(g,x,y,x+(a.b+a.o)*l*.62,y-l,w*(z?.011:.008)*a.w,z?'#070a22':'#131a4a',z?'#93a4ee':'#6476cc',z?.55:.32)}};
      grass(0);lights();
      // The leaf it sits on, bent by its weight
      const s=.02*Math.sin(t*.8)+.012*Math.sin(t*1.9)+nudge*.004,X=w*.34,Y=h*(.665+s*.25),ex=w*.94,ey=h*(.70+s);g.fillStyle=slide(g,0,Y,0,Y+h*.10,'#4d62b8','#232f78','#0d1238');g.beginPath();g.moveTo(-6,h*1.0);g.bezierCurveTo(w*.02,h*.80,w*.12,Y+h*.012,X+w*.06,Y);g.bezierCurveTo(w*.60,Y-h*.022,w*.80,Y-h*.010,ex,ey);g.bezierCurveTo(w*.78,Y+h*.022,w*.58,Y+h*.024,X+w*.08,Y+h*.050);g.bezierCurveTo(w*.18,Y+h*.10,w*.12,h*.90,w*.10,h*1.02);g.closePath();g.fill();g.strokeStyle='#b9c6ff8c';g.lineWidth=1;g.beginPath();g.moveTo(w*.05,h*.86);g.bezierCurveTo(w*.10,h*.76,w*.18,Y+h*.012,X+w*.06,Y+.5);g.bezierCurveTo(w*.60,Y-h*.021,w*.80,Y-h*.009,ex-2,ey);g.stroke();
      cricket(g,w*.50,Y-h*.0165,w*.118,-.02+s*.4,t);grass(1);
    }};
}

// ---- a piano seen from the bench: polished wood that mirrors the keys, a strip of felt, and keys that go down when their note is heard
export function piano(S={}){
  const press=new Map;let on=0,glint=0,pn=-1,held=null,was=null;const BLACK=[1,2,4,5,6];   // After these white keys of an octave stands a black one.
  const plan=(w,h)=>{const n=Math.max(12,Math.round(w/20.5)),e=w/n,y=Math.round(h*.40),low=h-96;return{n,e,y,low,cut:y+(low-y)*.62}};
  /** Which key a note of the piano falls on: what lies outside of the picture is moved by whole octaves. */
  const keyOf=(m,n)=>{const whole=Math.floor(n/7)*12;let k=m-48;while(k<0)k+=12;while(k>=whole)k-=12;const o=Math.floor(k/12),s=k%12,white=[0,,1,,2,3,,4,,5,,6][s];return white!==undefined?{w:o*7+white}:{b:o*7+{1:1,3:2,6:4,8:5,10:6}[s]}};
  const wood=(g,x,y,w,h,seed,c)=>{const q=seeded(seed);g.save();g.beginPath();g.rect(x,y,w,h);g.clip();g.fillStyle=slide(g,0,y,0,y+h,...c);g.fillRect(x,y,w,h);for(let n=0;n<h*.55;n++){const Y=y+q()*h,o=q()*9;g.strokeStyle=q()<.6?`rgba(20,6,2,${.05+.13*q()})`:`rgba(255,190,130,${.02+.06*q()})`;g.lineWidth=.5+1.1*q();g.beginPath();g.moveTo(x-5,Y);g.bezierCurveTo(x+w*.3,Y+3*Math.sin(o),x+w*.65,Y+3*Math.cos(o),x+w+5,Y+2*Math.sin(o*2));g.stroke()}g.restore()};
  const body=kept((k,w,h,night)=>{const p=plan(w,h);return still(w,h,k,g=>{const top=74;
    g.save();g.shadowColor=night?'#000b':'#3a1c0a66';g.shadowBlur=22*k;g.shadowOffsetY=-2*k;g.fillStyle='#3a1a10';g.fillRect(-20,top+4,w+40,h);g.restore();
    // The top board with its round edge, then the lid that is folded back
    wood(g,0,top,w,15,4,['#9a5534','#6d3520','#3d190e']);g.fillStyle='#ffdcb48c';g.fillRect(0,top+.6,w,1.2);wood(g,0,top+15,w,p.y-top-15,9,['#2a110b','#4a2114','#5c2a19']);g.fillStyle=slide(g,0,top+15,0,top+30,'#0009','#0000');g.fillRect(0,top+15,w,15);
    // A lamp somewhere on the left is mirrored in the polish
    g.save();g.beginPath();g.rect(0,top+15,w,p.y-top-15);g.clip();soft(g,w*.24,top+30,w*.34,16,'#ffd9a8',night?.26:.40);soft(g,w*.24,top+28,w*.12,6,'#fff3df',night?.4:.6);g.restore();
    // The board under the keys, where the hands rest
    wood(g,0,p.low+6,w,h-p.low,14,[[0,'#2c120b'],[.10,'#7a3f27'],[.20,'#63301d'],[1,'#3f1b10']]);g.fillStyle='#ffd3a670';g.fillRect(0,p.low+15,w,1);soft(g,w*.28,p.low+26,w*.42,9,'#ffc890',.20)})});
  return{
    /** A note is heard: pitch and force as the player tells them, 0 to 1, secs until the finger lifts. */
    note({pitch=.5,force=.4,secs=.7}={}){if(pn<0)return;const m=Math.round(36+50*pitch),k=keyOf(m,pn),id=k.w!==undefined?'w'+k.w:'b'+k.b,a=press.get(id)||{p:0,v:0};a.until=secs;a.f=.62+.5*force;press.set(id,a);glint=Math.min(1,glint+.25)},
    /** With the pointer over a key it gives a little, as under a finger. */
    point(x,y,inside){held=inside&&y>.4&&y<.74?x:null},quiet:()=>!S.on&&on<.01&&!press.size&&held==null&&pn>=0&&was===!!S.night,
    step(dt,t,w,h){pn=plan(w,h).n;on+=((S.on?1:0)-on)*(1-Math.exp(-dt*2));glint*=Math.exp(-dt*1.4);if(held!=null){const id='w'+Math.min(pn-1,Math.floor(held*pn)),a=press.get(id)||{p:0,v:0};a.until=Math.max(a.until||0,.06);a.f=a.f||.55;press.set(id,a)}
      for(const [id,a] of press){a.until-=dt;const to=a.until>0?a.f:0;a.v+=((to-a.p)*(to?900:320)-a.v*(to?46:27))*dt;a.p+=a.v*dt;if(a.until<=0&&Math.abs(a.p)<.004&&Math.abs(a.v)<.05)press.delete(id)}},
    paint(g,w,h){
      const p=plan(w,h),{n,e,y,low,cut}=p,night=was=!!S.night,down=id=>clamp(press.get(id)?.p||0,-.05,1.2),dim=night?[.84,.77,.66]:[1,1,1],ivory=(a,o=1)=>rgb(hex(a).map((c,n)=>c*dim[n]),o);g.drawImage(body(g,w,h,night),0,0,w,h);
      const lip=11,key=(g,flip)=>{for(let i=0;i<n;i++){const d=down('w'+i),x=i*e,Y=d*4.2;
          g.fillStyle=slide(g,0,y,0,low,[0,ivory('#c9bfae')],[.10,ivory('#ece5d8')],[.60,ivory('#fbf7ee')],[1,ivory('#fffdf8')]);box(g,x+.3,y,e-.6,low-y+Y,[0,0,2.2,2.2]);g.fill();if(flip)continue;
          if(d>.01){g.fillStyle=slide(g,0,y,0,low+Y,'#2a180c00',`rgba(70,44,24,${.20*d})`);g.fillRect(x+.5,y,e-1,low-y+Y);const s=`rgba(48,28,14,${.44*d})`;g.fillStyle=slide(g,x,0,x+5,0,s,'#30180c00');g.fillRect(x,y,5,low-y);g.fillStyle=slide(g,x+e,0,x+e-3.5,0,s,'#30180c00');g.fillRect(x+e-3.5,y,3.5,low-y)}
          g.fillStyle=night?'#ffe9c890':'#ffffffb0';g.fillRect(x+1.2,low+Y-1.6,e-2.4,1.1);g.fillStyle=slide(g,0,low+Y,0,low+Y+lip,ivory('#e6ddcc'),ivory('#b8aa93'),ivory('#8d7c65'));g.fillRect(x+.8,low+Y,e-1.6,Math.max(0,lip-Y));g.fillStyle='#3a22122e';g.fillRect(x-.4,y,.8,low-y+4)}};
      // What the polish shows of them, upside down and dim
      g.save();g.beginPath();g.rect(0,y-34,w,33);g.clip();g.globalAlpha=.17+.10*glint;g.translate(0,2*y-3);g.scale(1,-1);key(g,true);g.fillStyle='#150807';for(let i=0;i<n;i++)if(BLACK.includes(i%7||7)&&i)g.fillRect(i*e-e*.29,y,e*.58,60);g.restore();g.fillStyle=slide(g,0,y-36,0,y-10,'#3d1a10','#3d1a1000');g.fillRect(0,y-36,w,28);
      key(g,false);
      // Black keys, with the light along their edge and their shadow on the white ones
      for(let i=1;i<n;i++){if(!BLACK.includes(i%7||7))continue;const d=down('b'+i),b=e*.60,x=i*e-b/2+({1:-.07,2:.07,4:-.09,5:0,6:.09}[i%7])*e,Y=d*3.4,end=cut+Y;g.fillStyle=`rgba(40,22,12,${.34-.16*d})`;g.beginPath();g.moveTo(x+b,y);g.lineTo(x+b+5-3*d,y+8);g.lineTo(x+b+5-3*d,end+5-3*d);g.lineTo(x+3,end+5-3*d);g.lineTo(x,end-3);g.fill();
        g.fillStyle=slide(g,x,0,x+b,0,'#3c3431','#14100f','#080606');box(g,x,y,b,end-y,[0,0,3,3]);g.fill();const t=b*.17;g.fillStyle=slide(g,0,y,0,end-7,[0,'#0f0c0c'],[.5,'#2b2524'],[.86,'#4a4240'],[1,'#6b615d']);box(g,x+t,y,b-2*t,end-y-8,[0,0,2.5,2.5]);g.fill();g.fillStyle=slide(g,0,end-8,0,end,'#2c2523','#0a0808');box(g,x+t*.5,end-8,b-t,7.4,[2,2,3,3]);g.fill();g.fillStyle=`rgba(255,238,214,${.42-.2*d})`;box(g,x+t+1,y+7,1.3,end-y-20,1);g.fill()}
      // Felt, and the shade of the board above
      g.fillStyle=slide(g,0,y-3,0,y+3,'#a02a2c','#6d1418');g.fillRect(0,y-3,w,5);g.fillStyle=slide(g,0,y+2,0,y+24,'#1a0a0580','#1a0a0500');g.fillRect(0,y+2,w,22);g.fillStyle=slide(g,0,low+7,0,low+13,'#2c120b00','#2c120b');g.fillRect(0,low+7,w,5);
    }};
}
