'use strict'
// The character on this page's notch, the character picker and the wall of weekly themes.
// The rope and the swing follow the app: a weight on a slightly stretchy line.
{
const root=$('#island'),canvas=$('.rope',root),trim=$('.trim',root),pal=$('.pal',root),g=canvas.getContext('2d'),img=new Image(),shut=new Image(),WIDE=420,TALL=620,TOP=-20
const small=matchMedia('(max-width:767px)'),cast=looks.cast,themes=looks.themes
img.alt=shut.alt='';shut.className='shut';pal.append(img,shut)
let who=cast[0],out=false,x=0,y=20,vx=0,vy=0,squash=new Spring(0,420,16),len=new Spring(0,120,17),grab=null,on=false,last=0,nodes=[],held=[],blinkAt=0,seed=Math.random()*9
const size=()=>small.matches?.74:1,reach=()=>who.length*(small.matches?.3:innerWidth<1200?.6:1),anchor=()=>{const [w,h]=drift.edge();return [Math.min(w*.27,120),h-3]}

// Rope
function settle(dt){
 const [ax,ay]=anchor(),n=9,part=Math.max(1,Math.max(len.v,Math.hypot(x-ax,y-ay))/n)
 if(nodes.length!==n+1)nodes=Array.from({length:n+1},(_,i)=>{const px=ax+(x-ax)*i/n,py=ay+(y-ay)*i/n;return {x:px,y:py,ox:px,oy:py}})
 for(const o of nodes.slice(1,-1)){const dx=(o.x-o.ox)*.965,dy=(o.y-o.oy)*.965;o.ox=o.x;o.oy=o.y;o.x+=dx;o.y+=dy+1900*dt*dt}
 for(let k=0;k<7;k++){nodes[0].x=ax;nodes[0].y=ay;nodes[n].x=x;nodes[n].y=y;for(let i=0;i<n;i++){const a=nodes[i],b=nodes[i+1],dx=b.x-a.x,dy=b.y-a.y,l=Math.hypot(dx,dy)||1,e=(l-part)/l/2;if(i){a.x+=dx*e;a.y+=dy*e}if(i<n-1){b.x-=dx*e;b.y-=dy*e}}}
 nodes[0].x=ax;nodes[0].y=ay;nodes[n].x=x;nodes[n].y=y
}
const shade=(a,b,t)=>{const n=c=>[1,3,5].map(i=>parseInt(c.slice(i,i+2),16)),p=n(a),q=n(b);return `rgb(${p.map((v,i)=>Math.round(v+(q[i]-v)*t))})`}
function rope(){
 const z=Math.min(2,devicePixelRatio||1);if(canvas.width!==WIDE*z){canvas.width=WIDE*z;canvas.height=TALL*z}
 g.setTransform(z,0,0,z,0,0);g.clearRect(0,0,WIDE,TALL);if(len.v<3)return
 g.translate(WIDE/2-60,-TOP);g.lineCap=g.lineJoin='round'
 // Walk along a smooth curve through the rope and note every point.
 const pts=[];for(let i=0;i<nodes.length-1;i++){const p0=nodes[Math.max(0,i-1)],p1=nodes[i],p2=nodes[i+1],p3=nodes[Math.min(nodes.length-1,i+2)];for(let k=0;k<6;k++){const t=k/6,c=(a,b,c,d)=>.5*(2*b+(c-a)*t+(2*a-5*b+4*c-d)*t*t+(3*b-a-3*c+d)*t*t*t);pts.push([c(p0.x,p1.x,p2.x,p3.x),c(p0.y,p1.y,p2.y,p3.y)])}}pts.push([x,y])
 const line=(c,w,dx=0)=>{g.strokeStyle=c;g.lineWidth=w;g.beginPath();pts.forEach((p,i)=>i?g.lineTo(p[0]+dx,p[1]):g.moveTo(p[0]+dx,p[1]));g.stroke()}
 const taper=(c,w)=>{for(let i=1;i<pts.length;i++){const k=i/(pts.length-1);g.strokeStyle=typeof c==='function'?c(k):c;g.lineWidth=w(k);g.beginPath();g.moveTo(...pts[i-1]);g.lineTo(...pts[i]);g.stroke()}}
 const along=(from,step,fn)=>{let s=0,next=from,n=0;for(let i=1;i<pts.length;i++){const [a,b]=pts[i-1],[c,d]=pts[i],l=Math.hypot(c-a,d-b)||1;while(next<=s+l){const t=(next-s)/l;fn(a+(c-a)*t,b+(d-b)*t,(c-a)/l,(d-b)/l,n++);next+=step}s+=l}}
 const c=who.line,dark='rgb(11 16 32/.26)'
 switch(who.rope){
  case 'silk':line(dark,2.2);line(c,1.1);g.fillStyle='rgb(255 255 255/.9)';along(14,26,(a,b)=>{g.beginPath();g.arc(a,b,1.1,0,7);g.fill()});break
  case 'tail':taper(shade(c,'#ffffff',.22),k=>5.4+2.8*k);taper(c,k=>3.4+2.6*k);break
  case 'goo':{const w=k=>3.2+7.5*Math.abs(2*k-1)**2.6;taper(shade(c,'#0b3020',.45),k=>w(k)+1.6);taper(c,w)}break
  case 'mist':for(const [w,a] of [[9,.16],[5,.5]])taper(k=>shade(c,c,0).replace(')',`,${a*(.25+.75*k)})`).replace('rgb','rgba'),k=>w*(.3+.7*k));break
  case 'tether':line(dark,4.4);line(c,2.8);g.strokeStyle='#ff8a4c';g.lineWidth=2.8;along(12,24,(a,b,u,v)=>{g.beginPath();g.moveTo(a-u*1.6,b-v*1.6);g.lineTo(a+u*1.6,b+v*1.6);g.stroke()});break
  case 'vine':line(dark,4.6);line(c,2.8);along(10,11,(a,b,u,v,n)=>{const s=n%2?1:-1,l=7.2+1.5*Math.sin(seed+n*1.9),nx=-v*s,ny=u*s;g.fillStyle=shade(c,'#b7f07a',n%3?.35:.1);g.beginPath();g.moveTo(a,b);g.quadraticCurveTo(a+nx*l*.2-u*4,b+ny*l*.2-v*4,a+nx*l,b+ny*l);g.quadraticCurveTo(a+nx*l*.6+u*4,b+ny*l*.6+v*4,a,b);g.fill()});break
  case 'ice':line(dark,6.2);line(c,4.2);line('rgb(255 255 255/.85)',1.2,-.9);g.fillStyle='rgb(217 241 255/.95)';along(5,9.5,(a,b,u,v,n)=>{const s=n%2?1:-1,l=4.5+2.5*Math.sin(seed+n*2.3),nx=-v*s,ny=u*s;g.beginPath();g.moveTo(a-u*2.6,b-v*2.6);g.lineTo(a+nx*l+u*1.8,b+ny*l+v*1.8);g.lineTo(a+u*2.8,b+v*2.8);g.fill()});break
  default:line(dark,5);line(c,3);g.strokeStyle=shade(c,'#b0552a',.55);g.lineWidth=1.1;along(5,6,(a,b,u,v)=>{g.beginPath();g.moveTo(a-u*1.6+v*1.3,b-v*1.6-u*1.3);g.lineTo(a+u*1.6-v*1.3,b+v*1.6+u*1.3);g.stroke()})
 }
}

// Swing
function swing(dt){
 const [ax,ay]=anchor();let dx=x-ax,dy=y-ay,l=Math.hypot(dx,dy)||1e-6
 if(grab){
  let [tx,ty]=grab.at,d=Math.hypot(tx-ax,ty-ay)||1;const most=len.v+120*(1-Math.exp(-Math.max(0,d-len.v)/170)),k=1-Math.exp(-dt*22);if(d>most){tx=ax+(tx-ax)/d*most;ty=ay+(ty-ay)/d*most}
  const px=x,py=y;x+=(tx-x)*k;y+=(ty-y)*k;vx=(x-px)/dt*.6;vy=(y-py)/dt*.6;return
 }
 let fx=0,fy=1900;if(l>len.v){dx/=l;dy/=l;const pull=420*(l-len.v)+26*(vx*dx+vy*dy);if(pull>0){fx-=dx*pull;fy-=dy*pull}}
 const drag=Math.exp(-dt*.75);vx=(vx+fx*dt)*drag;vy=(vy+fy*dt)*drag;x+=vx*dt;y+=vy*dt
}
function draw(){
 const [ax,ay]=anchor(),turn=Math.max(-70,Math.min(70,Math.atan2(ax-x,Math.max(8,y-ay))*57.3*.8)),s=Math.max(-.3,Math.min(.34,squash.v)),z=size();rope();canvas.style.transform=`translate(${60-WIDE/2}px,${TOP}px)`
 pal.style.transform=`translate(${x}px,${y}px) rotate(${turn}deg) scale(${z*(1-s*.5)},${z*(1+s*.5)})`;pal.hidden=len.v<4&&!out
}
function frame(now){
 const dt=Math.min(.034,(now-last)/1000||.016);last=now;if(calm){len.v=len.to;[x,y]=anchor();y+=len.v;nodes=[]}
 const go=len.step(dt,.9,'subtle')|squash.step(dt,1,'playful');for(let i=0;i<4;i++)swing(dt/4);settle(dt);draw()
 const [ax,ay]=anchor(),calmed=!go&&!grab&&Math.hypot(vx,vy)<3&&Math.abs(x-ax)<.6&&Math.abs(Math.hypot(x-ax,y-ay)-len.v)<6;on=!calm&&!calmed;if(on)requestAnimationFrame(frame)
}
const wake=()=>{if(!on){on=true;last=performance.now();requestAnimationFrame(frame)}}
drift.follow=(w,h)=>{const s=Math.max(.8,Math.min(1.14,w/176));trim.style.transform=`translate(-100px,${h-4}px) scale(${s})`;wake()}
// The rendered Moko (gecko.js) hangs there first. As long as he does, the others stay in the notch.
let moko=true,wanted=false
const down=v=>{wanted=v;if(moko){drift.gecko?.down(v);v=false}if(v===out)return;out=v;len.to=v?reach():0;if(v){pal.hidden=false;vx+=90}wake()}
const lives=()=>drift.mate(moko?{name:'Moko',face:'assets/gecko/face.webp?v=170',body:'assets/gecko/still.webp?v=170'}:{name:who.name,face:`assets/cast/${who.id}-face.webp?v=170`,body:`assets/cast/${who.id}.webp?v=170`,dots:true})
const face=c=>{lives();img.src=`assets/cast/${c.id}.webp?v=170`;shut.src=`assets/cast/${c.id}-blink.webp?v=170`;pal.setAttribute('aria-label',`${c.name} hangs from the notch. Press to make it jump.`)}
function change(c){
 if(moko){moko=false;who=c;face(c);nodes=[];drift.gecko?.down(false);setTimeout(()=>{if(!moko)down(wanted)},calm?0:900);return}   // He climbs up first.
 if(c===who)return
 // The last one climbs up, the next one comes down.
 len.to=0;wake();setTimeout(()=>{who=c;face(c);nodes=[];len.to=out?reach():0;vx+=(Math.random()<.5?-1:1)*120;wake()},calm?0:420)
}

// Hands on
const at=e=>{const r=root.getBoundingClientRect();return [e.clientX-r.left-grab.off[0],e.clientY-r.top-grab.off[1]]}
pal.addEventListener('pointerdown',e=>{const r=root.getBoundingClientRect();grab={off:[e.clientX-r.left-x,e.clientY-r.top-y],from:[e.clientX,e.clientY],far:0,at:[x,y]};pal.setPointerCapture(e.pointerId);pal.classList.add('held');squash.to=.12;wake()})
pal.addEventListener('pointermove',e=>{if(!grab)return;grab.at=at(e);grab.far=Math.max(grab.far,Math.hypot(e.clientX-grab.from[0],e.clientY-grab.from[1]));wake()})
const drop=()=>{if(!grab)return;pal.classList.remove('held');squash.to=0;hop.skip=grab.far>6;grab=null;wake()};pal.addEventListener('pointerup',drop);pal.addEventListener('pointercancel',drop)
function hop(){if(hop.skip){hop.skip=false;return}vy-=520;vx+=(Math.random()<.5?-1:1)*(160+Math.random()*160);squash.vel+=5;wake()}
pal.addEventListener('click',hop)
setInterval(()=>{if(document.hidden||!out)return;pal.classList.add('wink');setTimeout(()=>pal.classList.remove('wink'),140);if(!on&&!calm&&Math.random()<.3){vx+=(Math.random()-.5)*110;wake()}},3300)

// It comes down where there is room for it and climbs up again over long text.
const places=new Map([['#top',0],['#pixel-demo',0],['#themes',0]]);const spot=new IntersectionObserver(es=>{es.forEach(e=>places.set('#'+e.target.id,e.isIntersecting));down([...places.values()].some(Boolean)&&started)},{rootMargin:'-30% 0px -45% 0px'})
let started=false;face(who);for(const k of places.keys())spot.observe($(k));setTimeout(()=>{started=true;down([...places.values()].some(Boolean))},calm?0:1500)

// The picker. Its first button brings the rendered Moko back.
const video=$('#actor'),plot=$('#plot'),first=[video.getAttribute('src'),video.dataset.poster||video.poster,video.getAttribute('aria-label'),plot.textContent],press=b=>$$('#cast button').forEach(a=>a.setAttribute('aria-pressed',a===b))
const show=(src,poster,alt,text)=>{plot.textContent=text;video.setAttribute('aria-label',alt);video.poster=poster;video.src=src;if(!calm)video.play().catch(()=>{})}
const back=document.createElement('button'),head=new Image(44,44);back.type='button';back.className='whole';back.setAttribute('aria-pressed',true);head.src='assets/gecko/face.webp?v=170';head.alt='';head.loading='lazy';back.append(head,'Moko');$('#cast').append(back)
back.addEventListener('click',()=>{press(back);if(moko)return;const v=wanted;show(...first);down(false);moko=true;lives();wanted=v;setTimeout(()=>{if(moko)drift.gecko?.down(wanted,true)},calm?0:420)})
{
 // Should his file or his pictures not arrive, a still picture of him hangs there like the others.
 const s=document.createElement('script'),lost=()=>{back.remove();$('[data-actor=moko]').hidden=false;$('#bring').remove();if(moko){moko=false;lives();press($('[data-actor]'));down(wanted)}}
 s.src='gecko.js?v=170';s.onerror=lost;s.onload=()=>{drift.gecko.ready.catch(lost);if(moko)drift.gecko.down(wanted)};document.head.append(s)
}
// Further down there is no room for him, so this button goes back to where there is. Then he climbs down by himself.
$('#bring').addEventListener('click',()=>{
 const y=$('#gecko').getBoundingClientRect().top;if(!moko)back.click();if(Math.abs(y-72)<90){drift.gecko?.down(true,true);drift.gecko?.act('greeting')}else $('#gecko').scrollIntoView({block:'start'})
})
if(calm)$('.grab span').textContent='Press him and he gets a snack.'
for(const c of cast){
 const b=document.createElement('button'),i=new Image(44,44);b.type='button';b.dataset.actor=c.id;b.setAttribute('aria-pressed',false);i.src=`assets/cast/${c.id}-face.webp?v=170`;i.alt='';i.loading='lazy';b.append(i,c.name);b.hidden=c.id==='moko';$('#cast').append(b)
 b.addEventListener('click',()=>{press(b);show(`assets/cast/${c.id}.mp4?v=170`,`assets/cast/${c.id}.jpg?v=170`,c.alt,c.text);change(c)})
}

// The year
const wall=$('#wall'),pic=$('#worn'),year=$('#year'),days=d=>new Date(d+'T12:00'),say=d=>days(d).toLocaleDateString('en-GB',{day:'numeric',month:'long'}),today=new Date(),iso=new Date(today-today.getTimezoneOffset()*6e4).toISOString().slice(0,10)
const span=t=>t.on.find(([a,b])=>b>=iso&&a!==b)||t.on.find(([,b])=>b>=iso)||t.on.at(-1),now=themes.find(t=>t.on.some(([a,b])=>a<=iso&&iso<=b))||themes[0]
const when=t=>{const s=span(t);return s?`${say(s[0])}${s[0]===s[1]?'':' to '+say(s[1])}. `:''},tell=t=>{if(tell.at===t)return;tell.at=t;$('#worn-name').textContent=t.name;$('#worn-text').textContent=when(t)+t.text},live=now.on.some(([a,b])=>a<=iso&&iso<=b)
function dress(t,quiet){root.style.setProperty('--notch',t.back);root.classList.add('dressed');root.style.setProperty('--festive',t.glow);trim.hidden=!t.trim;if(t.trim)trim.src=`assets/themes/${t.id}-trim.webp?v=170`;if(quiet)return;drift.tug(420);vx+=140;wake();drift.gecko?.push(260)}
themes.forEach((t,n)=>{
 const b=document.createElement('button'),i=document.createElement('i');b.type='button';b.title=t.name;b.tabIndex=t===now?0:-1;b.setAttribute('aria-label',t.name+(live&&t===now?', this week':''));b.setAttribute('aria-pressed','false');b.style.setProperty('--back',`color-mix(in srgb,${t.back},${t.glow} 42%)`);i.style.backgroundPositionX=n/(themes.length-1)*100+'%';b.append(i);if(live&&t===now)b.classList.add('current');wall.append(b)
 b.addEventListener('click',()=>{stop(b);$('#worn-words').setAttribute('aria-live','polite');$$('button',wall).forEach(a=>a.setAttribute('aria-pressed',a===b));const next=new Image();next.src=`assets/themes/${t.id}.webp?v=170`;next.decode().catch(()=>{}).then(()=>{pic.src=next.src;pic.alt=`The notch and a hanging character dressed for ${t.name}`;pic.hidden=false;year.pause();if(!calm)pic.animate([{opacity:0,transform:'scale(1.035)'},{opacity:1,transform:'none'}],{duration:620,easing:'cubic-bezier(.16,1,.3,1)'})});tell(t);dress(t)})
})
wall.style.setProperty('--n',themes.length)
// One stop for the Tab key, the arrow keys do the rest.
function stop(b){for(const a of $$('button',wall))a.tabIndex=a===b?0:-1}
wall.addEventListener('keydown',e=>{const all=$$('button',wall),cols=getComputedStyle(wall).gridTemplateColumns.split(' ').length,d={ArrowRight:1,ArrowLeft:-1,ArrowDown:cols,ArrowUp:-cols}[e.key],i=all.indexOf(document.activeElement)+d;if(d&&all[i]){e.preventDefault();stop(all[i]);all[i].focus()}})
// The words under the film say which theme it shows. This page's own notch wears the one of the week, as Drift does.
const cues=year.dataset.cues.split(' ').map(a=>a.split(':')).map(([id,at])=>[+at,themes.find(t=>t.id===id)]).filter(a=>a[1]),follow=()=>{if(pic.hidden)tell(cues.filter(([at])=>at<=year.currentTime).at(-1)[1])};year.addEventListener('timeupdate',follow);follow()
if(live){const w=$('#week'),b=document.createElement('b');b.textContent=`This week: ${now.name}.`;w.append(b,' '+when(now)+'Its tile has a dot.');w.hidden=false;dress(now,true)}
Object.assign(drift,{pal:change,dress})
}
