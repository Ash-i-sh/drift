// The rules of a day for the stand-in, the same ones as app/tasks.py and app/year.py have: what a sentence means, dates and repeats, where the planned things stand by now, and what is said about them. Used by fake.js and fakelife.js.
import {DAYS,MONTHS,pad,isoOf,dateOf,plus,gap,wday,isDate,cap,num,things,span} from './fakelife.js';
export const epoch=(iso,min=0)=>dateOf(iso).getTime()/1000+min*60,minuteOf=t=>{const d=new Date(t*1000);return d.getHours()*60+d.getMinutes()},dayIso=t=>isoOf(new Date(t*1000)),up=(t,g=5)=>Math.ceil(t/g)*g;
const joined=a=>a.length<2?a[0]:a.slice(0,-1).join(', ')+' and '+a.at(-1),lastDay=(y,m)=>new Date(y,m,0).getDate(),nth=n=>n+(n%100>10&&n%100<20?'th':['th','st','nd','rd'][n%10]||'th');
/** Shorter, at the end of a word. */
export function cut(text,most){text=text.split(/\s+/).filter(Boolean).join(' ');if(text.length<=most)return text;const part=text.slice(0,most-1),at=part.lastIndexOf(' '),whole=text[most-1]===' '||at<0?part:part.slice(0,at);return(whole.length>most*.55?whole:part).replace(/[ ,;:.-]+$/,'')+'\u2026'}

