// Hot-air balloons over a valley in the early light. Every point of the cloth is lit on its own, so a balloon is round, turns, and glows from inside when its burner is on.
import {PI,TAU,mix,clamp,smooth,seeded,hex,blend,soft} from './draw.js';
const sheet=(w,h)=>{const c=document.createElement('canvas');c.width=Math.max(1,Math.round(w));c.height=Math.max(1,Math.round(h));return c};
const GRAIN=(()=>{const r=seeded(17),a=new Float32Array(65536);for(let n=0;n<65536;n++)a[n]=r();return a})();
const noise=(x,y)=>{const i=Math.floor(x),j=Math.floor(y);let u=x-i,v=y-j;u*=u*(3-2*u);v*=v*(3-2*v);const a=i&255,b=i+1&255,c=(j&255)<<8,d=(j+1&255)<<8,p=GRAIN[a|c],q=GRAIN[b|c],s=GRAIN[a|d],t=GRAIN[b|d];return p+(q-p)*u+(s-p)*v+(p-q-s+t)*u*v};
const cloudy=(x,y,n=4)=>{let v=0,a=.5,s=0;for(;n--;){v+=a*noise(x,y);s+=a;const X=1.6*x+1.2*y;y=1.6*y-1.2*x;x=X;a*=.5}return v/s};

// ---- the light: early morning by day, a clear moon by night. The sun stands at the upper left, a little behind whoever looks.
const LIGHT={
  day:{top:'#4d9ad6',mid:'#9ccdec',low:'#f5ecd9',glow:'#ffe6b8',haze:'#bdd9e6',far:'#d3e2ea',sun:[1.16,1.06,.86],shade:[.40,.52,.62],mist:'#fffaf0',cloud:'#ffffff',under:'#b4c8da',wood:['#2c5b34','#6c9a45'],grass:['#4c8a3b','#b3d163'],leaf:['#20482c','#3a6e37','#5b9040','#86b04c','#b4cf66']},
  night:{top:'#0a1231',mid:'#1a2958',low:'#43538e',glow:'#6673b0',haze:'#26356a',far:'#3a4a84',sun:[.27,.34,.52],shade:[.085,.12,.21],mist:'#8c9dd6',cloud:'#5a6aa6',under:'#222f62',wood:['#2c5b34','#5b8a45'],grass:['#4c8a3b','#a3c163'],leaf:['#08141d','#0d1e29','#142b35','#1d3a42','#2b4d50']}};
