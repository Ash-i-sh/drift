// Starts the real planner of Drift on a web page. In Drift the page talks to the program; here it talks to a stand-in that lives in this tab.
// Nothing is kept anywhere and nothing is sent: after a reload the example begins anew.
import {FIRST,LATER} from './files.js';
const root=document.documentElement,$=id=>document.getElementById(id),small=matchMedia('(max-width:599px)');
const PAGES=['today','week','habits','health','goals','home','money','books','journal','calm','year','settings'],asked=()=>{const a=location.hash.slice(1).toLowerCase();return PAGES.includes(a)?a:''};
/** The bar at the top, until somebody closes it. The page gets its room. */
$('demo-shut').addEventListener('click',()=>{$('demo').remove();root.dataset.bar='off';document.querySelector('#rail button')?.focus({preventScroll:true})});

// ---- a phone: first the film, the page itself when somebody wants it
function gate(title,say){
  if(title){$('gate-title').textContent=title;$('gate-say').textContent=say;$('anyway').hidden=true;delete root.dataset.go;root.dataset.gate='';$('wait').hidden=true}
  const v=$('tour'),still=new Image,no=()=>{v.hidden=$('film').hidden=true};if(v.src)return;v.hidden=$('film').hidden=false;v.addEventListener('error',no);const cut='../assets/planner/tour'+(small.matches?'-phone':'');if(small.matches){v.width=720;v.height=900}
  still.onerror=no;v.poster=still.src=cut+'.jpg';v.src=cut+'.mp4';
}
$('anyway').addEventListener('click',()=>{$('tour').pause();begin()});
small.addEventListener('change',()=>{if(!small.matches)begin()});

