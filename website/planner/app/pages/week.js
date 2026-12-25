// Week: seven days on one washing line. Every task is a piece of cloth held by pegs, every meeting a ribbon tied to the rope,
// and the words stand straight in the column below, with the same piece in small beside them. The basket keeps what has no day yet.
// Pure rules first, then the page.
import {el,icon,button,tick,rows} from '../ui.js';
import {W} from '../words.js';
import {taskSheet,ticked} from '../task.js';
import {TAU,clamp} from '../objects/draw.js';
import {line,post,carrying,basket,lookOf,picture,piece,move as shifted} from '../objects/line.js';
const DAYS=7,PAGES=5,MOST=7,put=(e,t)=>{t=String(t??'');if(e.textContent!==t)e.textContent=t},low=s=>s?s[0].toLowerCase()+s.slice(1):s,cap=s=>s?s[0].toUpperCase()+s.slice(1):s;

// ---- what a day holds
/** Everything of one day, in the order of its hours: [{key, kind: day meeting todo due done, id, title, at, mins, free: can be carried, rep, join, mark}]. */
export function thingsOf(d,{rows=[],today=''}={}){
  const by=new Map(rows.map(r=>[r.id,r])),out=[];if(d.name)out.push({key:'n:'+d.date,kind:'day',id:d.name,title:d.name,at:null,mins:0});
  for(const m of d.marks||[]){const r=m.id&&by.get(m.id);out.push({key:m.kind==='todo'&&!r?.repeat?'t:'+m.id:d.date+' '+m.key,kind:m.kind,id:m.id||m.key,title:m.title,at:m.at,mins:m.mins,free:m.kind==='todo'&&!!r&&!r.repeat,rep:!!r?.repeat,join:!!m.join,mark:m.key})}
  // Without a time: what waits for this day. What has no day at all lies in the basket, what is due later stands on its own day.
  for(const id of d.list||[]){const r=by.get(id);if(!r||r.done||out.some(a=>a.id===id)||inBasket(r,today,d.date)||r.date>d.date||r.spot&&r.spot.date!==d.date)continue;out.push({key:'t:'+id,kind:'todo',id,title:r.text,at:null,mins:r.mins,free:!r.repeat,rep:!!r.repeat})}
  for(const r of rows)if(r.deadline&&!r.repeat&&!r.done&&r.date===d.date&&!out.some(a=>a.id===r.id))out.push({key:'b:'+r.id,kind:'due',id:r.id,title:r.text,at:r.at,mins:r.mins,free:true});
  const t=a=>a.kind==='day'?-1:a.at??1e4;return out.sort((a,b)=>t(a)-t(b)||(a.kind!=='meeting')-(b.kind!=='meeting'));
}
/** What takes time on a day, also what comes every day and is not shown in the week. */
export function busyOf(d,things,{rows=[],day=null}={}){
  const n=new Date(d.date+'T12:00').getDay(),daily=day?.date===d.date?day.marks:rows.filter(r=>r.at!=null&&(r.repeat==='daily'||r.repeat==='weekdays'&&n>0&&n<6)).map(r=>({id:r.id,kind:'todo',at:r.at,mins:r.mins}));
  return[...things,...daily.filter(a=>!things.some(b=>b.id===a.id&&b.at===a.at))];
}
/** No date, no place in a day, nothing that brings it back by itself: it lies in the basket. */
export const inBasket=(r,today,day='')=>!r.done&&!r.repeat&&!r.date&&!(r.spot&&r.spot.date>=today)&&!(r.wait&&(r.wait>today||r.wait===day));
/** Where something of this length would stand on a day, as Drift chooses it: a whole quarter of an hour, or null on a full day. */
export function roomIn(things,mins,{like=null,start=480,end=1320,now=null,id=''}={}){
  const busy=things.filter(a=>a.id!==id&&a.at!=null&&(a.kind==='meeting'||a.kind==='todo')).map(a=>[a.at,a.at+a.mins]),fits=t=>t+mins<=end&&!busy.some(([a,b])=>t<b&&t+mins>a);
  if(like!=null&&(now==null||like>=now)&&fits(like))return like;for(let t=now==null?start:Math.max(start,Math.ceil(now/15)*15);t<end;t+=15)if(fits(t))return t;return null;
}
/** The free quarter of an hour next to the one that is meant: nothing is hung over a meeting. */
export function nearest(things,mins,at,{now=null,id=''}={}){
  const busy=things.filter(a=>a.id!==id&&a.at!=null&&(a.kind==='meeting'||a.kind==='todo')).map(a=>[a.at,a.at+a.mins]),ok=t=>t>=(now??0)&&t+mins<=1440&&!busy.some(([a,b])=>t<b&&t+mins>a);for(let k=0;k<1440;k+=15)for(const t of [at-k,at+k])if(ok(t))return t;return at;
}
/** The days after something was carried, changed in place: what Drift will say in a moment. date '' is the basket. */
export function carried(days,row,date,at){
  for(const d of days){const m=d.marks.find(m=>m.kind==='todo'&&m.id===row.id);if(m){d.marks=d.marks.filter(a=>a!==m);if(d.free!=null)d.free+=m.mins}if(d.list)d.list=d.list.filter(a=>a!==row.id)}
  const to=days.find(d=>d.date===date);if(!to)return;if(at==null)to.list=[...to.list||[],row.id];else{to.marks=[...to.marks,{key:'t:'+row.id,kind:'todo',id:row.id,title:row.text,at,mins:row.mins}].sort((a,b)=>a.at-b.at);if(to.free!=null)to.free=Math.max(0,to.free-row.mins)}
}
const SAY={
  weeks:['This week','Next week','In two weeks','In three weeks','In four weeks'],
  range(a,b){const [x,y]=[W.day(a),W.day(b)];return x.split(' ')[1]===y.split(' ')[1]?`${+a.slice(8)} to ${y}`:`${x} to ${y}`},
  free:m=>m>0?`${W.span(m)} free`:'No time left',count:(n,one)=>`${W.number(n)} ${one}${n===1?'':'s'}`,
  holds(l){const n=new Set(l.filter(a=>a.kind==='todo'||a.kind==='due').map(a=>a.id+(a.rep?a.date:''))).size,m=l.filter(a=>a.kind==='meeting').length;return[n?W.things(n):'',m?SAY.count(m,'meeting'):''].filter(Boolean).map((a,j)=>j?low(a):a).join(' and ')},
  repeats:'That one repeats, so its days stay.',fixed:'A meeting stays at its time.',basket:'the basket',
};
// ---- the sky of a day, small
const BOWL='<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="M3.5 12h17a8.5 8.5 0 0 1-5 7.2V20h-7v-.8a8.5 8.5 0 0 1-5-7.2zM9 8.8c-1.2-1.3 1-2.2 0-3.8M13 8.8c-1.2-1.3 1-2.2 0-3.8"/></svg>';
function weather(canvas,s,night){
  const g=canvas.getContext('2d'),w=52,h=40;canvas.width=w*2;canvas.height=h*2;g.scale(2,2);const cloudy=s.kind!=='clear'||/cloud|mostly/i.test(s.say),only=s.kind!=='clear';
  const sun=(x,y,r)=>{let q=g.createRadialGradient(x,y,r*.6,x,y,r*2);q.addColorStop(0,'#ffd76a88');q.addColorStop(1,'#ffd76a00');g.fillStyle=q;g.beginPath();g.arc(x,y,r*2,0,TAU);g.fill();q=g.createRadialGradient(x-r*.35,y-r*.4,0,x,y,r);q.addColorStop(0,'#fff6c9');q.addColorStop(.55,'#ffd257');q.addColorStop(1,'#f0a52e');g.fillStyle=q;g.beginPath();g.arc(x,y,r,0,TAU);g.fill()};
  const cloud=(x,y,k,a,b)=>{const all=[[-13,2,7],[-5,-4,9.5],[6,-1,8],[14,3.5,5.5]],q=g.createLinearGradient(0,y-13*k,0,y+9*k);q.addColorStop(0,a);q.addColorStop(1,b);g.save();g.shadowColor='#2b4a6a55';g.shadowBlur=5;g.shadowOffsetY=3;g.fillStyle=q;g.beginPath();for(const [dx,dy,r] of all){g.moveTo(x+dx*k+r*k,y+dy*k);g.arc(x+dx*k,y+dy*k,r*k,0,TAU)}g.roundRect(x-20*k,y+1*k,39.5*k,8*k,4*k);g.fill();g.restore();g.fillStyle='#ffffff66';g.beginPath();g.ellipse(x-7*k,y-8*k,4.5*k,2.4*k,-.5,0,TAU);g.fill()};
  if(!only)sun(cloudy?22:26,cloudy?16:19,cloudy?10.5:12);if(cloudy)cloud(only?26:31,s.kind==='rain'||s.kind==='snow'?14:only?20:25,only?.95:.72,only&&s.kind!=='snow'?'#e8eef4':'#ffffff',s.kind==='rain'?'#8fa6bb':s.kind==='cloud'?'#a9bccd':'#c3d5e4');
  if(s.kind==='rain'){g.strokeStyle=night?'#8ec7ee':'#3f86c0';g.lineWidth=2;g.lineCap='round';g.beginPath();for(const [x,y] of [[16,28],[25,30],[34,28],[21,35],[30,36]]){g.moveTo(x,y);g.lineTo(x-1.6,y+4)}g.stroke()}
  if(s.kind==='snow'){g.fillStyle=night?'#ffffff':'#8fb3d6';for(const [x,y] of [[16,29],[25,31],[34,29],[21,36],[30,37]]){g.beginPath();g.arc(x,y,1.7,0,TAU);g.fill()}}
}

