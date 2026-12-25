// The window sill of the home page, seen from inside: the country in soft focus behind the panes, a lamp for the evening, a copper can,
// and up to eight plants. Pots, leaves, wood and copper are lit point by point once and kept; every frame only moves them.
import {PI,TAU,mix,clamp,smooth,seeded,hex,rgb,blend,soft,table} from './draw.js';
export const sheet=(w,h)=>{const c=document.createElement('canvas');c.width=Math.max(1,Math.round(w));c.height=Math.max(1,Math.round(h));return c};
const GRAIN=(()=>{const r=seeded(29),a=new Float32Array(65536);for(let n=0;n<65536;n++)a[n]=r();return a})();
export const noise=(x,y)=>{const i=Math.floor(x),j=Math.floor(y);let u=x-i,v=y-j;u*=u*(3-2*u);v*=v*(3-2*v);const a=i&255,b=i+1&255,c=(j&255)<<8,d=(j+1&255)<<8,p=GRAIN[a|c],q=GRAIN[b|c],s=GRAIN[a|d],t=GRAIN[b|d];return p+(q-p)*u+(s-p)*v+(p-q-s+t)*u*v};
export const cloudy=(x,y,n=4)=>{let v=0,a=.5,s=0;for(;n--;){v+=a*noise(x,y);s+=a;x=x*2.03+17.1;y=y*2.03+9.3;a*=.5}return v/s};
/** A picture that will not change again. It is drawn twice as fast as a canvas. */
export const still=c=>{if(typeof OffscreenCanvas==='undefined')return c;const o=new OffscreenCanvas(c.width,c.height);o.getContext('2d').drawImage(c,0,0);return o.transferToImageBitmap()};
/** A number that always belongs to the same words. */
export const hashOf=s=>{let h=2166136261;for(const c of String(s))h=Math.imul(h^c.charCodeAt(0),16777619);return h>>>0};
/** Paints a picture point by point: fn(x, y) -> [r, g, b, alpha 0..1] or nothing. */
export function pixels(w,h,z,fn){const c=sheet(w*z,h*z),g=c.getContext('2d'),W=c.width,H=c.height,img=g.createImageData(W,H),p=img.data;for(let j=0,n=0;j<H;j++)for(let i=0;i<W;i++,n+=4){const q=fn((i+.5)/z,(j+.5)/z);if(!q)continue;p[n]=q[0];p[n+1]=q[1];p[n+2]=q[2];p[n+3]=(q[3]??1)*255}g.putImageData(img,0,0);return c}
/** A body as it comes from the wheel, seen a little from above. half(v): its half width at the height v (0 foot, 1 top). skin(a, v) -> {c:[r,g,b], gloss, u, v}: its colour at the angle a, how it shines, and how its surface leans there. */
export function turned({w,h,tall,half,tilt=.2,z=2,skin,lift=0,sun=1}){
  const cx=w/2,base=h-tilt*half(0)-3,L=[-.52,.50,.69],H=(l=>l.map(a=>a/Math.hypot(...l)))([L[0],L[1],L[2]+1]);
  const art=pixels(w,h,z,(x,y)=>{
    let v=clamp((base-y)/tall),r=half(v),s=0,c=0;for(let n=0;n<4;n++){s=clamp((x-cx)/r,-1,1);c=Math.sqrt(1-s*s);v=(base+tilt*r*c-y)/tall;r=half(clamp(v))}
    const e=clamp((r-Math.abs(x-cx))*z+.5),o=e*clamp(v*tall*z+.6)*clamp((1-v)*tall*z+.6);if(o<=0)return null;v=clamp(v);const a=Math.asin(s),m=skin(a,v),d=(half(Math.min(1,v+.015))-half(Math.max(0,v-.015)))/(.03*tall);
    let nx=s+(m.u||0)*c,ny=-d+(m.v||0)+lift,nz=c-(m.u||0)*s;const l=Math.hypot(nx,ny,nz)||1;nx/=l;ny/=l;nz/=l;const dot=Math.max(0,nx*L[0]+ny*L[1]+nz*L[2]),back=Math.pow(1-Math.max(0,nz),3)*.34,k=(.44+.10*ny+.74*dot*sun+back)*(m.shade??1),gl=m.gloss?m.gloss*Math.pow(Math.max(0,nx*H[0]+ny*H[1]+nz*H[2]),m.sharp||26)*255:0;
    return[m.c[0]*k+gl,m.c[1]*k+gl,m.c[2]*k+gl*.96,o]});
  return{c:art,w,h,cx,base,tall};
}

// ---- the light of an hour: sky from above to the horizon, what the sun gives, what the sky gives. The hours are those of the meadow (sunrise 6.1, noon 12.5, sunset 18.4).
const HOURS=[[0,'#060c20','#0f1939','#1c2a55',[.15,.19,.33],[.05,.07,.14]],[4.7,'#070d22','#121d40','#24315e',[.15,.19,.33],[.05,.07,.14]],[5.6,'#26366a','#666a9e','#d39a96',[.32,.26,.30],[.18,.19,.30]],[6.4,'#5d90c8','#b6c3dc','#ffd3a4',[1.10,.74,.50],[.32,.36,.47]],[8,'#4f9adb','#a2cfee','#f4ead8',[1.16,1.0,.80],[.42,.50,.60]],
  [12.5,'#3e90dc','#8ac4f0','#dceef4',[1.16,1.09,.96],[.46,.54,.62]],[16,'#4895d8','#9fccec','#f2e8d5',[1.16,1.0,.80],[.42,.50,.60]],[17.4,'#5c89c2','#dfbda0','#ffcd86',[1.22,.80,.45],[.36,.37,.43]],[18.4,'#4c5f9a','#cb8d90','#ffa266',[.88,.46,.27],[.27,.27,.37]],[19.1,'#1e2b5d','#534f87','#ad6f7c',[.22,.17,.25],[.12,.14,.24]],[19.9,'#0a1230','#18244d','#2b3867',[.15,.19,.33],[.06,.08,.16]],[24,'#060c20','#0f1939','#1c2a55',[.15,.19,.33],[.05,.07,.14]]].map(a=>[a[0],...a.slice(1,4).map(hex),a[4],a[5]]);
