// The part of the stand-in that keeps the household: home, money, books, dinners, and the plus that understands plain words. Used by fake.js.
// The same rules as in app/home.py. build/planner_same_test.py asks both sides the same things and compares every word. Sentences state the fact, then the time.
import {DAYS,MONTHS,cap,dateOf,even,gap,int,isDate,line,low,money,num,pad,plus,things,wday} from './fakelife.js';
export const KINDS=['bill','plant','person','chore','own','birthday','trip'],SPENDS=[['food','Food'],['home','Home'],['travel','Travel'],['fun','Fun'],['health','Health'],['shopping','Shopping'],['bills','Bills'],['other','Other']];
const SOON={bill:5,birthday:14,trip:14},DID={plant:'watered',person:'called',bill:'paid',chore:'done',own:'done'},OFF='Money is switched off.';
const nth=n=>n+(n%100>10&&n%100<20?'th':['th','st','nd','rd'][n%10]||'th'),of=s=>/s$/i.test(s)?s+"'":s+"'s",soft=s=>/^.[A-Z0-9]/.test(s)?s:low(s),the=s=>/^(the|my|our|an?)\s/i.test(s)?low(s):s;
// ---- dates and rhythms
const ymd=iso=>iso.split('-').map(Number),on=(y,m,d)=>{y+=Math.floor((m-1)/12);m=((m-1)%12+12)%12+1;return`${y}-${pad(m)}-${pad(Math.min(d,new Date(y,m,0).getDate()))}`},add=(iso,n,unit)=>{const [y,m,d]=ymd(iso);return unit==='months'?on(y,m+n,d):plus(iso,n*(unit==='weeks'?7:1))};
/** The first day from this one on that something of every month or every year falls on, and the last one up to it. */
const comes=(r,iso)=>{const [y,m]=ymd(iso),a=r.type==='year'?on(y,r.month,r.day):on(y,m,r.day);return a>=iso?a:r.type==='year'?on(y+1,r.month,r.day):on(y,m+1,r.day)},went=(r,iso)=>{const [y,m]=ymd(iso),a=r.type==='year'?on(y,r.month,r.day):on(y,m,r.day);return a<=iso?a:r.type==='year'?on(y-1,r.month,r.day):on(y,m-1,r.day)};
const every=r=>({every:()=>`every ${r.n>1?`${r.n} ${r.unit}`:r.unit.slice(0,-1)}`,month:()=>`on the ${nth(r.day)} of every month`,year:()=>`every year on ${r.day} ${MONTHS[r.month-1]}`,once:()=>''})[r.type]();
/** What money was spent on, from the word somebody wrote. In doubt: other. */
const WORDS=[['bills',/\b(rent|electricity|broadband|internet|phone bill|recharge|insurance|school fees|bill)\b/],['health',/\b(medicines?|doctor|dentist|pharmacy|clinic|gym|chemist)\b/],['travel',/\b(taxi|cab|auto|bus|train|metro|petrol|diesel|fuel|flight|parking|toll|tickets? to)\b/],['fun',/\b(film|movie|cinema|concert|game|play|museum|match)\b/],['food',/\b(lunch|dinner|breakfast|snacks?|coffee|tea|chai|groceries|vegetables|fruit|milk|bread|rice|sweets|cake|food|pizza)\b/],['home',/\b(plumber|electrician|repairs?|furniture|soap|bulbs?|paint|curtains?|cleaning)\b/],['shopping',/\b(shoes|shirt|saree|dress|clothes|jacket|bag|gifts?|presents?|books?|toys?)\b/]];
export const spentOn=text=>WORDS.find(([,re])=>re.test(text.toLowerCase()))?.[0]||'other';
/** One of twelve colours for a book, always the same for the same title. */
export const hueOf=title=>[...title.toLowerCase()].reduce((n,c)=>(n*31+c.codePointAt(0))%9973,7)%12;

