// Goals: every one a balloon over the morning valley, and a card with its steps. A step that is done lets a sandbag go, and the balloon climbs.
import {el,button,card,tick,rows} from '../ui.js';
import {W} from '../words.js';
import {balloons,alone,clothsOf,CLOTHS} from '../objects/balloons.js';
const put=(e,t)=>{t=String(t??'');if(e.textContent!==t)e.textContent=t;e.hidden=!t},cap=t=>t?t[0].toUpperCase()+t.slice(1):t,lines=t=>String(t).split('\n').map(a=>a.trim().replace(/\s+/g,' ').slice(0,120)).filter(Boolean),MOST=40;

// ---- rules without a page
const utc=iso=>{const [y,m,d]=iso.split('-').map(Number);return new Date(Date.UTC(y,m-1,d))},isoOf=d=>d.toISOString().slice(0,10),MONTHS=W.months.map(a=>a.toLowerCase());
/** Reads a date in plain words: "30 January", "28.3.", "2027-03-28", "by March", "in 3 weeks". Without a year the next one that comes. '' for nothing, null when it is no date. */
export function readDate(text,today){
  const s=String(text).trim().toLowerCase().replace(/^(by|before|until|on|the)\s+/,'').replace(/^the\s+/,'').replace(/,/g,' ').replace(/\s+/g,' ');if(!s)return'';const Y=+today.slice(0,4),p=n=>String(n).padStart(2,'0');let m;
  const make=(y,mo,d)=>{if(!(mo>=1&&mo<=12))return null;let r=`${y??Y}-${p(mo)}-${p(d)}`;const ok=a=>!isNaN(utc(a))&&isoOf(utc(a))===a;if(!ok(r))return null;if(y==null&&r<today){r=`${Y+1}${r.slice(4)}`;if(!ok(r))return null}return r},month=a=>a.length<3?0:MONTHS.findIndex(b=>b.startsWith(a)||a==='sept'&&b==='september')+1,year=a=>a?+a:null;
  if(s==='today')return today;if(s==='tomorrow')return W.plus(today,1);if(m=/^(\d{4})-(\d{1,2})-(\d{1,2})$/.exec(s))return make(+m[1],+m[2],+m[3]);if(m=/^(\d{1,2})[./](\d{1,2})[./]?(\d{4})?$/.exec(s))return make(year(m[3]),+m[2],+m[1]);
  if(m=/^(\d{1,2})(?:st|nd|rd|th|\.)?(?: of)? ([a-z]+)\.?(?: (\d{4}))?$/.exec(s))return make(year(m[3]),month(m[2]),+m[1]);if(m=/^([a-z]+)\.? (\d{1,2})(?:st|nd|rd|th)?(?: (\d{4}))?$/.exec(s))return make(year(m[3]),month(m[1]),+m[2]);
  if(m=/^in (a|an|\d{1,3}) (day|week|month|year)s?$/.exec(s)){const n=+m[1]||1,d=utc(today);if(m[2]==='month'||m[2]==='year')d.setUTCMonth(d.getUTCMonth()+n*(m[2]==='year'?12:1));else d.setUTCDate(d.getUTCDate()+n*(m[2]==='week'?7:1));return isoOf(d)}
  if((m=/^(?:(?:the )?end of )?([a-z]+)(?: (\d{4}))?$/.exec(s))&&month(m[1])){const mo=month(m[1]),y=m[2]?+m[2]:mo<+today.slice(5,7)?Y+1:Y;return isoOf(new Date(Date.UTC(y,mo,0)))}return null;
}
/** The list with one thing at another place. */
export function moved(list,from,to){const a=[...list],[x]=a.splice(from,1);a.splice(Math.max(0,Math.min(to,a.length)),0,x);return a}
/** Written lines as steps: a line keeps the step it was, wherever it stands now and when its words were changed, so what is done stays done. */
export function matched(old,texts){
  const used=new Set,out=texts.map(text=>{const s=old.find(s=>s.text===text&&!used.has(s.id));if(s)used.add(s.id);return s?{id:s.id,text}:{text}}),at=id=>old.findIndex(s=>s.id===id);
  out.forEach((s,n)=>{if(s.id)return;let a=-1,b=old.length;for(let k=n-1;k>=0;k--)if(out[k].id){a=at(out[k].id);break}for(let k=n+1;k<out.length;k++)if(out[k].id){b=at(out[k].id);break}const was=old.find((o,k)=>k>a&&k<b&&!used.has(o.id));if(was){used.add(was.id);s.id=was.id}});return out;
}

