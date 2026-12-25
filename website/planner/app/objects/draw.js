// What all things on the cards are drawn with.
export const PI=Math.PI,TAU=2*PI,mix=(a,b,k)=>a+(b-a)*k,clamp=(v,a=0,b=1)=>Math.max(a,Math.min(b,v)),smooth=v=>{v=clamp(v);return v*v*(3-2*v)};
export const seeded=s=>()=>{s=s+0x6D2B79F5|0;let t=Math.imul(s^s>>>15,1|s);t=t+Math.imul(t^t>>>7,61|t)^t;return((t^t>>>14)>>>0)/4294967296};
export const hex=c=>[1,3,5].map(n=>parseInt(c.slice(n,n+2),16)),rgb=(a,o=1)=>`rgba(${a.map(v=>Math.round(clamp(v,0,255))).join()},${o})`;
export const blend=(a,b,k,o=1)=>{a=hex(a);b=hex(b);return rgb(a.map((v,n)=>mix(v,b[n],k)),o)};
export const table=pts=>v=>{v=clamp(v);let n=1;while(n<pts.length-1&&v>pts[n][0])n++;const p=pts[Math.max(0,n-2)],a=pts[n-1],b=pts[n],q=pts[Math.min(pts.length-1,n+1)],t=(v-a[0])/(b[0]-a[0]||1),t2=t*t,t3=t2*t;return .5*((2*a[1])+(b[1]-p[1])*t+(2*p[1]-5*a[1]+4*b[1]-q[1])*t2+(3*a[1]-p[1]-3*b[1]+q[1])*t3)};
export const soft=(g,x,y,rx,ry,c,o)=>{g.save();g.translate(x,y);g.scale(1,ry/rx);const q=g.createRadialGradient(0,0,0,0,0,rx);q.addColorStop(0,blend(c,c,0,o));q.addColorStop(.55,blend(c,c,0,o*.42));q.addColorStop(1,blend(c,c,0,0));g.fillStyle=q;g.beginPath();g.arc(0,0,rx,0,TAU);g.fill();g.restore()};
export const outline=(g,cx,base,tall,half,n=44)=>{g.beginPath();for(let j=0;j<=n;j++){const v=j/n;g[j?'lineTo':'moveTo'](cx-half(v),base-v*tall)}for(let j=n;j>=0;j--){const v=j/n;g.lineTo(cx+half(v),base-v*tall)}g.closePath()};
export const blendHex=(a,b,k)=>{const x=hex(a),y=hex(b);return'#'+x.map((v,n)=>Math.round(mix(v,y[n],k)).toString(16).padStart(2,'0')).join('')};
