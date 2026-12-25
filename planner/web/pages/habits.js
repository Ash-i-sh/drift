// Habits: the meadow near by, among the kites, and below it a card for every habit with its last four weeks on two strings.
import {el,button,card,tick,rows,empty} from '../ui.js';
import {W} from '../words.js';
import {taskSheet} from '../task.js';
import {flip,newHabit,kiteColour} from '../habit.js';
import {KITES} from '../kites.js';
import {skyNow} from '../state.js';
import {pennants} from '../objects/pennants.js';
const DAYS=28,PAPER=['#d8ccb6','#fbf5e8','diamond'],put=(e,t)=>{t=String(t??'');if(e.textContent!==t)e.textContent=t},low=s=>s.charAt(0).toLowerCase()+s.slice(1),weekday=iso=>(new Date(iso+'T12:00').getDay()+6)%7;
const ishabit=a=>['daily','weekdays','weekly'].includes(a.repeat)&&!a.plain,asks=(r,iso)=>r.repeat==='daily'||(r.repeat==='weekdays'?weekday(iso)<5:(r.days||[]).includes(weekday(iso)));
/** The last 28 days of a habit, today last: 'done', 'open' (due, not done), 'rest' (not due), 'none' (before it began), 'some' (due, and nobody can say).
    run: how many in a row, seen: [done, looked at] from "life", told: the days Drift names in "week.read", or null while it has not answered. */
