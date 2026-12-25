// A stand-in for the whole of Drift, so every part of the page can be built and tried alone.
//   const fake=createFake(fixture('full')); const link=createLink(fake); fake.drift.tick(id,true)   <- ticked in the notch
// Same messages, same commands, same errors and the same words as Drift itself: build/planner_same_test.py asks both the same things. The rules of a day are in fakeday.js, the others in fakelife.js and fakehome.js.
import {fixture as made} from './fixture.js';import {createDays,epoch,minuteOf,dayIso,read} from './fakeday.js';import {createLife,DAYS,MONTHS,gap,isDate,int as whole,line as clean,pad,plus,span,wday} from './fakelife.js';import {createHome} from './fakehome.js';
class Refused extends Error{constructor(code,say=''){super(code);this.code=code;this.say=say}}

// ---- sun and moon, near enough to look right
const R=Math.PI/180;
function skyAt(place,iso,min){
  const [y,m,d]=iso.split('-').map(Number),days=Date.UTC(y,m-1,d)/864e5+(min-place.zone)/1440-10957.5,e=23.4397*R,phi=place.lat*R,lw=-place.lon*R,theta=(280.16+360.9856235*days)*R-lw;
  const eq=(l,b)=>({ra:Math.atan2(Math.sin(l)*Math.cos(e)-Math.tan(b)*Math.sin(e),Math.cos(l)),dec:Math.asin(Math.sin(b)*Math.cos(e)+Math.cos(b)*Math.sin(e)*Math.sin(l))});
  const see=({ra,dec})=>{const H=theta-ra;return{height:Math.round(Math.asin(Math.sin(phi)*Math.sin(dec)+Math.cos(phi)*Math.cos(dec)*Math.cos(H))/R*10)/10,compass:Math.round((((Math.atan2(Math.sin(H),Math.cos(H)*Math.sin(phi)-Math.tan(dec)*Math.cos(phi))/R+180)%360)+360)%360*10)/10}};
  const M=(357.5291+.98560028*days)*R,C=(1.9148*Math.sin(M)+.02*Math.sin(2*M))*R,ls=M+C+102.9372*R+Math.PI,L=(218.316+13.176396*days)*R,Mm=(134.963+13.064993*days)*R,F=(93.272+13.22935*days)*R,lm=L+6.289*R*Math.sin(Mm);
  const turn=(((lm-ls)/R%360)+360)%360;return{sun:see(eq(ls,0)),moon:{...see(eq(lm,5.128*R*Math.sin(F))),lit:Math.round((1-Math.cos(turn*R))/2*100)/100,growing:turn<180}};
}
const WEATHER={fine:n=>({cloud:.22+.14*Math.sin(n/5),wind:2.4+1.2*Math.sin(n/4+1),wet:.62+.1*Math.cos(n/24*6.283)}),cloudy:n=>({cloud:.78+.1*Math.sin(n/3),wind:4+Math.sin(n/4),wet:.72}),rain:n=>({cloud:.95,rain:1.6+Math.sin(n/2),wind:6+2*Math.sin(n/3),wet:.93,temp:18}),snow:n=>({cloud:.86,snow:.8+.4*Math.sin(n/3),wind:2+Math.sin(n/5),wet:.88,temp:-2})};

