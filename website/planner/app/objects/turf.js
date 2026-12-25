// The ground of the year: a block cut out of a meadow, earth below and grass above, that goes through the seasons of the place from January to December.
import {PI,TAU,mix,clamp,smooth,seeded,rgb,hex,blend} from './draw.js';
export const OVER=30,SIDE=20;
const two=(a,b,k)=>[mix(a[0],b[0],k),mix(a[1],b[1],k),mix(a[2],b[2],k)],sheet=(w,h)=>{const c=document.createElement('canvas');c.width=Math.max(1,Math.ceil(w));c.height=Math.max(1,Math.ceil(h));return c};

// ---- the seasons. far, near: the ground; t: four tips of the grass, the last the brightest; w: what lies in it (frost, blossom, leaves), 0..1
const LOOKS={
  frost:{far:'#d3dccf',near:'#8fa58b',t:['#b7c8b0','#9fb399','#849b80','#f1f6f2'],w:[1,0,0]},
  cool:{far:'#c0d48c',near:'#7ca54b',t:['#aecb6d','#8eb453','#6f9a40','#cbe08d'],w:[0,.12,0]},
  spring:{far:'#c6e08d',near:'#79b148',t:['#b3da6d','#91c554','#70a73f','#d5ee99'],w:[0,1,0]},
  summer:{far:'#a6ca79',near:'#558d3b',t:['#8bbd55','#6ba345','#4c8434','#b3d374'],w:[0,.35,0]},
  autumn:{far:'#e2cd8d',near:'#ab8c40',t:['#d6bb5e','#bb9c47','#987d37','#eddb98'],w:[0,0,1]},
  dry:{far:'#e2d69a',near:'#a9a24e',t:['#d3c86d','#b6b056','#909344','#efe6ab'],w:[0,.10,.06]},
};
const NORTH='frost frost spring spring spring summer summer summer autumn autumn autumn frost'.split(' '),TROPIC='cool cool dry dry dry summer summer summer summer spring spring cool'.split(' ');
const parsed=Object.fromEntries(Object.entries(LOOKS).map(([k,l])=>[k,{far:hex(l.far),near:hex(l.near),t:l.t.map(hex),w:l.w}])),join=(a,b,k)=>({far:two(a.far,b.far,k),near:two(a.near,b.near,k),t:a.t.map((c,n)=>two(c,b.t[n],k)),w:two(a.w,b.w,k)});
const NIGHT=hex('#16334a'),dusk=l=>({far:two(l.far,NIGHT,.70),near:two(l.near,NIGHT,.74),t:l.t.map(c=>two(c,NIGHT,.66)),w:l.w.map(v=>v*.5)});
/** The meadow of each month at this latitude: frost and autumn leaves far from the equator, a dry and a green time near to it, half a year later in the south. */
export function seasons(lat=20,night=false){
  const l=Math.abs(lat),mild=smooth((l-20)/12),cold=smooth((l-32)/14);
  return Array.from({length:12},(_,j)=>{const m=lat<0?(j+6)%12:j,n=NORTH[m]==='frost'?join(parsed.cool,parsed.frost,cold):NORTH[m]==='autumn'?join(parsed.dry,parsed.autumn,cold):parsed[NORTH[m]],a=join(parsed[TROPIC[m]],n,mild);return night?dusk(a):a});
}
/** The latitude behind the height and the direction of the sun, for a day of the year from 0. The day tells how far north the sun stands; two places may fit, the length of the day says which. */
export function latitude({height,compass}={},day=0,length=null){
  if(!(Math.abs(height)<=90)||!isFinite(compass))return 20;const R=PI/180,dec=23.44*R*Math.sin(TAU*(day-80)/365.25),a=Math.sin(height*R),b=Math.cos(height*R)*Math.cos(compass*R),s=Math.hypot(a,b);if(s<.05)return 20;
  const mid=Math.atan2(a,b),d=Math.acos(clamp(Math.sin(dec)/s,-1,1)),fold=v=>Math.atan2(Math.sin(v),Math.cos(v)),both=[fold(mid+d),fold(mid-d)].filter(v=>Math.abs(v)<=PI/2+1e-6),long=v=>Math.acos(clamp(-Math.tan(v)*Math.tan(dec),-1,1))/PI*1440;if(!both.length)return 20;
  return(both.length>1&&length?both.sort((p,q)=>Math.abs(long(p)-length)-Math.abs(long(q)-length)):both)[0]/R;
}