// ---- the planner
let begun=false;
/** Asks for files ahead of the moment they are needed. They then lie in the memory of the page, also without a connection. */
const ahead=list=>Promise.all(list.map(a=>new Promise(done=>{const l=document.createElement('link');l.rel='modulepreload';l.href=a;l.onload=l.onerror=done;document.head.append(l)})));
async function begin(){
  if(begun)return;begun=true;root.dataset.go='';const page=asked();if(page&&page!=='today')root.dataset.wait=page;ahead(FIRST);
  try{
    const [{start},{createFake},{example},{gap,isoOf},{pick}]=await Promise.all([import('./app/main.js'),import('./drift/fake.js'),import('./example.js'),import('./drift/fakelife.js'),import('./app/quality.js')]),habit=await import('./app/habit.js');
    const clock24=!new Intl.DateTimeFormat(undefined,{hour:'numeric'}).resolvedOptions().hour12,fake=createFake(example(new Date(),{clock24})),{drift}=fake;
    /** The clock of the example is the clock of the visitor, also after midnight and after a night asleep. */
    const time=()=>{const d=new Date(),min=d.getHours()*60+d.getMinutes(),m=drift.model();for(let n=gap(m.date,isoOf(d));n>0;n--)drift.midnight();if(m.now!==min)drift.at(min)};time();
    const going=start(exact(fake));if(root.dataset.wait)drift.open({view:page});   // As when somebody comes from a line in the notch.
    const {ctx,link,state,made}=await going;globalThis.planner={ctx,link,state,made};globalThis.fake=fake;follow(ctx);answer(ctx,link,drift);flock(state,habit.kite);setTimeout(()=>{root.dataset.picture=''},draws(pick)?7000:0);
    setInterval(time,1000);document.addEventListener('visibilitychange',time);$('wait').hidden=true;setTimeout(()=>{delete root.dataset.wait},4000);
    (globalThis.requestIdleCallback||(f=>setTimeout(f,600)))(all,{timeout:3000});
  }catch(e){console.error(e);delete root.dataset.wait;gate('This browser cannot show the demo.','The planner itself does not need a browser: in Drift it is a window on a Windows computer.')}
}
/** Whether this browser can draw the living meadow. Where it cannot, and where the meadow is long in coming, a picture of it stands there. */
function draws(pick){
  const g=document.createElement('canvas').getContext('webgl2');if(!g)return false;const d=g.getExtension('WEBGL_debug_renderer_info'),renderer=String(g.getParameter(d?d.UNMASKED_RENDERER_WEBGL:g.RENDERER)||'');
  g.getExtension('WEBGL_lose_context')?.loseContext();return pick({renderer})!=='still';
}
/** The address names the page, so that a link can lead to it, and the button for going back leads to the site at once. */
function follow(ctx){
  const go=()=>{const a=asked();if(a&&a!==ctx.page)ctx.go(a)},told=()=>{const a=root.dataset.page;if(root.dataset.wait&&root.dataset.wait!==a)return;delete root.dataset.wait;const name=ctx.words.pages[a];document.title=`${name}, the planner of Drift`;if(asked()!==a&&(location.hash||a!=='today'))history.replaceState(null,'','#'+a)};
  addEventListener('hashchange',go);new MutationObserver(told).observe(root,{attributeFilter:['data-page']});told();
}
/** The stand-in counts in whole minutes. A focus that begins at twenty seconds past still has its full length here. */
function exact({post,listen}){
  let late=0;return{post(m){if(m.do==='focus.start')late=new Date().getSeconds();post(m)},listen:fn=>listen(m=>{const t=m.name==='timer'?m.data:m.topics?.timer;if(t?.until)t.until+=late;fn(m)})};
}
/** Over the picture of the meadow the kites are pictures too: up when the habit is done, in the grass when it is not. */
function flock(state,kite){
  // From the left and from the top, in parts of the card. The words stand on the left, the sun above the middle.
  const UP=[[.69,.36],[.8,.17],[.9,.32],[.96,.13],[.55,.5],[.77,.52],[.86,.55],[.46,.19]],all=new Map;
  // A page is made when somebody opens it, so its card is looked for each time.
  const draw=()=>{const list=state.get().life?.habits||[];for(const hero of document.querySelectorAll('#page-today .hero,#page-habits .hero'))if(!all.has(hero)){const sky=document.createElement('div');sky.className='flock';sky.setAttribute('aria-hidden','true');hero.prepend(sky);all.set(hero,[sky,[]])}
  for(const [sky,made] of all.values())UP.forEach(([x,y],n)=>{
    const a=list[n];let b=made[n];if(!b){
      if(!a)return;b=made[n]=document.createElement('div');const foot=x-.035-.012*(n%3),line=document.createElementNS('http://www.w3.org/2000/svg','svg'),i=document.createElement('i');
      line.setAttribute('viewBox','0 0 100 100');line.setAttribute('preserveAspectRatio','none');line.innerHTML=`<path d="M${x*100} ${y*100}Q${x*100-1} ${y*50+44} ${foot*100} ${86+n%3*3}"/>`;i.append(kite(n));b.append(line,i);
      for(const [k,v] of Object.entries({x,y,foot,ground:.85+n%3*.03,turn:n%2?104:-98,beat:4+n%5*.7,big:1.12-.07*(n%4)}))b.style.setProperty('--'+k,v);sky.append(b);
    }
    b.hidden=!a;b.toggleAttribute('data-up',!!a?.done);
  })};
  state.on(draw);new MutationObserver(draw).observe(root,{attributeFilter:['data-page']});
}
/** What Drift does outside of this window. */
function answer(ctx,link,drift){
  let run=null;const count=()=>{const n=Math.floor(Math.min(Date.now()/1000-run.from,run.long)/60);run=null;if(n>0){const m=drift.model();(m.log[m.date]??={done:0,focus:0,rest:0,line:''}).focus+=n;drift.look({})}};
  link.onDone((what,args)=>{
    if(what==='meeting.join')ctx.say('Drift opens the meeting in your browser here. This one is only an example.');
    if(what==='focus.start'){if(run)count();run={from:Date.now()/1000,long:args.mins*60}}if(what==='focus.stop'&&run)count();
  });
  setInterval(()=>{if(run&&Date.now()/1000>=run.from+run.long){drift.act('focus.stop');count();ctx.say('Focus complete.')}},1000);
}
/** The other pages, once the first one stands. */
async function all(){
  const rest=ahead(LATER);
  try{const r=await fetch('app/sound.worker.js');if(r.ok)globalThis.demoKitchen=URL.createObjectURL(new Blob([await r.text()],{type:'text/javascript'}))}catch{}await rest;
  root.dataset.whole='yes';
}
// Until the planner knows its own light: dark at night, and on a phone as the phone has it.
{const h=new Date().getHours();root.toggleAttribute('data-night',small.matches?matchMedia('(prefers-color-scheme:dark)').matches:h<6||h>18)}
if(small.matches)gate();else begin();
