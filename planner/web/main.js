// The planner's page: builds ctx, waits for Drift's topics, turns the pages and spreads keys, light and sizes.
// A page that is missing or broken costs only itself. index.html starts it (body data-app); tests import the parts.
import {createLink,bridge} from './link.js';
import {createState} from './state.js';
import {W} from './words.js';
import {el,icon,button,sheet} from './ui.js';
import {createStage} from './stage.js';
import {createScene} from './scene.js';
import {openPlus} from './plus.js';
const root=document.documentElement,$=id=>document.getElementById(id);
/** Name, icon and order of the pages. The file is pages/<name>.js and has create(root, ctx) -> {show(topics, names), hide?, open?({id,date}), key?(e), resize?}. */
export const PAGES=['today','week','habits','health','goals','home','money','books','journal','calm','year','settings'];
/** What Drift and older links call a page. */
const OLD={day:'today',list:'today',life:'health',rest:'calm',breathe:'calm',sound:'calm',sky:'settings',now:'today',tasks:'today'};
const safe=fn=>{try{return fn()}catch(e){console.error(e);return undefined}};

/** ctx, what every page gets:
    link, state (get, on, wish, now, minute), words, stage, scene, look, motion, page
    act(command, args, patch): shows the change at once, asks Drift, takes it back when Drift says no. Returns a promise.
    ask(command, args): only asks.   go(page, {id, date})   say(text)   undo(token, text), or all tokens of one save in a list   sheet({...})   plus(text) */
export function createCtx({link,state}){
  const less=matchMedia('(prefers-reduced-motion: reduce)'),history=[];let gone=0,ctx=null;   // Of each save the tokens, which go back together.
  const sorry=e=>e.say||(e.error==='late'?W.late:W.wrong),known=t=>history.some(a=>a.includes(t)),forget=t=>{const n=history.findIndex(a=>a.includes(t));if(n>=0&&!(history[n]=history[n].filter(a=>a!==t)).length)history.splice(n,1)};
  function note(text,tokens){
    const p=$('note');if(!p||!text||document.querySelector('dialog[open]')&&!tokens)return;clearTimeout(gone);p.replaceChildren(el('span','',text));if(tokens)p.append(button(W.undo,()=>{delete p.dataset.on;ctx.undo.back(tokens)},{kind:'link'}));p.dataset.on='';
    const leave=()=>{gone=setTimeout(()=>{p.contains(document.activeElement)||p.matches(':hover')?leave():delete p.dataset.on},tokens?8000:4500)};leave();
  }
  /** What a sheet keeps is asked for until Drift answers: nothing is written twice, and the words stay in sight until they are kept. */
  const calm=o=>{const with_=fn=>fn&&(v=>link.patiently(()=>fn(v),()=>s.tell(W.slow))),s=sheet({...o,onSave:with_(o.onSave),onRemove:with_(o.onRemove)});return s};
  ctx={
    link,state,words:W,page:'',scene:null,sheet:calm,slow:false,
    get look(){return state.get().look||{}},get motion(){return ctx.look.motion!==false&&ctx.look.level!=='still'&&!less.matches},
    act:(what,args={},patch)=>state.wish(what,args,patch),ask:(what,args={})=>link.call(what,args),
    say:text=>note(text),undo(tokens,text=''){const all=[tokens].flat().filter(Boolean);if(all.length>1||all.length&&!known(all[0])){all.forEach(forget);history.push(all)}note(text,all.length?all:null)},
    go:()=>{},plus:text=>openPlus(ctx,text),
  };
  ctx.stage=createStage({motion:()=>ctx.motion,slow:()=>!!ctx.look.battery||ctx.slow});
  /** Takes back the last save, or the one with these tokens: its last part first. */
  ctx.undo.back=async tokens=>{
    const all=[tokens??history.at(-1)??[]].flat();if(!all.length)return note(W.nothingToUndo);all.forEach(forget);
    const l=(await Promise.allSettled(all.toReversed().map(token=>link.call('undo',{token})))).map(a=>a.reason),no=l.find(Boolean),late=all.filter((_,n)=>l[all.length-1-n]?.later);if(!no)return note(W.undone);note(sorry(no));
    if(late.length){history.push(late);Promise.all(l.map(e=>e?.later)).then(()=>note(W.undone),()=>{})}   // Not lost: the key tries it once more.
  };
  link.onDone((what,args,data)=>{if(what==='undo')forget(args.token);if(data.undo&&!known(data.undo)){history.push([data.undo]);if(history.length>20)history.shift()}});
  state.onRefused(e=>{note(sorry(e));e.later?.then(r=>r.undo&&ctx.undo(r.undo,W.kept),()=>{})});less.addEventListener('change',()=>ctx.again?.());
  return ctx;
}

