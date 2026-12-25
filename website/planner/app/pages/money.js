// Money: what is left for today with one line to write in, the jars, six months, what it was for, the bills and the list. Off until somebody switches it on.
// Only what was typed here is counted. An amount is shown as a number, or as dots while the page is told to hide them.
import {el,button,card,rows,tick,empty} from '../ui.js';
import {W} from '../words.js';
import {jars,seats,fits,tagOf} from '../objects/jars.js';
import {purse} from '../objects/purse.js';
import {stacks} from '../objects/stacks.js';
const DOTS='\u2022\u2022\u2022',put=(e,t)=>{t=String(t??'');if(e.textContent!==t)e.textContent=t},quiet=()=>{},cap=s=>s?s[0].toUpperCase()+s.slice(1):s,low=s=>s?s[0].toLowerCase()+s.slice(1):s;
const SORTS=[['food','Food'],['home','Home'],['travel','Travel'],['fun','Fun'],['health','Health'],['shopping','Shopping'],['bills','Bills'],['other','Other']];
/** What somebody wrote about a spending: "240 lunch", "lunch 240", "1,250.50 for shoes yesterday" -> {amount, text, date?}, or null without a sum. */
export function readSpend(line,today,unit=''){
  let s=line.replace(/\s+/g,' ').trim().replace(/^(i\s+)?(spent|paid|gave)\s+/i,''),date='';const day=/(?:^|\s)(?:on\s+)?(today|yesterday|(?:mon|tues|wednes|thurs|fri|satur|sun)day)$/i.exec(s);
  if(day){const w=day[1].toLowerCase(),n=W.weekdays.findIndex(a=>a.toLowerCase()===w),now=new Date(today+'T12:00').getDay();date=w==='today'?'':W.plus(today,w==='yesterday'?-1:-(((now-n)%7+7)%7||7));s=s.slice(0,day.index).trim()}
  const own=unit.replace(/[.*+?^${}()|[\]\\]/g,'\\$&'),sign=`(?:${own?own+'|':''}\u20b9|rs\\.?|inr|[$\u20ac\u00a3])`,sum=`(${sign}\\s*)?(\\d[\\d,]*(?:\\.\\d{1,2})?)(\\s*(?:${sign}|rupees|/-))?`,first=new RegExp(`^${sum}(?=\\s|$)`,'i').exec(s),last=new RegExp(`(?:^|\\s)${sum}$`,'i').exec(s),of=m=>m?{v:+m[2].replace(/,/g,''),sure:!!(m[1]||m[3]),m}:null;
  let a=of(first),b=of(last);const from=a&&(!b||a.sure&&!b.sure||a.sure===b.sure&&a.v>=b.v);if(!a&&!b)return null;const one=from?a:b;if(!(one.v>0)||one.v>1e9)return null;const text=(from?s.slice(one.m[0].length):s.slice(0,one.m.index)).trim().replace(/^(on|for|at|to)\s+/i,'').replace(/\s+(on|for|at)$/i,'').slice(0,80);
  return{amount:one.v,text:cap(text),...(date?{date}:{})};
}
/** A round sum near this one: 1, 2 or 5 with noughts. */
const round=v=>{const k=Math.pow(10,Math.floor(Math.log10(Math.max(1,v))));return[5,2,1].map(n=>n*k).find(n=>n<=v)||1};

