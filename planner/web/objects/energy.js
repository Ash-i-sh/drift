import {TAU,mix,clamp,hex,rgb,blend,soft} from './draw.js';
/** The colours of the five moods, the same as on Today and in the year. */
export const MOODS=[['#6d86ad','#46608a'],['#9fa6d8','#7078b8'],['#f6cf7c','#dda245'],['#f59a7a','#dc6550'],['#f27394','#c93f6c']];
/** Four weeks as one band of silk: its colour is the mood, its height the energy. Where nothing was written it is thin and pale.
    S.days: 28 of {mood: 1..5 or null, energy: 1..5 or null}, the last is today. S.pick: the day held with the keys. S.box(w,h) -> {x,y,w,h} */
export function ribbon(S){
  const K=7,M=28*K,d=new Float32Array(M+1),v=new Float32Array(M+1),lift=new Float32Array(M+1),want=new Float32Array(M+1),there=new Float32Array(M+1),tone=Array.from({length:M+1},()=>[200,200,200]),pale=[196,201,208],under=document.createElement('canvas'),V=14,cloth=document.createElement('canvas'),weave=new ImageData(M,V);cloth.width=M;cloth.height=V;let B=null,W=0,H=0,hot=-1,last=null,key='',first=true;
  /** Days without a word lie between their neighbours. */
  const filled=(l,none)=>{const known=l.map((a,j)=>a==null?-1:j).filter(j=>j>=0);if(!known.length)return l.map(()=>none);return l.map((a,j)=>{if(a!=null)return a;const p=known.filter(k=>k<j).at(-1),q=known.find(k=>k>j);return p==null?l[q]:q==null?l[p]:mix(l[p],l[q],(j-p)/(q-p))})};
  /** Cloth has no corners: every day flows a little into the days beside it. */
  const flow=(l,x,wide)=>{let a=0,s=0;for(let j=Math.max(0,Math.floor(x-wide*3));j<=Math.min(27,Math.ceil(x+wide*3));j++){const e=Math.exp(-Math.pow((j-x)/wide,2)/2);a+=l[j]*e;s+=e}return a/(s||1)};
  function read(){
    const k=JSON.stringify(S.days);if(k===key)return;key=k;const e=filled(S.days.map(a=>a.energy),3),m=filled(S.days.map(a=>a.mood),null),has=S.days.map(a=>a.energy!=null||a.mood!=null?1:0),cols=MOODS.map(a=>hex(a[0])),rgbs=m[0]==null?null:m.map(a=>{const x=clamp(a-1,0,4),j=Math.min(3,x|0);return cols[j].map((c,i)=>mix(c,cols[j+1][i],x-j))});
    for(let n=0;n<=M;n++){const x=n/K-.5;want[n]=(flow(e,x,1.05)-3)/1.55;there[n]=flow(has,x,.42);tone[n]=rgbs?[0,1,2].map(i=>flow(rgbs.map(c=>c[i]),x,.55)):hex('#e0ab4a')}
  }
  const X=u=>B.x+u*B.w,mid=n=>B.y+B.h*.48-clamp(lift[n],-1.1,1.1)*B.h*.27+d[n];
  return{get hot(){return hot},day(x){return B?clamp(Math.floor((x*W-B.x)/B.w*28),0,27):-1},
    point(x,y,on){if(!B)return;const px=x*W,py=y*H;if(on&&last&&py>B.y-20&&py<B.y+B.h+20){const dy=clamp((py-last[1])*4,-60,60),dx=clamp((px-last[0])*1.4,-34,34);for(let n=0;n<=M;n++){const e=(X(n/M)-px)/42;if(Math.abs(e)<3){const f=Math.exp(-e*e);v[n]+=dy*f+dx*f*Math.sin(n*.16)*.8}}}last=on?[px,py]:null;hot=on&&py>B.y-12&&py<B.y+B.h+34&&px>=B.x&&px<=B.x+B.w?this.day(x):-1},
    step(dt,t,w,h){B=S.box?.(w,h)||{x:0,y:0,w,h};W=w;H=h;read();for(let n=0;n<=M;n++)lift[n]=first?want[n]:lift[n]+(want[n]-lift[n])*(1-Math.exp(-dt*4));first=false;
      for(let q=0;q<2;q++){for(let n=0;n<=M;n++){const a=d[Math.max(0,n-1)],b=d[Math.min(M,n+1)],u=n/M;v[n]+=((a+b-2*d[n])*1300-d[n]*22-v[n]*3.2+(20*Math.sin(u*9-t*1.05)+9*Math.sin(u*19-t*1.7+1))*(.30+.70*u))*dt/2}for(let n=0;n<=M;n++){d[n]=clamp(d[n]+v[n]*dt/2,-40,40)}}},
    paint(g,w,h,t){
      // The band stands on its edge and waves towards the eye and away from it, seen a little from above: where it climbs it leads away, where it falls it comes near.
      const wide=clamp(B.h*.150,13,26),T=[],L=[],end=M-Math.round(K*.55),lean=[],night=S.night;
      for(let n=0;n<=M;n++){const a=Math.max(0,n-3),b=Math.min(M,n+3),u=n/M,x=X(u),y=mid(n),half=wide*(there[n]*.34+.66),p=(mid(b)-mid(a))/(X(b/M)-X(a/M)||1),q=Math.atan(p*1.55)+.20*Math.sin(u*34-t*.55)+.13*Math.sin(u*61+t*.41+2);lean.push(q);T.push([x,y-half]);L.push([x,y+half])}
      const notch=wide*.52,band=(g,k=1,ox=0,oy=0)=>{const P=(p,x=0)=>[(p[0]+x+ox)*k,(p[1]+oy)*k];g.beginPath();g.moveTo(...P(T[0],-7));for(let n=2;n<end;n+=2)g.lineTo(...P(T[n]));g.lineTo(...P(T[M],7));g.lineTo((X(1)+7-notch+ox)*k,(mid(M)+oy)*k);g.lineTo(...P(L[M],7));for(let n=end-1;n>0;n-=2)g.lineTo(...P(L[n]));g.lineTo(...P(L[0],-7));g.lineTo((X(0)-7+notch+ox)*k,(mid(0)+oy)*k);g.closePath()};
      // its shadow on the card: drawn very small and laid down large, so that it is soft
      {const k=1/6,sw=Math.ceil(w*k),sh=Math.ceil(h*k);if(under.width!==sw||under.height!==sh){under.width=sw;under.height=sh}const s=under.getContext('2d');s.clearRect(0,0,sw,sh);s.filter='blur(1.3px)';s.fillStyle=night?'rgba(0,0,0,.55)':'rgba(74,52,84,.26)';band(s,k,5,wide*.62);s.fill();s.filter='none';g.imageSmoothingQuality='high';g.drawImage(under,0,0,sw/k,sh/k)}
      // the silk: every thread of it is lit by the way it looks. The light comes from the left, and a narrow shine lies where the cloth throws it back.
      const px=weave.data,dark=night?[.66,.50,.64]:[.86,.67,.70],full=night?.98:1.03;
      for(let n=0;n<M;n++){const q=(lean[n]+lean[n+1])/2,k=there[n],a=tone[n],b=tone[n+1],d=clamp(.54+.66*Math.sin(q+.22)),s=(.35+.65*k)*(night?.40:.60)*(Math.exp(-Math.pow((q-.36)/.24,2))+.30*Math.exp(-Math.pow((q+.42)/.13,2)));for(let j=0;j<V;j++){const v=(j+.5)/V,e=clamp(d+.15-.42*v*v),o=s*Math.exp(-Math.pow((v-.34)/.46,2)),r=(j*M+n)*4;for(let i=0;i<3;i++){const c=mix(pale[i],(a[i]+b[i])/2,.12+.88*k)*mix(dark[i],full,e);px[r+i]=c+(255-c)*o}px[r+3]=255}}
      cloth.getContext('2d').putImageData(weave,0,0);g.save();band(g);g.clip();g.imageSmoothingEnabled=true;
      for(let n=0;n<M;n++){const [x0,y0]=T[n],[x1,y1]=T[n+1],l=n?0:9,o=n<M-1?1.3:10;g.save();g.transform(1,(y1-y0)/(x1-x0),0,(L[n][1]-y0+2)/V,x0,y0-1);g.drawImage(cloth,n,0,1,V,-l,0,x1-x0+l+o,V);g.restore()}
      // threads, and a woven edge with its stitches on both sides
      const along=(k,c,z,dash)=>{g.strokeStyle=c;g.lineWidth=z;if(dash)g.setLineDash(dash);g.beginPath();for(let n=0;n<=M;n+=2)g[n?'lineTo':'moveTo'](mix(T[n][0],L[n][0],k)+(n?n===M?8:0:-8),mix(T[n][1],L[n][1],k));g.stroke();if(dash)g.setLineDash([])};g.lineJoin='round';g.lineCap='butt';
      for(let n=1;n<9;n++)along(.09+n*.091,n%2?'rgba(255,255,255,.085)':'rgba(70,26,70,.050)',1);along(.035,'rgba(255,255,255,.62)',1.6);along(.965,'rgba(70,24,66,.24)',1.8);along(.115,'rgba(255,255,255,.46)',1,[3.2,3.4]);along(.885,'rgba(255,255,255,.26)',1,[3.2,3.4]);g.restore();
      // the day under the hand, or today: one pearl
      const j=hot>=0?hot:S.pick>=0?S.pick:27,n=Math.min(end-2,Math.round((j+.5)*K)),x=X(n/M),y=mid(n),a=S.days[j],c=a.mood!=null?MOODS[a.mood-1]:['#ffffff','#b9c0c8'],R=clamp(wide*.44,8,12);if(hot>=0||S.pick>=0){g.strokeStyle=S.night?'rgba(255,255,255,.40)':'rgba(27,40,48,.32)';g.lineWidth=1.2;g.setLineDash([2,4]);g.beginPath();g.moveTo(x,y+wide+6);g.lineTo(x,B.y+B.h);g.stroke();g.setLineDash([])}
      soft(g,x+2,y+R*.9,R*1.4,R*.7,'#2a1820',.42);const q=g.createRadialGradient(x-R*.35,y-R*.4,R*.1,x,y,R*1.2);q.addColorStop(0,'#ffffff');q.addColorStop(.45,blend(c[0],'#ffffff',.42));q.addColorStop(1,c[1]);g.fillStyle=q;g.beginPath();g.arc(x,y,R,0,TAU);g.fill();g.strokeStyle='#ffffff';g.lineWidth=2;g.stroke()}};
}
