'use strict'
// A working notch for the page: the app's shape, springs and panels, with sample content. Nothing typed here leaves the page.
{
const drift=globalThis.drift={};const root=$('#island'),shell=$('.shell',root),ear=12,HEAD=48
const el=(tag,cls='',props={},...kids)=>{const e=document.createElement(tag);if(cls)e.className=cls;for(const [k,v] of Object.entries(props))k.startsWith('on')?e.addEventListener(k.slice(2),v):k.includes('-')||k==='role'?e.setAttribute(k,v):e[k]=v;e.append(...kids.flat().filter(k=>k!=null&&k!==false));return e}
const ic=name=>{const e=el('i','',{'aria-hidden':'true'});e.innerHTML=icons[name]||'';return e}
const btn=(name,label,fn,cls='')=>el('button','icon '+cls,{type:'button','aria-label':label,title:label,onclick:fn},ic(name))
const pad=n=>String(n).padStart(2,'0'),clock=s=>pad(Math.floor(s/60))+':'+pad(Math.floor(s%60))
// The cat does what you do: it listens, reads, counts and so on. Each picture is a short loop drawn by the app.
const film=(size,kind)=>`assets/pet/${size}-${kind}${calm?'-still':''}.webp`,cats=size=>el('img',size==='body'?'pet':'cat',{src:film(size,'rest'),alt:'',width:size==='body'?150:72,height:size==='body'?165:66})
const set={h24:true,seconds:false,bounce:'subtle'}
const days='Sun Mon Tue Wed Thu Fri Sat'.split(' '),months='Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec'.split(' ')
const now=()=>{const d=new Date(),h=set.h24?pad(d.getHours()):d.getHours()%12||12;return h+':'+pad(d.getMinutes())+(set.seconds?':'+pad(d.getSeconds()):'')}

const pet=cats('body')
// Songs. The covers are original art and nothing plays out loud.
const songs=[
 {name:'City Lights',by:'Drift',kind:'Night drive',art:'assets/cover-lights.jpg',long:202,glow:'#4a1620',tone:'#ff8a5c'},
 {name:'Afterglow',by:'Drift',kind:'Ambient',art:'assets/cover-afterglow.jpg',long:168,glow:'#4a2110',tone:'#ff9a5a'},
 {name:'Last Train Home',by:'Drift',kind:'Lo-fi',art:'assets/cover-train.jpg',long:215,glow:'#36205a',tone:'#f59a8c'}]
const tune={i:0,at:71,on:true,liked:new Set()}
const timer={total:1500,left:1500,on:false,live:false,task:0}
const tasks=[{t:'Review the new artwork'},{t:'Call Sam about Friday'},{t:'Export the final mix',done:true}]
const notes=[{t:'Use the night cover for City Lights',pin:true},{t:'Book the train before Thursday'}]
const files=[{t:'cover-lights.jpg'},{t:'Launch notes.md'}]
const clips=[{t:'https://phosphoricons.com',pin:true},{t:'Meeting moved to Thursday 15:30'}]
let water=3,muted=false,meals=0,fun=0,whim='',seenAt=Date.now()

// Closed notch
const face={art:el('img','mini',{alt:'',width:22,height:22}),name:el('span','grow'),bars:el('span','bars','',...[0,1,2,3].map(()=>el('b'))),time:el('span','num'),cat:cats('head'),date:el('span','soft')}
const lid=el('button','lid',{type:'button',id:'lid','aria-label':'Open the notch','aria-expanded':'false','aria-controls':'panels-open'})

// Open notch
const tabs=[['Music','music-notes'],['Focus','timer'],['Tasks','list-checks'],['Notes','note-pencil'],['Shelf','tray'],['Clipboard','clipboard-text'],['Tools','squares-four'],['Settings','gear-six']]
const within={Weather:'Tools',Calendar:'Tools',Companion:'Tools'}
const pill=el('span','pill',{'aria-hidden':'true'}),strip=el('div','strip',{role:'tablist','aria-label':'Drift panels'},pill)
const tabOf={};for(const [name,icon] of tabs){const b=tabOf[name]=el('button','tab',{type:'button',role:'tab','aria-label':name,title:name,'aria-selected':'false',tabIndex:-1,onclick:()=>show(name)},ic(icon));strip.append(b)}
const headCat=cats('head'),headDate=el('span','date'),body=el('div','open',{id:'panels-open',inert:true},el('div','head','',el('button','who',{type:'button','aria-label':'Open the companion',onclick:()=>show('Companion')},headCat),headDate,strip))
const panes={};const pane=(name,...kids)=>{const p=panes[name]=el('div','pane '+name.toLowerCase(),{role:'tabpanel','aria-label':name,inert:true},...kids);body.append(p);return p}
shell.append(el('div','glow'),lid,body)

// Music
const m={art:el('img','cover',{alt:'',width:122,height:122}),name:el('b','title'),by:el('span','soft'),like:btn('heart','Like this song',()=>{const l=tune.liked;l.has(tune.i)?l.delete(tune.i):l.add(tune.i);drawTune()},'like'),
 bar:el('input','seek',{type:'range',min:0,step:1,'aria-label':'Position in the song',oninput:()=>{tune.at=+m.bar.value;tickTune()}}),a:el('span','num soft'),z:el('span','num soft'),
 play:btn('pause-fill','Pause',()=>{tune.on=!tune.on;drawTune()},'main'),next:el('span','soft grow'),
 water:el('button','chip',{type:'button','aria-label':'Log a glass of water',onclick:()=>{water=water%8+1;m.glass.textContent=water+'/8'}},ic('drop')),glass:el('span','num','','3/8'),
 sound:btn('speaker-high','Mute',()=>{muted=!muted;m.sound.replaceChildren(ic(muted?'speaker-slash':'speaker-high'));m.sound.setAttribute('aria-label',muted?'Unmute':'Mute')})}
m.water.append(m.glass)
const skip=n=>{tune.i=(tune.i+n+songs.length)%songs.length;tune.at=0;tune.on=true;drawTune(n)}
pane('Music',el('div','now','',m.art,el('div','side','',el('div','line','',el('div','grow','',m.name,m.by),m.like),m.bar,el('div','line tiny','',m.a,m.z),el('div','line center','',btn('skip-back-fill','Previous song',()=>skip(-1)),m.play,btn('skip-forward-fill','Next song',()=>skip(1))))),
 el('div','foot line','',m.next,m.sound,el('button','chip',{type:'button',onclick:()=>show('Weather'),'aria-label':'Open the weather'},ic('cloud-sun'),el('span','num','','18°')),m.water))
function tickTune(){const s=songs[tune.i];m.bar.value=tune.at;m.bar.style.setProperty('--at',tune.at/s.long*100+'%');m.a.textContent=clock(tune.at);m.z.textContent=clock(s.long)}
function drawTune(dir=0){
 const s=songs[tune.i];m.bar.max=s.long;m.art.src=face.art.src=s.art;m.art.alt=`Cover of ${s.name}`;m.name.textContent=face.name.textContent=s.name;m.by.textContent=s.by+', '+s.kind
 m.next.textContent='Up next: '+songs[(tune.i+1)%songs.length].name;m.play.replaceChildren(ic(tune.on?'pause-fill':'play-fill'));m.play.setAttribute('aria-label',tune.on?'Pause':'Play')
 const l=tune.liked.has(tune.i);m.like.replaceChildren(ic(l?'heart-fill':'heart'));m.like.classList.toggle('on',l);m.like.setAttribute('aria-pressed',l)
 root.style.setProperty('--glow',s.glow);root.style.setProperty('--tone',s.tone)
 if(dir&&!calm)for(const a of [m.art,m.name,m.by])a.animate([{opacity:0,transform:`translateX(${dir*18}px) scale(.96)`},{opacity:1,transform:'none'}],{duration:420,easing:'cubic-bezier(.16,1,.3,1)'})
 tickTune();idle()
}

// Focus
const f={time:el('b','big num'),word:el('span','soft'),task:el('button','plate wide',{type:'button',onclick:()=>{timer.task++;drawTimer()}}),play:btn('play-fill','Start the timer',()=>{timer.on=!timer.on;timer.live=true;drawTimer()},'main'),stop:btn('stop-fill','Stop the timer',()=>{timer.on=timer.live=false;timer.left=timer.total;drawTimer()},'round'),sets:el('div','sets'),num:el('span','num'),ring:el('div','ring')}
f.ring.innerHTML='<svg viewBox="0 0 120 120" aria-hidden="true"><circle cx="60" cy="60" r="54"/><circle class="arc" cx="60" cy="60" r="54" pathLength="100"/></svg>';f.ring.append(el('div','mid','',f.time,f.word))
const preset=n=>{timer.total=timer.left=clamp(n,1,180)*60;timer.on=timer.live=false;drawTimer()}
for(const n of [5,15,25,50])f.sets.append(el('button','plate',{type:'button',onclick:()=>preset(n)},n+' min'))
const week=el('div','week','',...[18,42,58,23,0,49,35].map((v,i)=>{const d=new Date(Date.now()-(6-i)*864e5),b=el('b');b.style.height=Math.max(3,v)+'px';return el('span',i===6?'today':'','',b,days[d.getDay()][0])}))
pane('Focus',el('div','trio','',f.ring,el('div','mid2','',f.task,el('div','line center','',f.play,f.stop)),el('div','','',el('div','line','',el('b','grow','','Last 7 days')),week)),
 el('div','line','',f.sets,el('span','grow'),btn('minus','One minute less',()=>preset(timer.total/60-1),'round'),f.num,btn('plus','One minute more',()=>preset(timer.total/60+1),'round')))
function drawTimer(){
 const todo=tasks.filter(t=>!t.done),t=todo.length?todo[timer.task%todo.length].t:'No task';f.time.textContent=clock(timer.left);f.word.textContent=timer.left<=0?'Done':timer.live&&!timer.on?'Paused':'Focus';f.task.textContent=t;f.num.textContent=timer.total/60
 f.play.replaceChildren(ic(timer.on?'pause-fill':'play-fill'));f.play.setAttribute('aria-label',timer.on?'Pause the timer':'Start the timer');f.stop.disabled=!timer.live
 $('.arc',f.ring).style.strokeDasharray=`${timer.left/timer.total*100} 100`;[...f.sets.children].forEach(b=>b.classList.toggle('on',parseInt(b.textContent)*60===timer.total));idle()
}

// Tasks, notes, shelf and clipboard are lists with different buttons.
function list(name,items,o){
 const count=el('span','soft num'),rows=el('div','rows'),field=o.add&&el('input','field',{type:'text',maxLength:60,placeholder:o.hint,'aria-label':o.add,onkeydown:e=>{if(e.key==='Enter'&&field.value.trim()){items.unshift({t:field.value.trim()});field.value='';draw(true)}if(e.key==='Escape'){e.stopPropagation();field.hidden=true;tabOf[name].focus()}}})
 if(field)field.hidden=true
 const acts=o.add?el('button','plate on',{type:'button',onclick:()=>{field.hidden=!field.hidden;if(!field.hidden)field.focus()}},o.add):el('button','plate',{type:'button',onclick:()=>{items.length=0;draw()}},'Clear')
 pane(name,el('div','line top','',el('b','grow','',name+' ',count),acts),field,rows)
 function draw(fresh){
  count.textContent=items.length;rows.replaceChildren(...items.length?items.map((x,i)=>{
   const row=el('div','row'+(x.done?' done':''),'',o.lead(x,draw),el('span','text','',x.t),...(o.extra?o.extra(x):[]),btn('x','Remove '+x.t,()=>{items.splice(i,1);draw()}))
   if(fresh&&!i&&!calm)row.animate([{opacity:0,transform:'translateY(-10px)'},{opacity:1,transform:'none'}],{duration:380,easing:'cubic-bezier(.16,1,.3,1)'})
   return row}):[el('p','empty soft','',o.empty)]);drawTimer();fit()
 }
 return draw
}
const pin=(x,draw)=>btn(x.pin?'push-pin-fill':'push-pin',x.pin?'Unpin':'Pin',()=>{x.pin=!x.pin;draw()},x.pin?'mint':'')
const copy=x=>{const b=btn('copy','Copy',()=>{navigator.clipboard?.writeText(x.t).catch(()=>{});b.replaceChildren(ic('check'));setTimeout(()=>b.replaceChildren(ic('copy')),1200)});return b}
let ready=false;const fit=()=>{if(ready)size()}
const drawTasks=list('Tasks',tasks,{add:'New task',hint:'What needs doing?',empty:'Nothing left to do.',lead:(x,d)=>btn(x.done?'check-circle-fill':'circle',x.done?'Mark as not done':'Mark as done',()=>{x.done=!x.done;d()},x.done?'mint':''),extra:x=>[!x.done&&btn('timer','Focus on '+x.t,()=>{timer.task=tasks.filter(t=>!t.done).indexOf(x);preset(25);timer.on=timer.live=true;drawTimer();show('Focus')})]})
const drawNotes=list('Notes',notes,{add:'New note',hint:'Write a note',empty:'No notes yet.',lead:pin,extra:x=>[copy(x)]})
const drawShelf=list('Shelf',files,{empty:'Drop files on the notch to park them here.',lead:()=>el('span','icon','',ic('file'))})
const drawClips=list('Clipboard',clips,{empty:'Copy some text on this page and it lands here.',lead:pin,extra:x=>[copy(x)]})

// Tools and their pages
const tile=(icon,name,note,fn)=>el('button','tile',{type:'button',onclick:fn},ic(icon),el('span','grow','',name),el('span','soft','',note))
pane('Tools',el('div','tiles','',tile('cloud-sun','Weather','18°',()=>show('Weather')),tile('calendar-dots','Calendar',String(new Date().getDate()),()=>show('Calendar')),tile('paw-print','Companion','Miso',()=>show('Companion')),tile('bell','Try an alert','',()=>{notice(ask)})))
{
 const t=[18,17,16,15,14,14,13,12,12],kind=['cloud-sun','cloud-sun','cloud-rain','cloud-rain','cloud','cloud','cloud-moon','moon-stars','moon-stars'],x=i=>i*50+25,y=v=>(18-v)*5+8,h=new Date().getHours()
 const svg=document.createElementNS('http://www.w3.org/2000/svg','svg');svg.setAttribute('viewBox','0 0 450 56');svg.setAttribute('aria-hidden','true');svg.innerHTML=`<path class="under" d="M${x(0)} ${y(t[0])}${t.slice(1).map((v,i)=>`S${x(i+1)-25} ${y(v)} ${x(i+1)} ${y(v)}`).join('')}L${x(8)} 56L${x(0)} 56Z"/><path class="curve" d="M${x(0)} ${y(t[0])}${t.slice(1).map((v,i)=>`S${x(i+1)-25} ${y(v)} ${x(i+1)} ${y(v)}`).join('')}"/>`
 pane('Weather',el('div','line','',el('i','sun'),el('b','big','','18°'),el('div','grow','',el('b','','','Lisbon'),el('div','soft','','Partly cloudy, feels 17°'))),el('div','hours','',...t.map((v,i)=>el('span','','',ic(kind[i]),v+'°'))),svg,el('div','hours soft num','',...t.map((v,i)=>el('span','','',i?pad((h+i)%24):'Now'))),el('p','soft tiny','','Sample forecast. The app uses your city.'))
 $('.sun',panes.Weather).innerHTML=icons['cloud-sun']
 const d=new Date(),first=(new Date(d.getFullYear(),d.getMonth(),1).getDay()+6)%7,n=new Date(d.getFullYear(),d.getMonth()+1,0).getDate()
 pane('Calendar',el('div','cal','',el('div','','',el('b','','',d.toLocaleString('en',{month:'long'})+' '+d.getFullYear()),el('div','dates num','',...'MTWTFSS'.split('').map(k=>el('span','soft','',k)),...Array(first).fill().map(()=>el('span')),...Array(n).fill().map((_,i)=>el('span',i+1===d.getDate()?'today':'','',String(i+1))))),el('div','next','',el('b','','','Up next'),...tasks.slice(0,2).map((k,i)=>el('p','','',k.t,el('span','soft','',days[d.getDay()]+' '+(set.h24?['19:00','20:30']:['7:00','8:30'])[i]))))))
 pet.alt='Miso, a pixel art cat';const bar=el('span','level'),say=el('span','soft')
 const act=(text,frames,kind)=>{fun=Math.min(100,fun+14);bar.style.setProperty('--k',fun/100);say.textContent=text;whim=kind;mood();clearTimeout(act.t);act.t=setTimeout(()=>{whim='';mood()},2600);if(!calm)pet.animate(frames,{duration:620,easing:'cubic-bezier(.3,1.5,.5,1)'})}
 say.textContent='Level 1, waiting for a pat'
 pane('Companion',el('div','den','',pet,el('div','','',el('b','title','','Miso'),say,bar,el('div','line','',btn('heart-fill','Pat Miso',()=>act('Purring',[{transform:'none'},{transform:'scale(1.08,.94)'},{transform:'none'}],'happy'),'round'),btn('fish','Feed Miso',()=>act(++meals+(meals>1?' meals today':' meal today'),[{transform:'none'},{transform:'translateY(5px) scale(1.04,.97)'},{transform:'none'}],'eat'),'round'),btn('basketball','Play with Miso',()=>act('Again!',[{transform:'none'},{transform:'translateY(-22px) rotate(-5deg)'},{transform:'none'}],'play'),'round')))))
 const pick=(label,opts,get,put)=>{const g=el('div','pick2',{role:'group','aria-label':label});const draw=()=>g.replaceChildren(...opts.map(([name,v])=>el('button',get()===v?'on':'',{type:'button','aria-pressed':String(get()===v),onclick:()=>{put(v);draw();beat()}},name)));draw();return el('div','line opt','',el('span','grow','',label),g)}
 pane('Settings',pick('Time',[['24 hours',true],['12 hours',false]],()=>set.h24,v=>set.h24=v),pick('Seconds',[['Off',false],['On',true]],()=>set.seconds,v=>set.seconds=v),pick('Bounce',[['None','none'],['Subtle','subtle'],['Playful','playful']],()=>set.bounce,v=>{set.bounce=v;H.vel+=420;wake()}),el('p','soft tiny','','A few of the choices in the app. Pause the song to see the clock.'))
}

// The second notch
const second=$('.second',root),ask={icon:'terminal-window',who:'Claude Code',title:'Run a command',code:'npm run build',choose:true},done={icon:'check',who:'Claude Code',title:'Finished',text:'The login page is live and all 41 tests pass.'}
const N={w:new Spring(120,230,23),h:new Spring(0,260,24),x:new Spring(0,230,24),y:new Spring(0,260,26)};let card=null,cardTimer=0
function notice(n,hold=n.choose?16000:5200){
 const close=()=>{card=null;mood();second.inert=true;second.classList.remove('in');clearTimeout(cardTimer);wake()}
 const reply=t=>{notice({icon:'check',who:'Claude Code',title:t,text:t==='Allowed'?'Claude carries on.':'Claude was told no.'},1700)}
 second.replaceChildren(el('div','card','',el('span','badge','',ic(n.icon)),el('div','grow','',el('span','soft tiny','',n.who),el('b','','',n.title),n.text&&el('p','soft','',n.text)),btn('x','Close the alert',close)),n.code?el('code','','',n.code):'',n.choose?el('div','line end','',el('button','plate no',{type:'button',onclick:()=>reply('Denied')},'Deny'),el('button','plate yes',{type:'button',onclick:()=>reply('Allowed')},'Allow')):'')
 if(!card){N.w.v=120;N.h.v=0;N.x.v=0;N.y.v=0}
 card={h:second.scrollHeight,ask:n.choose};mood();second.inert=false;second.classList.add('in');clearTimeout(cardTimer);cardTimer=setTimeout(close,hold);second.onpointerenter=()=>clearTimeout(cardTimer);second.onpointerleave=()=>{clearTimeout(cardTimer);if(card)cardTimer=setTimeout(close,2600)};wake()
}

// Shape and movement
const W=new Spring(176,250,25),H=new Spring(0,280,24),T=new Spring(0,420,32);let open=false,tab='Music',on=false,last=0,shut=0
const full=()=>Math.min(500,innerWidth-2*ear-4)
function hang(w,h,c){const r=Math.min(h*.46,w<260?16:32),a=c-w/2,b=c+w/2,e=Math.min(ear,Math.max(1,h-r));return `path('M${a-ear} 0C${a-3} 0 ${a} 3 ${a} ${e}L${a} ${h-r}C${a} ${h-r*.3} ${a+r*.3} ${h} ${a+r} ${h}L${b-r} ${h}C${b-r*.3} ${h} ${b} ${h-r*.3} ${b} ${h-r}L${b} ${e}C${b} 3 ${b+3} 0 ${b+ear} 0Z')`}
function paint(){
 const w=Math.max(60,W.v),h=Math.max(0,H.v);shell.style.clipPath=hang(w,h,shell.clientWidth/2);pill.style.transform=`translateX(${T.v}px) scaleX(${1+Math.min(.35,Math.abs(T.vel)/2600)})`
 drift.follow?.(w,h)
 const c=second.clientWidth/2;second.style.transform=`translate(${N.x.v-c}px,${N.y.v}px)`
 second.style.clipPath=N.y.v>6?`inset(0 ${Math.max(0,c-N.w.v/2)}px ${Math.max(0,second.clientHeight-N.h.v)}px round 24px)`:hang(N.w.v,Math.max(0,N.h.v),c);second.style.visibility=N.h.v>1?'visible':'hidden'
}
function aim(){
 if(!card){N.h.to=0;N.w.to=120;N.x.to=0;N.y.to=0;return}
 const w=Math.min(332,innerWidth-20),side=W.to/2+ear*2+w/2+2,fits=innerWidth/2+side+w/2+ear<innerWidth-6;N.w.to=w;N.h.to=card.h;N.x.to=fits?side:0;N.y.to=fits?0:H.to+10
}
function frame(t){
 const dt=Math.min(.034,(t-last)/1000||.016);last=t;aim();let go=false
 for(const s of [W,H,T,N.w,N.h,N.x,N.y])if(calm){s.v=s.to;s.vel=0}else go=s.step(dt,1,s===T?'subtle':set.bounce)||go
 paint();on=go;if(go)requestAnimationFrame(frame)
}
function wake(){if(!on){on=true;last=performance.now();requestAnimationFrame(frame)}}
function idle(){
 const run=timer.live;lid.classList.toggle('run',run)
 lid.classList.toggle('tune',!run&&tune.on)
 if(run)lid.replaceChildren(face.cat,el('span','soft grow','',timer.left<=0?'Done':timer.on?'Focus':'Paused'),el('span','num','',clock(timer.left)))
 else if(tune.on)lid.replaceChildren(face.art,face.cat,face.bars)
 else lid.replaceChildren(face.time,face.cat,face.date)
 mood();size()
}
function mood(){
 const page={Tasks:'tasks',Notes:'writing',Shelf:'files',Clipboard:'clip',Weather:'sun',Calendar:'calendar'}[tab],busy=timer.live&&timer.on?'focus':tune.on?'music':Date.now()-seenAt>60000?'nap':'rest',kind=whim||card?.ask&&'alert'||open&&page||busy
 for(const [img,size,k] of [[face.cat,'head',kind],[headCat,'head',kind],[pet,'body',whim||busy]]){const src=film(size,k);if(img.dataset.src!==src){img.dataset.src=src;img.src=src}}
}
function size(){
 if(!ready)return
 const closed=innerWidth<480?146:timer.live?176:tune.on?194:200+(set.seconds?26:0);lid.style.width=closed+'px';W.to=open?full():closed;H.to=open?HEAD+panes[tab].offsetHeight:36;T.to=tabOf[within[tab]||tab].offsetLeft;wake()
}
function show(name){
 const order=[...tabs.map(t=>t[0])],a=order.indexOf(within[tab]||tab),b=order.indexOf(within[name]||name),dir=name===tab?0:b===a?(within[name]?1:-1):Math.sign(b-a)
 for(const [k,p] of Object.entries(panes)){const me=k===name;p.classList.toggle('on',me);p.inert=!me;p.style.setProperty('--dir',me?0:k===tab?-dir:dir)}
 if(dir&&!calm)panes[name].animate([{transform:`translateX(${dir*34}px)`,opacity:0,filter:'blur(7px)'},{transform:'none',opacity:1,filter:'blur(0)'}],{duration:400,easing:'cubic-bezier(.16,1,.3,1)'})
 tab=name;mood();for(const [k,t] of Object.entries(tabOf)){const me=k===(within[name]||name);t.setAttribute('aria-selected',String(me));t.tabIndex=me?0:-1}
 root.classList.toggle('lit',name==='Music');size()
}
function setOpen(v,focus){
 clearTimeout(shut);if(v===open)return;open=v;seenAt=Date.now();mood();root.classList.toggle('is-open',v);body.inert=!v;lid.inert=v;lid.setAttribute('aria-expanded',String(v));for(const b of $$('[data-notch]'))b.textContent=v?'Close the notch':'Open the notch'
 if(v&&focus)tabOf[within[tab]||tab].focus({preventScroll:true});if(!v&&focus)lid.focus({preventScroll:true});size()
}

// Hover with a mouse, tap on a phone, keys everywhere.
root.addEventListener('pointerenter',()=>clearTimeout(shut));shell.addEventListener('pointerenter',e=>{if(e.pointerType==='mouse')setOpen(true)})
shell.addEventListener('pointerleave',e=>{if(e.pointerType==='mouse'&&!shell.contains(document.activeElement?.closest('input[type=text]')))shut=setTimeout(()=>setOpen(false),320)})
lid.addEventListener('click',e=>setOpen(true,e.detail===0));document.addEventListener('pointerdown',e=>{if(open&&!root.contains(e.target)&&!e.target.closest('[data-notch]'))setOpen(false)})
for(const b of $$('[data-notch]'))b.addEventListener('click',()=>setOpen(!open))
addEventListener('keydown',e=>{if(e.key==='Escape'&&open)setOpen(false,true)})
strip.addEventListener('keydown',e=>{const d={ArrowRight:1,ArrowLeft:-1}[e.key];if(d){const i=tabs.findIndex(t=>t[0]===(within[tab]||tab));show(tabs[(i+d+tabs.length)%tabs.length][0]);tabOf[tab].focus()}})
// Real files show up by name. Nothing is uploaded.
const dragging=e=>[...(e.dataTransfer?.types||[])].includes('Files')
root.addEventListener('dragover',e=>{if(dragging(e)){e.preventDefault();setOpen(true);if(tab!=='Shelf')show('Shelf')}})
root.addEventListener('drop',e=>{if(dragging(e)){e.preventDefault();files.unshift(...[...e.dataTransfer.files].slice(0,4).map(f=>({t:f.name})));files.length=Math.min(files.length,5);drawShelf(true)}})
document.addEventListener('copy',()=>{const t=String(getSelection()).trim().slice(0,80);if(t&&clips[0]?.t!==t){clips.unshift({t});clips.length=Math.min(clips.length,5);drawClips(true)}})

function beat(){const d=new Date();face.time.textContent=now();face.date.textContent=days[d.getDay()]+' '+d.getDate();headDate.textContent=`${days[d.getDay()]}, ${months[d.getMonth()]} ${d.getDate()}`;size()}
let was=Date.now();setInterval(()=>{
 const t=Date.now(),s=(t-was)/1000;was=t;beat()
 if(tune.on){tune.at+=s;if(tune.at>=songs[tune.i].long)skip(1);else tickTune()}
 if(timer.on){timer.left=Math.max(0,timer.left-s);if(!timer.left){timer.on=false;notice({icon:'timer',who:'Focus',title:'Time is up',text:'Take a short break.'})}drawTimer()}
},1000)
new ResizeObserver(()=>size()).observe(root);document.fonts?.ready.then(()=>size())
drawTune();drawTasks();drawNotes();drawShelf();drawClips();show('Music');ready=true;beat();W.v=120;idle()
// One alert, once, after the visitor has had time to look around.
if(innerWidth>1180)setTimeout(()=>{if(!open&&!card&&!document.hidden)notice(done)},7000)
Object.assign(drift,{show,open:setOpen,notice:()=>notice(ask),edge:()=>[Math.max(60,W.v),Math.max(0,H.v)],isOpen:()=>open,tug:n=>{H.vel+=n;wake()}})
}