// ---- Drift
export function createFake(model=made('normal'),{latency=1,run=false}={}){
  const M=structuredClone(model),clockT=min=>M.look.clock24?`${pad(Math.floor(min/60)%24)}:${pad(min%60)}`:`${Math.floor(min/60)%12||12}:${pad(min%60)} ${min%1440<720?'AM':'PM'}`,days=createDays(M,clockT),{next,ticked,line,left}=days;
  let rows=M.tasks.map(fresh),done=M.done.map(([id,title,at,mins])=>({id,title,at,mins})),timer={label:'Focus',total:0,until:0,left:0,id:''},saved=true,silent=false,refuse=null,resting=null,hush=0;
  const log=M.log,ears=new Set(),told={},answers=new Map(),undos=[],times=[],drift={log:[]};let rev=40,token=0,known=false,soon=0,clock=0,count=0;
  function fresh(a){const r={id:a.id||newId(),text:a.text,mins:a.mins??30,done:false,doneAt:0,due:0,at:null,deadline:false,repeat:'',days:[],day:1,month:1,lead:a.deadline?60:0,nag:true,streak:0,spot:null,wait:'',goal:'',last:'',...a};delete r.date;r.due=r.repeat?next(r,r.last===M.date?Math.max(epoch(M.date,M.now),next(r,epoch(M.date)-1)):epoch(M.date,M.now)):a.date||a.at!=null?epoch(a.date||M.date,a.at??(a.deadline?1080:540)):0;if(!r.repeat)r.at=null;return r}
  function newId(){count=(count*1103515245+12345+(rows?.length||0))%4294967296;return(count.toString(16).padStart(8,'0')+'ab').slice(0,10)}
  const today=()=>M.date,nowT=()=>epoch(M.date,M.now);
  const order=()=>[...rows].sort((a,b)=>{const g=r=>r.done?3:ticked(r)?2:r.due?0:1;return g(a)-g(b)||(g(a)===0?a.due-b.due:0)});
  const view=r=>{const [l,kind]=left(r),on=ticked(r);return{id:r.id,text:r.text,mins:r.mins,done:on,doneAt:on?r.doneAt:0,due:r.due,date:r.due&&!r.repeat?dayIso(r.due):'',at:r.repeat?r.at:r.due?minuteOf(r.due):null,deadline:r.deadline,repeat:r.repeat,days:r.days,day:r.day,month:r.month,lead:r.lead,nag:r.nag,streak:r.streak,spot:r.spot,wait:r.wait,goal:r.goal,left:l,kind,line:line(r),...(r.plain?{plain:true}:{})}};
  const day=()=>days.day(rows,done);
  // ---- the days that have a name
  const WHO=/^(?:birthday (?:of|:) ?|bday:? )(.+)$|^(.+?)(?:['\u2019]s|['\u2019])? (?:birthday|bday)$/i,again=(iso,from)=>{for(const y of [0,1]){const d=`${+from.slice(0,4)+y}${iso.slice(4)}`,on=isDate(d)?d:d.slice(0,8)+'28';if(on>=from)return on}};
  /** Birthdays among the tasks of every year and in the calendar, each person once: date, name and, for a task, its row. */
  function births(){const out=new Map(),add=(date,text,row)=>{const m=WHO.exec(text.trim()),who=m&&(m[1]||m[2]).replace(/^[ :]+|[ :]+$/g,''),key=date.slice(5)+who?.toLowerCase();if(who&&!['happy','my'].includes(who.toLowerCase())&&!out.has(key))out.set(key,{date,name:who,row})};for(const r of rows)if(r.repeat==='yearly'&&r.due){const y=dayIso(r.due).slice(0,4);add(`${y}-${pad(r.month)}-${pad(Math.min(r.day,new Date(y,r.month,0).getDate()))}`,r.text,r)}for(const [md,name] of M.births)add('2000-'+md,name+"'s birthday");return[...out.values()]}
  /** The topic "days": holidays, birthdays and the entries of the calendar from a day on, in order. */
  function coming(from=today(),n=366){const end=plus(from,n),kind=a=>a.kind==='entry';return[...M.days.filter(a=>!kind(a)),...births().map(b=>({date:again(b.date,from),name:b.name,kind:'birthday',sure:true})),...M.days.filter(kind)].filter(a=>a.date>=from&&a.date<=end).sort((a,b)=>a.date<b.date?-1:+(a.date>b.date))}
  function sky(){const s=skyAt(M.place,today(),M.now),known=M.weather!=='none',f=WEATHER[M.weather]||WEATHER.fine,h=t=>skyAt(M.place,today(),t).sun.height;let up=null,golden=null,down=null,dark=null;for(let t=1,p=h(0);t<1440;t++){const v=h(t);if(p<-.833&&v>=-.833)up=t;if(p>=6&&v<6)golden=t;if(p>=-.833&&v<-.833)down=t;if(p>=-6&&v<-6)dark=t;p=v}
    return{known,place:M.place.name,...s,up,golden,down,dark,hours:known?Array.from({length:168},(_,n)=>{const w=f(n);return{t:epoch(today(),n*60),cloud:+w.cloud.toFixed(2),rain:+(w.rain||0).toFixed(1),snow:+(w.snow||0).toFixed(1),wind:+w.wind.toFixed(1),from:320,temp:w.temp??+(23+5*Math.sin((n-9)/24*6.283)).toFixed(1),wet:+w.wet.toFixed(2)}}):[]}}
  /** How bright a day is, from 0 to 100: things done, focus and rest together. The first hour counts for more than the fifth. */
  const light=d=>{const n=(d?.focus||0)+(d?.rest||0)/40+(d?.list?d.list.reduce((s,a)=>s+8+Math.min(480,a.mins)/5,0):(d?.done||0)*14);return n>=1?Math.max(10,Math.round(100*(1-Math.exp(-n/90)))):0};
  function year(y=+today().slice(0,4)){const first=`${y}-01-01`,n=gap(first,`${y+1}-01-01`),lights=[],did=[],focus=[],rest=[],at=iso=>gap(first,iso),of=iso=>iso===today()?{...log[iso],done:done.length,list:done}:log[iso];for(let k=0;k<n;k++){const d=of(plus(first,k)),v=light(d);lights.push(v);did.push(v&&(d.list?.length??d.done)||0);focus.push(v&&Math.floor(d.focus||0));rest.push(v&&Math.floor((d.rest||0)/60))}
    const marks=[...M.days.filter(d=>d.kind!=='entry'&&d.date.startsWith(y+'-')).map(d=>({day:at(d.date),name:d.name,kind:d.kind,sure:d.sure})),...births().map(b=>({day:at(again(b.date,first)),name:b.name,kind:'birthday',sure:true}))].sort((a,b)=>a.day-b.day);
    const past=y<+today().slice(0,4);return{year:y,left:past?0:n-1-at(today()),today:past?-1:at(today()),lights,marks,first:[...new Set([...Object.keys(log),today()])].sort().find(iso=>light(of(iso)))||today(),done:did,focus,rest}}
  function lines(d){const out=[],e=life.evening(),m=d.marks.find(a=>a.kind==='meeting'&&a.at>M.now),fit=rows.find(r=>d.list.includes(r.id)&&(!m||r.mins<=m.at-M.now));if(m)out.push({kind:'now',title:`${span(m.at-M.now)} free before ${m.title}`,sub:fit?`Good for: ${fit.text}, ${span(fit.mins)}`:'Nothing is due. This time is yours.',do:fit?{label:'Start',act:'focus.start',id:fit.id,mins:fit.mins}:null,id:fit?.id||''});if(e)out.push(e);for(const id of d.list){if(out.length>1)break;const r=rows.find(a=>a.id===id);if(id!==fit?.id&&id!==e?.id)out.push({kind:'task',title:r.text,sub:line(r),do:{label:'Done',act:'task.tick',id},id})}
    const h=M.days.find(a=>a.date>=today());if(h)out.push({kind:'holiday',title:h.name,sub:days.dayname(h.date,true),do:null,id:''});return out}
  const topics=()=>{const d=day();return{tasks:order().map(view),day:d,lines:lines(d),meetings:[[today(),M.meetings],...Object.entries(M.meets).filter(([iso])=>iso!==today())].sort((a,b)=>a[0]<b[0]?-1:1).flatMap(([iso,l])=>l.map(m=>({key:m.key,title:m.title,start:epoch(iso,m.at),end:epoch(iso,m.at+m.mins),room:m.room||'',join:!!m.join}))),days:coming(),sky:sky(),timer:{...timer},water:{...M.water},year:year(),song:{...M.song},look:M.look,...life.topics(),...home.topics(),saved:{ok:saved,say:saved?'':'Not saved. The disk may be full.'}}};

  // ---- telling
  const send=(m,ms=latency)=>{const text=JSON.stringify(m);setTimeout(()=>{if(!silent)for(const fn of [...ears])fn(JSON.parse(text))},ms)};
  function tell(){soon=0;if(!known)return;const t=topics();for(const k in t){const text=JSON.stringify(t[k]);if(told[k]!==text){told[k]=text;send({t:'topic',rev:++rev,name:k,data:t[k]})}}}
  const nudge=()=>{if(!soon)soon=setTimeout(tell,40)};
  function post(m){
    if(typeof m==='string'){drift.log.push(m);return}if(silent||!m||typeof m!=='object')return;
    if(m.t==='hello'){known=true;answers.clear();const t=topics();for(const k in t)told[k]=JSON.stringify(t[k]);return send({t:'all',v:1,rev:++rev,topics:t})}
    if(m.t!=='do')return;if(answers.has(m.n))return send(answers.get(m.n));let out;
    try{const data=act(String(m.do||''),m);out=saved?{t:'reply',n:m.n,ok:true,data}:{t:'reply',n:m.n,ok:false,error:'unsaved',say:'Not saved. The disk may be full.',data}}catch(e){if(!(e instanceof Refused))throw e;out={t:'reply',n:m.n,ok:false,error:e.code,say:e.say}}
    answers.set(m.n,out);if(answers.size>100)answers.delete(answers.keys().next().value);send(out);
  }

  // ---- doing
  const bad=(say='')=>{throw new Refused('bad',say)},refuse_=(code,say)=>{throw new Refused(code,say)},name=v=>typeof v==='string'&&/^[A-Za-z0-9]{1,40}$/.test(v),find=id=>{const r=name(id)?rows.find(a=>a.id===id):bad();if(!r)throw new Refused('gone','That one is no longer there.');return r},CHANGED='It was changed since then.';
  // Undo gives back what a command changed, and only that: what somebody did since then stays. groups: steps {text(), back()} that go back together, while each still is as the command left it.
  const shot=id=>{const n=rows.findIndex(a=>a.id===id);return{n,row:n<0?null:structuredClone(rows[n]),done:done.find(d=>d.id===id)||null}};
  function keep(ids,...groups){const u={name:'u'+(++token),was:ids.map(id=>[id,shot(id)]),groups,now:null};undos.push(u);if(undos.length>20)undos.shift();return u.name}
  const settled=()=>{for(const u of undos)if(!u.now){u.now=u.groups.map(g=>g.map(a=>a.text?.()));u.later=u.was.map(([id])=>shot(id))}},same=(a,b)=>JSON.stringify(a)===JSON.stringify(b);
  function undone(u){
    let any=u.was.length>0;for(const [n,g] of [...u.groups.entries()].reverse())if(g.every((a,j)=>!a.text||a.text()===u.now[n][j])){for(const a of [...g].reverse())a.back();any=true}if(!any)throw new Refused('gone',CHANGED);
    for(const [n,[id,was]] of [...u.was.entries()].reverse()){
      const new_=u.later[n],r=rows.find(a=>a.id===id);if(!was.row)rows=rows.filter(a=>a!==r);else if(!r){if(!new_.row)rows.splice(Math.min(was.n,rows.length),0,was.row)}else if(new_.row)for(const k of new Set([...Object.keys(was.row),...Object.keys(new_.row)]))if(same(r[k],new_.row[k])){if(k in was.row)r[k]=was.row[k];else delete r[k]}
      const here=done.find(d=>d.id===id)||null;if(!same(was.done,new_.done)&&same(new_.done,here)){done=done.filter(d=>d.id!==id);if(was.done)done.push(was.done);done.sort((a,b)=>a.at-b.at)}const back=rows.find(a=>a.id===id);if(back&&new_.row&&was.row&&ticked(was.row)!==ticked(new_.row))life.ticked(back,ticked(back));
    }
  }
  /** Other fields for a task. Its dates and the count in a row stay unless the days or the time changed, and with a new time it is open again. */
  function change(r,p,fresh_=false){
    const was={text:r.text,repeat:r.repeat,days:r.days,day:r.day,month:r.month,at:r.repeat?r.at:r.due?minuteOf(r.due):null,date:r.due&&!r.repeat?dayIso(r.due):'',deadline:r.deadline,lead:r.lead,nag:r.nag,plain:!!r.plain},q={...was,...p};if(q.deadline&&!was.deadline&&!('lead' in p))q.lead=60;
    const moved=fresh_||['repeat','days','day','at','date',...(q.repeat==='yearly'?['month']:[])].some(k=>!same(was[k],q[k])),{date,at,plain,...rest}=q;Object.assign(r,rest,{at:q.repeat?at??540:null});if(plain)r.plain=true;else delete r.plain;if('mins' in p)r.mins=p.mins;if(moved){r.due=days.first(q);Object.assign(r,{streak:0,last:'',doneAt:0,done:false});delete r.back}
  }
  /** A new task from a typed sentence. mins: a length that was chosen beside it. */
  function typed(text,id,mins){const p=read(text,today(),M.now),r=fresh({...(id?{id}:{}),text:p.text,mins:mins??p.mins??30});change(r,p,true);r.mins=mins??p.mins??30;return[r,days.said(r,text,mins??p.mins)]}
  /** Tick, or take it back, the one way for both sides. */
  function tick(r,on){if(ticked(r)===on)return;if(on){done=[...done.filter(d=>d.id!==r.id),{id:r.id,title:r.text,at:M.now,mins:r.mins}];r.doneAt=nowT();if(r.repeat){r.back=[r.due,r.streak,r.last===today()?'':r.last];r.streak++;r.last=today();r.due=next(r,Math.max(nowT(),r.due))}else{r.done=true;r.last=today()}}else{done=done.filter(d=>d.id!==r.id);r.doneAt=0;r.done=false;if(r.repeat&&r.back)[r.due,r.streak,r.last]=r.back;else{r.last='';if(r.repeat)r.due=next(r,epoch(today())-1)}delete r.back}life.ticked(r,on)}
  const undoes=steps=>keep([],steps),life=createLife(M,{coming,days,year,rows:()=>rows,done:()=>done,today,minute:()=>M.now,seconds:nowT,timer:()=>timer,clock:clockT,change,make:(text,goal)=>fresh({text,goal}),tick,day,keep,find,refuse:refuse_,follow:(...a)=>home.follow(...a),again(token){const u=undos.find(u=>u.name===token);if(u)u.now=null;return!!u}});
  const home=createHome(M,{rows:()=>rows,births,today,undo:undoes,refuse:refuse_,life,clock:clockT,span,said:text=>DO.read({text}),write:(text,plain)=>added({text},plain),task(p){const r=fresh({text:p.text});change(r,p,true);if(rows.filter(r=>!r.done).length>=200)throw new Refused('full','That is 200 open tasks. Finish or remove one first.');rows.unshift(r);return[r.id,{text:()=>same(rows.find(a=>a.id===r.id)||null,null)?'':JSON.stringify(rows.find(a=>a.id===r.id)),back(){rows=rows.filter(a=>a.id!==r.id)}}]}});
  const page=['now','habits','health','home','money','week','goals','year'],yes=v=>typeof v==='boolean',among=(...a)=>v=>a.includes(v),LOOK={level:among('auto','high','mid','low','still'),theme:among('auto','light','dark'),big:yes,weather:yes,festive:yes,opened:isDate,sky:among('','first','golden','night','snow','rain'),page:among(...page),hidden:v=>Array.isArray(v)&&v.length<=40&&v.every(a=>typeof a==='string'&&/^[a-z]{1,20}$/.test(a)),sound:v=>!!v&&typeof v==='object'&&!Array.isArray(v)&&Object.entries(v).every(([k,a])=>k==='volume'?typeof a==='number'&&a>=0&&a<=1:['music','scene'].includes(k)&&typeof a==='string'&&a.length<=60)};
  const PLAN={text:v=>typeof v==='string',date:v=>v===''||isDate(v),at:v=>v===null||whole(v,0,1439),repeat:v=>['','daily','weekdays','weekly','monthly','yearly'].includes(v),days:v=>Array.isArray(v)&&v.length<8&&v.every(d=>whole(d,0,6)),day:v=>whole(v,1,31),month:v=>whole(v,1,12),deadline:yes,lead:v=>whole(v,0,10080),nag:yes,plain:yes};
  function added(m,plain){const text=clean(m.text),{mins,date=null,at=null}=m;if(typeof m.text!=='string'||mins!=null&&!whole(mins,5,480)||(date!==null||at!==null)&&!(isDate(date)&&whole(at,0,1439)))bad();if(!text)bad('Write a few words first.');if(date&&date<today())bad('That time has gone by.');if(rows.filter(r=>!r.done).length>=200)throw new Refused('full','That is 200 open tasks. Finish or remove one first.');const [r,say]=typed(text,'',mins),undo=keep([r.id]);if(date)r.spot={date,at};if(plain)r.plain=true;rows.unshift(r);const n=date&&gap(today(),date);return{id:r.id,say:!date?say:`${n<2?['Today','Tomorrow'][n]:`${DAYS[wday(date)]} ${+date.slice(8)} ${MONTHS[date.slice(5,7)-1]}`} at ${clockT(at)}, ${span(r.mins)}`,undo}}
  const DO={
    read(m){if(typeof m.text!=='string')bad();const t=clean(m.text);if(!t)return{title:'',when:0,mins:30,say:'',date:'',at:null,repeat:'',days:[],deadline:false};const [r,say]=typed(t,'read'),v=view(r);return{title:r.text,when:r.due,mins:r.mins,say,date:v.date,at:v.at,repeat:r.repeat,days:r.days,deadline:r.deadline}},
    'task.add':m=>added(m),
    'task.tick'(m){const r=find(m.id);if(typeof m.on!=='boolean')bad();const undo=keep([r.id]);tick(r,m.on);return{undo}},
    'task.edit'(m){const r=find(m.id),p=m.plan;if(!p||typeof p!=='object'||Array.isArray(p)||!Object.keys(p).length||Object.keys(p).some(k=>!Object.hasOwn(PLAN,k)||!PLAN[k](p[k])))bad();const q={...p};if('text' in q&&!(q.text=clean(q.text,Math.max(200,[...r.text].length)))||(q.repeat??r.repeat)==='weekly'&&!(q.days??r.days).length)bad();if(q.days)q.days=[...new Set(q.days)].sort();
      const at='at' in q?q.at:r.repeat?r.at:r.due?minuteOf(r.due):null;if(!(q.repeat??r.repeat)&&at==null&&(q.date??(r.due&&!r.repeat?dayIso(r.due):''))===today())q.at=days.still(M.now,q.deadline??r.deadline?1080:540);
      const undo=keep([r.id]);change(r,q);return{say:days.whole(r),undo}},
    'task.place'(m){const r=find(m.id);if(m.date!==null&&(!isDate(m.date)||!whole(m.at,0,1439)))bad();if(m.date&&m.date<today())bad('That time has gone by.');const undo=keep([r.id]);r.spot=m.date===null?null:{date:m.date,at:m.at};r.wait='';return{undo,moved:m.date===today()&&days.stand(rows,today(),M.now).place[r.id]!==m.at}},
    'task.mins'(m){const r=find(m.id);if(!whole(m.mins,5,480))bad();const undo=keep([r.id]);r.mins=m.mins;return{undo}},
    'task.wait'(m){if(!Array.isArray(m.ids)||!m.ids.length||!isDate(m.until)||m.until<=today())bad();const all=m.ids.map(find),undo=keep(m.ids);for(const r of all){r.wait=m.until;if(r.spot&&r.spot.date<m.until)r.spot=null}return{undo}},
    'task.remove'(m){const r=find(m.id),undo=keep([r.id]);rows=rows.filter(a=>a!==r);return{undo}},
    undo(m){if(typeof m.token!=='string')bad();const n=undos.findIndex(u=>u.name===m.token);if(n<0)throw new Refused('gone','That is too long ago to take back.');undone(undos.splice(n,1)[0]);return{}},
    water(m){if(m.by!==1&&m.by!==-1)bad();M.water.now=Math.max(0,M.water.now+m.by);return{now:M.water.now}},
    'focus.start'(m){if(m.id)find(m.id);if(!whole(m.mins,1,180))bad();timer={label:'Focus',total:m.mins*60,until:nowT()+m.mins*60,left:m.mins*60,id:m.id||''};return{until:timer.until}},
    'focus.stop'(){timer={label:'Focus',total:0,until:0,left:0,id:''};return{}},
    'rest.begin'(m){if(typeof m.session!=='string'||!m.session||m.session.length>40||!whole(m.seconds,30,3600))bad();resting=m.session;return{}},
    'rest.end'(m){if(typeof m.seconds!=='number'||m.seconds<0||m.seconds>3600)bad();resting=null;const d=log[today()]??={done:0,focus:0,rest:0,line:''};d.rest+=Math.round(m.seconds);return{}},
    'meeting.join'(m){if(typeof m.key!=='string'||!m.key||m.key.length>40)bad();const a=[...M.meetings,...Object.values(M.meets).flat()].find(a=>a.key===m.key);if(!a)throw new Refused('gone','That meeting is no longer there.');if(!a.join)bad();return{}},
    'media.pause'(){M.song.playing=false;return{}},
    'look.set'({t,n,do:_,...m}){const l=M.look;for(const k in m)if(m[k]===undefined)delete m[k];if(!Object.keys(m).length||Object.keys(m).some(k=>!Object.hasOwn(LOOK,k)||!LOOK[k](m[k])))bad();Object.assign(l,m,m.sound?{sound:{...l.sound,...m.sound}}:{});if(m.hidden)l.hidden=[...new Set(m.hidden)];return{}},
    'task.window'(m){if(m.id)find(m.id);return{}},
    'day.line'(m){if(!isDate(m.date)||m.date>today()||typeof m.text!=='string')bad();(log[m.date]??={done:0,focus:0,rest:0,line:''}).line=clean(m.text);return{}},
    ...life.DO,...home.DO,
  };
  function act(what,m={}){
    drift.log.push({do:what,...m});const t=Date.now();while(times.length&&t-times[0]>1e4)times.shift();times.push(t);if(times.length>200)throw new Refused('busy','That was a lot at once. Please wait a moment.');
    if(refuse){const [code,say]=refuse;refuse=null;throw new Refused(code,say)}if(!Object.hasOwn(DO,what))throw new Refused('unknown');const out=DO[what](m);settled();nudge();return out;
  }
  const roll=()=>{for(const r of rows)days.roll(r)};
  function midnight(){life.midnight();const old=today(),d=log[old]??={done:0,focus:0,rest:0,line:''};d.done=done.length;d.list=done;M.meets[old]=M.meetings;M.date=plus(old,1);M.now=0;done=[];M.water.now=log[M.date]?.water||0;M.meetings=M.meets[M.date]||[];roll();nudge()}
  /** The hand of the test, or of somebody using the notch. */
  Object.assign(drift,{
    now:nowT,topics,act,model:()=>M,resting:()=>resting,
    tick:(id,on=true)=>act('task.tick',{id,on}),add:(text,more={})=>act('task.add',{text,...more}),remove:id=>act('task.remove',{id}),place:(id,at,date=today())=>act('task.place',{id,date,at}),water:by=>act('water',{by}),
    track:(id,value,date=today())=>act('track.set',{id,date,value}),more:(id,by=1)=>act('track.add',{id,by}),goal:(id,step,on=true)=>act('goal.step',{id,step,done:on}),journal:(text,date=today())=>act('journal.set',{date,text}),
    at(min){M.now=min;roll();nudge()},pass(min){for(let n=M.now+min;;n-=1440){if(n<1440){M.now=n;break}midnight()}roll();nudge()},midnight,
    meeting(m){M.meetings.push({key:'m:'+newId().slice(0,4),mins:30,join:true,...m});nudge()},weather(w){M.weather=w;nudge()},song(s){Object.assign(M.song,s);nudge()},look(l){Object.assign(M.look,l);nudge()},
    unsaved(on=true){saved=!on;nudge()},silent(on=true){silent=on},refuse(code='bad',say='Drift refused this for the test.'){refuse=[code,say]},
    /** Somebody in the notch came for one thing: open({view:'health',id:'sleep'}). */
    open:m=>send({t:'open',...m}),
    stop(){clearTimeout(soon);clearInterval(clock)},
  });
  if(run){let sec=0;clock=setInterval(()=>{if(++sec%60===0)drift.pass(1)},1000)}
  return{post,listen(fn){ears.add(fn);return()=>ears.delete(fn)},drift};
}