const LEAN=.46,EYE=100,LINE=.605,VIEW=1.9;   // How steep the light falls, how high one stands over the valley, where the horizon lies, how near everything is.
const near=(x,z)=>{const a=z+x*.30+70*(noise(x/210+4,z/260)-.5);return 85*(1-smooth((a-58)/600))+(z<900?3.4*(noise(x/34+9,z/46)-.5)*smooth((z-30)/160):0)};
function height(x,z){
  let h=near(x,z);if(z<330)return h;const w=smooth((z-330)/500),axis=430*Math.sin(z/2100+.9)-120,d=Math.abs(x-axis);
  h+=w*12*(noise(x/330,z/330)-.4);const side=smooth((d-240-z*.05)/(1000+z*.14));if(side>0)h+=w*side*(90+330*cloudy(x/1500+3.3,z/1700+1.2,4))*smooth((z-500)/1700);
  if(z>4600)h+=smooth((z-4600)/6200)*(150+(420+360*smooth((x/z+.30)/.5))*cloudy(x/3100+7.1,z/5200+2,5))*(.55+.45*smooth((x/z+.62)/.55));return h;
}
/** The country below, painted column by column from the near grass to the far hills, with its own long shadows. Yields while it works; the last answer is the picture. trees: a list that takes every tree that can be seen. */
function* country(W,H,L,trees){
  const known=trees&&new Set;
  const c=sheet(W,H),g=c.getContext('2d'),img=g.createImageData(c.width,c.height),px=img.data,f=VIEW*H,line=LINE*H,zs=[];W=c.width;H=c.height;
  for(let z=56;z<19000;){zs.push(z);const drop=Math.max(9,EYE-85*(1-smooth((z-58)/600)));z+=Math.max(.2,Math.min(z*.0095,z*z/(f*drop)*.95))}
  const N=zs.length,old=new Float32Array(N),dark=new Float32Array(N).fill(-1e5),R=new Float32Array(H+2),G=new Float32Array(H+2),B=new Float32Array(H+2),A=new Float32Array(H+2),haze=hex(L.haze),far=hex(L.far),glow=hex(L.glow),mist=hex(L.mist),wood=L.wood.map(hex),grass=L.grass.map(hex),FIELD=['#86b950','#a4c65a','#cdd070','#e2cf86','#6ea54a','#79b257','#bd9a63','#93bf58'].map(hex);
  for(let i=-70;i<W;i++){
    const X=(i+.5-W/2)/f;let low=H,hb=0,seen=-9,lr=0,lg=0,lb=0;R.fill(0);G.fill(0);B.fill(0);A.fill(0);
    for(let k=0;k<N;k++){
      const z=zs[k],x=X*z,run=z/f;let h=height(x,z),tree=0,field=-1,big=1;
      // Woods on the slopes, and fields with hedges on the floor of the valley
      if(z>250&&z<9000){const m=noise(x/360+7,z/420)+.4*noise(x/110,z/120);tree=smooth((m-.88-.16*(1-smooth((z-400)/1300)))/.05)*smooth((z-300)/160);if(z<5200&&h<70&&tree<1){const cx=(x*.94+z*.34)/210,cz=(z*.94-x*.34)/150,ix=Math.floor(cx),iz=Math.floor(cz);let a=9,b=9;for(let p=-1;p<2;p++)for(let q=-1;q<2;q++){const n=(ix+p&255)|((iz+q&255)<<8),dx=ix+p+.15+.7*GRAIN[n]-cx,dz=iz+q+.15+.7*GRAIN[n+977&65535]-cz,d=dx*dx+dz*dz;if(d<a){b=a;a=d;field=n}else if(d<b)b=d}const e=(Math.sqrt(b)-Math.sqrt(a))*88;if(e<9&&tree<.3)big=.6;if(e<9)tree=Math.max(tree,.72*smooth((8-e)/4)*smooth((noise(x/46,z/46)-.30)/.12)*smooth((z-330)/160))}if(tree>0){const n=noise(x/12,z/12);h+=tree*(4+7*n*(2-n))}}
      const s=dark[k]-run*LEAN,lit=h>=s?1:clamp(1-(s-h)/(2+z*.002));dark[k]=Math.max(h,s);const dx=(h-old[k])/run,dz=k?(h-hb)/(z-zs[k-1]):0;old[k]=h;hb=h;if(i<0)continue;
      const y=line-f*(h-EYE)/z;if(y>=low)continue;
      let q,t;if(tree>.3){t=clamp(.2+.8*noise(x/9+3,z/9));q=wood}else{t=clamp(.10+.62*noise(x/90,z/110)+.42*noise(x/13,z/21));q=grass}let r=mix(q[0][0],q[1][0],t),gg=mix(q[0][1],q[1][1],t),bb=mix(q[0][2],q[1][2],t);
      if(field>=0&&tree<=.3){const a=FIELD[GRAIN[field+311&65535]*8|0],o=.82*(1-smooth((h-40)/30))*smooth((z-300)/200),v=1+.09*Math.sin((x*(.4+GRAIN[field])+z*.5)*.5)*clamp(1.6-z/1500);r=mix(r,a[0]*v,o);gg=mix(gg,a[1]*v,o);bb=mix(bb,a[2]*v,o)}
      const dot=clamp((.70*dx+.52+.50*dz)/Math.sqrt(1+dx*dx+dz*dz),0,1),e=lit*Math.pow(dot,.8);r*=mix(L.shade[0],L.sun[0],e);gg*=mix(L.shade[1],L.sun[1],e);bb*=mix(L.shade[2],L.sun[2],e);
      const D=1-Math.exp(-Math.pow(z/4300,.92)),M=.86*Math.exp(-Math.max(0,h+4)/30)*smooth((z-620)/1900)*(.40+.85*noise(x/900+z/2400,z/500)),l=clamp(.62-X*1.1),o=smooth(D*1.15);
      r=mix(r,mix(mix(haze[0],far[0],o),glow[0],.26*l*o),D);gg=mix(gg,mix(mix(haze[1],far[1],o),glow[1],.26*l*o),D);bb=mix(bb,mix(mix(haze[2],far[2],o),glow[2],.26*l*o),D);r=mix(r,mist[0],M);gg=mix(gg,mist[1],M);bb=mix(bb,mist[2],M);
      if(trees&&tree>.45&&z<6500){const s=(z<1300?10:z<2600?15:z<4200?23:34)*(big<1?.8:1),ix=Math.floor(x/s),iz=Math.floor(z/s),id=(iz*8192+ix+4096)*4+(big<1?1:0);if(!known.has(id)){known.add(id);const n=(ix*73+iz*157)&65535,X=(ix+.12+.76*GRAIN[n])*s,Z=(iz+.12+.76*GRAIN[n+501&65535])*s;trees.push({x:X,z:Z,y:height(X,Z),r:s*(big<1?.44:.66)*(.78+.5*GRAIN[n+77&65535]),n,lit,D,M,l:l*o})}}
      const next=seen===k-1,top=Math.max(0,y);for(let j=Math.floor(top);j<low;j++){const o=Math.min(j+1,low)-Math.max(j,top),u=next?clamp((j+.5-y)/(low-y)):0;R[j]+=o*mix(r,lr,u);G[j]+=o*mix(gg,lg,u);B[j]+=o*mix(bb,lb,u);A[j]+=o}low=top;seen=k;lr=r;lg=gg;lb=bb;if(low<=0)break;
    }
    if(i<0)continue;for(let j=0;j<H;j++)if(A[j]>.003){const n=(j*W+i)*4;px[n]=R[j]/A[j];px[n+1]=G[j]/A[j];px[n+2]=B[j]/A[j];px[n+3]=A[j]*255}
    if(i%6===0)yield;
  }
  g.putImageData(img,0,0);return c;
}
/** The woods and hedges, tree by tree over the country: every crown is a heap of leaves with its light side and its dark side, seen through the air before it. */
function* woods(g,w,h,L,trees){
  const f=VIEW*h,line=LINE*h,[haze,far,glow,mist]=[L.haze,L.far,L.glow,L.mist].map(hex),wood=L.wood.map(hex);trees.sort((a,b)=>b.z-a.z);let work=0;
  for(const a of trees){
    if(a.M>.62)continue;g.globalAlpha=1-smooth((a.M-.22)/.42);const veil=g.globalAlpha,u=a.r*f/a.z,x=w/2+a.x/a.z*f,y=line-f*(a.y+a.r*.72-EYE)/a.z,o=smooth(a.D*1.15),tone=(e,t)=>{const c=[0,1,2].map(i=>mix(mix(mix(wood[0][i],wood[1][i],t)*mix(L.shade[i],L.sun[i],e),mix(mix(haze[i],far[i],o),glow[i],.26*a.l),a.D),mist[i],a.M*.86));return`rgb(${c[0]|0},${c[1]|0},${c[2]|0})`};
    const lit=.25+.75*a.lit,q=k=>GRAIN[(a.n+k*37)&65535],spot=(X,Y,R,c)=>{g.fillStyle=c;g.beginPath();g.arc(X,Y,R,0,TAU);g.fill()};
    if(u>3){g.fillStyle=tone(.03,0);g.globalAlpha=.34*veil;g.beginPath();g.ellipse(x+u*.8,y+u*.72,u*1.25,u*.26,0,0,TAU);g.fill();g.globalAlpha=veil}
    spot(x+u*.05,y+u*.06,u*.94,tone(.10*lit,.12));if(u<2.4){spot(x-u*.24,y-u*.26,u*.62,tone(.62*lit,.45+.3*q(1)))}
    else{const m=Math.min(46,Math.round(5+u*2.1));for(let k=0;k<m;k++){const v=k/m,e=q(k+3)*TAU,d=Math.sqrt(q(k+60))*.80,X=Math.cos(e)*d-.20*v,Y=Math.sin(e)*d*.95-.24*v,l=clamp(.34+.62*(-X*.62-Y*.72)+(q(k+120)-.5)*.30);spot(x+X*u,y+Y*u,u*mix(.40,.20,Math.min(1,u/16))*(.8+.5*q(k+200)),tone(l*lit,.15+.75*l))}}
    if((work+=2+Math.min(46,u*2))>2600){work=0;yield}
  }
  g.globalAlpha=1;
}
// ---- the cloth: eleven patterns, sewn from gores. a: the colours, p: after how many gores it repeats, draw: fills one repeat, x in gores, y from the crown (0) to the skirt (1).
const G=24,ROWS=18,q4=(g,...p)=>{g.beginPath();p.forEach(([x,y],n)=>g[n?'lineTo':'moveTo'](x,y));g.closePath();g.fill()};
export const CLOTHS=[
  {a:['#e2513a','#fff0d2','#f3b33e'],p:4,draw(g,a){g.fillStyle=a[0];g.fillRect(0,0,2,1);g.fillStyle=a[1];g.fillRect(2,0,2,1);g.fillStyle=a[2];g.fillRect(0,0,4,.13);g.fillRect(0,.80,4,.2)}},
  {a:['#2f74c8','#f4f8ff','#ffcf4a'],p:4,draw(g,a){g.fillStyle=a[0];g.fillRect(0,0,4,1);for(const [y,c] of [[.27,a[1]],[.39,a[2]],[.51,a[1]]]){g.fillStyle=c;q4(g,[0,y+.13],[2,y],[4,y+.13],[4,y+.23],[2,y+.10],[0,y+.23])}g.fillStyle=a[2];g.fillRect(0,0,4,.08)}},
  {a:['#f0a326','#7a3f98','#ffe9bd'],p:6,draw(g,a){g.fillStyle=a[0];g.fillRect(0,0,6,1);g.fillStyle=a[1];for(let n=-1;n<8;n++)for(const s of [-6,0,6]){const y=n*.18;q4(g,[s,y],[s+6,y+.18],[s+6,y+.27],[s,y+.09])}g.fillStyle=a[2];for(let n=-1;n<8;n++)for(const s of [-6,0,6]){const y=n*.18+.09;q4(g,[s,y],[s+6,y+.18],[s+6,y+.205],[s,y+.025])}}},
  {a:['#17897f','#dff4e8','#f4b54a'],p:2,draw(g,a){g.fillStyle=a[0];g.fillRect(0,0,2,1);g.fillStyle=a[1];g.fillRect(0,.24,2,.11);g.fillRect(0,.46,2,.05);g.fillRect(0,.61,2,.11);g.fillStyle=a[2];g.fillRect(0,.51,2,.10);g.fillRect(0,0,2,.09)}},
  {a:['#dd5f8d','#ffe6ee','#a52c5e'],p:4,draw(g,a){g.fillStyle=a[1];g.fillRect(0,0,4,1);for(const [y,c] of [[.16,a[0]],[.44,a[2]],[.72,a[0]]]){g.fillStyle=c;q4(g,[2,y-.16],[4,y],[2,y+.16],[0,y])}g.fillStyle=a[2];g.fillRect(0,.88,4,.12)}},
  {a:['#5b9a3c','#f2f7d4','#2c6440'],p:4,draw(g,a){g.fillStyle=a[1];g.fillRect(0,0,4,1);for(let n=0;n<9;n++)for(let k=0;k<4;k++)if((n+k)%2){g.fillStyle=n%4<2?a[0]:a[2];g.fillRect(k,n*.115,1,.115)}}},
  {a:['#23486f','#ffc760','#f7efdf'],p:6,draw(g,a){g.fillStyle=a[0];g.fillRect(0,0,6,1);g.fillStyle=a[1];q4(g,[0,.92],[1.5,.42],[3,.92]);q4(g,[3,.92],[4.5,.42],[6,.92]);g.fillStyle=a[2];q4(g,[.6,1],[1.5,.62],[2.4,1]);q4(g,[3.6,1],[4.5,.62],[5.4,1]);g.fillRect(0,.17,6,.045);g.fillRect(0,.25,6,.02)}},
  {a:['#c9472f','#f6a93b','#ffe7a6'],p:3,draw(g,a){g.fillStyle=a[0];g.fillRect(0,0,3,1);const f=(c,y,w)=>{g.fillStyle=c;g.beginPath();g.moveTo(1.5-w,1);g.bezierCurveTo(1.5-w,(1+y)*.55,1.5-w*.2,y+.14,1.5,y);g.bezierCurveTo(1.5+w*.2,y+.14,1.5+w,(1+y)*.55,1.5+w,1);g.fill()};f(a[1],.20,1.42);f(a[2],.46,.86)}},
  {a:['#8b6cc4','#f1e9ff','#f59d7e'],p:4,draw(g,a){g.fillStyle=a[0];g.fillRect(0,0,4,1);for(let n=8;n--;){g.fillStyle=[a[1],a[2],a[0]][n%3];const y=n*.125;for(let k=-1;k<3;k++){g.beginPath();g.moveTo(k*2+(n%2),0);g.lineTo(k*2+(n%2),y);g.quadraticCurveTo(k*2+(n%2)+1,y+.17,k*2+(n%2)+2,y);g.lineTo(k*2+(n%2)+2,0);g.fill()}}}},
  {a:['#ef8a4c','#fff4df','#2b8c95'],p:8,draw(g,a){const c=[a[0],a[1],a[2],a[1]];for(let k=0;k<4;k++){g.fillStyle=c[k];g.fillRect(k*2,0,2,1)}g.fillStyle=a[2];g.fillRect(0,.34,8,.03);g.fillRect(0,.56,8,.03);g.fillStyle=a[1];g.fillRect(0,.37,8,.19);g.fillStyle=a[0];for(let k=0;k<4;k++)q4(g,[k*2+1,.385],[k*2+1.7,.465],[k*2+1,.545],[k*2+.3,.465])}},
  {a:['#38a3a0','#f7fbf0','#e4572e'],p:6,draw(g,a){g.fillStyle=a[1];g.fillRect(0,0,6,1);g.fillStyle=a[0];for(let n=0;n<4;n++){const y=.06+n*.24;g.beginPath();g.moveTo(0,y);g.bezierCurveTo(1,y-.09,2,y-.09,3,y);g.bezierCurveTo(4,y+.09,5,y+.09,6,y);g.lineTo(6,y+.12);g.bezierCurveTo(5,y+.21,4,y+.21,3,y+.12);g.bezierCurveTo(2,y+.03,1,y+.03,0,y+.12);g.fill()}g.fillStyle=a[2];g.fillRect(0,0,6,.05);g.fillRect(0,.90,6,.10)}}];
/** The cloth of every goal: chosen from its id, so it is the same every day, and the next free one when two would look alike. -> Map(id -> number in CLOTHS) */
export function clothsOf(ids){const out=new Map,used=[];for(const id of ids){let h=2166136261;for(const c of id)h=Math.imul(h^c.charCodeAt(0),16777619);let n=(h>>>0)%CLOTHS.length;for(let k=0;k<CLOTHS.length&&used[n]>Math.floor(out.size/CLOTHS.length);k++)n=(n+1)%CLOTHS.length;used[n]=(used[n]||0)+1;out.set(id,n)}return out}

