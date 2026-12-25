// A chest of oak with brass bands, open: what one writes stands in it. The heavy lid is lined with buttoned velvet and gives way to the hand; then the books and letters come up a little.
import {PI,TAU,mix,clamp,smooth,seeded,soft,blendHex} from './draw.js';
import {sheet,noise,cloudy,pixels} from './sill.js';
const fill=(g,c,path)=>{g.fillStyle=c;g.beginPath();path(g);g.fill()},stroke=(g,c,w,path)=>{g.strokeStyle=c;g.lineWidth=w;g.beginPath();path(g);g.stroke()},lin=(g,x0,y0,x1,y1,...c)=>{const q=g.createLinearGradient(x0,y0,x1,y1);c.forEach((a,n)=>q.addColorStop(n/(c.length-1),a));return q};
/** A sawn board, point by point: the year rings run out in long arches, between them fine fibres and pores. u runs along the board, both in pixels; s chooses another tree. */
export function wood(u,v,s,base){
  const slow=cloudy(u*.0065+s*3.1,v*.017+s*7.7,3)-.5,far=(u-90-60*Math.sin(s*2.4))*.115,rho=Math.hypot(v-24*Math.sin(s*1.7)+slow*30,far)*.112+s,ring=rho-Math.floor(rho),late=smooth((ring-.30)/.62)*(1-smooth((ring-.94)/.06)),fibre=noise(u*.016+s*3,v*1.15)-.5,fine=noise(u*.045+s,v*3.7)-.5,pore=noise(u*.085+s*7,v*2.7)>.86?.055:0,k=1.03-.098*late+.075*fibre+.05*fine-pore+slow*.10;
  return[base[0]*k,base[1]*k*(1-.025*late),base[2]*k*(1-.07*late)];
}
/** The end of a beam: rings around the heart, and small cracks towards it. */
export function heart(u,v,s,base){const x=u+18*Math.cos(s*2.1),y=v+26,w=cloudy(u*.03+s,v*.03,2)-.5,rho=Math.hypot(x,y)*.14+w*1.3,ring=rho-Math.floor(rho),late=smooth((ring-.35)/.55)*(1-smooth((ring-.93)/.07)),ray=noise(Math.atan2(y,x)*46+s,rho*.5)-.5,k=1-.15*late+.09*ray+.05*(noise(u*.9,v*.9)-.5);return[base[0]*k,base[1]*k,base[2]*k]}
/** Brass: warm in the middle of its light, brown at the edges, a little beaten. t: across the band 0..1. */
const brass=(t,u,v)=>{const l=.60+.62*Math.exp(-Math.pow((t-.30)/.20,2))-.34*smooth((t-.62)/.38)+.14*(noise(u*.35,v*.35)-.5)+.08*(noise(u*1.7,v*.4)-.5);return[Math.min(255,214*l+26*l*l),Math.min(255,164*l+22*l*l),Math.min(255,74*l+26*l*l*l)]};
const THREE=(a,b,k)=>[a[0]+(b[0]-a[0])*k,a[1]+(b[1]-a[1])*k,a[2]+(b[2]-a[2])*k],BANDS=[.125,.825],BW=.052;

