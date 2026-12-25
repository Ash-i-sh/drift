// The Calm page: a dandelion that breathes, a few quiet minutes with words beside it, and music and places that go on when one leaves.
import {el,icon,button,card,chips} from '../ui.js';
import {clamp} from '../springs.js';
import {gust} from '../gust.js';
import {lay,read,wordsAt,again,breaths,choose} from '../calm.js';
import {field,evening,place as spot,rain,sea,fire,night,piano} from '../objects/field.js';

// ---- the places: the name in sound.js, what it is called here, its card, its picture
const PLACES=[['piano','Piano','wood',piano],['rain','Rain','mist',rain],['waves','Sea','sand sea',sea],['fire','Fire','ember',fire],['night','Night','night dark',night]],NAME=Object.fromEntries(PLACES.map(([k,n])=>[k,n]));
const LOUD=.7,FADES=[[0,'Never'],[15,'15 minutes'],[30,'30 minutes'],[60,'1 hour']],WHY={soon:'Something begins soon. A minute still fits.',night:'It is late. This one takes the light with it.',long:'That was a long time in one place.','':'What would do you good now?'};
const mins=s=>s<60?`${s} seconds`:s===60?'1 minute':`${Math.round(s/60)} minutes`,list=a=>{const t=a.length<2?a.join(''):a.slice(0,-1).join(', ')+' and '+a.at(-1);return t.charAt(0)+t.slice(1).toLowerCase()};
/** The choice as Drift keeps it: "rain:60 -waves:80" is a rain that was on and a sea that was not, with their loudness. "silent": the sessions without sound. */
const write=(mix,keys)=>keys.filter(k=>mix[k].was||mix[k].loud!==LOUD).map(k=>`${mix[k].was?'':'-'}${k}:${Math.round(mix[k].loud*100)}`).join(' ');
function remember(mix,text){for(const w of String(text||'').split(/\s+/)){const [,off,k,n]=/^(-?)([a-z]+)(?::(\d+))?$/.exec(w)||[];if(mix[k]){mix[k].was=!off;mix[k].loud=n?clamp(+n/100,.05):LOUD}}}

const NS='http://www.w3.org/2000/svg',shape=(name,attrs)=>{const e=document.createElementNS(NS,name);for(const k in attrs)e.setAttribute(k,attrs[k]);return e};
/** The triangle everybody knows. The icon called "play" in icons.js is a ball. */
const GO=()=>{const s=shape('svg',{viewBox:'0 0 24 24',fill:'currentColor','aria-hidden':'true',class:'icon'});s.append(shape('path',{d:'M8 5.6c0-1.1 1.2-1.8 2.1-1.2l9.1 6.3c.9.6.9 2 0 2.6l-9.1 6.3c-.9.6-2.1-.1-2.1-1.2z'}));return s};

