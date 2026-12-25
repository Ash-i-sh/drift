// The example life of the demo, made to fit the day and the hour somebody visits: what lies behind this minute is mostly done, what lies ahead is open.
//   createFake(example(new Date()))
// The people, the things at home, the goals and the books come from planner/test/fixture.js, which stands on one day in December. What there is
// tied to that day is moved here, and what depends on the month, the weekday or the hour is made anew. Everything in it is invented.
import {fixture,DATE} from './drift/fixture.js';
import {dateOf,gap,isoOf,pad,plus,wday} from './drift/fakelife.js';
import HOLIDAYS from './drift/holidays.js';

const seeded=r=>()=>(r=(r*1103515245+12345)%2147483648)/2147483648;
/** This minute of a day in seconds since 1970, by the clock of the visitor. */
const secs=(iso,min=0)=>{const d=dateOf(iso);d.setMinutes(min);return Math.round(d.getTime()/1000)};
/** A day of a month, or its last day when the month is shorter. The month may be 0 or 13. */
const on=(y,m,d)=>{const a=new Date(y,m-1,1),n=new Date(a.getFullYear(),a.getMonth()+1,0).getDate();return`${a.getFullYear()}-${pad(a.getMonth()+1)}-${pad(Math.min(d,n))}`};
const asked=(t,iso)=>t.repeat==='daily'||(t.repeat==='weekdays'?wday(iso)<5:t.repeat==='weekly'&&t.days.includes(wday(iso)));

// ---- the days with a name. Drift knows some years for sure; before and after them only the days that never move.
const FIXED=[['01-01',"New Year's Day"],['01-26','Republic Day'],['05-01','May Day'],['08-15','Independence Day'],['10-02','Gandhi Jayanti'],['12-25','Christmas']];
const named=date=>{const y=+date.slice(0,4);return[y-1,y,y+1].flatMap(y=>HOLIDAYS[y]||FIXED.map(([md,name])=>[`${y}-${md}`,name,1])).map(([date,name,sure])=>({date,name,kind:'holiday',sure:!!sure}))};

// ---- the year behind this day
const BACK=430,AWAY=[205,219];   // Two weeks away, some months ago.
/** How much was done on each day: work days fuller than weekends, a little more of it as time goes on. */
function behind(date){
  const out={},r=seeded(7);
  for(let n=BACK;n>0;n--){
    const iso=plus(date,-n),end=wday(iso)>4,a=r(),b=r(),c=r(),lift=1.2-.5*n/BACK,wave=.82+.24*Math.sin(n/23)+.1*Math.sin(n/6.1);if(n>AWAY[0]&&n<AWAY[1]||a<.05)continue;
    out[iso]={done:Math.round((end?a*3:1+a*6)*lift*wave),focus:Math.round((end?b*b*50:20+b*150)*lift*wave/5)*5,rest:c>.6?Math.round(c*10)*60:0,line:'',water:3+Math.floor(r()*6)};
  }
  return out;
}
/** Small things written down, from before the sixty days the fixture has. */
function earlier(track,date){
  const r=seeded(11);
  for(let n=BACK;n>59;n--){
    const iso=plus(date,-n),end=wday(iso)>4,away=n>AWAY[0]&&n<AWAY[1],a={},tide=Math.sin(n/29)+.5*Math.sin(n/11+2);
    if(r()>.08)a.sleep=[-15*Math.round(r()*5),(end||away?435:365)+15*Math.round(r()*5)];if(r()>.12)a.mood=Math.max(1,Math.min(5,Math.round(3.1+tide*.8+(end?.5:0)+(away?.9:0)+(r()-.5)*1.8)));
    if(r()>.18)a.energy=Math.max(1,Math.min(5,Math.round(2.8+tide*.5+(away?1:0)+(r()-.5)*2)));if(r()>.32)a.reading=5*(1+Math.round(r()*5));if(r()>.42)a.movement=10*(1+Math.round(r()*4));
    if(r()>.14)a.medicine=[7,7,7,3,5,1][Math.floor(r()*6)];if(r()>.55)a.t4c01b7=1+Math.round(r());if(n%28>13&&n%28<17)a.cycle=1;if([97,163,281].includes(n))a.without=1;track[iso]=a;
  }
}
const PAGES={12:'Soup for five, and nobody left early.',21:'The bus was late, so I read. It was the best part of the day.',37:'Tara built a bridge from forty spoons. It holds a cup.',44:'Two hours with the papers. The folder is thinner now.',58:'Kabir called from Pune. We talked until the tea was cold.',73:'Walked home the long way.',90:'The curry leaf has three new leaves.',111:'Too much noise today. The evening was better.',128:'Finished the shelf. One side is lower, and nobody sees it.',149:'Amma sent the recipe, with a pressed flower in the envelope.',170:'Rain on the roof all night, and I slept through it.',186:'First lesson with the new teacher. My fingers hurt.',207:'The sea, and nothing else to do.',212:'Swam to the yellow buoy and back.',216:'Last evening here. We counted boats.',233:'Back at the desk. It looks smaller.',261:'A letter from Ruth, four pages long.',288:'Ran out of flour, made pancakes from oats.',311:'The lights went out for an hour. We told stories.',339:'Quiet. I like quiet.',428:'A new notebook. The first page is always the hardest.'};