// ---- reading a sentence
const S=String.raw,DAY=S`(?:mon(?:day)?|tue(?:s|sday)?|wed(?:nesday)?|thu(?:rs?|rsday)?|fri(?:day)?|sat(?:urday)?|sun(?:day)?)s?`,MANY=S`${DAY}(?:(?:\s*,\s*(?:and\s+)?|\s+and\s+|\s*&\s*)${DAY})*`,MONTH=S`(?:jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|june?|july?|aug(?:ust)?|sep(?:t|tember)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)`,NTH=S`(\d{1,2})(?:st|nd|rd|th)?`,BY=S`(?:(by|before|until|due(?:\s+(?:by|on))?|deadline)\s+)?`,PARTS=S`(?:\s+(morning|afternoon|evening|night))?`,EVERY='(?:every|each)';
const PART={morning:540,afternoon:840,evening:1080,night:1260},dayNo=t=>DAYS.findIndex(a=>t.toLowerCase().startsWith(a.slice(0,3).toLowerCase())),monthNo=t=>MONTHS.findIndex(a=>t.toLowerCase().startsWith(a.slice(0,3).toLowerCase()))+1,part_=p=>p?{at:PART[p.toLowerCase()],part:p.toLowerCase()}:{},nextDay=(t,n)=>plus(n.date,(dayNo(t)-wday(n.date)+6)%7+1),by=m=>m[1]?{deadline:true}:{},onDay=(iso,m,p)=>iso?{date:iso,...by(m),...part_(p)}:null,someDay=(m,n)=>({...onDay(nextDay(m[2],n),m,m[3]),vague:true});
const dated=(d,m,y,n)=>{for(let y_=+(y||n.date.slice(0,4)),j=0;j<(y?1:9);j++){const iso=`${y_+j}-${pad(m)}-${pad(d)}`;if(isDate(iso)&&(y||iso>=n.date))return iso}return null};
function hour(h,m,half,guess){h=+h;m=+(m||0);if(m>59||h>23||half&&(h<1||h>12))return null;if(half)h=h%12+(half.toLowerCase()==='pm'?12:0);else if(guess){if(!h)return null;if(h<7)h+=12}return h*60+m}
function clocktime(m){if(m[2]&&m[0].includes('.')&&!(m[1]||m[4]||/(?:^|\s)at\s|@/i.test(m[0])))return null;const at=m[2]?hour(m[2],m[3],m[4]):m[5]?hour(m[5],0,m[6]):m[7]?hour(m[7],0,'',true):720;if(at==null)return null;const h=+(m[2]||m[7]||0),p=m[8]||m[9];return{at,...by(m),...(h>=1&&h<=12&&!m[4]?{loose:[h,+(m[3]||0)]}:{}),...(p?{part:p.toLowerCase()}:{})}}
const later=(m,n)=>{const u=m[2][0].toLowerCase();if(u==='d'||u==='w')return{date:plus(n.date,m[1]*(u==='w'?7:1))};const t=n.now+m[1]*(u==='h'?60:1);return{date:plus(n.date,Math.floor(t/1440)),at:t%1440}},still=(now,low)=>{const t=Math.max(low,(Math.floor((now+29)/60)+1)*60);return t<1440?t:now<1400?1410:1439},here=(m,n,low=1080,part='')=>({date:n.date,soft:still(n.now,low),...(part?{part}:{}),...by(m)});
const month=m=>{const d=+(m[1]||31);return d>=1&&d<=31?{repeat:'monthly',day:d}:null},ruled=a=>a.map(([kind,re,fn])=>[kind,new RegExp(S`(?:^|[\s,]+)${re}$`,'i'),new RegExp(S`^${re}(?:[\s,:]+|$)`,'i'),fn]);
const RULES=ruled([
  ['at',BY+S`(?:at\s+|@\s*)?(?:(\d{1,2})[:.](\d\d)\s*(am|pm)?|(\d{1,2})\s*(am|pm)|at\s+(\d{1,2})|(?:at\s+)?noon)(?:\s+(?:in\s+the\s+(morning|afternoon|evening)|at\s+(night)))?`,clocktime],['all',S`in\s+(\d{1,3})\s*(minutes?|mins?|hours?|hrs?|h|days?|weeks?)`,later],
  ['repeat',S`(?:${EVERY}\s+(?:single\s+)?day|daily)`,()=>({repeat:'daily'})],['repeat',S`${EVERY}\s+(morning|afternoon|evening|night)`,m=>({repeat:'daily',...part_(m[1])})],['repeat',S`(?:${EVERY}\s+(?:weekday|working\s+day|workday)|(?:on\s+)?weekdays)`,()=>({repeat:'weekdays'})],['repeat',S`(?:${EVERY}\s+weekend|(?:on\s+)?weekends)`,()=>({repeat:'weekly',days:[5,6]})],
  ['repeat',S`(?:${EVERY}\s+(?:week\s+(?:on\s+)?)?|weekly\s+(?:on\s+)?)(${MANY})${PARTS}`,m=>({repeat:'weekly',days:[...new Set(m[1].match(new RegExp(DAY,'gi')).map(dayNo))].sort(),...part_(m[2])})],['repeat',S`(?:${EVERY}\s+week|weekly)`,(m,n)=>({repeat:'weekly',days:[wday(n.date)],open:true})],
  ['repeat',S`(?:${EVERY}\s+month|monthly)\s+on\s+the\s+(?:${NTH}|last(?:\s+day)?)`,month],['repeat',S`(?:on\s+)?the\s+(?:${NTH}|last(?:\s+day)?)\s+of\s+(?:every|each|the)\s+month`,month],['repeat',S`(?:${EVERY}\s+month|monthly)`,(m,n)=>({repeat:'monthly',day:+n.date.slice(8),open:true})],
  ['date',BY+S`tomorrow${PARTS}`,(m,n)=>onDay(plus(n.date,1),m,m[2])],['date',BY+S`(?:(tonight)|this\s+evening)`,(m,n)=>here(m,n,1200,m[2]?'night':'evening')],['date',BY+'today',(m,n)=>here(m,n)],['date',BY+S`(?:(?:on|next|this)\s+)(${DAY})${PARTS}`,someDay],['date',S`(by|before|until|due|deadline)\s+(${DAY})${PARTS}`,someDay],
  ['date',BY+S`(?:on\s+)?(?:the\s+)?${NTH}\s+(?:of\s+)?(${MONTH})(?:\s+(\d{4}))?`,(m,n)=>onDay(dated(m[2],monthNo(m[3]),m[4],n),m)],['date',BY+S`(?:on\s+)?(${MONTH})\s+${NTH}(?:,?\s+(\d{4}))?`,(m,n)=>onDay(dated(m[3],monthNo(m[2]),m[4],n),m)],['bare',S`()(${DAY})${PARTS}`,someDay]]);
