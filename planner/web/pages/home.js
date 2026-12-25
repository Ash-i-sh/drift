// Home: the window sill with the plants, and a card for everything else that comes back in a house. One touch does it, Undo takes it back.
import {el,button,card,rows,tick,chips,pack,icon} from '../ui.js';
import {W} from '../words.js';
import {taskSheet,ticked as crossed} from '../task.js';
import {skyNow} from '../state.js';
import {seeded,soft,TAU,PI} from '../objects/draw.js';
import {sill,fits} from '../objects/sill.js';
import {letters} from '../objects/letters.js';
import {candles} from '../objects/candles.js';
import {postcards} from '../objects/postcards.js';
import {suitcase} from '../objects/suitcase.js';
import {slate,LEDGE} from '../objects/slate.js';
const put=(e,t)=>{t=String(t??'');if(e.textContent!==t)e.textContent=t;e.hidden=!t},low=s=>s?s[0].toLowerCase()+s.slice(1):s,of=s=>/s$/i.test(s)?s+"'":s+"'s",quiet=()=>{};
/** What Drift did not take goes back into its line, before anything written since. When it was only late it leaves the line again. */
const giveBack=(line,text)=>e=>{line.value=[text,line.value].filter(Boolean).join(', ');e?.later?.then(()=>{if((line.value+', ').startsWith(text+', '))line.value=line.value.slice(text.length+2)},()=>{})};
// ---- what there is in a home, and what each of it asks for
const KIND={plant:['A plant','to water in time'],chore:['A chore','alone or in turns'],bill:['A bill','and its next day'],person:['Somebody to call','now and then'],birthday:['A birthday','every year'],trip:['A trip','with a packing list'],own:['Something else','on a day, or again and again'],list:['A list','for the shop, or anything']};
const every=(n,unit)=>`${n} ${unit}`,TIMES={plant:[[every(1,'days'),'Every day'],[every(2,'days'),'Every 2 days'],[every(3,'days'),'Every 3 days'],[every(5,'days'),'Every 5 days'],[every(1,'weeks'),'Every week'],[every(2,'weeks'),'Every 2 weeks'],['other','Another']],
  person:[[every(1,'weeks'),'Every week'],[every(2,'weeks'),'Every 2 weeks'],[every(1,'months'),'Every month'],[every(3,'months'),'Every 3 months'],['other','Another']],
  chore:[[every(1,'days'),'Every day'],[every(2,'days'),'Every 2 days'],[every(1,'weeks'),'Every week'],[every(2,'weeks'),'Every 2 weeks'],[every(1,'months'),'Every month'],['month','On a day of the month'],['once','Once'],['other','Another']],
  bill:[['month','Every month'],[every(3,'months'),'Every 3 months'],['year','Every year'],['once','Once'],['other','Another']],
  own:[['once','Once'],[every(1,'weeks'),'Every week'],[every(1,'months'),'Every month'],['month','On a day of the month'],['year','Every year'],['other','Another']]};
const ASK={plant:['What is it called?','Monty, or basil','Water it'],chore:['What is to do?','Take the bins out','How often'],bill:['What is it for?','Rent, or electricity','How often'],person:['Who?','A name','Call'],birthday:['Whose birthday?','A name',''],trip:['Where to?','A place',''],own:['What is it?','Renew the passport','How often']};
const DID={plant:'Watered',chore:'Done',own:'Done',bill:'Paid',person:'Called',birthday:'Wished',trip:'Gone'},LAST={plant:'Watered last',chore:'Done last',own:'Done last',bill:'Paid last',person:'Last call'};