/** {top, mid, low, sun, sky, up: how high the sun stands 0..1, side: from -1 (left, morning) to 1} for an hour and the clouds of that hour. */
export function lightAt(h,cloud=.3){
  let n=1;while(n<HOURS.length-1&&h>HOURS[n][0])n++;const a=HOURS[n-1],b=HOURS[n],k=clamp((h-a[0])/(b[0]-a[0]||1)),m=j=>a[j].map((v,i)=>mix(v,b[j][i],k)),o=clamp((cloud-.35)/.65)*.86,grey=(c,q)=>{const l=(c[0]*.3+c[1]*.55+c[2]*.15)*q;return c.map((v,i)=>mix(v,l*[.95,1,1.06][i],o))},day=(h-6.1)/12.3,on=day>0&&day<1;
  return{veil:o/.86,disc:m(4),top:grey(m(1),1.12),mid:grey(m(2),.98),low:grey(m(3),.94),sun:m(4).map(v=>v*(1-.72*o)),sky:m(5).map(v=>v*(1+.1*o)),up:on?Math.sin(PI*day):0,side:on?-Math.cos(PI*day):-.4,day:on,night:h<5.2||h>19.3};
}
/** The dark seas of the moon: [across, down, size, how dark]. */
const SEAS=[[-.30,-.40,.27,1],[-.52,-.02,.30,.85],[.16,-.36,.19,.95],[.34,-.10,.20,1],[.60,-.26,.12,.9],[.52,.14,.13,.7],[-.26,.32,.17,.75],[-.06,-.06,.12,.6]];
/** The country behind the window: hills with woods and meadows, painted small and then out of focus, as an eye sees it that looks at the plants. */
function country(w,h,A,moon,white=0){
  const s=.25,W=Math.round(w*s),H=Math.round(h*s),f=W*.62,line=H*.60,L=(l=>l.map(a=>a/Math.hypot(...l)))([A.day?A.side*.8:-.5,.28+.72*A.up,-.42]),R=new Float32Array(W*H),G=new Float32Array(W*H),B=new Float32Array(W*H);
  const sx=W*(.5+.40*(A.day?A.side:-.35)),sy=H*(.60-.50*(A.day?A.up:.70)),glow=A.day?Math.pow(1-A.veil,1.7):0;
  for(let j=0,n=0;j<H;j++){const v=clamp(j/line),q=v<.55?v/.55:(v-.55)/.45,p=v<.55?A.top:A.mid,e=v<.55?A.mid:A.low;for(let i=0;i<W;i++,n++){const d=Math.hypot(i-sx,(j-sy)*1.05)/W,l=glow*clamp(.62*Math.exp(-d*d*620)+.40*Math.exp(-d*8)),c=[255,244*Math.min(1,.35+.62*A.disc[1]),214*Math.min(1,.20+.80*A.disc[2])];R[n]=mix(mix(p[0],e[0],q),c[0],l);G[n]=mix(mix(p[1],e[1],q),c[1],l);B[n]=mix(mix(p[2],e[2],q),c[2],l)}}
  const tall=(x,z)=>{let y=46*cloudy(x/260+3,z/300+1,3)-20;const far=smooth((z-420)/900);y+=far*(150*cloudy(x/620+8,z/700+4,3)-46);if(z>2400)y+=smooth((z-2400)/2600)*330*cloudy(x/1900+2.6,z/2600+7,3);return y},zs=[];for(let z=70;z<9000;z*=1.034)zs.push(z);
  for(let i=0;i<W;i++){
    const X=(i+.5-W/2)/f;let low=H;
    for(const z of zs){
      const x=X*z;let y=tall(x,z);const wood=smooth((noise(x/130+5,z/170+2)+.35*noise(x/40,z/44)-.80)/.10);if(wood>0)y+=wood*(9+13*noise(x/9,z/11));const p=line-f*(y-64)/z;if(p>=low)continue;
      const e=z*.02+2,dx=(tall(x+e,z)-tall(x-e,z))/(2*e)+wood*1.4*(noise(x/7+9,z/9)-.5),dz=(tall(x,z+e)-tall(x,z-e))/(2*e),l=Math.hypot(dx,1,dz),dot=clamp((-dx*L[0]+L[1]-dz*L[2])/l),t=noise(x/70,z/80)*.7+noise(x/14,z/18)*.4,g0=[96+62*t,142+38*t,58+20*t],g1=[40+34*t,84+40*t,40+12*t],D=1-Math.exp(-Math.pow(z/3300,1.05));
      const c=[0,1,2].map(n=>{const v=mix(mix(g0[n],g1[n],wood),[226,234,246][n]*(1-.42*wood),white*.92)*(A.sky[n]*.80+A.sun[n]*Math.pow(dot,.9)*.92);return mix(v,mix(A.low[n],A.mid[n],.42)*.96,D)});
      for(let j=Math.max(0,Math.floor(p));j<low;j++){const n=j*W+i,o=j<p?1-(p-j):1;R[n]=mix(R[n],c[0],o);G[n]=mix(G[n],c[1],o);B[n]=mix(B[n],c[2],o)}low=Math.max(0,Math.floor(p));if(!low)break;
    }
  }
  const tmp=new Float32Array(W*H),box=(a,r)=>{for(let j=0;j<H;j++){let q=0;const o=j*W;for(let i=-r;i<=r;i++)q+=a[o+clamp(i,0,W-1)];for(let i=0;i<W;i++){tmp[o+i]=q/(2*r+1);q+=a[o+Math.min(W-1,i+r+1)]-a[o+Math.max(0,i-r)]}}for(let i=0;i<W;i++){let q=0;for(let j=-r;j<=r;j++)q+=tmp[clamp(j,0,H-1)*W+i];for(let j=0;j<H;j++){a[j*W+i]=q/(2*r+1);q+=tmp[Math.min(H-1,j+r+1)*W+i]-tmp[Math.max(0,j-r)*W+i]}}};for(const a of [R,G,B])for(const r of [2,1,1])box(a,r);
  const small=pixels(W,H,1,(x,y)=>{const n=(y|0)*W+(x|0),e=(noise(x*7,y*7)-.5)*2.4;return[R[n]+e,G[n]+e,B[n]+e]}),mid=sheet(w*.5,h*.5),c=sheet(w,h);let g=mid.getContext('2d');g.imageSmoothingQuality='high';g.drawImage(small,0,0,mid.width,mid.height);g=c.getContext('2d');g.imageSmoothingQuality='high';g.drawImage(mid,0,0,c.width,c.height);
  const r=seeded(91),disc=(x,y,q,col,o)=>{const p=g.createRadialGradient(x,y,0,x,y,q);p.addColorStop(0,blend(col,col,0,o*.75));p.addColorStop(.82,blend(col,col,0,o));p.addColorStop(1,blend(col,col,0,0));g.fillStyle=p;g.beginPath();g.arc(x,y,q,0,TAU);g.fill()};
  if(A.night){for(let n=0;n<70;n++)disc(r()*w,r()*r()*h*.52,.8+r()*1.1,'#dfe8ff',.25+.5*r());
    if(moon){const x=w*.76,y=h*.135,q=18,k=moon.lit??.6,side=moon.growing===false?-1:1,lz=2*k-1,lx=side*Math.sqrt(Math.max(0,1-lz*lz)),m=pixels(2*q+4,2*q+4,3,(X,Y)=>{
      const u=(X-q-2)/q,v=(Y-q-2)/q,d=u*u+v*v;if(d>1.02)return null;const n=Math.sqrt(Math.max(0,1-d)),lit=smooth((u*lx+n*lz+.06)/.30),wob=.34*(cloudy(u*3+4.2,v*3+2.3,2)-.5),sea=.25*(1-SEAS.reduce((s,[a,b,r,o])=>s*(1-o*smooth((r+.13+wob-Math.hypot(u-a,v-b))/.26)),1)),pit=.05*(noise(u*6+3,v*6+8)-.5),ray=.10*smooth((.16-Math.hypot(u+.18,v-.62))/.14),l=(.90+.16*n)*(1-sea+pit+ray);return[mix(40,250*l,lit),mix(52,243*l,lit),mix(88,222*l,lit),clamp((1-Math.sqrt(d))*q*2+.4)*mix(.55,1,lit)]});
      soft(g,x,y,q*8,q*8,'#a9bcff',.10+.16*k);soft(g,x,y,q*2.6,q*2.6,'#e6ebff',.10+.24*k);g.drawImage(m,x-q-2,y-q-2,2*q+4,2*q+4);c.moon=[m,x-q-2,y-q-2,2*q+4]}
    for(let n=0;n<26;n++){const near=r(),x=w*(.04+.92*r()),y=h*(.60+.06*near+.03*r());disc(x,y,3+6*near,['#ffc26a','#ffdca0','#ff9d52','#ffe9c4'][n%4],.34+.38*r())}}
  else for(let n=0;n<34;n++){const k=r();disc(w*r(),h*(.72+.26*r()),4+11*k,n%3?'#f4ffce':'#ffffff',(.05+.10*r())*clamp(A.sun[1]))}
  return c;
}
/** Clouds as a strip of their own, so that they can pass. */
const clouds=(w,h,A,much)=>{const at=.62-.34*much,W=Math.round(w/5),H=Math.round(h/5),s=pixels(W,H,1,(x,y)=>{const v=y/H,u=x/W,n=cloudy(u*7+3,v*5.2+1,5),o=smooth((n-at-.10*Math.abs(v-.4))/.20)*smooth(u/.12)*smooth((1-u)/.12)*smooth((1-v)/.4);if(o<.004)return null;const l=clamp(.55+1.5*(n-cloudy(u*7+3+.10*A.side,v*5.2+1.18,4))),q=[0,1,2].map(j=>mix(mix(A.mid[j],A.low[j],.5)*.86,255*Math.min(1,A.sun[j]*.62+A.sky[j]*.62),l));return[...q,o*.92]}),c=sheet(w,h),g=c.getContext('2d');g.imageSmoothingQuality='high';g.drawImage(s,0,0,c.width,c.height);return c};

// ---- materials
const speck=(a,v,k=1)=>noise(a*9*k+40,v*13*k+7)-.5,dust=(a,v)=>noise(a*44+3,v*60+5)-.5;
const SKIN={
  clay:(a,v)=>{const s=smooth((cloudy(a*2.2+4,v*3.4+2,4)-.50)/.16)*(.5+.5*smooth((.45-v)/.4)),b=smooth((.14-v)/.12)*.10,k=1+.18*speck(a,v)+.10*dust(a,v)+.022*Math.sin(v*96+3*noise(a*2,v*8));return{c:[mix(204,226,s*.6)*k,mix(108,176,s*.55)*k*(1-b),mix(70,146,s*.55)*k*(1-b)],gloss:.05,sharp:8,v:.05*Math.sin(v*96),shade:v>.70&&v<.79?.66+.34*Math.abs((v-.79)/.09):1}},
  glaze:([r,g,b],fleck=0)=>(a,v)=>{const run=smooth((v-.90-.05*noise(a*4,2))/.06),deep=.90+.16*noise(a*3+9,v*4)-.10*smooth((.2-v)/.2),f=fleck&&GRAIN[(Math.round(a*52)&255)|((Math.round(v*46)&255)<<8)]>1-fleck?.52:1;return{c:[mix(r*deep,r*.7+70,run*.5)*f,mix(g*deep,g*.7+56,run*.5)*f,mix(b*deep,b*.7+40,run*.5)*f],gloss:.62,sharp:44,v:.03*Math.sin(v*40)*.5}},
  basket:(a,v)=>{const N=13,M=15,p=(a/PI+.5)*N,q=v*M,col=Math.floor(p),row=Math.floor(q),u=p-col-.5,w=q-row-.5,over=(col+row)%2===0,h=over?Math.cos(u*PI)*.9:.25,edge=Math.pow(Math.cos(w*PI),.5),t=.86+.26*GRAIN[(col*7+row*13)&65535]+.14*noise(a*30,q*4),k=t*(over?.70+.34*edge:.44+.24*edge);return{c:[214*k,170*k,112*k],gloss:.05,sharp:10,u:over?u*.9:0,v:-w*.9*h}},
};
/** Every pot: how tall for its width, its outline, what it is made of. */
const POTS={
  clay:{tall:1.62,half:v=>v>.785?1.05-.03*smooth((v-.94)/.06):mix(.64,.90,Math.pow(v/.785,.9)),skin:SKIN.clay},
  bowl:{tall:1.06,half:v=>v>.80?1.04:mix(.60,.94,Math.pow(v/.8,.6)),skin:SKIN.clay},
  white:{tall:1.52,half:v=>.70+.30*Math.pow(Math.sin(PI*(.10+.52*v)),.8),skin:SKIN.glaze([238,232,220],.05)},
  teal:{tall:1.60,half:table([[0,.70],[.12,.80],[.5,1.0],[.82,.90],[1,.97]]),skin:SKIN.glaze([44,132,138])},
  blue:{tall:1.48,half:table([[0,.66],[.2,.90],[.55,1.02],[.86,.88],[1,.96]]),skin:SKIN.glaze([52,92,164])},
  mustard:{tall:1.56,half:v=>mix(.74,1,Math.pow(v,.7)),skin:SKIN.glaze([222,164,62])},
  sage:{tall:1.40,half:v=>.76+.24*Math.pow(v,.5),skin:SKIN.glaze([156,186,158],.03)},
  basket:{tall:1.46,half:v=>.86+.16*Math.sin(PI*(.12+.76*v)),skin:SKIN.basket,ears:true}};
const potArt=(name,R,z)=>{
  const P=POTS[name],tall=P.tall*R,half=v=>P.half(clamp(v))*R,w=R*2.5,h=tall+R*.52+8,it=turned({w,h,tall,half,z,skin:P.skin}),g=it.c.getContext('2d'),y=it.base-tall,r=half(1);g.scale(z,z);
  g.fillStyle='#1d130c';g.beginPath();g.ellipse(it.cx,y,r*.90,r*.2*.86,0,0,TAU);g.fill();g.save();g.clip();const q=g.createLinearGradient(it.cx-r,0,it.cx+r,0);q.addColorStop(0,'#4a3120');q.addColorStop(.6,'#2c1c12');q.addColorStop(1,'#1c120b');g.fillStyle=q;g.beginPath();g.ellipse(it.cx,y+r*.05,r*.88,r*.15,0,0,TAU);g.fill();const d=seeded(R*7|0);for(let n=0;n<70;n++){const a=d()*TAU,k=Math.sqrt(d());g.fillStyle=['#6b4a30','#120b06','#8a6a4a','#3b2616'][n%4];g.beginPath();g.ellipse(it.cx+Math.cos(a)*k*r*.82,y+r*.05+Math.sin(a)*k*r*.13,.6+d()*1.5,.4+d()*.8,0,0,TAU);g.fill()}g.restore();
  const e=g.createLinearGradient(it.cx-r,0,it.cx+r,0);e.addColorStop(0,'#ffffff90');e.addColorStop(.45,'#ffffff50');e.addColorStop(1,'#ffffff18');g.strokeStyle=e;g.lineWidth=1.3;g.beginPath();g.ellipse(it.cx,y,r*.965,r*.2*.955,0,PI*.04,PI*.96);g.stroke();
  if(P.ears)for(const s of [-1,1]){g.lineCap='round';for(const [c,W] of [['#7a5530',5],['#c79a62',3.2],['#ecd0a0',1]]){g.strokeStyle=c;g.lineWidth=W*R/36;g.beginPath();g.ellipse(it.cx+s*r*.98,y+R*.10,R*.13,R*.20,0,0,TAU);g.stroke()}}
  return{...it,c:still(it.c),top:y+r*.05,R:r};
};