// ---- the shape: from the crown down, in radii. The crown is flat, the lower half runs into the mouth like a cone, below it hangs a short skirt.
const CROWN=.95,MOUTH=2.26,SKIRT=2.42,TILT=.15;
const wide=s=>{if(s<=0)return 0;if(s<CROWN){const a=(CROWN-s)/CROWN;return Math.sqrt(1-a*a)}if(s<MOUTH){const L=MOUTH-CROWN,t=(s-CROWN)/L,t2=t*t,t3=t2*t;return(2*t3-3*t2+1)+(-2*t3+3*t2)*.30+(t3-t2)*L*-.80}return mix(.30,.325,(s-MOUTH)/(SKIRT-MOUTH))};
const MEND=(()=>{const n=512,at=[0];for(let j=1;j<=n;j++){const a=SKIRT*(j-1)/n,b=SKIRT*j/n;at.push(at[j-1]+Math.hypot(b-a,wide(b)-wide(a)))}return{n,at,whole:at[n],of:s=>{const k=clamp(s/SKIRT)*n,i=Math.min(n-1,k|0);return(at[i]+(at[i+1]-at[i])*(k-i))/at[n]}}})();
const HEM=MEND.of(MOUTH);   // Where the skirt begins on the cloth.
const SUN=(l=>l.map(v=>v/Math.hypot(...l)))([-.60,.58,.56]),MOULDS=new Map;
/** What every balloon of this radius has in common: for each point of the picture where it lies on the cloth, how the light falls on it, and what of the burner shines through. Yields while it works. */
function* mould(R){
  const w=Math.ceil(R*2+6),h=Math.ceil(R*(SKIRT+.16)+6),cx=w/2,oy=3+R*.02,ct=Math.cos(TILT),st=Math.sin(TILT),gore=Math.max(6,Math.ceil(TAU*R/G*1.25)),rows=Math.max(40,Math.ceil(MEND.whole*R*1.15)),T=512,tab=new Float32Array(T+2);for(let j=0;j<=T+1;j++)tab[j]=wide(Math.min(SKIRT,j/T*SKIRT));
  const r=s=>{const k=s/SKIRT*T,i=k|0;return tab[i]+(tab[i+1]-tab[i])*(k-i)};
  /** Looks from the front into the picture until it meets cloth: [depth, from inside] or null. */
  const meet=(X,sy)=>{let was=0;for(let d=1.42;d>-1.3;d-=.045){const Y=sy*ct-d*st,Z=sy*st+d*ct,s=-Y;let now=0;if(s>0&&s<SKIRT){const q=r(s);now=X*X+Z*Z<q*q?2:1}if(now&&was===3-now||now===2&&was!==2||now===1&&was===2){if(was===0&&now===2&&s>.2){was=2;continue}   // Through the mouth: the far side is seen from inside.
        let a=d+.045,b=d;const inside=now===2?1:0;for(let n=0;n<9;n++){const m=(a+b)/2,Ym=sy*ct-m*st,Zm=sy*st+m*ct,sm=-Ym;const q=sm>0&&sm<SKIRT?r(sm):0,i=X*X+Zm*Zm<q*q?1:0;if(i===inside)b=m;else a=m}return[(a+b)/2,!inside]}was=now}return null};
  const hit=new Array(w*h);for(let j=0;j<h;j++){for(let i=0;i<w;i++){const X=(i+.5-cx)/R;if(X*X<1.04)hit[j*w+i]=meet(X,-(j+.5-oy)/R)}if(j%5===4)yield}
  const at=[],u=[],v=[],d=[],lu=[],lv=[],g0=[],g1=[],soft_=[],W=G*gore;
  for(let j=1;j<h-1;j++){if(j%16===0)yield;for(let i=1;i<w-1;i++){
    const n=j*w+i,edge=!hit[n]||!hit[n-1]||!hit[n+1]||!hit[n-w]||!hit[n+w];if(edge&&!hit[n]&&!hit[n-1]&&!hit[n+1]&&!hit[n-w]&&!hit[n+w])continue;let o=1;if(edge){o=0;for(let a=0;a<16;a++)if(meet((i+.125+.25*(a%4)-cx)/R,-(j+.125+.25*(a>>2)-oy)/R))o++;o/=16;if(!o)continue}
    let X=(i+.5-cx)/R,y=-(j+.5-oy)/R,m=hit[n];if(!m){for(let a=0;a<16&&!m;a++){X=(i+.125+.25*(a%4)-cx)/R;y=-(j+.125+.25*(a>>2)-oy)/R;m=meet(X,y)}if(!m)continue}
    const [D,inner]=m,Y=y*ct-D*st,Z=y*st+D*ct,s=clamp(-Y,.0005,SKIRT-.0005),e=.012,slope=(wide(Math.min(SKIRT,s+e))-wide(Math.max(0,s-e)))/(Math.min(SKIRT,s+e)-Math.max(0,s-e)),k=1/Math.hypot(1,slope),a=Math.atan2(X,Z),nx=Math.sin(a)*k,nz=Math.cos(a)*k,ny=slope*k;
    const dot=nx*SUN[0]+ny*SUN[1]+nz*SUN[2],face=clamp(nz*ct-ny*st),round=1/Math.max(.16,Math.cos(a)*1),lvl=round<1.7?0:round<3.2?1:2,vv=MEND.of(s),row=Math.min(rows-1,Math.floor(vv*rows));
    at.push(n*4);u.push(((Math.floor(a/TAU*W)%W)+W)%W);v.push(lvl*rows+row);soft_.push(o);
    if(inner){d.push(46+40*clamp(1-vv));lu.push(0);lv.push(0);g0.push(26);g1.push(250)}
    else{d.push(255*clamp(.10+.13*(.5+.5*ny)+.74*Math.pow(clamp((dot+.30)/1.30),1.12)));lu.push(Math.cos(a)*SUN[0]-Math.sin(a)*SUN[2]);lv.push(-(slope*k*(Math.sin(a)*SUN[0]+Math.cos(a)*SUN[2])-k*SUN[1]));
      g0.push(255*(.06+.34*clamp(-dot+.30)*(.55+.45*(1-vv))));g1.push(255*clamp((.16+1.05*Math.pow(clamp(vv/HEM),2.1))*(.62+.38*face)))}
  }}
  return{R,w,h,cx,oy,gore,rows,n:at.length,at:Int32Array.from(at),u:Int32Array.from(u),v:Int32Array.from(v),d:Uint8Array.from(d),lu:Int16Array.from(lu,a=>a*256),lv:Int16Array.from(lv,a=>a*256),g0:Uint8Array.from(g0),g1:Uint8Array.from(g1),o:Uint8Array.from(soft_,a=>a*255)};
}
// Only a little of the heavy work is done in one frame, more while a balloon has nothing to wear; until a size is ready the nearest one serves. now: all of it at once, for a page without motion.
const JOBS=new Map,DAY={t:-1,left:0,need:-9},spare=(t,cost)=>{if(DAY.t!==t){DAY.t=t;DAY.left=t-DAY.need<.3&&t>=DAY.need?12:4}if(DAY.left<=0)return false;DAY.left-=cost;return true};
function mouldOf(R,t,now){
  R=Math.round(R*2)/2;let it=MOULDS.get(R);if(it)return it;let job=JOBS.get(R);if(!job){if(JOBS.size>6)JOBS.delete(JOBS.keys().next().value);JOBS.set(R,job=mould(R))}
  while(now||spare(t,1)){const a=job.next();if(a.done){JOBS.delete(R);if(MOULDS.size>14)MOULDS.delete(MOULDS.keys().next().value);MOULDS.set(R,a.value);return a.value}}
  if(!MOULDS.size){for(const a=mould(38);;){const b=a.next();if(b.done){MOULDS.set(38,b.value);break}}}for(const a of MOULDS.values())if(!it||Math.abs(a.R-R)<Math.abs(it.R-R))it=a;return it;
}
const SEWN=new Map;
/** One repeat of a cloth at the size of a mould: its colour, and which way it leans where it bulges between the tapes. Three times, each softer sideways, for the parts that turn away. */
function sewn(kind,m,t,now){
  const key=kind+'|'+m.gore+'|'+m.rows;if(SEWN.has(key))return SEWN.get(key);if(!now&&!spare(t,clamp(m.gore*m.rows/900,.5,4)))return null;const C=CLOTHS[kind],W=C.p*m.gore,H=m.rows,c=sheet(W,H),g=c.getContext('2d',{willReadFrequently:true});
  g.save();g.scale(m.gore,H*HEM);C.draw(g,C.a);g.restore();g.fillStyle=C.a[0];g.fillRect(0,H*HEM,W,H);{const o=sheet(W,H);o.getContext('2d').drawImage(c,0,0);g.filter=`blur(${m.gore>14?.95:.7}px)`;for(const x of [-W,W,0])g.drawImage(o,x,0);g.filter='none'}   // Where two colours meet they are sewn, not cut.
 g.fillStyle='#0003';g.fillRect(0,H*HEM,W,1.2);g.fillStyle='#00000026';g.fillRect(0,H-2,W,2);
  g.fillStyle='#0000001c';for(let n=1;n<ROWS;n++)g.fillRect(0,Math.round(H*HEM*n/ROWS),W,1);for(let k=0;k<=C.p;k++){g.fillStyle='#00000030';g.fillRect(k*m.gore-1,0,1,H);g.fillStyle='#ffffff30';g.fillRect(k*m.gore,0,1,H)}
  const p=g.getImageData(0,0,c.width,H).data,n=W*H,it={W,r:new Uint8Array(n*3),g:new Uint8Array(n*3),b:new Uint8Array(n*3),bu:new Int8Array(n*3),bv:new Int8Array(n*3)};
  for(let y=0;y<H;y++){const vv=y/H,skirt=vv>HEM,low=smooth((vv-.45)/.4),full=skirt?.35:.55+.45*Math.sin(PI*clamp(vv/HEM*1.1));for(let x=0;x<W;x++){const i=y*W+x,a=(x%m.gore+.5)/m.gore*2-1,b=(vv/HEM*ROWS%1)*2-1,k=x/m.gore,fold=noise(k*3.2+vv*7*(a>0?1:-1)*(k|0?1:1)+31*(k|0),vv*13+kind)-.5;
    const w=.975+.05*noise(x*.9,y*.9);it.r[i]=Math.min(255,p[i*4]*w);it.g[i]=Math.min(255,p[i*4+1]*w);it.b[i]=Math.min(255,p[i*4+2]*w);it.bu[i]=clamp(-78*full*a*(.55+.45*a*a)+fold*(26+52*low),-127,127);it.bv[i]=clamp(-20*b*b*b*(skirt?0:1)+fold*(18+16*low),-127,127)}}
  for(let l=1;l<3;l++){const R=Math.max(1,Math.round(m.gore*(l===1?.10:.24)));for(const k of ['r','g','b','bu','bv']){const A=it[k];for(let y=0;y<H;y++){let s=0;for(let x=-R;x<=R;x++)s+=A[y*W+(x+W)%W];for(let x=0;x<W;x++){A[(l*H+y)*W+x]=s/(2*R+1);s+=A[y*W+(x+R+1)%W]-A[y*W+(x-R+W)%W]}}}}
  if(SEWN.size>60)SEWN.delete(SEWN.keys().next().value);SEWN.set(key,it);return it;
}
/** How bright each step of light is: cool and deep in the shade, warm in the sun, with a soft shine at the top. far: how much of the air lies before it. */
function tones(night,far){
  const o={},air=hex(night?'#2a3970':'#bcd8e6'),a=night?[.135,.165,.29]:[.44,.47,.60],b=night?[.40,.46,.70]:[1.10,1.06,.985];for(const [k,j] of [['r',0],['g',1],['b',2]]){const m=o[k]=new Int32Array(256),p=o['a'+k]=new Int32Array(256);for(let n=0;n<256;n++){const t=Math.pow(n/255,1.05);m[n]=256*mix(a[j],b[j],t)*(1-far);p[n]=air[j]*far+(night?14:40)*Math.pow(clamp((n/255-.80)/.20),2)}}return o;
}
/** Paints the cloth of one balloon the way it is turned now. burn: how strongly the burner shines, 0..1. */
function dye(img,m,c,turn,T,burn,night){
  const px=img.data,{n,at,u,v,d,lu,lv,g0,g1}=m,W=c.W,{r,g,b,bu,bv}=c,mr=T.r,mg=T.g,mb=T.b,ar=T.ar,ag=T.ag,ab=T.ab,F=Math.round(burn*(night?330:150)),fr=F,fg=F*.74|0,fb=F*.42|0,D=night?0:200,rot=((Math.round(turn/TAU*G*m.gore)%W)+W)%W;
  for(let i=0;i<n;i++){let k=u[i]%W+rot;if(k>=W)k-=W;k+=v[i]*W;let l=d[i]+((bu[k]*lu[i]+bv[k]*lv[i])>>8);l=l<0?0:l>255?255:l;const a=g0[i]*D,e=g1[i],q=at[i],x=(mr[l]+(a+e*fr>>8)),y=(mg[l]+(a+e*fg>>8)),z=(mb[l]+(a+e*fb>>8));px[q]=(r[k]*x>>8)+ar[l];px[q+1]=(g[k]*y>>8)+ag[l];px[q+2]=(b[k]*z>>8)+ab[l]}
}
// ---- wicker, leather, sand and iron, each painted once for its size and light
const MADE=new Map,made=(key,w,h,fn)=>{let c=MADE.get(key);if(!c){if(MADE.size>90)MADE.clear();c=sheet(w*2,h*2);const g=c.getContext('2d');g.scale(2,2);fn(g,w,h);MADE.set(key,c)}return c};
const dusk=(g,w,h,night,warm)=>{if(!night)return;g.globalCompositeOperation='source-atop';g.fillStyle='rgba(13,20,58,.56)';g.fillRect(0,0,w,h);const q=g.createLinearGradient(0,0,0,h);q.addColorStop(0,`rgba(255,176,92,${warm})`);q.addColorStop(.7,'rgba(255,150,80,0)');g.fillStyle=q;g.fillRect(0,0,w,h);g.globalCompositeOperation='source-over'};
/** A round basket: willow woven over and under, a padded rim, a leather foot. w and h are its own size, with a little room around it. */
const basket=(R,night)=>made(`basket${R}|${night}`,R*.78,R*.60,(g,w,h)=>{
  const x0=R*.04,x1=w-R*.04,y0=R*.05,y1=h-R*.04,cx=w/2,side=v=>(x1-x0)/2*mix(1,.88,v*v);g.save();g.beginPath();g.moveTo(cx-side(0),y0);for(let n=1;n<=10;n++)g.lineTo(cx-side(n/10),mix(y0,y1,n/10));for(let n=10;n>=0;n--)g.lineTo(cx+side(n/10),mix(y0,y1,n/10));g.closePath();g.fillStyle='#5a3515';g.fill();g.clip();
  const rows=Math.max(7,Math.round(R/6.2)),cols=Math.max(9,Math.round(R/6)),rh=(y1-y0)/rows;for(let j=0;j<rows;j++){const v=(j+.5)/rows,y=y0+j*rh;for(let k=0;k<cols;k++){const a=(k/cols-.5)*PI,b=((k+1)/cols-.5)*PI,X=cx+side(v)*Math.sin(a),W=side(v)*(Math.sin(b)-Math.sin(a)),over=(j+k)%2,l=.62+.38*Math.cos((a+b)/2+.7);const q=g.createLinearGradient(0,y,0,y+rh);q.addColorStop(0,blend('#5b3413',over?'#f0c27c':'#c08a4a',l));q.addColorStop(.45,blend('#4a290e',over?'#d49a52':'#94612c',l));q.addColorStop(1,blend('#2e1807',over?'#8a5524':'#5e3814',l));g.fillStyle=q;g.beginPath();g.ellipse(X+W/2,y+rh*.5,W*(over?.68:.42),rh*(over?.56:.44),0,0,TAU);g.fill()}}
  const s=g.createLinearGradient(x0,0,x1,0);s.addColorStop(0,'#2a140040');s.addColorStop(.28,'#fff0d01c');s.addColorStop(.62,'#2a140022');s.addColorStop(1,'#2a1400a6');g.fillStyle=s;g.fillRect(0,0,w,h);const u=g.createLinearGradient(0,y0,0,y1);u.addColorStop(0,'#1d0d0080');u.addColorStop(.28,'#1d0d0000');g.fillStyle=u;g.fillRect(0,0,w,h);
  const f=g.createLinearGradient(x0,0,x1,0);f.addColorStop(0,'#7a4a24');f.addColorStop(.3,'#a8703c');f.addColorStop(1,'#3f210d');g.fillStyle=f;g.fillRect(0,y1-R*.055,w,R*.06);g.restore();
  const m=g.createLinearGradient(x0,0,x1,0);m.addColorStop(0,'#7d3b22');m.addColorStop(.28,'#c9704a');m.addColorStop(.6,'#96482a');m.addColorStop(1,'#4d2010');g.fillStyle=m;g.beginPath();g.roundRect(x0-R*.018,y0-R*.035,x1-x0+R*.036,R*.085,R*.042);g.fill();g.fillStyle='#ffffff30';g.beginPath();g.roundRect(x0+R*.01,y0-R*.024,x1-x0-R*.10,R*.022,R*.011);g.fill();dusk(g,w,h,night,.55)});