const YEAR='(?:(?:every|each)\\s+year|yearly|annually)',ON=S`(?:on\s+)?(?:the\s+)?${NTH}\s+(?:of\s+)?(${MONTH})`,IN=S`(?:on\s+)?(?:the\s+)?(${MONTH})\s+${NTH}`,born=(m,d,mo)=>(mo=monthNo(mo),+d>=1&&+d<=lastDay(2024,mo)?{repeat:'yearly',day:+d,month:mo,...by(m)}:null);
const YEARLY=ruled([['repeat',S`(?:${YEAR}|every|each)\s+${BY}${ON}`,m=>born(m,m[2],m[3])],['repeat',S`(?:${YEAR}|every|each)\s+${BY}${IN}`,m=>born(m,m[3],m[2])],['repeat',S`${BY}${ON},?\s+${YEAR}`,m=>born(m,m[2],m[3])],['repeat',S`${BY}${IN},?\s+${YEAR}`,m=>born(m,m[3],m[2])],['repeat',YEAR,(m,n)=>({repeat:'yearly',day:+n.date.slice(8),month:+n.date.slice(5,7)})]]);
const LOOSE=/(?:^|\s)(?:and|or|at|on|by|to|from|until|till|the|of|every|each|other|in|-)$/i,ODD=new RegExp(S`\b(?:every|each)\s+(?!${ON})(?:other|second|third|few|\d+|hour)\b(?:\s+\w+)?|\b(?:hourly|biweekly|fortnightly)\b`,'i');
/** The words for a repeat Drift does not know. They must not be taken for a different one. */
export const puzzled=text=>ODD.exec(text)?.[0]||'';
/** The plan in a sentence, or nothing when it has no day and no time. n: {date, now}. */
function parse(text,n){
  let rest=text.split(/\s+/).filter(Boolean).join(' '),front=false;const got={},found=new Set();if(puzzled(rest))return null;
  for(let turn=0;turn<6;turn++){let any=false;
    for(const [kind,back,ahead,fn] of [...YEARLY,...RULES]){const slot=kind==='bare'||kind==='all'?'date':kind;if(found.has(slot)||kind==='bare'&&!found.has('at'))continue;let hit=null;
      for(const [end,m] of [[true,back.exec(rest)],[false,kind==='bare'?null:ahead.exec(rest)]]){if(!m)continue;const left=(end?rest.slice(0,m.index):rest.slice(m[0].length)).replace(/^[ ,;:]+|[ ,;:]+$/g,'');if(!left||end&&LOOSE.test(left))continue;const part=fn(m,n);if(!part&&slot!=='at')return null;if(part&&!(kind==='all'&&found.has('at')&&'at' in part)){hit=[end,left,part];break}}
      if(!hit)continue;any=true;rest=hit[1];front||=!hit[0];for(const k in hit[2])if(!(k==='at'&&'at' in got&&kind!=='at'))got[k]=hit[2][k];found.add(slot);if('at' in hit[2]&&!('part' in hit[2]))found.add('at');break}
    if(!any)break}
  if(!found.size)return null;const {soft,loose,part='',vague=false,open=false,...out}=got;let after=false;
  if(loose&&part){const [h,m]=loose;if(part==='morning'||part!=='night'&&h===12)out.at=h*60+m;else if(part==='night'&&(h===12||h<5)){out.at=h%12*60+m;after=true}else out.at=(h%12+12)*60+m}else if(part==='night')after=(out.at??999)<300;
  if(after){if(out.date&&!(out.date===n.date&&n.now<300&&out.at>n.now))out.date=plus(out.date,1);if(out.days)out.days=out.days.map(a=>(a+1)%7).sort()}if(soft&&!('at' in out))out.at=soft;
  if(out.repeat){const d=out.date;delete out.date;if(d&&out.repeat==='yearly'){out.day=+d.slice(8);out.month=+d.slice(5,7)}else if(d&&open&&out.repeat==='weekly')out.days=[wday(d)];else if(d&&open&&!vague)out.day=+d.slice(8)}return{text:front?cap(rest):rest,...out};
}
const LONG=S`(?:for\s+)?(?:(?<h>\d{1,2})(?<half>[.,]5)?\s*(?:hours?|hrs?|h)(?:\s*(?:and\s+)?(?<m>[1-5]?\d)\s*(?:minutes?|mins?|m)?)?|(?<only>\d{1,3})\s*(?:minutes?|mins?)|(?<word>half\s+an\s+hour|(?:an|one)\s+hour(?<more>\s+and\s+a\s+half)?))`,BACK=new RegExp(S`(?:^|[\s,(]+)${LONG}\)?$`,'i'),FRONT=new RegExp(S`^${LONG}\s`,'i'),NOTLONG=/\b(?:in|within|every|each|after|before|until|last|next|past|than|by|at|of|to)$/i;
/** The words without how long it takes, and the minutes, or null. In front it stays part of the name. */
export function length(text){const a=BACK.exec(text),b=FRONT.exec(text);for(const [m,rest] of [[a,a?text.slice(0,a.index).replace(/[ ,;:]+$/,''):''],[b,text]]){if(!m||!rest||NOTLONG.test(rest)&&rest!==text)continue;const g=m.groups,n=g.word?(/^half/i.test(g.word)?30:g.more?90:60):g.only?+g.only:g.h*60+(g.half?30:0)+ +(g.m||0);if(n>=5&&n<=480)return[rest,n]}return[text,null]}
/** A typed sentence as a plan: its text and what was found in it, mins only when a length was written. */
export function read(text,date,now){let [rest,mins]=length(text.split(/\s+/).filter(Boolean).join(' '));const p=parse(rest,{date,now})||{text:rest};if(mins==null)[p.text,mins]=length(p.text);const w=p.text.split(' ')[0];if(w===w.toLowerCase()&&w!==w.toUpperCase())p.text=cap(p.text);return mins?{...p,mins}:p}