export function create(root,ctx){
  const {state,stage}=ctx,get=()=>state.get(),today=()=>get().day.date,list=()=>get().goals?.list||[],goalOf=id=>list().find(g=>g.id===id),taskOf=s=>s.task?get().tasks.find(a=>a.id===s.task&&!a.done):null,gone=new Set,sailed=g=>full(g)&&(g.sailed||gone.has(g.id)),full=g=>g.steps.length>0&&g.done===g.steps.length;let cloths=new Map;
  const lift=g=>({id:g.id,cloth:cloths.get(g.id)??0,part:g.steps.length?g.done/g.steps.length:0,left:g.steps.length-g.done,all:g.steps.length});
  // ---- what is said
  const by=iso=>`${iso>=today()?'By':'The date was'} ${W.day(iso)}${Math.abs(W.gap(today(),iso))>300?' '+iso.slice(0,4):''}`,dayOfDone=g=>{const t=Math.max(...g.steps.map(s=>s.done||0)),d=new Date(t*1000);return t>1e6?`${d.getDate()} ${W.months[d.getMonth()]}${d.getFullYear()===+today().slice(0,4)?'':' '+d.getFullYear()}`:''};
  const state_=g=>!g.steps.length?'No steps yet':full(g)?`${g.steps.length===1?'The one step is done':`All ${W.number(g.steps.length).toLowerCase()} steps done`}`:`${g.done} of ${g.steps.length} steps`,when=g=>full(g)?dayOfDone(g)&&`The last on ${dayOfDone(g)}`:g.date?by(g.date):'';
  const dayWords=t=>{const d=t?.spot?.date||t?.date,at=t?.spot?.at??t?.at;return d?`${cap(W.near(d,today()))}${at!=null?' at '+W.clock(at):''}`:''};

  // ---- the valley with all balloons. Its words stand on the clear sky at the left.
  const hero=card({cls:'hero over',label:'Your goals as balloons'}),canvas=el('canvas','','',{'aria-hidden':'true'}),hello=el('div','hello'),line=el('p'),who=el('b'),how=el('span'),fresh=button('A new goal',()=>write());line.append(who,how);hello.append(el('h1','','Goals'),line,fresh);hero.root.prepend(canvas);hero.root.append(hello);
  const air=balloons({get night(){return ctx.isNight()},get still(){return!ctx.motion},free:()=>{const w=hero.root.clientWidth;return w>=860?[hello.offsetLeft+hello.offsetWidth+24,0]:[0,fresh.offsetTop+hello.offsetTop+fresh.offsetHeight]}}),flock=stage.add(canvas,air),flight=el('div','flight');
  let told=null;function tell(id=''){const g=id&&goalOf(id);air.hot=id;canvas.style.cursor=g?'pointer':'';if(id===told)return;told=id;
    if(g){put(who,g.name);put(how,[state_(g),when(g)].filter(Boolean).join('. ')+'.'+(full(g)||!g.steps.length?'':` Next: ${g.steps.find(s=>!s.done).text.replace(/[.!?]?$/,a=>a||'.')}`));return}
    const l=list().filter(g=>!sailed(g)),up=l.filter(g=>g.done).length,soon=l.filter(g=>g.date>=today()&&!full(g)).sort((a,b)=>a.date<b.date?-1:1)[0];put(who,'');put(how,!l.length?'Something that takes longer than a day. Name it, write down the first steps, and with every step you do its balloon climbs.':`${up===l.length?l.length===1?'Your balloon is in the air':l.length===2?'Both balloons are in the air':`All ${W.number(l.length).toLowerCase()} balloons are in the air`:up?`${W.number(up)} of ${W.number(l.length).toLowerCase()} balloons ${up===1?'is':'are'} in the air`:l.length===1?'Your balloon stands on the grass':'All balloons stand on the grass'}. Every step you do lets a sandbag go, and it climbs.${soon?` The next date is ${by(soon.date).slice(3).replaceAll(' ','\u00a0')}, for ${soon.name.length>40?soon.name.slice(0,38).trim()+'…':soon.name}.`:''}`)}
  const spot=e=>flock.hit(e);hero.root.addEventListener('pointermove',e=>tell(e.target.closest('button')?'':spot(e)));hero.root.addEventListener('pointerleave',()=>tell());canvas.addEventListener('click',e=>{const id=spot(e);if(id&&goalOf(id))reveal(id)});
  let shown=0;function reveal(id){const c=[flight,past].map(a=>a.querySelector(`:scope>[data-key="${CSS.escape(id)}"]`)).find(Boolean);if(!c)return false;c.scrollIntoView({block:c.offsetHeight>innerHeight-60?'start':'center',behavior:ctx.motion?'smooth':'auto'});for(const a of root.querySelectorAll('[data-shown]'))delete a.dataset.shown;c.dataset.shown='';clearTimeout(shown);shown=setTimeout(()=>{delete c.dataset.shown},2600);c.focus({preventScroll:true});return true}

  // ---- written down in one sheet
  const said=(s,n)=>{const p=s.root.querySelector('.understood'),i=s.root.querySelectorAll('.field input')[n],look=()=>{const d=readDate(i.value,today());p.textContent=!i.value.trim()?'':d?`${W.date(d)} ${d.slice(0,4)}`:''};i.addEventListener('input',look);look();return s};
  const dated=v=>{const d=readDate(v,today());if(d===null)throw{say:'Write a date, such as 30 January or in 3 weeks.'};return d},named=v=>{if(!v)throw{say:'Give it a name first.'};return v};
  function write(g){
    const wordsOf=iso=>iso?`${W.day(iso)} ${iso.slice(0,4)}`:'';
    said(ctx.sheet({title:g?'Change this goal':'A new goal',say:g?'':'It gets a balloon of its own.',fields:[{key:'name',label:'What do you want to reach?',max:80,value:g?.name,placeholder:'Learn to juggle'},{key:'steps',label:g?'Its steps, one on each line':'The first steps, one on each line',type:'long',rows:g?Math.min(9,Math.max(4,g.steps.length+1)):4,max:5000,value:g?.steps.map(s=>s.text).join('\n'),placeholder:'Two balls\nThree balls',hint:g?'Move the lines and the steps move too. What is done stays done.':'Small ones are best. You can add more later.'},{key:'date',label:'By when, if you like',max:40,value:wordsOf(g?.date),placeholder:'30 January, or in 3 weeks'}],body:el('p','hint understood','',{'aria-live':'polite'}),save:g?W.save:'Begin',
      async onSave(v){const name=named(v.name),date=dated(v.date),texts=lines(v.steps);if(texts.length>MOST)throw{say:`A goal has room for ${MOST} steps.`};
        if(!g){const r=await ctx.act('goal.set',{name,date,steps:texts.map(text=>({text}))});ctx.undo(r.undo,`A new balloon: ${name}`);return}
        const now=goalOf(g.id)||g;await change(now,{name,date,steps:matched(now.steps,texts)},`Changed: ${name}`)},
      remove:g?W.remove:'',onRemove:g?async()=>{const r=await ctx.act('goal.drop',{id:g.id},t=>{t.goals.list=t.goals.list.filter(a=>a.id!==g.id)});ctx.undo(r.undo,`Removed: ${g.name}`)}:null}),1);
  }
  /** Other words, another date or other steps for a goal. It is shown at once. */
  async function change(g,to,text){
    const r=await ctx.act('goal.set',{id:g.id,name:to.name??g.name,date:to.date??g.date,steps:(to.steps||g.steps).map(s=>({...(s.id?{id:s.id}:{}),text:s.text}))},t=>{const a=t.goals.list.find(a=>a.id===g.id),was=new Map(a.steps.map(s=>[s.id,s]));Object.assign(a,{name:to.name??a.name,date:to.date??a.date,steps:(to.steps||a.steps).map(s=>({...(was.get(s.id)||{id:'',done:0,task:''}),text:s.text}))});a.done=a.steps.filter(s=>s.done).length});if(text)ctx.undo(r.undo,text);return r;
  }
  const more=g=>ctx.sheet({title:g.steps.length?'What comes after that?':'What is the first step?',say:g.name,fields:[{key:'steps',label:'One on each line',type:'long',rows:3,max:5000,placeholder:'Something small'}],save:W.add,async onSave(v){const now=goalOf(g.id)||g,texts=lines(v.steps);if(!texts.length)throw{say:'Write a few words first.'};if(now.steps.length+texts.length>MOST)throw{say:`A goal has room for ${MOST} steps.`};await change(now,{steps:[...now.steps,...texts.map(text=>({text}))]},texts.length===1?`Added: ${texts[0]}`:`${W.number(texts.length)} steps added`)}});
  const week=s=>{const t=taskOf(s),on=t?.spot?.date||t?.date||'',all=Array.from({length:7},(_,n)=>W.plus(today(),n));return{on,options:[...(on&&!all.includes(on)?[on]:[]),...all].map(d=>[d,cap(W.near(d,today()))])}};
  async function place(g,s,date){const r=await ctx.act('goal.place',{id:g.id,step:s.id,date});ctx.undo(r.undo,r.say||`${s.text}, ${W.near(date,today())}`)}
  const other=(g,s)=>{const {on,options}=week(s);return ctx.sheet({title:'On which day?',say:s.text,fields:[{key:'day',label:'Day',type:'chips',value:on,options}],save:'Move it',async onSave(v){if(v.day&&v.day!==on)await place(g,s,v.day)}})};
  function stepSheet(g,s){
    const n=g.steps.findIndex(a=>a.id===s.id),{on,options}=week(s);ctx.sheet({title:'Change this step',say:s.done?'It is done.':'',fields:[{key:'text',label:'What',max:120,value:s.text},...(s.done?[]:[{key:'day',label:'Day',type:'chips',value:on,options:[['','No day'],...options]}]),...(g.steps.length>1?[{key:'at',label:`Its place among the ${g.steps.length}`,type:'number',min:1,max:g.steps.length,value:n+1}]:[])],save:W.save,
      async onSave(v){if(!v.text)throw{say:'Write a few words first.'};const now=goalOf(g.id)||g,k=now.steps.findIndex(a=>a.id===s.id),to=Math.max(1,Math.min(now.steps.length,Math.round(v.at??k+1)))-1;
        const undos=[];let say=`Changed: ${v.text}`;if(v.text!==s.text||to!==k)undos.push((await change(now,{steps:moved(now.steps.map(a=>a.id===s.id?{...a,text:v.text}:a),k,to)})).undo);
        if('day' in v&&v.day!==on){const r=await(v.day?ctx.act('goal.place',{id:now.id,step:s.id,date:v.day}):ctx.act('task.place',{id:s.task,date:null,at:null}));if(!undos.length)say=v.day?r.say||`${v.text}, ${W.near(v.day,today())}`:`No day: ${v.text}`;undos.push(r.undo)}
        if(undos.length)ctx.undo(undos,say)},
      remove:W.remove,async onRemove(){const now=goalOf(g.id)||g;await change(now,{steps:now.steps.filter(a=>a.id!==s.id)},`Removed: ${s.text}`)}});
  }
  const flip=(g,s,on)=>ctx.act('goal.step',{id:g.id,step:s.id,done:on},t=>{const a=t.goals.list.find(a=>a.id===g.id),b=a.steps.find(a=>a.id===s.id);b.done=on?state.now():0;a.done=a.steps.filter(s=>s.done).length;const k=t.tasks?.find(r=>r.id===b.task);if(k&&!k.repeat)k.done=on}).then(r=>on&&ctx.undo(r.undo,`Done: ${s.text}`)).catch(()=>{});
  /** Over the hills. The goal itself is never dropped for it. A Drift that gives every goal the day on which it sailed keeps it for good, another one until the window closes. */
  const away=(g,on)=>'sailed' in g?ctx.act('goal.sail',{id:g.id,on},t=>{t.goals.list.find(a=>a.id===g.id).sailed=on?today():''}):(on?gone.add(g.id):gone.delete(g.id),show(get(),['goals']),null);
  function sail(g){const text=`${g.name} sails over the hills`;air.sail(g.id);const p=away(g,true);p?p.then(r=>ctx.undo(r.undo,text)).catch(()=>{}):ctx.say(text);if(hero.root.getBoundingClientRect().bottom<200)hero.root.scrollIntoView({block:'start',behavior:ctx.motion?'smooth':'auto'})}
  function back(g){away(g,false)?.catch(()=>{});reveal(g.id)}

  // ---- a card for each goal: its steps at the left, its balloon at the right, as high as in the valley
  function goalCard(g){
    let now=g,first=true;const main=button('',()=>act()),add=button('Add a step',()=>more(now),{kind:'soft'}),c=card({cls:'paper w4 goal',title:g.name,thing:true,foot:[main,add],more:()=>write(now)}),date=el('p','date'),steps=el('ol','rowlist steps'),none=el('p','none','Think of one small thing you could do this week.'),S={get night(){return ctx.isNight()},get still(){return!ctx.motion},cloth:0},own=alone(S),live=stage.add(c.canvas,own,{every:2});c.root.tabIndex=-1;c.head.append(date);c.body.append(none,steps);
    c.root.addEventListener('pointerenter',()=>{air.hot=now.id});c.root.addEventListener('pointerleave',()=>{air.hot=''});c.root.addEventListener('focusin',()=>{air.hot=now.id});c.root.addEventListener('focusout',()=>{air.hot=''});
    const next=()=>now.steps.find(s=>!s.done),act=()=>{const s=next();if(!now.steps.length)return more(now);if(!s)return sail(now);taskOf(s)?other(now,s):place(now,s,today()).catch(()=>{})};
    const row=s=>{let it=s;const li=el('li','row step'),name=el('button','name','',{type:'button'}),words=el('span'),small=el('small'),done=tick(s.text,false,on=>{if(it.id)flip(now,it,on)});name.append(words,small);li.append(done,name);name.addEventListener('click',()=>{if(li.dataset.dragged!==undefined)return;if(it.id)stepSheet(now,it)});
      name.addEventListener('keydown',e=>{const d={ArrowUp:-1,ArrowDown:1}[e.key];if(!d||!e.altKey)return;e.preventDefault();e.stopPropagation();const k=now.steps.findIndex(a=>a.id===it.id),to=k+d;if(k<0||to<0||to>=now.steps.length)return;order(k,to)});grab(li,()=>now.steps.findIndex(a=>a.id===it.id));
      return{root:li,set(b){it=b;const on=!b.done&&b.id===next()?.id,t=taskOf(b);put(words,b.text);put(small,b.done?'':dayWords(t));done.set(!!b.done);done.setAttribute('aria-label',b.text);li.classList.toggle('done',!!b.done);li.classList.toggle('next',on);on?li.setAttribute('aria-current','step'):li.removeAttribute('aria-current')}}};
    const order=(from,to)=>change(now,{steps:moved(now.steps,from,to)},`Moved: ${now.steps[from].text}`).catch(()=>{});
    /** A row follows the hand, the others make room. A small movement is only a press. */
    function grab(li,place){
      let p=null;const end=e=>{if(!p)return;const q=p;p=null;for(const a of steps.children)a.style.translate='';li.removeAttribute('data-held');if(!q.on)return;li.dataset.dragged='';setTimeout(()=>{delete li.dataset.dragged},60);if(e.type==='pointerup'&&q.to!==q.from)order(q.from,q.to)};
      li.addEventListener('pointerdown',e=>{if(e.button||e.pointerType==='touch'||e.target.closest('.ticker')||now.steps.length<2)return;const from=place();if(from<0)return;p={y:e.clientY,top:steps.scrollTop,from,to:from,on:false,box:[...steps.children].map(a=>[a.offsetTop,a.offsetHeight])}});
      li.addEventListener('pointermove',e=>{if(!p)return;const d=e.clientY-p.y+steps.scrollTop-p.top;if(!p.on){if(Math.abs(d)<6)return;p.on=true;li.dataset.held='';li.setPointerCapture(e.pointerId)}const b=steps.getBoundingClientRect();if(e.clientY<b.top+26)steps.scrollTop-=7;if(e.clientY>b.bottom-26)steps.scrollTop+=7;
        const [y,h]=p.box[p.from],mid=y+h/2+d;let to=0;p.box.forEach(([a,b],n)=>{if(n!==p.from&&mid>a+b/2)to++});p.to=to;[...steps.children].forEach((a,n)=>{a.style.translate=n===p.from?`0 ${d}px`:n>p.from&&n<=to?`0 ${-h}px`:n<p.from&&n>=to?`0 ${h}px`:''})});
      li.addEventListener('pointerup',end);li.addEventListener('pointercancel',end);li.addEventListener('lostpointercapture',end);
    }
    return{root:c.root,gone(){live.remove()},set(a){
      now=a;const s=next(),k=cloths.get(a.id)??0,t=s&&taskOf(s);c.root.style.setProperty('--k',CLOTHS[k].a[CLOTHS[k].k||0]);c.title(a.name);c.root.setAttribute('aria-label',a.name);c.say(state_(a));put(date,when(a));none.hidden=!!a.steps.length;steps.hidden=!a.steps.length;put(main,!a.steps.length?'Add the first step':!s?'Let it sail':t&&dayWords(t)?'Another day':'Plan for today');main.className=t&&dayWords(t)?'soft':'go';add.hidden=!a.steps.length||a.steps.length>=MOST;
      const held=steps.contains(document.activeElement)&&document.activeElement.closest('.step')?.dataset.key;rows(steps,a.steps,s=>s.id||'new'+a.steps.indexOf(s),row);if(held)steps.querySelector(`[data-key="${CSS.escape(held)}"] .name`)?.focus({preventScroll:true});own.set(lift(a));live.poke();
      if(first){first=false;queueMicrotask(()=>{const at=steps.querySelector('.next'),y=e=>e.getBoundingClientRect(),up=at?.previousElementSibling;if(up&&y(at).bottom>y(steps).bottom-10)steps.scrollTop+=y(up).top-y(steps).top-12})}   // With many steps the next one is in sight.
    }};
  }
  // ---- those that have sailed
  const over=card({cls:'mist w12 wide sailed',title:'Over the hills',say:'Done, and on their way'}),past=el('ul','past');over.body.append(past);
  const small=g=>{let now=g;const li=el('li','','',{tabindex:'-1'}),pic=el('canvas','','',{'aria-hidden':'true'}),name=el('button','name','',{type:'button','aria-label':`Change ${g.name}`}),b=el('b'),s=el('small'),S={get night(){return ctx.isNight()},get still(){return!ctx.motion},cloth:0},own=alone(S),again=button('Bring it back',()=>back(now),{kind:'soft'});name.append(b,s);name.addEventListener('click',()=>write(now));li.append(pic,name,again);const live=stage.add(pic,own,{every:2,owner:li});return{root:li,gone(){live.remove()},set(a){now=a;put(b,a.name);put(s,dayOfDone(a)?`Done on ${dayOfDone(a)}`:'Done');own.set(lift(a));live.poke()}}};
  root.append(hero.root,flight,over.root);

  function show(t,names,whole){
    if(!whole&&!names.includes('goals')&&!names.includes('tasks')&&!names.includes('day'))return;const l=t.goals?.list||[],here=l.filter(g=>!sailed(g)),far=l.filter(sailed);if(whole)here.sort((a,b)=>full(a)-full(b));else{const at=new Map([...flight.children].map((e,n)=>[e.dataset.key,n]));here.sort((a,b)=>(at.get(a.id)??1e3)-(at.get(b.id)??1e3))}
    cloths=clothsOf(l.map(g=>g.id));hero.root.toggleAttribute('data-bare',!here.length);put(fresh,l.length?'A new goal':'Begin a goal');rows(flight,here,g=>g.id,goalCard);rows(past,far,g=>g.id,small);over.root.hidden=!far.length;
    const id=told;told=null;tell(id&&goalOf(id)?id:'');air.set(here.length?l.filter(g=>here.includes(g)).map(lift):[{id:'+first',cloth:0,part:0,left:3,all:3}],whole);flock.poke();
  }
  return{show,open({id}){if(id)reveal(id)},resize(){flock.poke()}};
}
