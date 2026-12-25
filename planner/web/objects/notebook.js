import {PI,mix,clamp,smooth,seeded,blend,blendHex} from './draw.js';
/** So much of the canvas stands above the card: a sheet that turns may swing out over the edge. */
export const AIR=64;
/** Where the notebook lies in a canvas of this size. Narrow cards get it turned by a quarter: the pages lie above each other, the spine runs from side to side.
    Everything here is drawn in the book's own measures: u across both pages, v along the spine. left, right and flag() are pixels of the card. */
export function lay(w,h){
  const tall=w<840,U=tall?h-AIR:w,V=tall?w:h,top=tall?14:AIR+clamp((h-AIR)*.034,16,28),low=tall?38:clamp((h-AIR)*.086,46,72),side=tall?8:w<1000?10:20,tab=tall?34:w<1000?52:62,rim=tall?11:16,most=tall?9:13,pen=!tall&&w>=1040?66:0,H=V-top-low-2*rim,dip=clamp(H*.011,4,8),W=Math.min((U-pen)/2-side-tab-rim-most,tall?1e4:H*1.02),u=(U-pen)/2+(tall?AIR:0),v=top+rim;
  const long=tall?64:28,pitch=long+(tall?8:9),first=tall?18:26,slots=Math.max(1,Math.min(14,Math.floor((H-first-(tall?8:70))/pitch))),box=(a,b,c,d)=>tall?{x:b,y:a,w:d,h:c}:{x:a,y:b,w:c,h:d};
  return{tall,U,V,W,H,u,v,dip,rim,most,tab,slots,pitch,long,first,pen:pen?{u:u+W+most+rim+tab+(U-u-W-most-rim-tab)*.48,v:v+H*.52,long:Math.min(430,H*.62)}:null,
    left:box(u-W,v,W,H),right:box(u,v,W,H),flag:(s,n)=>box(s<0?u-W-most-rim-tab+4:u+W+most,v+first+n*pitch,tab+rim-4,long)};
}
/** An open notebook seen from above, in linen, sewn, with a ribbon and a pencil. Its pages are real sheets: a corner lifts, follows the hand, and rolls over.
    S: {night, turned: 0..1 how much of the year lies on the left, zoom: how much larger than its measures it is shown, still(): no sheet is in the air any more}.
    turn(dir, sheets, {land, was, next}), peek(side, on), grab(side, {was, next}), drag(x, y), let(go), words(), flags([{side, slot, colour}])
    was and next: {[-1]: leaf, 1: leaf}, the words of both pages before and after. A leaf is {c: a picture of one page, o: 0..1 how dark its ink is}; c may come later. */