const BW=.25,BH=.34;   // How large a sack is, in radii.
/** A small sack of sand, tied at its neck. */
const bag=(R,night)=>made(`bag${R}|${night}`,R*BW,R*BH,(g,w,h)=>{
  const x=w/2;g.beginPath();g.moveTo(x-w*.13,h*.17);g.bezierCurveTo(x-w*.52,h*.36,x-w*.50,h*.97,x-w*.20,h*.97);g.lineTo(x+w*.20,h*.97);g.bezierCurveTo(x+w*.50,h*.97,x+w*.52,h*.36,x+w*.13,h*.17);g.closePath();const q=g.createLinearGradient(0,h*.1,w,h);q.addColorStop(0,'#fffaea');q.addColorStop(.42,'#f0dcb2');q.addColorStop(1,'#a07c4c');g.fillStyle=q;g.fill();g.strokeStyle='#5c3f1f66';g.lineWidth=Math.max(.6,w*.04);g.stroke();g.save();g.clip();g.strokeStyle='#7b582d55';g.lineWidth=Math.max(.5,w*.035);for(let n=-2;n<3;n++){g.beginPath();g.moveTo(x+n*w*.05,h*.18);g.quadraticCurveTo(x+n*w*.16,h*.34,x+n*w*.17,h*.52);g.stroke()}g.restore();
  g.fillStyle='#ead2a0';g.beginPath();g.moveTo(x-w*.12,h*.15);g.lineTo(x-w*.21,h*.03);g.quadraticCurveTo(x,h*.08,x+w*.21,h*.03);g.lineTo(x+w*.12,h*.15);g.fill();g.strokeStyle='#8c3f25';g.lineWidth=Math.max(1,w*.09);g.beginPath();g.moveTo(x-w*.14,h*.165);g.lineTo(x+w*.14,h*.165);g.stroke();dusk(g,w,h,night,.30)});
/** A flame of the burner, from its nozzle up. k: how much gas, 0..1 */
function flame(g,x,y,H,k,t){
  g.save();g.globalCompositeOperation='lighter';const f=.86+.10*Math.sin(t*47)+.07*Math.sin(t*31+1),L=H*k*f,sway=H*.05*Math.sin(t*19);for(const [s,w,c0,c1] of [[1,.20,'255,120,24','255,70,0'],[.80,.145,'255,190,70','255,130,20'],[.52,.09,'255,244,206','255,214,120']]){const l=L*s,q=g.createLinearGradient(0,y,0,y-l);q.addColorStop(0,`rgba(90,150,255,${.55*k})`);q.addColorStop(.16,`rgba(${c0},${.85*k})`);q.addColorStop(.65,`rgba(${c1},${.55*k})`);q.addColorStop(1,`rgba(${c1},0)`);g.fillStyle=q;g.beginPath();g.moveTo(x-H*w*.30,y);g.bezierCurveTo(x-H*w,y-l*.35,x-H*w*.5+sway,y-l*.75,x+sway,y-l);g.bezierCurveTo(x+H*w*.5+sway,y-l*.75,x+H*w,y-l*.35,x+H*w*.30,y);g.fill()}g.restore()}

