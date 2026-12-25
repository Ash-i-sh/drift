import {PI,TAU,mix,clamp,seeded,table,soft,outline} from './draw.js';
/** A carafe with water that sloshes, lemon and mint that float. level 0..1 */
export function carafe(S){
  const shape=table([[0,.60],[.05,.70],[.27,.92],[.46,.80],[.66,.43],[.80,.36],[.93,.42],[1,.50]]),N=56,y=new Float32Array(N),v=new Float32Array(N),r=seeded(7);let level=S.level??.4,to=level,pour=0,tilt=0,tv=0,lean=0,last=null;const drops=[],bubbles=[];
  const bits=[{k:'lemon',x:-.34,v:0,a:.3,w:.4},{k:'lemon',x:.3,v:0,a:2.1,w:-.3},{k:'mint',x:.02,v:0,a:.8,w:.2},{k:'mint',x:.52,v:0,a:3.9,w:.1}];
  const lemon=(g,R,a)=>{g.save();g.rotate(a);g.fillStyle='#f2c230';g.beginPath();g.arc(0,0,R,0,TAU);g.fill();g.fillStyle='#fff6cf';g.beginPath();g.arc(0,0,R*.88,0,TAU);g.fill();for(let n=0;n<8;n++){g.save();g.rotate(n*TAU/8);const q=g.createLinearGradient(0,0,0,-R*.8);q.addColorStop(0,'#fff0a0');q.addColorStop(1,'#f6cf3e');g.fillStyle=q;g.beginPath();g.moveTo(0,-R*.07);g.quadraticCurveTo(R*.36,-R*.62,R*.21,-R*.78);g.quadraticCurveTo(0,-R*.86,-R*.21,-R*.78);g.quadraticCurveTo(-R*.36,-R*.62,0,-R*.07);g.fill();g.restore()}g.restore()};
  const leaf=(g,R,a)=>{g.save();g.rotate(a);const q=g.createLinearGradient(0,-R*.5,0,R*.5);q.addColorStop(0,'#6fbf5b');q.addColorStop(1,'#2d7d45');g.fillStyle=q;g.beginPath();g.moveTo(-R,0);for(let n=1;n<=6;n++)g.lineTo(-R+2*R*n/6,-R*.52*Math.sin(PI*n/6)*(n%2?1.08:.9));for(let n=5;n>=0;n--)g.lineTo(-R+2*R*n/6,R*.52*Math.sin(PI*n/6)*(n%2?1.08:.9));g.fill();g.strokeStyle='#cdeeb080';g.lineWidth=R*.07;g.beginPath();g.moveTo(-R*.9,0);g.lineTo(R*.9,0);g.stroke();g.restore()};
  return{set level(q){to=clamp(q)},get level(){return to},add(q){if(q>to)pour=Math.min(1.5,pour+.95);to=clamp(q)},
    point(x,yy,on){if(on&&last){const d=clamp((x-last)*7,-.6,.6);tv+=d*.55;for(let n=0;n<N;n++)v[n]+=d*(n/N-.5)*5}last=on?x:null},
    step(dt,t){pour=Math.max(0,pour-dt);const flowing=pour>.08&&pour<1.35;level+=(to-level)*(1-Math.exp(-dt*(pour>0?1.7:2.2)));tv+=(-tilt*42-tv*3.1)*dt;tilt+=tv*dt;lean+=(tilt-lean)*(1-Math.exp(-dt*9));
      if(flowing)for(let n=0;n<N;n++){const d=(n/(N-1)-.52)*11;v[n]+=(Math.exp(-d*d)*(-34-14*Math.sin(t*31))+3*(r()-.5)*4)*dt*2.1}
      for(let q=0;q<3;q++){for(let n=0;n<N;n++){const a=y[Math.max(0,n-1)],b=y[Math.min(N-1,n+1)];v[n]+=((a+b-2*y[n])*210-y[n]*16)*dt/3}let m=0;for(let n=0;n<N;n++){v[n]*=Math.exp(-dt*.62);y[n]+=v[n]*dt/3;m+=y[n]}m/=N;for(let n=0;n<N;n++)y[n]=clamp(y[n]-m,-.7,.7)}
      if(r()<dt*2.2)v[r()*N|0]+=(r()-.5)*.55;
      if(flowing&&r()<dt*34)bubbles.push({x:(r()-.5)*.4,y:-r()*.22-.03,s:.5+r()*1.4,w:r()*9});for(let n=bubbles.length;n--;){const b=bubbles[n];b.y+=dt*(.16+.07*b.s);b.x+=Math.sin(t*6+b.w)*dt*.05;if(b.y>-.01)bubbles.splice(n,1)}
      for(const a of bits){const n=clamp((a.x*.5+.5)*(N-1)|0,1,N-2),slope=y[n+1]-y[n-1];a.v+=(-slope*2.2-lean*1.2+.05*Math.sin(t*.5+a.a))*dt;a.v*=Math.exp(-dt*1.1);a.x+=a.v*dt;a.a+=(a.w*.16+a.v*1.6)*dt;if(Math.abs(a.x)>.74){a.x=Math.sign(a.x)*.74;a.v*=-.5}for(const b of bits)if(b!==a){const d=a.x-b.x;if(Math.abs(d)<.33){const p=Math.sign(d||1)*(.33-Math.abs(d))*dt*3;a.v+=p*2;b.v-=p*2}}}},
    paint(g,w,h,t){const B=S.box?.(w,h),tall=B?B.tall:Math.min(h*.72,w*.92),R=tall*.40,cx=B?B.x:w*.60,base=B?B.y:h-74,half=q=>shape(q)*R,at=q=>base-q*tall,inner=q=>half(q)-R*.045;
      soft(g,cx,base+4,R*1.25,R*.2,'#0b4a5c',.30);g.save();g.translate(cx,base);g.rotate(tilt*.2);g.translate(-cx,-base);
      const fill=.07+level*.60,top=at(fill),rx=inner(fill),ry=rx*.17,sy=tall*.075,flat=lean*rx*.5,wave=u=>{const n=clamp((u*.5+.5)*(N-1),0,N-1.001),i=n|0;return -mix(y[i],y[i+1],n-i)*sy+u*flat};
      outline(g,cx,base,tall,half);g.fillStyle='#ffffff30';g.fill();
      g.save();outline(g,cx,base-R*.05,tall,inner);g.clip();
      const front=()=>{for(let n=0;n<=40;n++){const u=n/20-1;g.lineTo(cx+u*rx*1.02,top+wave(u)+ry*Math.sqrt(Math.max(0,1-u*u)))}};
      g.beginPath();g.moveTo(cx-R*1.2,base+9);g.lineTo(cx-R*1.2,top+wave(-1));front();g.lineTo(cx+R*1.2,top+wave(1));g.lineTo(cx+R*1.2,base+9);g.closePath();const q=g.createLinearGradient(0,top,0,base);q.addColorStop(0,'#58bcd2e6');q.addColorStop(.5,'#2f9dbdeb');q.addColorStop(1,'#1a7fa6f2');g.fillStyle=q;g.fill();
      
      for(const b of bubbles){const yy=top-b.y*tall*1.0;g.strokeStyle='rgba(255,255,255,.75)';g.lineWidth=1;g.beginPath();g.arc(cx+b.x*R,yy,1.2+b.s*1.4,0,TAU);g.stroke()}
      g.beginPath();for(let n=0;n<=40;n++){const u=n/20-1;g[n?'lineTo':'moveTo'](cx+u*rx*1.02,top+wave(u)*.8-ry*Math.sqrt(Math.max(0,1-u*u)))}for(let n=40;n>=0;n--){const u=n/20-1;g.lineTo(cx+u*rx*1.02,top+wave(u)+ry*Math.sqrt(Math.max(0,1-u*u)))}g.closePath();const s=g.createLinearGradient(cx-rx,0,cx+rx,0);s.addColorStop(0,'#8bd9e6');s.addColorStop(.45,'#c9f3f6');s.addColorStop(1,'#73cbdd');g.fillStyle=s;g.fill();
      for(const a of bits){const u=a.x,z=Math.sin(a.w*9)*.3,yy=top+wave(u)+z*ry;g.save();g.translate(cx+u*rx*.92,yy);g.rotate(clamp((wave(u+.1)-wave(u-.1))/(rx*.2),-.5,.5));g.scale(1,.40);a.k==='lemon'?lemon(g,R*.205,a.a):leaf(g,R*.15,a.a);g.restore()}
      if(pour>.02&&pour<1.45){const k=clamp((1.45-pour)*5),e=clamp(pour*6),ww=R*.075*e;g.beginPath();const y0=at(1.0),y1=mix(y0,top+4,k);g.moveTo(cx+R*.05-ww*1.3,y0);for(let n=1;n<=9;n++)g.lineTo(cx+R*.05-ww*(1+.25*Math.sin(t*22+n*2)),mix(y0,y1,n/9));for(let n=9;n>=0;n--)g.lineTo(cx+R*.05+ww*(1+.25*Math.sin(t*19+n*2.4)),mix(y0,y1,n/9));g.fillStyle='rgba(214,244,248,.86)';g.fill();soft(g,cx+R*.05,top+3,R*.34*e+.1,R*.08*e+.1,'#ffffff',.85)}
      g.restore();
      // The glass itself: thick at the foot, bright where the window is mirrored
      outline(g,cx,base,tall,half);const e=g.createLinearGradient(cx-R,0,cx+R,0);e.addColorStop(0,'#ffffffe0');e.addColorStop(.18,'#ffffff70');e.addColorStop(.6,'#2b7f9640');e.addColorStop(1,'#ffffffc8');g.strokeStyle=e;g.lineWidth=2.4;g.stroke();
      g.fillStyle='#ffffff66';g.beginPath();g.ellipse(cx,base-R*.035,half(.0)*.94,R*.05,0,0,TAU);g.fill();
      g.beginPath();for(let n=0;n<=20;n++){const v=mix(.12,.58,n/20);g[n?'lineTo':'moveTo'](cx-half(v)*.86,at(v))}for(let n=20;n>=0;n--){const v=mix(.12,.58,n/20);g.lineTo(cx-half(v)*(.86-.13*Math.sin(PI*n/20)),at(v))}g.closePath();g.fillStyle='rgba(255,255,255,.62)';g.fill();
      g.beginPath();for(let n=0;n<=12;n++){const v=mix(.2,.4,n/12);g[n?'lineTo':'moveTo'](cx+half(v)*.83,at(v))}g.strokeStyle='rgba(255,255,255,.55)';g.lineWidth=3;g.lineCap='round';g.stroke();
      g.strokeStyle='#ffffffe6';g.lineWidth=3;g.beginPath();g.ellipse(cx,at(1),half(1),half(1)*.16,0,0,TAU);g.stroke();g.strokeStyle='#2b7f9655';g.lineWidth=1;g.beginPath();g.ellipse(cx,at(1)+1.5,half(1)*.94,half(1)*.13,0,0,TAU);g.stroke();
      g.restore()}}}