const SIGN={min:'<path d="M0 5.5h10"/>',max:'<path d="M.5.5h9v9h-9z"/>',restore:'<path d="M.5 2.5h7v7h-7zM2.5 2.5v-2h7v7h-2"/>',close:'<path d="M0 0l10 10M10 0L0 10"/>'};
const sign=name=>document.importNode(new DOMParser().parseFromString(`<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 10 10" aria-hidden="true">${SIGN[name]}</svg>`,'image/svg+xml').documentElement,true);
/** The window's own edge and the row of pages at the left. */
export function createFrame(ctx,pages=PAGES){
  const {link}=ctx,top=$('top'),rail=$('rail'),frame=(id,name,label,word)=>{const b=el('button','edge','',{id,type:'button','aria-label':label,title:label});b.append(sign(name));b.addEventListener('click',()=>link.window(word));return b};
  const max=frame('grow','max',W.maximise,'max');top.replaceChildren(el('div','','',{id:'drag'}),el('p','steady','',{id:'steady',role:'status',hidden:true}),frame('small','min',W.minimise,'min'),max,frame('shut','close',W.close,'close'));
  const plus=button(W.plusLabel,()=>ctx.plus(),{kind:'plus',name:'add'}),list=el('div','list'),all={};
  for(const p of pages){const b=el('button','','',{type:'button','data-page':p,title:W.pages[p]});b.append(icon(p==='settings'?'setup':p),el('span','',W.pages[p]));b.addEventListener('click',()=>ctx.go(p));all[p]=b;(p==='settings'?rail:list).append(b)}
  rail.prepend(plus,list);
  link.onWindow(v=>{if(v!=='Maximized'&&v!=='Normal')return;const big=v==='Maximized';root.dataset.host=big?'max':'window';max.replaceChildren(sign(big?'restore':'max'));max.title=big?W.restore:W.maximise;max.setAttribute('aria-label',max.title)});
  const steady=()=>{const p=$('steady'),t=ctx.state.get(),text=!link.live()&&t.day?W.away:t.saved?.ok===false?t.saved.say||W.unsaved:'';if(p.textContent!==text)p.textContent=text;p.hidden=!text};link.onLive(steady);ctx.state.on((t,names)=>{if(names.includes('saved'))steady()});
  return{chosen(page){for(const p in all)p===page?all[p].setAttribute('aria-current','page'):all[p].removeAttribute('aria-current');const b=all[page];if(b&&list.contains(b))b.scrollIntoView({block:'nearest'})}};
}

