// What the page shows: Drift's topics, with the wishes laid over them that Drift has not answered yet.
import {clamp,mix} from './springs.js';
const same=(a,b)=>a===b||JSON.stringify(a)===JSON.stringify(b);
/** createState(link) -> get, on(fn(topics, names)), wish(do, args, patch(topics)), onRefused, now, minute. */
export function createState(link,{grace=400,clock=()=>Date.now()/1000,report=e=>console.error(e)}={}){
  let shown={},wishes=[],heard={at:0,date:'',now:0};let base={};const ears=new Set(),nos=new Set();
  const each=(set,...a)=>{for(const fn of [...set])try{fn(...a)}catch(e){report(e)}};
  /** Everything Drift says, then every open wish on a copy, in the order they were made. */
  function lay(){
    const out={...base};
    for(const w of wishes){
      const got={},draft=Object.defineProperties({},Object.fromEntries(Object.keys(out).map(k=>[k,{enumerable:true,get:()=>k in got?got[k]:got[k]=structuredClone(out[k]),set:v=>{got[k]=v}}])));
      try{w.patch(draft)}catch{continue}   // The row it was about is gone.
      for(const k in got){w.names.add(k);if(!w.seen.has(k))out[k]=got[k]}
    }
    return out;
  }
  function tell(){const next=lay(),names=Object.keys(next).filter(k=>!same(next[k],shown[k]));if(!names.length)return;shown={...shown,...Object.fromEntries(names.map(k=>[k,next[k]]))};each(ears,shown,names)}
  const drop=w=>{const n=wishes.indexOf(w);if(n>=0){wishes.splice(n,1);tell()}};
  link.on('*',(data,name)=>{
    base=link.all();if(name==='day'&&(data.now!==heard.now||data.date!==heard.date))heard={at:clock(),date:data.date,now:data.now};
    for(const w of [...wishes])if(w.answered){w.seen.add(name);if([...w.names].every(k=>w.seen.has(k))){clearTimeout(w.timer);wishes=wishes.filter(a=>a!==w)}}
    tell();   // link.all() already holds everything of this message, so the first load comes in one piece.
  });
  const midnight=iso=>{const [y,m,d]=(iso||'1970-01-01').split('-').map(Number);return new Date(y,m-1,d).getTime()/1000};
  return{
    get:()=>shown,
    /** fn now, when there is something, and after every change, with the names of the topics that really changed. */
    on(fn){ears.add(fn);if(Object.keys(shown).length)try{fn(shown,Object.keys(shown))}catch(e){report(e)}return()=>ears.delete(fn)},
    /** Shows the change at once, asks Drift, and takes it back when Drift says no. patch(topics) changes the copy it is given; it may run again. */
    wish(what,args,patch=()=>{}){
      const w={patch,names:new Set(),seen:new Set(),answered:false,timer:0};wishes.push(w);tell();
      const p=link.call(what,args).catch(e=>{if(e?.error==='unsaved')return e.data||{};throw e}).then(data=>{w.answered=true;if(!w.names.size)drop(w);else{w.timer=setTimeout(()=>drop(w),grace);w.timer.unref?.()}return data},e=>{drop(w);each(nos,e,what,args);throw e});
      p.catch(()=>{});return p;   // Whoever only wants the picture need not listen: main.js says Drift's sentence.
    },
    onRefused(fn){nos.add(fn);return()=>nos.delete(fn)},
    /** Drift's minute of the day, with the part of the minute that has gone by. */
    minute(){const d=shown.day;if(!d)return 0;const t=new Date(clock()*1000),real=t.getHours()*60+t.getMinutes()+t.getSeconds()/60;return Math.abs(real-d.now)<1.6?real:d.now+Math.min(1,(clock()-heard.at)/60)},
    /** Seconds since 1970 as Drift sees them, for meetings, timers and the sky. */
    now(){const d=shown.day;return d?midnight(d.date)+this.minute()*60:clock()},
  };
}
/** What could wait until tomorrow, the longest first. Never a meeting, never something due today or late, nor what comes back by itself.
    Ticked in advance, but not what is due tomorrow. The same rule as lighter() in app/year.py. */
export function couldWait(t){
  const today=t.day?.date||'',by=new Map((t.tasks||[]).map(a=>[a.id,a])),next=new Date(+new Date(today+'T12:00')+864e5),tomorrow=today&&`${next.getFullYear()}-${String(next.getMonth()+1).padStart(2,'0')}-${String(next.getDate()).padStart(2,'0')}`;
  return(t.day?.list||[]).map(id=>by.get(id)).filter(a=>a&&!a.done&&!a.repeat&&!(a.due&&a.date<=today)).map(a=>({id:a.id,title:a.text,mins:a.mins,on:!a.due||a.date>tomorrow})).sort((a,b)=>b.mins-a.mins);
}
/** Whether something of this length can stand at this minute, as fits() in app/year.py: {ok, free}. id: the thing itself, which is not in its own way. */
export function fitsAt(day,at,mins,id=''){
  const busy=day.marks.filter(m=>m.kind!=='done'&&m.id!==id).map(m=>[m.at,m.at+m.mins]),free=busy.some(([a,b])=>a<=at&&at<b)?0:Math.min(1440,...busy.filter(([a])=>a>at).map(([a])=>a))-at;return{ok:free>=mins,free:Math.max(0,free)};
}
/** The sky topic at one moment, as valley.sky wants it. Without a forecast: quiet and partly cloudy, never invented rain. */
export function skyNow(sky,now){
  const sun=sky?.sun||{height:20,compass:180},moon=sky?.moon||{height:-30,compass:0,lit:0,growing:true},h=sky?.known&&sky.hours||[],calm={sun,moon,cloud:.35,rain:0,snow:0,fog:.15,wet:.5,wind:{speed:2.2,from:290}};
  let b=h.findIndex(a=>a.t>now);if(!h.length||now>h.at(-1).t+5400||now<h[0].t-5400)return calm;
  if(b<0)b=h.length-1;const a=h[Math.max(0,b-1)],c=h[b],u=c.t>a.t?clamp((now-a.t)/(c.t-a.t)):0,m=k=>mix(+a[k]||0,+c[k]||0,u),turn=((c.from-a.from+540)%360)-180,wet=m('wet'),wind=m('wind'),n=x=>Math.round(clamp(x)*1000)/1000;
  // Rain and snow come in millimetres and centimetres an hour. The eye sees the difference between little and some, not between much and more.
  return{sun,moon,cloud:n(m('cloud')),rain:n(1-Math.exp(-m('rain')/2.5)),snow:n(1-Math.exp(-m('snow')/1.2)),fog:n((wet-.6)*1.6*clamp(1.2-wind/6)*(sun.height<12?1:.45)),wet:n(wet),wind:{speed:Math.round(wind*100)/100,from:((a.from+turn*u)%360+360)%360}};
}