// ---- leaves, each lit once in some shades and in every state from fresh to dry. They point upwards, their stalk is in the middle of the lower edge.
const STATES=5;
function leafArt({L,W,wide,bend=0,veins=7,slope=.32,dark,light,rib,gloss=.3,fold=.35,puff=.5,cut=0,tooth=0,tone=0,skin=null,seed=0,heart=0,holes=false},dry,z){
  const m=4,w=2*W+Math.abs(bend)*L+2*m,h=L+2*m,x0=w/2-bend*L*.5,D=[176,150,74],E=[134,92,48],deep=[.66,.86,1.06][tone];
  const c=pixels(w,h,z,(x,y)=>{
    const v=(h-m-y)/L;if(v<-.01||v>1.01)return null;const u0=clamp(v),half=W*wide(u0)*(1-.22*dry)+.01,dx=x-x0-bend*L*u0*u0,u=dx/half,q=Math.abs(u);if(q>1.12)return null;let o=clamp((half*(1+(tooth?tooth*(Math.abs((u0*veins*2)%1-.5)-.25):0))-Math.abs(dx))*z+.5)*clamp((1-v)*L*z)*clamp(v*L*z+.8);if(o<=0)return null;
    if(heart&&v<heart*(1-q*2.3))return null;const s=(u0-Math.pow(q,1.25)*slope*half/W)*veins+.5,f=s-Math.floor(s),row=Math.floor(s),sg=Math.sign(dx)||1;if(cut&&q>.36&&row>0&&row<veins-1){const gap=(q-.36)*cut*(.75+.5*GRAIN[(row*17+(sg>0?5:0)+seed)&65535]),e=Math.min(f,1-f)-gap*.5;o*=clamp(e*L/veins*z*.8+.3);if(o<=0)return null}
    if(holes&&row>1&&row<5){const a=(q-.25)/.085,b=(Math.min(f,1-f))/.17,e=a*a+b*b;if(GRAIN[(row*29+(sg>0?3:0)+seed)&65535]>.35)o*=clamp((e-1)*3*z);if(o<=0)return null}
    const wave=noise(x*.11+seed,y*.09)-.5,nx=-sg*fold*(1-.4*q)+wave*.5-dry*sg*.5*q,ny=-Math.sin(TAU*f)*puff*.22*(1-q*.4)+.1,nz=1,l=Math.hypot(nx,ny,nz),lit=clamp((nx*-.55+ny*.55+nz*.62)/l),sp=gloss*(1-.75*dry)*Math.pow(clamp((nx*-.42+ny*.36+nz*.86)/l),24),k=(.52+.62*lit)*deep*(1+.10*(noise(x*.5+seed,y*.5)-.5));
    let col=[0,1,2].map(n=>mix(dark[n],light[n],clamp(.15+.62*lit+.22*u0+.16*wave)));if(skin)col=skin(col,u,u0,x,y);
    const vein=Math.max((q<.9?smooth((.10-Math.min(f,1-f)-.0)/.07):0)*.34*(1-q*.6)*(veins>0?1:0),clamp(1.15-Math.abs(dx)/(1.1+W*.018*(1-u0)))*.82*(1-u0*.5));if(rib)col=col.map((v,n)=>mix(v,rib[n],vein));
    if(dry>0){const b=smooth((Math.max(q,u0*.96)+(noise(x*.16+seed,y*.16)-.5)*.5-(1.30-dry*.40))/.18);col=col.map((v,n)=>mix(mix(v,D[n],dry*.46),E[n],b*dry*.62))}
    const rim=smooth((q-.90)/.10)*.10;return[col[0]*(k+rim)+sp*215,col[1]*(k+rim)+sp*225,col[2]*(k+rim)+sp*205,o]});
  return{c:still(c),w,h,ax:x0,ay:h-m-heart*L,L};
}
const oval=(p=.8,b=.55)=>v=>Math.pow(Math.sin(PI*Math.pow(v,p)),b),G1=[22,84,48],G2=[92,168,80],RIB=[206,230,160];
const LEAF={
  broad:n=>({L:[92,83,73][n%3],W:[40,36,31][n%3],wide:v=>v<.30?mix(.50,1,Math.sin(PI*.5*v/.30)):Math.pow(Math.cos(PI*.5*Math.pow((v-.30)/.70,1.35)),.72),bend:[.06,-.08,.03][n%3],heart:.15,holes:n%3<2,veins:7,slope:.62,cut:[.62,.52,.36][n%3],dark:[16,78,48],light:[78,160,80],rib:[186,220,142],gloss:.34,puff:.6,seed:n*31}),
  blade:n=>({L:[196,172,146][n%3],W:[13.5,12.5,11.5][n%3],wide:v=>Math.pow(1-v,.34)*(.62+.38*Math.sin(PI*Math.min(1,v+.28))),bend:[.05,-.06,.03][n%3],veins:0,dark:[24,74,52],light:[70,132,88],gloss:.20,fold:.75,puff:0,seed:n*53,skin:(c,u,v,x,y)=>{const q=Math.abs(u),band=smooth((noise(x*.10+n*9,y*.17+u*u*1.6)-.46)/.10)*.6;if(q>.74){const k=smooth((q-.74)/.08);return c.map((a,j)=>mix(a,[226,214,112][j],k))}return c.map((a,j)=>mix(a,[136,178,132][j],band))}}),
  aloe:n=>({L:[92,80,66][n%3],W:[11.5,11,10][n%3],wide:v=>Math.pow(1-v,.72)*(1+.12*Math.sin(PI*v)),bend:[.16,-.16,.05][n%3],veins:9,slope:0,tooth:.30,dark:[62,120,96],light:[146,196,150],gloss:.30,fold:-.75,puff:0,seed:n*71,skin:(c,u,v,x,y)=>{const s=smooth((noise(x*.55+n*7,y*.34)-.70)/.10)*(1-v)*.5,t=smooth((v-.84)/.16);return c.map((a,j)=>mix(mix(a,[222,236,206][j],s),[196,120,92][j],t*.6))}}),
  herb:n=>({L:[25,21,17][n%3],W:[8.4,7.4,6.2][n%3],wide:oval(.74,.72),veins:5,slope:.7,tooth:.10,dark:[30,92,44],light:[116,182,84],rib:[196,226,150],gloss:.16,puff:.5,seed:n*13}),
  round:n=>({L:[44,38,32][n%3],W:[25,22,18][n%3],wide:v=>Math.pow(Math.sin(PI*clamp(.10+.90*v)),.46),veins:4,slope:.9,tooth:.16,dark:[36,102,50],light:[126,190,92],rib:[206,232,160],gloss:.14,puff:1,seed:n*17,skin:(c,u,v)=>{const d=Math.hypot(u*.9,(v-.42)*2),k=smooth(1-Math.abs(d-.62)/.16)*.42;return c.map((a,j)=>mix(a,[88,62,44][j],k))}}),
  star:n=>({L:[20,17,14][n%3],W:[6.4,5.6,4.8][n%3],wide:oval(.72,.8),veins:4,slope:.6,dark:[20,78,48],light:[84,156,84],rib:[176,214,142],gloss:.40,puff:.4,seed:n*19})};