export async function start(pipe=bridge()){
  if(!pipe){$('pages').append(el('p','alone',W.outside));root.dataset.ready='alone';return null}
  if(globalThis.chrome?.webview)root.dataset.host='window';else if(globalThis.webkit?.messageHandlers?.drift)root.dataset.host='mac';
  const link=createLink(pipe),state=createState(link),ctx=createCtx({link,state}),box=$('pages'),made={},wait=el('p','alone',W.waiting),slow=setTimeout(()=>box.append(wait),700);document.title=W.title;
  await new Promise(go=>{const off=state.on(t=>{if(t.day&&t.look&&t.tasks)queueMicrotask(()=>{off();go()})})});clearTimeout(slow);wait.remove();W.set(ctx.look);
  ctx.scene=createScene(ctx);const frame=createFrame(ctx);let place='',wish=0,date=state.get().day.date;
  // ---- the light of the page follows the hour, unless somebody chose one
  let night=false;const theme=()=>{const own=ctx.look.theme,on=own==='dark'||own!=='light'&&night;if(on!==root.hasAttribute('data-night'))root.toggleAttribute('data-night',on)};
  ctx.scene.on(l=>{night=l.night;theme()});ctx.isNight=()=>root.hasAttribute('data-night');
  ctx.again=()=>{root.dataset.motion=ctx.motion?'on':'off';root.toggleAttribute('data-big',ctx.look.big===true);theme();ctx.stage.again();ctx.scene.again()};ctx.again();
  // ---- pages are made when they are first needed, and stay
  const load=name=>made[name]??=(async()=>{const s=el('section','page','',{id:`page-${name}`,'aria-label':W.pages[name],hidden:true});box.append(s);try{const m=await import(`./pages/${name}.js`);const v=await m.create(s,ctx);return{...v,box:s,raw:v}}catch(e){console.error(`planner: page ${name}: ${e.stack||e}`);s.append(el('p','alone',W.noPage));return{box:s,show(){},raw:{}}}})();
  ctx.go=async (name,more)=>{
    name=OLD[name]||name;if(!PAGES.includes(name))return false;const mine=++wish,v=await load(name);if(mine!==wish)return true;
    if(ctx.page!==name){const old=made[ctx.page]&&await made[ctx.page];const held=old?.box.contains(document.activeElement),word=$('note');if(old){old.top=box.scrollTop;safe(()=>old.raw.hide?.());old.box.hidden=true}if(word&&!word.querySelector('button'))delete word.dataset.on;   // What was said was about that page. What can be taken back still can.
      ctx.page=name;root.dataset.page=name;v.box.hidden=false;let n=0;for(const c of v.box.querySelectorAll('.card'))c.style.setProperty('--n',Math.min(9,n++));safe(()=>v.raw.show?.(state.get(),Object.keys(state.get()),true));frame.chosen(name);box.scrollTop=more?0:v.top||0;if(held){v.box.tabIndex=-1;v.box.focus({preventScroll:true})}}
    if(more&&(more.id||more.date||more.session))safe(()=>v.raw.open?.(more));return true;
  };
  // ---- what changes goes to the page that is seen
  state.on((t,names)=>{if(names.includes('look')){W.set(t.look);ctx.again()}else if(names.includes('sky')||names.includes('day'))ctx.scene.again();if(t.day&&t.day.date!==date){date=t.day.date;for(const p of Object.values(made))p.then(v=>safe(()=>v.raw.newday?.(t)))}const p=made[ctx.page];p?.then?.(v=>{if(!v.box.hidden)safe(()=>v.raw.show?.(t,names,false))})});
  const seen=()=>!document.hidden&&!['Hidden','Minimized','Covered'].includes(place),shown=()=>{ctx.stage.pause(!seen());ctx.scene.pause(!seen())};document.addEventListener('visibilitychange',shown);link.onWindow(v=>{place=v;shown()});
  let rest=0;const awake=()=>{clearTimeout(rest);ctx.slow=false;rest=setTimeout(()=>{ctx.slow=true},30000)};for(const k of ['pointermove','pointerdown','keydown','wheel'])addEventListener(k,awake,{passive:true});awake();   // Nobody touches it: half the pictures are enough.
  addEventListener('resize',()=>made[ctx.page]?.then?.(v=>safe(()=>v.raw.resize?.())));
  // ---- keys
  const wrote=new WeakMap;addEventListener('input',e=>wrote.set(e.target,e.target.value),true);   // What somebody left in a field. A field the page has emptied is not in step with it.
  addEventListener('keydown',async e=>{
    if(e.isComposing||e.defaultPrevented)return;const field=e.target.closest?.('input,textarea,[contenteditable]'),ctrl=(e.ctrlKey||e.metaKey)&&!e.altKey,took=()=>e.preventDefault();
    if(ctrl&&!e.shiftKey&&/^(Digit|Numpad)\d$/.test(e.code)){took();if(document.querySelector('dialog[open]'))return;const n=+e.code.at(-1);return ctx.go(PAGES[n?n-1:9])}
    if(ctrl&&!e.shiftKey&&e.key.toLowerCase()==='z'&&!document.querySelector('dialog[open]')&&!(field&&(field.value||wrote.get(field)===''&&document.queryCommandEnabled('undo')))){took();return ctx.undo.back()}   // Whoever has just emptied a field wants its words back.
    if(ctrl&&!e.shiftKey&&e.code==='KeyF'&&ctx.page==='journal'&&!document.querySelector('dialog[open]')){took();return ctx.go('journal',{id:'find'})}
    if(ctrl&&['KeyF','KeyG','KeyP','KeyS','KeyR','KeyU','KeyJ'].includes(e.code)){took();return}   // Nothing of a web browser may open here.
    if(document.querySelector('dialog[open]'))return;if(ctrl&&(e.code==='KeyN'||e.code==='KeyK')){took();return ctx.plus()}
    const v=made[ctx.page]&&await Promise.resolve(made[ctx.page]);if(safe(()=>v?.raw.key?.(e)))return;
    if(e.key==='Escape'&&ctx.page!=='today'&&!field)return ctx.go('today');
    if(!field&&!ctrl&&!e.altKey&&[...e.key].length===1&&/\p{L}/u.test(e.key)&&!e.target.closest?.('[role=slider]'))ctx.plus(e.key);   // Typing begins to write, wherever one is.
  });
  addEventListener('contextmenu',e=>{if(!e.target.closest?.('input,textarea'))e.preventDefault()});addEventListener('dragover',e=>e.preventDefault());addEventListener('drop',e=>e.preventDefault());
  await ctx.go('today');link.window('ready');link.onOpen(({view,...more})=>{if(view)ctx.go(view,more)});
  await document.fonts.ready;root.dataset.ready='yes';
  // Hidden, the window lets the page draw until it says "warm", so the first picture is there before anybody asks for it.
  let n=0;const warm=()=>{if(++n<6)return requestAnimationFrame(warm);clearTimeout(late);link.window('frame');link.window('warm')},late=setTimeout(()=>{n=9;link.window('frame');link.window('warm')},2500);requestAnimationFrame(warm);
  return{ctx,link,state,made};
}
if(document.body?.dataset.app!==undefined)start().then(a=>{globalThis.planner=a});
