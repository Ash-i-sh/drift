'use strict'
// Moko in one piece, on a rope from this page's notch. pal.js loads this file and says when he may come down.
// As in the app (app/living.py), the physics picks the picture: the length of the rope drives the climb hand over hand, its pull
// makes him trail behind it, and what the notch is busy with gives him something to do. build/site_gecko.py packs the pictures.
{
const HOME='assets/gecko/',V='?v=170',G=1900,TURN=180/Math.PI,root=$('#island'),slim=navigator.connection?.saveData
const css=document.createElement('style');css.textContent=`.gecko{position:fixed;inset:0;z-index:6;overflow:hidden;pointer-events:none}.gecko canvas{position:absolute;top:0;max-width:none}
.gecko button{position:absolute;top:0;left:0;padding:0;border:0;border-radius:36%;background:none;pointer-events:auto;touch-action:none;cursor:grab;-webkit-tap-highlight-color:transparent;-webkit-user-select:none;user-select:none}.gecko .held{cursor:grabbing}.gecko button:focus-visible{outline:3px solid #85e6ca;outline-offset:2px;box-shadow:0 0 0 2px #101214}
.pick{grid-template-columns:repeat(9,minmax(0,1fr))}.pick .whole img{image-rendering:auto}@media (max-width:899px){.pick{grid-template-columns:repeat(9,92px)}}`
const layer=document.createElement('div'),canvas=document.createElement('canvas'),hit=document.createElement('button'),g=canvas.getContext('2d'),skin=document.createElement('canvas'),q=skin.getContext('2d')
layer.className='gecko';layer.hidden=true;canvas.setAttribute('aria-hidden','true');hit.type='button';hit.setAttribute('aria-label','Moko the gecko hangs from the notch. Press to give him a snack or music.'+(calm?'':' The left and right arrow keys push him.'))
document.head.append(css);layer.append(canvas,hit);root.before(layer)   // Before the notch, so he climbs up behind it.

// Pictures. One small one comes at once, the sheets follow when the page has what it needs.
let doc=null,still=null;const sheets=[],asked=[]
const picture=async(name,priority='low')=>{const r=await fetch(HOME+name+V,{priority});if(!r.ok)throw Error(name);const b=await r.blob();if(self.createImageBitmap)return createImageBitmap(b);const i=new Image();i.src=URL.createObjectURL(b);await i.decode();return i}
const sheet=n=>asked[n]??=picture(doc.sheets[n]).then(i=>{sheets[n]=i;wake()},()=>{asked[n]=undefined})
const has=m=>doc.moves[m]&&sheets[doc.moves[m].sheet],need=m=>doc.moves[m]&&(has(m)||void sheet(doc.moves[m].sheet))
const loaded=new Promise(r=>document.readyState==='complete'?r():addEventListener('load',r,{once:true})),rest=()=>new Promise(r=>self.requestIdleCallback?requestIdleCallback(r,{timeout:2500}):setTimeout(r,300))
const ready=Promise.all([fetch(HOME+'moko.json'+V).then(r=>r.json()),picture('still.webp','high')]).then(([d,i])=>{doc=d;still=i;glance();if(!calm)fill()})
const fill=async()=>{const first=sheet(0);await loaded;await first;if(!slim)for(let n=1;n<doc.sheets.length;n++){await rest();await sheet(n)}}

// Size. A body unit is u pixels; he is TALL of them from his fist to his toes. LONG and SHORT are the most and the least rope he hangs on, HIDE takes him out of sight.
const TALL=28.6,LONG=26,SHORT=4,HIDE=34,SHUT=33
let u=5,z=1,wide=0,high=0,mx=0,out=false,may=false,asking=null,pace=0,haste=false,x=0,y=0,vx=0,vy=0,grab=null,on=false,last=0,drawn=0,clock=0,doing=null,busy='',turn=0,trick=9,waved=false,treat=0,reach=null,wiped=null
const len=new Spring(0,260,24),lag=new Spring(0,280,22),spare=new Spring(0,260,24),arm=new Spring(0,190,19),low=new Spring(1,260,24),squash=new Spring(0,280,22)
const now={name:'',since:0,calm:0,fade:0,before:[],shown:[]}
const side=w=>Math.min(w*.38,120),anchor=()=>{const [w,h]=drift.edge();return [side(w),SHUT+(Math.max(12,h-3)-SHUT)*(h>40?low.v:1)]}
const biggest=()=>{const w=innerWidth,s=Math.min(w<480?3.7:w<768?4.4:w<1100?5:w<1800?5.8:w<2300?7:8,14/(devicePixelRatio||1)*(w<768?2:1));return $('#top')?.getBoundingClientRect().bottom>innerHeight*.45?s:Math.min(s,Math.max(3.2,s*.72))}

// Room. He never hangs over words, buttons or films: he takes as much rope as there is room for, and climbs when the page scrolls towards him.
const KEEP='main :is(h1,h2,h3,h4,p,a,button,input,select,label,summary,li,dl,video,iframe,canvas,img,svg,.chapter)'
function obstacles(cx,s){
 // While the page scrolls, everything counts from where it is to where it will be a moment later.
 const list=[],dy=clamp(-pace*.4,-innerHeight,innerHeight),above=Math.min(0,dy),below=Math.max(0,dy),add=(r,soft)=>list.push({soft,left:r.left,right:r.right,top:r.top+above,bottom:r.bottom+below}),a=cx-10*s-12,b=cx+17*s+12,most=panel()+(44+TALL)*s+24
 for(const e of $$(KEEP)){
  const r=e.getBoundingClientRect();if(!r.width||r.bottom+below<=SHUT||r.top+above>=most||r.right<=a||r.left>=b||e.matches('i svg,.wall'))continue
  if(r.width>innerWidth*.9&&r.height>innerHeight*.7)continue   // The picture behind everything.
  if(e.matches('h1,h2,h3,h4,p,.chapter')){const t=document.createRange();t.selectNodeContents(e);for(const l of t.getClientRects())if(l.width>1)add(l)}else add(r,/^(video|img|canvas|svg)$/i.test(e.tagName))
 }
 return list
}
/** The longest rope that keeps him clear of everything, in pixels, or -1. Up at his head he is narrow on the left, down at his foot on the right.
    from: the rope he has now, he gets no further than the next thing in his way. past: he may climb over a film or a picture into the free space below it,
    and on a small phone past the first words, if his rope runs beside them. */
function room(list,cx,top,s,from=SHORT*s,past){
 const body=[[-1.5,-1,16.5,15],[-9.4,14,11.5,TALL]],free=(l,parts,soft=true)=>!list.some(r=>(soft||!r.soft)&&parts.some(([a,b,c,d])=>r.left<cx+c*s+8&&r.right>cx+a*s-8&&r.top<top+l+d*s+12&&r.bottom>top+l+b*s))
 if(past){let best=-1;for(let l=SHORT*s;l<=44*s&&free(l,innerWidth<480?[[-.8,-l/s,.8,0]]:body,false);l+=4)if(free(l,body))best=l;return best}
 let best=clamp(from,SHORT*s,44*s);while(best>=SHORT*s&&!free(best,body))best-=4;if(best<SHORT*s)return -1
 for(const most=Math.max(best,LONG*s);best+4<=most&&free(best+4,body);)best+=4;return best
}
const panel=()=>48+($('.pane.on',root)?.offsetHeight||0),there=()=>out||on
function look(){
 if(!doc||grab||pace&&!there())return
 const open=!!drift.isOpen?.(),rush=asking!==null&&Math.abs(scrollY-asking)<160,cx=innerWidth/2+side(open?Math.min(500,innerWidth-28):parseFloat($('.lid',root)?.style.width)||180),down=panel()-3
 if(!rush)asking=null
 let s=there()?u:biggest(),list=rush?[]:obstacles(cx,s),top=open?down:SHUT,past=false
 // Before he comes, the largest size that leaves him a good piece of rope.
 const from=there()?Math.max(len.to,0):undefined,best=()=>{
  const big=biggest(),size=(least,past)=>{for(let k=big;k>=2.2;k-=.1)if(room(list,cx,top,k,undefined,past)>=least*k)return k;return 0},a=size(10)||size(SHORT),b=open?0:size(SHORT,true)
  past=b>a+.4;return past?b:a||big
 }
 if(!there()){if(may&&!rush)s=best()}
 else if(out&&!pace&&!open&&!rush&&!calm&&best()>u*1.35){leave();return}   // There is room for a much larger one now: he climbs up and comes back.
 else past=false
 let long=room(list,cx,top,s,from,past)
 if(open){
  // An open notch hangs lower. Without room under it he stays where he was, and it covers him.
  low.to=long<0?0:1;if(drift.edge()[1]<60)low.v=low.to;if(!low.to){long=room(list,cx,SHUT,s,from);if(long>0)long=clamp(down-SHUT-TALL*s,SHORT*s,long)}
 }
 if(rush)long=10*s
 haste=Math.abs(pace)>60;if(!may&&!rush||long<0||calm&&out&&len.v>long+1){if(out)leave();return}
 if(!there())resize(s);if(!out||!calm&&(long<len.to||long>len.to+3*u))len.to=long;if(!out)come();else wake()
}
function resize(s){
 u=s;z=Math.min(2.5,devicePixelRatio||1);wide=Math.min(innerWidth,Math.ceil(120*u+500));high=Math.min(innerHeight,Math.ceil((44+34)*u+panel()+60));mx=wide/2;canvas.width=Math.round(wide*z);canvas.height=Math.round(high*z);canvas.style.cssText=`width:${wide}px;height:${high}px;left:${(innerWidth-wide)/2}px`
 skin.width=skin.height=Math.ceil(68*u*z);wiped=null;Object.assign(hit.style,{width:19*u+'px',height:28*u+'px',transformOrigin:`${5.4*u}px ${u}px`})
}
const away=()=>-(anchor()[1]+HIDE*u)
function come(){const fresh=!there();out=true;layer.hidden=false;if(fresh&&!calm){len.v=away();len.vel=0;[x,y]=anchor();y+=len.v;vx=vy=0;nodes=[];from=null}wake()}
function leave(){out=false;doing=reach=null;if(calm){layer.hidden=true;return}len.to=away();wake()}

// Which picture
const DOING={music:'music',calls:'music',eat:'eat',water:'eat',nap:'nap',yawn:'nap',tasks:'work',writing:'work',files:'work',clip:'work',calendar:'work',focus:'work',happy:'cheer',cheer:'cheer',play:'cheer',alert:'greeting'}
const SLOW=new Set(['hang','nap','work','eat'])   // Neighbours in these are so close that he glides from one to the next.
function choose(){
 const pull=lag.v/9;if(Math.abs(pull)>.16)now.calm=clock
 // Pulled along, he trails behind the rope. It takes a moment of calm to end, or he would twitch at every turn of a swing.
 if(grab||Math.abs(pull)>.3||now.name==='sway'&&clock-now.calm<.35)return ['sway',clamp(.5+.5*pull)]
 if(Math.abs(len.to-len.v)>(now.name==='climb'?.4:doing?5:2.2)*u)return ['climb',1-(len.v/(doc.cycle*u)%1+1)%1]
 if(doing&&clock<doing.end)return [doing.move,null];doing=null
 if(reach!==null&&has('aim'))return ['aim',clamp(arm.v)]
 const move=DOING[busy];return [move&&need(move)?move:'hang',null]
}
/** The pictures of this moment with their strength: usually one, two while he glides, more while one move becomes another. */
function mix(){
 if(calm)return doing?[[doing.move,8,1]]:[['still',0,1]]
 const [name,at]=choose();if(!has(name))return now.shown=[['still',0,1]]
 if(name!==now.name){now.before=now.shown;now.fade=now.shown.length?clock:-9;now.name=name;now.since=now.calm=clock;if(doing&&name===doing.move)doing.end=clock+doing.long}
 const m=doc.moves[name],n=m.row.length;let i,part=0
 if(at===null){const p=(clock-now.since)*m.pace;i=Math.floor(p)%n;if(SLOW.has(name))part=p%1}   // At its own pace.
 else if(name==='climb')i=Math.floor(at*n)%n                                                    // Round and round.
 else{const p=at*(n-1);i=Math.min(n-1,Math.floor(p));part=p-i}                                  // From one end to the other.
 let list=part>.02?[[name,i,1-part],[name,(i+1)%n,part]]:[[name,i,1]]
 // From one move to another the new picture comes over the old one, which only then goes. One of the two is always whole, so nothing shines through his body.
 const k=(clock-now.fade)/.13;if(k<1&&now.before.length){
  const most=l=>l.reduce((a,b)=>b[2]>=a[2]?b:a),a=most(now.before),b=most(list);now.shown=a[0]===b[0]&&a[1]===b[1]?[[b[0],b[1],1]]:[[a[0],a[1],Math.min(1,2-2*k)],[b[0],b[1],Math.min(1,2*k)]].filter(a=>a[2]>.005);now.shown.over=true;return now.shown
 }
 const sum=new Map();for(const a of list){const key=a[0]+a[1],o=sum.get(key);if(o)o[2]+=a[2];else sum.set(key,a)}
 return now.shown=[...sum.values()]
}

// The rope: points with weight between the notch and his fist. It runs on through the fist, along his body.
let nodes=[]
function chain(dt,ax,ay){
 const n=12,part=Math.max(1,len.v)/n,drag=Math.exp(-dt*1.6),ends=()=>{Object.assign(nodes[0],{x:ax,y:ay});Object.assign(nodes[n],{x,y})}
 if(nodes.length!==n+1)nodes=Array.from({length:n+1},(_,i)=>{const px=ax+(x-ax)*i/n,py=ay+(y-ay)*i/n;return {x:px,y:py,ox:px,oy:py}})
 for(const o of nodes){const px=o.x,py=o.y;o.x+=(px-o.ox)*drag;o.y+=(py-o.oy)*drag+G*dt*dt*.8;o.ox=px;o.oy=py}
 for(let k=0;k<10;k++){ends();for(let i=0;i<n;i++){const a=nodes[i],b=nodes[i+1],dx=b.x-a.x,dy=b.y-a.y,l=Math.hypot(dx,dy)||1e-6;if(l>part){const e=(l-part)/l/2;a.x+=dx*e;a.y+=dy*e;b.x-=dx*e;b.y-=dy*e}}}ends()
}
function cord(){
 const s=u/3,sin=-Math.sin(turn/TURN),cos=Math.cos(turn/TURN),all=len.v>1?nodes.map(o=>[o.x,o.y]):[[x,y]],pts=[all[0]]
 if(spare.v>.5)for(const k of [.34,.67,1])all.push([x+sin*spare.v*k+lag.v*s*k*k*.5,y+cos*spare.v*k])
 for(let i=1;i<all.length-1;i++){const a=pts.at(-1),b=all[i],c=all[i+1];for(let k=1;k<=3;k++){const t=k/3,o=1-t;pts.push([0,1].map(j=>o*o*a[j]+2*o*t*b[j]+t*t*(b[j]+c[j])/2))}}
 if(all.length<2)return;pts.push(all.at(-1));g.lineCap=g.lineJoin='round'
 for(const [c,w] of [['rgb(11 16 32/.26)',5],['#ffe9c9',3]]){g.strokeStyle=c;g.lineWidth=w*s;g.beginPath();for(const p of pts)g.lineTo(...p);g.stroke()}
 // The twist belongs to the rope, so his hands pass it as he climbs.
 g.strokeStyle='#d3a377';g.lineWidth=1.1*s;g.beginPath();let gone=0,next=5*s
 for(let i=1;i<pts.length;i++){const [a,b]=pts[i-1],[c,d]=pts[i],l=Math.hypot(c-a,d-b)||1,cx=(c-a)/l*s,cy=(d-b)/l*s;for(;next<=gone+l;next+=6*s){const t=(next-gone)/l,px=a+(c-a)*t,py=b+(d-b)*t;g.moveTo(px-cx*1.6+cy*1.3,py-cy*1.6-cx*1.3);g.lineTo(px+cx*1.6-cy*1.3,py+cy*1.6+cx*1.3)}gone+=l}
 g.stroke()
}

// Two signs of what he is doing float up beside him, as in the app.
const SIGNS={music:[['note','#8ea0ff'],['note','#ff9db8'],['note','#5fdcb0']],focus:[['timer','#ff8a7a']],tasks:[['check','#5fdc9a']],happy:[['heart-fill','#ff7d9c']],play:[['heart-fill','#ff7d9c']],cheer:[['check','#5fdc9a'],['heart-fill','#ff7d9c']],nap:[['zed','#b9c6ff']],alert:[['bell','#ffc46b']]},shapes={}
const LINES={note(){g.moveTo(-.19,.3);g.lineTo(-.19,-.275);g.lineTo(.36,-.4);g.lineTo(.36,.175);g.stroke();g.beginPath();g.ellipse(-.32,.3,.16,.13,0,0,7);g.ellipse(.23,.175,.16,.13,0,0,7);g.fill()},zed(){g.moveTo(-.25,-.275);g.lineTo(.25,-.275);g.lineTo(-.25,.275);g.lineTo(.25,.275);g.stroke()}}
const shape=name=>shapes[name]??=new Path2D([...(icons[name]||'').matchAll(/ d="([^"]+)"/g)].map(m=>m[1]).join(' '))
function signs(){
 const kind=doing&&now.name===doing.move?doing.move:now.name===DOING[busy]?busy:'',row=SIGNS[kind];if(!row)return
 const [hx,hy]=doc.moves[now.name].head,a=turn/TURN,lx=(hx+8.6)*u,ly=(hy-1.5)*u,sx=x+lx*Math.cos(a)-ly*Math.sin(a),sy=y+lx*Math.sin(a)+ly*Math.cos(a)
 for(let j=0;j<2;j++){
  const n=clock/3.2+j/2,k=n%1,t=2*Math.floor(n)+j,[name,tint]=row[t%row.length],show=smooth(k/.16)*(1-smooth((k-.7)/.3)),s=4.4*u*(.7+.3*smooth(k*3));if(show<.02)continue
  for(const [c,dy,o] of [['#0a0e18',.28*u,.5],[tint,0,1]]){   // A soft shadow keeps it readable on any picture.
   g.save();g.translate(sx+.7*u*Math.sin(k*7+t),sy-8*u*k+dy);g.rotate(9*Math.sin(k*6+t)/TURN);g.scale(s,s);g.globalAlpha=show*o;g.fillStyle=g.strokeStyle=c;g.lineWidth=.13;g.lineCap=g.lineJoin='round';g.beginPath()
   if(LINES[name])LINES[name]();else{g.scale(1/256,1/256);g.translate(-128,-128);g.fill(shape(name))}
   g.restore()
  }
 }
}
function draw(){
 const list=mix(),k=clamp(squash.v*.5,-.3,.34),[ax,ay]=anchor();turn=clamp(Math.atan2(ax-x,Math.max(8,y-ay))*TURN*.8,-70,70)
 g.setTransform(z,0,0,z,0,0);g.clearRect(...wiped||[0,0,wide,high]);g.setTransform(z,0,0,z,mx*z,0);cord()
 // Every picture is turned about the fist, so the fist and the end of the rope are always the same point. Several are mixed on their own first, or the page would shine through him.
 const px=(x+mx)*z,py=y*z,one=list.length<2,c=one?g:q,ox=one?0:Math.round(px-skin.width/2),oy=one?0:Math.round(py-skin.width/2)
 if(!one){q.setTransform(1,0,0,1,0,0);q.clearRect(0,0,skin.width,skin.width);q.globalCompositeOperation=list.over?'source-over':'lighter'}
 c.setTransform(1,0,0,1,px-ox,py-oy);c.scale(1-k*.5,1+k*.5);c.rotate(turn/TURN);c.scale(u*z,u*z);c.imageSmoothingQuality='high'
 for(const [m,i,w] of list){const a=m==='still'?doc.still:doc.moves[m].row[i];c.globalAlpha=one?1:w;c.drawImage(m==='still'?still:sheets[doc.moves[m].sheet],...a)}
 if(!one){g.setTransform(1,0,0,1,0,0);g.drawImage(skin,ox,oy)}
 g.setTransform(z,0,0,z,mx*z,0);if(!calm)signs()
 // Next time only the part he was in has to be wiped.
 const r=36*u,left=Math.min(ax,x)+mx-r,top=Math.min(0,y-r);wiped=[left,top,Math.abs(ax-x)+2*r,Math.max(ay,y)+r-top]
 hit.style.transform=`translate(${x+innerWidth/2-5.4*u}px,${y-u}px) rotate(${turn}deg)`
}

// Swing: a weight on a slightly stretchy rope, with the numbers of the app. rate is how fast his hands let the rope run.
function swing(dt,ax,ay,rate){
 if(len.v<12){x+=(ax-x)*(1-Math.exp(-dt*26));y=ay+len.v+4.5*clamp(len.v/12);vx*=Math.exp(-dt*26);vy=rate;return}
 let dx=x-ax,dy=y-ay,l=Math.hypot(dx,dy)||1e-6
 if(grab){
  let [tx,ty]=grab.at,d=Math.hypot(tx-ax,ty-ay)||1;const most=len.v+120*(1-Math.exp(-Math.max(0,d-len.v)/170)),k=1-Math.exp(-dt*22);if(d>most){tx=ax+(tx-ax)/d*most;ty=ay+(ty-ay)/d*most}
  const px=x,py=y;x+=(tx-x)*k;y+=(ty-y)*k;vx=(x-px)/dt*.6;vy=(y-py)/dt*.6;return
 }
 let fx=0,fy=G;if(l>len.v){dx/=l;dy/=l;const pull=420*(l-len.v)+26*(vx*dx+vy*dy-rate);if(pull>0){fx-=dx*pull;fy-=dy*pull}}
 const drag=Math.exp(-dt*1.05);vx=clamp((vx+fx*dt)*drag,-3200,3200);vy=clamp((vy+fy*dt)*drag,-3200,3200);x+=vx*dt;y+=vy*dt
}
// When the notch opens or folds it takes him along. Without this he would be flung off the screen, as fast as it moves.
let from=null
const carry=(dx,dy)=>{if(dx||dy){x+=dx;y+=dy;for(const o of nodes){o.x+=dx;o.ox+=dx;o.y+=dy;o.oy+=dy}}}
function frame(t){
 const dt=Math.min(.034,(t-last)/1000||.016),was=len.v;last=t;clock+=dt;low.step(dt)
 // Hand over hand: the rope gets no shorter or longer than his hands can manage. A long way goes quicker.
 len.step(dt,.8);const way=Math.abs(len.to-was),most=dt*(haste&&len.to<was?Math.min(140*u,Math.max(60*u,5*way)):Math.min(62*u,Math.max(30*u,1.7*way)));if(Math.abs(len.v-was)>most){len.v=was+Math.sign(len.v-was)*most;len.vel=Math.sign(len.v-was)*most/dt}
 const [ax,ay]=anchor(),rate=(len.v-was)/dt;if(from&&!grab)carry((ax-from[0])*.55,(ay-from[1])*.9);from=[ax,ay];for(let i=0;i<4;i++)swing(dt/4,ax,ay,rate)
 lag.to=clamp(-vx*.06/u,-9,9);lag.step(dt);squash.step(dt);arm.step(dt);spare.to=(doc.moves[now.name]?.slack??3)*u;spare.step(dt);chain(dt,ax,ay);live()
 // At rest his breathing needs only every second picture of the screen.
 if(grab||Math.hypot(vx,vy)>12||len.vel||low.vel||arm.vel||clock-now.fade<.2||now.name==='music'||t-drawn>30){drawn=t;draw()}
 if(!out&&len.v<=len.to+1){on=false;layer.hidden=true;now.name='';now.shown=[];later(look,60);return}
 requestAnimationFrame(frame)
}
function wake(){
 if(!doc||layer.hidden)return
 if(calm){[x,y]=anchor();y+=len.v=len.to;nodes=[];spare.v=3*u;chain(0,...anchor());draw();return}   // With reduced motion he hangs still.
 if(!on){on=true;last=performance.now();requestAnimationFrame(frame)}
}

// What he does on his own: he waves when he arrives. Now and then he waves again, swings or climbs a little.
function live(){
 if(reach!==null&&clock-reach>5)reach=null
 if(grab||doing)trick=Math.max(trick,clock+5)   // After somebody has played with him he is quiet for a while.
 if(!out||grab||doing||Math.abs(len.to-len.v)>2)return
 if(!waved){if(has('greeting')||clock>14){waved=true;trick=clock+8;act('greeting')}return}
 if(clock<trick||DOING[busy]||reach!==null||Math.hypot(vx,vy)>40)return
 trick=clock+8+Math.random()*7;const k=Math.random();if(k<.4)act('greeting');else if(k<.75)vx+=(Math.random()<.5?-1:1)*70*u;else{len.to=Math.max(SHORT*u,len.to*.45);later(look,1500)}
}
function act(move,times=1){const m=doc.moves[move];if(need(move)){doing={move,long:m.row.length/m.pace*times,end:clock+30};wake()}}
const waits=new Map(),later=(f,ms)=>{clearTimeout(waits.get(f));waits.set(f,setTimeout(f,ms))}

// Hands on
hit.addEventListener('pointerdown',e=>{if(e.button||calm)return;grab={off:[e.clientX-innerWidth/2-x,e.clientY-y],from:[e.clientX,e.clientY],far:0,at:[x,y]};hit.setPointerCapture(e.pointerId);hit.classList.add('held');squash.to=.08;reach=null;wake()})
hit.addEventListener('pointermove',e=>{if(!grab)return;grab.at=[e.clientX-innerWidth/2-grab.off[0],e.clientY-grab.off[1]];grab.far=Math.max(grab.far,Math.hypot(e.clientX-grab.from[0],e.clientY-grab.from[1]))})
const drop=()=>{if(!grab)return;hit.classList.remove('held');squash.to=0;thrown=grab.far>6;grab=null;wake();later(look,160)};let thrown=false
for(const k of ['pointerup','pointercancel','lostpointercapture'])hit.addEventListener(k,drop)
// A press gives him a snack, the next one music, and so on. While music plays anyway he cheers instead.
hit.addEventListener('click',async()=>{
 if(thrown){thrown=false;return}
 const move=['eat',DOING[busy]==='music'?'cheer':'music'][treat++%2];squash.vel+=4;vx+=(Math.random()<.5?-1:1)*18*u;if(!has(move))await sheet(doc.moves[move].sheet);act(move,{music:6,cheer:2}[move])
 if(calm)later(()=>{doing=null;wake()},2600)
})
hit.addEventListener('keydown',e=>{const d={ArrowLeft:-1,ArrowRight:1}[e.key];if(d&&!calm){e.preventDefault();vx+=d*90*u;wake()}})
// He reaches for a pointer that comes close on his free side.
if(!calm&&matchMedia('(hover:hover)').matches)addEventListener('pointermove',e=>{
 if(!out||grab||e.pointerType!=='mouse'||!has('aim'))return
 const a=turn/TURN,rx=(e.clientX-innerWidth/2-x)/u,ry=(e.clientY-y)/u,px=rx*Math.cos(a)+ry*Math.sin(a)-5.8,py=ry*Math.cos(a)-rx*Math.sin(a)-13.8,far=Math.hypot(px,py),angle=Math.atan2(px,py)*TURN,more=reach===null?0:3
 if(px>1&&far>7-more&&far<24+more&&angle>10-more&&angle<125+more){const n=doc.moves.aim.row.length-1;arm.to=Math.round(clamp((angle-10)/100)*n)/n;if(reach===null){arm.v=arm.to;arm.vel=0}reach=clock}else reach=null
},{passive:true})

// What the notch is busy with: the small animal in it already shows that, and he does the same.
const glance=()=>{const s=$('.who img',root)?.dataset.src||'';busy=/-([a-z]+)(-still)?\.webp/.exec(s)?.[1]||''}
new MutationObserver(glance).observe(root,{subtree:true,attributes:true,attributeFilter:['data-src']})
// Everything that changes the room he has.
// While it scrolls he only makes way. He comes back when it has come to rest.
let seen=0,stood=scrollY;const rested=()=>{pace=0;stood=scrollY;look()},soon=()=>{const t=performance.now();if(t-seen>50&&there()){seen=t;look()}later(rested,out?160:320)},notch=new MutationObserver(soon)
for(const e of [root,...$$('.pane',root)])notch.observe(e,{attributes:true,attributeFilter:['class']})
addEventListener('scroll',()=>{const t=performance.now(),dt=t-moved;if(dt>200)stood=scrollY;else if(dt>8){pace=pace*.4+(scrollY-stood)/dt*600;stood=scrollY}else return;moved=t;soon()},{passive:true});let moved=0;document.fonts?.ready.then(()=>later(look,60))
addEventListener('resize',()=>{if(there()){const s=u,k=biggest();resize(k);len.v*=k/s;nodes=[];wake()}soon()})

drift.gecko={ready,act,get state(){return {out:there(),move:now.name,x,y,u,rope:len.v,turn,shown:now.shown}},push(n){if(out&&!calm){vx+=n;wake()}},
 /** Whether he may be there. He still looks for room himself. ask: somebody wants him here and now, so he comes and stays until the page is scrolled. */
 down(v,ask){may=v;asking=ask?scrollY:null;ready.then(look,()=>{})}}
}