export function fourWeeks({row,today,done=false,run=0,seen=null,told=null}){
  const date=Array.from({length:DAYS},(_,n)=>W.plus(today,n-DAYS+1)),out=date.map(d=>told?.has(d)?'done':asks(row,d)?'open':'rest'),due=[];out[DAYS-1]=done?'done':asks(row,today)?'open':'rest';
  for(let n=DAYS-2;n>=0;n--)if(asks(row,date[n]))due.push(n);
  const most=row.repeat==='daily'?28:12,on=+done,streak=Math.max(0,run-on),looked=seen?Math.max(0,seen[1]-on):0,did=seen?Math.max(0,seen[0]-on):streak,whole=seen&&seen[1]>=most;
  for(const n of due.slice(0,streak))out[n]='done';
  const began=out.indexOf('done'),first=seen?whole?0:due[looked-1]??DAYS-1:told&&![...told].some(d=>d<date[0])?began<0?DAYS-1:began:0,known=due.filter((n,j)=>j<looked&&out[n]==='done').length;
  // Without the names of the days only the run is certain, and that the day before it was not done.
  const beyond=Math.max(0,looked-due.length),left=did-known;
  if(!told||seen&&left>beyond){const free=due.slice(streak+(streak<looked||!seen?1:0),seen?looked:0).filter(n=>out[n]==='open');if(left>0)for(const n of free)out[n]=left>=free.length+beyond?'done':'some';if(!seen||whole)for(const n of due.slice(seen?looked:streak+1))if(out[n]==='open')out[n]='some'}
  for(let n=0;n<Math.min(first,DAYS-1);n++)if(out[n]!=='done')out[n]='none';return out;
}
/** The longest stretch among these days. Days that are not due do not end it, and today is still open. */
export function longest(days){let best=0,n=0;days.forEach((d,j)=>{if(d==='done')best=Math.max(best,++n);else if(d!=='rest'&&j<days.length-1)n=0});return best}
/** Every day, Weekdays, Mondays and Thursdays at 18:30 */
export function often(r){const n=[...(r.days||[])].sort(),d=n.map(j=>n.length>2?W.weekdays[(j+1)%7].slice(0,3):W.weekdays[(j+1)%7]+'s');return(r.repeat==='daily'?'Every day':r.repeat==='weekdays'?'Weekdays':d.length>1?d.slice(0,-1).join(', ')+' and '+d.at(-1):d[0]||'Every week')+(r.at==null?'':` at ${W.clock(r.at)}`)}
/** The weather over the meadow in a few words, or nothing when it is not the real one. */
export function outside(sky,now,look={}){
  if(!sky?.known||look.weather===false)return'';const s=skyNow(sky,now),night=(s.sun?.height??9)<-4,v=s.wind.speed,over=s.snow>.03?'It is snowing':s.rain>.25?'It is raining':s.rain>.03?'A little rain':s.fog>.45?'Fog':s.cloud>.8?'A grey sky':s.cloud>.45?night?'Some clouds':'Sun and clouds':s.cloud>.12?'A few clouds':night?'A clear night':'A clear sky';
  return`${over}${sky.place?` over ${sky.place.split(',')[0]}`:''}, ${v<1.5?'hardly any wind':v<5.5?'a light wind':v<10?'a fresh wind':'a strong wind'}`;
}
export function create(root,ctx){
  const {state,stage,scene}=ctx,get=()=>state.get(),today=()=>get().day.date;let off=[],told=null,asked=0,hover=-1,shown=false;
  /** All of them: the eight with a kite in the meadow as Drift tells them, then the others from the tasks. */
  function all(){const t=get(),l=t.life?.habits||[],eight=new Set(l.map(a=>a.id)),by=new Map(t.tasks.map(a=>[a.id,a])),d=today();
    return[...l.filter(a=>by.has(a.id)).map(a=>({...a,row_:by.get(a.id)})),...t.tasks.filter(a=>ishabit(a)&&!eight.has(a.id)).map(a=>({id:a.id,text:a.text,done:a.done,due:a.done||asks(a,d),row:a.streak||0,seen:null,say:'',row_:a}))].map((a,n)=>{const r=a.row_,days=fourWeeks({row:r,today:d,done:a.done,run:a.row||0,seen:a.seen,told:told&&(told.get(a.id)||new Set)});return{...a,n,days,best:Math.max(a.row||0,longest(days))}})}
  const unit=(a,n)=>a.row_.repeat==='daily'?W.days(n):n===1?'once':`${n} times`;
  /** What the card says under the name. */
  function words(a){if(a.say&&(a.due||a.done))return a.say;if(!a.due&&!a.done){let k=1;while(k<8&&!asks(a.row_,W.plus(today(),k)))k++;return a.next||k<8?`Next ${W.near(a.next||W.plus(today(),k),today())}`:'Rests today'}if(a.row>1)return`${unit(a,a.row)} in a row`;const d=a.days.filter(x=>x==='done'||x==='open'),n=d.filter(x=>x==='done').length;return!n?'Still open today':d.length>3?`${n} of the last ${d.length} ${a.row_.repeat==='daily'?'days':'times'}`:['Once','Twice','Three times'][n-1]+' so far'}
  const edit=a=>{const row=get().tasks.find(t=>t.id===a.id);if(row)taskSheet(ctx,row)};
  // ---- the meadow, near by
  const hero=card({cls:'hero',label:'Your kites'}),hello=el('div','hello'),h1=el('h1','','Habits'),say=el('p'),air=el('p','air');hello.append(h1,say,air);hero.root.append(hello);root.append(hero.root);
  const at=e=>{const b=hero.root.getBoundingClientRect();return[(e.clientX-b.x)/b.width,(e.clientY-b.y)/b.height]},over=n=>{const l=get().life?.habits||[];if(n>=l.length)n=-1;if(n===hover)return;hover=n;scene.hot(n);hero.root.style.cursor=n<0?'':'pointer';greet()};
  hero.root.addEventListener('pointermove',e=>{const [x,y]=at(e);scene.point(x,y,true);over(scene.hit(x,y))});hero.root.addEventListener('pointerleave',()=>{scene.point(0,0,false);over(-1)});
  hero.root.addEventListener('click',e=>{const a=get().life?.habits?.[scene.hit(...at(e))];if(a)flip(ctx,a,!a.done)});
  const light=l=>{hero.root.style.setProperty('--hi',l.hour>17||l.hour<6.1?'#ffffff':'#0f2836');hero.root.toggleAttribute('data-dark',l.night)};
  /** The kites fly where no words are: beside them, or below them in a narrow window. */
  function room(){const b=hero.root.getBoundingClientRect(),w=h1.parentElement.getBoundingClientRect();if(!b.width)return null;return b.width<760?[.05,Math.min(.62,(w.bottom-b.top+14)/b.height),.95,.80]:[Math.min(.5,Math.max(.33,(w.right-b.left+34)/b.width)),.075,.985,.76]}
  function greet(){const t=get(),l=t.life?.habits||[],[up,due]=t.life?.out||[0,0],more=all().length-l.length,a=l[hover];
    put(say,a?`${a.text}. ${a.say||''}${/[.!?]$/.test(a.say||'')?'':'.'}`.replace(' .',''):!l.length?'Each one gets a kite, and it flies on the days you do it.':[!due?l.length>1?'All your kites rest today.':'Your kite rests today.':up===due?due===1?'Your kite is up.':'All your kites are up.':up?`${W.number(up)} of ${W.number(due).toLowerCase()} kites ${up===1?'is':'are'} up.`:due===1?'One kite is waiting for wind.':`${W.number(due)} kites are waiting for wind.`,more>0?`${W.number(more)} more ${more===1?'is':'are'} below.`:''].filter(Boolean).join(' '));
    const w=a?a.done?'Press the kite to take it back':'Press the kite when it is done':outside(t.sky,state.now(),ctx.look);put(air,w);air.hidden=!w}
  // ---- what the pennants mean, and a way to begin another one
  const sign=(d,name)=>{const s=el('span','sign'),v=document.createElementNS('http://www.w3.org/2000/svg','svg'),a=document.createElementNS('http://www.w3.org/2000/svg',d==='rest'?'circle':'path');v.setAttribute('viewBox','0 0 18 24');v.setAttribute('aria-hidden','true');for(const [k,x] of Object.entries(d==='rest'?{cx:9,cy:11,r:5.5}:{d:'M2 2H16L9 22Z'}))a.setAttribute(k,x);v.append(a);v.dataset.day=d;s.append(v,name);return s},bar=el('header','bar'),begin=()=>newHabit(ctx),key=el('div','key');key.append(sign('done','Done'),sign('open','Not done'),sign('rest','Day off'),sign('some','Not known'));bar.append(el('h2','','The last four weeks'),key,button('New habit',begin,{kind:'soft'}));root.append(bar);
  // ---- a card for each habit
  const none=card({cls:'paper w12 none',label:'Begin a habit'});none.body.append(empty({title:'No habits yet',say:'Read a little, walk, call home. Its pennants show the last four weeks, one for every day.',label:'Begin a habit',fn:begin}));root.append(none.root);
  const box=el('div','habits');root.append(box);
  function make(first){
    let a=first;const c=card({cls:'paper habit',title:a.text,thing:true,foot:[],more:()=>edit(a)}),done=tick(a.text,false,on=>flip(ctx,a,on)),freq=el('span','often'),best=el('span','best'),foot=el('p','under'),told_=el('p','sr'),S={kite:KITES[a.n%KITES.length],days:a.days,row:0,up:false,get night(){return ctx.isNight()}},it=pennants(S,a.n+1);it.days=a.days;foot.append(freq,best);c.body.append(told_,foot);const dots=c.root.querySelector('.dots');c.root.append(done,dots);c.root.style.setProperty('--k',kiteColour(a.n));   // The keys come to the tick first, then to what changes the habit
    c.root.addEventListener('keydown',e=>{if(e.key==='e'||e.key==='E'){e.preventDefault();edit(a)}});const spot=stage.add(c.canvas,it,{every:2});let looked=-1;
    // The line at the bottom says what the pointer is on
    const line=()=>{const n=it.hot,d=a.days[n];looked=n;if(n<0){put(freq,often(a.row_));put(best,a.best>1?`Longest ${unit(a,a.best)}`:'');return}const iso=W.plus(today(),n-DAYS+1);put(freq,n===DAYS-1?'Today':W.date(iso));put(best,d==='done'?'Done':d==='rest'?'Day off':d==='open'?n===DAYS-1?'Still open':'Not done':'Not known')};
    return{root:c.root,look(){if(it.hot!==looked)line()},gone(){spot.remove()},set(b){a=b;c.title(b.text);c.say(words(b));done.set(b.done);done.setAttribute('aria-label',b.text);dots.setAttribute('aria-label','Change '+b.text);c.root.setAttribute('aria-label',b.text);c.root.toggleAttribute('data-done',!!b.done);S.days=it.days=b.days;S.row=b.row||0;S.up=!!b.done;S.kite=KITES[b.n%KITES.length];c.root.style.setProperty('--k',kiteColour(b.n));
      const due=b.days.filter(d=>d==='done'||d==='open'||d==='some').length,n=b.days.filter(d=>d==='done').length;put(told_,b.days.includes('some')?`In the last four weeks at least ${n} of ${due} days are done.`:`In the last four weeks ${n} of ${due} days are done.`);line();spot.poke()}};
  }
  const blank={kite:PAPER,days:Array(DAYS).fill('none'),row:0,up:false,get night(){return ctx.isNight()}},another={id:'+new',make(){const c=card({cls:'paper another',title:'A new habit',say:'It gets a kite of its own',thing:true,foot:[button('Begin',begin)]});const spot=stage.add(c.canvas,pennants(blank,9),{every:2});return{root:c.root,gone(){spot.remove()}}}};
  function list(){const l=all();root.toggleAttribute('data-none',!l.length);none.root.hidden=!!l.length;bar.hidden=box.hidden=!l.length;key.lastChild.hidden=!l.some(a=>a.days.includes('some'));rows(box,l.length?[...l,another]:[],a=>a.id,a=>a===another?another.make():make(a));greet()}
  /** Which days were done stands in the weeks behind us. They are asked for when the page is opened, and on a new day.
      Of a habit without a kite nobody says when it began, so four weeks more are looked through for it. */
  async function weeks(){const mine=++asked,d=today();try{const got=await Promise.all([27,20,13,6,...(all().some(a=>!a.seen)?[34,41,48,55]:[])].map(n=>ctx.ask('week.read',{from:W.plus(d,-n)}))),by=new Map;for(const w of got)for(const x of w?.days||[])for(const m of x.marks||[])if(m.kind==='done'&&m.id){if(!by.has(m.id))by.set(m.id,new Set);by.get(m.id).add(x.date)}if(mine!==asked)return;told=by;if(shown)list()}catch{}}
  const up=now=>scene.kites((get().life?.habits||[]).map(a=>a.done).concat(Array(8).fill(false)).slice(0,8),now);
  function show(t,names,whole){
    const has=n=>whole||names.includes(n);if(whole){shown=true;hover=-1;off=[scene.on(light),stage.each(()=>{for(const r of box.rows?.values()||[])r.look?.()})];greet();scene.attach(hero.root,{view:'near',room:room()}).then(()=>{if(shown)up(true)});weeks()}
    if(has('life')||has('tasks')||has('day'))list();else if(has('sky')||has('look'))greet();if(!whole&&has('life'))up();
    if(!whole&&has('tasks')&&state.minute()<300)weeks();   // Before five in the morning a tick still belongs to the evening before.
  }
  return{show,hide(){shown=false;for(const f of off)f();off=[];scene.hot(-1);scene.detach(hero.root)},open({id}){const a=id&&all().find(a=>a.id===id);if(a){box.rows?.get(id)?.root.scrollIntoView({block:'center'});edit(a)}},newday(){if(shown)weeks();else told=null},resize(){scene.room(room())}};
}