/** The front: three boards, two bands with their nails, corners and a lock. */
function front(U,h,z){
  const oak=[196,138,82],c=pixels(U,h,z,(x,y)=>{
    const plank=y/(h/3),n=Math.min(2,plank|0),d=y-n*h/3,near=Math.min(d,h/3-d),seam=n<2&&d>h/6||n>0&&d<h/6?clamp(1-near/1.5):0,lip=n>0?clamp(1-Math.abs(d-2.2)/1.3):0,l=1.10-.24*y/h-.17*Math.pow(x/U,1.5)-seam*.55+lip*.10-.34*Math.exp(-y/(h*.045));
    for(const b of BANDS){const t=(x/U-b)/BW;if(t>0&&t<1){const q=brass(t,x,y),k=(1.04-.30*y/h)*(1-.18*x/U);return[q[0]*k,q[1]*k,q[2]*k,1]}if(t>=1&&t<1.35){const q=wood(x*1.1+n*210,y*1.1,n+2,oak),k=l*(.66+.34*smooth((t-1)/.35));return[q[0]*k,q[1]*k,q[2]*k,1]}}
    const q=wood(x*1.1+n*210,y*1.1,n+2,oak);return[q[0]*l,q[1]*l,q[2]*l,1]}),g=c.getContext('2d');g.scale(z,z);
  const nail=(x,y,r)=>{soft(g,x+r*.5,y+r*.7,r*1.7,r*1.5,'#2a1404',.6);const q=g.createRadialGradient(x-r*.35,y-r*.4,0,x,y,r);q.addColorStop(0,'#fff8d6');q.addColorStop(.45,'#dba943');q.addColorStop(1,'#7a4e12');fill(g,q,g=>g.arc(x,y,r,0,TAU))};
  for(const b of BANDS)for(const v of [.13,.38,.63,.88])nail((b+BW/2)*U,v*h,U*.0095);
  // The corners, in one piece of brass each.
  const s=U*.062;for(const e of [0,1])for(const o of [0,1]){g.save();g.translate(e*U,o*h);g.scale(e?-1:1,o?-1:1);fill(g,'#1e0f0466',g=>{g.moveTo(0,0);g.lineTo(s*1.1,0);g.quadraticCurveTo(s*.62,s*.62,0,s*1.1);g.closePath()});fill(g,lin(g,0,0,s,s,e||o?'#d6a746':'#fbe3a0','#c7923a','#8a5c1c'),g=>{g.moveTo(0,0);g.lineTo(s,0);g.quadraticCurveTo(s*.50,s*.50,0,s);g.closePath()});g.restore();nail(e?U-s*.30:s*.30,o?h-s*.30:s*.30,U*.0070)}
  // The lock.
  const x=U*.5,y=h*.36,a=U*.050,shape=(g,k=0)=>{g.moveTo(x-a-k,y-a*1.1-k);g.lineTo(x+a+k,y-a*1.1-k);g.lineTo(x+a+k,y+a*.5);g.quadraticCurveTo(x+a*.9+k,y+a*1.5,x,y+a*1.9+k);g.quadraticCurveTo(x-a*.9-k,y+a*1.5,x-a-k,y+a*.5);g.closePath()};soft(g,x+a*.3,y+a*.7,a*1.7,a*2,'#1c0c02',.75);fill(g,lin(g,x-a,y-a,x+a,y+a*1.6,'#fff0b4','#e0b04c','#b17f2c','#7d5216'),shape);stroke(g,'#fff6d0a0',1,g=>{g.moveTo(x-a+.8,y+a*.4);g.lineTo(x-a+.8,y-a*1.1+.8);g.lineTo(x+a-.8,y-a*1.1+.8)});for(const e of [-1,1])nail(x+e*a*.72,y-a*.80,U*.0055);soft(g,x+1,y+a*.32,a*.5,a*.75,'#5a3408',.6);fill(g,'#1c0d03',g=>{g.arc(x,y+a*.05,a*.25,0,TAU);g.moveTo(x-a*.09,y+a*.1);g.lineTo(x+a*.09,y+a*.1);g.lineTo(x+a*.17,y+a*.86);g.lineTo(x-a*.17,y+a*.86);g.closePath()});return c;
}
/** The lid from within: a frame of oak, and velvet with buttons that hold it down. Its hinges are at the foot. */
function inside(U,h,z){
  const rim=U*.036,oak=[206,148,92],velvet=[[14,52,50],[32,104,96],[112,186,170]],pw=U*.118,ph=h*.40,c=pixels(U,h,z,(x,y)=>{
    const e=Math.min(x,U-x,y);if(e<rim){const up=y<rim&&y<=Math.min(x,U-x),q=up?wood(x*1.1+700,y*1.4,8,oak):wood(y*1.1+300,(x<U/2?x:U-x)*1.4,9,oak),t=e/rim,l=(up?1.02:x<U/2?.86:.98)+.16*Math.exp(-Math.pow((t-.12)/.12,2))-.36*smooth((t-.72)/.28);
      for(const b of BANDS){const k=(x/U-b)/BW;if(up&&k>0&&k<1){const m=brass(k,x,y);return[m[0],m[1],m[2],1]}}return[q[0]*l,q[1]*l,q[2]*l,1]}
    // Diamonds between the buttons: each swells, and the light finds its upper left side.
    const p=(x-U/2)/pw,o=(y-rim)/ph,a=p+o,b=p-o,f=k=>k-Math.floor(k),fa=f(a),fb=f(b),fold=Math.min(fa,1-fa,fb,1-fb),puff=smooth(fold/.42),dx=(fa<.5?1:-1)*(1-smooth(Math.min(fa,1-fa)/.5))+(fb<.5?1:-1)*(1-smooth(Math.min(fb,1-fb)/.5)),dy=(fa<.5?1:-1)*(1-smooth(Math.min(fa,1-fa)/.5))-(fb<.5?1:-1)*(1-smooth(Math.min(fb,1-fb)/.5));
    const deep=(y-rim)/(h-rim),side=Math.min(1,(e-rim)/(U*.055)),dome=.40+.60*Math.sin(clamp(deep*1.15+.10)*PI*.60),nap=noise(x*2.1,y*2.1)*.10+noise(x*.12+4,y*.12)*.16-.13;let l=clamp((.30+.36*puff-dx*.13-dy*.20+nap)*dome*(.55+.45*smooth(side)));const v=l<.5?THREE(velvet[0],velvet[1],l*2):THREE(velvet[1],velvet[2],(l-.5)*2);return[...v,1]}),g=c.getContext('2d');g.scale(z,z);
  for(let j=0;j<4;j++)for(let i=-9;i<=9;i++){if((i+j)%2)continue;const x=U/2+i*pw/2,y=rim+j*ph/2;if(x<rim*1.7||x>U-rim*1.7||y<rim*1.5||y>h-4)continue;const r=U*.0075;soft(g,x+r*.3,y+r*.5,r*2.6,r*2.4,'#041a18',.75);const q=g.createRadialGradient(x-r*.4,y-r*.4,0,x,y,r);q.addColorStop(0,'#fff3c4');q.addColorStop(.5,'#d3a03e');q.addColorStop(1,'#6f4610');fill(g,q,g=>g.arc(x,y,r,0,TAU))}
  return c;
}
/** What stands in it, each piece on a sheet of its own. */
const KEEP={
  /** A bound book: cloth, a rounded back, a label, the cut of its pages above. */
  book(g,w,h,c){const top=w*.13;fill(g,lin(g,0,0,w,0,'#d9ccb0','#fffaf0','#e4d8be'),g=>{g.moveTo(w*.08,top);g.lineTo(w*.16,0);g.lineTo(w*.98,0);g.lineTo(w*.92,top);g.closePath()});for(let n=1;n<5;n++)stroke(g,'#8f7c5866',.5,g=>{g.moveTo(w*(.08+.016*n),top-n*top/5);g.lineTo(w*(.92+.012*n),top-n*top/5)});
    fill(g,lin(g,0,0,w,0,blendHex(c,'#1a0d08',.30),blendHex(c,'#ffffff',.30),blendHex(c,'#1a0d08',.14),c,blendHex(c,'#1a0d08',.30)),g=>g.roundRect(0,top*.82,w,h,[w*.05,w*.03,0,0]));const r=seeded(c.charCodeAt(2)*7+c.charCodeAt(5));for(let n=0;n<w*h*.05;n++){g.fillStyle=r()<.5?'#ffffff14':'#00000016';g.fillRect(r()*w,top+r()*h,1.4,.7)}stroke(g,blendHex(c,'#1a0d08',.5)+'aa',1,g=>{g.moveTo(w*.15,top);g.lineTo(w*.15,h)});stroke(g,'#ffffff80',.9,g=>{g.moveTo(w*.03,top*.86);g.lineTo(w*.97,top*.86)});
    fill(g,'#2010064d',g=>g.roundRect(w*.31,top+w*.23,w*.52,w*.36,2));fill(g,lin(g,0,top,0,top+w*.6,'#fffaea','#efe2c4'),g=>g.roundRect(w*.30,top+w*.21,w*.52,w*.36,2));for(const [y,l] of [[.32,.34],[.42,.24]])stroke(g,'#6b5638',Math.max(.9,w*.022),g=>{g.moveTo(w*(.56-l/2),top+w*y);g.lineTo(w*(.56+l/2),top+w*y)})},
  /** Letters, tied with twine and sealed. */
  letters(g,w,h){for(let n=4;n--;){const x=n*w*.022-w*.02,y=n*-h*.035+h*.14,c=['#fffaf0','#f2e3c6','#e8eef4','#f7e8d4'][n];fill(g,'#3a240c40',g=>g.roundRect(x+1.6,y+1.4,w*.94,h,3));fill(g,lin(g,x,y,x+w,y+h,blendHex(c,'#ffffff',.4),c,blendHex(c,'#8a6a3a',.16)),g=>g.roundRect(x,y,w*.94,h,3))}
    const x=-w*.02,y=h*.14;stroke(g,'#a78f6680',1.1,g=>{g.moveTo(x+2,y+2);g.lineTo(x+w*.47,y+h*.37);g.lineTo(x+w*.92,y+2)});fill(g,'#6b4a1a14',g=>{g.moveTo(x+2,y+2);g.lineTo(x+w*.47,y+h*.37);g.lineTo(x+w*.92,y+2);g.closePath()});stroke(g,'#8a5a2a',w*.022,g=>{g.moveTo(x+w*.72,y-h*.10);g.lineTo(x+w*.72,h*1.2)});stroke(g,'#e2b57c',w*.010,g=>{g.moveTo(x+w*.715,y-h*.10);g.lineTo(x+w*.715,h*1.2)});
    const X=x+w*.47,Y=y+h*.34,R=w*.088;soft(g,X+R*.4,Y+R*.6,R*1.6,R*1.4,'#3a0c06',.6);const q=g.createRadialGradient(X-R*.4,Y-R*.4,0,X,Y,R*1.1);q.addColorStop(0,'#ff9a82');q.addColorStop(.5,'#cf3a2c');q.addColorStop(1,'#7c1712');fill(g,q,g=>{for(let n=0;n<=22;n++){const a=n/22*TAU,r=R*(1+.07*Math.sin(n*2.7));g[n?'lineTo':'moveTo'](X+Math.cos(a)*r,Y+Math.sin(a)*r)}});stroke(g,'#7c1712a0',1,g=>g.arc(X,Y,R*.62,0,TAU));stroke(g,'#ffd0c0',1,g=>g.arc(X,Y,R*.62,2.6,4.6))},
  /** A sheet rolled up, with a ribbon. */
  roll(g,w,h){fill(g,lin(g,0,0,w,0,'#d8c49c','#fffaea','#f4e7c8','#b79e72'),g=>{g.rect(0,w*.16,w,h);g.ellipse(w/2,w*.16,w/2,w*.16,0,PI,TAU)});fill(g,'#efe0bc',g=>g.ellipse(w/2,w*.16,w/2,w*.16,0,0,TAU));fill(g,'#7d6338',g=>g.ellipse(w/2,w*.17,w*.17,w*.055,0,0,TAU));stroke(g,'#a08656',1,g=>{g.ellipse(w/2,w*.16,w*.46,w*.14,0,0,TAU);g.moveTo(w*.83,w*.16);g.ellipse(w/2,w*.165,w*.33,w*.10,0,0,TAU)});fill(g,lin(g,0,0,w,0,'#8f2f3c','#e8717a','#b8424e','#6d1f2c'),g=>g.rect(0,w*.95,w,w*.26))},
};
const THINGS=[['book',.150,.112,.31,-.035,'#c4513b'],['book',.268,.098,.355,.018,'#3d6bab'],['roll',.372,.064,.335,.05],['book',.690,.094,.345,-.02,'#74509a'],['book',.792,.110,.30,.035,'#d99f36'],['letters',.440,.235,.275,-.045]];