export async function create(root,ctx){
  const {state,stage}=ctx,html=document.documentElement,SESSIONS=(await (await fetch(new URL('../sessions.json',import.meta.url))).json()).sessions,find=id=>SESSIONS.find(a=>a.id===id)||SESSIONS.find(a=>a.id==='longout'),clock=()=>performance.now()/1000;
  let shown=false,mine=false,pick={id:'longout',seconds:300,why:''},run=null,loop=0,breeze=.15,shake=0;

  // ==== the flower and the minutes beside it
  const rest=el('section','card w12 rest','',{'aria-label':'Rest a little'}),skies=[el('canvas','sky'),el('canvas','sky dark')],living=el('canvas','flower'),dim=el('div','dim'),light={get night(){return ctx.isNight()},wind:()=>clamp(breeze+shake),sink:0};for(const c of [...skies,living])c.setAttribute('aria-hidden','true');
  const flower=field(light),air=stage.add(living,flower,{owner:rest});
  const side=el('div','choose'),why=el('p','why'),needs=el('fieldset','needs'),what=el('p','what'),many=el('div','lengths'),begin=button('Begin',()=>start(pick.id,pick.seconds),{kind:'go begin'}),hear=button('With sound',()=>{mix.silent=!mix.silent;keep();heard()},{kind:'soft hear'}),foot=el('div','foot'),today=el('p','today');
  needs.append(el('legend','sr','What do you need?'));const radios=SESSIONS.map(s=>{const l=el('label'),i=el('input','','',{type:'radio',name:'need',value:s.id});i.addEventListener('change',()=>{mine=true;choice(s.id,s.lengths[0])});l.append(i,el('span','name',s.name),el('small','',''));needs.append(l);return i});
  foot.append(begin,hear);side.append(el('h1','','Rest a little'),why,needs,what,many,foot,today);
  // ---- while it runs: the words, and a ring that grows shorter without a number
  const RING=2*Math.PI*30,ring=shape('svg',{viewBox:'0 0 66 66','aria-hidden':'true'}),arc=[0,1].map(n=>{const c=shape('circle',{cx:33,cy:33,r:30});if(n)c.style.strokeDasharray=RING;ring.append(c);return c})[1];
  const words=el('p','words','',{role:'status','aria-live':'polite'}),hold=button('Hold on',()=>pause(),{kind:'round hold',name:'pause'}),end=button('End',()=>stop(),{kind:'soft end'}),held=el('div','held'),during=el('div','during');held.append(ring,hold);const under=el('div','under');under.append(held,end);during.append(words,under);
  rest.append(...skies,living,dim,side,during);
  /** The evening is painted once for every size, the night when it is needed. */
  function paint(){const b=rest.getBoundingClientRect(),w=Math.round(rest.clientWidth),h=Math.round(rest.clientHeight),z=Math.min(2,devicePixelRatio||1);if(!w||!h||!b.width)return;skies.forEach((c,n)=>{const key=[w,h,z].join();if(c.key===key||n&&!ctx.isNight()&&!run)return;c.key=key;c.width=w*z;c.height=h*z;const g=c.getContext('2d');g.setTransform(z,0,0,z,0,0);evening(g,w,h,spot(w,h),!!n)});dusk()}
  const dusk=()=>{const v=ctx.motion?flower.dusk:run?.dusk??(ctx.isNight()?1:0);skies[1].style.opacity=v.toFixed(3)};
  function choice(id,seconds){
    const s=find(id);pick={...pick,id:s.id,seconds:s.lengths.includes(seconds)?seconds:s.lengths[0]};for(const r of radios){r.checked=r.value===s.id;r.parentNode.toggleAttribute('data-on',r.checked);/* :has(:checked) comes one key too late */const m=find(r.value);r.parentNode.lastChild.textContent=mins(r.checked?pick.seconds:m.lengths[0])}what.textContent=s.what;
    many.replaceChildren(...(s.lengths.length>1?[chips([...s.lengths].sort((a,b)=>a-b).map(n=>[n,mins(n)]),pick.seconds,n=>{mine=true;choice(s.id,n)},'How long').root]:[]));
  }
  function start(id,seconds){
    if(run)stop();const s=find(id);seconds=s.lengths.includes(seconds)?seconds:s.lengths.reduce((a,b)=>Math.abs(b-seconds)<Math.abs(a-seconds)?b:a);const plan=lay(s,{seconds,silent:mix.silent||busy()==='call'});
    run={id:s.id,seconds,plan,t:0,at:clock(),held:false,step:-1,part:'',key:'',lately:0,next:breaths(plan),breath:null,dusk:ctx.isNight()?1:0};run.breath=run.next.next().value;html.dataset.rest='';delete html.dataset.back;html.style.setProperty('--dim',0);document.getElementById('pages').scrollTop=0;paint();
    ctx.act('rest.begin',{session:s.id,seconds}).catch(()=>{});if(!mix.silent&&!busy()){wake();player.feel=manners.hears(song(),clock()).touch;player.rest(s.sound).catch(()=>{})}sign('pause','Hold on');hold.focus({preventScroll:true});clearInterval(loop);loop=setInterval(beat,100);beat();
  }
  /** One look at the clock: the words, the flower, the ring and the sound all follow from the same second. */
  function beat(){
    const now=clock();if(!run)return;if(run.held){run.at=now;return}if(!run.dark)run.t+=Math.min(1.5,now-run.at);run.at=now;const {plan,t}=run,r=read(plan,t),a=r.a;
    if(r.done&&!run.dark){if(run.id==='lastlight'){told();run.dark=true;words.dataset.off='';under.dataset.off=''}else return stop(true)}
    const w=run.dark?{text:'',on:false}:wordsAt(plan,t,!ctx.motion||t<run.lately);if(w.on&&w.key!==run.key){run.key=w.key;words.textContent=w.text;delete words.dataset.off}else if(!w.on&&!('off' in words.dataset))words.dataset.off='';
    if(r.step!==run.step){run.step=r.step;if(!run.dark){if(a.follow)flower.let(1,true);else if(a.seeds&&a.kind==='words')flower.let(a.seeds);if(a.tone&&!mix.silent&&!busy()&&player)player.bowl({m:57,v:.34}).catch(()=>{});if(!ctx.motion)air.poke()}}
    if(r.part!==run.part){run.part=r.part;if(r.part==='out')flower.let(a.seeds||1);if(!ctx.motion)air.poke()}
    const x=t-a.at;flower.open=r.part?r.level:a.blink?.55+.45*Math.cos(x*2.3):a.open??null;flower.lean=a.circle?.75*Math.sin(x*1.1):a.lean||0;flower.tall=a.circle?.45+.45*Math.cos(x*1.1):a.tall||0;shake=a.shake?.55+.35*Math.sin(x*7):0;
    run.dusk=Math.max(ctx.isNight()?1:0,r.land.night);flower.dusk=run.dusk;light.sink=t/plan.total;html.style.setProperty('--dim',(run.dark?1:r.land.dim).toFixed(3));arc.style.strokeDashoffset=(RING*Math.min(1,t/plan.total)).toFixed(1);if(!ctx.motion||run.t<.2)dusk();
    if(player?.over&&!run.held)while(run.breath&&run.breath.at<t+.7){const b=run.breath;run.breath=run.next.next().value;if(b.at>t-.3)player.breath(b.shape,player.clock()+b.at-t).catch(()=>{})}
  }
  const sign=(name,label)=>{hold.replaceChildren(name==='play'?GO():icon(name));hold.title=label;hold.setAttribute('aria-label',label)};
  function pause(){
    if(!run||run.dark)return;beat();run.held=!run.held;if(run.held){player?.engine?.exhale(.6);flower.rest();flower.dusk=run.dusk;shake=0;sign('play','Go on');words.textContent='Take your time.';delete words.dataset.off;run.key='held'}
    else{run.t=again(run.plan,run.t);run.lately=run.t+22;run.key='';run.part='';run.next=breaths(run.plan);do run.breath=run.next.next().value;while(run.breath&&run.breath.at<run.t-.05);sign('pause','Hold on');run.at=clock();beat()}
  }
  /** Drift keeps what was really rested, once. */
  function told(){if(run&&!run.told){run.told=true;ctx.act('rest.end',{session:run.id,seconds:Math.round(clamp(run.t>=run.plan.total?run.seconds:run.t,0,3600))}).catch(()=>{})}}
  function stop(whole=false){
    if(!run)return;told();clearInterval(loop);const inside=during.contains(document.activeElement);if(!whole&&!run.dark)flower.let(5);run=null;shake=0;light.sink=0;flower.rest();delete html.dataset.rest;html.dataset.back='';setTimeout(()=>{if(!run)delete html.dataset.back},ctx.motion?1150:0);html.style.setProperty('--dim',0);delete under.dataset.off;words.dataset.off='';setTimeout(()=>{if(!run)words.textContent=''},700);
    if(player?.over)player.rest(null).catch(()=>{});mine=false;offer();if(inside&&shown)begin.focus({preventScroll:true});if(!ctx.motion){dusk();air.poke()}
  }

  // ==== music and places
  const mix={silent:false};for(const [k] of PLACES)mix[k]={on:false,was:false,loud:LOUD};let volume=.8,fade=0,player=null,Sound=null,manners=null,saving=0,own='',until=0,ticking=0;
  const sounds=card({cls:'paper w12 sounds',title:'Music and places',say:' '}),tiles=el('div','places'),bar=el('div','bar'),last=button('',()=>{const any=PLACES.some(([k])=>mix[k].on);for(const [k] of PLACES){if(any)mix[k].on=false;else mix[k].on=mix[k].was}play(!any)},{kind:'go again'}),beside=el('p','beside','',{role:'status',hidden:true}),fades=chips(FADES,0,n=>{fade=n;timer();sayAll()},'How long it plays');
  const slider=(label,cls,value,fn)=>{const i=el('input',cls,'',{type:'range',min:5,max:100,step:1,value,'aria-label':label,title:label}),fill=()=>i.style.setProperty('--v',`${(i.value-5)/95*100}%`);i.addEventListener('input',()=>{fill();fn(+i.value/100)});i.put=v=>{v=Math.round(v*100);if(+i.value!==v&&document.activeElement!==i)i.value=v;fill()};fill();return i};
  const all=slider('How loud everything is','',80,v=>{volume=v;player?.volume(v);keep()}),loud=el('div','all');loud.append(icon('sound'),all);fades.root.classList.add('fade');const wait=el('div','wait');wait.append(icon('moon'),el('span','','Fade out after'),fades.root);bar.append(last,loud,wait);sounds.head.append(beside);sounds.body.append(tiles);sounds.root.insertBefore(bar,sounds.body);
  const pictures={},cards={};
  for(const [k,name,cls,make] of PLACES){
    const box=el('section',`place ${k==='waves'?'':k} ${cls}`,'',{'aria-label':name}),c=el('canvas','','',{'aria-hidden':'true'}),it=pictures[k]=make({get on(){return mix[k].on&&!busy()},get loud(){return mix[k].loud*(.5+.5*volume)},get night(){return ctx.isNight()}});
    const b=button(`Play ${name.toLowerCase()}`,e=>{e.stopPropagation();mix[k].on=!mix[k].on;play(mix[k].on)},{kind:'round play',name:'pause','aria-pressed':'false'}),v=slider(`How loud: ${name.toLowerCase()}`,'',LOUD*100,x=>{mix[k].loud=x;follow(.4);keep()}),f=el('footer');v.addEventListener('click',e=>e.stopPropagation());f.append(b,v);b.replaceChildren(GO());box.append(c,el('h3','',name),f);box.addEventListener('click',()=>b.click());tiles.append(box);
    cards[k]={box,b,v,air:stage.add(c,it,{owner:box,every:k==='fire'?2:1})};
  }
  /** 'call' or 'music' when something else must be heard first. */
  const busy=()=>manners?.held||state.get().song?.call?(state.get().song?.call?'call':'music'):'';
  const names=()=>PLACES.filter(([k])=>mix[k].on).map(([,n])=>n),mood=()=>Sound.moodFor(Math.floor(state.minute()/60),mix.rain.on),song=()=>{const s=state.get().song;return s?.call?{app:'call',call:true}:s?.playing?{app:'music'}:null};
  /** The instruments are made when somebody first wants to hear them. */
  const wake=()=>{if(!player){player=new Sound.Player({volume});player.events(e=>{if(e.kind==='note')pictures.piano.note(e);else if(e.kind==='wave')pictures.waves.wave(e.size);else if(e.kind==='pop')pictures.fire.pop(e.force);else if(e.kind==='chirp')pictures.night.chirp(e.who);else if(e.kind==='over'){for(const [k] of PLACES)mix[k].on=false;manners.closed(clock());clearInterval(ticking);until=0;keep();heard()}})}return player};
  Sound=await import('../sound.js');manners=new Sound.Manners();
  function follow(secs){
    const m=manners.now(clock()),want=k=>mix[k].on?mix[k].loud:0;if(!player)return;player.follow({...m,much:mix.piano.loud**1.3*1.35,scene:m.scene?Sound.placesFor(Object.fromEntries(PLACES.slice(1).map(([k])=>[k,want(k)]))):null,fade:secs??m.fade}).catch(e=>console.error(e));
    clearInterval(ticking);if(PLACES.some(([k])=>mix[k].on))ticking=setInterval(()=>{const was=busy();const now=manners.now(clock());if(mix.piano.on&&!busy()&&now.music&&now.music!==mood()){manners.music=mood();follow()}else if(was!==busy()){follow();heard()}else sayAll()},1000);
  }
  /** Something was switched on or off by hand. */
  function play(asked=false){
    const some=PLACES.slice(1).some(([k])=>mix[k].on),any=some||mix.piano.on;if(asked)wake();manners.hears(song(),clock());manners.music_(mix.piano.on?mood():null,clock());manners.scene_(some?{places:1}:null,clock());if(any)for(const [k] of PLACES)mix[k].was=mix[k].on;
    follow(asked?2.5:1.4);if(any&&!until&&fade)timer();if(!any){until=0;player?.until(0)}keep();heard();
  }
  function timer(){const any=names().length;until=fade&&any?state.minute()+fade:0;if(any)player?.until(fade*60)}
  function keep(){clearTimeout(saving);saving=setTimeout(()=>{const v={music:write(mix,['piano']),scene:write(mix,PLACES.slice(1).map(([k])=>k))+(mix.silent?' silent':''),volume:+volume.toFixed(2)};own=JSON.stringify(v);ctx.act('look.set',{sound:v},t=>{t.look.sound={...t.look.sound,...v}}).catch(()=>{})},350)}
  /** What is kept in Drift comes back as it was, but nothing sounds before it is asked for. */
  function kept(){const s=state.get().look?.sound||{},key=JSON.stringify({music:s.music||'',scene:s.scene||'',volume:s.volume??.8});if(key===own)return;own=key;for(const [k] of PLACES)Object.assign(mix[k],{was:mix[k].on,loud:mix[k].loud});if(/^[a-z]+$/.test(s.music||''))mix.piano.was=true;else remember(mix,s.music);remember(mix,String(s.scene||'').replace('silent',''));mix.silent=/\bsilent\b/.test(s.scene||'');volume=clamp(s.volume??.8,.05);player?.volume(volume);all.put(volume);for(const [k] of PLACES)cards[k].v.put(mix[k].loud);heard()}

  // ==== the small sign on the other pages: what plays, and a way to stop it
  const small=el('div','','',{id:'sounding',role:'group','aria-label':'What you hear',hidden:true}),back=el('button','what','',{type:'button',title:'Open Calm'}),halt=button('Stop the sound',()=>{for(const [k] of PLACES)mix[k].on=false;play()},{kind:'round halt',name:'pause'}),waves=el('span','bars','',{'aria-hidden':'true'}),label=el('span');waves.append(el('i'),el('i'),el('i'));back.append(waves,label);back.addEventListener('click',()=>ctx.go('calm'));small.append(back,halt);document.body.append(small);
  function sayAll(){
    const on=names(),b=on.length?busy():'',ends=until&&player?.goes?`fades out at ${ctx.words.clock(until)}`:'';sounds.say(b==='call'?'Quiet while you are in a call.':b?'Quiet while something else plays.':on.length?`${list(on)}${ends?', '+ends:'. It goes on when you leave this page.'}`:'Press what you like to hear. They play together.');
    const hide=!on.length||ctx.page==='calm'&&shown;if(small.hidden!==hide)small.hidden=hide;html.toggleAttribute('data-sounding',!hide);const t=b?'Quiet for now':list(on);if(!hide&&label.textContent!==t)label.textContent=t;small.toggleAttribute('data-quiet',!!b);
    const s=state.get().song,too=on.length&&!b&&s?.playing&&!s.call,line=b==='call'?'':b?'':too?'Something else is playing too.':'';const key=b+'|'+line;if(beside.dataset.key!==key){beside.dataset.key=key;beside.replaceChildren(...(b==='call'?[el('span','','It comes back after the call.')]:b?[el('span','','Something else is playing.'),button('Play here too',()=>play(true),{kind:'link'})]:line?[el('span','',line),button('Pause it',()=>ctx.act('media.pause',{}).catch(()=>{}),{kind:'link'})]:[]));beside.hidden=!b&&!line}
  }
  function heard(){
    const any=names().length;for(const [k,n] of PLACES){const {b,box,air}=cards[k],on=mix[k].on;if(b.getAttribute('aria-pressed')!==String(on)){b.setAttribute('aria-pressed',String(on));b.setAttribute('aria-label',on?`Stop ${n.toLowerCase()}`:`Play ${n.toLowerCase()}`);b.title=b.getAttribute('aria-label');b.replaceChildren(on?icon('pause'):GO())}box.toggleAttribute('data-on',on);if(!ctx.motion)air.poke()}
    const was=PLACES.filter(([k])=>mix[k].was).map(([,n])=>n);last.textContent=any?'Stop':`Play ${list(was).toLowerCase()}`;last.hidden=!any&&!was.length;last.classList.toggle('soft',!!any);last.classList.toggle('go',!any);
    hear.replaceChildren(icon(mix.silent?'mute':'sound'),el('span','',mix.silent?'Without sound':'With sound'));hear.setAttribute('aria-pressed',String(!mix.silent));hear.title=mix.silent?'Words only':'Soft sounds go with the breath';sayAll();
  }
  root.append(rest,sounds.root);

  // ==== with the page
  /** What fits now is chosen already, until somebody chooses. */
  function offer(){if(run||mine)return;const c=choose(state.get(),state.now(),SESSIONS);pick.why=c.why;why.textContent=WHY[c.why];choice(c.id,c.seconds);const m=state.get().life?.list?.find(a=>a.id==='rest')?.now;today.textContent=m>0?`You have rested ${m===1?'one minute':m+' minutes'} today.`:''}
  stage.each(()=>{if(!shown)return;breeze=.10+.85*gust(clock());if(run)beat();dusk()});new ResizeObserver(()=>paint()).observe(rest);
  addEventListener('pointerdown',e=>{if(run?.dark){e.preventDefault();stop(true)}},true);
  ctx.link.onWindow(v=>{if(v!=='Hidden')return;stop();if(names().length){for(const [k] of PLACES)mix[k].on=false;play()}});   // A window that is gone cannot be told to be quiet, so it is.
  // When day and night change while the page is open, the sky and the still pictures follow.
  let dark=ctx.isNight();ctx.scene.on(()=>{if(dark===ctx.isNight())return;dark=ctx.isNight();paint();if(!ctx.motion){air.poke();for(const [k] of PLACES)cards[k].air.poke()}});
  // Other music and calls come first, on whatever page one is.
  state.on((t,names_)=>{if(!names_.includes('song'))return;manners.hears(song(),clock());if(player)follow();heard()});
  state.on((t,names_)=>{if(names_.includes('look')&&!shown)kept()});   // Its loudness was changed in the settings.
  kept();offer();heard();
  return{
    show(t,names_,whole){shown=true;if(whole||names_.includes('look')){kept();paint()}if(whole||names_.some(n=>['day','meetings','timer','life'].includes(n)))offer();if(whole){heard();if(!run)flower.here()}dusk()},
    hide(){shown=false;stop();mine=false;sayAll()},
    open({session,seconds,id}){const s=session||id;if(s&&s!=='calm')start(s,+seconds||find(s).lengths[0])},
    key(e){
      if(run?.dark){stop(true);e.preventDefault();return true}if(!run)return false;if(e.key==='Escape'){e.preventDefault();stop();return true}if(e.ctrlKey||e.metaKey||e.altKey)return false;
      if(e.key===' '&&!e.target.closest?.('button')){e.preventDefault();pause();return true}return e.key.length===1;   // Nothing opens over a rest because a hand came down on the keys.
    },
    newday(){if(until)until-=1440},resize(){paint()},
    /** For tests: where it stands, and further on at once. */
    begin:start,at:()=>run?.t,jump(s){if(run){run.t=s;run.at=clock();beat()}},flower,player:()=>player,
  };
}