/** Soft patches: value noise along the block. */
function patches(r){const G=Array.from({length:5},()=>Array.from({length:512},r));return(x,y)=>{const j=Math.floor(y),v=y-j,i=Math.floor(x),u=smooth(x-i),k=smooth(v),at=(a,b)=>G[((b%5)+5)%5][((a%512)+512)%512];return mix(mix(at(i,j),at(i+1,j),u),mix(at(i,j+1),at(i+1,j+1),u),k)}}
/** turf(width, depth of the grass, height of the earth, pixels, night, months) -> {c, W, D, soil}. months: twelve looks, or one for a month that fills the width. */
export function turf(W,D,soil,z,night,months){
  const c=sheet((W+80)*z,(OVER+D+soil+44)*z),g=c.getContext('2d'),r=seeded(5),top=OVER,front=OVER+D,x0=40,x1=40+W,in_=Math.min(38,W*.032),cloud=patches(r),P=night?{a:'#2f2734',b:'#17131f',l:'#40384a',s:'#5a5062',shade:'#02050d',root:'#7d7284'}:{a:'#6d472b',b:'#3b2415',l:'#96683f',s:'#cdb391',shade:'#2c3322',root:'#d9bf98'};g.scale(z,z);g.lineCap='round';
  // The season at each place along the block, ready in 64 steps.
  const STEPS=64,looks=Array.from({length:STEPS+1},(_,n)=>{if(months.length===1)return months[0];const m=clamp(n/STEPS*12-.5,0,11),j=Math.min(10,m|0);return join(months[j],months[j+1],m-j)}),far_=W/22,at=x=>looks[clamp(Math.round((x+(r()+r()-1)*far_-x0)/W*STEPS),0,STEPS)];   // One season runs into the next, blade by blade.
  // The shadow it throws on the card: wide and soft, and dark where it touches. Row by row, so that no step shows.
  for(const [y,ry,o] of [[front+soil+8,28,.24],[front+soil+3,15,.30],[front+soil,8,.40]]){const l=g.createLinearGradient(x0-22,0,x1+26,0),e=20/(W+48);for(const [a,k] of [[0,0],[e*.6,.22],[e*1.3,.66],[e*2.4,1],[1-e*2.8,1],[1-e*1.5,.62],[1-e*.7,.2],[1,0]])l.addColorStop(a,blend(P.shade,P.shade,0,k));g.fillStyle=l;const one=1/z;for(let v=-ry;v<ry;v+=one){g.globalAlpha=o*Math.pow(1-Math.pow(v/ry,2),2);g.fillRect(x0-22,y+v,W+48,one)}g.globalAlpha=1}
  // The earth, cut with a spade: dark where the roots are, paler below, with stones and fine roots.
  const low=[];for(let x=x0+7;x<x1-6;x+=9)low.push([x,front+soil-3+r()*4.4-1.6]);const cut=()=>{g.beginPath();g.moveTo(x0,front-2);g.quadraticCurveTo(x0+3,front+soil*.4,x0+1.5,front+soil-9);g.quadraticCurveTo(x0+2,front+soil-2,low[0][0],low[0][1]);for(const [x,y] of low)g.lineTo(x,y);g.quadraticCurveTo(x1-2,front+soil-2,x1-1.5,front+soil-9);g.quadraticCurveTo(x1-3,front+soil*.4,x1,front-2);g.closePath()};
  cut();const q=g.createLinearGradient(0,front,0,front+soil);q.addColorStop(0,P.b);q.addColorStop(.34,P.a);q.addColorStop(.72,P.l);q.addColorStop(1,P.a);g.fillStyle=q;g.fill();g.save();g.clip();
  for(let n=0;n<W*soil/9;n++){const v=Math.pow(r(),.9),x=x0+r()*W,y=front+v*soil,k=.7+1.9*r()*r()+v*.5,lit=cloud(x*.03,v*3)+(r()-.5)*.9;g.fillStyle=lit>.56?blend(P.a,P.s,.25+.4*r(),.5):blend(P.b,P.a,r()*.5,.55);g.fillRect(x,y,k*1.3,k*.85)}
  for(let n=0;n<W/9;n++){const x=x0+r()*W,y=front+2+r()*soil*.3,l=(.25+.65*r())*soil,s=(r()-.5)*13;g.strokeStyle=blend(P.root,P.a,.15+.45*r(),night?.30:.5);g.lineWidth=.5+.5*r();g.beginPath();g.moveTo(x,front);g.bezierCurveTo(x+s*.1,y+l*.3,x+s,y+l*.5,x+s*.7,y+l);if(r()<.6){g.moveTo(x+s*.45,y+l*.42);g.quadraticCurveTo(x+s*1.2,y+l*.5,x+s*1.6,y+l*.8)}g.stroke()}
  for(let n=0;n<W/30;n++){const k=1.6+4.4*r()*r(),x=x0+8+r()*(W-16),y=front+soil*(.34+.56*r()),a=(r()-.5)*.8,b=blend(P.s,night?'#6d6678':'#a89c8a',r());g.fillStyle=blend(P.b,P.b,0,.55);g.beginPath();g.ellipse(x+k*.35,y+k*.45,k*1.45,k*.95,a,0,TAU);g.fill();const s=g.createRadialGradient(x-k*.5,y-k*.5,0,x,y,k*1.5);s.addColorStop(0,night?'#9a93a8':'#fff6e2');s.addColorStop(.45,b);s.addColorStop(1,blend(P.a,P.b,.4));g.fillStyle=s;g.beginPath();g.ellipse(x,y,k*1.35,k*.88,a,0,TAU);g.fill()}
  // Light from the upper left, the dark under the grass, and the darker right end.
  const edge=g.createLinearGradient(x0,0,x1,0),w=26/W;edge.addColorStop(0,night?'#aeb8ff22':'#ffe9c65c');edge.addColorStop(w*.5,'#ffe9c600');edge.addColorStop(1-w*1.2,'#1a0c0400');edge.addColorStop(1,'#1a0c0480');g.fillStyle=edge;g.fillRect(x0,front,W,soil);const lip=g.createLinearGradient(0,front,0,front+soil*.42);lip.addColorStop(0,night?'#04060ed0':'#1d1008c8');lip.addColorStop(1,'#1d100800');g.fillStyle=lip;g.fillRect(x0,front,W,soil*.42);g.restore();
  // Crumbs that fell off when it was put down.
  for(let n=0;n<W/16;n++){const x=x0+6+r()*(W-12),k=.6+1.7*r()*r(),y=front+soil+1+r()*5;g.fillStyle=blend(P.b,P.l,r(),.9);g.beginPath();g.ellipse(x,y,k*1.2,k*.8,0,0,TAU);g.fill()}
  // The ground seen from above, paler where it is farther away, darker between the stems.
  g.beginPath();g.moveTo(x0+in_,top+4);for(let x=x0+in_;x<x1-in_;x+=14)g.lineTo(x,top+3+2.4*Math.sin(x*.031)+1.4*Math.sin(x*.083));g.quadraticCurveTo(x1-in_*.4,top+5,x1,front);g.lineTo(x0,front);g.quadraticCurveTo(x0+in_*.4,top+5,x0+in_,top+4);g.closePath();g.save();g.clip();
  const slice=W/STEPS;for(let n=0;n<=STEPS;n++){const l=looks[n],u=g.createLinearGradient(0,top,0,front);u.addColorStop(0,rgb(l.far,0));u.addColorStop(.17,rgb(l.far));u.addColorStop(.46,rgb(two(l.far,l.near,.62)));u.addColorStop(1,rgb(two(l.near,hex(P.shade),.16)));g.fillStyle=u;g.fillRect(x0+(n-.5)*slice-.5,top-4,slice+1,D+8)}g.restore();
  // The far edge: long fine grass against the light, in tufts.
  for(let n=0;n<W/.62;n++){const x=x0+in_*1.02+r()*(W-in_*2.04),l=at(x),m=cloud(x*.045+9,1.5),end=smooth(Math.min(x-x0-in_,x1-in_-x)/26),h=(4+16*m*m+7*r())*(.75+.25*D/60)*(.35+.65*end),k=(r()-.38)*h*.55;g.strokeStyle=rgb(two(l.far,l.t[r()*4|0],.25+.55*r()),.78);g.lineWidth=.7+.5*r();g.beginPath();const y=top+4+6*r();g.moveTo(x,y);g.quadraticCurveTo(x+k*.15,y-h*.62,x+k,y-h);g.stroke()}
  // The grass itself, from the back to the front, in patches of light and dark.
  const count=Math.round(W*D/11),all=Float32Array.from({length:count},r).sort(),dark=hex(night?'#06131c':'#23401d');for(const v of all){const y=top+3+v*(D+1),e=in_*Math.pow(1-v,1.4),x=x0+e+r()*(W-2*e),l=at(x),m=cloud(x*.021,v*2.2)+(r()-.5)*.55,h=(4+9*v)*(.65+.7*r()),lean=(r()-.40)*h*.95,tip=l.t[m>.72?3:m>.5?0:m>.3?1:2];
    g.strokeStyle=rgb(two(two(tip,dark,.30*clamp(.55-m)*(.4+v)),v<.4?l.far:l.near,v<.4?(.4-v)*1.25:.18*r()),.92);g.lineWidth=.8+.85*v;g.beginPath();g.moveTo(x,y);g.quadraticCurveTo(x+lean*.2,y-h*.6,x+lean,y-h);g.stroke()}
  // What lies in it: frost on the tips, small blossoms, fallen leaves.
  for(let n=0;n<W*D/90;n++){const v=Math.pow(r(),.8),y=top+4+v*(D-4),e=in_*Math.pow(1-v,1.4),x=x0+e+4+r()*(W-2*e-8),[ice,bloom,leaf]=at(x).w,k=(.55+.75*v),u=r();
    if(u<ice*.9){g.strokeStyle=night?'#cfdcf055':'#ffffffc4';g.lineWidth=.8*k;const h=3+5*v,b=(r()-.4)*4;g.beginPath();g.moveTo(x,y);g.quadraticCurveTo(x+b*.2,y-h*.6,x+b,y-h);g.stroke()}
    else if(cloud(x*.05+40,v*2+7)>.52&&u<ice+bloom*.40){const s=(1.1+1.1*r())*k,h=2+4*v;g.strokeStyle=night?'#2f5b4c':'#6f9f45';g.lineWidth=.6;g.beginPath();g.moveTo(x,y);g.lineTo(x,y-h);g.stroke();g.fillStyle=night?'#a9b6d6':['#ffffff','#fff8e2','#ffe985','#ffffff'][r()*4|0];for(let j=0;j<5;j++){const a=j*TAU/5+n;g.beginPath();g.ellipse(x+Math.cos(a)*s,y-h+Math.sin(a)*s*.7,s*.72,s*.5,a,0,TAU);g.fill()}g.fillStyle=night?'#c2a96a':'#e9a91f';g.beginPath();g.ellipse(x,y-h,s*.55,s*.42,0,0,TAU);g.fill()}
    else if(u>1-leaf*.34){const s=(1.9+2.3*r())*k,a=r()*TAU,f=['#c9571f','#e2992b','#a83a20','#d9b03c','#8d5a26'][r()*5|0];g.save();g.translate(x,y-1);g.scale(1,.62);g.rotate(a);g.fillStyle='#2a1c0c4d';g.beginPath();g.ellipse(s*.2,s*.5,s*1.2,s*.7,0,0,TAU);g.fill();g.fillStyle=night?blend(f,'#16334a',.6):f;g.beginPath();g.moveTo(-s*1.3,0);g.quadraticCurveTo(-s*.2,-s*1.05,s*1.3,0);g.quadraticCurveTo(-s*.2,s*1.05,-s*1.3,0);g.fill();g.strokeStyle=night?'#ffffff22':'#fff0c080';g.lineWidth=.4;g.beginPath();g.moveTo(-s*1.2,0);g.lineTo(s*1.1,0);g.stroke();g.restore()}}
  // Blades that hang over the edge, in front of the earth.
  for(let n=0;n<W/1.7;n++){const x=x0+r()*W,l=at(x),h=4+12*r()*(.6+.4*cloud(x*.06,3.3)),s=(r()-.5)*9,hang=r()<.62;g.strokeStyle=rgb(two(l.t[r()*4|0],l.near,.15+.4*r()));g.lineWidth=1+.7*r();g.beginPath();g.moveTo(x,front-3);if(hang)g.quadraticCurveTo(x+s*.6,front-5,x+s,front+h*.66);else g.quadraticCurveTo(x+s*.2,front-h*.6,x+s*.8,front-h);g.stroke()}
  return{c,W,D,soil};
}
/** Six tufts of longer grass for each month. They stand between the stems and sway with them: a column for a tuft, a row for a month. */
export function tufts(z,night,months){
  const w=74,h=66,k=z*1.15,c=sheet(w*6*k,h*12*k),g=c.getContext('2d');g.scale(k,k);
  months.forEach((l,m)=>{const r=seeded(91),C=l.t.map(c=>night?two(c,[120,190,170],.12):two(c,l.near,.12));for(let n=0;n<6;n++)for(let j=0;j<16;j++){const u=r()*2-1,s=(16+38*r())*(1-.5*u*u),x=n*w+w/2+u*13,X=x+u*13+(r()-.42)*15,b=1.1+.9*r(),y=(m+1)*h-3-5*u*u-3*r(),t=C[r()*4|0],q=g.createLinearGradient(0,y,0,y-s);q.addColorStop(0,rgb(two(C[2],t,.3),0));q.addColorStop(.30,rgb(two(C[2],t,.4),.75));q.addColorStop(1,rgb(t));g.fillStyle=q;g.beginPath();g.moveTo(x-b*.8,y);g.quadraticCurveTo(x-b*.9+u*3,y-s*.62,X,y-s);g.quadraticCurveTo(x+b*1.1+u*3,y-s*.55,x+b*.8,y);g.fill()}});
  return{c,w,h,k};
}