// ---- today, by the hour
/** When the habits have their time. The ones of the evening are what somebody can still press for most of the day. */
const HOUR={'07aa41be90':400,'9f21d07c3e':420,'51be77a0c4':455,'88d4e61b7a':480,'2c5b7710fe':530,'c3d81f6e02':1035,'6d0e94ab31':1070,'17d6c02e9b':1110,'e7145b0c88':1230,'ab41c7702d':1275,'4be0c1a27d':1290,'e0c9912f5b':1320},LEFT=['e0c9912f5b'];
/** Changes to the tasks of the fixture: with done, it is ticked at that minute. */
const TASK={'4f0c2a91be':{spot:750,done:797},'b2a6640f1d':{spot:615,done:648},'0b77d1c9e2':{at:1215,done:1226},'66b1f0a9cd':{done:938},'5d3a90be17':{text:'Call Meera about her birthday'}};
const MORE=[['demo0000a1','Groceries for the week',45,1,1050],['demo0000a2','Haircut',30,2,690],['demo0000a3','Tax papers in order',60,4,1080,true],['demo0000a4','Fix the lamp on the bike',25,5,1020]];
const WORK=[['team','Team call',570,30,true],['kavya','Interview with Kavya',660,60,true],['design','Design review',840,60,true],['daniel','One to one with Daniel',990,30,true],['concert','School concert',1110,80,false]],FREE=[['market','Market with Anita',600,60,false],['match','Football with Tara',960,75,false],['asha','Dinner with Asha',1170,90,false]];
/** Weekends, Christmas and New Year have no calls. */
const off=iso=>wday(iso)>4||['12-25','01-01'].includes(iso.slice(5));
const meet=(iso,[key,title,at,mins,join])=>({key:`m:${key}${iso.slice(5).replace('-','')}`,title,at,mins,join});
/** The calls of the working days around this one, and those the fixture has, which move on to a working day. */
function meetings(m,date){
  const out={},add=(iso,a)=>{const l=out[iso]??=[];if(l.every(b=>a.at>=b.at+b.mins||a.at+a.mins<=b.at))l.push(a)};
  for(const [iso,l] of Object.entries(m.meets))for(const a of l){let day=iso;while(a.join&&off(day))day=plus(day,1);add(day,a)};
  for(let n=-28;n<=28;n++){const iso=plus(date,n),d=wday(iso);if(!n||off(iso))continue;add(iso,meet(iso,WORK[0]));if(d===1||d===3)add(iso,meet(iso,WORK[2]));if(d===3)add(iso,meet(iso,WORK[3]))}
  m.meets=out;m.meetings=(off(date)?FREE:WORK).map(a=>meet(date,a));
}
function today(m,date,min){
  const done=[],tick=(t,at)=>{done.push([t.id,t.text,at,t.mins??30]);Object.assign(t,{done:!t.repeat,last:date,doneAt:secs(date,at)})},shift=gap(DATE,date);
  for(const t of m.tasks){
    if(t.repeat){
      const at=t.at=HOUR[t.id]??t.at??540,end=at+t.mins,was=(m.did[t.id]||[]).filter(a=>a!==date),run=(t.streak||0)-(m.did[t.id]?.includes(date)?1:0),up=asked(t,date)&&end<=min&&!LEFT.includes(t.id);
      m.did[t.id]=up?[date,...was]:was;t.streak=run+up;t.last='';t.doneAt=0;if(up)tick(t,end);continue;
    }
    if(t.date)t.date=plus(t.date,shift);if(t.spot)t.spot.date=plus(t.spot.date,shift);const {spot,done:when,...more}=TASK[t.id]||{};Object.assign(t,more);if(spot!=null)t.spot={date,at:spot};if(when<=min)tick(t,when);
  }
  // Two small things from the morning: before breakfast they are still to do.
  for(const [id,text,at,mins] of m.done.filter(a=>!m.tasks.some(t=>t.id===a[0]))){const t={id,text,mins};if(at<=min)tick(t,at);else Object.assign(t,{date,at});m.tasks.push(t)}
  for(const [id,text,mins,n,at,deadline=false] of MORE)m.tasks.push({id,text,mins,date:plus(date,n),at,deadline});
  m.done=done.sort((a,b)=>a[2]-b[2]);
  // What was written down so far.
  const a=m.track[date]??={},from=(at,...keys)=>{if(min<at)for(const k of keys)delete a[k]};from(420,'sleep');from(480,'mood','energy');from(450,'movement');from(462,'medicine');from(540,'reading');from(615,'t4c01b7');if(min<470)delete m.pages[date];
  m.water.now=Math.max(0,Math.min(m.water.goal-1,Math.floor((min-360)/125)));m.log[date]={done:0,focus:min<720?0:min<960?50:75,rest:min<480?0:240,line:''};
}

