// The purse: soft leather in a frame of brass with a kiss clasp. It opens for whoever writes down a spending, the coins leave through its mouth, and it hangs slacker the less is left.
import {PI,TAU,mix,clamp,smooth,seeded,hex,soft} from './draw.js';
import {pixels,noise,cloudy,still} from './sill.js';
import {mint} from './jars.js';
const L=(l=>l.map(v=>v/Math.hypot(...l)))([-.46,-.60,.66]),FORM=v=>v<.46?.80+.32*Math.sin(v/.46*PI/2):1.12*Math.pow(Math.max(0,1-Math.pow((v-.46)/.54,2.5)),1/2.2),HEAD=.30;
/** The leather for one fullness: pleats that run together at the frame, grain, a seam, and folds where it hangs empty. */
function leather(R,f,z,night){
  const tall=R*(1.16+.30*f),wide=mix(.93,1.05,f),W=R*2.6,up=R*(HEAD+.06),H=tall+up+4,cx=W/2,base=hex('#a5303f'),q=night?.72:1,half=v=>FORM(v)*R*wide;
  const c=pixels(W,H,z,(x,y)=>{
    const v=(y-up)/tall,r=v<0?R*.80*wide*Math.pow(Math.max(0,1-Math.pow(-v*tall/(R*HEAD),3)),1/3)+1:half(clamp(v)),u=(x-cx)/(r||1),o=clamp((1-Math.abs(u))*r*z+.4)*clamp((1-v)*tall*z*.7);if(o<=0)return null;
    const V=clamp(v),k=Math.sqrt(Math.max(0,1-u*u)),slope=(half(Math.min(1,V+.02))-half(Math.max(0,V-.02)))/(.04*tall),fan=Math.sin((u+.02*Math.sin(V*9))*mix(27,15,V)+1.1),deep=Math.exp(-V*4.4)*.62,sag=(1-f)*.34*Math.sin(u*4.2+V*4.4+1.4)*smooth(V*3),g=cloudy(x*.055,y*.055,2)-.5,fine=(noise(x*.62,y*.62)-.5)*.6+(noise(x*1.3+7,y*1.3)-.5)*.4;
    let nx=u*.92+deep*fan+sag+g*.24+fine*.20,ny=-slope*.42-.10+V*V*.72-(1-f)*.22*Math.sin(V*11+u*2.2)+fine*.16,nz=k+.24;const l=Math.hypot(nx,ny,nz);nx/=l;ny/=l;nz/=l;
    const d=Math.max(0,nx*L[0]+ny*L[1]+nz*L[2]),hx=L[0],hy=L[1],hz=L[2]+1,hl=Math.hypot(hx,hy,hz),s=Math.pow(Math.max(0,(nx*hx+ny*hy+nz*hz)/hl),18)*.30+Math.pow(Math.max(0,(nx*hx+ny*hy+nz*hz)/hl),110)*.30,rim=.34*Math.pow(1-clamp(nz),2.4)*(u>0?1:.5),under=.20*smooth((V-.62)/.38)*k,ao=1-.42*Math.exp(-Math.max(0,V)*13)-.12*deep*(1-fan);
    // Two seams run down from the frame
    const e=Math.abs(Math.abs(u)-.80),seam=smooth((.030-e)/.018)*smooth(V*9)*smooth((.93-V)*9),stitch=e<.016&&((y*.42)%2+2)%2<1.25&&V>.06&&V<.92?1:0,m=(.34+.86*d+under+rim)*ao*(1-.38*seam)*q;let c0=base[0]*m+255*s*q,c1=base[1]*m+214*s*q,c2=base[2]*m+190*s*q;if(stitch){const w=(.55+.6*d)*q;c0=mix(c0,240*w,.8);c1=mix(c1,205*w,.8);c2=mix(c2,150*w,.8)}return[c0,c1,c2,o]});
  return{c:still(c),w:W,h:H,cx,up};
}
/** S: {full: 0..1, night, box?(w, h) -> {x, y, R}}. open(on) for the one who writes, spend(n) lets n coins jump out, take() puts one back. */
export function purse(S){
  const r=seeded(31),art=new Map,out=[];let coin=null,want=0,o=0,ov=0,tilt=0,tv=0,sq=0,sv=0,f=null,last=null,z=1,dark=null,rest=0,queue=0,wait=0,P=null;
  const box=(w,h)=>S.box?.(w,h)||{x:w*.5,y:h*.44,R:Math.min(w*.30,h*.24)},arch=(g,cx,y,a,b,back)=>{for(let n=0;n<=36;n++){const t=PI*n/36,c=Math.cos(t),s=Math.sin(t),x=cx-Math.sign(c)*Math.pow(Math.abs(c),2/3)*a,Y=y-Math.pow(s,2/3)*b;g[n||back?'lineTo':'moveTo'](x,Y)}},arcBack=(g,cx,y,a,b)=>{for(let n=36;n>=0;n--){const t=PI*n/36,c=Math.cos(t),s=Math.sin(t);g.lineTo(cx-Math.sign(c)*Math.pow(Math.abs(c),2/3)*a,y-Math.pow(s,2/3)*b)}};
  const brass=(g,cx,y,a,b,R)=>{const q=g.createLinearGradient(cx-a,y-Math.abs(b),cx+a,y+R*.1),w=R*.105,k=dark?.8:1,col=(c)=>c;for(const [p,c] of [[0,'#fff0b8'],[.16,'#e9b84c'],[.36,'#fff3c4'],[.52,'#d49a34'],[.74,'#a8701f'],[.88,'#e4b04a'],[1,'#7d4d12']])q.addColorStop(p,col(c));const line=(c,lw,dy)=>{g.strokeStyle=c;g.lineWidth=lw;g.lineCap='round';g.lineJoin='round';g.beginPath();arch(g,cx,y+dy,a,b);g.stroke()};line('#4a2a08',w+2.2,.6);line(q,w,0);line('rgba(255,252,226,.75)',w*.20,-w*.24);line('rgba(84,46,6,.45)',w*.18,w*.34);g.globalAlpha=1;if(k<1){line('rgba(10,14,30,.22)',w,0)}};
  const ball=(g,x,y,R)=>{soft(g,x+R*.35,y+R*.8,R*1.3,R*.9,'#2a0a08',.4);const q=g.createRadialGradient(x-R*.38,y-R*.42,R*.05,x,y,R);q.addColorStop(0,'#fffbe6');q.addColorStop(.28,'#f6cf6a');q.addColorStop(.68,'#bd8026');q.addColorStop(1,'#653a0a');g.fillStyle=q;g.beginPath();g.arc(x,y,R,0,TAU);g.fill()};
  return{
    get opened(){return want>0},open(on){if(!!on!==!!want){want=on?1:0;rest=0;if(!on)sv+=2.2}},
    spend(n=2){queue+=Math.min(7,n);wait=o>.5?0:.16;rest=0},shake(){tv+=2.4;rest=0},
    point(x,y,on){if(on&&last&&P){const d=clamp((x-last[0])*22,-1.6,1.6);if(Math.abs(d)>.01){tv+=d*.42;sv+=Math.abs(d)*.25;rest=0}}last=on?[x,y]:null},
    /** Its place or what is in it has changed. */
    wake(){rest=0},
    quiet(){return rest>.5&&dark===!!S.night&&Math.abs(clamp(S.full)-(f??2))<.02},
    step(dt,t,w,h){
      P=box(w,h);const to=clamp(S.full??.6);f??=to;f+=(to-f)*(1-Math.exp(-dt*2.4));const held=queue?1:want;
      ov+=((held-o)*150-ov*(held?17:20))*dt;o+=ov*dt;if(o<0){o=0;if(ov<-1.4)sv+=1.1;ov*=-.2}tv+=(-tilt*70-tv*4.6)*dt;tilt+=tv*dt;sv+=(-sq*190-sv*9)*dt;sq+=sv*dt;
      if(queue&&(wait-=dt)<=0&&o>.45){queue--;wait=.10;const s=out.length%2?1:-1;out.push({x:P.x+(r()-.5)*P.R*.5,y:P.y-P.R*.12,vx:s*(110+r()*150),vy:-P.R*(3.5+.6*r()),a:r()*3,va:s*(3+5*r()),t:0,w:r()*6,R:P.R*.19,tone:r()<.7?0:1,floor:P.y+P.R*(1.46+.10*r()),hop:0});sv-=1.3}
      for(let n=out.length;n--;){const c=out[n];c.t+=dt;c.vy+=P.R*13*dt;c.x+=c.vx*dt;c.y+=c.vy*dt;c.a+=c.va*dt;if(c.y>c.floor&&c.vy>0){c.y=c.floor;c.vy*=-.36;c.vx*=.6;c.va*=.5;c.hop++;if(c.hop>2)c.vy=0}if(c.t>1.9)out.splice(n,1)}
      const e=Math.abs(ov)+Math.abs(tv)+Math.abs(sv)+Math.abs(tilt)+Math.abs(sq)*3+Math.abs(held-o)+Math.abs(to-f)*4+out.length+queue;rest=e<.02?rest+dt:0;
    },
    paint(g){
      if(!P)return;const Z=g.getTransform().a||1;if(Z!==z||dark!==!!S.night){z=Z;dark=!!S.night;art.clear();coin=null}coin??=mint(z,dark?.82:1);const {x,y,R}=P,k=Math.round(clamp(f)*8)/8,key=k+'|'+Math.round(R),a=R*.80*mix(.93,1.05,k),tall=R*(1.16+.30*k);let body=art.get(key);if(!body){if(art.size>12)art.clear();art.set(key,body=leather(R,k,z,dark))}
      soft(g,x+R*.16,y+tall+R*.02,R*1.25,R*.17,dark?'#000000':'#5a3a08',dark?.55:.36);
      const coins=front=>{for(const c of out){if((c.vy>0&&c.t>.12)!==front)continue;const lie=c.hop>1,q=lie?.34:Math.max(.24,Math.abs(Math.cos(c.t*11+c.w))),p=coin(c.R,c.tone,q,lie?0:c.a);if(front&&c.hop)soft(g,c.x+2,c.floor+c.R*.30,c.R*1.1,c.R*.3,'#4a2c06',.4*clamp((1.9-c.t)*3));g.save();g.globalAlpha=clamp((1.9-c.t)*3);g.translate(c.x,c.y);g.rotate(lie?0:((c.a%PI)+PI*1.5)%PI-PI/2);g.drawImage(p.c,-p.w/2,-p.up,p.w,p.h);g.restore()}};
      g.save();g.translate(x,y+tall);g.rotate(tilt*.10);g.scale(1+sq*.10,1-sq*.13);g.translate(-x,-y-tall);
      const bb=R*(HEAD+.40*o),fb=R*(HEAD-.46*o),mouth=()=>{g.beginPath();arch(g,x,y,a,bb);arcBack(g,x,y,a,fb);g.closePath()};
      if(o>.01){   // The mouth: lining of dark silk, the coins that are in it
        g.save();mouth();g.clip();const q=g.createLinearGradient(0,y-bb,0,y-fb+4);q.addColorStop(0,dark?'#3f1a22':'#6d2a35');q.addColorStop(.5,'#3a1219');q.addColorStop(1,'#1d080c');g.fillStyle=q;g.fillRect(x-a-4,y-bb-4,2*a+8,bb-fb+12);g.strokeStyle='rgba(255,170,160,.10)';g.lineWidth=1.4;for(let n=-6;n<=6;n++){g.beginPath();g.moveTo(x+n*a*.15,y-bb);g.lineTo(x+n*a*.10,y-fb);g.stroke()}
        const n=Math.round(3+7*k),s=seeded(8);for(let j=0;j<n;j++){const row=j%2,cx=x+((j+.5)/n-.5)*a*1.5+(s()-.5)*6,cy=y-fb-R*(row?.06:.17)+(1-k)*R*.12,p=coin(R*.20,j%4===2?1:0,.34+.4*s(),(s()-.5)*.9);g.save();g.translate(cx,cy);g.rotate((s()-.5)*.9);g.drawImage(p.c,-p.w/2,-p.h/2,p.w,p.h);g.restore()}
        const d=g.createLinearGradient(0,y-bb,0,y-bb+R*.26);d.addColorStop(0,'rgba(20,4,8,.62)');d.addColorStop(1,'rgba(20,4,8,0)');g.fillStyle=d;g.fillRect(x-a-4,y-bb-4,2*a+8,R*.3);g.restore();
        brass(g,x,y,a,bb,R);ball(g,x+R*.055,y-bb-R*.07,R*.082)}
      coins(false);
      // The leather hangs from the front of the frame
      g.save();g.beginPath();arch(g,x,y,a+R*.02,fb+R*.02);g.lineTo(x+R*1.5,y);g.lineTo(x+R*1.5,y+tall+9);g.lineTo(x-R*1.5,y+tall+9);g.lineTo(x-R*1.5,y);g.closePath();g.clip();g.drawImage(body.c,x-body.cx,y-body.up,body.w,body.h);g.restore();
      brass(g,x,y,a,fb,R);if(o<=.01)ball(g,x+R*.062,y-fb-R*.075,R*.082);ball(g,x-R*.062*(1-o),y-fb-R*.06*(1-.4*o),R*.088);for(const s of [-1,1]){const p=g.createRadialGradient(x+s*a-1.5,y-1.5,.5,x+s*a,y,R*.075);p.addColorStop(0,'#fff4c8');p.addColorStop(.5,'#d59d3a');p.addColorStop(1,'#6d420e');g.fillStyle=p;g.beginPath();g.arc(x+s*a,y,R*.075,0,TAU);g.fill()}
      g.restore();coins(true);
    }};
}