// ---- one balloon: where it hangs, how it swings, and its picture. Lengths are in radii of its cloth, from the lower edge of the skirt.
const RING=.40,RIM=.70,FOOT=1.20,MOST=8;
export const TALL=SKIRT*Math.cos(TILT)+FOOT;
let born=0;
/** What a balloon is told: part 0..1 of its steps are done, left: how many are still to do, all: how many there are. */
export const heightOf=(part,all)=>!all||!part?0:part>=1?1:.13+.70*part;
export const bagsOf=(left,all)=>left?Math.ceil(left/Math.max(1,Math.ceil(all/MOST))):0;
export function balloon(kind){
  const r=seeded(101+37*++born),b={kind,R:60,x:0,y:0,home:0,off:0,vo:0,lift:0,vl:0,to:0,wait:0,lean:0,la:0,swing:0,sa:0,here:0,turn:r()*TAU,rate:(.036+.024*r())*(r()<.5?-1:1),spin:0,burn:0,fire:0,next:3+9*r(),seed:r()*TAU,bags:[],sand:0,show:1,far:0,size:1,hot:0,dyed:null,r};
  b.hang=n=>{while(b.bags.length>n){const a=b.bags.splice(b.bags.length>>1,1)[0];b.onfall?.(a)}while(b.bags.length<n)b.bags.push({a:(r()-.5)*.8,v:0,in:0,x:0,l:.1})};
  /** Where bag k of n hangs under the rim. */
  b.place=(k,n)=>{const two=n>4,m=two?Math.ceil(n/2):n,low=two&&k%2,c=low?Math.floor(n/2):m,j=two?k>>1:k;return[c<2?low?0:.16:(j-(c-1)/2)*Math.min(c<3?.50:.29,.72/(c-1)),low?.30:.07]};
  b.step=(dt,t,free=1)=>{
    b.wait=Math.max(0,b.wait-dt);const to=b.wait>0?b.was??b.to:b.to;b.vl+=((to-b.lift)*2.3-b.vl*2.15)*dt;b.lift+=b.vl*dt;if(b.lift<0){b.lift=0;b.vl*=-.15}const up=smooth(b.lift/.07)*free;
    const air=up*(5.5*Math.sin(t*.23+b.seed)+3.2*Math.sin(t*.61+b.seed*2.3)),pull=(b.home+air*(b.roam||1)*b.R*.022-b.x)*1.25-b.vo*1.5;b.vo+=pull*dt;b.x+=b.vo*dt;
    b.la+=((-b.lean+clamp(-b.vo*.0030,-.16,.16)+.012*Math.sin(t*.8+b.seed)*(.4+.6*up))*9-b.la*2.3)*dt;b.lean+=b.la*dt;b.sa+=((-b.swing*up)*13-b.sa*(up>.5?1.0:5)-pull*.010*up-(1-up)*b.swing*40)*dt;b.swing+=b.sa*dt;
    b.spin*=Math.exp(-dt*.8);b.turn+=(b.rate*(.35+.65*up)+b.spin)*dt;
    b.next-=dt;if(b.next<0){b.next=8+11*r();if(up>.5){b.fire=Math.max(b.fire,.55+.6*r());b.vl+=.010}}b.fire=Math.max(0,b.fire-dt);b.burn+=((b.fire>0?1:0)-b.burn)*(1-Math.exp(-dt*(b.fire>0?13:4.5)));if(b.burn<.004)b.burn=0;b.sand=Math.max(0,b.sand-dt);if(b.pic)b.here=Math.min(1,b.here+dt*2.4);b.show+=(1-b.show)*(1-Math.exp(-dt*2.2));b.hot+=((b.on?1:0)-b.hot)*(1-Math.exp(-dt*7));
    const n=b.bags.length;b.bags.forEach((a,k)=>{const [x,l]=b.place(k,n);a.in=Math.min(1,a.in+dt*1.6);const q=1-Math.exp(-dt*5);if(a.set){a.x+=(x-a.x)*q;a.l+=(l-a.l)*q}else{a.set=true;a.x=x;a.l=l}a.v+=(-a.a*38-a.v*1.5-pull*.024*up-b.sa*.5+.5*Math.sin(t*1.3+k*2.1+b.seed)*up)*dt;a.a+=a.v*dt});
  };
  /** Blown upon: speed in points a second, near 0..1. */
  b.push=(vx,vy,near)=>{b.vo+=vx*near;b.vl-=vy*near*.0006;b.spin+=vx*near*.004};
  b.paint=(g,t,night,z,now)=>{
    // Small ones are painted larger than they are shown: their seams stay clean.
    const s=b.size*(1+.035*b.hot)*mix(.45,1,smooth(b.show)),R=b.R,u=R*s,aim=(b.aim||R)*z,fine=aim<92?1.3:1,m=mouldOf(Math.min(170,aim*fine),t,now),c=m&&sewn(b.kind,m,t,now);if(!c&&(!b.pic||b.sewn!==b.kind)){DAY.need=t;return}if(m.R<aim*fine*.7)DAY.need=t;const glow=night?Math.max(.56+.07*Math.sin(t*1.1+b.seed),b.burn*(.92+.08*Math.sin(t*16+b.seed))):b.burn*(.92+.08*Math.sin(t*16+b.seed));
    if(c&&(b.m!==m||b.sewn!==b.kind)){b.m=m;b.sewn=b.kind;b.cloth=c;b.pic=sheet(m.w,m.h);b.g=b.pic.getContext('2d');b.img=b.g.createImageData(m.w,m.h);for(let i=0;i<m.n;i++)b.img.data[m.at[i]+3]=m.o[i];b.dyed=null}
    const M=b.m,d=b.dyed,far=Math.round(b.far*40)/40;b.tick=!b.tick;if(!d||d.night!==night||d.far!==far||b.tick&&(Math.abs(d.turn-b.turn)*aim>.7*z||Math.abs(d.glow-glow)>.06)){if(!d||d.night!==night||d.far!==far)b.tones=tones(night,far);dye(b.img,M,b.cloth,b.turn,b.tones,glow,night);b.g.putImageData(b.img,0,0);b.dyed={night,far,turn:b.turn,glow}}
    const up=smooth(b.lift/.07),bob=up*(Math.sin(t*.9+b.seed)*1.6+Math.sin(t*.37+b.seed*3)*2.2);g.save();g.translate(b.x,b.y+bob-FOOT*u-(SKIRT-1)*u);const o=b.fade*(now?1:smooth(b.here));if(o<1)g.globalAlpha=o;g.rotate(b.lean);g.translate(0,(SKIRT*Math.cos(TILT)-1)*u);
    const wire=(front)=>{g.lineWidth=Math.max(.6,u*.010);g.strokeStyle=front?(night?'#c9b28a':'#5b4a3a'):(night?'#5a5570':'#8c8478');g.beginPath();for(let k=0;k<12;k++){const a=k/12*TAU+b.turn;if(Math.cos(a)>0!==front)continue;const x=.315*Math.sin(a),y=-.315*Math.cos(a)*TILT;g.moveTo(x*u,y*u);g.lineTo(ex(.17*Math.sin(a),RING),ey(.17*Math.sin(a),RING))}g.stroke()};
    const ca=Math.cos(b.swing),sa=Math.sin(b.swing),ex=(x,y)=>(x*ca-y*sa)*u,ey=(x,y)=>(x*sa+y*ca)*u;wire(false);
    if(b.burn>.02){soft(g,ex(0,RING-.1),ey(0,RING-.1),u*.55,u*.55,'#ffb14a',.42*b.burn);flame(g,ex(0,RING-.05),ey(0,RING-.05),u*.62,b.burn,t+b.seed)}
    g.drawImage(b.pic,-M.cx/M.R*u,-(M.oy/M.R+SKIRT*Math.cos(TILT))*u,M.w/M.R*u,M.h/M.R*u);wire(true);
    // Burner, ring, poles and basket hang from the skirt and swing below it
    g.save();g.rotate(b.swing);g.strokeStyle=night?'#8a7a66':'#6b4a2c';g.lineWidth=Math.max(1,u*.032);g.lineCap='round';g.beginPath();for(const x of [-1,1]){g.moveTo(x*.165*u,RING*u);g.lineTo(x*.30*u,RIM*u+u*.02)}g.stroke();g.lineWidth=Math.max(.7,u*.016);g.beginPath();for(const x of [-.3,.35]){g.moveTo(x*.16*u,RING*u);g.lineTo(x*.27*u,RIM*u)}g.stroke();
    const q=g.createLinearGradient(-.17*u,0,.17*u,0);q.addColorStop(0,night?'#4e5674':'#9aa3ab');q.addColorStop(.3,night?'#9aa6cc':'#f3f6f8');q.addColorStop(1,night?'#2b3150':'#58626c');g.fillStyle=q;g.beginPath();g.roundRect(-.185*u,(RING-.025)*u,.37*u,.05*u,.025*u);g.fill();for(const x of [-.075,.075]){g.beginPath();g.roundRect((x-.045)*u,(RING-.12)*u,.09*u,.12*u,.02*u);g.fill()}
    const B=basket(Math.round(u),night);g.drawImage(B,-.39*u,(FOOT-.56)*u,.78*u,.60*u);
    const S=bag(Math.round(u),night);g.lineWidth=Math.max(.8,u*.014);for(const pass of [1,0])b.bags.forEach((a,k)=>{if((b.bags.length>4&&k%2)!=pass)return;const o=smooth(a.in),x=a.x*u,y=(RIM+.03)*u,l=a.l*u*o;g.save();g.translate(x,y);g.rotate(a.a-b.swing*.6);g.strokeStyle=night?'#a08c66':'#7a5c36';g.beginPath();g.moveTo(0,0);g.lineTo(0,l+u*.03);g.stroke();g.globalAlpha*=o;g.drawImage(S,-BW/2*u*o,l,BW*u*o,BH*u*o);g.restore()});
    g.restore();g.restore();
    if(night&&b.halo!==false)soft(g,b.x,b.y+bob-(FOOT+1.1)*u,u*2.3,u*2.3,'#ffb765',.10+.16*b.burn);
  };
  return b;
}
/** Farms on the floor of the valley: white walls and warm roofs, and a light in the window by night. */
function farms(g,w,h,L,night){
  const r=seeded(31),f=VIEW*h,line=LINE*h,warm=(c,D)=>blend(c,L.haze,D);for(const [sx,z] of [[-.17,980],[-.150,1010],[-.156,1090],[.03,1240],[.046,1290],[-.30,1420],[-.285,1450],[.20,1500],[.215,1560],[.223,1490],[-.07,1900],[-.055,1960],[-.062,2040],[.33,2150],[.345,2210],[.10,2500],[.112,2560]].sort((a,b)=>b[1]-a[1])){
    const x=sx*z*w/h/VIEW*1.9,px=w/2+x/z*f;if(px<0||px>w)continue;const y=line-f*(height(x,z)-EYE)/z;let hid=false;for(let q=340;q<z-30;q*=1.03)if(line-f*(height(x/z*q,q)+(q<900?6:2)-EYE)/q<y-f/z*4){hid=true;break}if(hid)continue;const u=Math.max(2.2,f/z*5),D=(1-Math.exp(-z/4300))*.9,W=u*(1.5+.8*r()),H=u*.62;
    soft(g,px+W*.7,y,W*1.1,u*.26,night?'#050a18':'#24432a',.45);if(night){soft(g,px-W*.2,y-H*.3,u*1.5,u*.9,'#ffb765',.30);g.fillStyle=warm('#8d99c4',D);g.fillRect(px-W/2,y-H,W*.62,H);g.fillStyle=warm('#4d5a8c',D);g.fillRect(px+W*.12,y-H,W*.38,H);g.fillStyle=warm('#54496f',D)}else{g.fillStyle=warm('#fff6e4',D);g.fillRect(px-W/2,y-H,W*.62,H);g.fillStyle=warm('#c3bcae',D);g.fillRect(px+W*.12,y-H,W*.38,H);g.fillStyle=warm('#c65f3c',D)}
    g.beginPath();g.moveTo(px-W*.56,y-H*.94);g.lineTo(px-W*.38,y-H*1.75);g.lineTo(px+W*.34,y-H*1.75);g.lineTo(px+W*.56,y-H*.94);g.fill();g.fillStyle=night?'#ffd079':warm('#6d7f88',D);for(const k of [-.30,-.06])g.fillRect(px+W*k-u*.09,y-H*.66,Math.max(1,u*.18),Math.max(1,u*.22))}
}
// ---- what stands on the near hill: trees of many small leaves, grass, flowers. Painted over the country once.
function* near_(g,w,h,L,night){
  const r=seeded(23),f=VIEW*h,line=LINE*h,leaves=L.leaf.map((c,n)=>{const p=sheet(64,64),q=p.getContext('2d');for(let k=0;k<30;k++){const a=r()*TAU,d=Math.sqrt(r())*23;q.save();q.translate(32+d*Math.cos(a),32+d*Math.sin(a));q.rotate(r()*TAU);q.fillStyle=blend(c,L.leaf[clamp(n+(r()<.5?-1:1),0,4)],r()*.8);q.beginPath();q.ellipse(0,0,6.6,3.4,0,0,TAU);q.fill();q.restore()}return p});
  // Which points of the near hill can be seen: a height is hidden when something nearer reaches above it.
  const at=(px,z)=>[px,line-f*(near((px-w/2)/f*z,z)-EYE)/z],cols=Math.ceil(w/48)+1,zs=Array.from({length:46},(_,n)=>58+n*8),top=[];for(let c=0;c<cols;c++){let m=1e9;top.push(zs.map(z=>m=Math.min(m,at(c*48,z)[1])))}
  const open=(px,z,y)=>{const c=clamp(Math.round(px/48),0,cols-1),n=clamp(Math.floor((z-58)/8),0,45);return y<=top[c][n]+1.5};
  // Grass in tufts, lighter where the light catches it
  const tone=night?['#12302f','#1b3f3b','#264f49','#30605a']:['#4d8434','#6da244','#93bd52','#bfd873'];for(let n=0;n<4;n++){g.strokeStyle=tone[n];g.globalAlpha=night?.30:.34;g.lineWidth=Math.max(.55,h/900);g.beginPath();for(let k=0;k<w*h/90;k++){if(k%2400===2399){g.stroke();yield;g.beginPath()}const px=r()*w,z=60*Math.pow(6.2,r()*.86),[x,y]=at(px,z);if(!open(px,z,y))continue;const X=(px-w/2)/f*z,m=noise(X/7+n*9,z/9);if(m<.34+.1*n)continue;const l=h*(.40/z)*(.7+r());g.moveTo(x,y);g.lineTo(x+l*(r()-.35),y-l)}g.stroke();yield}g.globalAlpha=1;
  const blooms=night?['#4d5b88','#655d8c','#7d7268']:['#ffffff','#fff1b8','#ffcf52','#f08a6b','#c79be6'],all=[];for(let k=0;k<w*3.4;k++){if(k%1800===1799)yield;const px=r()*w,z=70+190*Math.pow(r(),1.3),[x,y]=at(px,z),X=(px-w/2)/f*z;if(y>h+4||!open(px,z,y)||noise(X/13+40,z/15)+.35*noise(X/3,z/4+7)<.80)continue;all.push([z,x,y,Math.floor(noise(X/26,z/24+9)*2.2*blooms.length+r()*1.7)%blooms.length])}
  all.sort((a,b)=>b[0]-a[0]);for(const [z,x,y,c] of all){const u=h*.30/z*(.62+.85*r()),flat=.5+.5*r(),Y=y-u*(1.6+r());g.strokeStyle=night?'#1b3f3b':'#4d8434';g.lineWidth=u*.22;g.beginPath();g.moveTo(x,y);g.lineTo(x,Y);g.stroke();g.fillStyle=blooms[c];if(u<1.4){g.beginPath();g.ellipse(x,Y,u*.72,u*.56,0,0,TAU);g.fill();continue}const a0=r()*TAU;for(let n=0;n<5;n++){const a=a0+n/5*TAU;g.beginPath();g.ellipse(x+u*.44*Math.cos(a),Y+u*.40*flat*Math.sin(a),u*.36,u*.32*flat,0,0,TAU);g.fill()}g.fillStyle=c===2?'#a8641c':night?'#b8a070':'#f2b632';g.beginPath();g.arc(x,Y,u*.24,0,TAU);g.fill()}yield;
  // Trees at both edges, the farthest first
  const spots=[[.02,205,1.15],[.105,248,.95],[.17,300,1],[.245,330,.85],[-.03,190,1.2],[-.115,262,1],[.31,352,.8]].map(([x,z,s])=>[(x<0?w+x*h*2.4:x*h*2.4),z,s]).sort((a,b)=>b[1]-a[1]);
  for(const [px,z,S] of spots){const [x,y]=at(px,z),u=f/z*S*4.6;g.save();g.translate(x+u*1.5,y+u*.05);g.scale(1,.24);const q=g.createRadialGradient(0,0,0,0,0,u*2.4);q.addColorStop(0,night?'rgba(4,10,26,.55)':'rgba(26,58,30,.50)');q.addColorStop(1,'rgba(26,58,30,0)');g.fillStyle=q;g.beginPath();g.arc(0,0,u*2.4,0,TAU);g.fill();g.restore();
    const b=g.createLinearGradient(x-u*.2,0,x+u*.25,0);b.addColorStop(0,night?'#33354a':'#8a6a49');b.addColorStop(1,night?'#11131f':'#3d2a1c');g.fillStyle=b;g.beginPath();g.moveTo(x-u*.20,y+u*.1);g.quadraticCurveTo(x-u*.09,y-u*.6,x-u*.10,y-u*1.6);g.lineTo(x+u*.10,y-u*1.6);g.quadraticCurveTo(x+u*.10,y-u*.6,x+u*.24,y+u*.1);g.fill();
    const q0=r(),lean=(q0-.5)*.5,balls=[[lean*.4,1.95,0,1.0],[-.78+lean*.2,1.42+.3*q0,.1,.72],[.80,1.68-.3*q0,-.1,.74],[.12+lean,2.62,0,.66],[-.36+lean,2.35,.2,.6]],all=[];for(let n=0;n<230;n++){const [bx,by,bz,R]=balls[n%5],v=r()*2-1,a=r()*TAU,s=Math.sqrt(1-v*v),d=R*(.74+.30*r()),nx=s*Math.cos(a),nz=s*Math.sin(a);all.push([bz+nz*d,x+u*(bx+nx*d),y-u*(by+v*d),clamp(.44+(-nx*.60+v*.58+nz*.42)*.52+(r()-.5)*.16),r()*TAU])}
    all.sort((a,b)=>a[0]-b[0]);const e=u*.74;for(const [,X,Y,l,a] of all){g.save();g.translate(X,Y);g.rotate(a);g.drawImage(leaves[Math.min(4,Math.floor(l*5))],-e/2,-e/2,e,e);g.restore()}
    yield}
}
/** A flower of the meadow: four colours, each turned two ways. */
const bloom=(k,night)=>made(`bloom${k}|${night}`,24,24,g=>{g.translate(12,12);g.fillStyle=(night?['#66749f','#74679a','#857693','#957f70']:['#ffffff','#f4694b','#ffd052','#c58be2'])[k%4];for(let n=0;n<6;n++){const e=n/6*TAU+(k>3?.5:0);g.beginPath();g.ellipse(6.2*Math.cos(e),4.6*Math.sin(e),4.6,3,e,0,TAU);g.fill()}g.fillStyle=night?'#c2a673':k%4===1?'#47201a':'#e8a126';g.beginPath();g.arc(0,0,3.2,0,TAU);g.fill()});
/** Tall grass and flowers right before the eye. They bend in the wind and away from the hand. */
function meadow(){
  const r=seeded(41),list=[];let W=0,H=0,bend=null;const tone={day:['#417d2d','#5b9239','#7dab49'],night:['#0c211f','#123029','#1a3f35']};
  return{push(x,v){if(bend)for(const a of list){const d=(a.x*W-x)/70;a.v+=v*.004*Math.exp(-d*d)}},step(dt,t,w,h){W=w;H=h;if(!bend){bend=true;for(let n=0;n<460;n++){const q=r();list.push({x:(n%3?Math.pow(q,1.7)*.5*(n%2?1:-1)+(n%2?0:1):q),l:.022+.045*r()*r()+.018*r(),b:(r()-.5)*.6,f:n%11===0?1+Math.floor(r()*4):0,s:r()*TAU,c:n%3,a:0,v:0})}}
      for(const a of list){const wind=.10*Math.sin(t*.9+a.x*9)+.06*Math.sin(t*2.1+a.s);a.v+=((wind-a.a)*26-a.v*3.2)*dt;a.a+=a.v*dt}},
    paint(g,w,h,night){if(!bend)return;const c=tone[night?'night':'day'];for(let k=0;k<3;k++){g.fillStyle=c[k];g.beginPath();for(const a of list){if(a.c!==k)continue;const x=a.x*w,l=a.l*h*(a.f?1.15:1),b=(a.b+a.a)*l,s=Math.max(.7,h*(a.f?.0011:.0019));g.moveTo(x-s,h+3);g.quadraticCurveTo(x-s*.6+b*.25,h-l*.55,x+b,h-l);g.quadraticCurveTo(x+s+b*.25,h-l*.5,x+s,h+3)}g.fill()}
      for(const a of list)if(a.f){const l=a.l*h*1.15,k=a.f-1+(a.s>PI?4:0),u=h*.0066*(.62+.75*(a.s*7.3%1));g.save();g.translate(a.x*w+(a.b+a.a)*l,h-l);g.rotate((a.b+a.a)*1.5);g.scale(1,.55+.45*(a.s*3.1%1));g.drawImage(bloom(k,night),-u*1.2,-u*1.2,u*2.4,u*2.4);g.restore()}}};
}
/** A bank of cloud, lit from the upper left. */
function* cloud(w,h,seed,L){
  const c=sheet(w,h),g=c.getContext('2d'),img=g.createImageData(c.width,c.height),p=img.data,W=c.width,H=c.height,a=hex(L.cloud),b=hex(L.under),f=(x,y)=>{const u=x/W*2-1,v=y/H,d=1-Math.pow(Math.abs(u),2.4),e=v>.66?1-Math.pow((v-.66)/.34,1.4):1-Math.pow((.66-v)/.66,2.2);return cloudy(x/H*2.1+seed,y/H*2.9+seed*1.7,5)*.86+.42*Math.max(0,d)*Math.max(0,e)-.18};
  for(let y=0;y<H;y++){for(let x=0;x<W;x++){const m=f(x,y),o=smooth((m-.45)/.15);if(o<=0)continue;const l=clamp(.60+3.0*(m-f(x-H*.055,y-H*.075))+.25*(1-y/H*1.4)),i=(y*W+x)*4;for(let k=0;k<3;k++)p[i+k]=mix(b[k],a[k],l);p[i+3]=235*o}if(y%8===7)yield}
  g.putImageData(img,0,0);return c;
}
/** Mist that has no beginning and no end: its left edge continues its right one. */
const mistOf=L=>{const W=450,H=64,c=sheet(W,H),g=c.getContext('2d'),img=g.createImageData(W,H),p=img.data,m=hex(L.mist);for(let y=0;y<H;y++)for(let x=0;x<W;x++){const k=x/W,v=mix(cloudy(x/105,y/17+3),cloudy((x-W)/105,y/17+3),k),i=(y*W+x)*4,s=Math.sin(PI*(y+.5)/H);p[i]=m[0];p[i+1]=m[1];p[i+2]=m[2];p[i+3]=255*smooth((v-.36)/.42)*s*s}g.putImageData(img,0,0);return g.createPattern(c,'repeat-x')};
const PICTURES=new Map;
/** The whole view behind the balloons. The sky is there at once, a moment later the land with its trees, a little soft, and it becomes clear while one looks. Each part fades in by itself: a the land, b what stands on it, c the clear picture, d the clouds. */
function* view(w,h,z,night,still,give){
  const key=[w,h,z,night].join(),L=LIGHT[night?'night':'day'];if(PICTURES.has(key))return give(PICTURES.get(key));const it={night,w,h,clouds:[],a:0,b:0,c:0,d:0};
  const sky=sheet(w,h),s=sky.getContext('2d'),q=s.createLinearGradient(0,0,0,h*.64);q.addColorStop(0,L.top);q.addColorStop(.52,L.mid);q.addColorStop(1,L.low);s.fillStyle=q;s.fillRect(0,0,w,h);soft(s,-w*.02,h*.50,w*.55,h*.42,L.glow,night?.22:.62);
  if(night){const r=seeded(5);for(let n=0;n<w*h/3400;n++){const x=r()*w,y=Math.pow(r(),1.4)*h*.56,o=r();s.fillStyle=`rgba(226,232,255,${(.25+.65*o*o)*(1-y/h)*(x<w*.4&&y>h*.05&&y<h*.42?.35:1)})`;s.beginPath();s.arc(x,y,.45+.9*o*o,0,TAU);s.fill()}}
  it.sky=sky;give(it);yield;const trees=[],top=sheet(w*z,h*z),g=top.getContext('2d');it.land=yield*country(w*.25,h*.25,L,trees);give(it);g.scale(z,z);yield*woods(g,w,h,L,trees);farms(g,w,h,L,night);yield;yield*near_(g,w,h,L,night);it.front=top;it.mist=mistOf(L);give(it);yield;
  for(const [n,cw] of [[2.2,.36],[7.9,.27],[14.6,.21]])it.clouds.push(yield*cloud(Math.min(620,w*cw)*Math.min(z,1.5),Math.min(620,w*cw)*Math.min(z,1.5)*.36,n,L));
  const k=Math.min((still?1:1.3)*z,Math.sqrt(2.2e6/(w*h))),land=yield*country(w*k,h*k,L),all=sheet(w*z,h*z),q2=all.getContext('2d');q2.imageSmoothingQuality='high';q2.drawImage(land,0,0,all.width,all.height);q2.drawImage(top,0,0);it.fine=all;give(it);if(PICTURES.size>3)PICTURES.delete(PICTURES.keys().next().value);PICTURES.set(key,it);
}

