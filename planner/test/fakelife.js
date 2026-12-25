// The part of the stand-in that keeps an eye on things: trackers, habits and their kites, the week, goals and the journal. Used by fake.js.
// The same rules as in app/trackers.py, app/year.py and app/planner.py. build/planner_same_test.py asks both sides the same things and compares every word.
export const DAYS=['Monday','Tuesday','Wednesday','Thursday','Friday','Saturday','Sunday'],MONTHS=['January','February','March','April','May','June','July','August','September','October','November','December'],NUM=['no','one','two','three','four','five','six','seven','eight','nine','ten','eleven','twelve'];
import {cut} from './fakeday.js';
const MOOD=['','Low','A bit low','Even','Good','Very good'],ENERGY=['','Worn out','A bit tired','Steady','Lively','Full of energy'],MORE={sleep:'You slept longer',journal:'You wrote more',water:'You drank more',reading:'You read more',movement:'You moved more',focus:'You focused longer',rest:'You rested longer',mood:'Your mood was brighter',energy:'You had more energy',money:'You spent more',medicine:'You took more'};
const BLANK={id:'',name:'',kind:'count',thing:'stone',goal:0,unit:'',step:1,on:true,private:false,own:false,order:0,parts:[],since:''};
/** What Drift begins with. */
export const FIRST=[['water','Water','count','glass',8,'glasses',1,true],['sleep','Sleep','hours','clock',480,'',15,true],['mood','Mood','scale','lamp',5,'',1,true],['energy','Energy','scale','lamp',5,'',1,true],['focus','Focus','count','hourglass',120,'min',5,true],['rest','Rest','count','hourglass',0,'min',1,true],['reading','Reading','count','book',20,'pages',5,false],['movement','Movement','count','boots',30,'min',10,false],['medicine','Vitamins','yes','box',1,'',1,false],['money','Money','amount','jar',0,'₹',10,false],['without','Days without','since','tally',0,'',1,false],['cycle','Cycle','dates','disc',0,'',1,false,true],['journal','Journal','page','notebook',0,'',1,true]].map(([id,name,kind,thing,goal,unit,step,on,secret=false],order)=>({...BLANK,id,name,kind,thing,goal,unit,step,on,private:secret,order}));
export const pad=n=>String(n).padStart(2,'0'),isoOf=d=>`${d.getFullYear()}-${pad(d.getMonth()+1)}-${pad(d.getDate())}`,dateOf=iso=>{const [y,m,d]=iso.split('-').map(Number);return new Date(y,m-1,d)},NUMBER=new Map,NAME=new Map,number=iso=>{let n=NUMBER.get(iso);if(n===undefined){const [y,m,d]=iso.split('-').map(Number);NUMBER.set(iso,n=Date.UTC(y,m-1,d)/864e5)}return n},plus=(iso,n)=>{const k=number(iso)+n;let a=NAME.get(k);if(!a)NAME.set(k,a=new Date(k*864e5).toISOString().slice(0,10));return a},gap=(a,b)=>number(b)-number(a),wday=iso=>((number(iso)+3)%7+7)%7;   // Every day has a number, counted once.
export const isDate=v=>typeof v==='string'&&/^\d{4}-\d\d-\d\d$/.test(v)&&isoOf(dateOf(v))===v,int=(v,a,b)=>Number.isInteger(v)&&v>=a&&v<=b,cap=s=>s?s[0].toUpperCase()+s.slice(1):s,low=s=>s?s[0].toLowerCase()+s.slice(1):s,num=n=>NUM[n]||String(n),things=n=>`${num(n)} ${n===1?'thing':'things'}`,span=m=>m<60?`${m} min`:m%60?`${Math.floor(m/60)} h ${m%60} min`:`${m/60} h`,bits=v=>[...(v||0).toString(2)].filter(a=>a==='1').length,even=v=>Math.round(v*100)/100;
export const one=u=>/(ss|sh|ch|x)es$/.test(u)?u.slice(0,-2):/ies$/.test(u)&&!['movies','cookies'].includes(u)?u.slice(0,-3)+'y':/[^s]s$/.test(u)?u.slice(0,-1):u,money=(v,u)=>{const t=v.toLocaleString(u==='\u20b9'?'en-IN':'en-US',{minimumFractionDigits:Number.isInteger(v)?0:2,maximumFractionDigits:2});return/[a-z]$/i.test(u)?`${t} ${u}`:u+t},line=(v,most=200)=>typeof v==='string'?[...v.replace(/[\u0000-\u001f\u007f-\u009f\u2028-\u202e\u2066-\u2069\ufeff\ud800-\udfff]/gu,' ').split(/\s+/).filter(Boolean).join(' ')].slice(0,most).join('').trim():'';
/** The way Python rounds: exactly between two numbers it takes the even one. */
export const near=(v,k=1000)=>{const a=v*k,b=Math.floor(a);return(a-b===.5?b+b%2:Math.round(a))/k},ident=v=>typeof v==='string'&&/^[A-Za-z0-9]{1,40}$/.test(v);

