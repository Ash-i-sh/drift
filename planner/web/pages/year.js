// The year: a strip of meadow with a stem for every day. A lens gives it its colour, a month spreads over the whole width, a press opens a day beside it.
// Below: what the year came to, and the days that are coming. Pure rules first, then the page.
import {el,button,card,chips,rows,empty,icon} from '../ui.js';
import {W} from '../words.js';
import {history} from '../history.js';
import {meadowyear,sheaf,flower,TONES,NONE as PALE} from '../objects/meadowyear.js';
import {balloon,clothsOf,TALL} from '../objects/balloons.js';
import {latitude} from '../objects/turf.js';
const MONTHS=W.months.map(a=>a.toLowerCase()),DAYS=W.weekdays.map(a=>a.toLowerCase()),LENGTH=y=>[31,y%4||!(y%100)&&y%400?28:29,31,30,31,30,31,31,30,31,30,31],MOODS=['Low','A bit low','Even','Good','Very good'];
/** [{first, days}] for the twelve months; days of the year count from 0. */
export function monthsOf(year){let n=0;return LENGTH(year).map(days=>{const m={first:n,days};n+=days;return m})}
/** What somebody typed -> {day, month} or {month}, or null: "14 july", "july 14", "14/7", "today", "friday", "last friday", a name such as "diwali", and "14" alone in the month that is open. */
export function findDay(text,{year,today=0,month=null,marks=[]}={}){
  const M=monthsOf(year),end=M[11].first+M[11].days,monthOf=j=>M.findLastIndex(m=>j>=m.first),day=j=>j>=0&&j<end?{day:j,month:monthOf(j)}:null,on=(d,m,y=year)=>y===year&&m>=0&&m<12&&d>=1&&d<=M[m].days?{day:M[m].first+d-1,month:m}:null;
  let t=String(text??'').toLowerCase().replace(/\u2019/g,"'").trim();if(!t)return null;let a;
  if(a=/^(\d{4})[-/.](\d{1,2})[-/.](\d{1,2})$/.exec(t))return on(+a[3],a[2]-1,+a[1]);
  if(a=/^(\d{1,2})[-/.](\d{1,2})(?:[-/.](\d{4}))?\.?$/.exec(t))return+a[2]>12&&+a[1]<=12?on(+a[2],a[1]-1,+(a[3]||year)):on(+a[1],a[2]-1,+(a[3]||year));
  const name=t.replace(/'s\b.*$|\s+birthday$/,'');t=t.replace(/[,.]+/g,' ').replace(/(\d)(st|nd|rd|th)\b/g,'$1').replace(/\b(of|the|on)\b/g,' ').replace(/(\d)([a-z])/g,'$1 $2').replace(/\s+/g,' ').trim();
  const wd=w=>w.length>2?DAYS.findIndex(d=>d.startsWith(w)):-1,mo=w=>w==='sept'?8:w.length>2?MONTHS.findIndex(m=>m.startsWith(w)):-1;
  if(t==='today')return day(today);if(t==='tomorrow')return day(today+1);if(t==='yesterday')return day(today-1);
  const w=t.split(' '),last=w[0]==='last',now=new Date(year,0,1+today).getDay();if(last||w[0]==='next')w.shift();
  if(w.length===1&&wd(w[0])>=0){const k=wd(w[0]);return day(last?today-((now-k+6)%7+1):today+(k-now+7)%7)}
  if(w.length>1&&wd(w[0])>=0)w.shift();if(w.length===1&&/^\d{1,2}$/.test(w[0]))return on(+w[0],month??monthOf(today));
  if(w.length===1&&mo(w[0])>=0)return{month:mo(w[0])};
  const y=w.length===3&&/^\d{4}$/.test(w[2])?+w.pop():year;if(w.length===2){const d=/^\d{1,2}$/;if(d.test(w[0])&&mo(w[1])>=0)return on(+w[0],mo(w[1]),y);if(d.test(w[1])&&mo(w[0])>=0)return on(+w[1],mo(w[0]),y)}
  if(name.length>2){const hits=marks.filter(m=>m.name.toLowerCase().split(/\s+/).some((_,i,all)=>all.slice(i).join(' ').startsWith(name))),m=hits.find(m=>m.day>=today)||hits[0];if(m)return day(m.day)}
  return null;
}
const add=a=>a.reduce((x,b)=>x+b,0),many=(n,one,more=one+'s')=>`${n.toLocaleString('en')} ${n===1?one:more}`,long=m=>m<90?W.span(m):many(Math.round(m/60),'hour'),low=s=>s?s[0].toLowerCase()+s.slice(1):s,birth=a=>a.kind==='goal'?`You reached a goal: ${a.name}`:a.kind==='birthday'&&!/birthday/i.test(a.name)?`${a.name}'s birthday`:a.name;
/** What a stretch of days came to: {days, done, focus, rest}. */
export function sums(y,first=0,days=y.lights.length){const cut=a=>add(a.slice(first,first+days));return{days:y.lights.slice(first,first+days).filter(Boolean).length,done:cut(y.done),focus:cut(y.focus),rest:cut(y.rest)}}
const told=s=>[s.done&&`${many(s.done,'thing')} done`,s.focus&&`${long(s.focus)} of focus`,s.rest&&`${long(s.rest)} of rest`].filter(Boolean),oneday=s=>[s.done&&`${W.things(s.done)} done`,s.focus&&`${W.span(s.focus)} of focus`,s.rest&&`${W.span(s.rest)} of rest`].filter(Boolean),joined=a=>a.length<2?a[0]||'':a.slice(0,-1).join(', ')+' and '+a.at(-1);
/** The year in sentences, only from what is there: {head, lines, top}. top: the fullest day, when there are enough to compare. */
export function story(y){
  const all=sums(y),parts=told(all),M=monthsOf(y.year),by=M.map(m=>sums(y,m.first,m.days)),glow=M.map(m=>add(y.lights.slice(m.first,m.first+m.days))),best=glow.indexOf(Math.max(...glow)),begun=y.lights.findIndex(Boolean),day=n=>W.day(W.dayOf(y.year,n));if(!all.days)return{head:'',lines:[],top:-1};
  let run=[0,0];for(let n=0,k=0;n<y.lights.length;n++){k=y.lights[n]?k+1:0;if(k>run[0])run=[k,n-k+1]}
  const lines=[all.days===1?`All of it on one day, ${day(begun)}.`:`That was on ${all.days} days, the first of them ${day(begun)}.`],rest=parts.slice(1);if(rest.length)lines.push(`There ${/^(1 hour|\d+ min)\b/.test(rest[0])?'was':'were'} ${joined(rest)}.`);
  if(all.days<10)lines.push('More is told here when there is more to count.');
  else{if(glow.filter(Boolean).length>1)lines.push(`${W.months[best]} was the fullest month${told(by[best]).length?': '+joined(told(by[best]).slice(0,2)):''}.`);if(run[0]>3)lines.push(`The longest stretch without a gap was ${run[0]} days, from ${day(run[1])} to ${day(run[1]+run[0]-1)}.`)}
  return{head:parts[0]||`${many(all.days,'day')}`,lines,top:all.days<10?-1:y.lights.indexOf(Math.max(...y.lights))};
}
/** The colour of a day for each lens: 0 (little) to 4 (much), or -1 when there is nothing. */
const step=v=>v>0?Math.max(0,Math.min(4,Math.ceil(v*5-1e-6)-1)):-1,NIGHTS=[.65,.78,.9,1],asleep=v=>v==null?-1:NIGHTS.filter(a=>v>=a).length;
const LENSES=[['did','What I did','The taller and the stronger in colour, the more you did.',['A little','A lot']],['mood','Mood','As tall as what you did, in the colour of how you felt.',['Low','Very good'],'Not written'],['sleep','Sleep','As tall as what you did, in the colour of how long you slept.',['Short night','Long night'],'Not written'],['habits','Habits','As tall as what you did. The stronger the colour, the more habits were done.',['A few','All of them'],'None'],['focus','Focus','As tall as what you did. The stronger the colour, the longer you were in focus.',['A little','A lot'],'None']];
const put=(e,t)=>{t=String(t??'');if(e.textContent!==t)e.textContent=t},minutes=s=>{const m=/(?:(\d+) h)?\s*(?:(\d+) min)?/.exec(s||'');return m?(+m[1]||0)*60+(+m[2]||0):0};
/** The flower of a day as a small picture for a row, or the balloon of a goal. */
function bloom(kind,size=38,cloth=0){const c=el('canvas','bloom','',{'aria-hidden':'true'}),g=c.getContext('2d');c.width=c.height=size*2;c.style.width=c.style.height=size+'px';g.scale(2,2);if(kind==='goal'){const b=balloon(cloth);b.halo=false;b.R=size/TALL*.96;b.x=size/2;b.y=size*.98;b.lift=b.fade=1;b.paint(g,0,false,2,true);return c}g.translate(size/2,size/2);flower(g,size*.46,kind,2);return c}

export function create(root,ctx){
  const {state,stage}=ctx,past=history(ctx),get=()=>state.get(),track=id=>get().life?.list.find(a=>a.id===id),S={days:[],lens:'did',today:-1,top:()=>top*zoom(),foot:()=>foot*zoom(),inset:()=>side*zoom(),lat:20,get motion(){return ctx.motion},get night(){return ctx.isNight()}};
  let Y=null,M=[],lens='did',month=-1,day=-1,date='',stems=null,spot=null,off=[],top=110,foot=110,side=0,wish=0,values={},wide=0,mark='',written='';
  /** How many pixels of the canvas one pixel of the page is: more than one with large type. */
  const zoom=()=>(field.canvas.stage?.w||0)/(field.root.clientWidth||1)||1;
  // ---- the heading: which year, and how to find a day in it
  const head=el('div','top'),words=el('div'),h1=el('h1'),sub=el('p'),years=el('div','years chips','',{role:'group','aria-label':'Which year',hidden:true}),find=el('form','find'),input=el('input','','',{type:'text',placeholder:'Find a day: 14 July, Diwali','aria-label':'Find a day, by its date or its name',maxlength:60,autocomplete:'off',spellcheck:'false'}),said=el('span','','',{role:'status'});
  words.append(h1,sub);find.append(icon('search'),input,said);head.append(words,years,find);root.append(head);
  // ---- the field
  const field=card({cls:'field w12',title:'Every stem is a day',thing:true}),lenses=chips(LENSES.map(a=>a.slice(0,2)),lens,v=>look(v),'What the colour shows'),legend=el('div','legend'),pale=el('span','pale','',{hidden:true}),whole=button('The whole year',()=>spread(-1),{kind:'soft whole'}),tools=el('div','tools'),lensbox=el('div','lens'),row=el('div','row2');
  pale.append(el('i'),el('span'));lensbox.append(lenses.root);row.append(whole,legend);tools.append(lensbox,row);const talk=el('div','talk');talk.append(...field.head.childNodes);field.head.append(talk,tools);const title=talk.firstChild,line=talk.lastChild;line.hidden=false;
  const reach=el('div','reach','',{role:'slider',tabindex:'0','aria-label':'The days of the year. Left and right choose a day, page up and page down a month.','aria-valuemin':'1'}),under=el('div','under'),marks=el('div','marks'),now=el('span','now','Today'),held=el('span','held'),nums=el('div','nums','',{'aria-hidden':'true'}),months=el('div','months','',{role:'group','aria-label':'Months'});marks.append(now,held,nums);under.append(marks,months);
  const beside=el('aside','dayside','',{'aria-label':'The chosen day',hidden:true});field.body.append(reach,under);field.root.append(beside);
  const names=W.months.map((m,j)=>{const b=el('button','month','',{type:'button','aria-label':m,'aria-pressed':'false'});b.append(el('span','full',m),el('span','brief',W.monthsShort[j]));b.addEventListener('click',()=>spread(month===j?-1:j));months.append(b);return b});
  reach.addEventListener('click',e=>{const n=spot?.hit(e)??-1;if(n>=0)pick(n)});nums.addEventListener('click',e=>{const j=[...nums.children].indexOf(e.target);if(j>=0)pick(M[month].first+j)});
  reach.addEventListener('pointermove',e=>{if(ctx.motion||!stems)return;const b=field.canvas.getBoundingClientRect(),was=stems.hot;stems.point((e.clientX-b.x)/b.width,(e.clientY-b.y)/b.height,true);if(stems.hot!==was)spot.poke();tell()});reach.addEventListener('pointerleave',()=>{if(!ctx.motion&&stems){stems.point(0,0,false);spot.poke();tell()}});
  // ---- below: what it came to, what is coming
  S.sheaf={months:Array(12).fill(-1),get night(){return ctx.isNight()},box:(w,h)=>{const low=innerWidth<=760,tall=low?Math.min(250,w*.7):Math.min(h*.735,w*.60,400);return{x:low?w/2:w-Math.max(tall*.62,w*.215),y:h-Math.max(24,h*.07),tall}}};
  const came=card({cls:'came w7',title:'What the year came to',thing:true}),tale=el('div','story'),none=empty({title:'Nothing is written down yet',say:'Tick something off, focus for a while or rest: the day grows a stem, and this page tells what the year came to.',label:'Go to today',fn:()=>ctx.go('today')}),bundle=sheaf(S.sheaf);came.body.append(tale,none);const bound=stage.add(came.canvas,bundle,{every:2});
  came.canvas.addEventListener('click',()=>{if(bundle.hot>=0)spread(bundle.hot)});
  const soon=card({cls:'paper soon w5',title:'Days that are coming'}),list=el('div','rowlist'),quiet=empty({title:'No day with a name is near',say:'Holidays come from your country. A birthday comes from your calendar, or from a line such as “Meera’s birthday every year on 27 December”.',label:'Add one',fn:()=>ctx.plus()});soon.body.append(list,quiet);
  root.append(field.root,came.root,soon.root);

  // ---- one year: this one from the topic, an earlier one when somebody turns back
  const own=()=>get().year,iso=n=>W.dayOf(Y.year,n),monthOf=n=>M.findLastIndex(m=>n>=m.first),said_=n=>Y.marks.filter(a=>a.day===n);
  const entries=()=>(get().days||[]).filter(a=>a.kind==='entry'&&a.date.startsWith(own().year+'-')).map(a=>({...a,day:W.gap(`${own().year}-01-01`,a.date)}));
  /** The goals that sailed in this year. */
  const sailed=()=>{const l=get().goals?.list||[],c=clothsOf(l.map(g=>g.id));return l.filter(g=>g.sailed?.startsWith(own().year+'-')).map(g=>({kind:'goal',id:g.id,name:g.name,date:g.sailed,day:W.gap(`${own().year}-01-01`,g.sailed),cloth:c.get(g.id)}))};
  /** An earlier year. A Drift that does not know year.read still knows focus and rest of every day. */
  async function earlier(year){
    try{const y=await ctx.ask('year.read',{year});if(y.lights?.length)return{...y,year,today:-1}}catch{}
    const n=W.gap(`${year}-01-01`,`${year+1}-01-01`),end=`${year}-12-31`,[a,b]=(await Promise.all(['focus','rest'].map(id=>past.days(id,n,end).catch(()=>[])))).map(l=>Array.from({length:n},(_,j)=>minutes(l[j]?.words)));
    return{year,today:-1,left:0,lights:a.map((v,j)=>v+b[j]?Math.max(10,Math.round(100*(1-Math.exp(-(v+b[j]*1.5)/90)))):0),done:Array(n).fill(0),focus:a,rest:b,part:true,first:own().first,marks:own().marks.filter(a=>a.kind==='birthday').map(a=>{const [,m,d]=W.dayOf(own().year,a.day).split('-').map(Number),k=monthsOf(year)[m-1];return{...a,day:k.first+Math.min(d,k.days)-1}})};
  }
  /** Lays a year into the field. The stems stay when only something in it changed. */
  function lay(y){
    const most=Math.max(45,...y.lights),fresh=!Y||Y.year!==y.year||Y.lights.length!==y.lights.length||!stems;Y=y;M=monthsOf(Y.year);const N=Y.lights.length,here=Y.year===own().year,known=here?[...Y.marks,...entries(),...sailed()]:Y.marks;S.ships=known.filter(a=>a.kind==='goal');if(here)Y={...Y,marks:known};
    if(fresh){S.days=Array.from({length:N},()=>({v:0,tone:-1,flower:'',ahead:false}));values={};S.today=here?Y.today:-1}
    S.today=here?Y.today:-1;const sprouts=new Map(known.filter(a=>a.kind!=='goal').map(a=>[a.day,a.kind]));
    S.days.forEach((d,n)=>{const v=Y.lights[n]||0;d.ahead=here&&n>Y.today;d.flower=sprouts.get(n)||'';d.v=Math.max(d.ahead?.19:v?.26+.74*Math.pow(v/most,.95):.21,d.flower?.42+.07*(n*7%4):0)});
    if(fresh){spot?.remove();stems=meadowyear(S);spot=stage.add(field.canvas,stems,{owner:reach});day=-1;month=-1;close()}
    reach.setAttribute('aria-valuemax',N);put(h1,Y.year);const left=own().left;put(sub,here?`${W.date(get().day.date)}. ${left?`${left<13?W.number(left):left} ${left===1?'day of this year is':'days of this year are'} still to come.`:'It is the last day of this year.'}`:Y.part?`The whole year, as far as focus and rest were counted.`:`The whole year, from January to December.`);
    const from=Math.max(own().year-9,+(own().first||'').slice(0,4)||own().year),all=[];for(let k=from;k<=own().year;k++)all.push(k);years.hidden=all.length<2;if(years.dataset.all!==all.join()){years.dataset.all=all.join();years.replaceChildren(...all.map(k=>button(String(k),()=>turn(k),{kind:'chip'})))}for(const b of years.children)b.setAttribute('aria-pressed',String(+b.textContent===Y.year));
    tones();came_();mark='';settle();measure();
  }
  async function turn(year){const mine=++wish;if(year===Y?.year)return true;const y=year===own().year?own():await earlier(year);if(mine!==wish)return false;lay(y);look(lens);return true}

  // ---- the lenses
  const full={did:n=>step(Y.lights[n]/100),focus:n=>step(Y.focus[n]/(track('focus')?.goal||120)),mood:n=>values.mood?.[n]?.full==null?-1:step(values.mood[n].full),sleep:n=>asleep(values.sleep?.[n]?.full),habits:n=>step(values.habits?.[n]?.full||0)};
  function tones(){S.days.forEach((d,n)=>{d.tone=d.ahead?-1:full[lens](n)})}
  const usable=id=>id==='did'||(id==='habits'?!!get().life?.habits.length||!!values.habits:!!track(id)?.on);
  /** Which part of the habits was done on each day: in one answer, or week by week from what was ticked; part() hears of every week. */
  async function habits(part){
    const N=Y.lights.length;try{const r=await ctx.ask('life.year',{id:'habits',year:Y.year});if(Array.isArray(r.days))return r.days.map(v=>({full:v/100}))}catch{}
    const out=Array.from({length:N},()=>({full:0})),t=get(),mine=t.life.habits.map(h=>t.tasks.find(a=>a.id===h.id)).filter(Boolean),begun=new Set,year=Y.year;if(year!==own().year)return out;
    const asks=(a,date)=>{const [y,m,d]=date.split('-').map(Number),w=(new Date(y,m-1,d).getDay()+6)%7;return a.repeat==='daily'||(a.repeat==='weekdays'?w<5:a.days?.includes(w))};
    for(let from=[own().first,`${year}-01-01`].sort().at(-1);from<=t.day.date;from=W.plus(from,7)){let w;try{w=await ctx.ask('week.read',{from})}catch{break}if(Y.year!==year)break;
      for(const b of w.days){if(b.date>=t.day.date)break;const did=new Set(b.marks.filter(a=>a.kind==='done').map(a=>a.id));for(const a of mine)if(did.has(a.id))begun.add(a.id);const due=mine.filter(a=>begun.has(a.id)&&asks(a,b.date)),n=W.gap(`${year}-01-01`,b.date);if(due.length&&out[n])out[n].full=due.filter(a=>did.has(a.id)).length/due.length}part(out)}
    const due=t.life.habits.filter(a=>a.due);if(due.length&&out[own().today])out[own().today].full=due.filter(a=>a.done).length/due.length;return out;
  }
  async function fetch(id){
    if(id==='did'||id==='focus'||values[id])return;const y=Y,N=y.lights.length,here=y.year===own().year,n=here?y.today+1:N;values[id]=[];
    const got=id==='habits'?await habits(l=>{if(Y.year===y.year&&lens===id){values[id]=l;tones();spot?.poke()}}):await past.days(id,n,here?get().day.date:`${y.year}-12-31`).catch(()=>[]);if(Y.year!==y.year)return;values[id]=got;if(lens===id)tones();mark='';spot?.poke();if(day>=0&&id==='mood')mood();
  }
  function look(id){
    if(!usable(id))id='did';const changed=id!==lens;lens=S.lens=id;lenses.set(id);tones();if(changed)stems?.turn(!ctx.motion);const a=LENSES.find(l=>l[0]===id),c=TONES[id][ctx.isNight()?'night':'day'];
    legend.replaceChildren(el('span','',a[3][0]),...c.map(k=>{const s=el('i');s.style.background=k;return s}),el('span','',a[3][1]),pale);pale.firstChild.style.background=PALE[ctx.isNight()?'night':'day'];pale.hidden=true;put(pale.lastChild,a[4]||'');legend.dataset.night=String(ctx.isNight());mark='';spot?.poke();tell();fetch(id).then(()=>{if(lens!==id)return;pale.hidden=!a[4]||!S.days.some((d,n)=>d.tone<0&&!d.ahead&&!d.flower&&Y.lights[n]);mark='';tell()});
  }

  // ---- words that follow the hand
  function facts(n){
    const names=said_(n).map(birth),ahead=n>Y.today&&Y.today>=0,out=oneday({done:Y.done[n],focus:Y.focus[n],rest:Y.rest[n]});
    const v=values[lens]?.[n],more=lens==='mood'&&v?.words?`you felt ${low(v.words)}`:lens==='sleep'&&v?.words?`${v.words} of sleep`:lens==='habits'&&v?.full?v.full>=.999?'every habit done':`${Math.round(v.full*100)}% of the habits`:'';if(more)out.push(more);
    if(ahead)return names.length?`${joined(names)}, ${W.until(n-Y.today)}.`:`Still to come, ${W.until(n-Y.today)}.`;const s=out.join(', '),rest=s?`${s[0].toUpperCase()+s.slice(1)}.`:iso(n)<(own().first||'')?'This was before you began with Drift.':names.length?'':'Nothing is written down.';return names.length?`${joined(names)}. ${rest}`.trim():rest;
  }
  function tell(){
    if(!stems||!Y)return;const n=stems.hot===day&&!beside.hidden?-1:stems.hot,key=[n,lens,month,Y.year,values[lens]?.length].join();if(key===mark)return;mark=key;
    if(n>=0){put(title,W.date(iso(n)));put(line,facts(n));return}
    if(month<0){put(title,'Every stem is a day');const a=LENSES.find(l=>l[0]===lens),some=S.days.some(d=>d.tone>=0),busy=lens!=='did'&&lens!=='focus'&&!values[lens]?.length;put(line,lens==='did'&&!Y.lights.some(Boolean)?`Every day you do something grows a stem.${S.days.some(d=>d.flower)?' A flower is a birthday or a holiday.':''}`:some||busy||lens==='did'?a[2]+(S.days.some(d=>d.flower)?' A flower is a birthday or a holiday.':''):`${{mood:'No mood is',sleep:'No night is',habits:'No habit is',focus:'No focus is'}[lens]} written down in ${Y.year} yet.`);return}
    const m=M[month],s=sums(Y,m.first,m.days);put(title,W.months[month]);put(line,s.days?`${joined(told(s))} on ${many(s.days,'day')}.`.replace(/^./,c=>c.toUpperCase()):Y.today>=0&&m.first>Y.today?'Still to come.':'Nothing is written down in this month.');
  }

  // ---- months and days
  function spread(j,quiet=false){
    month=j;const m=M[j];stems.month(m?.first,m?.days);names.forEach((b,k)=>b.setAttribute('aria-pressed',String(k===j)));whole.toggleAttribute('data-off',j<0);if(m)nums.replaceChildren(...Array.from({length:m.days},(_,k)=>el('span','',k+1)));under.classList.toggle('open',j>=0);numbers();
    if(!quiet&&day>=0&&m&&(day<m.first||day>=m.first+m.days))close();mark='';settle();tell();
  }
  function numbers(){if(month<0)return;const m=M[month],few=wide&&wide/m.days<21;[...nums.children].forEach((e,k)=>{e.classList.toggle('now',m.first+k===S.today);e.classList.toggle('held',m.first+k===day);e.classList.toggle('no',!!few&&(k+1)%5!==0&&k!==0&&m.first+k!==day)})}
  /** Chooses a day of this year and opens it beside the field. */
  function pick(n,quiet=false){
    if(n<0||n>=Y.lights.length)return;day=n;if(quiet)stems.hold(n);else stems.pick(n);if(month>=0&&monthOf(n)!==month)spread(monthOf(n),true);show_(iso(n));
  }
  function close(){const inside=beside.contains(document.activeElement);day=-1;date='';beside.hidden=true;side=0;stems?.hold(-1);if(inside)reach.focus();mark='';measure();settle();numbers()}
  /** Moves on at once what no motion would show. */
  const settle=()=>{if(Y){const n=day>=0?day:S.today>=0?S.today:0;reach.setAttribute('aria-valuenow',n+1);reach.setAttribute('aria-valuetext',`${W.date(iso(n))}: ${facts(n)}`)}spot?.poke();if(!ctx.motion)requestAnimationFrame(()=>{spot?.poke();tick()})};

  // ---- one day, everything of it
  const dh=el('h3','big'),dsub=el('p','far'),dmarks=el('div','names'),dfacts=el('ul','facts'),dmood=el('li'),ddid=el('div','did'),dsaid=el('p','said'),dgo=button('Open the journal',()=>ahead_()?ctx.go('week',{date}):ctx.go('journal',{date})),dshut=button('Close this day',()=>close(),{kind:'shut',name:'close'}),dbody=el('div','scroll');let asked=0,later=0;
  {const t=el('header');t.append(dh,dsub);dbody.append(dmarks,dfacts,dsaid,ddid);const f=el('footer');f.append(dgo);beside.append(t,dshut,dbody,f)}
  const ahead_=()=>date>get().day.date;
  function show_(d){
    const again=date===d;date=d;beside.hidden=false;const today=get().day.date,k=W.gap(today,d),y=+d.slice(0,4),n=Y&&y===Y.year?W.gap(`${y}-01-01`,d):-1,all=[...(n>=0?said_(n):[]),...(n<0?(get().days||[]).filter(a=>a.date===d):[])];side=field.root.clientWidth>=860?beside.offsetWidth+14:0;
    put(dh,W.date(d)+(y===own().year?'':` ${y}`));put(dsub,k===0?'Today':k===1?'Tomorrow':k===-1?'Yesterday':k>0?`In ${k} days`:`${many(-k,'day')} ago`);
    dmarks.replaceChildren(...all.map(a=>{const p=el('p');p.append(bloom(a.kind,30,a.cloth),el('span','',birth(a)+(a.sure===false&&k>0?'. The date may still move.':'')));return p}));
    const lines=n>=0&&k<=0?oneday({done:Y.done[n],focus:Y.focus[n],rest:Y.rest[n]}):[];
    const fill=(l,j)=>{const seen=new Set;dfacts.replaceChildren(...l.filter(a=>a&&!seen.has(a)&&seen.add(a)).map(a=>el('li','',a)));if(dmood.textContent)dfacts.append(dmood);if(!dfacts.children.length&&!(j?.text||j?.line)){dfacts.append(el('li','calm',k>0?'Nothing here yet. The day is still to come.':d<(own().first||'')&&k<0?`Drift did not know you yet. It began on ${W.day(own().first)}${own().first.startsWith(String(own().year))?'':' '+own().first.slice(0,4)}.`:k===0?'Nothing is written down so far.':'Nothing was written down on this day.'))}};
    if(!again){put(dmood,'');ddid.replaceChildren();put(dsaid,'');dsaid.hidden=true;ddid.hidden=true;dbody.scrollTop=0}fill(lines);put(dgo,k>0?'Plan this day':'Open the journal');mark='';measure();settle();numbers();
    clearTimeout(later);const mine=++asked;later=setTimeout(async()=>{
      const [j,w]=await Promise.all([k>0?null:ctx.ask('journal.read',{date:d}).catch(()=>null),Math.abs(k)<366?ctx.ask('week.read',{from:d}).catch(()=>null):null]);if(mine!==asked||date!==d)return;
      const more=lines.filter(a=>!/ done$/.test(a)&&!(j?.facts||[]).some(b=>b.startsWith(a.split(' of ')[0]))),said=[j?.text,j?.line].filter(Boolean).filter((a,k,all)=>all.indexOf(a)===k).join('\n');
      if(j&&!j.text&&!said&&k<0)put(dgo,'Write about this day');if(k<=0)fill(j?[...j.facts,...more.filter(a=>!j.facts.includes(a)),...(!j.facts.some(a=>/ done$/.test(a))&&n>=0&&Y.done[n]?[lines[0]]:[])]:lines,j);dsaid.hidden=!said;put(dsaid,said);
      const b=w?.days?.[0]?.date===d?w.days[0]:{marks:[]},of=f=>b.marks.filter(a=>a.title&&f(a.kind)),later_=(b.list||[]).map(id=>get().tasks.find(a=>a.id===id)).filter(Boolean).map(a=>({title:a.text})),part=(name,l)=>{if(!l.length)return[];const u=el('ul');u.append(...l.map(a=>{const r=el('li');r.append(el('time','',a.at==null?'':W.clock(a.at)),el('span','',a.title));return r}));return[el('h4','',name),u]};
      const all_=[...part('What you did',of(a=>a==='done')),...(k<0?part('Meetings',of(a=>a==='meeting')):part('What is planned',[...of(a=>a!=='done'),...later_]))];ddid.hidden=!all_.length;ddid.replaceChildren(...all_);if(all_.length&&k>=0&&dfacts.querySelector('.calm'))dfacts.querySelector('.calm').remove();if(k<=0)mood();
    },again?0:110);
  }
  async function mood(){const d=date,n=Y&&d.startsWith(Y.year+'-')?W.gap(`${Y.year}-01-01`,d):-1;if(!d||ahead_()||!track('mood')?.on)return;const here=d===get().day.date?track('mood').now:0,a=here?{words:MOODS[here-1]}:values.mood?.[n]||(await past.days('mood',1,d).catch(()=>[]))[0];if(date!==d||!a?.words)return;const old=dfacts.querySelector('.calm');old?.remove();put(dmood,`Felt ${low(a.words)}`);if(!dmood.isConnected)dfacts.append(dmood)}

  // ---- finding
  const search=()=>findDay(input.value,{year:Y.year,today:S.today>=0?S.today:0,month:month<0?null:month,marks:Y.marks.map(a=>({...a,name:birth(a)}))});
  input.addEventListener('input',()=>{const a=input.value.trim()?search():null;put(said,a?a.day!=null?W.date(iso(a.day)):W.months[a.month]:'');stems.hold(a?.day??day);spot.poke()});
  find.addEventListener('submit',e=>{e.preventDefault();if(!input.value.trim())return;const a=search(),typed=+/\b(\d{4})\b/.exec(input.value)?.[1];if(!a&&typed&&typed!==Y.year){const o=findDay(input.value,{year:typed}),known=[...years.children].some(b=>+b.textContent===typed);if(o?.day!=null&&(known||typed===own().year)){input.value='';put(said,'');input.blur();return come(W.dayOf(typed,o.day))}put(said,typed>own().year?`${typed} is still to come`:`Nothing from ${typed} here`);return}if(!a){put(said,`No such day in ${Y.year}`);return}input.value='';put(said,'');input.blur();if(a.day==null)spread(a.month);else pick(a.day)});
  input.addEventListener('keydown',e=>{if(e.key==='Escape'){e.preventDefault();input.value='';put(said,'');stems.hold(day);input.blur()}});

  // ---- what it came to, what is coming
  function came_(){
    const s=story(Y),glow=M.map(m=>add(Y.lights.slice(m.first,m.first+m.days))),most=Math.max(1,...glow);came.title(Y.year===own().year?'What the year came to':`What ${Y.year} came to`);none.hidden=!!s.head;tale.hidden=!s.head;came.root.classList.toggle('none',!s.head);
    S.sheaf.months=M.map((m,j)=>Y.today>=0&&m.first>Y.today?-1:glow[j]/most);bound.poke();const key=JSON.stringify([Y.year,s]);if(!s.head||key===written)return;written=key;const l=el('ul');l.append(...s.lines.map(a=>el('li','',a)));if(s.top>=0){const p=el('li');p.append(button(W.date(iso(s.top)),()=>pick(s.top),{kind:'link'}),' was the fullest day.');l.append(p)}tale.replaceChildren(el('b','big',s.head),l);
  }
  const line_=a=>{const r=el('button','row','',{type:'button'}),name=el('span','name'),b=el('b'),small=el('small'),far=el('time');name.append(b,small);r.append(bloom(a.kind),name,far);let mine=a;r.addEventListener('click',()=>come(mine.date));return{root:r,set(a){mine=a;const n=W.gap(get().day.date,a.date),y=a.date.slice(0,4);put(b,birth(a));put(small,W.date(a.date)+(+y===own().year?'':` ${y}`)+(a.sure===false?', the date may still move':''));put(far,W.until(n))}}};
  function coming(){const l=(get().days||[]).slice(0,14);list.hidden=!l.length;quiet.hidden=!!l.length;rows(list,l,a=>a.date+a.kind+a.name,line_)}
  /** Opens a date of any year: a stem of the year that is shown, an earlier year, or only the card when it is still far. */
  async function come(d){const y=+d.slice(0,4);if(y<=own().year&&y!==Y.year&&!await turn(y))return;if(y===Y.year){pick(W.gap(`${y}-01-01`,d));document.getElementById('pages').scrollTo?.({top:0,behavior:ctx.motion?'smooth':'auto'})}else{day=-1;stems.hold(-1);if(month>=0)spread(-1,true);show_(d);document.getElementById('pages').scrollTo?.({top:0,behavior:ctx.motion?'smooth':'auto'})}}

  // ---- where things stand
  function measure(){if(!field.root.clientHeight)return;field.head.style.paddingRight=side?side+22+'px':'';const h=field.head.offsetHeight,f=field.root.clientHeight-under.offsetTop-field.body.offsetTop,s=beside.hidden||field.root.clientWidth<860?0:beside.offsetWidth+14;if(h!==top||f!==foot||s!==side){top=h;foot=f;side=s;spot?.poke()}}
  new ResizeObserver(measure).observe(field.root);
  let lx=-1,lw=-1;const widths=new Map,across=(e,text)=>{const k=e.className+text;if(!widths.get(k)&&e.offsetWidth)widths.set(k,e.offsetWidth);return widths.get(k)||60};
  function tick(){
    if(!stems||!Y)return;if(legend.dataset.night!==String(ctx.isNight()))look(lens);tell();const z=zoom(),x0=stems.box[0]/z,w=stems.box[1]/z-x0;if(w<100)return;if(Math.abs(x0-lx)>.3||Math.abs(w-lw)>.3){lx=x0;lw=w;under.style.marginLeft=x0+'px';under.style.width=w+'px';const f=w<1010;months.classList.toggle('short',f);if(Math.abs(w-wide)>6){wide=w;numbers()}}
    const shown=month<0,n=stems.hot>=0?stems.hot:day,both=(e,k,text)=>{const see=shown&&k>=0;e.hidden=!see;if(!see)return null;if(text)put(e,text);const b=across(e,e.textContent)/2,x=Math.max(b,Math.min(w-b,stems.at(k).x/z-x0));e.style.translate=`${(x-b).toFixed(1)}px 0`;return[x-b,x+b]};
    const a=both(held,n===S.today?-1:n,n>=0?W.day(iso(n)):''),b=both(now,S.today);if(a&&b&&a[0]<b[1]+10&&b[0]<a[1]+10)now.hidden=true;now.classList.toggle('chosen',n===S.today);
  }

  /** The seasons of the ground are those of the place. Asked once for each place: it does not change with the minute. */
  let town=null;function place(t){const s=t.sky;if(!s||town===s.place)return;town=s.place;S.lat=Math.round(s.lat??latitude(s.sun,W.gap(`${t.day.date.slice(0,4)}-01-01`,t.day.date),s.down>s.up?s.down-s.up:null))}

  spread_first();function spread_first(){whole.toggleAttribute('data-off',true)}
  function show(t,names_,all){
    const has=n=>all||names_.includes(n);if(!t.year)return;if(all){for(const f of off)f();off=[stage.each(tick)]}
    if(has('sky')||all)place(t);if(has('year')||has('days')||has('goals'))if(!Y||Y.year===t.year.year||Y.year===own().year)lay(t.year);
    if(has('life')){lenses.root.querySelectorAll('.chip').forEach((b,j)=>{b.hidden=!usable(LENSES[j][0])});values={};look(lens);if(lens!=='mood')fetch('mood')}
    if(has('days')||has('day'))coming();if((has('journal')||has('life'))&&date===t.day.date&&!beside.hidden&&!all)show_(date);
    measure();if(!ctx.motion){settle();requestAnimationFrame(tick)}
  }
  const go=n=>{pick(Math.max(0,Math.min(Y.lights.length-1,n)),true)};
  return{
    show,hide(){for(const f of off)f();off=[]},resize(){measure();numbers();if(!ctx.motion)requestAnimationFrame(tick)},open({date:d}){if(/^\d{4}-\d\d-\d\d$/.test(d||''))come(d)},newday(){Y=null},
    key(e){
      if(e.target.closest?.('input,textarea')||e.ctrlKey||e.altKey||e.metaKey||!Y)return false;const from=day>=0?day:S.today>=0?S.today:0,at=e.target===reach;
      const to={ArrowLeft:()=>from-1,ArrowRight:()=>from+1,...(at?{Home:()=>month<0?0:M[month].first,End:()=>month<0?Y.lights.length-1:M[month].first+M[month].days-1,PageUp:()=>leap(from,-1),PageDown:()=>leap(from,1),Enter:()=>from,' ':()=>from}:{})}[e.key];if(to){e.preventDefault();go(to());return true}
      if(e.key==='Escape'&&!beside.hidden){close();return true}if(e.key==='Escape'&&month>=0){spread(-1);return true}return false;
    },
  };
  /** The same day a month earlier or later. */
  function leap(n,by){const j=monthOf(n),k=Math.max(0,Math.min(11,j+by));return M[k].first+Math.min(n-M[j].first,M[k].days-1)}
}