export function create(root,ctx){
  const {state,stage}=ctx,get=()=>state.get(),money=()=>get().money||{on:false,unit:'\u20b9'},on=()=>!!money().on,today=()=>get().day.date;let peek=false,only='',from=0,lit='';
  const cash=v=>{const u=money().unit||'\u20b9',n=v.toLocaleString(u==='\u20b9'?'en-IN':'en-US',{minimumFractionDigits:Number.isInteger(v)?0:2,maximumFractionDigits:2});return/[a-z]$/i.test(u)?`${n} ${u}`:u+n},hidden=()=>!!money().hide&&!peek;
  /** The same sentence with dots for every amount, while they are hidden. */
  const veil=s=>{if(!hidden()||!s)return s||'';const u=(money().unit||'\u20b9').replace(/[.*+?^${}()|[\]\\]/g,'\\$&');return s.replace(new RegExp(`${u}\\s?\\d[\\d,.]*\\d|${u}\\s?\\d|\\d[\\d,.]*\\d\\s${u}|\\d\\s${u}`,'gi'),DOTS)},sum=v=>veil(cash(v)),short=v=>{const u=money().unit||'\u20b9',t=cash(Math.round(v));return t.length<9||half.root.clientWidth>700||/[a-z]$/i.test(u)?veil(t):hidden()?DOTS:u+new Intl.NumberFormat(u==='\u20b9'?'en-IN':'en-US',{notation:'compact',maximumFractionDigits:1}).format(v)},amount=(tag='span')=>el(tag,'sum'),undo=(r,text)=>ctx.undo(r.undo,veil(text)),of=(l,id)=>l.find(a=>a.id===id);

  // ---- the heading
  const top=el('div','top'),name=el('div'),h1=el('h1','','Money'),say=el('p');name.append(h1,say);
  const cover=button('Hide amounts',()=>{if(!money().hide)return ctx.act('money.set',{hide:true},t=>{t.money.hide=true}).then(()=>{peek=false;show(get(),['money'])}).catch(quiet);peek=!peek;show(get(),['money'])},{kind:'soft veil'}),plan=button('Monthly plan',()=>planSheet(),{kind:'soft plan'});top.append(name,cover,plan);
  root.addEventListener('click',e=>{if(hidden()&&!e.target.childElementCount&&e.target.textContent.includes(DOTS)){e.stopPropagation();peek=true;show(get(),['money'])}},true);
  function planSheet(){const m=money();ctx.sheet({title:'Your month',say:'Only what you write down here is counted.',fields:[{key:'budget',label:'What a month may cost',type:'number',min:0,step:'any',value:m.budget||null,placeholder:'30000',hint:'Rent and bills belong to it. Leave it empty and nothing is counted down.'},{key:'unit',label:'Sign of the money',max:8,value:m.unit},{key:'hide',label:'Hide amounts until I press them',type:'switch',value:m.hide}],remove:'Switch Money off',
    async onSave(v){const more={};if((v.budget||0)!==(m.budget||0))more.budget=v.budget||0;if(v.unit&&v.unit!==m.unit)more.unit=v.unit;if(v.hide!==m.hide)more.hide=v.hide;if(!Object.keys(more).length)return;peek=false;const r=await ctx.act('money.set',more);undo(r,'Changed: your month')},
    async onRemove(){const r=await ctx.act('money.set',{on:false});ctx.undo(r.undo,'Money is switched off. What you wrote down is kept.')}})}

  // ---- switched off: what it is, and one button
  const S={off:{full:.55,get night(){return ctx.isNight()},box:(w,h)=>w<620?{x:w*.5,y:h-Math.min(h*.27,w*.42)*1.18,R:Math.min(h*.19,w*.28)}:{x:w*.74,y:h*.365,R:Math.min(h*.33,w*.18)}}};
  const off=card({cls:'sand w12 off',label:'Money is switched off',thing:true}),shut=purse(S.off),begin=button('Switch Money on',()=>ctx.act('money.set',{on:true}).then(r=>ctx.undo(r.undo,'Money is on')).catch(quiet));stage.add(off.canvas,shut);
  const about=el('div','about');about.append(el('h2','','Know what is left for today'),el('p','','Write down what you spend and see what is left for the day. Put something aside in jars, for a journey or a gift.'),el('p','','There is no bank and no account in it, and nobody gives you advice. In this demo everything stays in this tab.'),begin);off.body.append(about);
  for(const k of ['pointerenter','focus'])begin.addEventListener(k,()=>shut.open(true));for(const k of ['pointerleave','blur'])begin.addEventListener(k,()=>shut.open(false));

  // ---- left for today: the purse, and one line to write in
  S.purse={full:.6,get night(){return ctx.isNight()},box(w,h){const k=now.canvas.clientWidth?w/now.canvas.clientWidth:1,a=Math.max(206,now.head.offsetTop+now.head.offsetHeight-12)*k,b=h-(now.foot.offsetHeight+18)*k,R=Math.max(24,Math.min((b-a)/2.06,w*.27));return{x:w*.5,y:a+(b-a-R*2.0)/2+R*.60,R}}};
  const now=card({cls:'sand w4 now',title:'Left for today',thing:true,foot:[el('span')]}),left=button('',()=>{},{kind:'big left sum'}),used=el('p','used'),bag=purse(S.purse),form=el('form','write','',{novalidate:true}),label=el('label','','What did you spend?',{for:'money-spent'}),line=el('input','','',{id:'money-spent',type:'text',maxlength:120,placeholder:'240 lunch',autocomplete:'off',spellcheck:'false','aria-describedby':'money-said'}),done=el('button','go','Write down',{type:'submit'}),said=el('p','understood','',{id:'money-said','aria-live':'polite'}),field=el('div','line');
  now.head.append(left,used);const planned=button('Plan a month',()=>planSheet(),{kind:'soft setplan'});now.head.append(planned);field.append(line,done);form.append(label,field,said);now.foot.replaceChildren(form);const sack=stage.add(now.canvas,bag);
  const HINT='The sum and a word, then Enter';let asked=0;const understood=t=>put(said,t);understood(HINT);
  line.addEventListener('focus',()=>{bag.open(true);sack.poke()});line.addEventListener('blur',()=>{bag.open(false);sack.poke()});
  line.addEventListener('input',()=>{clearTimeout(asked);const a=readSpend(line.value,today(),money().unit);if(!a)return understood(line.value.trim()?'Now the sum, like 240':HINT);asked=setTimeout(async()=>{const want=line.value;try{const r=await ctx.ask('plus.read',{text:`spent ${a.amount}${a.text?` on ${low(a.text)}`:''}${a.date?` on ${W.day(a.date)}`:''}`});if(line.value===want)understood(r.kind==='spend'?veil(r.say):veil(cash(a.amount)+(a.text?` for ${low(a.text)}`:'')))}catch{}},90)});
  form.addEventListener('submit',async e=>{
    e.preventDefault();const a=readSpend(line.value,today(),money().unit);if(!a){understood(line.value.trim()?'The sum is missing. Like this: 240 lunch':HINT);bag.shake();sack.poke();return line.focus()}const text=line.value;line.value='';clearTimeout(asked);understood(HINT);bag.spend(Math.min(5,1+Math.ceil(Math.log10(a.amount+1))));sack.poke();
    try{const r=await ctx.act('spend.add',a,t=>{const m=t.money;m.spent+=a.amount;if(!a.date){m.today.spent+=a.amount;if(m.today.left!=null)m.today.left-=a.amount}});undo(r,r.say)}
    catch(e){if(line.value)understood(`Not kept yet: ${text}`);else line.value=text;e.later?.then(()=>{if(line.value===text)line.value='';if(!line.value||said.textContent.endsWith(text))understood(HINT)},()=>{})}   // It may still be kept, only later.
  });
  function left_(m){
    const d=m.today,over=d.left!=null&&d.left<0,none=d.left==null;now.title(none?'Spent today':over?'More than planned for today':'Left for today');put(left,sum(none?d.spent:Math.abs(d.left)));left.style.fontSize=left.textContent.length>12?'44px':left.textContent.length>9?'58px':'';left.disabled=!hidden();left.setAttribute('aria-label',hidden()?'Hidden amount. Press to show all amounts':left.textContent);planned.hidden=!none;
    put(used,none?'Say what a month may cost, and this shows what is left for the day.':d.spent?`${sum(d.spent)} spent today`:'Nothing spent today');S.purse.full=none?.6:over?.04:Math.max(.12,Math.min(1,d.left/Math.max(1,d.left+d.spent)));bag.wake();sack.poke();
  }

  // ---- the jars
  S.jars={shown:[],free:true,foot:146,head:96,get night(){return ctx.isNight()},list:()=>S.jars.shown};
  const row=card({cls:'leaf w8 jars',title:'Jars',thing:true}),glass=jars(S.jars),board=stage.add(row.canvas,glass),line_=el('ul','jarrow'),right=el('div','right'),turn=el('div','turn','',{hidden:true}),which=el('span'),fresh=button('New jar',()=>jarSheet(null),{kind:'soft newjar'});
  turn.append(button('The jars before',()=>move(-1),{kind:'round',name:'back'}),which,button('More jars',()=>move(1),{kind:'round on',name:'back'}));right.append(turn,fresh);row.body.append(line_);row.root.insertBefore(right,row.body);
  const slots=()=>fits(row.canvas.clientWidth||900),move=d=>{const n=slots();from=Math.max(0,Math.min(from+d*n,Math.floor((money().jars.length-1)/n)*n));shelf(money())};
  function jarSheet(j){ctx.sheet({title:j?'Change this jar':'A new jar',say:j?veil(j.say):'For something you want to have, or do, or give.',fields:[{key:'name',label:'What for',max:40,value:j?.name,placeholder:'A bicycle'},{key:'goal',label:'How much it needs',type:'number',min:1,step:'any',value:j?.goal,placeholder:'20000'},{key:'by',label:'By which day',type:'date',min:W.plus(today(),1),value:j?.by,hint:'It may stay empty.'}],save:j?W.save:'Set it on the board',remove:j?W.remove:'',
    async onSave(v){if(!v.name)throw{say:'Write a name first.'};if(!v.goal)throw{say:'How much should be in it?'};if(j){const more={};for(const k of ['name','goal','by'])if(v[k]!==j[k])more[k]=v[k];if(!Object.keys(more).length)return;const r=await ctx.act('jar.change',{id:j.id,...more});return undo(r,`Changed: ${v.name}`)}
      const r=await ctx.act('jar.new',{name:v.name,goal:v.goal,...(v.by?{by:v.by}:{})}),n=slots();from=Math.floor(money().jars.length/n)*n;undo(r,r.say||'Kept.');shelf(money())},
    onRemove:j?async()=>{const r=await ctx.act('jar.remove',{id:j.id});ctx.undo(r.undo,`Removed: ${j.name}`)}:null})}
  /** Something into a jar, or out of it. The quick sums add up, like coins laid on a table. */
  function putSheet(j,way){
    const s=round(j.goal/100),quick=el('div','quick','',{role:'group','aria-label':'Quick sums'}),d={},lay=v=>{d.it.set('amount',v);d.it.root.querySelector('input')?.focus()},all=way>0?Math.max(0,Math.round((j.goal-j.have)*100)/100):j.have;for(const v of [s,5*s,10*s]){const b=button(`+ ${cash(v)}`,()=>lay(Math.round(((+d.it.values().amount||0)+v)*100)/100),{kind:'chip'});quick.append(b)}if(all)quick.append(button((way>0?'All that is missing':'Everything')+(hidden()?'':`, ${cash(all)}`),()=>lay(all),{kind:'chip'}));
    d.it=ctx.sheet({title:way>0?`Put into ${j.name}`:`Take out of ${j.name}`,say:veil(j.say),fields:[{key:'amount',label:'How much',type:'number',min:0,step:'any',placeholder:String(5*s)}],body:quick,save:way>0?'Put in':'Take out',async onSave(v){if(!(v.amount>0))throw{say:'How much?'};const r=await ctx.act('jar.put',{id:j.id,amount:way*v.amount}).catch(e=>{throw{...e,say:veil(e.say)}});undo(r,`${way>0?'Put in':'Taken out'}: ${cash(v.amount)}, ${j.name}`)}});
  }
  function jarItem(a){
    const root=el('li','jar'),tag=el('button','tag','',{type:'button'}),t=el('span'),words=el('div','words'),have=el('p','have'),more=el('p','more'),does=el('div','does'),take=el('button','round take','\u2212',{type:'button'}),into=button('Put in',()=>putSheet(j,1),{kind:'go put'});let j=a;tag.append(t);tag.addEventListener('click',()=>jarSheet(j));take.addEventListener('click',()=>putSheet(j,-1));does.append(take,into);words.append(have,more,does);root.append(tag,words);
    return{root,tag,set(b){j=b;put(t,b.name);tag.title=`Change: ${b.name}`;tag.setAttribute('aria-label',`${b.name}. Change this jar`);put(have,`${sum(b.have)} of ${sum(b.goal)}`);const rest=Math.max(0,b.goal-b.have);put(more,!rest?'It is full':b.by?`${sum(b.monthly)} a month until ${W.day(b.by)}${b.by.slice(0,4)-today().slice(0,4)>1?' '+b.by.slice(0,4):''}`:`${sum(rest)} to go`);into.setAttribute('aria-label',`Put into ${b.name}`);take.title=`Take out of ${b.name}`;take.setAttribute('aria-label',take.title);take.disabled=!b.have}};
  }
  const FREE={id:'+free'},freeItem=()=>{const root=el('li','another'),b=el('button','','',{type:'button','aria-label':'A new jar'}),t=el('b'),s=el('small','','For a journey, a bicycle, a gift');t.append('',s);b.append(t);b.addEventListener('click',()=>jarSheet(null));root.append(b);return{root,set(){const first=!money().jars.length;t.firstChild.data=first?'Your first jar':'Another jar';s.hidden=!first}}};
  function shelf(m){
    const n=slots(),l=m.jars;if(from>=l.length&&from)from=Math.max(0,Math.floor((l.length-1)/n)*n);from-=from%n;const seen=l.slice(from,from+n),free=seen.length<n,goals=l.map(a=>Math.log(a.goal+1)),lo=Math.min(...goals),hi=Math.max(...goals);
    S.jars.shown=seen.map(a=>({id:a.id,part:a.goal?a.have/a.goal:0,big:hi-lo<.1?.6:(Math.log(a.goal+1)-lo)/(hi-lo)}));S.jars.free=free;items=rows(line_,[...seen,...(free?[FREE]:[])],a=>a.id,a=>a===FREE?freeItem():jarItem(a));
    const whole=l.reduce((n,a)=>n+a.have,0);row.say(!l.length?'Everything you save for gets a jar of its own':whole?`${sum(whole)} put away for ${l.length===1?'one thing':`${low(W.number(l.length))} things`}`:'Nothing is in them yet');turn.hidden=l.length<=n;put(which,`${from+1} to ${from+seen.length} of ${l.length}`);turn.firstChild.disabled=!from;turn.lastChild.disabled=from+n>=l.length;place();board.poke();
  }
  let items=new Map;
  /** The words stand where the jars stand. */
  function place(){
    const c=row.canvas,b=c.getBoundingClientRect(),k=c.clientWidth?b.width/c.clientWidth:1,n=S.jars.shown.length+(S.jars.free?1:0);if(!b.width||!n)return;S.jars.foot=146*k;S.jars.head=(row.head.offsetHeight+12)*k;const s=seats(b.width,b.height,n,{foot:S.jars.foot,head:S.jars.head,big:[...S.jars.shown.map(a=>a.big),.35]}).all;let j=0;
    for(const r of items.values()){const a=s[j++],top=(a.base-a.tall)/k;Object.assign(r.root.style,{left:(a.x-a.wide/2)/k+'px',width:a.wide/k+'px',top:top+'px'});if(r.tag){const t=tagOf(a);Object.assign(r.tag.style,{left:(t.x-a.x+a.wide/2)/k+'px',top:t.y/k-top+'px',width:t.w/k+'px',height:t.h/k+'px'});const words=r.tag.firstChild,z=words.textContent.length>13||t.w<96*k?15:18;words.style.fontSize=z+'px';words.style.webkitLineClamp=Math.max(1,Math.floor((t.h/k+3)/(z*1.16)))}}
  }

  // ---- six months
  S.months={rows:[],hot:'',side:22,told:()=>queueMicrotask(()=>months_()),get night(){return ctx.isNight()},list:()=>S.months.rows};
  const half=card({cls:'mist w8 months',title:'Six months'}),coins=stacks(S.months),pane=el('canvas','','',{'aria-hidden':'true'}),names=el('ul','names');half.body.append(pane,names);const piles=stage.add(pane,coins,{owner:half.root}),monthName=m=>W.months[+m.slice(5)-1];
  half.root.addEventListener('pointermove',e=>{const b=pane.getBoundingClientRect();hot(e.clientY>b.top-30?coins.at((e.clientX-b.x)/b.width):'')});half.root.addEventListener('pointerleave',()=>hot(''));
  const hot=id=>{if(S.months.hot===id)return;S.months.hot=id;piles.poke();months_()};
  const told=a=>{const n=a.budget-a.spent,this_=a.month===money().month;return`${monthName(a.month)}${this_?' so far':''}: ${sum(a.spent)}`+(!a.budget||this_&&n>=0?'':n<0?`, ${sum(-n)} more than planned`:n?`, ${sum(n)} less than planned`:', as planned')};
  function months_(){const m=money();if(!m.on)return;const a=m.months.find(a=>a.month===S.months.hot);half.say(a?told(a):m.months.some(a=>a.spent)?`One coin is ${sum(coins.worth)}.${m.budget?' The cord is what you planned.':''}`:'Every month gets a stack of coins');for(const [n,li] of [...names.children].entries())li.toggleAttribute('data-hot',m.months[n]?.month===S.months.hot)}

  // ---- what it was for
  const what=card({cls:'paper w5 what',title:'What it was for'}),bars=el('div','bars');what.body.append(bars);
  const bar=()=>{const b=el('button','sort','',{type:'button'}),n=el('span','n'),t=el('span','track'),f=el('i'),s=amount();t.append(f);b.append(n,t,s);let a;b.addEventListener('click',()=>{only=only===a.id?'':a.id;show(get(),['money'])});return{root:b,set(k){a=k;b.dataset.sort=k.id;b.disabled=!k.sum||!money().spends.length;b.toggleAttribute('data-none',!k.sum);b.setAttribute('aria-pressed',String(only===k.id));put(n,k.name);put(s,k.sum?sum(k.sum):'');f.style.setProperty('--part',k.part);b.title=k.sum?only===k.id?'Show the whole list':`Show only ${low(k.name)} in the list`:''}}};

  // ---- bills still to come. They live in Home, one touch pays them here too
  const bills=card({cls:'blush w3 bills',title:'Still to come'}),owed=el('ol','rowlist'),noBill=empty({title:'No bills yet',say:'Rent, electricity, the phone: write down what comes back, and one touch pays it.',label:'Add a bill',fn:()=>billSheet()}),another=button('Add a bill',()=>billSheet(),{kind:'link addbill'});bills.body.append(owed,noBill,another);
  const billSheet=()=>ctx.sheet({title:'A new bill',say:'It stands on Home too, among the things that come back.',fields:[{key:'name',label:'What is it for?',max:60,placeholder:'Electricity'},{key:'amount',label:'How much',type:'number',min:0,step:'any',placeholder:'1200'},{key:'day',label:'On which day of the month',type:'number',min:1,max:31,value:1}],save:W.add,async onSave(v){if(!v.name)throw{say:'Write a name first.'};const r=await ctx.act('home.new',{kind:'bill',name:v.name,rhythm:{type:'month',day:v.day||1},...(v.amount?{amount:v.amount}:{})});undo(r,r.say||'Kept.')}});
  function bill(a){
    const root=el('li','row'),name=el('button','name','',{type:'button'}),t=el('span'),small=el('small'),s=amount();let b=a;name.append(t,small);const check=tick(a.name,false,yes=>ctx.act('home.done',yes?{id:b.id}:{id:b.id,off:true},t=>{const x=of(t.money.bills,b.id);if(x)x.paid=yes}).then(r=>yes&&ctx.undo(r.undo,`Paid: ${b.name}`)).catch(quiet));name.addEventListener('click',()=>ctx.go('home',{id:b.id}));root.append(check,name,s);
    return{root,set(x){b=x;const last=of(get().home?.items||[],b.id)?.last;check.set(b.paid);check.disabled=b.paid&&!!last&&last!==today();root.classList.toggle('done',b.paid);put(t,b.name);put(small,b.say);put(s,b.amount?sum(b.amount):'');check.setAttribute('aria-label',b.paid?`${b.name} is paid`:`Pay ${b.name}`);name.title=`Open ${b.name} in Home`}};
  }

  // ---- the list of this month
  const spent=card({cls:'paper w4 spent',title:'This month'}),list=el('ol','rowlist'),all=button('Show all',()=>{only='';show(get(),['money'])},{kind:'chip showall'}),blank=empty({title:'Nothing written down yet',say:'The first line you write under the purse comes here.'});spent.head.append(all);spent.body.append(list,blank);
  function spendSheet(s){ctx.sheet({title:'Change this',fields:[{key:'amount',label:'How much',type:'number',min:0,step:'any',value:s.amount},{key:'text',label:'What for',max:80,value:s.text,placeholder:'Lunch'},{key:'kind',label:'Kind',type:'chips',options:SORTS,value:s.kind},{key:'date',label:'Day',type:'date',value:s.date,max:today()}],save:W.save,remove:W.remove,
    async onSave(v){if(!(v.amount>0))throw{say:'How much was it?'};if(!v.date)throw{say:'Which day was it?'};const more={};for(const k of ['amount','text','kind','date'])if(v[k]!==s[k])more[k]=v[k];if(!Object.keys(more).length)return;const r=await ctx.act('spend.change',{id:s.id,...more});undo(r,r.say||'Changed.')},
    async onRemove(){const r=await ctx.act('spend.remove',{id:s.id},t=>{t.money.spends=t.money.spends.filter(a=>a.id!==s.id)});undo(r,`Removed: ${s.text||cash(s.amount)}`)}})}
  const kindName=id=>SORTS.find(([k])=>k===id)?.[1]||'Other',dayName=d=>{const n=W.gap(d,today());return n===0?'Today':n===1?'Yesterday':W.date(d)};
  const entry=a=>{if(a.day){const root=el('li','daymark'),n=el('span'),s=amount();root.append(n,s);return{root,set(a){put(n,dayName(a.day));put(s,sum(a.sum))}}}
    const root=el('li','row'),dot=el('i','dot'),name=el('button','name','',{type:'button'}),t=el('span'),small=el('small'),s=amount();let b=a;name.append(t,small);name.addEventListener('click',()=>spendSheet(b));root.append(dot,name,s);return{root,set(x){b=x;dot.dataset.sort=x.kind;put(t,x.text||kindName(x.kind));put(small,x.text?kindName(x.kind):'');small.hidden=!x.text;put(s,sum(x.amount));name.title=`Change: ${x.text||kindName(x.kind)}`}}};
  function listing(m){
    const l=m.spends.filter(a=>!only||a.kind===only),out=[];for(const a of l){if(out.at(-1)?.date!==a.date&&out.at(-1)?.day!==a.date){out.push({id:'d'+a.date,day:a.date,sum:l.filter(b=>b.date===a.date).reduce((n,b)=>n+b.amount,0)})}out.push(a)}rows(list,out,a=>a.id,entry);
    blank.hidden=!!m.spends.length;list.hidden=!m.spends.length;all.hidden=!only;spent.title(monthName(m.month));const whole=l.reduce((n,a)=>n+a.amount,0),bare=m.spends.length<80?Math.round((m.spent-whole)*100)/100:0;spent.say(only?`${kindName(only)}: ${sum(whole)}`:m.spent?`${sum(m.spent)} spent${m.spends.length>=80?', the newest 80 are here':bare>=1?`, ${bare<m.spent?sum(bare)+' of it':'all of it'} written down in Habits`:''}`:'');
  }

  // ---- the page
  const PARTS=[now,row,spent,half,what,bills];root.append(top,off.root,...PARTS.map(a=>a.root));
  const size=new ResizeObserver(()=>{if(on()&&row.canvas.clientWidth&&money().jars){if(items.size&&slots()!==lit){lit=slots();shelf(money())}else place();board.poke()}});size.observe(row.root);
  function show(t,names_,whole){
    if(!whole&&!names_.includes('money')&&!names_.includes('look')&&!names_.includes('home'))return;const m=money();if(whole)peek=false;
    off.root.hidden=m.on;for(const a of PARTS)a.root.hidden=!m.on;cover.hidden=plan.hidden=!m.on;say.textContent=m.on?veil(m.say)+(hidden()?' Press the dots to see the amounts.':''):'It is switched off.';if(!m.on)return;
    put(cover,hidden()?'Show amounts':'Hide amounts');left_(m);lit=slots();shelf(m);
    S.months.rows=m.months.map(a=>({id:a.month,sum:a.spent,plan:a.budget}));rows(names,m.months,a=>a.month,()=>{const li=el('li','month'),b=el('b'),s=amount();li.append(b,s);return{root:li,set(a){put(b,W.monthsShort[+a.month.slice(5)-1]);put(s,a.spent?short(a.spent):'');li.setAttribute('aria-label',told(a))}}});piles.poke();months_();
    if(only&&!of(m.kinds,only)?.sum)only='';const most=Math.max(1,...m.kinds.map(a=>a.sum));bars.style.setProperty('--w',Math.max(7,...m.kinds.map(a=>sum(a.sum).length+.6))+'ch');rows(bars,[...m.kinds].map((a,n)=>({...a,n,part:a.sum/most})).sort((a,b)=>b.sum-a.sum||a.n-b.n),a=>a.id,bar);what.say(m.spends.length?'Press one to see it alone in the list':'It fills as you write things down');
    const month=m.month,soon=m.bills.filter(b=>!b.paid&&b.next&&b.next.slice(0,7)<=month),due=soon.reduce((n,b)=>n+b.amount,0);rows(owed,m.bills,a=>a.id,bill);owed.hidden=!m.bills.length;noBill.hidden=!!m.bills.length;another.hidden=!m.bills.length;bills.say(!m.bills.length?'':soon.length?due?`${sum(due)} before ${monthName(month)} ends`:`${W.number(soon.length)} before ${monthName(month)} ends`:`Everything for ${monthName(month)} is paid`);listing(m);
  }
  return{show,hide(){peek=false;bag.open(false);hot('')},open({id}){const j=on()&&of(money().jars,id);if(j){from=Math.floor(money().jars.indexOf(j)/slots())*slots();shelf(money());return putSheet(j,1)}const s=on()&&of(money().spends,id);if(s)spendSheet(s)},key(e){if(e.key==='Enter'||e.ctrlKey||e.altKey||e.metaKey||!on())return false;if(/^\d$/.test(e.key)&&!e.target.closest?.('input,textarea')){line.focus();line.value+=e.key;line.dispatchEvent(new Event('input'));e.preventDefault();return true}return false},resize(){if(on())shelf(money())}};
}