/** All goals over the valley. S.night, S.free(): [x, y] where the words end: balloons stay to the right of x, or below y when x is 0.
    set([{id, cloth, part, left, all}], at once), sail(id, then), hit(x, y) -> id, hot: the one under the hand or in the thoughts. */
export function balloons(S){
  let W=0,H=0,Z=1,work=null,here=null,old=null,way=null,mixd=1,free=[0,0],want=[],hot='',last=null,quick=true,sown='';const all=new Map,falls=[],dust=[],r=seeded(77),grass=meadow();
  const ground=(b,x=b.home)=>{const z=[92,122,158][b.row];return LINE*H-VIEW*H*(near((x-W/2)/(VIEW*H)*z,z)-EYE)/z+H*.006},room=()=>free[0]?[free[0],W-14]:[14,W-14],roof=()=>free[0]?16:free[1]+10;
  /** Everybody gets a place of their own, in the order in which they hide each other least. Whoever is there already stays among the same neighbours when one comes or goes. Then those at the same height move aside. */
  function lay(){
    if(!W)return;free=S.free?.()||[0,0];const l=want.map(a=>all.get(a.id)).filter(Boolean),n=l.length,[x0,x1]=room(),y0=roof(),R=clamp(Math.sqrt((x1-x0)*(H-y0)*.104/(n||1)),18,Math.min((H*.93-y0)*.180,(x1-x0)*.40)),y=b=>mix(ground(b,b.goal),y0+TALL*b.aim,b.to),key=l.map(b=>b.id).join();
    // How deep two of them lie in each other, cloth in cloth or a basket in a cloth: [depth, which way]
    const clash=(a,b)=>{const ya=y(a),yb=y(b),A=a.aim,B=b.aim,side=b.goal-a.goal;let most=0;for(const [ra,ha,rb,hb] of [[A,2.62*A,B,2.62*B],[A*.42,.35*A,B,2.62*B],[A,2.62*A,B*.42,.35*B]]){const m=ra+rb;most=Math.max(most,m-Math.hypot(side,(yb-hb-ya+ha)*.86))}return[most,side]};
    const put=()=>{for(const b of l){b.aim=R*[1,.84,.70][b.row];b.goal=x0+b.aim+((b.slot??0)+.5)/n*Math.max(0,x1-x0-2*b.aim)}},worst=()=>{put();let sum=0;for(let i=0;i<n;i++)for(let j=i+1;j<n;j++){const o=clash(l[i],l[j])[0]/R;sum+=o*o}return sum},rows=[[0,2,1],[0,1,2],[1,0,2],[2,0,1]];
    if(key!==sown){
      const old=l.filter(b=>b.slot!=null).sort((a,b)=>a.slot-b.slot),fresh=l.filter(b=>b.slot==null);sown=key;
      if(quick||!old.length){let best=1e9,keep=[];for(let step=1;step<Math.max(2,Math.min(n,12));step++){if([2,3,5,7,11].some(p=>n%p===0&&step%p===0))continue;for(let turn=0;turn<Math.min(n,8);turn++)for(const p of rows){l.forEach((b,i)=>{b.slot=(i*step+turn)%n;b.row=n<3?0:p[i%3]});const w=worst();if(w<best-1e-6){best=w;keep=l.map(b=>[b.slot,b.row])}}}l.forEach((b,i)=>{[b.slot,b.row]=keep[i]})}
      else{for(const b of fresh)b.row=n<3?0:1;for(const b of fresh){let best=1e9,to=[0,0];for(let k=0;k<=old.length;k++)for(const row of n<3?[0]:[0,1,2]){const q=[...old];q.splice(k,0,b);q.forEach((a,i)=>{a.slot=i});b.row=row;const w=worst();if(w<best-1e-6){best=w;to=[k,row]}}old.splice(to[0],0,b);b.row=to[1]}old.forEach((a,i)=>{a.slot=i})}
    }
    put();for(let k=0;k<90;k++)for(let i=0;i<n;i++)for(let j=i+1;j<n;j++){const a=l[i],b=l[j],[deep,side]=clash(a,b);if(deep<=0)continue;const p=deep*.10*(side<0||!side&&i>j?-1:1);a.goal=clamp(a.goal-p,x0+a.aim,x1-a.aim);b.goal=clamp(b.goal+p,x0+b.aim,x1-b.aim)}
    for(const b of l)if(b.fresh||quick){b.x=b.home=b.goal;b.R=b.aim;b.vo=0;b.fresh=false}
  }
  const high=b=>mix(ground(b,b.x),roof()+TALL*b.R,b.lift);
  function add(a){const b=balloon(a.cloth);b.id=a.id;b.fresh=true;b.fade=1;b.to=heightOf(a.part,a.all);b.lift=quick?Math.max(0,b.to-.10):0;b.show=quick?1:0;if(!quick)b.fire=1.6;b.hang(bagsOf(a.left,a.all));for(const q of b.bags)q.in=1;b.onfall=q=>{const u=b.R;falls.push({x:b.x+q.x*u,y:b.y-(FOOT-RIM)*u+q.l*u,vx:b.vo*.6+(r()-.5)*14,vy:-10,a:q.a,va:(r()-.5)*5,u,row:b.row,o:1,n:0})};all.set(a.id,b);return b}
  const it={all,get hot(){return hot},set hot(id){hot=id||''},get ready(){return!!here&&here.c>=1},get(id){return all.get(id)},
    set(l,at){
      const ids=new Set(l.map(a=>a.id));want=l;if(at)quick=true;if(!ids.has('+first'))all.delete('+first');for(const [id,b] of all)if(!ids.has(id)&&!b.sail&&!b.leave){if(quick)all.delete(id);else b.leave=.001}
      for(const a of l){let b=all.get(a.id);if(b?.leave||b?.sail){all.delete(a.id);b=null}if(!b)b=add(a);b.kind=a.cloth;const to=heightOf(a.part,a.all),n=bagsOf(a.left,a.all),less=b.left!=null&&a.left<b.left,on=to>b.to+1e-6;if(!quick&&on){b.was=b.to;b.wait=.45;b.fire=Math.max(b.fire,less?1.5:.8);if(b.bags.length===n&&less)b.sand=1.3}b.to=to;b.left=a.left;b.hang(n)}lay();quick=!W;
    },
    /** Off it goes, over the hills. then() when it is out of sight. */
    sail(id,then){const b=all.get(id);if(!b)return then?.();if(S.still){all.delete(id);return then?.()}b.sail=.001;b.then=then;b.fire=2.4;b.from=[b.x,b.y,b.R]},
    hit(x,y){let best=null;for(const b of all.values()){if(b.sail||b.leave)continue;const u=b.R*b.size,cy=b.y-(FOOT+SKIRT-1)*u;if(Math.hypot(x-b.x,(y-cy)*(y>cy?.72:1))<u*1.02||Math.abs(x-b.x)<u*.4&&y>b.y-FOOT*u-4&&y<b.y+6)if(!best||b.row<best.row||b.row===best.row&&Math.abs(x-b.x)<Math.abs(x-best.x))best=b}return best?.id||''},
    point(x,y,on){x*=W;y*=H;if(on&&last){const vx=clamp((x-last[0])*2.6,-90,90),vy=clamp((y-last[1])*2,-60,60);for(const b of all.values()){const d=Math.hypot(x-b.x,(y-b.y+b.R*2.4)*.8)/(b.R*1.9);if(b.lift>.02||b.row!=null)b.push(vx*(b.lift>.03?1:.25),b.lift>.03?vy:0,Math.exp(-d*d))}if(y>H*.72)grass.push(x,vx)}last=on?[x,y]:null;hot=on?it.hit(x,y):''},
    step(dt,t,w,h){
      if(w!==W||h!==H||here&&here.night!==S.night&&work?.night!==S.night||!here&&!work){W=w;H=h;const night=!!S.night;work=view(w,h,Z,night,S.still,v=>{way=v;if(v!==here&&(!here||v.fine||v.front&&(!here.fine||here.night!==v.night))){old=here;here=v;mixd=old?0:1;if(old){v.a=v.b=1;if(v.fine)v.c=v.d=1}}});way=null;work.night=night;quick=true;lay();quick=false}
      if(work)for(let n=S.still?1e5:!way?.land?12:way.front?3:5;n--;)if(work.next().done){work=null;break}
      grass.step(dt,t,w,h);if(here){const V=here,q=S.still?9:dt;mixd=Math.min(1,mixd+q*1.6);if(V.land)V.a=Math.min(1,V.a+q*3);if(V.front)V.b=Math.min(1,V.b+q*2.4);if(V.clouds.length>2)V.d=Math.min(1,V.d+q*.9);if(V.fine&&(V.c=Math.min(1,V.c+q*1.2))>=1){V.land=V.fine;V.front=null}}
      for(const b of all.values()){b.on=b.id===hot;if(b.goal!=null&&!b.sail){const k=1-Math.exp(-dt*1.3);b.home+=(b.goal-b.home)*k;b.R+=(b.aim-b.R)*k}b.step(dt,t);
        if(b.sail){const u=clamp((b.sail+=dt)/9),k=u*u*(3-2*u);b.x=mix(b.from[0],W+b.R*1.2,Math.pow(u,2.1))+0;b.vo=mix(b.vo,38,dt);b.y=mix(b.from[1],roof()+H*.21,k)-H*.03*Math.sin(PI*u);b.size=mix(1,.34,k);b.far=.62*k;b.fade=1-smooth((u-.86)/.14);if(b.sail>3.4&&b.sail<3.5)b.fire=1;if(u>=1){all.delete(b.id);b.then?.()}}
        else{b.y=high(b);if(b.leave){b.leave+=dt;b.vl+=dt*.5;b.fade=1-smooth(b.leave/1.1);b.size=1-.3*smooth(b.leave/1.1);if(b.leave>1.1)all.delete(b.id)}else b.far+=((b.row||0)*.055-b.far)*(1-Math.exp(-dt*4))}
        if(b.sand>0&&b.bags.length)for(let n=0;n<2;n++){const q=b.bags[b.bags.length>>1];dust.push({x:b.x+q.x*b.R+(r()-.5)*2,y:b.y-(FOOT-RIM-q.l-BH*.95)*b.R,vx:b.vo*.4+(r()-.5)*7,vy:20+r()*20,o:.9,s:.7+r()*.8,g:300})}}
      for(let n=falls.length;n--;){const a=falls[n],floor=LINE*H-VIEW*H*(near((a.x-W/2)/(VIEW*H)*[92,122,158][a.row],[92,122,158][a.row])-EYE)/[92,122,158][a.row];a.n+=dt;if(!a.down){a.vy+=760*dt;a.x+=a.vx*dt;a.y+=a.vy*dt;a.a+=a.va*dt;if(r()<dt*50)dust.push({x:a.x,y:a.y+a.u*.02,vx:(r()-.5)*8,vy:a.vy*.45,o:.7,s:.6+r()*.7,g:200});if(a.y+a.u*.25>floor){a.y=floor-a.u*.24;a.down=true;a.va=0;a.a=a.a>0?1.35:-1.35;a.y=floor-a.u*.10;for(let k=0;k<22;k++)dust.push({x:a.x+(r()-.5)*a.u*.2,y:floor,vx:(r()-.5)*70,vy:-18-r()*44,o:.85,s:.7+r()*1.2,g:150})}}else if((a.o-=dt*.45)<=0)falls.splice(n,1)}
      for(let n=dust.length;n--;){const a=dust[n];a.vy+=a.g*dt;a.x+=a.vx*dt;a.y+=a.vy*dt;a.o-=dt*1.1;if(a.o<=0)dust.splice(n,1)}
    },
    paint(g,w,h,t){
      const z=g.getTransform().a;if(z!==Z){Z=z}const V=here;if(!V)return;
      // The sky with its clouds, which keep away from the words, then the land and its mist
      const scene=V=>{g.drawImage(V.sky,0,0,w,h);const L=free[0]||w*.02,down=free[0]?0:free[1]-h*.03;V.clouds.forEach((c,n)=>{const cw=Math.min(620,w*[.36,.27,.21][n]),ch=cw*.36,run=w-L+cw*.5,x=L+((n*.37+.08)*run+t*(2.4-n*.6))%run-cw*.12,a=smooth((x-L+cw*.10)/(cw*.4))*smooth((w-x)/(cw*.5));g.globalAlpha*=a*V.d*(V.night?.55:.92);g.drawImage(c,x,down+h*[.055,.235,.13][n],cw,ch);g.globalAlpha=o});
        if(V.c<1){if(V.land){g.globalAlpha=o*V.a;g.drawImage(V.land,0,0,w,h)}if(V.front){g.globalAlpha=o*V.b;g.drawImage(V.front,0,0,w,h)}}if(V.fine){g.globalAlpha=o*V.c;g.drawImage(V.fine,0,0,w,h)}g.globalAlpha=o;
        if(V.mist)for(const [y,k,v,a] of [[.585,1.5,5,.50],[.635,1.9,-3.2,.42]]){const mw=900*k,x=((t*v)%mw+mw)%mw-mw,q=h*.15/64;g.save();g.globalAlpha=o*a*V.b*(V.night?.5:1);g.translate(x,h*y);g.scale(k*2,q);g.fillStyle=V.mist;g.fillRect(-x/k/2,0,w/k/2,64);g.restore()}g.globalAlpha=o};
      let o=1;if(mixd<1&&old){scene(old);o=g.globalAlpha=smooth(mixd)}scene(V);g.globalAlpha=1;
      const l=[...all.values()].sort((a,b)=>(b.sail?9:b.row)-(a.sail?9:a.row));
      for(const b of l)if(!b.sail){const up=clamp((ground(b,b.x)-b.y)/(H*.4)),u=b.R;soft(g,b.x+u*(.25+up*2.2),ground(b,b.x)-u*.02,u*mix(.62,1.15,up),u*mix(.12,.20,up),V.night?'#02060f':'#173a1c',mix(.52,.10,up)*(b.fade??1)*V.a)}
      const sack=a=>{const c=bag(Math.round(a.u),V.night);if(a.down)soft(g,a.x+a.u*.02,a.y+a.u*.10,a.u*.24,a.u*.05,V.night?'#02060f':'#173a1c',.6*clamp(a.o*1.4));g.save();g.globalAlpha=clamp(a.o*1.4);g.translate(a.x,a.y);g.rotate(a.a);g.drawImage(c,-a.u*BW/2,0,a.u*BW,a.u*BH);g.restore()};for(const b of l)b.paint(g,t,V.night,z,S.still);for(const a of falls)sack(a);
      for(const a of dust){g.fillStyle=V.night?`rgba(190,175,150,${a.o*.7})`:`rgba(222,190,132,${a.o})`;g.fillRect(a.x-a.s/2,a.y-a.s/2,a.s*1.3,a.s*1.3)}
      g.globalAlpha=V.a;grass.paint(g,w,h,V.night);g.globalAlpha=1;
    }};
  return it;
}
/** One balloon alone, for the card of its goal: it stands low when nothing is done and hangs high when all is done. S: {cloth, part, left, all, night} */
export function alone(S){
  const b=balloon(S.cloth);let W=0,H=0,first=true;const falls=[];b.fade=1;b.halo=false;b.roam=.3;b.onfall=q=>falls.push({x:b.x+q.x*b.R,y:b.y-(FOOT-RIM-q.l)*b.R,vy:-10,vx:b.vo*.5,a:q.a,va:3*(b.r()-.5),o:1});
  return{b,set(a){const to=heightOf(a.part,a.all),n=bagsOf(a.left,a.all),less=S.left!=null&&a.left<S.left;if(!first&&to>b.to+1e-6){b.was=b.to;b.wait=.35;b.fire=Math.max(b.fire,1.3);if(less&&n===b.bags.length)b.vl+=.05}Object.assign(S,a);b.kind=a.cloth;b.to=to;b.hang(n);if(first){b.lift=to;for(const q of b.bags)q.in=1;first=false}},
    point(x,y,on){if(on&&this.last!=null)b.push(clamp((x-this.last)*W*1.4,-40,40),0,Math.exp(-Math.pow((x*W-b.x)/(b.R*1.6),2)));this.last=on?x:null},
    step(dt,t,w,h){W=w;H=h;b.R=Math.min(h*.198,w*.44);b.home=w/2;if(!b.x)b.x=b.home;b.step(dt,t);b.y=mix(h-b.R*.20,TALL*b.R+Math.min(44,h*.10),b.lift);for(let n=falls.length;n--;){const a=falls[n];a.vy+=620*dt;a.x+=a.vx*dt;a.y+=a.vy*dt;a.a+=a.va*dt;a.o-=dt*1.1;if(a.o<=0||a.y>h+40)falls.splice(n,1)}},
    paint(g,w,h,t){const up=clamp((h-b.y)/(h*.4)),u=b.R;soft(g,b.x+u*.1,h-u*.13,u*mix(.60,.85,up),u*.13,'#1c2b33',mix(.42,.14,up));b.paint(g,t,!!S.night,g.getTransform().a,S.still);const c=bag(Math.round(u),!!S.night);for(const a of falls){g.save();g.globalAlpha=clamp(a.o*1.6);g.translate(a.x,a.y);g.rotate(a.a);g.drawImage(c,-u*BW/2,0,u*BW,u*BH);g.restore()}}};
}