/** A frond: small leaves along a rib, drawn straight. On the plant it is laid along a curve, slice by slice. */
function frondArt({L,W,pairs,size,thin,alt=0,a:[c1,c2],rib,first=.10,lean=1.15},dry,tone,z){
  const w=2*W+6,h=L+8,c=sheet(w*z,h*z),g=c.getContext('2d'),r=seeded(pairs*7+tone),k=[.70,.90,1.08][tone],tint=(q,s=1)=>rgb(hex(q).map((v,n)=>mix(v,[172,158,84][n],dry*.54)*k*s));g.scale(z,z);g.translate(w/2,h-3);g.lineCap='round';
  g.strokeStyle=tint(rib,.9);g.lineWidth=1.7;g.beginPath();g.moveTo(0,0);g.lineTo(0,-L*.985);g.stroke();
  for(let n=0;n<=pairs;n++){const u=first+(1-first)*n/pairs,y=-L*u*.985,m=size(u);for(const s of n===pairs?[0]:[-1,1]){const l=m*(.9+.2*r()),b=l*thin*(1-.25*dry);g.save();g.translate(0,y+(s>0?alt:0));g.rotate(s*(lean+.10*(r()-.5)+dry*.38)-(s*.45*u));const q=g.createLinearGradient(-b,0,b,0);q.addColorStop(0,tint(c1,s<0?.82:1));q.addColorStop(.48,tint(c1));q.addColorStop(.54,tint(c2));q.addColorStop(1,tint(c2,s<0?1:.90));g.fillStyle=q;g.beginPath();g.moveTo(0,0);g.bezierCurveTo(-b*1.2,-l*.25,-b,-l*.75,0,-l);g.bezierCurveTo(b,-l*.75,b*1.2,-l*.25,0,0);g.fill();g.strokeStyle=tint(rib,1.1);g.globalAlpha=.55;g.lineWidth=.6;g.beginPath();g.moveTo(0,-1);g.lineTo(0,-l*.86);g.stroke();if(thin>.3){g.globalAlpha=.16*(1-dry);g.strokeStyle='#f4ffe0';g.lineWidth=b*.40;g.beginPath();g.moveTo(-b*.42,-l*.28);g.quadraticCurveTo(-b*.56,-l*.5,-b*.30,-l*.72);g.stroke()}g.restore()}}
  return{c:still(c),w,h,ax:w/2,ay:h-3,L};
}
const FROND={fern:(d,t,z)=>frondArt({L:150,W:19,pairs:30,size:u=>17*Math.pow(Math.sin(PI*Math.pow(clamp(u*.93+.05),.62)),.7)+2,thin:.17,alt:2,a:['#5aa845','#8ccc62'],rib:'#6f8f3e',lean:1.32,first:.08},d,t,z),curry:(d,t,z)=>frondArt({L:96,W:26,pairs:7,size:u=>24-9*Math.abs(u-.5),thin:.27,alt:6,a:['#2f8048','#63b062'],rib:'#a3bf66',lean:1.12,first:.18},d,t,z)};
/** Some leaves around one place of a stalk, put together once: [[which, turn, size]...]. When they are dry they fold down. */
function twigArt(kind,parts,dry,tone,z){const l=parts.map(([n,a,k])=>[leafArt({...LEAF[kind](n),tone},dry,z),a+Math.sign(a)*dry*.85,k]),R=Math.max(...l.map(([a,,k])=>a.L*k))+5,c=sheet(2*R*z,2*R*z),g=c.getContext('2d');for(const [a,t,k] of l){g.setTransform(z,0,0,z,R*z,R*z);g.rotate(t);g.scale(k,k);g.drawImage(a.c,-a.ax,-a.ay,a.w,a.h)}return{c:still(c),w:2*R,h:2*R,ax:R,ay:R,L:R}}
const TWIG={herb:n=>[['herb',[[0,-1.0,1],[0,1.05,.96]]],['herb',[[1,-.62,.8],[1,.7,.86],[2,-1.25,.8]]],['herb',[[2,-.75,1],[2,.75,1],[2,.05,.9]]]][n],star:n=>[['star',[[0,1.15,1],[1,.40,.95],[1,-.98,.92]]],['star',[[0,-1.15,1],[1,-.42,.95],[1,1.0,.92]]],['star',[[1,-.9,1],[1,.85,1],[2,0,1]]]][n]};
/** Flowers: a jasmine star, a basil spike, a ball of geranium. */
const FLOWER={
  star(z){const c=sheet(26*z,26*z),g=c.getContext('2d');g.scale(z,z);g.translate(13,13);for(let n=0;n<5;n++){g.save();g.rotate(n*TAU/5);const q=g.createLinearGradient(0,0,0,-11);q.addColorStop(0,'#e9ecc8');q.addColorStop(.4,'#ffffff');q.addColorStop(1,'#f3f0fa');g.fillStyle=q;g.shadowColor='#23402a66';g.shadowBlur=2*z;g.beginPath();g.moveTo(0,0);g.bezierCurveTo(-5,-4,-3.6,-9,0,-11.4);g.bezierCurveTo(3.6,-9,5,-4,0,0);g.fill();g.restore()}g.fillStyle='#e6c95a';g.beginPath();g.arc(0,0,1.5,0,TAU);g.fill();return{c:still(c),w:26,h:26,ax:13,ay:13,L:13}},
  spike(z){const c=sheet(14*z,40*z),g=c.getContext('2d'),r=seeded(8);g.scale(z,z);g.strokeStyle='#7c6a5c';g.lineWidth=1.3;g.beginPath();g.moveTo(7,40);g.lineTo(7,3);g.stroke();for(let n=0;n<11;n++){const y=36-n*3.1,b=4.6*(1-n/15);for(const s of [-1,1]){g.fillStyle=n%2?'#7d5a86':'#94709b';g.beginPath();g.ellipse(7+s*b*.55,y,b*.55,1.7,s*-.5,0,TAU);g.fill();if(r()>.45){g.fillStyle='#e9dcf2';g.beginPath();g.arc(7+s*b*.95,y-.7,.9,0,TAU);g.fill()}}}return{c:still(c),w:14,h:40,ax:7,ay:39,L:38}},
  ball(z){const c=sheet(62*z,56*z),g=c.getContext('2d'),r=seeded(23),all=[];g.scale(z,z);for(let n=0;n<34;n++){const a=r()*TAU,k=Math.sqrt(r());all.push([31+Math.cos(a)*k*22,26+Math.sin(a)*k*18,k,r()])}all.sort((a,b)=>b[2]-a[2]);for(const [x,y,,q] of all){const l=1.06-.34*((y-10)/36)-.22*(x-31)/44;g.save();g.translate(x,y);g.rotate(q*TAU);for(let n=0;n<5;n++){g.rotate(TAU/5);g.fillStyle=rgb([232*l,84*l+18*q,76*l+22*q]);g.beginPath();g.ellipse(0,-4,2.7,4.1,0,0,TAU);g.fill()}g.fillStyle=rgb([255,206,176],.9);g.beginPath();g.arc(0,0,1.2,0,TAU);g.fill();g.restore()}return{c:still(c),w:62,h:56,ax:31,ay:50,L:50}}};

// ---- the plants: which one a name means, what grows from the pot, how it hangs when it is dry
export const KINDS=['broad','fern','blade','herb','tree','aloe','vine','bloom'];
const MEANS=[['fern',/fern|palm|asparagus/i],['aloe',/aloe|agave|cact|succulent|jade|echeveria|haworthia/i],['blade',/snake|sansevieria|mother.in.law|spider|grass|iris|aspidistra|dracaena|bamboo/i],['herb',/tulsi|basil|mint|herb|thyme|oregano|sage|coriander|parsley|rosemary|chilli|tomato|lavender/i],['tree',/curry|ficus|lemon|lime|olive|tree|bonsai|neem|hibiscus|bay/i],['vine',/jasmine|ivy|pothos|money plant|hoya|vine|string|philodendron|clematis|passion/i],['bloom',/geranium|orchid|lily|rose|violet|begonia|flower|marigold|anthurium|petunia|tulip|daisy|cyclamen/i],['broad',/monstera|fig|calathea|rubber|croton|banana|elephant|caladium|dieffenbachia|syngonium/i]];
const LIKES={broad:['clay','mustard','teal'],fern:['white','sage','basket'],blade:['teal','white','clay'],herb:['clay','blue','white'],tree:['basket','clay','sage'],aloe:['bowl','bowl','bowl'],vine:['blue','teal','mustard'],bloom:['mustard','sage','white']},ALOUD=[0,1,2];
/** Every plant keeps its kind and its pot: from its name when that says it, otherwise the kind that is rarest so far. In the order in which they came. */
export function growing(list){
  const kinds={},pots={},out=new Map;for(const a of [...list].sort((a,b)=>a.id<b.id?-1:1)){const kind=MEANS.find(([,re])=>re.test(a.name))?.[0]||KINDS.reduce((x,y)=>(kinds[y]||0)<(kinds[x]||0)?y:x);kinds[kind]=(kinds[kind]||0)+1;const pot=ALOUD.map(n=>LIKES[kind][(n+hashOf(a.id))%3]).reduce((x,y)=>(pots[y]||0)<(pots[x]||0)?y:x);pots[pot]=(pots[pot]||0)+1;out.set(a.id,{kind,pot})}return out;
}
const SPREAD=(n,r,f)=>Array.from({length:n},(_,k)=>{const u=n>1?k/(n-1)*2-1:0;return{u,q:0,v:0,p:r()*TAU,z:r(),tx:0,ty:0,...f(u,k)}}).sort((a,b)=>a.z-b.z);
const GROW={
  broad:r=>SPREAD(10,r,(u,k)=>({a:u*.80+(r()-.5)*.16,l:(148-48*Math.abs(u)+28*r())*(k%2?.80:1),arc:.26,hang:.24+.60*Math.abs(u),n:k,z:(k%2?.6:.1)+.4*r(),s:.80+.26*r(),stiff:26})),
  fern:r=>SPREAD(23,r,(u,k)=>({a:u*1.22+(r()-.5)*.22,l:112-12*Math.abs(u)+36*r(),arc:1.15,hang:1.0,z:r(),stiff:20,s:.86+.2*r(),n:k})),
  blade:r=>SPREAD(10,r,(u,k)=>({a:u*.30+(r()-.5)*.10,l:1,arc:0,hang:.62,z:.2+.8*(1-Math.abs(u))*r(),stiff:60,s:(1.04-.40*Math.abs(u))*(.84+.22*r()),n:k})),
  herb:r=>SPREAD(12,r,(u,k)=>({a:u*.72+(r()-.5)*.14,l:92-26*Math.abs(u)+22*r(),arc:.10,hang:1.45,z:r()*.8,stiff:30,s:.9+.25*r(),n:k,spike:k%2===0})).concat(SPREAD(8,r,(u,k)=>({a:u*1.25,l:30+16*r(),arc:.2,hang:1.2,z:.5+.5*r(),stiff:44,s:.92+.2*r(),n:k,low:true}))),
  tree:r=>SPREAD(16,r,(u,k)=>({a:u*1.5+(r()-.5)*.30,l:80+22*r(),arc:.95,hang:1.05,z:r(),stiff:22,s:.88+.2*r(),n:k,h:.42+.58*(1-Math.abs(u))*(.6+.4*r())})),
  aloe:r=>SPREAD(15,r,(u,k)=>({a:u*1.18+(r()-.5)*.12,l:1,arc:0,hang:.55,z:.15+.85*(1-Math.abs(u)*.5)*r(),stiff:70,s:(.96-.16*Math.abs(u))*(.84+.24*r()),n:k})),
  vine:r=>SPREAD(13,r,(u,k)=>({a:u*1.05+(r()-.5)*.2,l:112+30*r()-26*Math.abs(u),arc:Math.abs(u)>.25?1.75:.5,hang:.75,z:r(),stiff:18,s:.9+.25*r(),n:k,blossom:k%2===0})).concat(SPREAD(9,r,(u,k)=>({a:u*1.35,l:30+18*r(),arc:.5,hang:.8,z:.5+.5*r(),stiff:40,s:1+.2*r(),n:k,low:true}))),
  bloom:r=>[...SPREAD(14,r,(u,k)=>({a:u*1.16+(r()-.5)*.14,l:62-14*Math.abs(u)+28*r(),arc:.30,hang:1.35,z:r()*.62,stiff:26,s:.82+.3*r(),n:k})),...SPREAD(4,r,(u,k)=>({a:u*.44+(r()-.5)*.08,l:128-18*Math.abs(u)+14*r(),arc:.05,hang:1.7,z:.7+.3*r(),stiff:22,s:.82+.22*r(),n:k,ball:true}))]};