export function notebook(S){
  const r=seeded(17),LIGHT=[-.42,-.42,.80],sheets=[],ribbon=[],marks=new Map,pen={a:.12,v:0,x:0};let L=null,rule=0,w=0,h=0,still=null,key='',flat={},air=false,cloth=null,fibre=null,calm=false,hand=null,last=null,draft=5,was=null,left=S.turned??.5;const rest={[-1]:0,1:0};
  const C=()=>S.night?{paper:'#313136',edge:'#505058',line:'#a9b0c0',shade:'#07070b',shine:'#f3d9b4',cover:'#1c4d50',deep:'#08201f',ribbon:['#a8453a','#e0796a','#7c2d27'],thread:'#8f8a7c',lacquer:['#7a4f12','#d6a53a'],lamp:true}
    :{paper:'#fdfaf2',edge:'#d9ccb2',line:'#8aa6b4',shade:'#6f5230',shine:'#ffffff',cover:'#2f7a7b',deep:'#0f3c40',ribbon:['#c94b3c','#f28a76','#9c3428'],thread:'#efe3c8',lacquer:['#a9700f','#ffd45e'],lamp:false};
  // ---- what is drawn once: the weave of the linen, the fibres of the paper
  const tile=(n,fn)=>{const c=document.createElement('canvas');c.width=c.height=n;const g=c.getContext('2d'),d=g.createImageData(n,n);for(let y=0;y<n;y++)for(let x=0;x<n;x++){const a=fn(x,y),k=(y*n+x)*4;d.data[k]=d.data[k+1]=d.data[k+2]=a>0?255:0;d.data[k+3]=Math.min(255,Math.abs(a)*255)}g.putImageData(d,0,0);return c};
  function weave(){const n=240,warp=Array.from({length:n/3},()=>(r()-.5)*.26+(r()<.06?.22:0)),weft=Array.from({length:n/3},()=>(r()-.5)*.26+(r()<.06?.22:0));return tile(n,(x,y)=>{const i=x/3|0,j=y/3|0,over=(i+j)%2,a=x%3,b=y%3,round=over?(b===0?.20:b===1?.05:-.24):(a===0?.20:a===1?.05:-.24),gap=over?(a===2?-.10:0):(b===2?-.10:0);return round+gap+(over?weft[j]:warp[i])+(r()-.5)*.10})}
  const fibres=()=>tile(256,()=>{const a=r();return a<.02?-.028:a>.985?.06:(r()-.5)*.016});
  const rect=(g,x,y,a,b,q)=>{g.beginPath();g.roundRect(x,y,a,b,q)};
  /** One page or sheet of the pile, s: which side, out: how much further it reaches. At the spine its edges bend down, as in every sewn book. */
  const leaf=(g,s,out,dy=0,dip=L.dip,q=4)=>{const {u,v,W,H}=L,X=u+s*(W+out),a=v+dy,b=v+H+dy;g.beginPath();g.moveTo(u,a+dip);g.bezierCurveTo(u+s*W*.022,a+dip*.25,u+s*W*.06,a,u+s*W*.15,a);g.lineTo(X-s*q,a);g.quadraticCurveTo(X,a,X,a+q);g.lineTo(X,b-q);g.quadraticCurveTo(X,b,X-s*q,b);g.lineTo(u+s*W*.15,b);g.bezierCurveTo(u+s*W*.06,b,u+s*W*.022,b-dip*.25,u,b-dip);g.closePath()};
  /** The desk, the cover and both pages, as one picture. */
  function picture(z){
    const c=document.createElement('canvas');c.width=Math.round(w*z);c.height=Math.round(h*z);const g=c.getContext('2d'),K=C(),{W,H,u,v,rim,most,tall}=L,n=S.night,bx=u-W-most-rim,by=v-rim,bw=2*(W+most+rim),bh=H+2*rim;g.scale(z,z);cloth??=weave();fibre??=fibres();
    // Daylight from a window falls over the desk, at night the light of a lamp.
    g.save();rect(g,0,AIR,w,h-AIR,28);g.clip();g.save();if(n){const q=g.createRadialGradient(w*.20,h*.02,10,w*.20,h*.02,w*.72);q.addColorStop(0,'#ffcf8f42');q.addColorStop(.5,'#ffb86a18');q.addColorStop(1,'#ffb86a00');g.fillStyle=q;g.fillRect(0,0,w,h)}else{g.filter=`blur(${6*z}px)`;g.fillStyle='#ffffff5c';g.transform(1,0,-.52,1,0,0);const p=clamp(w*.095,64,190);for(const x of [.0,.36,.97])for(let i=0;i<2;i++)g.fillRect(w*x+h*.10+i*(p+34),-20,p,h+40)}g.restore();
    if(tall)g.transform(0,1,1,0,0,0);const px=c=>{const p=g.createPattern(c,'repeat');p.setTransform(new DOMMatrix().scale(1/z));return p};
    const shade=(o,blur,x,y)=>{g.shadowColor=blend(n?'#000000':'#3d1c10',n?'#000000':'#3d1c10',0,o);g.shadowBlur=blur*z;g.shadowOffsetX=x*z;g.shadowOffsetY=y*z};
    // The cover: linen over board, with a rounded edge that catches the light
    g.save();g.fillStyle=K.cover;shade(n?.6:.34,46,16,26);rect(g,bx,by,bw,bh,13);g.fill();shade(n?.6:.42,9,4,6);g.fill();g.restore();
    g.save();rect(g,bx,by,bw,bh,13);g.clip();g.fillStyle=px(cloth);g.globalAlpha=n?.42:.62;g.fillRect(bx,by,bw,bh);g.globalAlpha=1;let q=g.createLinearGradient(bx,by,bx+bw*.8,by+bh);q.addColorStop(0,blend('#ffffff','#ffffff',0,n?.10:.24));q.addColorStop(.45,'rgba(255,255,255,0)');q.addColorStop(1,blend(K.deep,K.deep,0,.45));g.fillStyle=q;g.fillRect(bx,by,bw,bh);
    for(const [o,c,k] of [[1.2,'#ffffff',n?.16:.36],[-1.2,K.deep,.65]]){g.strokeStyle=blend(c,c,0,k);g.lineWidth=2.4;rect(g,bx+o,by+o,bw,bh,13);g.stroke()}
    for(const s of [-1,1]){const x=u+s*15;q=g.createLinearGradient(x-6,0,x+6,0);q.addColorStop(0,'rgba(0,0,0,0)');q.addColorStop(.42,blend(K.deep,K.deep,0,.55));q.addColorStop(.62,blend(K.deep,K.deep,0,.25));q.addColorStop(1,'rgba(255,255,255,.14)');g.fillStyle=q;g.fillRect(x-6,by,12,bh)}g.restore();
    // The woven band that ends the sewing, at the head and at the foot
    for(const y of [v-6,v+H-4])for(let j=-5;j<5;j++){g.fillStyle=j%2?K.ribbon[0]:K.thread;rect(g,u+j*2.6,y,2.7,10,1.2);g.fill()}
    // The sheets below, a little further out each: more on the left with every day
    for(const s of [-1,1]){const e=2.5+(most-2.5)*(s<0?left:1-left),m=Math.max(2,Math.round(e/1.5));g.save();shade(n?.6:.38,7,s<0?-1:3,3);g.fillStyle=K.edge;leaf(g,s,e,3);g.fill();g.restore();for(let j=m;j>=0;j--){const o=e*j/m,k=j%2;g.fillStyle=n?blend(K.edge,K.shade,k?.55:.06):blend(K.paper,K.shade,(k?.26:.07)+.10*j/m);leaf(g,s,o,3.6*j/m);g.fill()}
      const x=s<0?u-W:u;g.save();leaf(g,s,0);g.clip();g.fillStyle=K.paper;g.fillRect(x,v,W,H);g.fillStyle=px(fibre);g.globalAlpha=n?.5:1;g.fillRect(x,v,W,H);g.globalAlpha=1;
      // The light comes from the upper left. A page bends down into the fold: dark there, bright where it turns to the light.
      const dark=o=>blend(K.shade,K.shade,0,o),lit=o=>blend(K.shine,K.shine,0,o);q=g.createLinearGradient(x,v,x+W*.6,v+H);q.addColorStop(0,lit(n?s<0?.13:.05:.5));q.addColorStop(n?.7:.5,lit(0));q.addColorStop(n?.701:.501,dark(0));q.addColorStop(1,dark(n?.14:.05));g.fillStyle=q;g.fillRect(x,v,W,H);
      q=g.createLinearGradient(u,0,u+s*W,0);for(const [p,c] of s<0?[[0,dark(.66)],[.007,dark(.47)],[.022,dark(.29)],[.05,dark(.155)],[.095,dark(.065)],[.16,dark(.018)],[.24,dark(0)],[.94,dark(0)],[1,dark(.08)]]:[[0,dark(.60)],[.006,dark(.36)],[.018,dark(.19)],[.040,dark(.075)],[.062,dark(.012)],[.066,lit(0)],[.10,lit(n?.08:.75)],[.22,lit(0)],[.221,dark(0)],[.93,dark(0)],[1,dark(.11)]])q.addColorStop(p,c);g.fillStyle=q;g.fillRect(x,v,W,H);g.restore()}
    // The thread of the sewing
    g.lineCap='round';for(let j=0;j<5;j++){const y=v+H*(.075+.182*j),l=H*.06;g.strokeStyle=blend(K.shade,K.shade,0,.7);g.lineWidth=3.2;g.beginPath();g.moveTo(u+.8,y+1);g.lineTo(u+.8,y+l+1.6);g.stroke();g.strokeStyle=K.thread;g.lineWidth=1.9;g.beginPath();g.moveTo(u,y);g.lineTo(u,y+l);g.stroke();g.strokeStyle=blend(K.shade,K.shade,0,.30);g.lineWidth=.7;g.beginPath();for(let k=1;k<l/3;k++){g.moveTo(u-1,y+k*3);g.lineTo(u+1,y+k*3-1.6)}g.stroke()}
    g.restore();return c;
  }
  /** The lines one writes on. While the page stands still the page itself shows them, so that they move with long texts. */
  function ruled(g,o){const l=S.line;if(!l||o<.02)return;g.beginPath();for(let y=l.first;y<l.last;y+=l.step){g.moveTo(L.u+l.from,L.v+y);g.lineTo(L.u+l.to,L.v+y)}g.strokeStyle=blend(C().line,C().line,0,.24*o);g.lineWidth=1;g.stroke()}
  // ---- a sheet that rolls: everything beyond the fold line lies on a cylinder, what is past half of it lies upside down on the other side
  /** The fold for a corner that is held at q, without tearing the paper out of the sewing. */
  function fold(s){
    const {W,H}=L,x=W-s.a,y=H-s.b,D=Math.hypot(x,y);if(D<.4)return null;const na=x/D,nb=y/D,P=W*na+H*nb,most=P-Math.max(0,H*nb),R=Math.min(s.r,Math.max(.6,(2*most-D)/PI));let d;
    if(D>=PI*R)d=(D+PI*R)/2;else{const m=D/R;let k=Math.min(PI,Math.cbrt(6*m));for(let n=0;n<6;n++)k=clamp(k-(k-Math.sin(k)-m)/Math.max(.02,1-Math.cos(k)),0,PI);d=k*R}
    return{na,nb,c:P-Math.min(d,most+PI*R*.5),R};
  }
  /** The words of a page, in the pixels of the card. */
  const ink=(g,s,a)=>{const b=s<0?L.left:L.right;g.save();g.globalAlpha*=a.o;if(L.tall)g.transform(0,1,1,0,0,0);g.drawImage(a.c,b.x,b.y,b.w,b.h);g.restore()};
  /** What lies flat: on every sheet up to its fold its own words, beyond the last fold those of the page below. */
  function lying(g){
    const {u,v,W,H}=L;for(const s of [-1,1]){let left_=[[0,0],[W,0],[W,H],[0,H]];const put=(p,a)=>{if(!a?.c||a.o<.02||p.length<3)return;g.save();g.beginPath();p.forEach(([x,y],n)=>g[n?'lineTo':'moveTo'](u+s*x,v+y));g.clip();ink(g,s,a);g.restore()};
      for(const a of sheets){if(a.side!==s||a.wait>0||a.mode==='peek')continue;const f=fold(a),far=f?p=>p[0]*f.na+p[1]*f.nb-f.c:()=>-1;put(half(left_,p=>-far(p)),a.front);if(!f){left_=[];break}
        const over=f.R*Math.sin(Math.min(PI/2,Math.max(0,far([W,0]),far([W,H]))/f.R));left_=half(left_,p=>far(p)-over)}put(left_,flat[s])}
  }
  const half=(p,f)=>{const out=[];for(let n=0;n<p.length;n++){const a=p[n],b=p[(n+1)%p.length],x=f(a),y=f(b);if(x>=0)out.push(a);if(x>=0!==y>=0){const k=x/(x-y);out.push([mix(a[0],b[0],k),mix(a[1],b[1],k)])}}return out};
  function roll(g,s,z){
    const f=fold(s);if(!f)return;const {W,H,u,v}=L,K=C(),n=S.night,{na,nb,c,R}=f,cam=W*6.2,mid=v+H/2,far=p=>p[0]*na+p[1]*nb-c,page=[[0,0],[W,0],[W,H],[0,H]],N=2*Math.max(8,Math.min(20,Math.round(R*.3))),end=Math.max(...page.map(far)),to=PI*R;
    const place=(p,t)=>{const o=t<=0?0:t<to?R*Math.sin(t/R)-t:to-2*t,up=t<=0?0:t<to?R*(1-Math.cos(t/R)):2*R,k=cam/(cam-up);return[u+s.side*(p[0]+na*o)*k,mid+(v+p[1]+nb*o-mid)*k]};
    const path=q=>{q.forEach(([x,y],n)=>g[n?'lineTo':'moveTo'](x,y));g.closePath()},strips=[];for(let j=0;j<N;j++){const a=to*j/N,b=to*(j+1)/N;if(a>end)break;const p=half(half(page,q=>far(q)-a),q=>b-far(q));if(p.length>2)strips.push([j,p,p.map(q=>place(q,clamp(far(q),a,b))),a,b])}
    const back=end>to?half(page,q=>far(q)-to):[],flat=back.map(q=>place(q,far(q))),o=s.side,lean=o*na*LIGHT[0]+nb*LIGHT[1],ax=o*na,ay=nb,at=(t,lie=t)=>{const p=place([na*(c+t),nb*(c+t)],lie);return p[0]*ax+p[1]*ay};
    /** A shade across the bend: lines of the same height run along the fold, so one run of colours is exact for all of it. */
    const across=(t0,t1,m,tint,lie)=>{const p0=at(t0,lie),p1=at(t1,lie),G=g.createLinearGradient(ax*p0,ay*p0,ax*p1,ay*p1);for(let j=0;j<=m;j++){const t=mix(t0,t1,j/m);G.addColorStop(clamp((at(t,lie)-p0)/((p1-p0)||1)),tint(t,j/m))}return G};
    // Below the bend it is dark, whatever side the light comes from
    const pit=half(page,q=>far(q)-R*.5);if(pit.length>2){const d=clamp(R/16)*(n?.7:.42),run=[1,.95,.80,.52,.30,.16,.07,.02,0];g.fillStyle=across(R*.5,R*2.8,8,(t,k)=>blend(K.shade,'#000000',.35,d*run[Math.round(k*8)]),0);g.beginPath();path(pit.map(p=>place(p,0)));g.fill()}
    // The shadow it throws on the pages: soft and far when it is high, close when it lands
    g.save();g.shadowColor=blend(K.shade,'#000000',.45,n?.8:.55);g.shadowBlur=(4+R*.62)*z;g.shadowOffsetX=g.shadowOffsetY=(1+R*.40)*z;g.fillStyle=K.paper;g.beginPath();for(const [j,,q] of strips)if(j>=N*.32)path(q);if(flat.length>2)path(flat);g.fill();g.restore();
    // How much light the paper gets, by how far it has turned over; where it leaves the page it still has the light of the page
    const tone=k=>{const e=k<PI*.47?-Math.sin(k)*lean+Math.cos(k)*LIGHT[2]:Math.sin(k)*lean-Math.cos(k)*LIGHT[2],i=e/LIGHT[2],up=n?.13*Math.sin(k):0,on=clamp(k/.5);return i>1?blend(K.paper,K.shine,clamp((i-1)*(n?.7:1.4)+up),on):blend(blendHex(K.paper,K.shine,up),K.shade,(1-Math.max(-.2,i))*(n?.62:.60),on)};
    const edge=list=>{g.beginPath();for(const [p,q] of list)for(let j=0;j<p.length;j++){const a=p[j],b=p[(j+1)%p.length],on=(j,e)=>Math.abs(a[j]-e)<.01&&Math.abs(b[j]-e)<.01;if(on(0,W)||on(1,0)||on(1,H)){g.moveTo(...q[j]);g.lineTo(...q[(j+1)%q.length])}}};
    g.lineJoin='round';for(const over of [false,true]){
      const part=strips.filter(a=>a[0]>=N/2===over);if(!part.length)break;const t0=over?to/2:0,t1=over?to:to/2;g.fillStyle=g.strokeStyle=across(t0,t1,14,t=>tone(t/R));g.beginPath();for(const [,,q] of part)path(q);g.fill();if(over){g.lineWidth=1.7;g.stroke()}
      if(!over&&o>0&&S.line&&na>.05&&rule>.02){g.beginPath();for(const [,p,,a,b] of part)for(let y=S.line.first;y<S.line.last;y+=S.line.step){const x=(c+a-y*nb)/na,e=(c+b-y*nb)/na;if(e>S.line.from&&x<S.line.to){g.moveTo(...place([clamp(x,S.line.from,S.line.to),y],a));g.lineTo(...place([clamp(e,S.line.from,S.line.to),y],b))}}g.strokeStyle=blend(K.line,K.line,0,.26*rule);g.lineWidth=1;g.stroke()}
      // The words bend with it: each strip carries its part of the page, squeezed as much as the paper there leans
      const page_=over?s.back:s.front,m=over?-o:o;if(page_?.c&&page_.o>.02)for(const [,,,a,b] of part){
        const p=half(half(page,q=>far(q)-a+.1),q=>b+.1-far(q));if(p.length<3)continue;const x=t=>R*Math.sin(t/R)-t,S=(x(b)-x(a))/((b-a)||1),O=x(a)-S*(a+c),k=cam/(cam-R*(1-Math.cos((a+b)/2/R))),A=o*k*(1+na*na*S)*m,B=k*na*nb*S*m,D=o*k*na*nb*S,E=k*(1+nb*nb*S);
        g.save();g.beginPath();path(p.map(q=>place(q,clamp(far(q),a-.1,b+.1))));g.clip();g.transform(A,B,D,E,u+o*k*na*O-A*u-D*v,mid+k*(v-mid+nb*O)-B*u-E*v);ink(g,m,page_);g.restore()}
      // The cut edge of the paper: it is thick enough to catch the light
      edge(part.filter(a=>a[0]>N*.12).map(a=>[a[1],a[2]]));g.lineWidth=1.2;g.strokeStyle=over?blend(K.shade,K.shade,0,n?.5:.26):blend(K.shine,K.shine,0,n?.22:.6);g.stroke()}
    if(flat.length>2){
      // Its other side is the page that will lie there, so nothing jumps when it lands.
      g.save();g.beginPath();path(flat);g.fillStyle=K.paper;g.fill();g.clip();const k=cam/(cam-2*R),q=2*c+to,A=2*na*na-1,B=2*o*na*nb,lay=()=>{g.save();g.transform(k,0,0,k,u-u*k,mid-mid*k);g.transform(A,B,-B,A,u+o*na*q-A*u+B*v,v+nb*q-B*u-A*v)};lay();if(L.tall)g.transform(0,1,1,0,0,0);g.drawImage(still,0,0,w,h);if(L.tall)g.transform(0,1,1,0,0,0);if(o<0)ruled(g,1);g.restore();
      const low=clamp(R/(W*.05)),run=[1,.86,.6,.34,.14,.04,0];g.fillStyle=across(to,to+R*2.8,6,(t,j)=>blend(K.paper,K.shade,.05*low*j,run[Math.round(j*6)]));g.fillRect(u-W*1.4,v-H*.4,W*2.8,H*1.8);if(s.back?.c&&s.back.o>.02){lay();ink(g,-o,s.back);g.restore()}g.restore();
      edge([[back,flat]]);g.lineWidth=1;g.strokeStyle=blend(K.shade,K.shade,0,n?.6:.30);g.stroke()}
  }
  // ---- the ribbon: out of the head of the spine, down the fold, its end free on the desk
  const spine=y=>L.u+8.5+3.4*Math.sin((y-L.v)/L.H*3.6+.5),REST=n=>{const a=n/13;return[spine(L.v+L.H+3)+a*a*74+4*Math.sin(a*5),L.v+L.H+3+72*(L.V-L.v-L.H-14)/64*Math.sin(a*1.35)*.86]};
  function silk(g){
    const K=C(),{u,v,H}=L,b=5.6,paint=(p,o)=>{const l=[],e=[];p.forEach(([x,y],n)=>{const a=p[Math.max(0,n-1)],c=p[Math.min(p.length-1,n+1)],d=Math.hypot(c[0]-a[0],c[1]-a[1])||1,X=-(c[1]-a[1])/d*b,Y=(c[0]-a[0])/d*b;l.push([x+X,y+Y]);e.push([x-X,y-Y])});g.beginPath();l.forEach((q,n)=>g[n?'lineTo':'moveTo'](q[0]+o,q[1]+o));const t=p.at(-1),f=p.at(-3);g.lineTo(mix(t[0],f[0],.55)+o,mix(t[1],f[1],.55)+o);e.reverse().forEach(q=>g.lineTo(q[0]+o,q[1]+o));g.closePath();return[l,e]};
    const down=[],M=30;for(let n=0;n<=M;n++){const y=v-3+(H+6)*n/M;down.push([spine(y),y])}const all=[...down,...ribbon.map(a=>[a.x,a.y])];
    g.save();g.save();g.shadowColor=blend(K.shade,'#000000',.4,S.night?.75:.50);g.shadowBlur=6*g.getTransform().a;g.shadowOffsetX=2.6*g.getTransform().a;g.shadowOffsetY=2.6*g.getTransform().a;g.fillStyle=K.ribbon[2];paint(all,0);g.fill();g.restore();
    paint(all,0);g.clip();for(let n=0;n<all.length-1;n++){const a=all[n],c=all[n+1],d=Math.hypot(c[0]-a[0],c[1]-a[1])||1,ex=(c[0]-a[0])/d,ey=(c[1]-a[1])/d,m=[(a[0]+c[0])/2,(a[1]+c[1])/2],q=g.createLinearGradient(m[0]-ey*b,m[1]+ex*b,m[0]+ey*b,m[1]-ex*b),lit=clamp(.30+.55*Math.abs(ex-.35)+(n<M?.26*Math.sin(n*.42+1):.10*Math.sin(n*1.1)));q.addColorStop(0,K.ribbon[2]);q.addColorStop(.09,K.ribbon[0]);q.addColorStop(.36,blend(K.ribbon[0],K.ribbon[1],lit));q.addColorStop(.72,blend(K.ribbon[0],K.ribbon[1],lit*.35));q.addColorStop(.92,K.ribbon[0]);q.addColorStop(1,K.ribbon[2]);g.strokeStyle=q;g.lineWidth=b*2+2;g.lineCap='butt';g.beginPath();g.moveTo(a[0]-ex*.8,a[1]-ey*.8);g.lineTo(c[0]+ex*.8,c[1]+ey*.8);g.stroke();
      g.strokeStyle='rgba(60,8,2,.13)';g.lineWidth=.8;g.beginPath();for(let k=0;k<d;k+=2.6){const x=a[0]+ex*k,y=a[1]+ey*k;g.moveTo(x-ey*b,y+ex*b);g.lineTo(x+ey*b,y-ex*b)}g.stroke()}
    // Where it bends over the edge of the pages it is darker for a moment.
    const e=g.createLinearGradient(0,v+H-10,0,v+H+12);e.addColorStop(0,'rgba(0,0,0,0)');e.addColorStop(.5,'rgba(40,5,0,.34)');e.addColorStop(1,'rgba(0,0,0,0)');g.fillStyle=e;g.fillRect(u-14,v+H-10,60,22);g.restore();
  }
  // ---- the pencil: six sides, so it rocks and comes to rest on one of them
  function pencil(g){
    const p=L.pen,K=C();if(!p)return;const R=8.6,len=p.long,cone=38,fer=22,rub=15;g.save();g.translate(p.u+pen.x,p.v);g.rotate(.105);g.translate(0,-len/2);
    if(!pencil.dark||pencil.key!==key){pencil.key=key;const c=pencil.dark=document.createElement('canvas'),z=2;c.width=100*z;c.height=(len+80)*z;const q=c.getContext('2d');q.scale(z,z);q.translate(50,40);for(const [o,d,f] of [[S.night?.55:.30,7,5],[S.night?.6:.34,2.6,1.6]]){q.filter=`blur(${f*z}px)`;q.fillStyle=blend(S.night?'#000000':'#3d1c10',S.night?'#000000':'#3d1c10',0,o);q.beginPath();q.moveTo(d,d);q.lineTo(d+R,d+cone);q.lineTo(d+R,d+len);q.lineTo(d-R,d+len);q.lineTo(d-R,d+cone);q.closePath();q.fill()}}g.drawImage(pencil.dark,-50,-40,100,len+80);
    const top=len-fer-rub,faces=[];for(let n=0;n<6;n++){const a=pen.a+n*PI/3,m=a+PI/6;if(Math.cos(m)>.02)faces.push([n,Math.sin(a)*R,Math.sin(a+PI/3)*R,clamp((-.52*Math.sin(m)+.85*Math.cos(m)))])}
    for(const [n,a,b,i] of faces){const x0=Math.min(a,b),x1=Math.max(a,b);let q=g.createLinearGradient(x0,0,x1,0);q.addColorStop(0,blend(K.lacquer[0],K.lacquer[1],i*.94));q.addColorStop(.5,blend(K.lacquer[0],K.lacquer[1],i));q.addColorStop(1,blend(K.lacquer[0],K.lacquer[1],i*.86));g.fillStyle=q;g.beginPath();g.moveTo(x0-.3,cone+7);g.quadraticCurveTo((x0+x1)/2,cone-7,x1+.3,cone+7);g.lineTo(x1+.3,top+1);g.lineTo(x0-.3,top+1);g.closePath();g.fill();
      if(i>.8){g.fillStyle=blend('#ffffff','#ffffff',0,(i-.8)*2.4*(S.night?.5:1));g.fillRect(mix(x0,x1,.30),cone+12,Math.max(.8,(x1-x0)*.16),top-cone-22)}
      if(n===0){g.save();g.beginPath();g.rect(x0,cone+20,x1-x0,top);g.clip();g.fillStyle=blend('#7a3d08','#7a3d08',0,.75);const m=(x0+x1)/2,k=(x1-x0)/R;for(let j=0;j<3;j++){g.save();g.translate(m,top-34-j*11);g.scale(k,1);g.beginPath();for(let e=0;e<10;e++){const t=e*PI/5,q=e%2?1.3:3;g[e?'lineTo':'moveTo'](Math.sin(t)*q,Math.cos(t)*q)}g.fill();g.restore()}g.fillRect(m-.6*k,top-150,1.2*k,96);g.restore()}}
    // Cedar, then lead
    let q=g.createLinearGradient(-R,0,R,0);q.addColorStop(0,'#c99a63');q.addColorStop(.3,'#f7dcb2');q.addColorStop(.62,'#dfb27c');q.addColorStop(1,'#93622f');g.fillStyle=q;g.beginPath();g.moveTo(0,0);g.lineTo(R*.99,cone+7);for(const [,a,b] of [...faces].sort((p,q)=>q[1]+q[2]-p[1]-p[2])){const x0=Math.min(a,b),x1=Math.max(a,b);g.lineTo(x1,cone+7);g.quadraticCurveTo((x0+x1)/2,cone-7,x0,cone+7)}g.closePath();g.fill();if(S.night){g.fillStyle='#1a0c0459';g.fill()}
    q=g.createLinearGradient(-3,0,3,0);q.addColorStop(0,'#5a5d63');q.addColorStop(.4,'#8e939b');q.addColorStop(1,'#26282c');g.fillStyle=q;g.beginPath();g.moveTo(-.5,1.2);g.quadraticCurveTo(0,-.6,.5,1.2);g.lineTo(R*.27,12);g.quadraticCurveTo(0,14.2,-R*.27,12);g.closePath();g.fill();
    q=g.createLinearGradient(-R,0,R,0);for(const [p,c] of [[0,'#7d5a1e'],[.2,'#f8e3a0'],[.36,'#cf9f42'],[.7,'#a87625'],[.9,'#e0b75a'],[1,'#6b4814']])q.addColorStop(p,c);g.fillStyle=q;rect(g,-R-.4,top,R*2+.8,fer,1.5);g.fill();g.fillStyle='rgba(60,34,4,.40)';for(const y of [4,8,14,18])g.fillRect(-R-.4,top+y,R*2+.8,1.2);g.fillStyle='rgba(255,246,214,.5)';for(const y of [5.2,9.2,15.2,19.2])g.fillRect(-R-.4,top+y,R*2+.8,.8);
    q=g.createLinearGradient(-R,0,R,0);q.addColorStop(0,'#c9645a');q.addColorStop(.3,'#ffb3a4');q.addColorStop(1,'#a8443b');g.fillStyle=q;rect(g,-R+.6,top+fer,R*2-1.2,rub,[0,0,6,6]);g.fill();if(S.night){g.fillStyle='#0a040059';rect(g,-R-.4,top,R*2+.8,fer+rub,[0,0,6,6]);g.fill()}g.restore();
  }
  // ---- the marks on the edge: paper flags that come out from between the pages
  function flag(g,m){
    if(m.out<.01)return;const {u,v,W,most,rim,tab,long,pitch,first}=L,s=m.side,e=W+2.5+(most-2.5)*(s<0?left:1-left)-1,far=W+most+rim+tab-4,x=mix(e,far,m.out)+m.push,y=v+first+m.slot*pitch,q=5,K=C();
    const shape=o=>{g.beginPath();g.moveTo(u+s*e+o,y+o);g.lineTo(u+s*(x-q)+o,y+o);g.quadraticCurveTo(u+s*x+o,y+o,u+s*x+o,y+q+o);g.lineTo(u+s*x+o,y+long-q+o);g.quadraticCurveTo(u+s*x+o,y+long+o,u+s*(x-q)+o,y+long+o);g.lineTo(u+s*e+o,y+long+o);g.closePath()};
    for(const [o,a] of [[4,.09],[2.6,.12],[1.3,.16]]){g.fillStyle=blend(S.night?'#000000':'#3d1c10',S.night?'#000000':'#3d1c10',0,S.night?a*2:a);shape(o);g.fill()}shape(0);const c=S.night?blend(m.colour,'#1a1f2b',.62):blend(m.colour,'#ffffff',.42);g.fillStyle=c;g.fill();
    let t=g.createLinearGradient(u+s*e,0,u+s*(e+17),0);t.addColorStop(0,blend(K.shade,'#000000',.3,.42));t.addColorStop(.5,blend(K.shade,'#000000',.3,.10));t.addColorStop(1,blend(K.shade,'#000000',.3,0));g.fillStyle=t;g.fill();g.strokeStyle=S.night?'rgba(255,255,255,.16)':'rgba(255,255,255,.75)';g.lineWidth=1;g.beginPath();g.moveTo(u+s*(e+3),y+.8);g.lineTo(u+s*(x-q),y+.8);g.stroke();
  }
  // ---- movement
  const own=(x,y)=>L.tall?[y*h,x*w]:[x*w,y*h],rested=()=>ribbon.forEach((a,n)=>{[a.x,a.y]=REST(n);a.vx=a.vy=0});
  const sheet=(side,mode,more={})=>{const s={side,mode,a:L.W,b:L.H,va:0,vb:0,u:0,uv:0,r:18,wait:0,quick:1,rise:L.tall?4:.14*Math.min(L.W,L.H),lift:0,...more};sheets.push(s);calm=false;return s};
  function fly(s,dt){
    if((s.wait-=dt)>0)return true;const {W,H}=L;let ta=W,tb=H,k=70,c=9,R=W*.05;
    if(s.mode==='hand'){ta=hand[0];tb=hand[1];k=520;c=40;R=W*mix(.06,.15,smooth((W-s.a)/W))}
    else if(s.mode==='peek'){const f=s.lift+(s.air>0?12:0);s.air-=dt;ta=W-f;tb=H-f*.86;k=s.air>-1?18:70;c=s.air>-1?6:9.5;R=5+f*.085}
    else if(s.mode==='go'||s.mode==='back'){const to=+(s.mode==='go'),f=s.quick;s.uv+=((to-s.u)*32*f*f-s.uv*8.4*f)*dt;s.u+=s.uv*dt;const m=s.u>1?2-s.u:Math.abs(s.u);ta=W*Math.cos(PI*m);tb=H-s.rise*Math.sin(PI*m);k=560;c=42;R=W*mix(.055,.165,Math.pow(Math.sin(PI*clamp(m)),.8));
      if(s.mode==='go'){if(!s.halved&&s.u>.6){s.halved=true;s.half?.()}if(!s.landed&&s.u>.955){s.landed=true;pen.v=clamp(pen.v-s.side*5,-6,6);for(const a of ribbon)a.vx-=s.side*(18+10*r());s.land?.()}   // A sheet that lands moves the air: the pencil rolls on by a side, the ribbon stirs.
     }}
    s.va+=((ta-s.a)*k-s.va*c)*dt;s.vb+=((tb-s.b)*k-s.vb*c)*dt;s.a+=s.va*dt;s.b+=s.vb*dt;s.r+=(R-s.r)*(1-Math.exp(-dt*11));
    // The paper is as long as it is: the corner stays within reach of the sewing.
    for(const [y,m] of [[H,W],[0,Math.hypot(W,H)]]){const d=Math.hypot(s.a,s.b-y);if(d>m){s.a*=m/d;s.b=y+(s.b-y)*m/d}}
    const near=Math.abs(ta-s.a)+Math.abs(tb-s.b)<.6&&Math.abs(s.va)+Math.abs(s.vb)<6;s.still=s.mode==='peek'&&near&&!(s.air>0)&&Math.abs(R-s.r)<.3;if(s.mode==='go'&&near&&Math.abs(1-s.u)<.004&&Math.abs(s.uv)<.03)return false;if((s.mode==='back'&&s.u<.004||s.mode==='peek'&&!s.lift)&&near)return false;return true;
  }
  const it={
    /** Turns to a later (1) or an earlier day (-1). half: the old side is free, land: the last sheet lies. */
    turn(dir,n=1,{half,land,was=null,next={}}={}){
      if(!L){half?.();land?.();return}if(sheets.some(s=>s.mode!=='peek'&&s.side!==dir))it.words();else if(was)flat={...was};const held=sheets.find(s=>s.mode==='hand'&&s.side===dir);for(let j=sheets.length;j--;)if(sheets[j].mode==='peek')sheets.splice(j,1);
      if(held){hand=null;held.mode='go';held.u=clamp(Math.acos(clamp(held.a/L.W,-1,1))/PI,0,.97);held.uv=clamp(-held.va/(PI*L.W)*1.1,.3,2.2);held.rise=clamp(L.H-held.b,0,L.H*.5);held.half=half;held.land=land;held.back=next[-dir];flat[dir]=next[dir];return}
      while(sheets.length>6)sheets.shift().land?.();const top=flat[dir];flat[dir]=null;for(let j=0;j<n;j++)sheet(dir,'go',{front:j?null:top,...(j===n-1?{back:next[-dir],under:next[dir]}:{}),wait:j*.085,quick:n>1?1.12:1,rise:L.tall?4:(.09+.06*r())*Math.min(L.W,L.H),half:j===n-1?half:null,land:j===n-1?land:null});
    },
    /** Takes all words off the paper: the page shows its own again. */
    words(){flat={};for(const s of sheets)s.front=s.back=s.under=null;calm=false},
    /** The corner lifts because somebody is near it. */
    peek(side,on){const s=sheets.find(s=>s.mode==='peek'&&s.side===side);if(s){s.lift=on?58:rest[side];s.air=0;s.still=false}calm=false},
    /** Which corners lie a little open, because there is a day on that side. */
    corners(back,on){rest[-1]=back?42:0;rest[1]=on?42:0;calm=false},
    grab(side,{was=null,next={}}={}){if(!L)return;const s=sheets.find(s=>s.mode==='peek'&&s.side===side)||sheet(side,'hand');s.mode='hand';if(was)flat={...was};s.front=flat[side];s.back=next[-side];flat[side]=next[side];hand=[L.W-34,L.H-30];calm=false},
    /** The hand moves: pixels of the card. */
    drag(x,y){if(!hand)return;const s=sheets.find(s=>s.mode==='hand'),[a,b]=L.tall?[y,x]:[x,y];if(s)hand=[clamp((a-L.u)*s.side,-L.W,L.W),clamp(b-L.v,-L.H*.3,L.H*1.25)]},
    /** Lets go. Answers whether the sheet would fall to the other side. */
    let(){const s=sheets.find(s=>s.mode==='hand');if(!s)return false;return s.va<-420&&s.a<L.W*.62||s.a<L.W*.12&&s.va<260},
    drop(){const s=sheets.find(s=>s.mode==='hand');hand=null;if(s){s.mode='back';s.u=clamp(Math.acos(clamp(s.a/L.W,-1,1))/PI);s.uv=0;s.rise=clamp(L.H-s.b,0,L.H*.5)}},
    /** The paper flags: only what changed slides. */
    flags(list){const now=new Set;for(const f of list){const k=f.side+'|'+f.slot;now.add(k);let m=marks.get(k);if(!m)marks.set(k,m={...f,out:0,v:0,push:0});else if(m.id!==f.id)m.out=Math.min(m.out,.12);Object.assign(m,f,{to:1})}for(const [k,m] of marks)if(!now.has(k))m.to=0;calm=false},
    hover(id){for(const m of marks.values())m.hot=m.id===id&&id!=null;calm=false},
    get flying(){return sheets.some(s=>s.mode==='go'||s.mode==='hand'||s.mode==='back')},get rolled(){return pen.a},
    point(x,y,on){
      if(!L)return;if(!on){last=null;return}const p=own(x,y);if(last){const dx=p[0]-last[0],dy=p[1]-last[1];for(const a of ribbon){const f=Math.exp(-((a.x-p[0])**2+(a.y-p[1])**2)/900);if(f>.03){a.vx+=clamp(dx,-30,30)*9*f;a.vy+=clamp(dy,-30,30)*7*f;calm=false}}
        if(L.pen){const c=Math.abs(p[0]-L.pen.u-pen.x+(p[1]-L.pen.v)*.105);if(c<22&&Math.abs(p[1]-L.pen.v)<L.pen.long/2){pen.v+=clamp(dx,-14,14)*.34*(1-c/22);calm=false}}}last=p},
    quiet:()=>calm&&was===S.night,
    step(dt,t,ww,hh){
      const e=S.zoom||1;ww=Math.round(ww/e);hh=Math.round(hh/e);if(ww!==w||hh!==h){w=ww;h=hh;L=lay(w,h);still=null;sheets.length=0;flat={};hand=null;if(!ribbon.length)for(let n=0;n<14;n++)ribbon.push({x:0,y:0,vx:0,vy:0});rested();calm=false}
      let busy=false;const m=Math.max(1,Math.ceil(dt/.0084)),d=dt/m;
      for(let n=sheets.length;n--;){const s_=sheets[n];let on=true;for(let k=0;k<m&&on&&dt;k++)on=fly(sheets[n],d);if(on&&s_.wait<=0&&s_.under!==undefined){flat[s_.side]=s_.under;delete s_.under}if(!on){if(s_.mode==='go')flat[-s_.side]=s_.back;if(s_.mode==='back')flat[s_.side]=s_.front;sheets.splice(n,1)}else if(!sheets[n].still)busy=true}
      // Words that came while the sheet was already on its way grow dark like ink. When nothing flies any more, the page takes over.
      for(const a of [flat[-1],flat[1],...sheets.flatMap(s=>[s.front,s.back,s.under])])if(a?.c&&a.o<1)a.o=Math.min(1,a.o+dt/.16);if(air!==(air=it.flying)&&!air)S.still?.();
      const goal=S.turned??.5;if(Math.abs(goal-left)>.002){if(!sheets.length){left=goal;still=null;busy=true}}
      // A breath of air from the window now and then
      draft-=dt;if(draft<0){draft=8+7*r();for(const s of sheets)if(s.mode==='peek')s.air=.9+.5*r();for(const a of ribbon)a.vx+=26+20*r();busy=true}
      for(const s of [-1,1]){const p=sheets.find(a=>a.mode==='peek'&&a.side===s);if(!rest[s]){if(p)p.lift=0}else if(!p&&!it.flying)sheet(s,'peek',{lift:rest[s],near:0})}
      ribbon.forEach((a,n)=>{const [x,y]=REST(n),free=n/13,k=mix(420,46,Math.sqrt(free)),p=ribbon[n-1],q=ribbon[n+1];for(let j=0;j<m;j++){let fx=(x-a.x)*k-a.vx*7.5,fy=(y-a.y)*k-a.vy*7.5;if(p){fx+=((p.x-REST(n-1)[0])-(a.x-x))*160;fy+=((p.y-REST(n-1)[1])-(a.y-y))*160}if(q){fx+=((q.x-REST(n+1)[0])-(a.x-x))*110;fy+=((q.y-REST(n+1)[1])-(a.y-y))*110}a.vx+=fx*d;a.vy+=fy*d;a.x+=a.vx*d;a.y+=a.vy*d}if(Math.abs(a.vx)+Math.abs(a.vy)>1.2||Math.abs(a.x-x)+Math.abs(a.y-y)>.3)busy=true});
      if(L.pen){const pull=()=>-Math.sin(6*(pen.a-PI/6))*9-Math.sign(pen.x)*clamp((Math.abs(pen.x)-14)/12)**3*60;for(let j=0;j<m;j++){pen.v+=(pull()-pen.v*3.2)*d;pen.a+=pen.v*d;pen.x=pen.a*8.6*.92}if(Math.abs(pen.v)>.04||Math.abs(pull())>.4)busy=true}
      for(const [k,m] of marks){m.v+=((m.to-m.out)*120-m.v*16)*dt;m.out=clamp(m.out+m.v*dt,0,1.08);m.push+=((m.hot?5:0)-m.push)*(1-Math.exp(-dt*14));if(!m.to&&m.out<.01)marks.delete(k);if(Math.abs(m.to-m.out)>.004||Math.abs(m.v)>.02||Math.abs((m.hot?5:0)-m.push)>.05)busy=true}
      const lines=it.flying?1:0;rule+=(lines-rule)*(1-Math.exp(-dt*18));if(Math.abs(lines-rule)>.02)busy=true;else rule=lines;
      calm=!busy;
    },
    paint(g){
      if(S.zoom>1)g.scale(S.zoom,S.zoom);const z=g.getTransform().a,k=[w,h,z,S.night].join();if(!still||k!==key){still=picture(z);key=k}was=S.night;g.drawImage(still,0,0,w,h);if(L.tall)g.transform(0,1,1,0,0,0);
      for(const m of marks.values())flag(g,m);ruled(g,rule);lying(g);silk(g);for(const s of sheets)if(s.wait<=0)roll(g,s,z);pencil(g);
    },
  };
  return it;
}