/** M: the model of fake.js. env: what this part needs from there. */
export function createLife(M,env){
  const {rows,done,today,minute,seconds,clock,days,coming,change,make,tick,day,keep,refuse}=env,{ticked}=days;M.trackers??=structuredClone(FIRST);M.track??={};M.pages??={};M.goals??=[];M.did??={};M.early??={};M.meets??={};M.skies??={};M.focusgoal??=120;M.meals??={};let paged=null,made=0;
  const bad=(say='')=>refuse('bad',say),gone=()=>refuse('gone','That one is no longer there.'),newId=()=>(Date.now()*16+ ++made).toString(16).slice(-7).padStart(7,'0');
  // ---- trackers
  const goalOf=t=>t.id==='water'?M.water.goal:t.id==='focus'?M.focusgoal:t.kind==='yes'?t.parts.length||1:t.kind==='scale'?5:t.kind==='count'||t.kind==='hours'?t.goal:0,list=()=>M.trackers.map(t=>({...t,goal:goalOf(t)})).sort((a,b)=>a.order-b.order),find=id=>list().find(t=>t.id===id)||(ident(id)?gone():bad());
  const allowed=(t,v)=>({hours:()=>Array.isArray(v)&&v.length===2&&int(v[0],-720,1439)&&int(v[1],v[0]+10,Math.min(1439,v[0]+1080)),amount:()=>typeof v==='number'&&even(v)>0&&even(v)<=1e9,count:()=>int(v,1,1e5),scale:()=>int(v,1,5),yes:()=>int(v,1,2**(t.parts.length||1)-1),since:()=>v===1,dates:()=>v===1})[t.kind]?.()||false;
  const held=(t,iso)=>{const l=M.log[iso];if(t.id==='water')return(iso===today()?M.water.now:l?.water)||null;if(t.id==='focus')return Math.floor(l?.focus||0)||null;if(t.id==='rest')return Math.floor((l?.rest||0)/60)||null;if(t.kind==='page')return!!(l?.line||M.pages[iso])||null;let v=M.track[iso]?.[t.id];if(t.kind==='yes'&&Number.isInteger(v))v&=2**(t.parts.length||1)-1;return v==null||!allowed(t,v)?null:v};
  const daysOf=t=>{const o=new Set;if(t.id==='water'||t.id==='focus'||t.id==='rest'||t.kind==='page')for(const iso of [...Object.keys(M.log),...Object.keys(M.pages),today()]){if(held(t,iso))o.add(iso)}else for(const iso in M.track)if(t.id in M.track[iso])o.add(iso);return[...o].filter(a=>a<=today()).sort()};
  const starts=t=>[...new Set([...daysOf(t),...(t.since?[t.since]:[])])].sort(),firsts=t=>{const o=[];let last='';for(const iso of daysOf(t)){if(!last||gap(last,iso)>7)o.push(iso);last=iso}return o},spent=(t,iso)=>even(Object.keys(M.track).filter(a=>a.slice(0,7)===iso.slice(0,7)&&a<=iso).reduce((n,a)=>n+(M.track[a][t.id]||0),0));
  const full=(t,v)=>!t.goal||!['count','hours','scale','yes'].includes(t.kind)?null:near(Math.min(1,(v==null?0:t.kind==='yes'?bits(v):t.kind==='hours'?v[1]-v[0]:v)/t.goal));
  const bare=(t,v)=>({hours:()=>span(v[1]-v[0]),scale:()=>t.id==='mood'?MOOD[v]:t.id==='energy'?ENERGY[v]:`${v} of 5`,yes:()=>t.parts.length>1?`${bits(v)} of ${t.parts.length}`:t.id==='medicine'?'Taken':'Done',amount:()=>money(v,t.unit),count:()=>t.unit==='min'?span(v):`${v.toLocaleString('en')} ${v===1?one(t.unit):t.unit}`.trim(),since:()=>'Started again',dates:()=>'Marked'})[t.kind]();
  function say(t,v,iso=today()){
    const now=iso===today(),k=t.kind,end=now?' today':'';
    if(k==='page')return v?((M.pages[iso]||'').length<200?'A line':'A page')+end:now?'Nothing yet':'Nothing was written on this day.';if(k==='since'){const s=starts(t).at(-1),n=s?gap(s,today()):0;return!n?'Since today':n===1?'1 day':`${n.toLocaleString('en')} days`}if(k==='dates'){const s=firsts(t).at(-1),n=s?gap(s,today())+1:0;return n&&n<=120?`Day ${n}`:'Mark a first day'}
    if(v==null)return({hours:'Not written down yet',yes:'Not yet',amount:(t.id==='money'?'Nothing spent':'Nothing')+end})[k]||'Nothing yet';const text=bare(t,v);if(k==='hours')return text+(t.id==='sleep'?' asleep':'');
    if(k==='yes'){const n=bits(v),all=t.parts.length,word=t.id==='medicine'?'taken':'done';return all<2?text:n===all?`All ${all} ${word}`:`${n} of ${all} ${word}`}if(k==='amount')return text+(t.id==='money'?' spent':'')+end;if(t.id==='focus'||t.id==='rest')return`${text} of ${t.id}`;return k==='count'&&t.goal?`${v.toLocaleString('en')} of ${t.goal.toLocaleString('en')} ${t.goal===1?one(t.unit):t.unit}`.trim():text;
  }
  function detail(t,v,iso=today()){
    if(t.kind==='hours'&&v)return`${t.id==='sleep'?'Slept ':''}${clock((v[0]+1440)%1440)} to ${clock((v[1]+1440)%1440)}.`;if(t.kind==='yes'&&v&&t.parts.length>1&&bits(v)<t.parts.length){const a=t.parts.filter((_,j)=>!(v>>j&1));return`${a.length>1?a.slice(0,-1).join(', ')+' and '+a.at(-1):a[0]} ${a.length>1?'are':'is'} still to come.`}
    if(t.kind==='amount'){const n=spent(t,iso);return n?`${money(n,t.unit)} this month.`:''}if(t.kind==='since'){const p=starts(t);if(!p.length)return'';if(p.length<2)return`It began ${dayOf(p[0])}.`;const n=Math.max(...p.map((a,j)=>gap(a,p[j+1]||today())));return`The longest so far is ${n.toLocaleString('en')} ${n===1?'day':'days'}.`}
    if(t.kind==='dates'){const p=firsts(t),g=p.slice(1).map((a,j)=>gap(p[j],a)).slice(-3),a=Math.min(...g),b=Math.max(...g);return!g.length?'':g.length<2?`The last one was ${a} days long.`:`The last ${num(g.length)} were ${a}${b>a?` to ${b}`:''} days apart.`}return'';
  }
  /** on Saturday, today, tomorrow, on 3 January. */
  function dayOf(iso){const n=gap(today(),iso);return n===0?'today':n===1?'tomorrow':'on '+(n>0&&n<7?DAYS[wday(iso)]:`${+iso.slice(8)} ${MONTHS[iso.slice(5,7)-1]}${Math.abs(n)>300?' '+iso.slice(0,4):''}`)}
  const shown=t=>{const v=held(t,today());return{...t,now:v,full:full(t,v),say:t.id==='focus'&&env.timer().until?`${Math.max(1,Math.ceil((env.timer().until-seconds())/60))} min left`:say(t,v),first:[daysOf(t)[0],t.since].filter(Boolean).sort()[0]||'',detail:detail(t,v),...(t.kind==='amount'?{month:spent(t,today())}:{})}};
  /** Write a value, and give the steps back, with those of what moves with it. */
  function write(t,iso,v){
    if(['focus','rest'].includes(t.id)||t.kind==='page'||v!==null&&!allowed(t,v))bad();if(typeof v==='number')v=even(v);const old=held(t,iso),raw=M.track[iso]?.[t.id],more=env.follow(t.id,iso,old,v);store(t,iso,v);
    return[{text:()=>JSON.stringify(held(t,iso)),back:()=>store(t,iso,t.id==='water'?old:raw??null)},...more];
  }
  const store=(t,iso,v)=>{if(t.id==='water'){if(iso===today())M.water.now=v||0;else(M.log[iso]??={done:0,focus:0,rest:0,line:''}).water=v||0}else if(v==null)delete M.track[iso]?.[t.id];else(M.track[iso]??={})[t.id]=v};
  /** So much more, or less, never below nothing. */
  const added=(t,iso,by)=>{if(!['count','amount'].includes(t.kind)||typeof by!=='number'||!by||Math.abs(by)>1e4||t.kind==='count'&&!Number.isInteger(by))bad();const v=even((held(t,iso)||0)+by);return write(t,iso,v>0?Math.min(v,t.kind==='count'?1e5:1e9):null)};
  const told=(t,iso,steps)=>{const v=held(t,iso);return{now:v,say:say(t,v,iso),undo:keep([],steps)}},onDay=(m,free=true)=>{const iso='date' in m?m.date:free?today():bad();if(!isDate(iso)||iso<'2000-01-01'||iso>today())bad();return iso};
  function fit(t,k,v){const ok={name:()=>!!line(v,40),goal:()=>['count','hours'].includes(t.kind)&&int(v,...({water:[1,24],focus:[5,600]}[t.id]||[0,t.kind==='hours'?1080:1e5])),unit:()=>typeof v==='string'&&['count','amount'].includes(t.kind),step:()=>['count','amount','hours'].includes(t.kind)&&typeof v==='number'&&v>0&&v<=1e4&&(t.kind==='amount'||Number.isInteger(v)),on:()=>typeof v==='boolean',private:()=>typeof v==='boolean',parts:()=>t.kind==='yes'&&Array.isArray(v)&&v.length<=6&&v.every(a=>typeof a==='string'),since:()=>t.kind==='since'&&(v===''||isDate(v)&&v>='2000'&&v<=today()),order:()=>int(v,0,9999)}[k];if(!ok||!ok())bad();return k==='name'?line(v,40):k==='unit'?line(v,16)||(t.kind==='amount'?'\u20b9':''):k==='step'?even(v)||.01:k==='parts'?[...new Set(v.map(a=>line(a,24)).filter(Boolean))]:v}
  /** Other settings for one of them. Gives those that were there. */
  function settle(id,new_){
    const t=find(id),a=M.trackers.find(a=>a.id===id),old=Object.fromEntries(Object.keys(new_).map(k=>[k,t[k]])),{order,goal,...rest}=new_;if(t.kind==='since'&&rest.on&&!rest.since&&!t.since&&!daysOf(t).length){old.since=t.since;rest.since=today()}
    if(rest.parts){const a=t.parts,b=rest.parts,still=a.length===b.length||a.length<b.length&&a.every((p,j)=>p===b[j]||!b.includes(p)&&!a.includes(b[j])),place=b.map((p,j)=>a.includes(p)?a.indexOf(p):still&&j<a.length&&!b.includes(a[j])?j:-1);for(const iso of Object.keys(M.track)){const v=held(t,iso);if(v)store(t,iso,(!b.length?1:!a.length?2**b.length-1:place.reduce((n,k,j)=>n|(k>=0&&v>>k&1?1<<j:0),0))||null)}}
    if(goal!==undefined){if(id==='water')M.water.goal=goal;else if(id==='focus')M.focusgoal=goal;else rest.goal=goal}Object.assign(a,rest);if(order!==undefined){const ids=list().map(a=>a.id).filter(a=>a!==id);ids.splice(order,0,id);ids.forEach((k,j)=>{M.trackers.find(a=>a.id===k).order=j})}return old;
  }
  /** Changes them, and gives the steps back. */
  function setting(id,new_){
    const value=iso=>M.track[iso]?.[id]??null,was=new_.parts?Object.keys(M.track).filter(iso=>value(iso)!=null).map(iso=>[iso,value(iso)]):[],old=settle(id,new_),late=was.map(([iso])=>value(iso));
    return[{text:()=>JSON.stringify(Object.keys(old).map(k=>list().find(t=>t.id===id)?.[k])),back(){const same=was.filter(([iso],j)=>value(iso)===late[j]);settle(id,old);for(const [iso,v] of same)store(find(id),iso,v)}}];
  }
  // ---- habits, the kites
  const ishabit=r=>!r.done&&['daily','weekdays','weekly'].includes(r.repeat)&&!r.plain,ASK={daily:[0,1,2,3,4,5,6],weekdays:[0,1,2,3,4]};
  /** The planned days it was done for. After midnight that was the evening before, and between two planned days the last one when it was still open, else the next. */
  function credited(id,on){const out=new Set(),early=new Set(M.early[id]||[]),did=[...(M.did[id]||[])].sort(),step=(iso,n)=>{do iso=plus(iso,n);while(!on.includes(wday(iso)));return iso};for(const a of did)if(!early.has(a)&&on.includes(wday(a)))out.add(a);for(const a of did)if(early.has(a)||!on.includes(wday(a))){const b=step(a,-1);out.add(!out.has(b)?b:on.includes(wday(a))?a:step(a,1))}return out}
  function habit(r){
    const T=today(),on=ASK[r.repeat]||r.days,did=credited(r.id,on),up=ticked(r),day=r.due?isoOf(new Date(r.due*1000)):T,due=up||day<=T,first=[...did].sort()[0]||'',daily=on.length===7,unit=daily?'days':'times',most=daily?28:12,mine=+(up&&day>T),late=!up&&day<=T?day:'';let row=mine,b=mine,n=mine,k;
    for(k=plus(T,-1);first&&k>=first&&(did.has(k)||k===late||!on.includes(wday(k)));k=plus(k,-1))row+=did.has(k);for(k=plus(T,-1);first&&k>=first&&b<most;k=plus(k,-1))if(on.includes(wday(k))&&k!==late){b++;n+=did.has(k)}
    const old=first&&first<T,inrow=row>1?`${row} ${unit} in a row`:'',part=n?b>3?`${n} of the last ${b} ${unit}`:['Once','Twice','Three times'][n-1]+' so far':'',words=due?old&&(inrow||part)||'Begins today':(old?'Next ':'Begins ')+dayOf(day),name=r.text.replace(/\.+$/,'');
    return{id:r.id,text:r.text,done:up,doneAt:up?r.doneAt:0,due,next:due?'':day,row,seen:[n,b],say:words,tip:`${name}. ${due?[words,inrow&&n<b?part:''].filter(Boolean).join(', '):[words,old?inrow||part:''].filter(Boolean).join('. ')}.`};
  }
  const habits=()=>rows().filter(ishabit).map(habit);
  function life(){
    const all=habits(),kites=all.slice(0,8),more=all.length-kites.length,out=[kites.filter(a=>a.done).length,kites.filter(a=>a.due).length],[a,b]=out,L=list().map(shown),there=k=>{const t=L.find(t=>t.id===k);return t?.on?t.now:null},mood=there('mood'),energy=there('energy'),lamp=[mood&&MOOD[mood],energy&&ENERGY[energy]].filter(Boolean);
    const text=!kites.length?'':!b?kites.length>1?'All kites rest today.':'The kite rests today.':b===1?a?'The kite is up.':'One kite is waiting for wind.':a===b?`${b===2?'Both':'All '+num(b)} kites are up.`:!a?`None of ${num(b)} kites is up yet.`:`${cap(num(a))} of ${num(b)} kites ${a===1?'is':'are'} up.`;
    return{date:today(),list:L,habits:kites,more,out,say:text+(text&&more?` ${cap(num(more))} more ${more===1?'is':'are'} in your tasks.`:''),lamp:lamp.length?lamp[0]+(lamp[1]?', '+low(lamp[1]):''):'Nothing yet'};
  }
  function month(m){
    const t=find(m.id),end=onDay(m),isos=Array.from({length:30},(_,j)=>plus(end,j-29)),last=end===today()?'the last 30 days':'these 30 days',v=isos.map(a=>held(t,a)),out={id:t.id,from:isos[0],values:v};let n,days,words;
    if(t.kind==='since'){const p=starts(t),far=isos.map(a=>{const s=p.filter(b=>b<=a).at(-1);return s?gap(s,a):null}),most=Math.max(1,...far.map(a=>a||0)),z=far.at(-1),text=a=>`${a.toLocaleString('en')} ${a===1?'day':'days'}`;return{...out,days:far.map(a=>a==null?null:near(a/most)),words:far.map((a,j)=>a==null?null:!a&&v[j]?'Started again':a?text(a):'The first day'),say:detail(t),count:z?text(z)+'.':z===0?'Since today.':'',usual:''}}
    if(t.kind==='page'){n=isos.map((a,j)=>v[j]?(M.pages[a]||'').length<200?1:2:null);days=n.map(a=>a&&a/2);words=n.map(a=>a&&['A line','A page'][a-1])}else{n=v.map(a=>a==null?null:t.kind==='hours'?a[1]-a[0]:t.kind==='yes'?bits(a):a);const top=t.goal||Math.max(1,...n.map(a=>a||0));days=n.map(a=>a==null?null:near(Math.min(1,a/top)));words=v.map(a=>a==null?null:bare(t,a))}
    const k=n.filter(a=>a!=null).length,count=k?`${cap(num(k))} of ${last} ${k===1?'has':'have'} something.`:`Nothing in ${last}.`;if(t.kind==='dates')return{...out,days,words,say:detail(t),count,usual:''};const usual=commonly(t,n,isos);return{...out,days,words,say:k<5?'It takes a few more days to say something.':sides(t,n,isos)||usual&&usual+'.',count,usual:k<5?'':usual};
  }
  /** Whether weekends are different, when that can be told. */
  function sides(t,v,isos){const W=[[],[]];v.forEach((a,j)=>{if(a!=null)W[+(wday(isos[j])>4)].push(a)});if(W[0].length+W[1].length<12||W.some(a=>a.length<3))return'';const [q,p]=W.map(a=>a.reduce((x,y)=>x+y,0)/a.length);return Math.max(p,q)<1.1*Math.min(p,q)?'':`${MORE[t.id]||t.name+': more'} on ${p>q?'weekends':'weekdays'}.`}
  /** What is usual, without a point at the end. */
  function commonly(t,v,isos){
    const a=v.filter(x=>x!=null).sort((x,y)=>x-y),lo=a[0],hi=a.at(-1),k=t.kind,five=x=>span(near(x/5,1)*5);if(!a.length||k==='page')return'';
    if(k==='hours'){const mid=near(a[a.length>>1]/5,1)*5,night=t.id==='sleep'?'night':'day';return a.filter(x=>Math.abs(x-mid)<=45).length*2>a.length?`${span(mid)} on most ${night}s`:`Between ${five(lo)} and ${five(hi)} a ${night}`}
    const times=x=>a.filter(b=>b===x).length;if(k==='scale'){const most=a.find(x=>times(x)===Math.max(...a.map(times)));return times(most)*2>a.length?`${bare(t,most)} on most days`:`Between ${low(bare(t,lo))} and ${low(bare(t,hi))}`}
    if(k==='yes'){const n=t.parts.length;if(n>1)return times(n)*2>a.length?`All ${n} on most days`:lo<hi?`Between ${lo} and ${hi} of ${n} a day`:`${lo} of ${n} on most days`;const d=isos.filter((_,j)=>v[j]!=null).at(-1);return`The last time was ${DAYS[wday(d)]} ${+d.slice(8)} ${MONTHS[d.slice(5,7)-1]}`}
    if(k==='amount')return lo<hi?`Between ${money(lo,t.unit)} and ${money(hi,t.unit)} a day`:`${money(lo,t.unit)} a day`;return`${lo<hi?`Between ${t.unit==='min'?span(lo):lo.toLocaleString('en')} and `:''}${bare(t,hi)} a day`;
  }
  // ---- the week
  const INVENTED=[['Reply to the school',5],['Send the slides',40],['Tax papers in order',60],['Groceries',30],['Write to the bank',15],['Run by the canal',35],['Clear the balcony',45]];
  /** What was done on a day that is over. An example day only knows how much it was: the habits of that day have their names, the rest gets a few. */
  const doneOn=iso=>{const L=M.log[iso];if(iso===today())return done();if(L?.list)return L.list;const kept=rows().filter(r=>(M.did[r.id]||[]).includes(iso));return Array.from({length:Math.min(L?.done||0,12)},(_,j)=>{const r=kept[j],k=j-kept.length,[title,mins]=INVENTED[(Math.abs(k)*3+wday(iso)*2)%7];return r?{id:r.id,title:r.text,at:r.at??540,mins:r.mins}:{id:`p${iso.replace(/-/g,'')}x${j}`,title,at:Math.min(1300,530+k*145+wday(iso)*7),mins}}).sort((x,y)=>x.at-y.at)};
  function week(from=today()){const names={};for(const a of coming(from,6))if(a.kind!=='entry')(names[a.date]??=[]).push(a.name+(a.kind==='birthday'?"'s birthday":''));return{from,days:Array.from({length:7},(_,n)=>{const iso=plus(from,n);return days.weekday(iso,rows(),doneOn(iso),{name:(names[iso]||[]).slice(0,2).join(' and '),sky:M.skies[iso]||null,meal:M.meals[iso]||'',known:iso===today()?day():null})})}}
  const ahead=m=>{if(!isDate(m.date)||m.at!=null&&!int(m.at,0,1439)||gap(today(),m.date)>370)bad();if(m.date<today())bad('That time has gone by.')};
  /** Give a task another day. One with a time keeps its minute, one without gets a place there. */
  function carry(r,iso,at){
    const now=iso===today(),dated=r.due&&!r.deadline;let full=false;if(at==null&&dated){const d=new Date(r.due*1000);at=d.getHours()*60+d.getMinutes()}else if(at==null&&r.spot&&days.fits(r,rows(),iso,r.spot.at))at=r.spot.at;
    if(at==null||now&&at<minute()&&!(dated&&r.due>=seconds())){at=days.room(r,rows(),iso);if(at==null){full=true;at=now?Math.min(1439,Math.ceil(minute()/15)*15):M.hours[0]*60}}
    if(dated){change(r,{date:iso,at});r.spot=null}else r.spot={date:iso,at};r.wait='';const n=gap(today(),iso);return{at,say:full?'It is a full day.':`${cut(r.text,60)}, ${n<2?['today','tomorrow'][n]:`${DAYS[wday(iso)]} ${+iso.slice(8)} ${MONTHS[iso.slice(5,7)-1]}`} at ${clock(at)}`};
  }
  // ---- goals and the journal
  const GONE='That one is no longer there.',aim=id=>M.goals.find(g=>g.id===id)||(ident(id)?gone():bad()),stepOf=(g,id)=>g.steps.find(s=>s.id===id)||refuse(ident(id)?'gone':'bad',GONE),spoken=iso=>{const d=dateOf(iso);return`${d.getDate()} ${MONTHS[d.getMonth()]}${Math.abs(gap(today(),iso))>300?' '+d.getFullYear():''}`};
  function goals(){const list=M.goals.map(g=>{const steps=g.steps.map(s=>({...s,task:rows().some(r=>r.id===s.task)?s.task:''})),n=steps.filter(s=>s.done).length,s=steps.find(s=>!s.done);return{id:g.id,name:g.name,date:g.date,made:g.made,steps,done:n,say:!n?'Nothing yet':n===steps.length?'Every step is done':`${n} of ${steps.length} steps`,next:s?.id||'',by:g.date?`${g.date<today()?'The date was':'By'} ${spoken(g.date)}`:'',then:s?`Next: ${/^.[a-z]/.test(s.text)?low(s.text):s.text}`:'',sailed:n&&n===steps.length?g.sailed||'':''}}),d=list.filter(g=>g.date>=today()&&!(g.steps.length&&g.done===g.steps.length)).map(g=>g.date).sort()[0];return{list,say:list.length?`${cap(num(list.length))} ${list.length===1?'goal':'goals'}.${d?` The next date is ${spoken(d)}.`:''}`:'Every step you take lets the balloon rise. Name a goal, and its first step.'}}
  /** The step back for one goal as a whole. at: where it stood, when it was taken away. */
  const goalBack=(id,old,at=1e9)=>({text:()=>JSON.stringify(M.goals.find(g=>g.id===id)),back(){const n=M.goals.findIndex(g=>g.id===id);if(n>=0)M.goals.splice(n,1,...(old?[old]:[]));else if(old)M.goals.splice(Math.min(at,M.goals.length),0,old)}});
  function facts(iso){const t=id=>find(id),out=[],s=t('sleep').on&&held(t('sleep'),iso);if(s)out.push('Slept '+span(s[1]-s[0]));let n=doneOn(iso).length;if(iso===today()){const a=life();if(a.out[1])out.push(a.say.split('. ')[0].replace(/\.$/,''));const ids=habits().map(a=>a.id);n=done().filter(d=>!ids.includes(d.id)).length}if(n)out.push(cap(things(n))+' done');for(const k of ['focus','water']){const v=held(t(k),iso);if(v&&t(k).on)out.push(say(t(k),v,iso))}return out}
  const journal=iso=>({date:iso,text:M.pages[iso]||'',line:M.log[iso]?.line||'',facts:facts(iso)});
  // ---- the commands
  const DO={
    'track.set'(m){const t=find(m.id),iso=onDay(m);return told(t,iso,'value' in m?write(t,iso,m.value):bad())},
    'track.add'(m){const t=find(m.id),iso=onDay(m);return told(t,iso,added(t,iso,m.by))},
    'track.change'(m){const {t:_,n,do:__,id,...new_}=m,t=find(id);if(!Object.keys(new_).length)bad();for(const k in new_)new_[k]=fit(t,k,new_[k]);return{undo:keep([],setting(id,new_))}},
    'track.new'(m){
      const {t:_,n,do:__,name,kind,...more}=m;if(Object.keys(more).some(k=>!['goal','unit','step','parts','since','private'].includes(k))||!line(name,40)||!['count','hours','scale','yes','amount','since'].includes(kind))bad();if(M.trackers.length>=24)refuse('full','24 things are already here.');const t={...BLANK,id:'t'+newId(),name:line(name,40),kind,own:true,order:Math.max(...M.trackers.map(a=>a.order))+1,...({hours:{step:15},amount:{step:10,unit:'\u20b9'},since:{since:today()},scale:{goal:5}}[kind]||{})};
      for(const k in more)t[k]=fit(t,k,more[k]);M.trackers.push(t);return{id:t.id,undo:keep([],[{text:()=>JSON.stringify(M.trackers.find(a=>a.id===t.id)),back(){M.trackers=M.trackers.filter(a=>a.id!==t.id)}}])}},
    'track.remove'(m){const t=find(m.id);if(!t.own)bad();const at=M.trackers.findIndex(a=>a.id===t.id),[old]=M.trackers.splice(at,1);return{undo:keep([],[{text:()=>M.trackers.some(a=>a.id===t.id),back(){M.trackers.splice(at,0,old)}}])}},
    'life.month':month,
    'life.year'(m){
      if(!int(m.year,2000,+today().slice(0,4)))bad();const a=`${m.year}-01-01`,N=gap(a,`${m.year+1}-01-01`),isos=Array.from({length:N},(_,n)=>plus(a,n)),T=today();if(m.id!=='habits')find(m.id);
      if(m.id==='habits'){const all=rows().filter(ishabit).map(r=>{const on=ASK[r.repeat]||r.days,did=credited(r.id,on);return{on,did,first:[...did].sort()[0]||''}});return{id:m.id,year:m.year,days:isos.map(iso=>{let c=0,b=0;for(const h of all)if(h.first&&iso>=h.first&&iso<=T&&h.on.includes(wday(iso))){c++;b+=h.did.has(iso)}return c?near(b/c*100,1):0})}}
      const t=find(m.id),got=isos.map(iso=>iso<=T?held(t,iso):null);if(t.kind==='since'){const p=starts(t),far=isos.map(iso=>{const s=iso<=T&&p.filter(b=>b<=iso).at(-1);return s?gap(s,iso)+1:0}),most=Math.max(...far)||1;return{id:m.id,year:m.year,days:far.map(v=>near(100*v/most,1))}}
      const v=got.map((x,n)=>x==null?null:t.kind==='hours'?x[1]-x[0]:t.kind==='yes'?bits(x):t.kind==='page'?(M.pages[isos[n]]||'').length>=200?2:1:x),top=t.kind==='page'?2:t.goal||Math.max(0,...v.filter(x=>x!=null))||1;return{id:m.id,year:m.year,days:v.map(x=>x==null?0:Math.max(6,Math.min(100,near(100*x/top,1))))}},
    'year.read'(m){if(!int(m.year,2000,+today().slice(0,4)-1))bad();return env.year(m.year)},
    'goal.set'(m){
      const {t:_,n,do:__,id,...rest}=m,was=id!=null?aim(id):null,old=structuredClone(was);if(Object.keys(rest).some(k=>!['name','date','steps'].includes(k)))bad();for(const k in rest)if(rest[k]==null)delete rest[k];const {steps}=rest,name=line('name' in rest?rest.name:old?.name,80),date=rest.date??old?.date??'';
      if(!name||date!==''&&!isDate(date)||steps!==undefined&&(!Array.isArray(steps)||steps.length>40||steps.some(s=>typeof s?.text!=='string')))bad();if(!old&&M.goals.length>=24)refuse('full','24 goals are already here.');const g=was||{id:'g'+newId(),name,date,made:today(),steps:[]},have=new Map(g.steps.map(s=>[s.id,s]));
      Object.assign(g,{name,date});if(steps)g.steps=steps.filter(s=>line(s.text,120)).map(s=>{const a=have.get(s.id);have.delete(s.id);return{...(a||{id:'s'+newId(),done:0,task:''}),text:line(s.text,120)}});if(!was)M.goals.push(g);return{id:g.id,undo:keep([],[goalBack(g.id,old)])}},
    'goal.step'(m){const g=aim(m.id);if(typeof m.done!=='boolean')bad();const s=stepOf(g,m.step),r=rows().find(r=>r.id===s.task),undo=keep(r?[r.id]:[],[goalBack(g.id,structuredClone(g))]);if(r&&ticked(r)!==m.done)tick(r,m.done);if(!!s.done!==m.done)s.done=m.done?seconds():0;return{undo}},
    'goal.place'(m){const g=aim(m.id),s=stepOf(g,m.step),old=rows().find(r=>r.id===s.task);if(s.done||old&&(old.done||old.repeat))bad();ahead(m);const r=old||make(line(s.text),g.id),undo=keep([r.id],[goalBack(g.id,structuredClone(g))]);if(!old)rows().unshift(r);s.task=r.id;return{task:r.id,...carry(r,m.date,m.at),undo}},
    'goal.sail'(m){const g=aim(m.id);if(typeof m.on!=='boolean'||m.on&&!(g.steps.length&&g.steps.every(s=>s.done)))bad();const undo=keep([],[goalBack(g.id,structuredClone(g))]);g.sailed=m.on?today():'';return{undo}},
    'goal.drop'(m){const g=aim(m.id),at=M.goals.indexOf(g);M.goals.splice(at,1);return{undo:keep([],[goalBack(g.id,g,at)])}},
    /** The page comes again and again while somebody writes. All of it is one step to take back, until they stop for a minute or most of the page goes at once. */
    'journal.set'(m){
      const iso=onDay(m,false),get=()=>M.pages[iso]||'',put=v=>{if(v)M.pages[iso]=v;else delete M.pages[iso]},old=get(),p=paged;if(typeof m.text!=='string'||m.text.length>20000)bad();const text=m.text.replace(/\r\n?|[\u2028\u2029]/g,'\n').replace(/\t/g,' ').replace(/[\u0000-\u0009\u000b-\u001f\u007f-\u009f\u202a-\u202e\u2066-\u2069\ufeff\ud800-\udfff]/gu,'');put(text.trim()?text:'');
      paged={iso,text:get(),at:Date.now(),undo:p?.iso===iso&&p.text===old&&Date.now()-p.at<6e4&&2*text.length>=old.length&&env.again(p.undo)?p.undo:keep([],[{text:get,back:()=>put(old)}])};return{undo:paged.undo}},
    'journal.find'(m){const plain=s=>s.normalize('NFD').replace(/\p{M}/gu,'').toLowerCase();if(typeof m.text!=='string'||!m.text.trim()||m.text.length>80)bad();const want=plain(m.text.trim());return{days:[...new Set([...Object.keys(M.pages),...Object.keys(M.log)])].sort().reverse().filter(iso=>plain(M.pages[iso]||'').includes(want)||plain(M.log[iso]?.line||'').includes(want)).slice(0,200)}},
    'journal.read':m=>journal(onDay(m,false)),
    'week.read'(m){if(!isDate(m.from)||Math.abs(gap(today(),m.from))>370)bad();return week(m.from)},
    'week.move'(m){const r=env.find(m.id);ahead(m);if(r.repeat)bad('That one repeats, so its days stay.');if(r.done)bad('That one is done.');const undo=keep([r.id]);return{...carry(r,m.date,m.at),undo}},
  };
  return{DO,list,held,find,doneOn,write,added,setting,
    /** A number of one day, more or less by so much, never below nothing. Gives how much it really was. */
    shift(id,iso,by){const t=find(id),old=held(t,iso)||0,v=Math.min(Math.max(0,even(old+by)),t.kind==='amount'?1e9:1e5);store(t,iso,v||null);return even(v-old)},
    /** What the lines of the evening say about the habits that are left: at most one, and only when it is a hand away. */
    evening(){const left=life().habits.filter(a=>a.due&&!a.done);return minute()>=1080&&(left.length===1||left.length===2)?{kind:'track',title:left[0].text,sub:left.length<2?'The last kite on the ground':'Two kites are still on the ground',do:{label:'Done',act:'task.tick',id:left[0].id},id:left[0].id}:null},
    topics:()=>({life:life(),week:week(),goals:goals(),journal:{...journal(today()),days:Array.from({length:371},(_,n)=>plus(today(),-n)).filter(a=>M.pages[a]||M.log[a]?.line).slice(0,60)}}),
    /** A task was ticked, or not any more: its kite, and the step it was made for. */
    ticked(r,on){const did=(M.did[r.id]||[]).filter(a=>a!==today()),early=(M.early[r.id]||[]).filter(a=>a!==today());M.did[r.id]=on?[...did,today()]:did;M.early[r.id]=on&&minute()<300?[...early,today()]:early;for(const g of M.goals)for(const s of g.steps)if(s.task===r.id&&!!s.done!==on)s.done=on?seconds():0},
    midnight(){(M.log[today()]??={done:0,focus:0,rest:0,line:''}).water=M.water.now}};
}