const HOLD={broad:.9,fern:.95,blade:.7,herb:.8,tree:.5,aloe:.55,vine:.9,bloom:.85};   // How wide the stalks stand in the pot.

// ---- where everything stands. The page asks the same question for the words below the sill.
/** places(w, h, n, [right, bottom] of the words) -> the window, the sill and the middle of each of n plants. */
export function places(w,h,n,words=[0,0]){
  const wide=w>=860,foot=wide?108:124,edge=h-foot,deep=wide?46:40,x0=wide?Math.round(clamp(words[0]+26,300,w*.42)):16,y0=wide?30:Math.min(h*.42,words[1]+14),x1=w-(wide?34:16),y1=edge-deep,a=wide?x0-8:10,b=wide?x1+16:w-10,room=(b-a)/(Math.max(1,n)+(wide?.40:.30)),each=n>0?Math.min(room,260):0,from=a+(b-a-each*n)/2;   // beside the first and the last there is room for their leaves
  return{wide,x0,y0,x1,y1,edge,deep,foot,each,from,at:k=>from+each*(k+.5),scale:clamp(Math.min(each/138,(y1-y0+deep*.5)/330),.56,1.28)};
}
/** How many plants have room beside each other. */
export const fits=w=>clamp(Math.floor((w>=860?w-clamp(w*.27,330,470)-10:w-20)/105-(w>=860?.40:.30)),2,8);

