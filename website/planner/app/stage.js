// Keeps the things on the cards alive: one clock for all of them, and only what somebody can see is drawn.
/** A thing: {step(dt, t, w, h), paint(g, w, h, t), point?(x, y, inside), hit?(x, y) -> anything, quiet?() -> true while it lies still}
    x and y of point() are 0..1 over the canvas, hit() gets pixels. A thing keeps no size of its own and never asks for a frame. */
export function createStage({motion=()=>true,slow=()=>false,report=e=>console.error(e)}={}){
  const all=new Set;let raf=0,last=0,T=0,paused=false,odd=false;
  const safe=(s,fn)=>{try{fn()}catch(e){if(!s.broken)report(e);s.broken=true}};
  function paint(s,dt){if(!s.w||!s.h||s.broken)return;safe(s,()=>{s.it.step?.(dt,T,s.w,s.h);s.g.setTransform(s.z,0,0,s.z,0,0);s.g.clearRect(0,0,s.w,s.h);s.it.paint(s.g,s.w,s.h,T)})}
  /** Without motion a thing is moved on unseen until it has come to rest, and then drawn once. */
  function settle(s){
    if(s.settling){s.more=true;return}   // A thing that says it is done asks for a new picture while it is still being moved on. It gets one afterwards.
    s.settling=true;try{for(let k=0;k<4;k++){s.more=false;if(!s.w||!s.h||s.broken)return;safe(s,()=>{for(let n=0;n<240;n++)s.it.step?.(1/60,T,s.w,s.h)});paint(s,0);if(!s.more)return}}finally{s.settling=false}
  }
  function fit(s){const b=s.canvas.getBoundingClientRect(),w=Math.round(b.width),h=Math.round(b.height),z=Math.min(2,(devicePixelRatio||1)*(w<520&&devicePixelRatio<1.5?1.5:1));if(!w||!h||w===s.w&&h===s.h&&z===s.z&&!s.away)return;s.away=false;s.w=w;s.h=h;s.z=z;s.canvas.width=Math.round(w*z);s.canvas.height=Math.round(h*z);motion()?paint(s,0):settle(s)}
  const sizes=new ResizeObserver(es=>{for(const e of es)if(e.target.stage)fit(e.target.stage)}),seen=new IntersectionObserver(es=>{for(const e of es){const s=e.target.stage;if(s){s.seen=e.isIntersecting;if(s.seen&&s.away)fit(s);if(s.seen&&!motion())settle(s);if(!s.seen)later()}}wake()},{rootMargin:'60px'});
  /** The picture of a thing on a page one has left. It takes memory of the graphics card, and is painted anew when somebody comes back. */
  function putAway(){for(const s of all)if(!s.seen&&!s.away&&s.w&&!s.canvas.getClientRects().length){s.away=true;s.canvas.width=s.canvas.height=0}}
  let tidy=0;const later=()=>{tidy||=setTimeout(()=>{tidy=0;putAway()},700)};
  const alive=()=>!paused&&motion()&&[...all].some(s=>s.seen&&!s.broken);
  function frame(ms){raf=0;const dt=Math.max(0,Math.min(.05,(ms-last)/1000||0));if(slow()&&dt<.03){raf=requestAnimationFrame(frame);return}last=ms;T+=dt;odd=!odd;for(const s of all)if(s.seen){if(s.every>1){s.late=(s.late||0)+dt;if(++s.n%s.every)continue;const d=s.late;s.late=0;s.it.quiet?.()||paint(s,d)}else if(!s.it.quiet?.())paint(s,dt)}for(const f of ticks)safe({},()=>f(T,dt));if(alive()||ticks.size&&!paused&&motion())raf=requestAnimationFrame(frame)}
  /** Without motion the pictures stand still, but the words go on: a clock counts, a breath turns, a day says its name under the pointer. */
  const say=()=>{for(const f of ticks)safe({},()=>f(T,0))};let slowly=0;const words=()=>{slowly||=setInterval(()=>{if(motion()||!ticks.size){clearInterval(slowly);slowly=0}else if(!paused)say()},250)};
  /** Only which part the pointer touches: no push that nothing would bring to rest. */
  const touch=(s,x,y,on)=>{if(!('hot' in s.it))return;const was=s.it.hot;safe(s,()=>{s.it.point?.(0,0,false);if(on)s.it.point?.(x,y,true)});if(s.it.hot!==was){settle(s);say()}};
  function wake(){if(!motion()&&ticks.size)words();if(!raf&&!paused&&motion()&&(alive()||ticks.size)){last=performance.now();raf=requestAnimationFrame(frame)}}
  const ticks=new Set;
  return{
    /** add(canvas, thing, {every: 2 draws every second frame, owner: where the pointer is heard}) -> {poke(), remove(), size()} */
    add(canvas,it,{every=1,owner=canvas.closest('.card')||canvas}={}){
      const s={canvas,it,every,n:0,g:canvas.getContext('2d'),w:0,h:0,z:1,seen:false};canvas.stage=s;all.add(s);sizes.observe(canvas);seen.observe(canvas);
      const at=e=>{const b=canvas.getBoundingClientRect();return[(e.clientX-b.x)/(b.width||1),(e.clientY-b.y)/(b.height||1)]},move=e=>motion()?safe(s,()=>it.point?.(...at(e),true)):touch(s,...at(e),true),leave=()=>motion()?safe(s,()=>it.point?.(0,0,false)):touch(s,0,0,false);owner.addEventListener('pointermove',move);owner.addEventListener('pointerleave',leave);
      return{it,poke(){s.broken=false;motion()?wake():settle(s)},hit(e){const b=canvas.getBoundingClientRect();return it.hit?.(e.clientX-b.x,e.clientY-b.y)},size:()=>[s.w,s.h],remove(){all.delete(s);sizes.unobserve(canvas);seen.unobserve(canvas);owner.removeEventListener('pointermove',move);owner.removeEventListener('pointerleave',leave)}};
    },
    /** fn(t, dt) before every drawn frame, for words that follow a thing. Without motion four times a second, with dt 0. Returns the way to stop it. */
    each(fn){ticks.add(fn);wake();return()=>ticks.delete(fn)},
    /** Something outside changed: motion, the light, the window. */
    again(){for(const s of all){s.broken=false;if(s.seen&&!motion())settle(s)}wake()},
    pause(on){paused=!!on;if(on){cancelAnimationFrame(raf);raf=0}else wake()},
    /** For tests: n frames of a sixtieth of a second, at once. */
    run(n){for(let k=0;k<n;k++){T+=1/60;for(const s of all)if(s.w)safe(s,()=>s.it.step?.(1/60,T,s.w,s.h));for(const f of ticks)safe({},()=>f(T,1/60))}for(const s of all)paint(s,0)},
    get time(){return T},broken:()=>[...all].filter(s=>s.broken).length,
  };
}