export function create(root,ctx){
  const {state,stage,scene}=ctx,get=()=>state.get(),home=()=>get().home||{items:[],lists:[],say:''},all=()=>home().items||[],only=(...k)=>all().filter(a=>k.includes(a.kind)),one=id=>all().find(a=>a.id===id),today=()=>home().date||get().day.date,rowOf=a=>a.kind==='birthday'&&a.id.startsWith('task-')?get().tasks?.find(r=>r.id===a.id.slice(5)):null,doneNow=a=>a.state!=='now'&&(a.last===today()||!!rowOf(a)?.done),night={get night(){return ctx.isNight()}};let off=[];
  const cash=v=>{const u=get().money?.unit||'\u20b9',n=v.toLocaleString(u==='\u20b9'?'en-IN':'en-US',{maximumFractionDigits:2});return/[a-z]$/i.test(u)?`${n} ${u}`:u+n},secret=()=>!!(get().money?.on&&get().money.hide);

  // ---- one touch does it: water, call, pay, tick, wish. The same touch on the same day takes it back
  const act=(cmd,args,patch)=>ctx.act(cmd,args,patch);
  function done(a){
    const row=rowOf(a);if(row){cake.blow(a.id);return act('task.tick',{id:row.id,on:true},t=>{crossed(row.id,true)(t);const x=t.home.items.find(b=>b.id===a.id);if(x){x.state='fine';x.in=365}}).then(r=>ctx.undo(r.undo,`${DID.birthday}: ${a.name}`)).catch(quiet)}   // A birthday that was written down is a task of every year.
    if(a.kind==='plant')glass.pour(a.id);if(a.kind==='person')post.flip(a.id);if(a.kind==='birthday')cake.blow(a.id);
    return act('home.done',{id:a.id},t=>{const x=t.home.items.find(b=>b.id===a.id);if(x){x.state='fine';x.last=t.home.date;if(a.kind==='plant')x.dry=.04;if(a.kind==='bill')x.dry=0}}).then(r=>ctx.undo(r.undo,`${DID[a.kind]}: ${a.name}`)).catch(quiet)}
  const back=a=>act('home.done',{id:a.id,off:true},t=>{const x=t.home.items.find(b=>b.id===a.id);if(x)x.state='now'}).catch(quiet),toggle=(a,on)=>on?done(a):back(a);

  // ---- the sheets
  const minus=(iso,n,unit)=>{if(unit!=='months')return W.plus(iso,-n*(unit==='weeks'?7:1));const [y,m,d]=iso.split('-').map(Number),k=y*12+m-1-n,Y=Math.floor(k/12),M=k%12+1;return`${Y}-${String(M).padStart(2,'0')}-${String(Math.min(d,new Date(Y,M,0).getDate())).padStart(2,'0')}`};
  /** The chip that means this rhythm. */
  const chipOf=(kind,r)=>{if(r.type!=='every')return r.type;const n=r.unit==='days'&&r.n%7===0?every(r.n/7,'weeks'):every(r.n,r.unit);return TIMES[kind].some(([v])=>v===n)?n:'other'};
  const need=(v,say)=>{if(v===null||v===''||v===undefined)throw{say};return v};
  /** What somebody chose, as Drift keeps it. */
  function rhythmOf(kind,v){
    if(kind==='birthday'){need(v.day,'On which day is it?');return{type:'year',month:v.month,day:v.day}}if(kind==='trip')return{type:'once',date:need(v.date,'Which day does it begin?')};
    if(v.often==='once')return{type:'once',date:need(v.date,'Which day is it?')};if(v.often==='year'){const [,m,d]=need(v.date,'Which day is it?').split('-').map(Number);return{type:'year',month:m,day:d}}if(v.often==='month')return{type:'month',day:need(v.day,'On which day of the month?')};
    const [n,unit]=v.often==='other'?[need(v.many,'How many days, weeks or months?'),v.unit]:v.often.split(' ');return{type:'every',n:+n,unit};
  }
  /** Every kind has only the fields it needs. a: a thing that is there already, and then its note and its last time can be changed too. */
  function fields(kind,a){
    const [name,place,often]=ASK[kind],r=a?.rhythm,start=r?chipOf(kind,r):TIMES[kind]?.[kind==='plant'?2:kind==='person'?1:kind==='chore'?2:0][0],list=[{key:'name',label:name,placeholder:place,max:60,value:a?.name}];
    if(kind==='bill')list.push({key:'amount',label:'How much',type:'number',min:0,step:'any',value:a?a.amount||null:null,placeholder:'It may stay empty'});
    if(kind==='birthday')list.push({key:'day',label:'Day',type:'number',min:1,max:31,value:r?.day,placeholder:'1 to 31'},{key:'month',label:'Month',type:'chips',value:r?.month||+today().slice(5,7),options:W.monthsShort.map((m,n)=>[n+1,m])});
    else if(kind==='trip')list.push({key:'date',label:'The first day',type:'date',min:a?undefined:today(),value:r?.date});
    else{
      list.push({key:'often',label:often,type:'chips',options:TIMES[kind],value:start},{key:'many',label:'How many',type:'number',min:1,max:366,value:r?.type==='every'?r.n:null,placeholder:'10',when:v=>v.often==='other'},{key:'unit',label:'Of what',type:'chips',options:[['days','days'],['weeks','weeks'],['months','months']],value:r?.unit||'days',when:v=>v.often==='other'});
      if(kind!=='plant'&&kind!=='person')list.push({key:'day',label:'On which day of the month',type:'number',min:1,max:31,value:r?.type==='month'?r.day:1,when:v=>v.often==='month'},{key:'date',label:'On which day',type:'date',value:r?.date||(r?.type==='year'?a.next:''),when:v=>v.often==='once'||v.often==='year'});
      if(kind==='chore')list.push({key:'who',label:'Who takes turns',placeholder:'Anita, Vikram',max:200,value:a?.who?.join(', ')});
      if(!a&&(kind==='plant'||kind==='person'))list.push({key:'ago',label:LAST[kind],type:'chips',value:0,options:[[0,'Today'],kind==='plant'?[1,'Yesterday']:[3,'This week'],[-1,'Longer ago']]});
      if(!a&&kind==='bill')list.push({key:'last',label:LAST.bill,type:'date',max:today(),value:'',when:v=>/\d|other/.test(v.often)});
    }
    if(kind==='trip'){if(!a)list.push({key:'pack',label:'What to pack, one on each line',type:'long',rows:5,placeholder:'Tickets\nCharger\nSunscreen'})}else list.push({key:'at',label:'Remind me at',type:'time',value:a?.remind?a.at:null,...(a?{}:{hint:'Leave it empty when nothing should ring.'})});
    if(a){if(LAST[kind]&&a.rhythm.type!=='once')list.push({key:'last',label:LAST[kind],type:'date',max:today(),value:a.last});list.push({key:'note',label:'A note',max:200,value:a.note,placeholder:'Whatever helps you'})}return list;
  }
  const names=s=>[...new Set((s||'').split(/[,;\n]| and /).map(a=>a.trim()).filter(Boolean))].slice(0,8);
  function begin(kind){
    if(kind==='list')return another();const [title]=KIND[kind];
    ctx.sheet({title:title==='Something else'?title:title.replace(/^A /,'A new '),fields:fields(kind),save:W.add,async onSave(v){
      need(v.name,'Write a name first.');const m={kind,name:v.name,rhythm:rhythmOf(kind,v)};if(v.amount)m.amount=v.amount;if(kind==='chore'){const w=names(v.who);if(w.length)m.who=w}if(v.at!=null){m.at=v.at;m.remind=true}
      if(v.ago!==undefined){const r=m.rhythm;m.last=v.ago<0?minus(today(),r.n,r.unit):W.plus(today(),-v.ago)}if(kind==='bill'&&m.rhythm.type==='every'&&v.last)m.last=v.last;
      const pack=(v.pack||'').split('\n').map(s=>s.trim()).filter(Boolean);if(pack.length>100)throw{say:'There is room for 100 things at once.'};if(pack.length)m.pack=pack;const r=await act('home.new',m);if(kind==='plant')from=-1;trip=kind==='trip'?r.id:trip;ctx.undo(r.undo,r.say||'Kept.')}});
  }
  /** The one choice everything new begins with. */
  function fresh(){
    const grid=el('div','kinds');const s=ctx.sheet({title:'What is it?',cls:'wide',body:grid});for(const k in KIND){const b=el('button','kind','',{type:'button','data-kind':k}),c=el('canvas','','',{'aria-hidden':'true',width:192,height:144});b.append(c,el('b','',KIND[k][0]),el('small','',KIND[k][1]));b.addEventListener('click',()=>{s.close();begin(k)});grid.append(b);picture(k,c)}grid.firstChild.focus();
  }
  const about=a=>a.tip.startsWith(a.name+'. ')?a.tip.slice(a.name.length+2):a.tip;
  function change(a){
    if(!a)return;const row=rowOf(a);if(row)return taskSheet(ctx,row);if(!a.own&&a.kind==='birthday')return ctx.sheet({title:a.name,say:about(a)});
    const f=fields(a.kind,a),was=Object.fromEntries(f.map(x=>[x.key,x.value]));let body=null,s;if(a.rhythm.type!=='once'&&a.kind!=='birthday'&&a.state!=='done'){body=button('Leave it out this time',async()=>{try{const r=await act('home.skip',{id:a.id});ctx.undo(r.undo,`Left out: ${a.name}. ${r.say||''}`.trim());s.close()}catch(e){s.fail(e)}},{kind:'soft skip'})}
    s=ctx.sheet({title:a.name,say:secret()?`${a.say}.`:about(a),fields:f,body,save:W.save,remove:W.remove,async onSave(v){
      need(v.name,'Write a name first.');const m={},same=k=>String(v[k]??'')===String(was[k]??'');if(!same('name'))m.name=v.name;if(!same('note'))m.note=v.note;if(a.kind==='bill'&&!same('amount'))m.amount=v.amount||0;if(!same('who'))m.who=names(v.who);if(['often','many','unit','day','month','date'].some(k=>k in v&&!same(k)))m.rhythm=rhythmOf(a.kind,v);if('last' in v&&!same('last'))m.last=v.last;if('at' in v&&!same('at')){m.at=v.at;m.remind=v.at!=null}
      if(!Object.keys(m).length)return;const r=await act('home.change',{id:a.id,...m});ctx.undo(r.undo,r.say||`Changed: ${v.name}`)},
      async onRemove(){const r=await act('home.remove',{id:a.id});ctx.undo(r.undo,`Removed: ${a.name}`)}});
  }
  const dots=(cls,label,fn)=>{const b=button(label,e=>{e.stopPropagation();fn()},{kind:'dots '+cls,name:'more'});return b};
  /** All of one kind, when there are more than fit on their card. */
  function every_(title,list){const box=el('ol','whole');let s;rows(box,list,a=>a.id,()=>{let now;const li=el('li','row'),n=el('button','name','',{type:'button'}),w=el('span'),m=el('small');n.append(w,m);li.append(el('span'),n);n.addEventListener('click',()=>{s.close();change(now)});return{root:li,set(a){now=a;put(w,a.name);put(m,a.say)}}});s=ctx.sheet({title,body:box,cls:'wide'})}

  // ---- the window. Its words stand on the plain wall at the left, those of the plants on the wall below the board
  const hero=card({cls:'window',label:'Your window sill'}),canvas=el('canvas','','',{'aria-hidden':'true'}),hello=el('div','hello'),say=el('p'),what=el('p','what'),acts=el('div','acts'),main=button('',e=>{if(e.detail<2)first?done(first):fresh()}),more=button('Something new',fresh,{kind:'soft new'}),turn=el('div','turn'),place=el('span'),list=el('ol','plants');let first=null,shown=[],from=-1,words=[330,280],dark=null;
  const step=d=>{from=Math.max(0,from+d*room());plants();pane.poke()},prev=button('The plants before these',()=>step(-1),{kind:'round',name:'back'}),next=button('The next plants',()=>step(1),{kind:'round on',name:'back'});turn.append(prev,next,place);
  acts.append(main,more);hello.append(el('h1','','Home'),say,what,acts,turn);const seed=button('Your first plant',()=>begin('plant'),{kind:'seed'});hero.root.prepend(canvas);hero.root.append(hello,list,seed);
  const S={list:()=>shown,every:()=>only('plant'),get hour(){return scene.hour},get dark(){return ctx.isNight()},get still(){return!ctx.motion},sky:()=>ctx.look.weather===false?null:skyNow(get().sky,state.now()),get moon(){return get().sky?.moon},words:()=>words},glass=sill(S),pane=stage.add(canvas,glass),room=()=>fits(hero.root.clientWidth*zoom());
  /** With larger type the page is zoomed: a thing counts in pixels of the screen, the style sheet does not. */
  const zoom=()=>hero.root.getBoundingClientRect().width/(hero.root.offsetWidth||1)||1;
  function lay(){
    const z=zoom(),w=hero.root.clientWidth*z,h=hero.root.clientHeight*z,px=v=>v/z+'px';if(!w)return;words=[(hello.offsetLeft+hello.offsetWidth)*z,(hello.offsetTop+hello.offsetHeight)*z];const p=glass.places(w,h,shown.length);list.style.left=px(p.from);list.style.width=px(p.each*shown.length);list.style.top=px(p.y0);list.style.height=px(h-p.y0-10);list.style.setProperty('--foot',px(h-10-p.edge-24));list.style.gridTemplateColumns=`repeat(${shown.length||1},minmax(0,1fr))`;seed.hidden=!!shown.length;seed.style.left=px((p.x0+p.x1)/2);seed.style.top=px(p.edge-120)}
  const plant=()=>{const li=el('li','plant'),b=el('button','press','',{type:'button'}),box=el('span','tag'),n=el('b'),s=el('small'),d=dots('edit','Change this plant',()=>change(now));box.append(n,s);b.append(box);li.append(b,d);let now;const hot=on=>()=>{glass.hot=on?now.id:glass.hot===now.id?'':glass.hot};li.addEventListener('pointerenter',hot(true));li.addEventListener('pointerleave',hot(false));b.addEventListener('focus',hot(true));b.addEventListener('blur',hot(false));
    b.addEventListener('click',()=>done(now));li.addEventListener('contextmenu',e=>{e.preventDefault();change(now)});b.addEventListener('keydown',e=>{if(e.key==='e'||e.key==='E'){e.preventDefault();change(now)}});
    return{root:li,set(x){now=x;put(n,x.name);put(s,x.say);const c=x.state==='now';li.classList.toggle('due',c);if(c&&!s.querySelector('svg'))s.prepend(icon('water'));b.title=x.note;b.setAttribute('aria-label',`Water ${x.name}. ${x.say}`);d.setAttribute('aria-label','Change: '+x.name);d.title='Change: '+x.name}}};
  function plants(){const l=only('plant').sort((a,b)=>a.id<b.id?-1:1),n=room();if(from<0){const k=l.findIndex(a=>a.state==='now');from=k<0?0:Math.floor(k/n)*n}if(from>=l.length)from=Math.max(0,Math.floor((l.length-1)/n)*n);shown=l.slice(from,from+n);turn.hidden=l.length<=n;put(place,l.length>n?`${from+1} to ${from+shown.length} of ${l.length}`:'');prev.disabled=!from;next.disabled=from+n>=l.length;rows(list,shown,a=>a.id,plant);lay()}
  /** The wall is dark when the lamp burns. */
  const light=()=>{const on=glass.lamp>.45||ctx.isNight();if(on!==dark){dark=on;hero.root.toggleAttribute('data-dark',on)}};
  function greet(){
    const t=home(),none=!all().length;first=all().filter(a=>a.state==='now'&&(a.own!==false||rowOf(a)))[0]||null;put(say,none?'A place for all that comes back in a house.':t.say);put(what,none?'Plants to water, bills to pay, birthdays, people to call and trips. Drift tells you when it is time.':'');
    put(main,!first?'Something new':{plant:`Water ${first.name}`,person:`I called ${first.name}`,bill:`${first.name} is paid`,birthday:`Wished ${first.name}`,trip:`Off to ${first.name}`}[first.kind]||`Done: ${low(first.name)}`);more.hidden=!first}

  // ---- chores, with a wooden piece for whose turn it is
  const chores=card({cls:'paper w3 chores',title:'Chores'}),work=el('ol','rowlist');chores.body.append(work);
  const piece=()=>{const p=el('span','piece','',{'aria-hidden':'true'}),i=el('i');p.append(i);let was=null;return{root:p,set(name,sign){const now=name||sign;if(now===was)return;const write=()=>{i.replaceChildren(name?document.createTextNode([...name][0].toUpperCase()):icon(sign));p.dataset.hue=name?[...name].reduce((n,c)=>(n*31+c.codePointAt(0))%997,7)%5:''};if(was!==null&&ctx.motion&&name){p.animate([{transform:'rotateY(0) translateY(0)'},{transform:'rotateY(90deg) translateY(-7px)',offset:.5},{transform:'rotateY(0) translateY(0)'}],{duration:620,easing:'cubic-bezier(.4,.1,.3,1)'});setTimeout(write,310)}else write();was=now}}};
  const chore=()=>{const li=el('li','row'),p=piece(),n=el('button','name','',{type:'button'}),w=el('span'),s=el('small');n.append(w,s);let now;const t=tick('',false,on=>toggle(now,on));n.addEventListener('click',()=>change(now));li.append(p.root,n,t);return{root:li,set(a){now=a;const d=doneNow(a);put(w,a.name);put(s,a.turn?`${of(a.turn)} turn${a.say.startsWith('Turns')?'':', '+low(a.say)}`:a.say);p.set(a.turn,a.rhythm.type==='once'?'week':'repeat');t.set(d);t.setAttribute('aria-label',a.name);li.classList.toggle('now',a.state==='now');li.classList.toggle('done',d&&a.state==='done');n.title=a.note}}};

  // ---- bills: rows at the left, the letters under their stone at the right
  const bills=card({cls:'blush w5 bills',title:'Bills',thing:true}),owed=el('ol','rowlist');bills.body.append(owed);const heap={list:()=>only('bill').filter(a=>!doneNow(a)&&a.state!=='done'&&(a.dry>=.34||!a.last)).map(a=>({id:a.id})),box:(w,h)=>innerWidth<=660?{x:w-150,y:2,w:140,h:104}:{x:w*.595,y:50,w:w*.405-10,h:h-70},...night,get night(){return ctx.isNight()}},pile=letters(heap),lot=stage.add(bills.canvas,pile);
  const bill=()=>{const li=el('li','row'),n=el('button','name','',{type:'button'}),w=el('span'),s=el('small'),sum=el('b','sum');n.append(w,s);let now;const t=tick('',false,on=>toggle(now,on));n.addEventListener('click',()=>change(now));li.addEventListener('pointerenter',()=>{heap.hot=now.id;lot.poke();pile.wake?.()});li.addEventListener('pointerleave',()=>{heap.hot='';pile.wake?.()});li.append(t,n,sum);return{root:li,set(a){now=a;const d=doneNow(a);put(w,a.name);put(s,a.say);put(sum,a.amount&&!secret()?cash(a.amount):'');t.set(d);t.setAttribute('aria-label',`Paid: ${a.name}`);li.classList.toggle('now',a.state==='now');n.title=a.note}}};
  bills.canvas.addEventListener('click',e=>change(one(lot.hit(e))));

  // ---- people: a postcard for each
  const people=card({cls:'sky w4 people',title:'Call them',thing:true}),posts=el('ol','posts'),allPeople=button('',()=>every_('People to call',only('person')),{kind:'link every'});people.head.append(allPeople);people.body.append(posts);let calls=[],hung=[];const near=n=>Math.min(n,3),post=postcards({list:()=>calls.map(a=>({id:a.id,now:a.state==='now'})),at:(k,w)=>14+(w-28)*(k+.5)/(calls.length||1),get night(){return ctx.isNight()}}),line=stage.add(people.canvas,post);
  const person=()=>{const li=el('li','post'),b=el('button','press','',{type:'button'}),box=el('span','tag'),n=el('b'),s=el('small'),d=dots('edit','Change',()=>change(now));box.append(n,s);b.append(box);li.append(b,d);let now;const hot=on=>()=>{post.hot=on?now.id:''};li.addEventListener('pointerenter',hot(true));li.addEventListener('pointerleave',hot(false));b.addEventListener('click',()=>done(now));li.addEventListener('contextmenu',e=>{e.preventDefault();change(now)});return{root:li,set(a){now=a;put(n,a.name);put(s,a.say);li.classList.toggle('due',a.state==='now');b.title=a.note;b.setAttribute('aria-label',`I called ${a.name}. ${a.say}`);d.setAttribute('aria-label','Change: '+a.name);d.title='Change: '+a.name}}};

  // ---- birthdays: a cake with a candle for each
  const births=card({cls:'births w4',title:'Birthdays',thing:true}),allBirths=button('',()=>every_('Birthdays',only('birthday')),{kind:'link every'}),wicks=el('ol','flames');births.head.append(allBirths);births.body.append(wicks);let soon=[];const cake=candles({list:()=>soon.map(a=>({id:a.id,in:a.in})),at:(k,w)=>{const m=Math.min(w,560*zoom());return(w-m)/2+14+(m-28)*(k+.5)/(soon.length||1)},base:h=>h-88*zoom()}),table=stage.add(births.canvas,cake);
  const whenOf=a=>a.in===0?'Today':a.in===1?'Tomorrow':a.in<7?W.weekdays[new Date(a.next+'T12:00').getDay()]:`${+a.next.slice(8)} ${W.monthsShort[+a.next.slice(5,7)-1]}`;
  const wick=a=>{const li=el('li','flame'),mine=a.own!==false||!!rowOf(a),b=mine?el('button','press','',{type:'button'}):el('div','press'),box=el('span','tag'),n=el('b'),s=el('small');box.append(n,s);b.append(box);li.append(b);let now=a;if(mine)b.addEventListener('click',()=>now.in===0&&!doneNow(now)?done(now):change(now));return{root:li,set(x){now=x;put(n,x.name);put(s,doneNow(x)?'Wished today':whenOf(x));li.classList.toggle('due',x.in===0);li.title=x.tip;if(mine)b.setAttribute('aria-label',x.in===0?`I wished ${x.name}`:`Change: ${x.name}, ${whenOf(x)}`)}}};

  // ---- the trip: what is packed lies in the case
  const travel=card({cls:'sand w4 trip',title:'',thing:true,more:()=>change(one(trip))}),days=el('p','days'),count=el('b','big'),unit=el('span'),others=el('div','others'),packing=el('ul','packing'),bring=el('input','','',{type:'text',maxlength:120,placeholder:'Something to pack','aria-label':'Something to pack',autocomplete:'off'}),away=button('Put the case away',()=>{const a=one(trip);act('home.remove',{id:a.id}).then(r=>ctx.undo(r.undo,`Put away: ${a.name}`)).catch(quiet)},{kind:'soft'});let trip='',box=[0,96,300,170];
  days.append(count,unit);travel.head.append(days);travel.body.append(others,packing,bring,away);const luggage=()=>home().lists.find(l=>l.id===trip),case_=suitcase({list:()=>luggage()?.items||[],id:()=>trip,box:()=>{const z=zoom();return{x:box[0]*z,y:box[1]*z,w:box[2]*z,h:box[3]*z}},get night(){return ctx.isNight()}}),trunk=stage.add(travel.canvas,case_);
  const pill=()=>{const li=el('li'),b=el('button','pill','',{type:'button'}),x=button('Take it off the list',()=>drop(trip,now),{kind:'drop',sign:'\u00d7'});li.append(b,x);let now;b.addEventListener('click',()=>act('list.tick',{id:trip,item:now.id,done:!now.done},ticked(trip,now.id,!now.done)).catch(quiet));b.addEventListener('keydown',e=>{if(e.key==='Delete')drop(trip,now)});return{root:li,set(a){now=a;put(b,a.text);b.setAttribute('aria-pressed',String(!!a.done))}}};
  const ticked=(id,item,on)=>t=>{const a=t.home.lists.find(l=>l.id===id)?.items.find(a=>a.id===item);if(a)a.done=on},drop=(id,a)=>act('list.drop',{id,item:a.id},t=>{const l=t.home.lists.find(l=>l.id===id);if(l)l.items=l.items.filter(b=>b.id!==a.id)}).then(r=>ctx.undo(r.undo,`Taken off: ${a.text}`)).catch(quiet);
  bring.addEventListener('keydown',e=>{const text=bring.value.trim();if(e.key!=='Enter'||!text)return;e.preventDefault();bring.value='';act('list.add',{id:trip,text}).catch(giveBack(bring,text))});let known='';
  function voyage(){
    const l=only('trip').sort((a,b)=>(a.state==='done')-(b.state==='done')||a.in-b.in);if(!l.length)return;if(!l.some(a=>a.id===trip))trip=l[0].id;const a=one(trip),bag=luggage(),over=a.state==='done',key=l.map(a=>a.id+a.name).join()+trip;
    travel.title(a.name);put(count,over||a.in<2?'':a.in);put(unit,over?a.say:a.in===0?'Today':a.in===1?'Tomorrow':'days until you leave');days.hidden=false;travel.say(over?'':bag?.say||'');if(key!==known){known=key;others.replaceChildren();if(l.length>1)others.append(chips(l.map(a=>[a.id,a.name]),trip,v=>{trip=v;voyage();trunk.poke()},'Which trip').root)}others.hidden=l.length<2;
    const items=bag?.items||[];rows(packing,over?[]:[...items].sort((a,b)=>a.done-b.done),a=>a.id,pill);packing.hidden=over||!items.length;bring.hidden=over;away.hidden=!over;seat();trunk.poke()}
  /** The case stands between the words above and the list below. */
  const seat=()=>{const w=travel.root.clientWidth,h=travel.root.clientHeight;if(!w)return;const top=(others.hidden?travel.head.offsetTop+travel.head.offsetHeight:others.offsetTop+travel.body.offsetTop+others.offsetHeight)+2,end=[packing,bring,away].find(e=>!e.hidden);box=[16,top,w-32,Math.max(60,(end?travel.body.offsetTop+end.offsetTop:h)-top-6)]};

  // ---- lists in chalk
  const board=card({cls:'lists w4',thing:true,label:'Lists',more:()=>{const l=open();if(l)ctx.sheet({title:l.name,say:l.say,remove:'Wipe this list away',onRemove:async()=>{const r=await act('list.remove',{id:l.id});ctx.undo(r.undo,`Wiped away: ${l.name}`)}})}}),tabs=el('div','tabs'),lines=el('ol','lines'),write=el('div','write'),pen=el('input','','',{type:'text',maxlength:120,placeholder:'Write here','aria-label':'Write on the list',autocomplete:'off'}),wipe=button('Wipe off ticked',()=>{const l=open(),n=l.items.filter(a=>a.done).length;chalkboard.wipe();act('list.clear',{id:l.id},t=>{const x=t.home.lists.find(a=>a.id===l.id);if(x)x.items=x.items.filter(a=>!a.done)}).then(r=>ctx.undo(r.undo,`Wiped off: ${W.things(n).toLowerCase()}`)).catch(quiet)},{kind:'clear'});
  write.append(pen,wipe);board.head.remove();board.body.append(tabs,lines,write);let chosen='',tabsKnown='',seats=[];const kept=()=>home().lists.filter(l=>one(l.id)?.kind!=='trip'),open=()=>kept().find(l=>l.id===chosen)||kept()[0],chalkboard=slate({rows:()=>seats,get night(){return ctx.isNight()}}),stone=stage.add(board.canvas,chalkboard);
  const chalked=()=>{const li=el('li','line'),b=el('button','chalk','',{type:'button'}),t=el('span'),x=button('Take it off the list',()=>drop(open().id,now),{kind:'drop',sign:'\u00d7'});b.append(el('i'),t);li.append(b,x);let now;b.addEventListener('click',()=>act('list.tick',{id:open().id,item:now.id,done:!now.done},ticked(open().id,now.id,!now.done)).catch(quiet));b.addEventListener('keydown',e=>{if(e.key==='Delete')drop(open().id,now)});return{root:li,set(a){now=a;put(t,a.text);b.setAttribute('aria-pressed',String(!!a.done));x.setAttribute('aria-label','Take it off: '+a.text)}}};
  /** Where each line stands on the slate, for the felt. */
  const measure=()=>{const b=board.root.getBoundingClientRect();seats=[...lines.children].map(li=>{const r=li.getBoundingClientRect(),t=li.querySelector('span').getBoundingClientRect(),x=t.left-b.left-10;return{id:li.dataset.key,x,y:r.top-b.top,w:Math.min(b.width-30-x,Math.max(120,t.width+34)),h:r.height,done:li.firstChild.getAttribute('aria-pressed')==='true'}});chalkboard.wake();stone.poke()};lines.addEventListener('scroll',measure);
  async function another(){ctx.sheet({title:'A new list',fields:[{key:'name',label:'What is it called?',placeholder:'Shopping',max:60}],save:W.add,async onSave(v){need(v.name,'Write a name first.');const r=await act('list.new',{name:v.name});chosen=r.id;ctx.undo(r.undo,`A new list: ${v.name}`);slates()}})}
  pen.addEventListener('keydown',async e=>{const text=pen.value.trim();if(e.key!=='Enter'||!text)return;e.preventDefault();pen.value='';try{let l=open();if(!l){const r=await act('list.new',{name:'Shopping'}).catch(e=>{throw{...e,later:null}});chosen=r.id;l={id:r.id}}await act('list.add',{id:l.id,text});lines.lastChild?.scrollIntoView({block:'nearest'})}catch(e){giveBack(pen,text)(e)}});
  function slates(){
    const l=kept(),now=open(),key=l.map(a=>a.id+a.name).join()+now?.id;if(key!==tabsKnown){tabsKnown=key;const c=l.length?chips(l.map(a=>[a.id,a.name]),now.id,v=>{chosen=v;slates()},'Which list').root:el('h2','','Shopping');const plus=button('Another list',another,{kind:'another',sign:'+'});tabs.replaceChildren(c,...(l.length?[plus]:[]))}
    board.root.querySelector('.dots').hidden=!now;rows(lines,now?.items||[],a=>a.id,chalked);wipe.hidden=!now?.items.some(a=>a.done);lines.dataset.none=!now?.items.length?'Nothing on it yet':'';measure()}

  // ---- the small pictures of the first choice are the things themselves
  function picture(kind,c){
    const g=c.getContext('2d'),w=96,h=72,z=2,run=(it,W,H,n=200)=>{for(let k=0;k<n;k++)it.step(1/60,k/60,W,H);it.paint(g,W,H,3)};g.scale(z,z);
    if(kind==='plant'){const p=glass.portrait('broad','teal',.5),k=.52;if(p)g.drawImage(p.c,0,0,p.c.width,p.c.height,w/2-p.w*k/2,h-p.h*k+7,p.w*k,p.h*k)}
    if(kind==='bill')run(letters({list:()=>[{id:'rent'},{id:'gas b'}],box:(W,H)=>({x:4,y:0,w:W-8,h:H})}),w,h);
    if(kind==='person'){run(postcards({list:()=>[{id:'ab'}],top:9,size:.56}),w,h,30)}
    if(kind==='birthday'){g.beginPath();g.roundRect(4,0,w-8,h,12);g.clip();g.fillStyle='#4a2342';g.fillRect(0,0,w,h);g.scale(.5,.5);run(candles({list:()=>[{id:'a',in:0},{id:'b',in:20},{id:'c',in:0}],base:H=>H-8,at:(k,W)=>W*(.27+.23*k)}),w*2,h*2)}
    if(kind==='trip')run(suitcase({list:()=>[{id:'a',text:'hat',done:true},{id:'b',text:'book',done:true},{id:'c',text:'towel',done:true},{id:'d',text:'x'}],box:(W,H)=>({x:4,y:7,w:W-8,h:H-4})}),w,h);
    if(kind==='list'){g.save();g.beginPath();g.roundRect(14,4,68,64,6);g.clip();g.translate(14,4);g.scale(.34,.34);run(slate({rows:()=>[]}),200,188,2);g.strokeStyle='#eef4f2';g.lineWidth=6;g.lineCap='round';for(const [y,l] of [[50,92],[80,120],[110,70]]){g.beginPath();g.moveTo(40,y);g.lineTo(40+l,y+2);g.stroke()}g.restore()}
    if(kind==='chore'){   // A pail and a brush
      soft(g,50,64,34,5,'#1d3550',.3);const q=g.createLinearGradient(24,0,64,0);q.addColorStop(0,'#2f7f86');q.addColorStop(.3,'#8fd0d2');q.addColorStop(1,'#1f5f66');g.fillStyle=q;g.beginPath();g.moveTo(24,28);g.lineTo(64,28);g.lineTo(59,64);g.quadraticCurveTo(44,68,29,64);g.fill();g.fillStyle='#d6eff4';g.beginPath();g.ellipse(44,28,20,5,0,0,TAU);g.fill();g.fillStyle='#ffffffd0';for(const [x,y,r] of [[38,26,4],[45,24,5],[52,27,3.6]]){g.beginPath();g.arc(x,y,r,0,TAU);g.fill()}g.strokeStyle='#8b979d';g.lineWidth=2;g.beginPath();g.arc(44,28,20,PI*1.12,PI*1.88);g.stroke();
      g.save();g.translate(74,64);g.rotate(.16);const b=g.createLinearGradient(-3,0,3,0);b.addColorStop(0,'#e8bf84');b.addColorStop(1,'#a9753a');g.fillStyle=b;g.fillRect(-2,-60,4,44);g.fillStyle='#b9523c';g.fillRect(-9,-18,18,6);g.fillStyle='#e6c074';g.beginPath();g.moveTo(-9,-12);g.lineTo(9,-12);g.lineTo(13,2);g.lineTo(-13,2);g.fill();g.strokeStyle='#a9803a';g.lineWidth=.8;for(let n=-4;n<5;n++){g.beginPath();g.moveTo(n*2,-12);g.lineTo(n*2.9,2);g.stroke()}g.restore()}
    if(kind==='own'){   // A note under a pin
      soft(g,50,62,30,6,'#1d3550',.26);g.save();g.translate(48,38);g.rotate(-.07);const q=g.createLinearGradient(0,-28,0,28);q.addColorStop(0,'#fbe48e');q.addColorStop(1,'#f0c95c');g.fillStyle=q;g.beginPath();g.moveTo(-27,-27);g.lineTo(27,-27);g.lineTo(27,18);g.quadraticCurveTo(22,27,12,27);g.lineTo(-27,27);g.fill();g.fillStyle='#d4a83c';g.beginPath();g.moveTo(27,18);g.quadraticCurveTo(18,17,12,27);g.quadraticCurveTo(22,26,27,18);g.fill();g.fillStyle='#8a6a1c';for(const [y,l] of [[-8,36],[0,28],[8,32]]){g.beginPath();g.roundRect(-18,y,l,2.6,1.3);g.fill()}const p=g.createRadialGradient(-2,-25,1,0,-23,7);p.addColorStop(0,'#ff9c8a');p.addColorStop(1,'#b8352a');g.fillStyle='#0003';g.beginPath();g.ellipse(4,-17,7,4,0,0,TAU);g.fill();g.fillStyle=p;g.beginPath();g.arc(0,-23,6.4,0,TAU);g.fill();g.restore()}
  }

  // ---- the page
  root.append(hero.root,chores.root,bills.root,people.root,board.root,travel.root,births.root);
  const ALL=[[chores,3,6,12,()=>works().length],[bills,5,6,12,()=>only('bill').length],[people,4,12,12,()=>only('person').length],[board,4,6,6,()=>1],[travel,4,6,6,()=>only('trip').length],[births,4,12,12,()=>only('birthday').length]],works=()=>only('chore','own').filter(a=>a.state!=='done'||a.last===today());let spans='';
  function cards(){const l=ALL.filter(([c,,,,n])=>{const on=!!n();c.root.hidden=!on;return on}),wide=innerWidth>1240?1:innerWidth>900?2:innerWidth>660?3:0,key=wide+l.map(([c])=>c.root.className).join();if(key===spans)return;spans=key;board.root.toggleAttribute('data-alone',l.length===1);for(const [c] of ALL)c.root.style.gridColumn='';if(wide)pack(l.map(a=>[a[0].root,a[wide]]))}
  const doneLast=l=>l.sort((a,b)=>doneNow(a)-doneNow(b));   // What was done today goes below.
  function show(t,names,whole){
    const has=n=>whole||names.includes(n);if(whole)off=[stage.each(light),scene.on(()=>{light();pane.poke()})];
    if(has('home')||has('look')||has('money')||has('tasks')){
      cards();greet();plants();const w=doneLast(works());rows(work,w,a=>a.id,chore);const left=w.filter(a=>a.state==='now').length;chores.say(left?`${W.number(left)} today`:'Nothing today');
      const b=doneLast(only('bill').filter(a=>a.state!=='done'||a.last===today()));rows(owed,b,a=>a.id,bill);const nb=b.find(a=>!doneNow(a));bills.say(nb?`${nb.name}: ${low(nb.say)}`:'All paid');lot.poke();
      const p=only('person');const due=p.slice(0,3).filter(a=>a.state==='now'),same=hung.map(id=>p.find(a=>a.id===id)).filter(Boolean);calls=same.length===Math.min(3,p.length)&&due.every(a=>same.includes(a))?same:p.slice(0,3);hung=calls.map(a=>a.id);   // Who was called keeps the place until the page is left: a name stays below its card.
      rows(posts,calls,a=>a.id,person);posts.style.setProperty('--n',calls.length);put(allPeople,p.length>3?`All ${p.length}`:'');people.say(p.some(a=>a.state==='now')?'Press a card when you have called':'Nobody is waiting');line.poke();
      const at=a=>doneNow(a)?0:a.in,k=only('birthday').sort((a,b)=>at(a)-at(b)),nk=k.find(a=>!doneNow(a));soon=k.slice(0,4);   // Who was wished today keeps the candle that was blown out.
      rows(wicks,soon,a=>a.id,wick);wicks.style.setProperty('--n',soon.length);put(allBirths,k.length>4?`All ${k.length}`:'');births.say(!nk?'':nk.in===0?`${of(nk.name)} is today`:`${of(nk.name)} is next, ${W.until(nk.in)}`);table.poke();
      voyage();slates();
    }
    pane.poke();light();
  }
  /** Larger type, a longer sentence, another width: whatever changes the size of a card moves what stands on it. */
  const fit=()=>{if(!hero.root.clientWidth)return;cards();plants();seat();measure();for(const p of [pane,lot,line,table,trunk])p.poke();light()};let sizes=0;const seen=new ResizeObserver(()=>{cancelAnimationFrame(sizes);sizes=requestAnimationFrame(fit)});for(const e of [hero.root,hello,travel.root,packing,board.root])seen.observe(e);
  return{show,hide(){for(const f of off)f();off=[];from=-1;hung=[]},open({id}){if(!id)return;const a=one(id);if(a)return change(a);if(kept().some(l=>l.id===id)){chosen=id;slates();board.root.scrollIntoView({block:'center'})}},resize:fit};
}