/** S: {list() -> [{id, name, dry}] on the sill, every() -> all plants, hour, dark: whether the page is dark, sky() -> skyNow of state.js, moon, words() -> [right, bottom], still: whether nothing may move} */
export function sill(S){
  const all=new Map,arts=new Map,r=seeded(77),drops=[],jobs=[],rain=[];let W=0,H=0,Z=2,G=null,room=null,lit=null,litKey='',view=null,viewKey='',air=null,wood=null,raw=null,panes=[],pan=0,panTo=0,on=0,shade=0,ready=false,first=true,last=null,gust=0,drift=r()*400,count=0,made=0,ball=null;
  const can={x:0,y:0,a:0,s:1,job:null,t:0,home:[0,0]},art=(key,make)=>{let a=arts.get(key);if(!a)arts.set(key,a=make());return a},fine=()=>Math.max(1.5,Z);
  /** A picture of leaves in the state they are in. One new one is drawn in a frame; until it is there, the nearest state stands in. */
  const state=(key,d,make)=>{const s=Math.round(smooth((d-.42)/.58)*(STATES-1));let a=arts.get(key+s);if(a)return a;if(made>0&&!first&&!S.still)for(let q=1;q<STATES;q++){a=arts.get(key+(s-q))||arts.get(key+(s+q));if(a)return a}made++;a=make(s/(STATES-1));arts.set(key+s,a);return a};
  const leafOf=(kind,n,tone,d)=>state(`${kind}|${n%3}|${tone}|`,d,q=>leafArt({...LEAF[kind](n%3),tone},q,fine())),frondOf=(kind,tone,d)=>state(`f${kind}|${tone}|`,d,q=>FROND[kind](q,tone,fine())),twigOf=(kind,n,tone,d)=>state(`t${kind}|${n}|${tone}|`,d,q=>twigArt(...TWIG[kind](n),q,tone,fine()));

  // ---- where things stand
  function lay(){
    const l=(S.list?.()||[]).slice(0,8),grown=growing(S.every?.()||l),ids=new Set(l.map(a=>a.id));G=places(W,H,l.length,S.words?.()||[0,0]);for(const [id] of all)if(!ids.has(id))all.delete(id);
    l.forEach((a,k)=>{const how=grown.get(a.id)||{kind:'broad',pot:'clay'};let p=all.get(a.id);if(!p||p.kind!==how.kind){p={id:a.id,kind:how.kind,stems:GROW[how.kind](seeded(hashOf(a.id))),now:a.dry,to:a.dry,wet:0,hot:0,flip:hashOf(a.id)%2?1:-1,c:null};all.set(a.id,p)}
      if(p.pot!==how.pot||p.k!==k||p.g!==G){p.pot=how.pot;p.k=k;p.g=G;p.s=G.scale;p.x=G.at(k)+(l.length>3?(k%2?3:-3):0);p.y=G.edge-(k%2?7:17)*(G.wide?1:.8);p.R=36*p.s;p.c=null}p.want=a.dry;if(!jobs.includes(a.id)&&can.job!==a.id)p.to=a.dry});
    can.s=G.wide?Math.min(.86,(G.x0-30)/420):.6;can.home=G.wide?[24+82*can.s,G.edge-13]:[-150*can.s,G.edge-60];if(!can.job&&!jobs.length&&!can.t){[can.x,can.y]=can.home;can.a=0}
  }
  let laid='';const relay=()=>{const key=W+'|'+H+'|'+(S.words?.()||'')+'|'+(S.list?.()||[]).map(a=>a.id+a.name).join();if(key!==laid||!G){laid=key;if(G&&(G.w!==W||G.h!==H))room=null;const was=G&&[G.x0,G.y0].join();lay();G.w=W;G.h=H;if(was!==[G.x0,G.y0].join()){room=null;viewKey=''}}else for(const a of S.list?.()||[]){const p=all.get(a.id);if(p){p.want=a.dry;if(!jobs.includes(a.id)&&can.job!==a.id)p.to=a.dry}}};
  /** What never changes for one size: the plastered wall, the white window, the oak board. */
  function build(){
    const g=(room=sheet(W*Z,H*Z)).getContext('2d'),{x0,y0,x1,y1,edge,deep}=G;g.scale(Z,Z);g.imageSmoothingQuality='high';let q=g.createLinearGradient(0,0,0,H);q.addColorStop(0,'#f8f5ee');q.addColorStop(.78,'#f2ede3');q.addColorStop(1,'#ece5d9');g.fillStyle=q;g.fillRect(0,0,W,H);
    const s=.25,plaster=pixels(W,H,s,(x,y)=>{const n=cloudy(x/150,y/150,4)-.5;return n>0?[255,255,255,Math.min(.5,n*1.1)]:[120,98,66,Math.min(.2,-n*.16)]});g.drawImage(plaster,0,0,W,H);
    const box=(x,y,w,h,c)=>{g.fillStyle=c;g.fillRect(x,y,w,h)},wing=(x,y,w,h,b)=>{box(x,y,w,h,'#f4f1ea');box(x,y,w,1.5,'#ffffff');box(x,y,1.5,h,'#ffffff');box(x+w-1.5,y,1.5,h,'#cbc4b6');box(x,y+h-1.5,w,1.5,'#cbc4b6');g.globalCompositeOperation='destination-out';g.fillRect(x+b,y+b,w-2*b,h-2*b);g.globalCompositeOperation='source-over';g.lineWidth=1.4;g.strokeStyle='#b0a797';g.strokeRect(x+b-.7,y+b-.7,w-2*b+1.4,h-2*b+1.4);g.lineWidth=1;g.strokeStyle='#ffffffb0';g.strokeRect(x+b-3.5,y+b-3.5,w-2*b+7,h-2*b+7);g.strokeStyle='#d6d0c3';g.strokeRect(x+b-4.5,y+b-4.5,w-2*b+9,h-2*b+9)};
    g.save();g.shadowColor='#5b472c55';g.shadowBlur=16*Z;g.shadowOffsetY=5*Z;box(x0-12,y0-12,x1-x0+24,y1-y0+12,'#efebe2');g.restore();box(x0-12,y0-12,x1-x0+24,2,'#ffffff');box(x0-12,y0-12,2,y1-y0+12,'#ffffff');box(x1+10,y0-12,2,y1-y0+12,'#c9c1b2');box(x0-3,y0-3,x1-x0+6,y1-y0+3,'#d9d3c6');
    const span=x1-x0,n=Math.max(2,Math.round(span/(G.wide?330:240))),up=Math.round((y1-y0)*.27),b=G.wide?11:9;panes=[];for(let k=0;k<n;k++){const x=x0+span*k/n,w=span/n;for(const [y,h] of [[y0,up],[y0+up,y1-y0-up]]){wing(x,y,w,h,b);panes.push([x+b,y+b,w-2*b,h-2*b])}}
    for(let k=1;k<n;k++){const x=x0+span*k/n+(k<=n/2?-9:3),y=y0+up+(y1-y0-up)*.34;g.fillStyle='#a97c36';g.beginPath();g.roundRect(x,y,6,17,3);g.fill();g.fillStyle='#f3d692';g.beginPath();g.roundRect(x+1,y+1,2,14,1);g.fill()}
    // One long plank of oiled oak with a rounded edge
    const bh=deep+22,key=W+'|'+deep;if(wood?.key!==key){wood={key,c:pixels(W,bh,Math.min(Z,1.5),(x,y)=>{const top=y<deep,e=top?y/deep:(y-deep)/22,wy=(top?y*1.9:deep*1.9+(y-deep)*.8)+9*noise(x/210,y/30+4),ring=Math.sin(wy*.62+7*noise(x/330+2,wy/34)),pore=noise(x/26+wy*3.1,wy*2.4),k=1+.055*ring+.12*(noise(x/120,wy/3.1)-.5)-(pore>.80?(pore-.80)*.72:0),l=top?mix(1.12,.98,e)*k:(e<.16?1.13-.5*e:mix(.90,.62,e))*k;return[206*l,160*l,106*l]})}}
    g.drawImage(wood.c,0,y1,W,bh);q=g.createLinearGradient(0,y1,0,y1+10);q.addColorStop(0,'#5a3c1a66');q.addColorStop(1,'#5a3c1a00');g.fillStyle=q;g.fillRect(0,y1,W,10);box(0,edge-.6,W,1.6,'#ffe9c2b0');q=g.createLinearGradient(0,edge+22,0,edge+46);q.addColorStop(0,'#6b563a55');q.addColorStop(1,'#6b563a00');g.fillStyle=q;g.fillRect(0,edge+22,W,24);
    for(const p of all.values()){soft(g,p.x+p.R*.30,p.y+1,p.R*1.65,p.R*.30,'#2a1705',.42);soft(g,p.x+p.R*.05,p.y-1,p.R*.86,p.R*.18,'#1a0d02',.42)}litKey='';
  }
  const lampTall=()=>{const free=G.edge-(S.words?.()||[0,0])[1]-28;return G.wide&&free>104?Math.min(196,free,(G.x0-40-226*can.s)/.80):0},lampAt=()=>{const T=lampTall();return T?[G.x0-16-T*.40,G.edge-16-T*.66]:[-20,G.edge-150]},hue=(A,k)=>{const a=A.sun.map((v,n)=>(A.sky[n]*.9+v*.62)/(A.sky[1]*.9+A.sun[1]*.62)),m=Math.max(...a);return a.map((v,n)=>clamp(mix(v,m*[.95,.965,1][n],.8*A.veil)*(1-.09*A.veil)*Math.min(1,k+.66*A.sky[1]),0,1))};
  /** The room in the light of now: bright by day, by night only what the lamp reaches. */
  function light(A){
    const key=[Math.round(on*12),Math.round(shade*12),Math.round(S.hour*4),A.sky[1].toFixed(2)].join();if(key===litKey)return;litKey=key;const c=sheet(room.width,room.height),g=c.getContext('2d');g.drawImage(room,0,0);g.globalCompositeOperation='multiply';g.scale(Z,Z);
    const dusk=[50,45,70],far=hue(A,.66).map((v,n)=>mix(v*mix(1,[.23,.27,.36][n],shade)*255,dusk[n],on)),[x,y]=lampAt(),q=g.createRadialGradient(x,y,8,x,y+20,Math.max(W*.62,560));for(const [o,c] of [[0,[255,206,142]],[.09,[186,124,80]],[.20,[114,80,74]],[.46,[72,58,76]],[1,dusk]])q.addColorStop(o,rgb(c.map((v,n)=>mix(far[n],v,on))));g.fillStyle=q;g.fillRect(0,0,W,H);g.globalCompositeOperation='destination-in';g.setTransform(1,0,0,1,0,0);g.drawImage(room,0,0);lit=still(c);
  }
  // ---- the lamp and the can
  const lampArt=T=>art('lamp'+Math.round(T)+Z,()=>{
    const w=T*.92,z=Math.max(2,Z),half=v=>T*mix(.40,.25,v),foot=turned({w,h:T*.60,tall:T*.50,z,tilt:.2,half:v=>T*table([[0,.17],[.05,.185],[.28,.20],[.55,.145],[.78,.055],[.90,.032],[1,.030]])(v),skin:SKIN.glaze([92,138,140],.02)});
    const cloth=lit=>{const it=turned({w,h:T*.66,tall:T*.46,z,tilt:.12,sun:lit?.10:.8,half,skin:(a,v)=>{const n=1+.07*(noise(a*46,v*9)-.5)+.07*(noise(a*8,v*120)-.5)+.04*(noise(a*90,v*150)-.5),e=v<.05||v>.955?.84:1;if(!lit)return{c:[242*n*e,232*n*e,210*n*e],gloss:0};const l=(1.04-.42*Math.pow(Math.abs(Math.sin(a)),2.2))*(.84+.52*Math.exp(-Math.pow((v-.34)*2.6,2)));return{c:[Math.min(420,330*l*n)*e,Math.min(330,252*l*n)*e,Math.min(230,154*l*n)*e],gloss:0}}}),g=it.c.getContext('2d'),y=it.base-it.tall;g.scale(z,z);g.fillStyle=lit?'#fff0c4':'#8d8068';g.beginPath();g.ellipse(it.cx,y,half(1),half(1)*.12,0,0,TAU);g.fill();g.strokeStyle=lit?'#f0c684':'#d9cfb8';g.lineWidth=1.6;g.stroke();return it};
    return{foot,off:cloth(false),on:cloth(true),w,T}});
  const canArt=()=>art('can'+Z,()=>{
    const z=Math.max(2,Z),shine=table([[0,.50],[.10,.86],[.20,1.62],[.27,1.16],[.40,.60],[.55,.88],[.70,1.02],[.84,.62],[.95,1.10],[1,.70]]),b=turned({w:108,h:106,tall:78,z,tilt:.2,half:v=>v>.86?mix(37,25,Math.pow((v-.86)/.14,.8)):mix(35,38.5,Math.sin(PI*.5*v/.86)),skin:(a,v)=>{const k=shine(Math.sin(a)*.5+.5)*(1+.07*(noise(a*5,v*7)-.5)+.03*(noise(a*60,v*90)-.5))*(Math.abs(v-.86)<.022||Math.abs(v-.10)<.018?1.28:Math.abs(v-.835)<.012||Math.abs(v-.075)<.012?.70:1);return{c:[224*k,132*k,88*k],gloss:.5,sharp:60}}}),c=sheet(250*z,150*z),g=c.getContext('2d');
    const tube=([a,d,e,f],w0,w1)=>{const n=30,P=k=>{const u=k/n,i=1-u;return[0,1].map(j=>i*i*i*a[j]+3*i*i*u*d[j]+3*i*u*u*e[j]+u*u*u*f[j])};for(const [o,m,col] of [[0,1,'#6f3216'],[-.10,.80,'#b5643a'],[-.20,.56,'#dd8f5e'],[-.32,.24,'#ffe0c0']])for(let k=0;k<n;k++){const [x,y]=P(k),[X,Y]=P(k+1),l=Math.hypot(X-x,Y-y)||1,w=mix(w0,w1,k/n),side=(X-x)>=0?1:-1,nx=-(Y-y)/l*side,ny=(X-x)/l*side;g.strokeStyle=col;g.lineWidth=w*m;g.lineCap='round';g.beginPath();g.moveTo(x+nx*w*o,y+ny*w*o);g.lineTo(X+nx*w*o,Y+ny*w*o);g.stroke()}};
    g.scale(z,z);tube([[78,58],[34,20],[18,96],[72,112]],8,8);tube([[80,60],[82,14],[128,14],[132,64]],7,7);tube([[140,116],[176,112],[190,62],[228,34]],15,7);g.save();g.translate(228,34);g.rotate(.70);let q=g.createLinearGradient(0,-13,0,13);q.addColorStop(0,'#ffd9b4');q.addColorStop(.5,'#c9774a');q.addColorStop(1,'#70351a');g.fillStyle=q;g.beginPath();g.moveTo(-6,-4);g.lineTo(7,-12.5);g.lineTo(7,12.5);g.lineTo(-6,4);g.closePath();g.fill();g.fillStyle='#e7a274';g.beginPath();g.ellipse(7,0,3.4,12.6,0,0,TAU);g.fill();g.fillStyle='#5b2a12';for(let n=-2;n<3;n++)g.fillRect(6.4,n*4.4-.8,1.6,1.6);g.restore();
    g.drawImage(b.c,50,44,b.w,b.h);const y=44+b.base-b.tall;g.fillStyle='#2b140a';g.beginPath();g.ellipse(104,y,21,4.2,0,0,TAU);g.fill();g.strokeStyle='#ffd8b2';g.lineWidth=1.4;g.beginPath();g.ellipse(104,y,23,4.8,0,PI*.05,PI*.95);g.stroke();return{c:still(c),w:250,h:150,ax:104,ay:44+b.base+5,rose:[234,30]}});
  /** The can turns around its middle. Where its water leaves it: */
  const MID=46,rose=()=>{const a=canArt(),dx=(a.rose[0]-a.ax)*can.s,dy=(a.rose[1]-a.ay+MID)*can.s,c=Math.cos(can.a),q=Math.sin(can.a);return[can.x+dx*c-dy*q,can.y-MID*can.s+dx*q+dy*c]};
  const TALL={broad:200,blade:190,tree:214,bloom:158,vine:104,fern:112,herb:126,aloe:98},soil=p=>p.y-POTS[p.pot].tall*p.R;
  function water(dt){
    const c=can;if(!c.job&&jobs.length){c.job=jobs.shift();c.t=0;c.from=[c.x,c.y]}const p=c.job&&all.get(c.job);if(c.job&&!p)c.job=null;
    if(p){c.t+=dt;const a=canArt(),k=smooth(c.t/.62),X=p.x-18-((a.rose[0]-a.ax)*Math.cos(.54)-(a.rose[1]-a.ay+MID)*Math.sin(.54))*c.s,Y=Math.max(soil(p)-TALL[p.kind]*p.s*(1-.36*smooth((p.now-.5)/.5))+40*c.s,G.y0+104*c.s);c.x=mix(c.from[0],X,k);c.y=mix(c.from[1],Y,k)-Math.sin(PI*k)*24;c.a=.54*smooth((c.t-.46)/.34)*(1-smooth((c.t-2.06)/.26));
      if(c.t>.74&&c.t<2.08){const [x,y]=rose();for(let n=0;n<5;n++)if(r()<dt*52){const o=(r()-.5)*20*c.s;drops.push({x:x+o*.5,y:y+o*.7,vx:26+26*r(),v:16+26*r(),to:soil(p)+(r()-.4)*8*p.s,p,l:0})}}
      if(c.t>.98){p.to=Math.min(p.want,.04);p.wet=1}if(c.t>2.36){p.to=p.want;c.job=null;if(!jobs.length){c.t=.001;c.from=[c.x,c.y]}}}
    else if(c.t>0){c.t+=dt;const k=smooth(c.t/.72);c.x=mix(c.from[0],c.home[0],k);c.y=mix(c.from[1],c.home[1],k)-Math.sin(PI*k)*18;c.a*=Math.exp(-dt*9);if(c.t>.74){c.t=0;[c.x,c.y]=c.home;c.a=0}}
    for(let n=drops.length;n--;){const d=drops[n];if(d.splash){d.l+=dt;d.v+=900*dt;d.x+=d.vx*dt;d.y+=d.v*dt;if(d.l>.34)drops.splice(n,1);continue}d.v+=980*dt;d.x+=d.vx*dt;d.vx*=Math.exp(-dt*1.2);d.y+=d.v*dt;if(r()<dt*8)d.p.stems[r()*d.p.stems.length|0].v+=(r()-.5)*2.6;if(d.y>d.to){drops.splice(n,1);if(drops.length<170&&r()<.75)drops.push({splash:true,x:d.x,y:d.to,vx:(r()-.5)*90,v:-60-90*r(),l:0,p:d.p})}}
  }

  /** One plant with its pot, drawn on a sheet of its own in the light that falls on its place. */
  function bake(p,A){
    const s=p.s,cw=Math.ceil(430*s),up=Math.ceil(400*s),ch=up+Math.ceil(26*s+12),X0=Math.round(p.x-cw/2),Y0=Math.round(p.y-up),w=Math.round(cw*Z),h=Math.round(ch*Z);if(!p.c||p.c.width!==w||p.c.height!==h)p.c=sheet(w,h);if(!raw||raw.width<w||raw.height<h)raw=sheet(Math.max(w,raw?.width||0),Math.max(h,raw?.height||0));p.box=[X0,Y0,cw,ch];
    const q=raw.getContext('2d');q.setTransform(1,0,0,1,0,0);q.clearRect(0,0,raw.width,raw.height);const base=()=>q.setTransform(Z,0,0,Z,-X0*Z,-Y0*Z),turn=(x,y,rot,sx,sy)=>{const c=Math.cos(rot),e=Math.sin(rot);q.setTransform(Z*c*sx,Z*e*sx,-Z*e*sy,Z*c*sy,Z*(x-X0),Z*(y-Y0))},put=(a,x,y,rot,sx=1,sy=sx)=>{turn(x,y,rot,sx,sy);q.drawImage(a.c,-a.ax,-a.ay,a.w,a.h)};
    /** A picture laid along a curve, slice by slice. */
    const along=(a,pts,k)=>{const n=pts.length-1,size=a.ay/n,z=a.c.width/a.w;for(let j=0;j<n;j++){const [x,y]=pts[j],[X,Y]=pts[j+1];turn(x,y,Math.atan2(X-x,y-Y),k,Math.hypot(X-x,Y-y)/size);q.drawImage(a.c,0,Math.max(0,a.ay-size*(j+1)-.8)*z,a.c.width,(size+.8)*z,-a.ax,-size-.8,a.w,size+.8)}};
    const pot=art(`${p.pot}|${Math.round(p.R*2)}|${Z}`,()=>potArt(p.pot,p.R,fine())),d=smooth((p.now-.45)/.55),x=p.x,y0=p.y-(pot.base-pot.top),hold=pot.R*HOLD[p.kind]*.62,floor=G.edge+4;base();q.drawImage(pot.c,x-pot.cx,p.y-pot.base,pot.w,pot.h);if(p.wet>0){q.globalAlpha=p.wet*.45;q.fillStyle='#0d0603';q.beginPath();q.ellipse(x,y0,pot.R*.86,pot.R*.14,0,0,TAU);q.fill();q.globalAlpha=1}
    const line=(a,c,w)=>{q.strokeStyle=c;q.lineWidth=w;q.lineCap='round';q.beginPath();a.forEach(([x,y],n)=>q[n?'lineTo':'moveTo'](x,y));q.stroke()},green=(a,k=1)=>rgb(hex(a).map((v,n)=>mix(v,[170,142,70][n],d*.6)*k)),tone=a=>a.z<.34?0:a.z<.70?1:2;
    /** The way of a stalk: it leans, bends under its own weight, hangs when it is dry, and gives to the wind. */
    const way=(a,n,x,y,l=a.l*s)=>{const side=Math.sign(a.a||.1),out=[[x,y,a.a*.5]];for(let k=1;k<=n;k++){const u=k/n;let b=clamp(a.a*(.5+.5*u)+side*a.arc*u*u+side*a.hang*d*Math.pow(u,1.25)+a.q*u*1.5,-2.9,2.9);x+=Math.sin(b)*l/n;y-=Math.cos(b)*l/n;if(y>floor){y=floor;b=side*PI/2}out.push([x,y,b])}a.tx=x;a.ty=y;return out};
    const F={
      broad(a){const pts=way(a,8,x+a.u*hold,y0,a.l*s*(1-.20*d)),[X,Y,b]=pts[8],side=Math.sign(a.a||.1);base();line(pts,green('#4f8b4a',[.7,.9,1.05][tone(a)]),2.6*s);put(leafOf('broad',a.n,tone(a),p.now),X,Y,Math.min(2.85,Math.abs(b*.55+side*(.44+.5*Math.abs(a.u))+side*1.05*d))*side+a.q*.9,s*a.s*(1-.20*d),s*a.s*(.94-.1*(a.n%2)-.14*d))},
      fern(a){along(frondOf('fern',tone(a),p.now),way(a,7,x+a.u*hold,y0,a.l*s*1.12),s*a.s*1.02)},
      blade(a){const side=Math.sign(a.a||.1),b=a.a+side*a.hang*d*.55+a.q*.5,X=x+a.u*hold,Y=y0+2;put(leafOf('blade',a.n,tone(a),p.now),X,Y,b,s*a.s*1.15*(1-.12*d),s*a.s*.98*(1-.05*d));a.tx=X+Math.sin(b)*150*s*a.s;a.ty=Y-Math.cos(b)*150*s*a.s},
      aloe(a){const side=Math.sign(a.a||.1),b=a.a*.90+side*a.hang*d*.7+a.q*.4,X=x+a.u*hold,Y=y0+3;put(leafOf('aloe',a.a<0?1:a.n%2*2,tone(a),p.now),X,Y,b,s*a.s*1.16*(1-.26*d),s*a.s*(1.0-.05*d));a.tx=X+Math.sin(b)*80*s*a.s;a.ty=Y-Math.cos(b)*80*s*a.s},
      herb(a){const pts=way(a,7,x+a.u*hold,y0),k=[.72,.92,1.06][tone(a)];base();line(pts,green('#6d7a44',k),1.9*s);if(a.spike){const [X,Y,b]=pts[7];put(art('spike'+Z,()=>FLOWER.spike(fine())),X,Y,b,s*.92)}for(let n=a.low?3:2;n<=7;n+=a.low?2:1){const [X,Y,b]=pts[n];put(twigOf('herb',n>6?2:n%2,tone(a),p.now),X,Y,b+a.q*.8,s*a.s*(1.08-.05*n))}},
      tree(a){const n=a.h;along(frondOf('curry',tone(a),p.now),way(a,6,x+p.flip*8*s*Math.sin(n*2.2)+a.a*13*s*n,y0-(26+82*n)*s),s*a.s)},
      vine(a){const pts=way(a,9,x+a.u*hold,y0);base();line(pts,green('#5d7f48',[.72,.92,1.06][tone(a)]),1.6*s);for(let n=a.low?3:2;n<=9;n+=a.low?2:1){const [X,Y,b]=pts[n];put(twigOf('star',n>8?2:n%2,tone(a),p.now),X,Y,b,s*a.s*(1.12-.04*n))}if(a.blossom&&d<.75){const f=art('star'+Z,()=>FLOWER.star(fine()));for(const n of [5,7,9]){const [X,Y]=pts[n];put(f,X+(n%3-1)*4*s,Y-3*s,a.p+n,s*(.74+.08*(n%3))*(1-.4*d))}}},
      bloom(a){const pts=way(a,6,x+a.u*hold,y0),[X,Y,b]=pts[6],side=Math.sign(a.a||.1);base();line(pts,green(a.ball?'#7a9a52':'#6f9048',[.72,.92,1.04][tone(a)]),(a.ball?2.3:1.9)*s);if(a.ball)put(art('ball'+Z,()=>FLOWER.ball(fine())),X,Y,b*.6+side*.5*d,s*a.s*(1-.2*d));else put(leafOf('round',a.n,tone(a),p.now),X,Y,b*.5+side*(.35+1.2*d),s*a.s*1.06,s*a.s*(.80+.16*(a.n%2)))}};
    if(p.kind==='tree'){base();const top=y0-104*s,f=p.flip,bark=(a,w)=>{for(const [c,k,o] of [['#4a3626',1,0],['#7b5f45',.62,-.12],['#a98a68',.22,-.24]]){q.strokeStyle=c;q.lineWidth=w*k;q.lineCap='round';q.beginPath();q.moveTo(a[0][0]+w*o,a[0][1]);q.bezierCurveTo(...a[1],...a[2],...a[3]);q.stroke()}};bark([[x,y0+2],[x+f*10*s,y0-36*s],[x-f*6*s,y0-62*s],[x+f*5*s,top]],6.6*s);for(const [k,o,u] of [[.36,-30,-34],[.52,30,-40],[.68,-22,-30],[.80,24,-24]])bark([[x+f*3*s*Math.sin(k*5),mix(y0,top,k)],[x+o*.3*s,mix(y0,top,k)-6*s],[x+o*.8*s,mix(y0,top,k)+u*.4*s],[x+o*s,mix(y0,top,k)+u*s]],3*s)}
    for(const a of p.stems)F[p.kind](a);
    const m=p.c.getContext('2d'),[lx,ly]=lampAt();let c;m.setTransform(1,0,0,1,0,0);m.globalCompositeOperation='source-over';m.clearRect(0,0,w,h);m.drawImage(raw,0,0,w,h,0,0,w,h);m.globalCompositeOperation='multiply';m.setTransform(Z,0,0,Z,-X0*Z,-Y0*Z);
    if(on>.5){c=m.createRadialGradient(lx,ly,30,lx,ly,Math.max(700,W*.95));c.addColorStop(0,'#ffe6c0');c.addColorStop(.26,'#dfae84');c.addColorStop(.60,'#927890');c.addColorStop(1,'#5f5a86')}else{const a=hue(A,.62);c=m.createLinearGradient(0,p.y-260*s,0,p.y);c.addColorStop(0,rgb(a.map(v=>v*255)));c.addColorStop(.6,rgb(a.map(v=>v*246)));c.addColorStop(1,rgb(a.map((v,n)=>v*[206,214,214][n])))}
    m.fillStyle=c;m.fillRect(X0,Y0,cw,ch);if(p.hot>.02){m.globalCompositeOperation='lighter';m.fillStyle=rgb([255,244,214],.10*p.hot);m.fillRect(X0,Y0,cw,ch)}m.globalCompositeOperation='destination-in';m.setTransform(1,0,0,1,0,0);m.drawImage(raw,0,0,w,h,0,0,w,h);p.key=on>.5;
  }
  /** What is behind the glass: sky, clouds that pass, the country, rain and snow. */
  function outside(g,k,A){
    const {x0,y0,x1,y1}=G,gw=x1-x0+44,gh=y1-y0,fresh=k.snow>.05?1:0,key=[Math.round(S.hour*6),Math.round(k.cloud*8),gw,Math.round(gh),fresh].join();if(key!==viewKey||!view){viewKey=key;const land=country(gw,gh,A,S.moon,fresh);ball=land.moon||null;view=still(land);air=still(clouds(gw*1.25,gh*.62,A,clamp(k.cloud)))}
    g.drawImage(view,x0-22+pan,y0,gw,gh);const cw=gw*1.25,o=drift%(cw*1.1);g.globalAlpha=.55+.45*clamp(k.cloud);for(const x of [o-cw*1.1,o])g.drawImage(air,x0-22+pan*.7+x,y0,cw,gh*.62);if(ball){g.globalAlpha=.80*(1-.85*clamp(k.cloud));g.drawImage(ball[0],x0-22+pan+ball[1],y0+ball[2],ball[3],ball[3])}g.globalAlpha=1;
    if(k.snow>.05){g.fillStyle='#ffffff';for(let n=0;n<90*k.snow+30;n++){const q=.5+GRAIN[n]*1.5,X=x0+((GRAIN[n+99]*gw+drift*(1.5+q)+14*Math.sin(T*.7+n))%gw),Y=y0+((GRAIN[n+300]*gh+T*34*q)%gh);g.globalAlpha=.35+.5*GRAIN[n+500];g.beginPath();g.arc(X,Y,1.2+1.7*q,0,TAU);g.fill()}g.globalAlpha=1}
    if(on>.01){g.globalAlpha=on;g.fillStyle='#0a0f2440';g.fillRect(x0,y0,x1-x0,y1-y0);g.globalCompositeOperation='lighter';const X=x0+gw*.10-pan*1.6,Y=y0+gh*.60;soft(g,X,Y,150,150,'#ffa94d',.20*on);soft(g,X,Y,44,40,'#ffd9a0',.34*on);g.globalCompositeOperation='source-over'}   // The lamp in the dark glass.
    g.fillStyle='#ffffff';for(const [n,[x,y,w,h]] of panes.entries()){const a=x+w*(.16+.10*(n%3))-pan*1.4,b=w*.20,l=h*.42,L=Math.max(x,a),R=Math.min(x+w,a+l+b);if(R<=L)continue;g.globalAlpha=(n%4===1?.075:.05)*(1-.6*on);g.beginPath();g.moveTo(Math.min(x+w,a+l),y);g.lineTo(Math.min(x+w,a+l+b),y);g.lineTo(Math.max(x,a+b),y+h);g.lineTo(L,y+h);g.closePath();g.fill()}g.globalAlpha=1;
    if(!rain.length)return;const wet=art('wet',()=>{const c=sheet(512,512),q=c.getContext('2d'),d=seeded(4);for(let n=0;n<460;n++){const x=d()*512,y=d()*512,s=.7+2.4*d()*d();q.fillStyle='#0c1e3040';q.beginPath();q.ellipse(x,y+.5,s,s*1.15,0,0,TAU);q.fill();q.fillStyle='#ffffffb0';q.beginPath();q.arc(x-s*.25,y+s*.35,s*.42,0,TAU);q.fill()}return c});
    g.fillStyle=g.createPattern(wet,'repeat');g.globalAlpha=.55;g.fillRect(x0,y0,x1-x0,y1-y0);g.globalAlpha=1;for(const d of rain){const X=x0+d.x*(x1-x0),Y=y0+d.y*gh,s=d.s;g.strokeStyle='#ffffff38';g.lineWidth=s*.9;g.beginPath();g.moveTo(X,Y-d.v*.22-8);g.lineTo(X,Y);g.stroke();g.fillStyle='#10263a70';g.beginPath();g.ellipse(X,Y,s,s*1.4,0,0,TAU);g.fill();g.fillStyle='#ffffffd0';g.beginPath();g.arc(X-s*.2,Y+s*.5,s*.5,0,TAU);g.fill()}
  }
  let T=0;
  return{all,can,drops,hot:'',places:(w,h,n)=>places(w,h,n,S.words?.()||[0,0]),get pouring(){return!!(can.job||jobs.length||can.t)},get lamp(){return on},
    /** One plant alone, for a small picture: {c, w, h} */
    portrait(kind,pot,s){if(!G)return null;const p={id:'',kind,pot,stems:GROW[kind](seeded(5)),now:0,to:0,wet:0,hot:0,flip:1,s,x:G.x0+60,y:G.edge,R:36*s,c:null};bake(p,lightAt(11,.2));return{c:p.c,w:p.box[2],h:p.box[3]}},
    /** The can comes and waters this one. */
    pour(id){if(!all.has(id)||can.job===id||jobs.includes(id))return false;jobs.push(id);return true},
    point(x,y,inside){if(inside&&last){const dx=clamp((x-last[0])*W,-40,40),X=x*W,Y=y*H;for(const p of all.values())if(Math.abs(p.x-X)<190*p.s)for(const s of p.stems){const d=Math.hypot(s.tx-X,(s.ty-Y)*.8);if(d<78){s.v+=dx*.060*(1-d/78)*(s.stiff>50?.4:1);p.busy=.8}}}last=inside?[x,y]:null;panTo=inside?(x-.5)*-16:0},
    step(dt,t,w,h){
      T=t;if(w!==W||h!==H){W=w;H=h;first=true}relay();const hour=S.hour,want=hour>18.75||hour<5.5?1:0,dim=S.dark||want?1:0;if(!ready){on=want;shade=dim;ready=true}on+=(want-on)*(1-Math.exp(-dt*3.4));if(Math.abs(on-want)<.004)on=want;shade+=(dim-shade)*(1-Math.exp(-dt*3.4));if(Math.abs(shade-dim)<.004)shade=dim;
      water(dt);const k=S.sky?.();pan+=(panTo-pan)*(1-Math.exp(-dt*3));drift+=dt*(3+2.2*(k?.wind?.speed||2));gust+=((Math.sin(t*.31)*Math.sin(t*.83+1)>.55?1:0)-gust)*dt*1.3;
      for(const p of all.values()){p.now+=(p.to-p.now)*(1-Math.exp(-dt*(p.to<p.now?1.25:1.5)));p.wet=Math.max(0,p.wet-dt*.06);p.busy=Math.max(0,(p.busy||0)-dt);p.hot+=((this.hot===p.id?1:0)-p.hot)*(1-Math.exp(-dt*9));
        for(const s of p.stems){s.v+=((.55*Math.sin(t*.72+p.x*.006+s.p*.35)+.38*Math.sin(t*1.63+s.p)+.9*gust*Math.sin(t*2.6+p.x*.01+s.p*.5))*.50-s.q*s.stiff-s.v*3.1)*dt;s.q=clamp(s.q+s.v*dt,-.8,.8)}}
      if(k?.rain>.05){if(rain.length<26&&r()<dt*9*k.rain)rain.push({x:r(),y:r()*.5,v:0,w:r()*2,l:0,s:1.6+2.4*r()});for(let n=rain.length;n--;){const d=rain[n];d.w-=dt;if(d.w<0){d.v=60+180*r();d.w=.25+1.4*r()}d.v*=Math.exp(-dt*1.6);d.y+=d.v*dt/Math.max(1,H);if(d.y>1.02)rain.splice(n,1)}}else rain.length=0;
    },
    paint(g,w,h){
      if(!G)return;const z=g.getTransform().a||1;if(z!==Z){Z=z;room=null;first=true}made=0;count++;const k=S.sky?.()||{cloud:.3,rain:0,snow:0},A=lightAt(S.hour,k.cloud),{x0,y0,x1,y1,edge}=G;if(!room)build();light(A);
      g.save();g.beginPath();g.rect(x0,y0,x1-x0,y1-y0);g.clip();outside(g,k,A);g.restore();g.drawImage(lit,0,0,w,h);
      const L=lampTall();if(L){const a=lampArt(L),[x,y]=lampAt(),foot=edge-16,top=foot-L*.985+3;soft(g,x+6,foot+3,L*.34,L*.06,'#241505',.42);g.globalAlpha=mix(1,.86,shade);g.drawImage(a.foot.c,x-a.w/2,foot-a.foot.base,a.w,a.foot.h);if(on<1)g.drawImage(a.off.c,x-a.w/2,top,a.w,a.off.h);if(on>0){g.globalAlpha=on;g.drawImage(a.on.c,x-a.w/2,top,a.w,a.on.h);g.globalAlpha=1;g.globalCompositeOperation='lighter';soft(g,x,y,L*1.4,L*1.2,'#ff9a3d',.16*on);soft(g,x,edge-10,L*1.2,L*.17,'#ffb25a',.40*on);g.globalCompositeOperation='source-over'}g.globalAlpha=1}
      // In calm air a third of the plants is drawn anew in every picture, in a gust half of them, and those that move much in each
      const few=gust>.2?2:3,l=[...all.values()].sort((a,b)=>a.y-b.y);for(const p of l)if(first||S.still||!p.c||p.key!==(on>.5)||p.busy>0||can.job===p.id||Math.abs(p.to-p.now)>.05||(count+p.k)%few===0)bake(p,A);for(const p of l)g.drawImage(p.c,...p.box);
      if(!l.length){const R=44,p=art('wait'+Z,()=>potArt('clay',R,fine())),x=(x0+x1)/2,y=edge-12;soft(g,x+R*.30,y+1,R*1.65,R*.30,'#2a1705',.42);g.globalAlpha=mix(1,.62,on);g.drawImage(p.c,x-p.cx,y-p.base,p.w,p.h);g.globalAlpha=1}   // An empty pot waits for the first plant.
      if(G.wide||can.job||can.t){const a=canArt(),s=can.s;if(G.wide&&!can.job&&!can.t)soft(g,can.x+14*s,can.home[1]+1,58*s,9*s,'#1a0d02',.5);g.save();g.translate(can.x,can.y-MID*s);g.rotate(can.a);g.scale(s,s);g.drawImage(a.c,-a.ax,MID-a.ay,a.w,a.h);g.restore()}
      if(drops.length){const warm=on>.5;g.lineCap='round';g.strokeStyle=warm?'#ffe6c4b8':'#eefaffe0';g.lineWidth=1.7;g.beginPath();for(const d of drops)if(!d.splash){g.moveTo(d.x,d.y);g.lineTo(d.x-d.vx*.016,d.y-d.v*.022-3)}g.stroke();g.strokeStyle=warm?'#ffc98a80':'#6ba6c8b0';g.lineWidth=.9;g.beginPath();for(const d of drops)if(!d.splash){g.moveTo(d.x+1.1,d.y);g.lineTo(d.x+1.1-d.vx*.016,d.y-d.v*.022)}g.stroke();g.fillStyle=warm?'#ffe6c4c0':'#f2fbffd8';for(const d of drops)if(d.splash){g.beginPath();g.arc(d.x,d.y,1.3*(1-d.l),0,TAU);g.fill()}}
      first=false;
    }};
}