// ---- the months and the money: written by the day of the month, with the bills on their own days
const LATE=[[24,260,'food','Sweets for the neighbours'],[25,540,'fun','Lunch by the lake'],[26,120,'travel','Metro'],[27,1240,'food','Groceries for the week'],[28,350,'home','Bulbs and a new plug'],[29,420,'health','Eye drops and vitamins'],[30,150,'food','Filter coffee and idli'],[31,300,'fun','Board games with friends']];
function money(m,date,min){
  const [y,mo,today]=date.split('-').map(Number),bills=m.home.items.filter(a=>a.kind==='bill'&&a.rhythm.type==='month'),spends=[];
  for(const b of bills){const a=on(y,mo,b.rhythm.day);[b.last,b.next]=a>=date?[on(y,mo-1,b.rhythm.day),a]:[a,on(y,mo+1,b.rhythm.day)];if(b.last>=on(y,mo,1)&&b.amount)spends.push({id:'x'+b.id,date:b.last,amount:b.amount,kind:'bills',text:b.name})}
  let k=0;for(const [day,amount,kind,text] of [...m.money.spends.filter(a=>a.kind!=='bills').map(a=>[+a.date.slice(8),a.amount,a.kind,a.text]),...LATE])if(day<today||day===today&&min>=[560,820][k++])spends.push({id:'x'+pad(spends.length+1),date:on(y,mo,day),amount,kind,text});
  m.money.spends=spends.sort((a,b)=>a.date<b.date?-1:+(a.date>b.date));m.money.budgets={[on(y,mo-5,1).slice(0,7)]:40000,[on(y,mo-2,1).slice(0,7)]:42000};m.money.jars.forEach((j,n)=>{if(j.by)j.by=on(y,mo+3*(n+1),31)});
  for(const iso in m.track)delete m.track[iso].money;const put=(iso,v)=>{const a=m.track[iso]??={};a.money=(a.money||0)+v},r=seeded(5);for(const s of spends)put(s.date,s.amount);
  [38420,41150,36900,43780,39640].forEach((sum,n)=>{const at=d=>on(y,mo-5+n,d);let left=sum;for(const b of bills)if(b.amount){put(at(b.rhythm.day),b.amount);left-=b.amount}for(let d=2;d<28&&left>0;d+=1+Math.round(r()*1.4)){const v=Math.min(left,10*Math.round(20+r()*190));put(at(d),v);left-=v}if(left>0)put(at(28),left)});
}

/** The whole model for createFake, at the first minute of the day. Afterwards tell it the time: fake.drift.at(minute). */
export function example(now=new Date(),{clock24=true}={}){
  const date=isoOf(now),min=now.getHours()*60+now.getMinutes(),shift=gap(DATE,date),moved=iso=>iso?plus(iso,shift):iso,md=n=>plus(date,n).slice(5);
  const m=fixture('full',{habits:true,date,now:0,log:behind(date),days:named(date),births:[[md(4),'Meera'],[md(27),'Appa'],[md(81),'Asha'],[md(191),'Daniel']]});
  const far=s=>{const d=new Date(s*1000);d.setDate(d.getDate()+shift);return Math.round(d.getTime()/1000)};
  for(const g of m.goals){g.made=moved(g.made);g.date=moved(g.date);for(const s of g.steps)if(s.done)s.done=far(s.done)}
  for(const t of m.trackers)t.since=moved(t.since);for(const a of m.home.items)a.made=moved(a.made);for(const b of m.books.list)if(b.state==='done'){b.began=moved(b.began);b.ended=moved(b.ended)}
  earlier(m.track,date);const r=seeded(3),often={'4be0c1a27d':.86,'07aa41be90':.7,'51be77a0c4':.95,'9f21d07c3e':.74,'c3d81f6e02':.6,'e0c9912f5b':.42,'e7145b0c88':.66};
  for(const t of m.tasks)if(t.repeat)for(let n=60;n<(often[t.id]?400:190);n++){const iso=plus(date,-n);if(asked(t,iso)&&!(n>AWAY[0]&&n<AWAY[1])&&r()<(often[t.id]||.6))(m.did[t.id]??=[]).push(iso)}
  for(const n in PAGES)m.pages[plus(date,-n)]=PAGES[n];
  meetings(m,date);today(m,date,min);money(m,date,min);Object.assign(m.look,{opened:plus(date,-1),clock24});return m;
}