/** M: the model of fake.js. env: what this part needs from there. */
export function createHome(M,env){
  const {today,undo,refuse,life,said,write}=env;M.home??={items:[],lists:[]};M.money??={on:false,hide:false,budgets:{},spends:[],jars:[]};M.books??={list:[],goal:0};M.meals??={};let made=0;
  // An example only says when a thing comes next. From here on it counts from the day up to which it is settled, as in Drift.
  for(const a of M.home.items)if(a.upto===undefined){const {next,rhythm:r}=a;a.upto=!next||r.type==='once'?'':r.type!=='every'?went(r,plus(next,-1)):add(a.last||a.made,r.n,r.unit)===next?'':add(next,-r.n,r.unit);a.wrote??='';a.was??=null;delete a.next}
  const bad=(say='')=>refuse('bad',say),gone=()=>refuse('gone','That one is no longer there.'),newId=c=>c+(Date.now()*16+ ++made).toString(16).slice(-7).padStart(7,'0'),items=()=>M.home.items,lists=()=>M.home.lists,spends=()=>M.money.spends,jars=()=>M.money.jars,books=()=>M.books.list,one=(l,id)=>l.find(a=>a.id===id)||gone(),same=(a,b)=>JSON.stringify(a)===JSON.stringify(b);
  const date=iso=>{const [y,m,d]=ymd(iso);return`${d} ${MONTHS[m-1]}`+(Math.abs(gap(today(),iso))>300?` ${y}`:'')},when=(iso,word='on ')=>{const n=gap(today(),iso);return({0:'today',1:'tomorrow','-1':'yesterday'})[n]||word+(Math.abs(n)<7?DAYS[wday(iso)]:date(iso))};
  // ---- the way back: every step knows whether somebody changed the same thing since, and gives back only what it took
  const part=(get,set,fn)=>{const old=structuredClone(get());fn();return{text:()=>JSON.stringify(get()),back:()=>set(old)}};
  const step=(list,id,fn)=>{const at=()=>list().findIndex(a=>a.id===id),n=at();return part(()=>list()[at()],old=>{const k=at();if(k>=0)list().splice(k,1);if(old)list().splice(Math.min(k<0?n:k,list().length),0,old)},fn)};
  /** The order of a list. What came or went since then stays where it is. */
  const order=(list,fn)=>{const old=list().map(a=>a.id);fn();return{back(){const l=list(),here=l.map((a,n)=>old.includes(a.id)?n:-1).filter(n=>n>=0),sorted=here.map(n=>l[n]).sort((a,b)=>old.indexOf(a.id)-old.indexOf(b.id));here.forEach((n,j)=>{l[n]=sorted[j]})}}};
  /** The number of a tracker: more or less of it on one day. */
  const moved=(id,iso,by)=>{const n=life.shift(id,iso,by);return{back:()=>life.shift(id,iso,-n)}};
  // ---- what a command may say
  const sum=(v,least=0)=>typeof v==='number'&&v>=least&&v<=1e9?even(v):bad(),isDay=v=>isDate(v)&&v>='2000'&&v<'2200',day=v=>v===''||isDay(v)?v:bad(),past=v=>isDate(v)&&v<=today()&&gap(v,today())<=370?v:bad(),named=(v,most=60)=>line(v,most)||bad('Write a name first.'),words=(v,most=200)=>typeof v==='string'?line(v,most):bad();
  const pick=(m,ok)=>{const {t,n,do:_,id,...rest}=m,out={};for(const k in rest)out[k]=Object.hasOwn(ok,k)?ok[k](rest[k]):bad();return out};

  // ---- home
  const rhythm=r=>({every:()=>int(r.n,1,366)&&['days','weeks','months'].includes(r.unit)&&{type:'every',n:r.n,unit:r.unit},month:()=>int(r.day,1,31)&&{type:'month',day:r.day},year:()=>int(r.month,1,12)&&int(r.day,1,new Date(2028,r.month,0).getDate())&&{type:'year',month:r.month,day:r.day},once:()=>isDay(r.date)&&{type:'once',date:r.date}})[typeof r?.type==='string'?r.type:'']?.()||bad('How often, or on which day?');
  const FIELDS={kind:v=>KINDS.includes(v)?v:bad(),name:v=>named(v),rhythm,note:v=>words(v),amount:v=>sum(v),who:v=>Array.isArray(v)&&v.length<=8&&v.every(a=>typeof a==='string')?[...new Set(v.map(a=>line(a,24)).filter(Boolean))]:bad(),at:v=>v===null||int(v,0,1439)?v:bad(),remind:v=>typeof v==='boolean'?v:bad(),last:v=>day(v)<=today()?v:bad()};
  const fits=a=>{if(a.kind==='trip'&&a.rhythm.type!=='once')bad('A trip needs its day.');if(a.kind==='birthday'&&a.rhythm.type!=='year')bad('A birthday needs its day.')};
  /** When it comes next, nothing when it is over. What nobody did does not pile up: of the days that have gone by, the latest counts. */
  function due(a){
    const T=today(),r=a.rhythm;if(r.type==='once')return a.upto||a.kind==='trip'&&r.date<T?null:r.date;const late=plus(T,2),wild=[a.wrote,a.last,a.made].some(v=>v>late);   // The clock was far ahead when this was written.
    if(r.type==='every'){const s=[a.last||a.made,a.upto].sort()[1];return wild||!s?T:add(s,r.n,r.unit)}const d=comes(r,wild||!(a.upto||a.made)?T:a.upto?plus(a.upto,1):a.made);return d<=T?went(r,T):d;
  }
  /** From which day on it counts. Something that goes by the days counts from the last time by itself. */
  const settled=(a,upto)=>({...a,turn:a.who.includes(a.turn)?a.turn:a.who[0]||'',upto:['month','year'].includes(a.rhythm.type)?upto:''}),fresh=f=>{const a={note:'',amount:0,who:[],at:null,remind:false,last:'',made:today(),upto:'',wrote:today(),was:null,...f};return settled(a,a.last)};
  const packed=id=>{const l=lists().find(a=>a.id===id)?.items||[];return l.length?`${l.filter(a=>a.done).length} of ${l.length} packed`:''};
  function sayOf(a,n,next){
    const due=n<0?`Due since ${when(next,'')}`:`Due ${when(next)}`,far=word=>n===1?`${word} tomorrow`:n>0?`${word} in ${n} days`:`${word} today`;
    if(a.kind==='plant')return n<0?`Dry since ${when(next,'')}`:far('Water');if(a.kind==='birthday')return`Birthday ${when(next)}`;if(a.kind==='trip')return[n===1?'Tomorrow':n?`In ${n} days`:'Today',packed(a.id)].filter(Boolean).join(', ');
    if(a.kind==='person'){const d=n<0&&a.last?gap(a.last,today()):0;return d>13?`${cap(num(Math.floor(d/7)))} weeks since the last call`:d?`${d} days since the last call`:far('Call')}
    return a.kind==='chore'&&n>0&&a.who.length>1?`Turns over ${when(next)}`:due;
  }
  function shown(a){
    const r=a.rhythm,T=today(),next=a.next||due(a),over=next===null,n=over?null:gap(T,next),own=a.own!==false,last=a.last>plus(T,2)?'':a.last,did=DID[a.kind],sum=a.kind==='bill'&&a.amount?cash(a.amount)+' ':'';let dry=over?0:1;
    if(!over&&n>0){const from=r.type==='month'||r.type==='year'?went(r,plus(next,-1)):last&&r.type==='every'?last:a.made||T,d=gap(from,T)/(gap(from,next)||1);dry=d>=.995?1:d>=.005?Math.floor(d*100+.5)/100:0}
    const say=!over?sayOf({...a,last},n,next):a.kind==='trip'&&r.date<T?`It was ${when(r.date)}`:`${cap(did||'done')} ${when(last||T)}`,often=r.type==='once'?`on ${date(r.date)}`:every(r),tip=[a.name,sum?sum+often:cap(often),last&&did?`Last ${did} ${when(last)}`:'',a.turn&&!over?`It is ${of(a.turn)} turn`:'',own?'':a.from].filter(Boolean).join('. ')+'.';
    return{id:a.id,kind:a.kind,name:a.name,note:a.note||'',rhythm:r,last,next:over?'':next,in:n,state:over?'done':n<=0?'now':n<=(SOON[a.kind]||3)?'soon':'fine',dry,amount:a.amount||0,who:a.who||[],turn:a.turn||'',remind:!!a.remind,at:a.at??null,own,say,tip};
  }
  /** Birthdays that live in the calendar or in a yearly task. They stay there, so there is no second one. */
  const calendar=()=>env.births().map(({date,name,row:r})=>{const T=today(),rhythm={type:'year',month:r?r.month:+date.slice(5,7),day:r?r.day:+date.slice(8)};let next=comes(rhythm,T);if(r&&next===T&&r.due*1000>=dateOf(plus(T,1)).getTime())next=comes(rhythm,plus(T,1));   // Ticked already.
    name=line(name,60);return{id:r?'task-'+r.id:`day-${date.slice(5)}-${name.toLowerCase().replace(/\W+/g,'-')}`,kind:'birthday',name,rhythm,next,own:false,who:[],last:'',remind:!!r,at:r?r.at??540:null,from:r?'From your tasks':'From your calendar'}}).filter(a=>a.name);
  const all=()=>[...items(),...calendar()].map(shown).sort((a,b)=>(a.state==='done')-(b.state==='done')||(a.in||0)-(b.in||0)||KINDS.indexOf(a.kind)-KINDS.indexOf(b.kind)||(a.name<b.name?-1:a.name>b.name?1:a.id<b.id?-1:1)),mine=id=>items().find(a=>a.id===id)||(typeof id==='string'&&calendar().some(a=>a.id===id)?bad('That birthday is kept in your calendar or your tasks. Change it there.'):gone());
  const COMMON=/^(rent|electricity|water|gas|cooking gas|internet|broadband|phone|insurance|maintenance|milk|newspaper|school fees|tuition)\b/i,todo=a=>({plant:()=>`water ${the(a.name)}`,person:()=>`call ${the(a.name)}`,bill:()=>`pay ${COMMON.test(a.name)?low(a.name):the(a.name)}`,birthday:()=>`${of(a.name)} birthday`,trip:()=>`leave for ${the(a.name)}`})[a.kind]?.()||soft(a.name);
  function home(){
    const list=all(),due=list.filter(a=>a.state==='now'),n=due.length,say=n?`${cap(things(n))} today: ${due.slice(0,3).map(todo).join(', ')}${n>3?` and ${num(n-3)} more`:''}.`:'Nothing at home today.';
    return{date:today(),items:list,lists:lists().map(l=>{const n=l.items.length,k=l.items.filter(a=>!a.done).length,trip=items().find(a=>a.id===l.id&&a.kind==='trip');return{id:l.id,name:trip?.name||l.name,items:l.items.map(a=>({...a})),say:trip?!n?'Nothing to pack yet':k?packed(l.id):'Everything is packed':!n?'Nothing on it yet':k?`${cap(num(k))} left`:'Everything is done'}}),count:n,say};
  }
  /** What will be kept, before it is kept. The plus says the same. */
  function plan(a){
    const w=a.who?.length>1?`, ${a.who.slice(0,-1).join(', ')} and ${a.who.at(-1)} in turns`:'',r=a.rhythm,next=a.kind==='birthday'?'':`, next ${when(due(a)||today())}`;
    if(a.kind==='trip')return`${a.name} ${when(r.date)}${gap(today(),r.date)>1?`, in ${gap(today(),r.date)} days`:''}, with a packing list`;if(a.kind==='birthday')return`${of(a.name)} birthday, ${every(r)}`;if(a.kind==='bill')return[a.name,a.amount?`${cash(a.amount)} ${every(r)}`.trim():every(r)].filter(Boolean).join(', ')+next;
    return cap(todo(a))+(r.type==='once'?` ${when(r.date)}`:`, ${every(r)}`)+w+(r.type==='once'?'':next);
  }
  const within=id=>()=>one(lists(),id).items;
  const HOME={
    'home.new'({pack=[],...m}){
      if(!Array.isArray(pack)||pack.length>100||pack.length&&m.kind!=='trip')bad();const f=pick(m,FIELDS);if(!f.kind)bad();if(!f.name)bad('Write a name first.');if(!f.rhythm)bad(f.kind==='trip'?'A trip needs its day.':'How often, or on which day?');fits(f);if(f.rhythm.type==='once'&&f.rhythm.date<today())bad('That day has gone by.');
      if(f.kind==='birthday'){const [id,s]=env.task({text:of(f.name)+' birthday',repeat:'yearly',day:f.rhythm.day,month:f.rhythm.month,at:f.at,nag:false});return{id:'task-'+id,undo:undo([s]),say:plan({...f,who:[]})}}   // It becomes a task of every year, where the calendar and the year look for it.
      if(items().length>=200)refuse('full','200 things are already here.');const on=pack.map(a=>({id:newId('i'),text:line(a,120)||bad('Write a few words first.'),done:false})),a={id:newId('h'),...fresh(f)},steps=[step(items,a.id,()=>items().push(a))];if(a.kind==='trip')steps.push(step(lists,a.id,()=>lists().push({id:a.id,name:a.name,items:on})));return{id:a.id,undo:undo(steps),say:plan(a)}},   // A trip and what to pack for it are one thing to take back.
    'home.change'(m){
      const a=mine(m.id),f=pick(m,FIELDS);if(!Object.keys(f).length)bad();if(f.kind==='birthday')bad('Write a birthday down as a new one.');let b={...a,...f};fits(b);const other=!same(b.rhythm,a.rhythm),last=b.last!==a.last;if(other&&b.rhythm.type==='once'&&b.rhythm.date<today())bad('That day has gone by.');
      if(other||last)b=settled({...b,was:null,wrote:today()},last?b.last:plus(today(),-1));else b={...settled(b,b.upto),upto:a.upto};const steps=[step(items,a.id,()=>Object.assign(a,b))];if(b.kind==='trip'&&!lists().some(l=>l.id===a.id))steps.push(step(lists,a.id,()=>lists().push({id:a.id,name:a.name,items:[]})));return{undo:undo(steps),say:plan(a)}},
    'home.done'(m){
      const a=mine(m.id),T=today(),iso='date' in m?past(m.date):T;if('off' in m&&typeof m.off!=='boolean')bad();
      if(m.off){if(a.was?.on!==T)bad('That was not done today.');const {on:_,spend,...old}=a.was,steps=[step(items,a.id,()=>Object.assign(a,old,{was:null}))],s=lineOf(spend);if(s)steps.push(...unspend(s));return{undo:undo(steps),say:shown(a).say}}
      const d=due(a);if(d===null||d>T&&a.last&&iso<=a.last&&a.last<=T)return{undo:undo([]),say:shown(a).say};   // The same press twice does no harm.
      const steps=[],was={last:a.last,upto:a.upto,turn:a.turn,wrote:a.wrote,on:T,spend:''},every_=a.rhythm.type==='every';if(a.kind==='bill'&&M.money.on&&a.amount){const [s,more]=spend({date:iso,amount:a.amount,kind:'bills',text:a.name});was.spend=s.id;steps.push(...more)}
      steps.push(step(items,a.id,()=>Object.assign(a,{was,made:a.made<T?a.made:T,last:a.last>T||iso>a.last?iso:a.last,upto:every_?'':a.rhythm.type==='once'?iso:d,wrote:T,turn:a.who.length?a.who[(a.who.indexOf(a.turn)+1)%a.who.length]:''})));return{undo:undo(steps),say:shown(a).say}},
    'home.skip'(m){const a=mine(m.id),T=today();if(a.rhythm.type==='once')bad('That one comes only once.');const d=due(a),s=step(items,a.id,()=>Object.assign(a,{upto:a.rhythm.type==='every'&&d<T?T:d,wrote:T,made:a.made<T?a.made:T,last:a.last<=T?a.last:'',was:null}));return{undo:undo([s]),say:shown(a).say}},
    'home.remove'(m){const a=mine(m.id),steps=[step(items,a.id,()=>{M.home.items=items().filter(b=>b!==a)})];if(a.kind==='trip'&&lists().some(l=>l.id===a.id))steps.push(step(lists,a.id,()=>{M.home.lists=lists().filter(l=>l.id!==a.id)}));return{undo:undo(steps)}},
    'list.new'(m){const name=named(m.name);if(lists().length>=24+items().filter(a=>a.kind==='trip').length)refuse('full','24 lists are already here.');const id=newId('l');return{id,undo:undo([step(lists,id,()=>lists().push({id,name,items:[]}))])}},
    'list.add'(m){const l=one(lists(),m.id),on_=within(l.id),text=line(m.text,120)||bad('Write a few words first.');if(l.items.length>=200)refuse('full','200 things are already on it.');const item=newId('i');return{item,undo:undo([step(on_,item,()=>l.items.push({id:item,text,done:false}))])}},
    'list.tick'(m){const l=one(lists(),m.id),a=one(l.items,m.item);if(typeof m.done!=='boolean')bad();return{undo:undo([step(within(l.id),a.id,()=>{a.done=m.done})])}},
    'list.drop'(m){const l=one(lists(),m.id),a=one(l.items,m.item);return{undo:undo([step(within(l.id),a.id,()=>l.items.splice(l.items.indexOf(a),1))])}},
    'list.clear'(m){const l=one(lists(),m.id),old=l.items.filter(a=>a.done).map(a=>a.id);return{undo:undo(old.map(id=>step(within(l.id),id,()=>l.items.splice(l.items.findIndex(a=>a.id===id),1)))),count:old.length}},
    'list.remove'(m){const l=one(lists(),m.id);if(items().some(a=>a.id===l.id&&a.kind==='trip'))bad('That list belongs to the trip.');return{undo:undo([step(lists,l.id,()=>{M.home.lists=lists().filter(a=>a!==l)})])}},
  };

  // ---- money
  const purse=()=>M.trackers.find(t=>t.id==='money'),unit=()=>purse().unit||'\u20b9',cash=v=>money(v,unit()),monthOf=iso=>iso.slice(0,7),month=()=>monthOf(today()),spentOn_=iso=>M.track[iso]?.money||0,spentIn=m=>even(Object.keys(M.track).filter(a=>monthOf(a)===m&&a<=today()).reduce((n,a)=>n+spentOn_(a),0)),budgetOf=(m,now=false)=>{const b=M.money.budgets,k=Object.keys(b).sort();return b[k.filter(a=>a<=m).at(-1)??(now?k[0]:'')]||0};
  /** What was spent on a day, line by line. It always makes the number of the tracker: what nobody gave a word is a line of its own, and when the number is less, the newest are. */
  function linesOf(iso,loose=true,left=spentOn_(iso)){const out=[];for(const s of spends())if(s.date===iso&&s.amount>0){const n=Math.min(even(s.amount),left);if(n<=0)break;out.push(n===s.amount?{...s}:{...s,amount:n});left=even(left-n)}if(left>0&&loose)out.push({id:'m'+iso.replace(/-/g,''),date:iso,amount:left,kind:'other',text:''});return out}
  const isLoose=id=>/^m\d{8}$/.test(id),lineOf=id=>{if(typeof id!=='string')return null;const iso=isLoose(id)?`${id.slice(1,5)}-${id.slice(5,7)}-${id.slice(7)}`:spends().find(s=>s.id===id)?.date;return iso&&linesOf(iso).find(s=>s.id===id)||null},rewrite=(iso,rows)=>{M.money.spends=[...spends().filter(s=>s.date!==iso),...rows]};
  /** One spending, written into the tracker of its day too: the tracker is the number, this is what it was for. */
  const spend=a=>{const s={id:newId('x'),...a},have=linesOf(s.date,false);if(!same(have,spends().filter(b=>b.date===s.date)))rewrite(s.date,have);return[s,[step(spends,s.id,()=>spends().push(s)),moved('money',s.date,s.amount)]]},unspend=s=>[...(isLoose(s.id)?[]:[step(spends,s.id,()=>spends().splice(spends().findIndex(a=>a.id===s.id),1))]),moved('money',s.date,-s.amount)];
  /** Somebody wrote another number into the tracker itself: the words of the day keep to it, and pages of today move the ribbon of the open book. Gives the steps back. */
  function follow(id,iso,old,v){
    old||=0;v||=0;if(id==='money'){const rows=spends().filter(s=>s.date===iso),sum_=even(rows.reduce((n,s)=>n+s.amount,0));if(!rows.length)return[];if(v>old&&old<sum_&&v!==sum_)rewrite(iso,linesOf(iso,false,old));return[{back:()=>rewrite(iso,rows)}]}
    const b=id==='reading'&&iso===today()&&v!==old&&books().find(b=>b.state==='now');if(!b)return[];const at=Math.max(0,Math.min(b.pages||20000,b.at+v-old));return at===b.at?[]:[step(books,b.id,()=>{b.at=at})];
  }
  const bill=s=>{const paid=!!s.last&&monthOf(s.last)===month()&&(!s.next||monthOf(s.next)>month());return{id:s.id,name:s.name,amount:s.amount,next:s.next,in:s.in,paid,say:paid?`Paid ${when(s.last)}`:s.say}};
  /** What a bill still takes this month. One that comes every few days may come more than once. */
  function toCome(b,end){if(b.paid||!b.next||b.next>end)return 0;const r=items().find(a=>a.id===b.id).rhythm;let n=1;if(r.type==='every')for(let d=add(b.next<today()?today():b.next,r.n,r.unit);d<=end;d=add(d,r.n,r.unit))n++;return n*b.amount}
  const jar=j=>{const left=Math.max(0,even(j.goal-j.have)),n=j.by?Math.max(1,Math.floor(gap(today(),j.by)/30.44+.5)):0;return{id:j.id,name:j.name,have:j.have,goal:j.goal,by:j.by,monthly:n&&left?Math.ceil(left/n):0,say:`${cash(j.have)} of ${cash(j.goal)}`+(left?'':', it is full')}};
  function purseful(){
    if(!M.money.on)return{on:false,hide:false,unit:unit()};const T=today(),m=month(),spent=spentIn(m),now=spentOn_(T),budget=budgetOf(m,true),bills=all().filter(a=>a.kind==='bill').map(bill).sort((a,b)=>a.paid-b.paid||((a.next||'9')<(b.next||'9')?-1:+((a.next||'9')>(b.next||'9')))),[y,mo,d]=ymd(T),end=on(y,mo,31),still=bills.reduce((n,b)=>n+toCome(b,end),0),keys=items().filter(a=>a.kind==='bill'&&a.was?.on===T).map(a=>a.was.spend),paid=even(linesOf(T).filter(s=>keys.includes(s.id)).reduce((n,s)=>n+s.amount,0)),each=(budget-(spent-now)-still-paid)/(ymd(end)[2]-d+1),left=budget?Math.floor(each-(now-paid)+1e-9):null;   // A bill paid today was set aside before.
    const here=Array.from({length:d},(_,n)=>linesOf(`${m}-${pad(d-n)}`).reverse()).flat(),kinds=SPENDS.map(([id,name])=>({id,name,sum:even(here.filter(s=>s.kind===id).reduce((n,s)=>n+s.amount,0))}));
    return{on:true,hide:!!M.money.hide,unit:unit(),month:m,budget,spent,left:budget?even(budget-spent):null,today:{left,spent:now,say:left===null?now?`${cash(now)} spent today.`:'Nothing spent today.':left<0?`${cash(-left)} more than planned for today.`:`${cash(left)} left for today.`},kinds,spends:here.slice(0,80),bills,jars:jars().map(jar),months:Array.from({length:6},(_,n)=>monthOf(on(y,mo-5+n,1))).map(a=>({month:a,spent:spentIn(a),budget:budgetOf(a,a===m)})),say:spent?`${cash(spent)}${budget?` of ${cash(budget)}`:''} spent in ${MONTHS[mo-1]}.`:`Nothing spent in ${MONTHS[mo-1]} yet.`};
  }
  const SPEND={amount:v=>sum(v,.01),kind:v=>SPENDS.some(([id])=>id===v)?v:bad(),text:v=>words(v,80),date:past},JAR={name:v=>named(v,40),goal:v=>sum(v,1),by:v=>day(v)&&v<=today()?bad('That day has gone by.'):v},active=()=>{if(!M.money.on)bad(OFF)};
  const MONEY={
    'money.set'(m){const f=pick(m,{on:v=>typeof v==='boolean'?v:bad(),hide:v=>typeof v==='boolean'?v:bad(),budget:v=>sum(v),unit:v=>typeof v==='string'&&v.trim().length<=8?line(v,8):bad()});if(!Object.keys(f).length)bad();const s=part(()=>[M.money.on,M.money.hide,M.money.budgets,purse().unit],([a,b,c,d])=>{Object.assign(M.money,{on:a,hide:b,budgets:c});purse().unit=d},()=>{for(const k of ['on','hide'])if(k in f)M.money[k]=f[k];if('budget' in f)M.money.budgets={...M.money.budgets,[month()]:f.budget};if('unit' in f)purse().unit=f.unit||'\u20b9'});return{undo:undo([s])}},
    'spend.add'(m){active();const f=pick(m,SPEND);if(!f.amount)bad('How much was it?');const [s,steps]=spend({date:today(),kind:f.kind||spentOn(f.text||''),text:'',...f});return{id:s.id,undo:undo(steps),say:paidFor(s)}},
    'spend.change'(m){active();const a=lineOf(m.id)||gone(),f=pick(m,SPEND);if(!Object.keys(f).length)bad();const b={...a,...f};if(isLoose(a.id)||b.date!==a.date){const {id,...rest}=b,back=unspend(a),[s,steps]=spend(rest);return{id:s.id,undo:undo([...back,...steps]),say:paidFor(b)}}return{id:a.id,undo:undo([step(spends,a.id,()=>Object.assign(spends().find(s=>s.id===a.id),b)),moved('money',a.date,even(b.amount-a.amount))]),say:paidFor(b)}},
    'spend.remove'(m){active();return{undo:undo(unspend(lineOf(m.id)||gone()))}},
    'jar.new'(m){active();const f=pick(m,JAR);if(!f.name)bad('Write a name first.');if(!f.goal)bad('How much should be in it?');if(jars().length>=24)refuse('full','24 jars are already here.');const j={id:newId('j'),by:'',...f,have:0};return{id:j.id,undo:undo([step(jars,j.id,()=>jars().push(j))]),say:planJar(j)}},
    'jar.change'(m){active();const j=one(jars(),m.id),f=pick(m,JAR);if(!Object.keys(f).length)bad();return{undo:undo([step(jars,j.id,()=>Object.assign(j,f))]),say:planJar(j)}},
    'jar.put'(m){active();const j=one(jars(),m.id),v=typeof m.amount==='number'&&Math.abs(m.amount)>=.01&&Math.abs(m.amount)<=1e9?m.amount:bad('How much?'),have=even(j.have+v);if(have<0)bad(`There is ${cash(j.have)} in it.`);if(have>1e9)bad();return{undo:undo([step(jars,j.id,()=>{j.have=have})]),say:jar(j).say}},
    'jar.remove'(m){active();const j=one(jars(),m.id);return{undo:undo([step(jars,j.id,()=>{M.money.jars=jars().filter(a=>a!==j)})])}},
  };
  const paidFor=s=>`${cash(s.amount)}${s.text?` for ${soft(s.text)}`:''}, under ${SPENDS.find(([id])=>id===s.kind)[1].toLowerCase()}, ${when(s.date)}`,byDay=iso=>{const [y,m,d]=ymd(iso);return d===new Date(y,m,0).getDate()?MONTHS[m-1]+(gap(today(),iso)>300?` ${y}`:''):date(iso)},planJar=j=>`${j.name}: ${cash(j.goal)}${j.by?` by ${byDay(j.by)}, ${cash(jar(j).monthly)} a month`:''}`;

  // ---- books
  const pagesOn=iso=>M.track[iso]?.reading||0,pace=()=>{const l=Object.keys(M.track).filter(a=>a<today()&&pagesOn(a)).sort().slice(-14).map(pagesOn),a=l.length?l:pagesOn(today())?[pagesOn(today())]:[];return a.length?Math.max(1,Math.round(a.reduce((x,y)=>x+y,0)/a.length)):0},sorted=()=>[...books().filter(b=>b.state==='now'),...books().filter(b=>b.state==='next'),...books().filter(b=>b.state==='done').sort((a,b)=>a.ended<b.ended?1:-(a.ended>b.ended))];
  function book(b){
    const p=pace(),left=b.pages-b.at,at=b.pages?`Page ${b.at} of ${b.pages}.`:`Page ${b.at}.`;let say;
    if(b.state==='done')say=b.ended?`Done ${when(b.ended)}`:'Done';else if(b.state==='next')say=b.at?`Stopped at page ${b.at}${b.pages?` of ${b.pages}`:''}`:b.pages?`${b.pages} pages${p?`, about ${Math.ceil(b.pages/p)} ${b.pages>p?'days':'day'}`:''}`:'On the pile';
    else say=!b.pages?b.at?at:'Not begun yet.':left<=0?`${at} Every page is read.`:p?`${at} Done ${when(plus(today(),Math.ceil(left/p)))} at ${p} ${p===1?'page':'pages'} a day.`:at;
    return{id:b.id,title:b.title,by:b.by||'',pages:b.pages||0,at:b.at||0,state:b.state,began:b.began||'',ended:b.ended||'',hue:hueOf(b.title),say};
  }
  function shelf(){
    const n=books().filter(b=>b.state==='done'&&b.ended.slice(0,4)===today().slice(0,4)).length,goal=M.books.goal||0,open=books().find(b=>b.state==='now'),k=books().filter(b=>b.state==='next').length,pile=k?`${cap(num(k))} ${open?'more ':''}${k===1?'is':'are'} on the pile.`:'';
    return{list:sorted().map(book),pace:pace(),today:pagesOn(today()),year:{read:n,goal,say:goal?`${n} of ${goal} ${goal===1?'book':'books'} this year.`:n?`${cap(num(n))} ${n===1?'book':'books'} this year.`:'No book is finished yet this year.'},say:[open?`You are reading ${open.title}.`:'',pile].filter(Boolean).join(' ')||'No book is open.'};
  }
  const STATES=['now','next','done'],BOOK={title:v=>line(v,120)||bad('What is the book called?'),by:v=>words(v,80),pages:v=>int(v,0,20000)?v:bad(),state:v=>STATES.includes(v)?v:bad()},front=b=>{books().splice(books().indexOf(b),1);books().unshift(b)};
  /** Puts a book in another state. There is one book of now: the one before goes on top of the pile and keeps its page. */
  function put(b,state){
    const old=state==='now'?books().filter(a=>a!==b&&a.state==='now'):[],steps=[order(books,()=>{for(const a of state==='now'?old:[b])front(a)}),...old.map(a=>step(books,a.id,()=>{a.state='next'})),step(books,b.id,()=>{if(state==='now'){if(b.state==='done')b.at=0;if(b.state==='done'||!b.began)b.began=today();b.ended=''}else if(state==='done'){if(b.state!=='done')b.ended=today();b.began||=today();if(b.pages)b.at=b.pages}else b.ended='';b.state=state})];return steps;
  }
  const planBook=b=>[b.title,b.by?`by ${b.by}`:'',b.pages?`${b.pages} pages`:'',{now:'open from today',next:'on the pile',done:'done'}[b.state]].filter(Boolean).join(', '),where=()=>books().some(b=>b.state==='now')?'next':'now';
  const BOOKS={
    'book.new'(m){const f=pick(m,BOOK);if(!f.title)bad('What is the book called?');if(books().length>=1000)refuse('full','1000 books are already here.');const b={id:newId('b'),by:'',pages:0,at:0,began:'',ended:'',...f,state:'next'},steps=[step(books,b.id,()=>books().push(b))],state=f.state||where();if(state!=='next')steps.push(...put(b,state));return{id:b.id,undo:undo(steps),say:planBook(b)}},
    'book.change'(m){const b=one(books(),m.id),{state,...f}=pick(m,BOOK),steps=[];if(!state&&!Object.keys(f).length)bad();if(f.pages&&f.pages<b.at&&b.state!=='done')bad(`You are on page ${b.at} already.`);if(Object.keys(f).length)steps.push(step(books,b.id,()=>{Object.assign(b,f);if(b.state==='done'&&b.pages)b.at=b.pages}));if(state&&state!==b.state)steps.push(...put(b,state));return{undo:undo(steps),say:book(b).say}},
    'book.page'(m){const b=one(books(),m.id);if(b.state==='done')bad('That book is done.');if(!int(m.at,0,b.pages||20000))bad(b.pages?`It has ${b.pages} pages.`:'');const by=m.at-b.at,steps=b.state==='now'?[]:put(b,'now');steps.push(step(books,b.id,()=>{b.at=m.at}));if(by)steps.push(moved('reading',today(),by));return{at:b.at,today:pagesOn(today()),undo:undo(steps),say:book(b).say}},
    'book.begin'(m){const b=one(books(),m.id);return{undo:undo(b.state==='now'?[]:put(b,'now')),say:book(b).say}},
    'book.end'(m){const b=one(books(),m.id);return{undo:undo(b.state==='done'?[]:put(b,'done')),say:book(b).say}},
    'book.move'(m){const b=one(books(),m.id);if(b.state!=='next'||!int(m.to,0,999))bad();const s=order(books,()=>{const l=books(),at=l.map((a,n)=>a.state==='next'?n:-1).filter(n=>n>=0),pile=at.map(n=>l[n]).filter(a=>a!==b);pile.splice(m.to,0,b);at.forEach((n,j)=>{l[n]=pile[j]})});return{undo:undo([s])}},
    'book.remove'(m){const b=one(books(),m.id);return{undo:undo([step(books,b.id,()=>{M.books.list=books().filter(a=>a!==b)})])}},
    /** How many books somebody would like to read this year. The page has to call it goal: n is the number of its message. */
    'book.goal'(m){const n=m.goal??m.n;if(!int(n,0,999))bad();return{undo:undo([part(()=>M.books.goal,v=>{M.books.goal=v},()=>{M.books.goal=n})])}},
  };
  // ---- dinners
  const MEALS={'week.meal'(m){if(!isDay(m.date)||Math.abs(gap(today(),m.date))>370)bad();const text=words(m.text,80),s=part(()=>M.meals[m.date],v=>{if(v)M.meals[m.date]=v;else delete M.meals[m.date]},()=>{if(text)M.meals[m.date]=text;else delete M.meals[m.date]});return{undo:undo([s]),say:text?`${text} for dinner ${when(m.date)}`:`Nothing is written for dinner ${when(m.date)}`}}};

  // ---- the plus: what somebody wrote, in plain words
  const DAY='(?:mon(?:day)?|tue(?:s(?:day)?)?|wed(?:nesday)?|thu(?:rs(?:day)?)?|fri(?:day)?|sat(?:urday)?|sun(?:day)?)',MONTH='(?:jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|june?|july?|aug(?:ust)?|sep(?:t(?:ember)?)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)',DATE=`(?:\\d{1,2}(?:st|nd|rd|th)?\\s+${MONTH}(?:\\s+20\\d\\d)?|${MONTH}\\s+\\d{1,2}(?:st|nd|rd|th)?(?:,?\\s+20\\d\\d)?)`,WHEN=`(?:today|tonight|tomorrow|${DAY}|${DATE})`,LAST=`(?:today|yesterday|${DAY}|${DATE})`,SUM='(?:\u20b9|rs\\.?|inr|\\$|\u20ac|\u00a3)?\\s*(\\d[\\d,]*(?:\\.\\d{1,2})?)(?:\\s*(?:rupees|rs|inr|/-))?',COUNT='(\\d{1,3}|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|other)',TIME='\\d{1,2}(?:[:.]\\d\\d)?\\s*(?:am|pm)?';
  const VERB=/^(a|an|the|ask|bake|book|bring|buy|call|celebrate|check|clean|collect|email|finish|fix|gift|get|give|make|meet|order|organi[sz]e|party|phone|pick|plan|prepare|remember|return|see|send|sort|take|tell|visit|watch|wrap|write)\b/i,rx=s=>new RegExp(`^${s}$`,'i'),sumOf=s=>+s.replace(/,/g,''),count=s=>/^\d/.test(s)?+s:/^an?$/i.test(s)?1:/^other$/i.test(s)?2:['','one','two','three','four','five','six','seven','eight','nine','ten','eleven','twelve'].indexOf(s.toLowerCase());
  const PLACES='goa|ooty|kodaikanal|munnar|kochi|kerala|alleppey|wayanad|coorg|hampi|mysuru|mysore|bengaluru|bangalore|chennai|madurai|coimbatore|pondicherry|puducherry|rameswaram|kanyakumari|tirupati|hyderabad|mumbai|pune|lonavala|nashik|ahmedabad|kutch|surat|indore|bhopal|jaipur|udaipur|jodhpur|agra|delhi|amritsar|shimla|manali|leh|ladakh|srinagar|kashmir|rishikesh|varanasi|lucknow|patna|kolkata|darjeeling|gangtok|sikkim|guwahati|shillong|andaman|nepal|kathmandu|bhutan|sri lanka|colombo|maldives|dubai|singapore|malaysia|bali|bangkok|thailand|vietnam|hanoi|tokyo|kyoto|japan|seoul|hong kong|sydney|melbourne|new zealand|london|edinburgh|dublin|paris|rome|venice|florence|italy|spain|madrid|barcelona|lisbon|portugal|berlin|munich|vienna|prague|amsterdam|zurich|switzerland|athens|greece|istanbul|cairo|nairobi|cape town|new york|san francisco|boston|chicago|toronto';
  /** A date in words: the day, the month and the year when there is one. */
  const spoken=s=>{const a=s.match(/\d+/g),m=new RegExp(MONTH,'i').exec(s)[0].slice(0,3).toLowerCase();return[+a[0],MONTHS.findIndex(b=>b.toLowerCase().startsWith(m))+1,+(a[1]||0)]};
  /** The day somebody means. back: a day that has been, for what is already done. */
  function dayOf(s,back=false){
    const T=today(),w=s.toLowerCase();if(/^(today|tonight)$/.test(w))return T;if(w==='tomorrow')return plus(T,1);if(w==='yesterday')return plus(T,-1);const d=DAYS.findIndex(a=>w.startsWith(a.slice(0,3).toLowerCase()));if(d>=0&&!/\d/.test(w)){const n=(d-wday(T)+7)%7;return plus(T,back&&n?n-7:n)}
    const [k,m,year]=spoken(w),y=+T.slice(0,4),l=(year?[year]:back?[y,y-1]:[y,y+1]).map(y=>`${y}-${pad(m)}-${pad(k)}`).filter(isDay);return l.find(a=>back?a<=T:a>=T)||'';
  }
  const minute=(s,evening)=>{const [,h,m,half]=/^(\d{1,2})(?:[:.](\d\d))?\s*(am|pm)?$/i.exec(s.trim());let a=+h;if(a>23||+(m||0)>59)return NaN;if(half)a=a%12+(half.toLowerCase()==='pm'?12:0);else if(evening&&a>=8&&a<12)a+=12;return a*60+ +(m||0)};
  /** {kind, page, say, keep()}: what it is and what keeps it, or nothing when it is only a task. */
  function understood(t){
    let m;const at=(re)=>m=rx(re).exec(t),thing=(kind,name,r,more={})=>{const a={kind,name:cap(line(name,60)),rhythm:r,...more};return a.name?{kind,page:'home',say:plan(fresh(a)),keep:()=>HOME['home.new'](a)}:null},often=(n,u)=>({type:'every',n,unit:u.toLowerCase().replace(/s?$/,'s')});
    const track=(id,value,say)=>({kind:'track',page:'health',say,keep(){const t=life.find(id),steps=t.on?[]:life.setting(id,{on:true});return{id,undo:undo([...steps,...(Array.isArray(value)?life.write:life.added)(t,today(),value)])}}}),paying=(kind,say,keep)=>M.money.on?{kind,page:'money',say,keep}:{kind,page:'money',say:OFF+' Switch it on first, or keep this as a task.',off:true};
    if(at(`(\\S+(?:\\s+\\S+)?)\\s+birthday(?:\\s+is)?(?:\\s+on)?\\s+(${DATE})`)||at(`birthday\\s+of\\s+(\\S+(?:\\s+(?!on\\b|is\\b)\\S+)?)(?:\\s+is)?(?:\\s+on)?\\s+(${DATE})`)){const [k,mo]=spoken(m[2]),name=m[1].replace(/['\u2019]s?$/i,'');if(name&&!VERB.test(name)&&int(k,1,new Date(2028,mo,0).getDate()))return thing('birthday',name,{type:'year',month:mo,day:k})}
    if(at(`(water|call|phone|ring)\\s+(.+?)\\s+every\\s+(?:${COUNT}\\s+)?(days?|weeks?|months?)`)&&(m[3]?int(count(m[3]),1,366):!/^day/i.test(m[4])))return thing(/^water$/i.test(m[1])?'plant':'person',m[2],often(m[3]?count(m[3]):1,m[4]));
    if((at(`(?:pay\\s+(?:the\\s+)?)?(.+?)\\s+${SUM}\\s+(?:(?:due\\s+)?on|by|every\\s+month\\s+on|monthly\\s+on)\\s+the\\s+(\\d{1,2})(?:st|nd|rd|th)?(?:\\s+(?:of\\s+)?(?:every|each)\\s+month)?`)||at(`(?:pay\\s+(?:the\\s+)?)?(.+?)\\s+${SUM}\\s+(?:every\\s+month|monthly|a\\s+month)()`))&&!VERB.test(m[1])&&m[1].split(' ').length<4&&(!m[3]||int(+m[3],1,31))&&sumOf(m[2])>=10&&sumOf(m[2])<=1e9)return thing('bill',m[1],{type:'month',day:+m[3]||+today().slice(8)},{amount:even(sumOf(m[2]))});
    if(at(`(?:spent|paid)\\s+${SUM}(?:\\s+(?:on|for|at)\\s+(.+?))??(?:\\s+(?:on\\s+)?(${LAST}))?`)&&sumOf(m[1])>=.01&&sumOf(m[1])<=1e9){const a={amount:even(sumOf(m[1])),text:cap(line(m[2]||'',80)),date:m[3]?dayOf(m[3],true):today()};a.kind=spentOn(a.text);if(a.date&&gap(a.date,today())<=370)return paying('spend',paidFor(a),()=>MONEY['spend.add'](a))}
    if(at(`save(?:\\s+up)?\\s+${SUM}\\s+for\\s+(?:an?\\s+|the\\s+|my\\s+)?(.+?)(?:\\s+(?:by|until|before)\\s+(?:(${DATE})|(?:the\\s+end\\s+of\\s+)?(${MONTH})(?:\\s+(20\\d\\d))?))?`)&&sumOf(m[1])>=1&&sumOf(m[1])<=1e9){let by='';if(m[3])by=dayOf(m[3]);else if(m[4]){const T=today(),mo=spoken('1 '+m[4])[1],y=+T.slice(0,4);by=on(+(m[5]||y),mo,31);if(!m[5]&&by<=T)by=on(y+1,mo,31)}const j={name:cap(line(m[2],40)),goal:even(sumOf(m[1])),by};if((!m[3]&&!m[4]||by>today())&&j.name)return paying('jar',planJar({...j,have:0}),()=>MONEY['jar.new'](j))}
    if(at('read\\s+(\\d{1,4})\\s+pages?')&&+m[1])return track('reading',+m[1],`${+m[1]} ${+m[1]===1?'page':'pages'} read today`);
    if(at('read\\s+(.+?)(?:\\s+by\\s+(.+?))?,?\\s+(\\d{2,4})\\s+pages')&&+m[3]>39){const b={title:cap(line(m[1],120)),pages:+m[3],...(m[2]?{by:line(m[2],80)}:{})};return{kind:'book',page:'books',say:planBook({...b,state:where()}),keep:()=>BOOKS['book.new'](b)}}
    if(at('(?:drank|had)\\s+(an?|one|two|three|four|five|six|seven|eight|nine|ten|\\d{1,2})\\s+glass(?:es)?(?:\\s+of\\s+water)?')&&count(m[1])){const n=count(m[1]);return track('water',n,`${cap(num(n))} ${n===1?'glass':'glasses'} of water`)}
    if(at(`slept\\s+(?:from\\s+)?(${TIME})\\s*(?:to|until|till|-|\u2013)\\s*(${TIME})`)){const b=minute(m[2]);let a=minute(m[1],true);if(/\d\s*$/.test(m[1])&&a>=720&&a<780&&a>b)a-=720;if(a>b)a-=1440;if(a+10<=b&&b<=a+1080&&a>=-720)return track('sleep',[a,b],`Slept ${env.clock((a+1440)%1440)} to ${env.clock(b)}, ${env.span(b-a)}`)}
    if(at('(?:walked|ran|cycled|swam|moved|exercised)\\s+(?:for\\s+)?(\\d{1,3})\\s*(min(?:ute)?s?|h|hours?)')&&+m[1]){const n=+m[1]*(/^h/i.test(m[2])?60:1);if(n<=720)return track('movement',n,`${env.span(n)} of movement today`)}
    if((at(`dinner\\s*(?:on\\s+)?(${WHEN})?\\s*[:,]?\\s+(.+)`)&&(m[1]||/^dinner\s*:/i.test(t))||at(`(.+?)\\s+for\\s+dinner(?:\\s+(?:on\\s+)?(${WHEN}))?`)&&(m=[m[0],m[2],m[1]]))&&!VERB.test(m[2])&&!/^(with|at|for|by|in|on|near)\b|\b\d{1,2}([:.]\d\d|\s*(am|pm))\b|\bat\s+\d/i.test(m[2])){const d=m[1]?dayOf(m[1]):today(),text=cap(line(m[2],80));if(d&&text&&gap(today(),d)<=370)return{kind:'meal',page:'week',say:`${text} for dinner ${when(d)}`,keep:()=>({id:d,...MEALS['week.meal']({date:d,text})})}}
    if(at(`(?:an?\\s+)?(?:trip|journey|holiday|travel|fly)\\s+(?:to|in)\\s+(.+?)\\s+(?:on\\s+|from\\s+)?(${WHEN})`)||at(`(.+?)\\s+trip\\s+(?:on\\s+|from\\s+)?(${WHEN})`)&&!VERB.test(m[1])||at(`(?:go\\s+to\\s+)?(${PLACES})\\s+(?:on\\s+|from\\s+)?(${WHEN})`)){const d=dayOf(m[2]);if(d)return thing('trip',m[1].toLowerCase()===m[1]&&!/^the /.test(m[1])?m[1].replace(/(^|\s)\S/g,a=>a.toUpperCase()):m[1],{type:'once',date:d})}
    if(at(`(.+?)\\s+every\\s+${COUNT}\\s+(days|weeks|months|day|week|month)`)&&int(count(m[2]),2,366))return thing('chore',m[1],often(count(m[2]),m[3]));
    return null;
  }
  function plusRead(m){
    const t=words(m.text);if(!t)return{kind:'task',say:'',plain:''};const a=understood(t),r=said(t),habit=['daily','weekdays','weekly'].includes(r.repeat);if(a)return{kind:a.kind,say:a.say,plain:r.say};return{kind:habit?'habit':'task',say:habit?`A habit: ${soft(r.title)}. ${r.say}`:r.say,plain:r.say};
  }
  const PLUS={
    'plus.read':plusRead,
    'plus.add'(m){
      const t=line(m.text)||bad('Write a few words first.');if('plain' in m&&typeof m.plain!=='boolean')bad();const a=!m.plain&&understood(t);if(a){if(a.off)bad(a.say);const r=a.keep();return{id:r.id,kind:a.kind,page:a.page,say:a.say,undo:r.undo}}
      const p=said(t),habit=!m.plain&&['daily','weekdays','weekly'].includes(p.repeat),r=write(t,!!m.plain);return{id:r.id,kind:habit?'habit':'task',page:habit?'habits':!p.date||p.date<=today()?'today':'week',say:habit?plusRead(m).say:r.say,undo:r.undo}},
  };
  return{DO:{...HOME,...MONEY,...BOOKS,...MEALS,...PLUS},topics:()=>({home:home(),money:purseful(),books:shelf()}),follow};
}