/** S.wide, S.at: how much of the width it takes, and where it stands. */
export function chest(S){
  let art=null,a=1.18,v=0,over=false;const r=seeded(6),dust=Array.from({length:16},()=>[r(),r(),r()*TAU,.5+r()]),up=THINGS.map(()=>({y:0,v:0}));
  return{point(x,y,on){over=!!on},hit(x,y,on){return on},get open(){return a},
    step(dt,t){const w=(over?1.86:1.52)+.010*Math.sin(t*.55);v+=((w-a)*26-v*4.6)*dt;a+=v*dt;for(const [n,p] of up.entries()){p.v+=(((over?1:0)-p.y)*(46-5*n)-p.v*7.4+v*.9)*dt;p.y+=p.v*dt}},
    paint(g,w,h,t){
      const z=g.canvas.width/w,U=Math.min(w*S.wide,(h-34)/1.0),H=U*.375,D=U*.125,L=U*.44,x=w*S.at-U/2,base=h-24,y=base-U*.030-H,k=[U|0,z].join(),in_=U*.032;
      if(art?.k!==k)art={k,front:front(U,H,z),lid:inside(U,L,z),keep:THINGS.map(([n,,w_,h_,,c])=>{const s=sheet((U*w_+16)*z,(U*h_+16)*z),q=s.getContext('2d');q.scale(z,z);q.translate(8,8);KEEP[n](q,U*w_,U*h_,c);return s})};
      soft(g,x+U*.56,base+1,Math.min(U*.66,w-x-U*.56),U*.050,'#1c0f04',.42);soft(g,x+U*.52,base-1,U*.52,U*.022,'#1c0f04',.7);
      // The lid leans back over its hinges. Towards the hand it is wider, away from it narrower.
      const back=y-D,sin=Math.sin(a),cos=Math.cos(a),tall=L*(sin*.95-cos*.30),near=1+cos*.26,n=30,wide0=U-in_*2,wide1=wide0*near,cx=x+U/2;for(let j=0;j<n;j++){const q=j/n,e=1-(j+.5)/n,W=mix(wide0,wide1,e),Y=back-tall*(1-q);g.drawImage(art.lid,0,art.lid.height*q,art.lid.width,art.lid.height/n,cx-W/2,Y,W,tall/n+.7)}
      const top=back-tall;fill(g,lin(g,cx-wide1/2,0,cx+wide1/2,0,'#f3cd96','#d8a066','#8f5c30'),g=>{g.moveTo(cx-wide1/2,top+.5);g.lineTo(cx+wide1/2,top+.5);g.lineTo(cx+wide1/2-U*.012,top-U*.012);g.lineTo(cx-wide1/2+U*.012,top-U*.012);g.closePath()});
      // The dark within, the lit edge of the boards around it, and the warm light.
      fill(g,lin(g,x,0,x+U,0,'#e0ac72','#c98f56','#9a6636'),g=>{g.moveTo(x+in_*.8,back-2);g.lineTo(x+U-in_*.8,back-2);g.lineTo(x+U,y+1);g.lineTo(x,y+1);g.closePath()});fill(g,lin(g,0,back,0,y,'#1a0d05','#3a200d'),g=>{g.moveTo(x+in_*1.7,back+1);g.lineTo(x+U-in_*1.7,back+1);g.lineTo(x+U-in_*1.1,y+2);g.lineTo(x+in_*1.1,y+2);g.closePath()});soft(g,cx,back-U*.02,U*.42,U*.15,'#ffcf7a',.30);
      g.save();g.beginPath();g.rect(x,0,U,y+1);g.clip();for(const [j,[,X,w_,h_,q]] of THINGS.entries()){const s=art.keep[j],W=U*w_,front_=j===THINGS.length-1,Y=(front_?y-D*.10:y-D*.52)-U*(h_-(front_?.105:.115))-up[j].y*U*.045;g.save();g.translate(x+U*X+W/2,Y+U*h_);g.rotate(q+.010*Math.sin(t*.8+j*2)+up[j].v*.02);g.translate(-W/2,-U*h_);soft(g,W*.62,U*.17,W*.62,U*.15,'#04100e',.42);g.drawImage(s,-8,-8,s.width/z,s.height/z);g.restore()}
      fill(g,lin(g,0,y-U*.07,0,y+2,'#1a0c0400','#1a0c048c'),g=>g.rect(x+in_*1.1,y-U*.07,U-in_*2.2,U*.07+2));g.restore();
      g.drawImage(art.front,x,y,U,H);fill(g,lin(g,x,0,x+U,0,'#ffdca8','#e2ae74','#a9713e'),g=>g.roundRect(x-U*.006,y-U*.011,U*1.012,U*.024,U*.006));for(const b of BANDS)fill(g,lin(g,x+U*b,0,x+U*(b+BW),0,'#e0b14e','#fff6cc','#c48f34','#7d5216'),g=>g.roundRect(x+U*(b-.002),y-U*.014,U*(BW+.004),U*.030,U*.006));
      // The foot it stands on.
      fill(g,lin(g,x,0,x+U,0,'#a66f3d','#8a5829','#5c3716'),g=>g.roundRect(x-U*.012,y+H-1,U*1.024,U*.032,[0,0,3,3]));stroke(g,'#f0c08a99',1,g=>{g.moveTo(x-U*.010,y+H-.5);g.lineTo(x+U*1.01,y+H-.5)});
      for(const [m,b,f,q] of dust){const o=(.35+.65*smooth((a-1.4)/.5))*(.5+.5*Math.sin(t*.9*q+f));if(o>.03)soft(g,x+U*(.1+.8*m)+7*Math.sin(t*.5+f),back-U*.04-b*U*.30-4*Math.sin(t*.6*q+f),1.6+1.6*q,1.6+1.6*q,'#ffe9ae',o)}
    }};
}