/** The rules that need the day it is. M: the model of fake.js, clock: a minute of the day in words. */
export function createDays(M,clock){
  const today=()=>M.date,nowT=()=>epoch(M.date,M.now),at_=t=>clock(minuteOf(t)),hours=()=>{const [a,b]=M.hours.map(h=>h*60),night=a>=b;return{a,b,night,begin:night?0:a,end:night?1440:b}};
  // ---- dates
  /** The next date of a repeat, later than that second. */
  function next(r,after){const at=r.at??540,d=dayIso(after);if(['monthly','yearly'].includes(r.repeat)){const year=r.repeat==='yearly';let y=+d.slice(0,4),m=year?r.month:+d.slice(5,7);for(;;){const t=epoch(`${y}-${pad(m)}-${pad(Math.min(r.day,lastDay(y,m)))}`,at);if(t>after)return t;if(year||m===12){y++;m=year?m:1}else m++}}const on={daily:[0,1,2,3,4,5,6],weekdays:[0,1,2,3,4]}[r.repeat]||r.days;for(let j=0;j<9;j++){const iso=plus(d,j),t=epoch(iso,at);if(on.includes(wday(iso))&&t>after)return t}return 0}
  const asks=(r,iso)=>({daily:true,weekdays:wday(iso)<5,weekly:r.days.includes(wday(iso)),monthly:+iso.slice(8)===Math.min(r.day,lastDay(+iso.slice(0,4),+iso.slice(5,7))),yearly:+iso.slice(5,7)===r.month&&+iso.slice(8)===Math.min(r.day,lastDay(+iso.slice(0,4),r.month))})[r.repeat]||false;
  /** The date a plan begins with: {repeat, days, day, month, at, date, deadline}. */
  function first(p){if(p.repeat)return next(p,nowT());if(!p.date&&p.at==null)return 0;const at=p.at??(p.deadline?1080:540),t=epoch(p.date||today(),at);return!p.date&&t<=nowT()?epoch(plus(today(),1),at):t}
  /** Done, for something that repeats only on the day it was done. After midnight a tick counts for the evening before. */
  const ticked=(r,iso=today(),min=M.now)=>r.done||!!r.repeat&&r.last===iso&&(r.due>=epoch(plus(iso,1))||min<300&&r.due>epoch(iso,min));
  /** A repeat nobody did is late until its next day begins, at five in the morning. Then it moves on. */
  function roll(r){while(r.repeat&&r.due){const n=next(r,r.due);if(nowT()<Math.max(r.due+10800,Math.min(n,epoch(dayIso(n),300))))break;r.due=n;r.streak=0;delete r.back}}
  // ---- words
  const dayname=(iso,big=false)=>{const n=gap(today(),iso),t=({0:'today',1:'tomorrow','-1':'yesterday'})[n]||(Math.abs(n)<7?DAYS[wday(iso)]:`${+iso.slice(8)} ${MONTHS[iso.slice(5,7)-1]}`);return big?cap(t):t};
  function rhythm(r,brief=false){if(r.repeat==='daily')return'Every day';if(r.repeat==='weekdays')return brief?'Weekdays':'Every weekday';if(r.repeat==='monthly')return(brief?'Monthly, on the ':'Every month on the ')+(r.day<31?nth(r.day):'last day');if(r.repeat==='yearly')return(brief?'Yearly, on ':'Every year on ')+`${Math.min(r.day,lastDay(2024,r.month))} ${MONTHS[r.month-1]}`;const names=r.days.map(d=>DAYS[d]);return brief&&names.length>1?joined(names.map(a=>a.slice(0,3))):'Every '+joined(names)}
  /** How much time is left, and how urgent that is. */
  function left(r){if(!r.due||ticked(r))return['',''];const s=r.due-nowT(),iso=dayIso(r.due),n=gap(today(),iso);if(s>-60&&s<=0)return['Now','soon'];if(s<=0)return[-s<3600?`${Math.max(1,Math.floor(-s/60))} min late`:-s<86400?`${Math.floor(-s/3600)} h late`:`${Math.floor(-s/86400)} ${-s<172800?'day':'days'} late`,'late'];if(s<=3600)return[r.deadline?`${Math.ceil(s/60)} min left`:`In ${Math.ceil(s/60)} min`,'soon'];return n?[n<7?dayname(iso,true):`In ${n} days`,'far']:[at_(r.due),'today']}
  /** The line under a task in the list. */
  function line(r){if(!r.due)return'';const iso=dayIso(r.due),at=at_(r.due);if(nowT()-r.due>=60&&!r.done)return iso===today()?`Was due at ${at}`:`Was due ${dayname(iso)}, ${at}`;if(r.repeat)return rhythm(r,true)+(r.streak>1?` \u00b7 ${r.streak} ${{daily:'days',weekdays:'weekdays',monthly:'months',yearly:'years'}[r.repeat]||(r.days.length===1?'weeks':'times')} in a row`:'');return`${r.deadline?'Deadline':'Reminder'} ${dayname(iso)}, ${at}`}
  /** The whole plan of a task in a sentence, after it was changed. */
  function whole(r){if(!r.due)return'No date, no reminder.';const iso=dayIso(r.due),n=gap(today(),iso),near=n===0||n===1,date=near?dayname(iso):`${DAYS[wday(iso)]}, ${+iso.slice(8)} ${MONTHS[iso.slice(5,7)-1]}`,at=at_(r.due);if(r.repeat)return`${rhythm(r)}${r.deadline?', to be finished by':' at'} ${at}. Next: ${date}.`;if(r.due<=nowT())return'That time has already passed.';return r.deadline?near?`To be finished ${date} by ${at}.`:`To be finished by ${date} at ${at}.`:`${cap(date)} at ${at}.`}
  /** What Drift understood, while somebody still types. mins: a length was written or chosen. */
  function said(r,text,mins){const odd=puzzled(text);if(odd)return`Drift does not know "${odd}" yet. The words stay, without a time.`;if(!r.due)return`Today, ${span(r.mins)}`;const iso=dayIso(r.due),n=gap(today(),iso),near=n===0||n===1,long=mins?`, ${span(mins)}`:'',day=near?dayname(iso):`${+iso.slice(8)} ${MONTHS[iso.slice(5,7)-1]}${n>300?' '+iso.slice(0,4):''}`,at=at_(r.due);if(r.repeat)return`${rhythm(r)} ${r.deadline?'by':'at'} ${at}, starting ${day}${long}`;const d=near?day:`${DAYS[wday(iso)]} ${day}`;return`${r.deadline?`Due ${d}`:cap(d)} at ${at}${long}${r.due<=nowT()?'. That time has passed.':''}`}
  // ---- one day
  /** What is open for a day: by its time, then by due date, then in the order it has. What was put off to a later day is left out. */
  function open(rows,iso=today(),min=M.now){const end=epoch(plus(iso,1)),out=[];rows.forEach((r,j)=>{const day=r.spot?.date||'';if(ticked(r,iso,min)||(r.wait||'')>iso||day>iso)return;if(day===iso)out.push([0,epoch(iso,r.spot.at),j]);else if(!r.due)out.push([2,0,j]);else if(r.due<end)out.push([0,r.due,j]);else if(r.deadline&&!r.repeat&&r.due<end+2592000)out.push([1,r.due,j])});return out.sort((a,b)=>a[0]-b[0]||a[1]-b[1]||a[2]-b[2]).map(a=>rows[a[2]])}
  /** Where the planned things stand by now: what is under way stays, and so does a plan that still holds. The rest takes the first free time from now on. */
  function settle(now,fixed,loose,end){
    const busy=[...fixed],place={},out=[],rest=[],free=(s,mins)=>{for(const [b,e] of [...busy].sort((x,y)=>x[0]-y[0]||x[1]-y[1]))if(s<e&&s+mins>b)s=up(e);return s},put=(a,s)=>{place[a.id]=s;busy.push([s,s+a.mins])};
    for(const a of [...loose].sort((x,y)=>x.at-y.at))if(a.at<=now&&now<a.at+a.mins&&free(a.at,a.mins)===a.at)put(a,a.at);else rest.push(a);for(const a of rest){const s=free(a.at>=now?a.at:Math.max(a.at,up(now)),a.mins);if(s>a.at&&s+a.mins>end)out.push(a.id);else put(a,s)}return{place,out};
  }
  /** The meetings of a day, by the clock. */
  const meetsOn=iso=>[...(iso===today()?M.meetings:M.meets[iso]||[])].sort((a,b)=>a.at-b.at);
  function stand(rows,iso,min){
    const {begin,end}=hours(),list=open(rows,iso,min),meets=meetsOn(iso).map(m=>[Math.max(0,m.at),Math.min(1440,Math.max(m.at+5,m.at+m.mins)),m]),fixed=meets.map(a=>[a[0],a[1]]),typed={},loose=[];
    for(const r of list){const d=r.due?gap(iso,dayIso(r.due))*1440+minuteOf(r.due):-1;if(r.spot?.date===iso)loose.push({id:r.id,at:r.spot.at,mins:r.mins});else if(d>=0&&d<1440){typed[r.id]=d;if(!r.deadline)fixed.push([d,d+r.mins])}}
    return{list,meets,fixed,typed,planned:Object.fromEntries(loose.map(a=>[a.id,a.at])),begin,...settle(min,fixed,loose,end),end};
  }
  /** The topic "day", for today or any day after it. done: what was done on it. */
  function day(rows,done,iso=today(),min=M.now){
    const d=stand(rows,iso,min),{a,b,night,end}=hours(),first=Math.max(0,d.begin-60),T=epoch(iso,min),marks=d.meets.map(([s,e,m])=>({key:m.key,kind:'meeting',title:m.title,at:s,mins:e-s,join:!!m.join})),has=(o,k)=>Object.hasOwn(o,k);
    for(const r of d.list){const s=d.place[r.id]??d.typed[r.id];if(s!=null)marks.push({key:'t:'+r.id,kind:'todo',id:r.id,title:r.text,at:s,mins:r.mins,movedFrom:has(d.place,r.id)&&s!==d.planned[r.id]?d.planned[r.id]:null,late:r.due>0&&r.due<=T,deadline:!!r.deadline})}
    for(const x of done)marks.push({key:'d:'+x.id,kind:'done',id:x.id,title:x.title,at:x.at,mins:x.mins});marks.sort((x,y)=>x.at-y.at||(x.kind!=='meeting')-(y.kind!=='meeting'));
    const stands=Object.fromEntries(marks.filter(m=>m.kind==='todo').map(m=>[m.id,m.at])),list=d.list.map(r=>r.id).sort((x,y)=>!has(stands,x)-!has(stands,y)||(stands[x]??0)-(stands[y]??0)),free=[];let t=Math.max(min,first);
    for(const [s,e] of [...marks.filter(m=>m.kind==='meeting'||m.kind==='todo'&&(has(d.place,m.id)||!m.deadline)).map(m=>[m.at,m.at+m.mins]).sort((x,y)=>x[0]-y[0]||x[1]-y[1]),[end,end]]){if(Math.min(s,end)-t>=20)free.push([t,Math.min(s,end)]);t=Math.max(t,e)}
    const noFit=[...d.out];let tight='';for(const r of d.list){const e=r.due?gap(iso,dayIso(r.due))*1440+minuteOf(r.due):0;if(has(d.place,r.id)&&r.deadline&&min<e&&e<1440&&d.place[r.id]!==d.planned[r.id]&&d.place[r.id]+r.mins>e)noFit.push(r.id);if(noFit.includes(r.id)&&r.deadline&&r.due&&!tight)tight=`${cut(r.text,60)} no longer fits ${min<e&&e<1440?`before ${clock(e)}`:'today'}.`}
    const h=Math.floor(min/60),evening=!night&&(min>=b-Math.min(120,Math.floor((b-a)/2))||min<240);
    return{date:iso,now:min,from:first,to:Math.min(1440,end+60),greeting:h<4||h>=21?'Good night':h<12?'Good morning':h<17?'Good afternoon':'Good evening',say:told(iso,min,d.place,marks,list.length,done.length,evening),marks,list,noFit,tight,free,done:done.length};
  }
  /** One or two sentences of plain fact under the greeting. */
  function told(iso,now,place,marks,open,done,evening){
    const todo=marks.filter(m=>m.kind!=='done'),on=todo.filter(m=>m.at<=now&&now<m.at+m.mins&&!m.late&&m.movedFrom==null),moved=todo.filter(m=>m.movedFrom!=null),ahead=todo.filter(m=>m.at>now||moved.includes(m)),past=todo.filter(m=>!ahead.includes(m)&&!on.includes(m)),late=past.filter(m=>m.late),after=t=>ahead.find(m=>m.at>=t&&!moved.includes(m))||ahead.find(m=>m.at>=t);
    const title=m=>cut(m.title,42),when=m=>`${title(m)}${m.deadline&&!Object.hasOwn(place,m.id)?', due':''} at ${clock(m.at)}`,follows=m=>m?`The next thing is ${when(m)}.`:'Nothing has a time after that.',due=()=>`${title(late.at(-1))} was due at ${clock(late.at(-1).at)}.`,big=n=>cap(things(n)),say=[];
    if(on.length){let a=on[0];for(const m of on)if((m.kind==='meeting')-(a.kind==='meeting')>0||(m.kind==='meeting')===(a.kind==='meeting')&&m.at>a.at)a=m;const e=a.at+a.mins,b=after(e);say.push(`${title(a)} ${a.kind==='meeting'?'runs':'is planned'} until ${clock(e)}.`,b&&b.at-e<10&&!moved.includes(b)?`${title(b)} follows right after.`:follows(b))}
    else if(late.length&&ahead.length)say.push(due(),follows(after(0)));else if(moved.length&&moved[0].at<=now+5)say.push(`${title(moved[0])} has moved on from ${clock(moved[0].movedFrom)}.`,follows(ahead.find(m=>!moved.includes(m))));
    else if(ahead.length>1)say.push(`${big(ahead.length)} ${past.length?'still ':''}have a time today.`,`The ${past.length?'next':'first'} is ${when(after(0))}.`);else if(ahead.length)say.push(`One thing ${past.length?'still ':''}has a time today: ${when(ahead[0])}.`);
    else{if(late.length)say.push(due());else if(past.length)say.push('Everything with a time is behind you.');else if(open||!done)say.push('Nothing has a time today.');const m=evening&&now>=240&&meetsOn(plus(iso,1))[0];if(m)say.push(`Tomorrow starts with ${cut(m.title,42)} at ${clock(m.at)}.`);if(say.length<2&&!open&&done)say.push('Nothing left to carry today.');else if(say.length<2&&open&&!late.length)say.push(`${big(open)} ${open===1?'is':'are'} on the list.`)}
    return say.join(' ');
  }
  // ---- the days of a week
  /** What a day after today has to do with: its place or its date, the day it is due, the day it comes back to the list. What repeats stands on all its days. */
  function ahead(rows,iso){const out=[];for(const r of rows){if(r.done)continue;const due=r.due?dayIso(r.due):'';if(r.repeat){if(due&&iso>=due&&asks(r,iso)){const t=epoch(iso,r.at??540);out.push(t===r.due?r:{...r,due:t,done:false,last:'',spot:null})}}else{const spot=r.spot&&r.spot.date>=today()?r.spot.date:'';if((spot||due)===iso||r.deadline&&due===iso||!spot&&r.wait===iso)out.push(r)}}return out}
  /** One day of the topic "week". rows: all of them, done: what was done on it, known: the topic "day" when it is today. Habits have their own place there, so only their time counts here. */
  function weekday(iso,all,done,{name='',sky=null,meal='',known=null}={}){
    const lead=name?name+'. ':'',k=gap(today(),iso),W=k?DAYS[wday(iso)]:'today';
    if(k<0){const marks=[...meetsOn(iso).map(m=>({key:m.key,kind:'meeting',title:m.title,at:m.at,mins:Math.max(5,m.mins),join:false})),...done.map(d=>({key:'d:'+d.id,kind:'done',id:d.id,title:d.title,at:d.at,mins:d.mins}))].sort((x,y)=>x.at-y.at||(x.kind!=='meeting')-(y.kind!=='meeting'));return{date:iso,name,marks,list:[],free:0,done:done.length,sky:null,meal,say:lead+(done.length?`${cap(things(done.length))} done.`:'Nothing was written on this day.'),freeSay:''}}
    const rows=k?ahead(all,iso):open(all,iso),a=known||day(rows,done,iso,k?0:M.now),is=Object.fromEntries(rows.map(r=>[r.id,r])),other=id=>{const r=is[id];return r.spot&&r.spot.date>=today()?r.spot.date!==iso:k>0&&r.deadline&&!r.repeat&&open([r]).length>0},quiet=id=>['daily','weekdays'].includes(is[id]?.repeat)&&!is[id].plain;
    const marks=a.marks.filter(m=>!quiet(m.id)&&!(m.kind==='todo'&&other(m.id))),there=marks.filter(m=>m.kind==='todo').map(m=>m.id),due=a.marks.filter(m=>m.kind==='todo'&&is[m.id].deadline&&!there.includes(m.id)),free=a.free.reduce((n,[b,e])=>n+e-b,0),list=a.list.filter(id=>!there.includes(id)&&!quiet(id)&&!other(id)),meet=marks.filter(m=>m.kind==='meeting').length,n=there.length+list.length;
    const text=[meet?`${num(meet)} ${meet===1?'meeting':'meetings'}`:'',n?things(n):''].filter(Boolean).join(', '),say=[text?cap(text)+'.':due.length?'':`Nothing is planned for ${W}.`,!due.length?'':due.length<2?`${cut(due[0].title,42)} is due.`:`${cap(things(due.length))} are due.`].filter(Boolean).join(' ');return{date:iso,name,marks,list,free,done:done.length,sky,meal,say:lead+say,freeSay:free?`${span(free)} free ${k?'on '+W:'today'}.`:''};
  }
  const others=(r,all,iso)=>iso===today()?all.filter(a=>a!==r):ahead(all.filter(a=>a!==r),iso),taken=(rows,d)=>[...d.fixed,...Object.entries(d.place).map(([id,at])=>[at,at+rows.find(r=>r.id===id).mins])];
  /** The first quarter of an hour of a day from which on a task has room, or null. */
  function room(r,all,iso){const rows=others(r,all,iso),now=iso===today(),d=stand(rows,iso,now?M.now:0),busy=taken(rows,d);let at=now?Math.max(d.begin,up(M.now,15)):d.begin;while(at+r.mins<=d.end){const hit=Math.max(0,...busy.filter(([b,e])=>b<at+r.mins&&at<e).map(a=>a[1]));if(!hit)return at;at=up(hit,15)}return null}
  /** Whether it can stand at the same minute on another day. */
  function fits(r,all,iso,at){const now=iso===today();if(now&&at<M.now)return false;const rows=others(r,all,iso);return taken(rows,stand(rows,iso,now?M.now:0)).every(([b,e])=>e<=at||b>=at+r.mins)}
  return{next,first,ticked,roll,dayname,rhythm,left,line,whole,said,open,stand,day,weekday,room,fits,still};
}