export function create(root,ctx){
  const {state,stage}=ctx,topics=()=>state.get(),today=()=>topics().day.date,row=id=>topics().tasks.find(r=>r.id===id),pages=new Map;
  let page=0,one='',model=[],held=null,shut=0,seen=false,asked=0;
  // ---- the head of the page
  const top=el('header','top'),h1=el('h1'),say=el('p','','',{'aria-live':'polite'}),words=el('div'),all=button('The whole week',()=>openDay(''),{kind:'soft'}),turn=el('div','turn'),before=button('A week back',()=>go(page-1),{kind:'round',name:'back'}),after=button('A week on',()=>go(page+1),{kind:'round',name:'back'}),which=el('b');words.append(h1,say);turn.append(before,which,after);top.append(words,all,turn);
  // ---- the line. Seven lanes lie behind it, from the name of the day down to its dinner
  const card=el('section','card line','',{'aria-label':'The week on the line'}),lanes=el('div','lanes','',{'aria-hidden':'true'}),heads=el('div','heads'),yard=el('div','yard'),hours=el('div','hours','',{'aria-hidden':'true'}),scene=el('div','scene'),rope=el('canvas','','',{'aria-hidden':'true'}),days=el('div','days'),single=el('div','single'),sticks=[0,1].map(n=>el('canvas','post','',{'aria-hidden':'true','data-side':n?'right':'left'})),tip=el('p','sr','',{id:'week-tip'});
  tip.textContent='Press to choose another day. Control with the left or right arrow key carries it to the day beside.';scene.append(rope);yard.append(...sticks,hours,scene,days,single,tip);card.append(lanes,heads,yard);
  const S={get night(){return ctx.isNight()},get still(){return!ctx.motion},count:DAYS,mode:'week',day:-1,last:-1,from:420,to:1380,side:60},wash=line(S),P={get night(){return ctx.isNight()},top:8},cloth=stage.add(rope,wash),posts=sticks.map((c,n)=>stage.add(c,post(P,n+2),{owner:c}));
  const cols=Array.from({length:DAYS},(_,n)=>makeDay(n)),nothing=el('div','nothing');nothing.append(el('h3','','Nothing hangs here yet'),el('p','','Write down what the week should hold. Then carry it to the day that has room for it.'),button('Add something',()=>ctx.plus()));days.append(...cols.map(c=>c.box));heads.append(...cols.map(c=>c.head));lanes.append(...cols.map(c=>c.lane));yard.insertBefore(nothing,days);
  // ---- the basket
  const home=el('section','card leaf basket','',{'aria-label':'The basket'}),wicker=el('canvas','','',{'aria-hidden':'true'}),hb=el('div','words'),hh=el('h2','','No day yet'),hp=el('p'),loose=el('ul','loose'),more=button('Add something',()=>ctx.plus(),{kind:'soft'});hb.append(hh,hp,loose,more);home.append(wicker,hb);let lies=[];
  const B={get night(){return ctx.isNight()},list:()=>lies.map(a=>a.look),x:.5,foot:26,size:(w,h)=>Math.min(250,w*.78,(h-70)*1.35)},wick=basket(B),pile=stage.add(wicker,wick,{every:2,owner:home});
  // ---- the hand, with the name of what it carries
  const palm=el('canvas','palm','',{'aria-hidden':'true'}),hand=carrying({get night(){return ctx.isNight()},get still(){return!ctx.motion}},palm),fist=stage.add(palm,hand,{owner:palm}),label=el('div','carried','',{role:'status',hidden:true}),lname=el('b'),lsay=el('span');label.append(lname,lsay);
  root.append(top,card,home,palm,label);

  // ---- one day: its head over the line, its lane, its words below
  function makeDay(n){
    const c={n,lane:el('i','lane'),head:el('button','head','',{type:'button'}),box:el('section','daybox'),name:el('span','dn'),num:el('b','num'),sky:el('canvas','heaven','',{'aria-hidden':'true'}),free:el('span','free'),air:el('span','air'),h:el('h3'),list:el('ol','things'),more:button('',()=>openDay(model[n].date),{kind:'link more'}),add:button('Add',()=>taskSheet(ctx,null,{date:model[n].date}),{kind:'addone'}),meal:dinner(()=>model[n])};
    const no=el('span','no');no.append(c.num,c.sky);c.head.append(c.name,no,c.free,c.air);c.head.addEventListener('click',()=>openDay(one===model[n].date?'':model[n].date));c.add.prepend(icon('add'));const feet=el('div','feet'),body=el('div');feet.append(c.meal.root);body.append(c.list,c.more,c.add);c.box.append(c.h,body,feet);return c;
  }
  /** One line for the dinner. It is kept when one leaves it. */
  function dinner(day){
    const l=el('label','meal'),i=el('textarea','','',{rows:1,maxlength:80,placeholder:'Dinner',autocomplete:'off',spellcheck:'true'}),pot=document.importNode(new DOMParser().parseFromString(BOWL,'image/svg+xml').documentElement,true);pot.setAttribute('aria-hidden','true');l.append(pot,i);
    const grow=CSS.supports('field-sizing','content')?()=>{}:()=>{i.style.height='auto';i.style.height=i.scrollHeight+'px'};i.addEventListener('input',grow);
    const keep=()=>{const d=day(),text=i.value.replace(/\s+/g,' ').trim();if(!d||text===(d.meal||''))return;const date=d.date;meal(date,text)};i.addEventListener('blur',keep);i.addEventListener('keydown',e=>{if(e.key==='Enter'){e.preventDefault();i.blur()}else if(e.key==='Escape'){e.preventDefault();e.stopPropagation();i.value=day()?.meal||'';i.blur()}});
    return{root:l,set(d){if(document.activeElement!==i&&i.value!==(d.meal||'')){i.value=d.meal||'';grow()}i.setAttribute('aria-label',`Dinner on ${W.date(d.date)}`);i.title=d.meal||''}};
  }
  async function meal(date,text){
    const own=pages.get(from(page)),change=l=>{const d=l?.find(d=>d.date===date);if(d)d.meal=text};change(own?.days);
    try{const r=await ctx.act('week.meal',{date,text},t=>{change(t.week?.days)});if(r?.undo)ctx.undo(r.undo,text?`Dinner on ${W.weekdays[new Date(date+'T12:00').getDay()]}: ${text}`:'Dinner is open again.')}catch{}later();
  }

  // ---- the days as they are now
  const from=k=>W.plus(today(),k*DAYS),raw=()=>page?pages.get(from(page))?.days:topics().week?.days;
  function days_(){
    const t=today(),list=raw()||Array.from({length:DAYS},(_,n)=>({date:W.plus(from(page),n),name:'',marks:[],list:[],free:null,done:0,sky:null,meal:'',waits:true}));
    return list.map((d,n)=>{const things=thingsOf(d,{rows:topics().tasks,today:t});return{...d,n,today:d.date===t,busy:busyOf(d,things,{rows:topics().tasks,day:topics().day}),done_:things.filter(a=>a.kind==='done'),things:things.filter(a=>a.kind!=='done').map(a=>({...a,day:n,date:d.date}))}});
  }
  /** Another week is asked for when somebody looks at it, and again after something changed. */
  async function fetch_(k,again=false){const key=from(k);if(!k||pages.has(key)&&!again)return;const mine=++asked,r=await ctx.ask('week.read',{from:key});if(r?.days){pages.set(key,r);if(k===page&&(mine===asked||!again))draw()}}
  const later=()=>{for(const k of [...pages.keys()])if(k!==from(page))pages.delete(k);if(page)fetch_(page,true).catch(()=>{})};ctx.link.onLive(on=>{if(on&&seen)later()});
  /** -> whether that week is shown. Without an answer the one before stays: a week nobody knows is not an empty one. */
  async function go(k){
    k=clamp(k,0,PAGES-1);if(k!==page&&k&&!pages.has(from(k)))try{await fetch_(k)}catch(e){ctx.say(e.say||ctx.words.late);return false}
    if(k===page)return true;const dir=k>page?1:-1,slot=one?W.gap(from(page),one):-1;page=k;if(one)one=W.plus(from(k),slot);draw('turn',dir);
    if(ctx.motion)for(const e of [heads,days,single])e.animate([{opacity:0,translate:`${dir*46}px 0`},{opacity:1,translate:'0 0'}],{duration:620,easing:'cubic-bezier(.2,.8,.25,1)'});
    return true;
  }
  function openDay(date){
    if(date===one)return;const how=date?one?'back':'open':'back';S.last=S.day;one=date;draw(how);if(ctx.motion)(date?single:days).animate([{opacity:0,translate:'0 10px'},{opacity:1,translate:'0 0'}],{duration:380,easing:'cubic-bezier(.2,.8,.25,1)'});
  }

  // ---- words and pictures in step
  const mini=(cls,w=30,h=34)=>{const c=el('canvas',cls,'',{'aria-hidden':'true',width:w*3,height:h*3});return c},paint=(c,look)=>{const k=look.key+ctx.isNight();if(c.of===k)return;c.of=k;c.look=look;picture(c,look,ctx.isNight())};
  /** A thing in the column of its day: the small piece, the time, the name. */
  function makeThing(a){
    const root=el('li','thing'),b=el(a.kind==='day'?'div':'button','take','',a.kind==='day'?{}:{type:'button','aria-describedby':a.free?'week-tip':null}),pic=mini('mini'),w=el('span','w'),t=el('time'),name=el('b');w.append(t,name);b.append(pic,w);root.append(b);let now=a;b.addEventListener('click',()=>{if(performance.now()>shut)openThing(now)});if(a.kind!=='day')grip(b,()=>now);
    return{root,set(c){now=c;root.dataset.kind=c.kind;root.toggleAttribute('data-free',!!c.free);root.toggleAttribute('data-over',c.date===today()&&c.kind==='meeting'&&c.at+c.mins<=state.minute());paint(pic,lookOf(c));put(name,c.title);put(t,timeOf(c));t.hidden=!t.textContent;b.title=c.title}};
  }
  const timeOf=a=>{const r=row(a.id);return a.kind==='due'?`Due ${a.at==null?'':W.clock(a.at)}`.trim():a.kind==='todo'&&a.at==null&&r?.deadline&&r.date<today()?`Due ${W.near(r.date,today())}`:a.at==null?'':W.clock(a.at)};
  /** The same thing when its day is open: larger, with everything one can do. */
  function makeRow(a){
    const root=el('li','thing wide'),pic=mini('mini',44,48),t=el('time'),name=el('button','name','',{type:'button'}),b=el('span'),small=el('small'),does=el('div','does');name.append(b,small);let now=a,end=null;name.addEventListener('click',()=>{if(performance.now()>shut)openThing(now,true)});
    if(a.kind==='todo'||a.kind==='due'){if(a.free)does.append(button('Move to ...',()=>moveSheet(now),{kind:'soft'}));if(a.kind==='todo'&&(!a.rep||a.date===today())){end=tick(a.title,false,on=>did(now,on));does.append(end)}}else if(a.join&&a.date===today())does.append(button('Join',()=>ctx.act('meeting.join',{key:now.mark}).catch(()=>{}),{kind:'soft'}));
    root.append(pic,t,name,does);if(a.kind!=='day')grip(root,()=>now);return{root,set(c){now=c;const r=row(c.id);root.dataset.kind=c.kind;root.toggleAttribute('data-free',!!c.free);root.classList.toggle('done',c.kind==='done');paint(pic,lookOf({...c,kind:c.kind==='done'?'todo':c.kind}));put(b,c.title);put(t,c.kind==='day'?'':c.at==null?timeOf(c)||'Any time':c.kind==='due'?timeOf(c):c.kind==='done'?W.clock(c.at):W.from(c.at,c.at+c.mins));put(small,c.kind==='done'?'':c.kind==='meeting'?`Meeting, ${W.span(c.mins)}`:c.kind==='day'?'':[W.span(c.mins),r?.line].filter(Boolean).join('. '));small.hidden=!small.textContent;name.disabled=c.kind==='meeting'||c.kind==='day'||c.kind==='done';end?.set(c.kind==='done')}};
  }
  // The single day has a list and, beside it, what one wants to know about it.
  const list=el('ol','wides'),side=el('aside','side'),sfree=el('b','big'),ssay=el('p'),swool=el('p','wool'),smeal=dinner(()=>model.find(d=>d.date===one)),sadd=button('Add something',()=>taskSheet(ctx,null,{date:one})),free1=el('p','none');side.append(sfree,ssay,swool,smeal.root,sadd);single.append(list,free1,side);

  function draw(how='',dir=1){
    if(!topics().week)return;model=days_();const t=today(),d1=one&&model.find(d=>d.date===one);if(one&&!d1)one='';const items=model.flatMap(d=>d.things.map(a=>({key:a.key,kind:a.kind,id:a.id,mins:a.mins,at:a.kind==='day'?-1:a.at,day:d.n}))).filter(a=>a.key!==held?.key);
    // The hours of the open day, wide enough for everything in it.
    S.mode=d1?'day':'week';S.day=d1?d1.n:-1;if(d1){const at=d1.things.filter(a=>a.at!=null),look=ctx.look;S.from=Math.floor(Math.min((look.start??8)*60-60,...at.map(a=>a.at))/60)*60;S.to=Math.min(1440,Math.ceil(Math.max((look.end??22)*60+60,...at.map(a=>a.at+a.mins))/60)*60)}
    card.dataset.mode=S.mode;days.hidden=!!d1;single.hidden=!d1;hours.hidden=!d1;all.hidden=!d1;const bare=!d1&&model.every(d=>!d.waits&&!d.things.some(a=>a.kind!=='day'));nothing.hidden=!bare;card.toggleAttribute('data-bare',bare);
    // A full day takes more of the line than an empty one, and its words stand in two rows.
    const size=broad(),full=size>1?[...model].sort((a,b)=>b.things.length-a.things.length).slice(0,2).filter(d=>d.things.length>MOST).map(d=>d.n):[];if(!held||held.page!==page||!S.wide){if(held)held.page=page;S.wide=model.map(d=>clamp(1+(d.things.length-4)*[.12,.13,.2][size],1,[1.8,1.9,2.6][size]))}   // No day changes its width under a hand that carries
    card.style.setProperty('--cols',S.wide.map(a=>`minmax(0,${a}fr)`).join(' '));
    for(const c of cols){
      const d=model[c.n],p=c.head;put(c.name,d.today?'Today':W.weekdays[new Date(d.date+'T12:00').getDay()]);c.name.dataset.short=d.today?'Today':W.week(d.date);put(c.num,+d.date.slice(8));const sk=d.sky?JSON.stringify(d.sky)+ctx.isNight():'';if(c.sky.of!==sk){c.sky.of=sk;if(d.sky)weather(c.sky,d.sky,ctx.isNight())}c.sky.hidden=!d.sky;put(c.air,d.sky?`${d.sky.say}, ${d.sky.high}\u00b0`:'');put(c.free,d.free==null?'':SAY.free(d.free));
      p.setAttribute('aria-pressed',String(d.date===one));p.setAttribute('aria-label',[W.date(d.date),d.name,d.free==null?'':SAY.free(d.free),d.sky?`${d.sky.say}, ${d.sky.high} degrees`:'',d.date===one?'Press for the whole week':'Press to see its hours'].filter(Boolean).join('. '));c.lane.toggleAttribute('data-today',d.today);c.lane.toggleAttribute('data-one',d.date===one);
      put(c.h,d.today?`Today, ${W.day(d.date)}`:W.date(d.date));const two=full.includes(c.n),room=two?MOST*2:MOST,most=d.things.length<=room+1?room+1:room,shown=d.things.slice(0,most);c.list.toggleAttribute('data-two',two);c.list.style.setProperty('--rows',Math.ceil(shown.length/2));if(!d1)rows(c.list,shown,a=>a.key,makeThing);c.list.hidden=!shown.length;c.more.hidden=d.things.length<=most;put(c.more,`${d.things.length-most} more`);c.add.setAttribute('aria-label',`Add something on ${W.date(d.date)}`);c.meal.set(d);
    }
    if(d1){
      rows(list,[...d1.things.filter(a=>a.key!==held?.key),...d1.done_],a=>a.key,makeRow);const none=!d1.things.length&&!d1.done_.length;list.hidden=none;free1.hidden=!none;put(free1,d1.today?'Nothing hangs on today. The whole day is open.':`Nothing hangs on ${W.weekdays[new Date(d1.date+'T12:00').getDay()]} yet.`);put(sfree,d1.free==null?'':d1.free>0?W.span(d1.free):'No time');put(ssay,[d1.free>0?'free on this day':'left on this day',d1.sky?`${d1.sky.say}, ${d1.sky.high}\u00b0 by day and ${d1.sky.low}\u00b0 at night`:''].filter(Boolean).join('. '));smeal.set(d1);
      // What comes every day does not hang here, but it has its time, and nothing else can be hung there.
      const own=d1.busy.filter(b=>b.kind==='todo'&&!d1.things.some(a=>a.id===b.id)&&b.at+b.mins>(d1.today?state.minute():0)).sort((a,b)=>a.at-b.at),when=[...new Set(own.map(b=>W.clock(b.at)))];S.wool=own.map(b=>[b.at,b.mins]);swool.hidden=!own.length;put(swool,own.length?`${own.length>1?'Your habits have their':'A habit has its'} time at ${when.length>1?when.slice(0,-1).join(', ')+' and '+when.at(-1):when[0]}. Wool marks it on the rope.`:'');
      const n=(S.to-S.from)/60,step=card.clientWidth<760?4:card.clientWidth<1100?3:2,now=d1.today?state.minute():-1,marks=[];for(let k=0;k<=n;k+=step)marks.push([S.from+k*60,W.clock(S.from+k*60)]);const key=JSON.stringify([marks,Math.floor(now)]);if(hours.of!==key){hours.of=key;const at=m=>(m-S.from)/(S.to-S.from),w=card.clientWidth-2*S.side-20,px=(m,o)=>clamp(at(m)*w,o,w-o);hours.replaceChildren(...marks.filter(([m])=>now<S.from||now>S.to||Math.abs(px(m,16)-px(now,34))>58).map(([m,s])=>el('span','',s,{style:`--at:${at(m)}`})),...(now>=S.from&&now<=S.to?[el('span','now',`Now ${W.clock(Math.floor(now))}`,{style:`--at:${at(now)}`})]:[]))}
    }
    // The head of the page: which days, what they hold, where there is room.
    const everything=model.flatMap(d=>d.things),holds=SAY.holds(everything),empty_=model.filter(d=>!d.things.some(a=>a.kind!=='day')&&!d.waits);
    if(d1){put(h1,W.date(d1.date));put(say,[d1.name,SAY.holds(d1.things)||(d1.name?'':'Nothing hangs here yet'),d1.done_.length?`${W.number(d1.done_.length)} done`:''].filter(Boolean).join('. ')+'.')}
    else{put(h1,'Your week');put(say,`${SAY.range(model[0].date,model[6].date)}. ${holds?`${holds}${empty_.length&&empty_.length<5?`, and nothing yet on ${empty_[0].today?'today':W.weekdays[new Date(empty_[0].date+'T12:00').getDay()]}`:''}.`:'A whole week of room.'}`)}
    put(which,SAY.weeks[page]);before.disabled=!page;after.disabled=page===PAGES-1;
    // The bird sits where the first free day is.
    S.perch=d1?-1:model.findIndex(d=>!d.waits&&!d.things.length);
    // The basket.
    lies=topics().tasks.filter(r=>inBasket(r,t)&&'t:'+r.id!==held?.key).map(r=>({key:'t:'+r.id,kind:'todo',id:r.id,title:r.text,at:null,mins:r.mins,free:true,date:'',look:lookOf({id:r.id,mins:r.mins})}));rows(loose,lies,a=>a.key,makeLoose);loose.hidden=!lies.length;put(hp,lies.length?`${W.things(lies.length)} in the basket. Carry one to the line, or choose a day for it.`:'The basket is empty. What you write down without a day waits here.');more.hidden=!!lies.length;home.toggleAttribute('data-empty',!lies.length);
    wash.set(items,how,dir);cloth.poke();pile.poke();for(const p of posts)p.poke();
  }
  function makeLoose(a){
    const root=el('li','thing lone'),b=el('button','take','',{type:'button'}),pic=mini('mini',38,40),w=el('span','w'),name=el('b'),small=el('small'),to=button('Pick a day',()=>moveSheet(now),{kind:'link pick'});w.append(name,small);b.append(pic,w);root.append(b,to);let now=a;b.addEventListener('click',()=>{if(performance.now()>shut)openThing(now)});grip(b,()=>now);
    for(const [k,on] of [['pointerenter',true],['pointerleave',false],['focusin',true],['focusout',false]])root.addEventListener(k,()=>{wick.hot=on?lies.findIndex(x=>x.key===now.key):-1;pile.poke()});return{root,set(c){now=c;paint(pic,c.look);put(name,c.title);put(small,W.span(c.mins));to.setAttribute('aria-label',`Pick a day for ${c.title}`)}};
  }

  // ---- what one can do with a thing
  /** A day and a time for it, or back into the basket. The same as carrying it, for the keyboard and for days far away. */
  function moveSheet(a){
    const r=row(a.id);if(!r)return;const here=a.date||'',list=model.map(d=>[d.date,d.today?'Today':W.short(d.date)]),known=list.some(([d])=>d===here),doing=el('div','doing');let s=null;
    if(a.kind!=='due')doing.append(button('It is done',()=>{s.close();did(a,true)},{kind:'soft'}));doing.append(button('Change it',()=>{s.close();taskSheet(ctx,row(a.id))},{kind:'soft'}));
    s=ctx.sheet({title:r.text,say:r.line||W.span(r.mins),fields:[{key:'date',label:'Move to',type:'chips',value:a.kind==='due'?'-':known?here:here?'other':'-',options:[...list,['other','Another day'],...(here&&!r.deadline?[['','The basket']]:[])]},{key:'other',label:'Which day',type:'date',value:here,min:today(),when:v=>v.date==='other'},{key:'at',label:'Time',type:'time',value:a.kind==='due'?null:a.at,hint:'Leave it empty, and it takes the first time that is free.',when:v=>v.date!==''}],save:'Move it',body:doing,
      async onSave(v){const date=v.date==='other'?v.other:v.date;if(date==='-'||date==null||v.date==='other'&&!date)throw{say:'Choose a day first.'};if(date===here&&v.at===a.at)return;const p=move(a,date,v.at===a.at&&date!==here?null:v.at);await p}});
  }
  function openThing(a){if(a.kind==='meeting')return meeting(a);if(a.rep){const r=row(a.id);return r&&taskSheet(ctx,r)}if(a.kind==='todo'||a.kind==='due')moveSheet(a)}
  const meeting=a=>ctx.sheet({title:a.title,say:`${W.date(a.date)}, ${W.from(a.at,a.at+a.mins)}`,...(a.join&&a.date===today()?{save:'Join',onSave:()=>ctx.act('meeting.join',{key:a.mark})}:{})});
  function did(a,on){
    const change=l=>{for(const d of l||[]){const m=d.marks.find(m=>m.id===a.id&&(!a.rep||d.date===today()));if(on){d.marks=d.marks.filter(x=>x!==m||m.kind==='done');d.list=(d.list||[]).filter(k=>k!==a.id);if(d.date===today()){d.marks=[...d.marks,{key:'d:'+a.id,kind:'done',id:a.id,title:a.title,at:Math.floor(state.minute()),mins:a.mins}].sort((x,y)=>x.at-y.at);d.done=(d.done||0)+1}}else if(m?.kind==='done'){d.marks=d.marks.filter(x=>x!==m);d.done=Math.max(0,(d.done||0)-1)}}};
    const own=ticked(a.id,on);change(page?pages.get(from(page))?.days:null);const p=ctx.act('task.tick',{id:a.id,on},t=>{own(t);if(t.week)change(t.week.days)}).then(r=>{if(on)ctx.undo(r.undo,`Done: ${a.title}`)}).catch(()=>{}).finally(later);draw();return p;
  }
  /** To another day, to a time, or with date '' back into the basket. */
  function move(a,date,at=null){
    const r=row(a.id);if(!r)return Promise.resolve();if(date&&date<today()){ctx.say('That day has gone by.');return Promise.resolve()}const d=model.find(d=>d.date===date),dated=!!r.date&&!r.deadline,past=!!date&&!!r.deadline&&!!r.date&&date>r.date,{start,end}=hoursOf(),guess=!date?null:at??(dated?r.at:d?roomIn(d.busy,r.mins,{like:a.at,start,end,now:d.today?state.minute():null,id:r.id})??start:null);
    const change=t=>{const x=t.tasks.find(x=>x.id===r.id);if(!x)throw Error('gone');if(!date){x.spot=null;if(dated){x.date='';x.at=null}}else if(dated){x.date=date;x.at=guess;x.spot=null}else x.spot={date,at:guess??start};x.wait='';if(t.week)carried(t.week.days,x,date,guess)},own=pages.get(from(page));if(page&&own)carried(own.days,r,date,guess);
    const p=!date?dated?ctx.act('task.edit',{id:r.id,plan:{date:'',at:null}},change):ctx.act('task.place',{id:r.id,date:null,at:null},change):ctx.act('week.move',{id:r.id,date,...(at==null?{}:{at})},change);
    const out=p.then(x=>{ctx.undo(x.undo,x.say&&date?x.say+(past?', after it is due':''):`${r.text} is in the basket`);later()},e=>{later();if(!page)draw();throw e});draw();return out;
  }
  const hoursOf=()=>({start:Math.round((ctx.look.start??8)*60),end:Math.round((ctx.look.end??22)*60)});

  // ---- carrying. From the line, from its words or out of the basket: the piece hangs from the hand until it is let go
  /** A press that moves takes the thing up, a press that stays is a click. */
  function grip(e,what){e.addEventListener('pointerdown',ev=>{if(ev.button!==0||held||ev.target.closest('.does,.pick'))return;watch(ev,what())})}
  function watch(ev,a){
    const x=ev.clientX,y=ev.clientY,off=()=>{removeEventListener('pointermove',far,true);removeEventListener('pointerup',end,true);removeEventListener('pointercancel',off,true)};
    const far=e=>{if(Math.hypot(e.clientX-x,e.clientY-y)<6)return;off();shut=performance.now()+400;e.preventDefault();if(a.free)return take(a,e);wash.nudge(a.key,(e.clientX>x?1:-1)*420);if(a.kind!=='day')ctx.say(a.rep?SAY.repeats:SAY.fixed)},end=e=>{off();if(ev.currentTarget===rope||ev.target===rope)openThing(a)};
    addEventListener('pointermove',far,true);addEventListener('pointerup',end,true);addEventListener('pointercancel',off,true);
  }
  function take(a,e){
    const b=rope.getBoundingClientRect(),own=wash.take(a.key),p=own||piece(lookOf(a),e.clientX,e.clientY);held={...a,x:e.clientX,y:e.clientY,to:null,edge:0,since:0,page};hand.take(p,e.clientX,e.clientY,own?b.x:0,own?b.y:0);root.dataset.carry='';put(lname,a.title);label.hidden=false;for(const [k,f] of HEAR)addEventListener(k,f,true);held.off=stage.each((t,dt)=>edges(dt));if(!a.date)wick.shake(.9);draw();over();fist.poke();
  }
  const HEAR=[['pointermove',e=>{if(!held)return;e.preventDefault();held.x=e.clientX;held.y=e.clientY;if(e.buttons===0&&e.pointerType==='mouse')return drop();over();if(!ctx.motion){edges(.1);fist.poke()}}],['pointerup',e=>{if(held){if(e.clientX!==held.x||e.clientY!==held.y){held.x=e.clientX;held.y=e.clientY;over()}drop()}}],['pointercancel',()=>drop(true)],['blur',e=>{if(e.target===window)drop(true)}],['keydown',e=>{if(held){e.preventDefault();e.stopImmediatePropagation();if(e.key==='Escape')drop(true)}}]];
  const inside=(b,x,y,m=0)=>x>=b.left-m&&x<=b.right+m&&y>=b.top-m&&y<=b.bottom+m;
  /** Which day lies under the hand, and what the line makes room for. */
  function over(){
    const h=held;if(!h)return;const x=h.x,y=h.y,c=card.getBoundingClientRect(),k=home.getBoundingClientRect(),r=row(h.id);let to=null;hand.move(x,y);
    if(inside(k,x,y))to={date:'',ok:!r?.deadline};else if(inside(c,x,y,4)){
      const hd=heads.getBoundingClientRect(),on=y<hd.bottom||S.mode==='week';if(on){const n=cols.map((q,n)=>{const b=q.lane.getBoundingClientRect();return[Math.max(b.left-x,x-b.right,0),n]}).reduce((a,b)=>b[0]<a[0]?b:a)[1];to={n,date:model[n].date,at:null}}
      else{const b=rope.getBoundingClientRect(),x0=S.side+10,q=clamp((x-b.left-x0)/(b.width-2*x0));let at=Math.round((S.from+q*(S.to-S.from))/15)*15;const d=model[S.day],now=d.today?Math.ceil(state.minute()/15)*15:null;at=nearest(d.busy,h.mins,Math.min(at,1425),{now,id:h.id});to={n:S.day,date:d.date,at}}
    }
    if(to&&!to.date&&!to.ok)to=null;h.to=to;const {start,end}=hoursOf(),d=to?.date?model[to.n]:null,same=!!to&&to.date===(h.date||'')&&to.at==null,at=!d?null:to.at??(r?.date&&!r.deadline?r.at:roomIn(d.busy,h.mins,{like:h.at,start,end,now:d.today?state.minute():null,id:h.id}));
    wash.ghost(d?{day:d.n,at,look:lookOf(h)}:null);cols.forEach((q,n)=>q.lane.toggleAttribute('data-over',!!d&&n===to.n));home.toggleAttribute('data-over',!!to&&!to.date);
    put(lsay,!to?'It goes back where it was':!to.date?h.date?'Back into the basket':'Stays in the basket':same?d.today?'Stays today':`Stays on ${W.date(d.date)}`:`${d.today?'Today':W.date(d.date)}${at==null?'':` at ${W.clock(at)}`}${r?.deadline&&d.date>r.date?', after it is due':''}`);
    const w=label.offsetWidth,left=x+72+w<innerWidth-10;label.style.transform=`translate(${Math.round(left?x+72:x-72-w)}px,${Math.round(clamp(y-14,50,innerHeight-70))}px)`;
  }
  /** Held at the end of the line, the next week comes; held at the upper or lower edge, the page moves along. */
  function edges(dt){
    const h=held;if(!h)return;const box=root.parentElement,c=card.getBoundingClientRect(),up=h.y<92?-1:h.y>innerHeight-64?1:0;if(up&&box){const was=box.scrollTop;box.scrollTop+=up*Math.min(18,900*dt);if(box.scrollTop!==was)over()}
    const e=!inside(c,h.x,h.y,30)?0:h.x>c.right-S.side*.8?1:h.x<c.left+S.side*.8?-1:0;const now=performance.now();if(e!==h.edge){h.edge=e;h.since=now}else if(e&&now-h.since>800&&page+e>=0&&page+e<PAGES){h.since=now+900;go(page+e).then(over)}
  }
  function drop(away=false){
    const h=held;if(!h)return;for(const [k,f] of HEAR)removeEventListener(k,f,true);h.off?.();shut=performance.now()+350;label.hidden=true;delete root.dataset.carry;wash.ghost(null);for(const q of cols)q.lane.removeAttribute('data-over');home.removeAttribute('data-over');const b=rope.getBoundingClientRect(),[gx,gy]=hand.at,[u,v]=hand.speed,p=hand.let();held=null;
    const to=away?null:h.to,back=!to||to.date===(h.date||'')&&to.at==null;if(back)draw();else move(h,to.date,to.at).catch(()=>{});
    // It leaves the hand with its speed and falls on the rope, or into the basket.
    const key=wash.has(h.key)?h.key:'t:'+h.id;if(wash.has(key)&&(!back||h.date)){shifted(p,-b.x,-b.y);wash.give(key,p,gx-b.x,gy-b.y,u,v)}else if(!to?.date)wick.drop();cloth.poke();pile.poke();fist.poke();
  }

  // ---- the pointer on the line, and the words that belong to a piece
  const find=key=>model.flatMap(d=>d.things).find(a=>a.key===key),at=e=>{const b=rope.getBoundingClientRect();return[e.clientX-b.x,e.clientY-b.y]};let lit='';
  function light(key){if(key===lit)return;lit=key;wash.hot=key;for(const e of card.querySelectorAll('.thing[data-hot]'))e.removeAttribute('data-hot');if(key){card.querySelector(`.thing[data-key="${CSS.escape(key)}"]`)?.setAttribute('data-hot','')}rope.style.cursor=key?find(key)?.free?'grab':'pointer':'';if(!ctx.motion)cloth.poke()}
  rope.addEventListener('pointermove',e=>{if(!held)light(wash.hit(...at(e)))});rope.addEventListener('pointerleave',()=>light(''));rope.addEventListener('pointerdown',e=>{if(e.button!==0||held)return;const a=find(wash.hit(...at(e)));if(a){e.preventDefault();watch(e,a)}});
  for(const box of [days,single])for(const [k,on] of [['pointerover',1],['focusin',1],['pointerout',0],['focusout',0]])box.addEventListener(k,e=>{const li=e.target.closest?.('.thing');if(held)return;if(on&&li){if(li.dataset.key!==lit&&k==='pointerover')wash.nudge(li.dataset.key,170);light(li.dataset.key)}else if(!on)light('')});

  // ---- sizes, light, keys
  const broad=()=>{const w=card.clientWidth;return w<1040?0:w<1300?1:2};let was=-1;
  function fit(){const w=card.clientWidth;if(!w)return;S.side=w>1180?62:w>760?46:w>520?30:18;card.style.setProperty('--side',S.side+'px');card.toggleAttribute('data-small',w>=1040&&w<1300);card.toggleAttribute('data-narrow',w<1040);card.toggleAttribute('data-tiny',w<760);cloth.poke()}
  new ResizeObserver(()=>{fit();hours.of='';const b=broad();if(seen&&(one||b!==was))draw();was=b}).observe(card);new ResizeObserver(()=>card.style.setProperty('--headh',heads.offsetHeight+'px')).observe(heads);
  const night=new MutationObserver(()=>{if(!seen)return;draw();for(const c of root.querySelectorAll('.mini'))if(c.look)paint(c,c.look)});
  /** The names in the columns, for the arrow keys. */
  const names=n=>[cols[n].head,...cols[n].list.querySelectorAll('button.take')];
  function key(e){
    const on=document.activeElement,li=on?.closest?.('.thing'),ctrl=(e.ctrlKey||e.metaKey)&&!e.altKey,used=()=>{e.preventDefault();return true};if(on?.matches?.('input,textarea'))return false;
    if(e.key==='Escape'){if(one){const d=one;openDay('');cols[W.gap(from(page),d)]?.head.focus();return used()}if(page){go(0);return used()}return false}
    if(e.key==='PageDown'||e.key==='PageUp'){go(page+(e.key==='PageDown'?1:-1));return used()}
    const step={ArrowLeft:-1,ArrowRight:1}[e.key],n=cols.findIndex(c=>c.head===on||c.list.contains(on));
    if(ctrl&&step&&li&&card.contains(li)){const a=find(li.dataset.key);if(!a)return false;if(!a.free){ctx.say(a.rep?SAY.repeats:SAY.fixed);return used()}const to=W.plus(a.date,step);if(to>=today()&&W.gap(today(),to)<DAYS*PAGES)carry(a,to);return used()}
    if(!ctrl&&!e.altKey&&n>=0&&/^Arrow/.test(e.key)){const l=names(n),i=l.indexOf(on);let to;if(step){const o=names(n+step>=0&&n+step<DAYS?n+step:n);to=o[Math.min(i,o.length-1)]}else to=l[clamp(i+(e.key==='ArrowDown'?1:-1),0,l.length-1)];to?.focus();return used()}
    return false;
  }
  /** By the keys: the thing goes one day on, and stays chosen. */
  async function carry(a,date){const k=Math.floor(W.gap(today(),date)/DAYS),p=move(a,date);p.catch(()=>{});if(k!==page){await p.catch(()=>{});pages.delete(from(k));await go(k)}card.querySelector(`.thing[data-key="t:${CSS.escape(a.id)}"] button`)?.focus()}

  return{
    show(t,names,whole){
      if(!t.week)return;if(whole){seen=true;later();fit();night.observe(document.documentElement,{attributes:true,attributeFilter:['data-night']});for(const c of root.querySelectorAll('.mini'))if(c.look)paint(c,c.look);draw(wash.pieces.size?'':'in');return}
      if(names.some(n=>['week','tasks','look','day'].includes(n))){if(names.includes('tasks')||names.includes('week'))later();draw()}
    },
    hide(){seen=false;if(held)drop(true);night.disconnect();light('')},
    async open({id,date}){
      if(date){const n=W.gap(today(),date);if(n>=0&&n<DAYS*PAGES){if(await go(Math.floor(n/DAYS)))openDay(date)}}const a=id&&find('t:'+id);if(a)openThing(a);else if(id){const r=row(id);if(r)taskSheet(ctx,r)}
    },
    newday(){pages.clear();page=0;one='';if(seen)draw('turn',1)},key,
    /** For tests. */
    line:wash,at:()=>({page,one,model,held:!!held,basket:lies}),
  };
}
