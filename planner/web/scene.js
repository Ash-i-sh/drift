// The one living meadow. It exists once and is lent to the page that shows it: a card gets it with attach(), the page before gives it up.
import {clamp,mix} from './springs.js';
import {skyNow} from './state.js';
import {pick,createWatch} from './quality.js';
/** The hour the light of the meadow knows (sunrise 6.1, noon 12.5, golden 17, sunset 18.4, dark 19.7) for this minute of a real day, wherever and whenever that is. */
export function lightHour(sky,min){
  const h=min/60;if(!sky?.up||!sky?.down)return h;const noon=(sky.up+sky.down)/2,dark=sky.dark||sky.down+35,golden=Math.max(noon+30,sky.golden||sky.down-45),dawn=sky.up-(dark-sky.down);
  const p=[[0,0],[dawn,4.7],[sky.up,6.1],[noon,12.5],[golden,17],[sky.down,18.4],[dark,19.8],[1440,24]];for(let n=1;n<p.length;n++)if(min<=p[n][0]){const [a,x]=p[n-1],[b,y]=p[n];return b>a?mix(x,y,clamp((min-a)/(b-a))):y}return h;
}
/** The hour behind the choice "Sky" in the settings; '' is the real one. */
export const chosenHour=(name,real)=>({first:6.7,morning:9.4,golden:17.4,night:21.5})[name]??real;
/** What the hours before left on the ground: {wet, white}, each 0..1. Rain dries within three hours, snow stays while it is cold. */
export function ground(sky,now){
  let wet=0,white=0;for(const a of sky?.known&&sky.hours||[]){if(a.t>now)break;const cold=(a.temp??10)<=1.5;white=clamp(white*(cold?.995:.55)+(a.snow||0)*(cold?.5:.15));wet=clamp(Math.max(wet*.62,1-Math.exp(-(a.rain||0)/.5)))}return{wet,white};
}
export function createScene(ctx){
  const canvas=document.createElement('canvas');canvas.setAttribute('aria-hidden','true');let it=null,host=null,making=null,raf=0,last=0,T=0,paused=false,seen=true,peek=null,back=0,opts={},broken=false,late=0,flown=[],shown=false,asked='';const ears=new Set,watch=createWatch({limit:24,frames:240,share:.3});
  const size=new ResizeObserver(()=>{const b=host?.getBoundingClientRect();if(b?.width){fit(b);still()}}),eye=new IntersectionObserver(es=>{seen=es.at(-1).isIntersecting;run()}),fit=b=>it?.size(b.width,b.height,devicePixelRatio||1);
  /** 'still' without a graphics card, 'low' for a weak one, on battery, or when somebody chose it. With the choice "Still" the meadow is a picture, drawn once in a while. */
  const level=()=>{const own=ctx.look.level==='still'?'low':ctx.look.level||'auto',c=document.createElement('canvas'),g=c.getContext('webgl2',{failIfMajorPerformanceCaveat:false});if(!g)return'still';const d=g.getExtension('WEBGL_debug_renderer_info'),renderer=String(g.getParameter(d?d.UNMASKED_RENDERER_WEBGL:g.RENDERER)||'');g.getExtension('WEBGL_lose_context')?.loseContext();return pick({renderer,battery:!!ctx.look.battery,saved:own,width:1920,height:600})},real=()=>{const t=ctx.state.get();return chosenHour(ctx.look.sky||'',lightHour(t.sky,ctx.state.minute()))};
  const make=()=>making??=(async()=>{
    const l=broken?'still':level();if(l==='still'){broken=true;return null}   // Then the card keeps the plain sky of look.css.
    try{canvas.style.opacity=0;const m=await import('./meadow.js'),made=await m.meadow(canvas,{low:l==='low'});made.hour=made.want=peek??real();it=made;asked=ctx.look.level||'auto';weather(true);
      canvas.addEventListener('webglcontextlost',e=>{e.preventDefault();it=null;broken=true;cancelAnimationFrame(raf);raf=0;canvas.remove();if(host)root(host,true);tell()});
    }catch(e){console.warn('planner: no living meadow here: '+e.message);broken=true;canvas.remove()}
    return it;
  })();
  function weather(at){const t=ctx.state.get();if(!it)return;if(ctx.look.weather===false)return it.weather(null,at);const now=ctx.state.now();it.weather({...skyNow(t.sky,now),...ground(t.sky,now),south:t.sky?.lat<0},at)}
  /** The meadow knows how dark it is only while it is drawn. On every other page the hour says it. */
  const tell=()=>{if(back&&performance.now()>back){back=0;peek=null}const night=it&&host&&(alive()||!ctx.motion)?it.dark:(h=>h<5.4||h>19.2)(peek??real());for(const fn of ears)try{fn({hour:peek??real(),night,at:it?.sunAt||null,living:!!it})}catch(e){console.error(e)}};
  function frame(ms){raf=0;const gap=ms-last,dt=Math.min(.05,gap/1000||0);if((ctx.look.battery||ctx.slow)&&dt<.03){raf=requestAnimationFrame(frame);return}last=ms;step(dt);if(!ctx.slow&&!ctx.look.battery&&watch.frame(gap)==='down')it.lower();if(alive())raf=requestAnimationFrame(frame)}
  function step(dt){T+=dt;if(back&&performance.now()>back){back=0;peek=null}it.want=peek??real();it.step(T,dt);tell()}
  const alive=()=>it&&host&&seen&&!paused&&ctx.motion;
  function run(){if(alive()&&!raf){last=performance.now();watch.reset();raf=requestAnimationFrame(frame)}else if(!alive()){cancelAnimationFrame(raf);raf=0}}
  /** Without motion: one quiet picture of this moment, drawn again when something changed. */
  function still(){if(!it||!host||ctx.motion&&!paused)return run();clearTimeout(late);late=setTimeout(()=>{if(!it)return;it.hour=it.want=peek??real();it.view(opts.view||'wide',true);for(let n=0;n<150;n++)it.move(T+=1/30,1/30);it.draw();tell()},30)}
  function fly(at){if(!it)return;const all=ctx.state.get().life?.habits||[];flown.forEach((on,j)=>{const k=it.kites[j];if(!k)return;const there=!all.length||j<all.length;k.on=!!on;k.bows=all[j]?.row||0;if(at){k.out=on?.98:0;k.seen=there?1:0}k.there=there});it.arrange()}
  return{
    /** Puts the meadow into this card, behind its words. Until it is there the card keeps the plain sky of its hour, so that the words can be read. view: 'wide' (Today) or 'near' (among the kites). room: [x0, y0, x1, y1] of the card (0..1), where the kites near by may fly. */
    async attach(card,more={}){host=card;opts=more;card.prepend(canvas);size.disconnect();size.observe(card);eye.disconnect();eye.observe(card);root(card,!it||!shown);await make();if(host!==card||!it)return;const first=!shown;shown=true;it.room(more.room||null);const b=card.getBoundingClientRect();if(b.width)fit(b);it.view(more.view||'wide',first||!ctx.motion);fly(first);still();run();if(first){it.step(T+=1/60,1/60);if(ctx.motion)canvas.animate([{opacity:0},{opacity:1}],{duration:500,easing:'ease-out'}).onfinish=()=>root(card,broken);else root(card,false);canvas.style.opacity=''}else root(card,false);tell()},
    detach(card){if(host!==card)return;host=null;size.disconnect();eye.disconnect();run()},
    /** kites([true,false,...]): which of the eight are up. at once: without the flight. Their bows, one for each day in a row, come with the habits. */
    kites(list,at){flown=list;fly(at);still()},
    /** Where the kites near by may fly, when the words need another place. */
    room(a){opts={...opts,room:a};it?.room(a);still()},
    point(x,y,on){it?.point(x,y,on)},
    /** Which kite is at this place of the card, or -1; hot(n) lights one up. */
    hit(x,y){return it?it.hit(x,y):-1},hot(n){it?.kites.forEach((k,j)=>k.hot=j===n);if(!ctx.motion)still()},
    /** Another hour for a while: it comes back to the real one by itself after some seconds. null: now. */
    peek(h){peek=h==null?null:clamp(h,4.7,23.4);back=h==null?0:performance.now()+9000;still();if(!alive())tell()},get hour(){return peek??real()},get living(){return!!it},
    /** fn({hour, night, at:[x,y] of the sun, living}) at every picture. */
    on(fn){ears.add(fn);tell();return()=>ears.delete(fn)},
    again(){const own=ctx.look.level||'auto';if(it&&own!==asked){asked=own;it.lower(own==='low'||own==='still')}weather();still();run();if(!alive())tell()},pause(on){paused=!!on;run()},
    run(n){if(it)for(let k=0;k<n;k++)step(1/60)},canvas,
  };
  setInterval(()=>{if(!alive())tell()},5000);   // So that evening comes to every page.
  function root(card,plain){card.toggleAttribute('data-plain',plain)}
}
