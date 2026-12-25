// Journal: an open notebook, one page for each day. Left what the day was, right the page one writes on.
// The words live in the page of the day they were written for (bound), and in drafts until Drift has said that it has them.
// While a sheet turns, pictures of the words lie on the paper itself (print, ahead) and the page is hidden; when the sheet lies, the page takes over (bare).
import {el,icon,button,card,rows} from '../ui.js';
import {W} from '../words.js';
import {history} from '../history.js';
import {notebook,lay} from '../objects/notebook.js';
import {blobs} from '../objects/blobs.js';
const FIRST='2000-01-01',BACK=-1,ON=1,MOST=20000,put=(e,t)=>{t=String(t??'');if(e.textContent!==t)e.textContent=t};
/** One for an empty page, another each day. There are 37, so none comes back within a month, nor on the same weekday. */
const ASK=['Which ten minutes were the best?','Who made you smile?','What did you eat that was good?','What did the sky look like?','What would you tell an old friend about this day?','What was your first thought this morning?','What are you glad is over?','What did you see on the way?','Which sound belongs to this day?','What did you learn, however small?','What made you laugh?','What was harder than you thought?','What was easier than you thought?','Where did you sit when you were most at ease?','What would you do the same way again?','What can wait a little longer?','Whose voice did you hear?','What did your hands do?','What surprised you?','What did you leave out, and was that right?','What smelled good?','What do you want to remember in a year?','What did you say that you really meant?','When was it quiet?','What did somebody do for you?','What did you do for somebody?','What is on your mind right now?','What did you read or hear that stayed with you?','Which room did you like being in?','What would make the next day lighter?','What did you put off, and why?','What was beautiful?','What did you almost forget?','How does your body feel?','What did you begin?','What did you finish?','If this day had a colour, which one?'];
export const question=iso=>{const [y,m,d]=iso.split('-').map(Number);return ASK[Math.round(Date.UTC(y,m-1,d)/864e5)%ASK.length]};
/** Letters without case and accents, and where each of them came from. */
const fold=s=>{let out='',at=[];for(let i=0;i<s.length;){const c=String.fromCodePoint(s.codePointAt(i)),f=c.normalize('NFD').replace(/[\u0300-\u036f]/g,'').toLowerCase();for(let k=0;k<f.length;k++)at.push(i);out+=f;i+=c.length}at.push(s.length);return[out,at]};
/** What Drift makes of a text, so that its answer is known again. */
const same=(a,b)=>{const c=t=>t.replace(/\r\n?|[\u2028\u2029]/g,'\n').replace(/[\u0000-\u0009\u000b-\u001f\u007f-\u009f\u202a-\u202e\u2066-\u2069\ufeff]/g,'').replace(/ /g,'').trim();return a===b||c(a)===c(b)};
const lastYear=iso=>`${+iso.slice(0,4)-1}${iso.slice(4)==='-02-29'?'-02-28':iso.slice(4)}`,SIGN=[[/slept/i,'moon'],[/kite|boat/i,'habits'],[/focus/i,'timer'],[/glass/i,'water'],[/done/i,'check']];

export function create(root,ctx){
  const {state,stage}=ctx,past=history(ctx),get=()=>state.get(),today=()=>get().day.date,known=new Map,drafts=new Map,older=new Set;
  let at='',bound='',wish=0,typing=0,again=0,lastUndo='',turning=0,soon=null;
  // ---- the heading: what this is, a word to find, another day
  const top=el('div','top'),name=el('div'),find=el('label','find'),word=el('input','','',{type:'search',placeholder:'Find a word','aria-label':'Find a word in your journal',maxlength:80,autocomplete:'off',spellcheck:'false'});name.append(el('h1','','Journal'),el('p','','A page for each day. In this demo it stays in this tab.'));find.append(icon('search'),word);
  const now=button('Today',()=>turn(today()),{kind:'soft now'}),year=button('A year ago',()=>turn(lastYear(at)),{kind:'soft year'}),choose=button('Choose a day',()=>ctx.sheet({title:'Open a day',fields:[{key:'date',label:'Which day',type:'date',value:at,min:FIRST,max:today()}],save:'Open',onSave(v){if(!v.date)throw{say:'Choose a day first.'};if(v.date>today())throw{say:'That day has not come yet.'};if(v.date<FIRST)throw{say:'The book begins in the year 2000.'};turn(v.date)}}),{kind:'soft choose'});top.append(name,find,choose,year,now);
  // ---- the book: a canvas, and on its calm paper the words
  const desk=card({cls:'blush w12 desk',label:'Your notebook',thing:true}),S={get night(){return ctx.isNight()},turned:.5,line:null,zoom:1,still:()=>settle()},book=notebook(S),spot=stage.add(desk.canvas,book);
  const day=el('section','side day','',{'aria-label':'The day'}),write=el('section','side write','',{'aria-label':'Your page'}),weekday=el('p','weekday'),date=el('h2','date'),facts=el('ul','facts');
  const F={mood:null,shade:'#4a3a28',get night(){return ctx.isNight()}},faces=blobs(F),feel=el('div','feel'),canvas=el('canvas','','',{'aria-hidden':'true'}),five=el('div','five','',{role:'group','aria-label':'How the day felt'}),felt=el('p','felt');for(const [j,n] of faces.names.entries()){const b=el('button','','',{type:'button','aria-label':n,title:n,'aria-pressed':'false'});b.addEventListener('click',()=>mood(j));five.append(b)}feel.append(felt,canvas,five);
  const single=el('label','single'),one=el('input','one','',{type:'text',maxlength:200,autocomplete:'off',placeholder:'One line for this day',dir:'auto','aria-label':'One line for this day'});single.append(one);const ago=button('',()=>turn(lastYear(at)),{kind:'ago'}),agoName=el('b','','A year ago'),agoText=el('span','','',{dir:'auto'});ago.append(agoName,agoText);
  const none=el('p','none'),found=el('div','found','',{hidden:true}),foundSay=el('p','say','',{role:'status'}),hits=el('ol','hits');found.append(el('h2','','Found'),foundSay,hits);
  const page=el('textarea','','',{'aria-label':'Write about this day',spellcheck:'true',dir:'auto'}),ask=el('p','ask','',{id:'journal-ask'}),told=el('p','state');page.setAttribute('aria-describedby','journal-ask');
  const back=button('',()=>step(BACK),{kind:'turn back'}),on=button('',()=>step(ON),{kind:'turn on'}),about=el('div','about');back.append(el('span'));on.append(el('span'));about.append(weekday,date,facts,none,feel,single,ago);day.append(about,found,back);write.append(ask,page,told,on);
  const marks=el('nav','marks','',{'aria-label':'Days with something'});desk.body.append(day,write,marks);root.append(top,desk.root);const mild=stage.add(canvas,faces,{owner:day});
  const step=d=>{const to=W.plus(at,d);if(to<=today()&&to>=FIRST)turn(to)};
  for(const [b,s] of [[back,-1],[on,1]]){
    // The corner lifts when somebody comes near, follows the hand, and falls to the side it is nearer to.
    let from=null,drawn=false;b.addEventListener('pointerenter',()=>{if(ctx.motion&&!b.hidden){book.peek(s,true);spot.poke()}});b.addEventListener('pointerleave',()=>{if(!from){book.peek(s,false);spot.poke()}});b.addEventListener('focus',()=>{if(ctx.motion&&b.matches(':focus-visible'))book.peek(s,true)});b.addEventListener('blur',()=>book.peek(s,false));
    b.addEventListener('pointerdown',e=>{if(e.button||!ctx.motion||turning)return;from=[e.clientX,e.clientY];drawn=false;b.setPointerCapture(e.pointerId)});
    b.addEventListener('pointermove',e=>{if(!from)return;if(!drawn&&Math.hypot(e.clientX-from[0],e.clientY-from[1])>7){drawn=true;keep();soon=null;const was=root.hasAttribute('data-turning')?null:prints();book.grab(s,{was,next:ahead(W.plus(at,s))});root.dataset.turning=''}if(drawn){const c=desk.canvas.getBoundingClientRect();book.drag((e.clientX-c.x)/S.zoom,(e.clientY-c.y)/S.zoom)}});
    const end=e=>{if(!from)return;from=null;if(!drawn)return;if(e.type==='pointerup'&&book.let())step(s);else{book.drop();settle()}setTimeout(()=>drawn=false)};b.addEventListener('pointerup',end);b.addEventListener('pointercancel',end);b.addEventListener('click',e=>{if(drawn)e.stopImmediatePropagation()},true);
  }
  // ---- where everything lies: the paper is drawn, the words stand on it
  function place(){
    const w=desk.canvas.clientWidth,h=desk.canvas.clientHeight;if(!w||!h)return;soon=null;S.zoom=Math.max(1,desk.canvas.getBoundingClientRect().width/w)<1.02?1:desk.canvas.getBoundingClientRect().width/w;const l=lies=lay(w,h),box=(e,b)=>Object.assign(e.style,{left:b.x+'px',top:b.y+'px',width:b.w+'px',height:b.h+'px'});root.toggleAttribute('data-tall',l.tall);root.dataset.size=l.left.h<430||l.left.w<400?'small':l.left.h<590?'middle':l.left.h>820&&l.left.w>760?'huge':'large';box(day,l.left);box(write,l.right);
    const c=getComputedStyle(page),line=parseFloat(c.lineHeight),y=page.offsetTop;S.line=l.tall?null:{from:page.offsetLeft,to:page.offsetLeft+page.offsetWidth,first:y+line-1.5,last:y+page.offsetHeight,step:line};lining();flags();
  }
  const size=new ResizeObserver(place);size.observe(desk.root);
  // ---- the marks on the edge: days that have something, the past left, what came later right. Newest at the top, and each keeps its height when it changes sides.
  const TONE=['#6d86ad','#9fa6d8','#f6cf7c','#f59a7a','#f27394'],moods=new Map;
  const written=()=>{const all=new Set([today(),...(get().journal?.days||[]),...older]);for(const [d,p] of known)p.text||p.line?all.add(d):all.delete(d);for(const [d,p] of drafts)if(p.text)all.add(d);all.add(today());return[...all].filter(d=>d<=today()).sort().reverse()};
  let lies=lay(1400,900);
  function flags(){
    const n=lies.slots,all=written(),here=all.filter(d=>d>at).length,most=Math.max(1,n-2),from=Math.max(0,Math.floor((here-1)/most)*most),list=all.slice(from,from+n).map((d,j)=>({date:d,slot:j,side:d<at?-1:1})).filter(a=>a.date!==at);
    book.flags(list.map(a=>({side:a.side,slot:a.slot,id:a.date,colour:moods.has(a.date)?TONE[moods.get(a.date)]:'#d8cdb8'})));
    rows(marks,list,a=>a.side+a.date,a=>{const b=el('button','mark','',{type:'button'});b.addEventListener('click',()=>turn(a.date));b.addEventListener('pointerenter',()=>{book.hover(a.date);spot.poke()});b.addEventListener('pointerleave',()=>book.hover(null));return{root:b,set(a){const f=lies.flag(a.side,a.slot),same=a.date.slice(0,4)===today().slice(0,4);put(b,a.date===today()?'Today':same?`${+a.date.slice(8)} ${W.monthsShort[+a.date.slice(5,7)-1]}`:(lies.tall||lies.tab>60?W.monthsShort[+a.date.slice(5,7)-1]+' ':'')+a.date.slice(0,4));b.title=W.date(a.date)+(same?'':' '+a.date.slice(0,4));b.setAttribute('aria-label',`Open ${b.title}`);Object.assign(b.style,{left:f.x+'px',top:f.y+'px',width:f.w+'px',height:f.h+'px'})}}});spot.poke();
  }
  /** The colours of the marks, and which days before the known ones have something: Drift tells both by the month. */
  async function colour(){const all=written();if(!all.length)return;try{const end=at>W.plus(today(),-60)?today():W.plus(at,Math.min(30,W.gap(at,today()))),[m,j]=await Promise.all([past.days('mood',60,end),past.days('journal',60,end)]);for(const d of m)d.full==null?moods.delete(d.date):moods.set(d.date,Math.round(d.full*5)-1);for(const d of j)if(d.full!=null)older.add(d.date);flags()}catch{}}
  // ---- one day
  async function read(d){const j=get().journal;if(j&&j.date===d&&d===today()){known.set(d,j);return j}const r=await ctx.ask('journal.read',{date:d});known.set(d,r);return r}
  /** The parts of both pages that change with the day: of the page itself, or of a copy of it. */
  const parts=(a,b)=>{const q=(e,s)=>e.querySelector(s);return{weekday:q(a,'.weekday'),date:q(a,'.date'),facts:q(a,'.facts'),none:q(a,'.none'),felt:q(a,'.felt'),one:q(a,'.one'),ago:q(a,'.ago'),back:q(a,'.turn.back'),page:q(b,'textarea'),ask:q(b,'.ask'),told:q(b,'.state'),on:q(b,'.turn.on')}},LIVE=parts(day,write);
  const dateSay=d=>W.day(d)+(d.slice(0,4)===today().slice(0,4)?'':' '+d.slice(0,4));
  /** Puts a day on them. */
  function dress(E,d,r,p){
    const now_=d===today();put(E.weekday,W.weekdays[new Date(d+'T12:00').getDay()]);put(E.date,dateSay(d));if(E.page.value!==p)E.page.value=p;put(E.ask,question(d));blank(E);side(r,E,d);
    put(E.back.firstChild,now_?'Yesterday':'The day before');put(E.on.firstChild,W.plus(d,1)===today()?'Today':'The day after');E.on.hidden=now_;E.back.hidden=d<=FIRST;
  }
  const blank=E=>{E.ask.hidden=!!E.page.value;E.page.classList.toggle('first',!E.page.value)};
  function fill(d,r,mark=null){
    const p=drafts.get(d)?.text??r.text,now_=d===today();if(bound!==d){const on=document.activeElement;for(const e of [one,page])e.replaceWith(e);if(on===one||on===page)on.focus({preventScroll:true});one.value=r.line||''}at=bound=d;   // A field taken out for a moment forgets what was written in it: Ctrl+Z would bring the words of the other day to this one.
    soon=null;S.turned=(W.gap(d.slice(0,4)+'-01-01',d)+1)/366;dress(LIVE,d,r,p);page.readOnly=one.readOnly=false;page.scrollTop=0;says(p?drafts.has(d)?'':'Kept':'');
    now.hidden=now_;book.corners(!back.hidden,!on.hidden);back.setAttribute('aria-label',`Turn back to ${W.date(W.plus(d,-1))}`);on.setAttribute('aria-label',`Turn on to ${W.date(W.plus(d,1))}`);year.disabled=lastYear(d)<FIRST;feeling();before(d);lining();settle();if(!root.hasAttribute('data-turning'))flags();
    if(mark){const e=page.value;page.value=e.slice(0,mark[1]);const y=page.scrollHeight;page.value=e;page.focus({preventScroll:true});page.setSelectionRange(...mark);page.scrollTop=y>page.clientHeight?y-page.clientHeight*.6:0}
  }
  /** What the day was: never while somebody writes in one of its fields. */
  function side(r,E=LIVE,d=bound){
    const l=r.facts||[];rows(E.facts,l.map((text,j)=>({text,key:(SIGN.find(([e])=>e.test(text))||[0,'dot'+j])[1]})),a=>a.key,a=>{const i=el('li'),s=el('span');i.append(a.key==='check'?tickSign():icon(a.key.startsWith('dot')?'dot':a.key),s);return{root:i,set(a){put(s,a.text)}}});E.facts.hidden=!l.length;E.none.hidden=!!l.length;put(E.none,d===today()?'Your sleep, your habits and what you get done will stand here by themselves.':'Nothing else is known of this day.');if(document.activeElement!==E.one&&E.one.value!==(r.line||''))E.one.value=r.line||'';
  }
  const tickSign=()=>{const s=document.importNode(new DOMParser().parseFromString('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 22 22" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"><circle cx="11" cy="11" r="8"/><path d="m7.4 11.3 2.5 2.5 4.8-5.2"/></svg>','image/svg+xml').documentElement,true);s.setAttribute('aria-hidden','true');s.classList.add('icon');return s};
  /** What was written a year before that day, in one line, or nothing. */
  async function yearBefore(d){const l=lastYear(d);if(l<(get().life?.list.find(a=>a.id==='journal')?.first||today()))return'';try{const r=known.get(l)||await ctx.ask('journal.read',{date:l});return r.line||r.text.split('\n').find(a=>a.trim())||''}catch{return''}}
  async function before(d){if(!root.hasAttribute('data-turning'))ago.hidden=true;const s=await yearBefore(d);if(at===d){put(agoText,s);ago.hidden=!s}}
  // ---- the words as pictures, so that a sheet can take them along
  /** The date in the numerals of the page. A canvas only knows the old ones of this typeface, a small drawing with words in it has them right. */
  const dates=new Map,dateKey=t=>{const s=getComputedStyle(date);return[t,s.fontSize,s.color].join('|')};
  function lining(t=date.textContent){
    const key=dateKey(t),had=dates.get(key);if(had)return had.ready;const s=getComputedStyle(date),size=parseFloat(s.fontSize),i=new Image,w=Math.ceil(size*t.length*.75),svg=el('div');svg.textContent=t;
    i.src='data:image/svg+xml,'+encodeURIComponent(`<svg xmlns="http://www.w3.org/2000/svg" width="${w}" height="${size*2}"><text x="0" y="${size*1.4}" fill="${s.color}" style="font:${s.fontWeight} ${size}px ${s.fontFamily.replace(/"/g,"'")};letter-spacing:${s.letterSpacing};font-variant-numeric:lining-nums">${svg.innerHTML}</text></svg>`);
    const a={i,w,size,ready:i.decode().then(()=>{a.ok=true}).catch(()=>{})};if(dates.size>40)dates.clear();dates.set(key,a);return a.ready;
  }
  /** One page as it stands there now. mood: whose faces to draw, when it is a copy without its own. */
  function print(page_,mood){
    const b=page_.getBoundingClientRect(),k=b.width/(page_.offsetWidth||1),z=Math.min(2,devicePixelRatio||1),c=document.createElement('canvas'),g=c.getContext('2d');c.width=Math.ceil(b.width*z);c.height=Math.ceil(b.height*z);if(!c.width||!c.height)return c;g.setTransform(z,0,0,z,-b.x*z,-b.y*z);g.textBaseline='alphabetic';
    const font=(s,e=1)=>{g.font=`${s.fontStyle} ${s.fontWeight} ${parseFloat(s.fontSize)*k*e}px ${s.fontFamily}`;g.fillStyle=s.color},base=q=>{const m=g.measureText('x'),a=m.fontBoundingBoxAscent,d=m.fontBoundingBoxDescent;return q.top+(q.height-a-d)/2+a};
    // Every word where the page has put it, only those one can see
    const say=(node,clip)=>{const s=getComputedStyle(node.parentElement),r=document.createRange(),all=[...node.data.matchAll(/\S+/g)],rect=(i,j)=>{r.setStart(node,i);r.setEnd(node,j);return r.getClientRects()},low=a=>{const q=rect(a.index,a.index+a[0].length);return q.length?q[q.length-1].bottom:-1e9};if(!all.length)return;font(s);let i=0;for(let hi=all.length;all.length>60&&i<hi;){const m=(i+hi)>>1;low(all[m])<clip.top+2?i=m+1:hi=m}
      for(;i<all.length;i++){const w=all[i][0],n=all[i].index,q=rect(n,n+w.length);if(!q.length)continue;if(q[0].top>clip.bottom-3)break;const draw=(t,q)=>{if(q.bottom<clip.top+3||q.bottom>clip.bottom+4||!q.width)return;g.direction=/[\u0590-\u08ff]/.test(t)?'rtl':'ltr';g.textAlign='left';g.fillText(t,q.left,base(q))};if(q.length===1)draw(w,q[0]);else{let j=0;for(const ch of w){const a=rect(n+j,n+j+ch.length)[0];if(a)draw(ch,a);j+=ch.length}}}};
    const seen=e=>{let q=page_.getBoundingClientRect(),o={top:q.top,bottom:q.bottom};for(let p=e;p&&p!==page_;p=p.parentElement)if(getComputedStyle(p).overflowY!=='visible'){q=p.getBoundingClientRect();o={top:Math.max(o.top,q.top),bottom:Math.min(o.bottom,q.bottom)}}return o},words=root_=>{const walk=document.createTreeWalker(root_,NodeFilter.SHOW_TEXT);for(let n;n=walk.nextNode();)if(n.data.trim()&&n.parentElement.getClientRects().length&&!(n.parentElement.matches('.date')&&dates.get(dateKey(n.data))?.ok))say(n,seen(n.parentElement))};
    for(const e of page_.querySelectorAll('.turn:not([hidden])>span,mark')){const q=e.getBoundingClientRect(),s=getComputedStyle(e);if(!q.width||q.top>seen(e).bottom)continue;g.fillStyle=s.backgroundColor;g.beginPath();g.roundRect(q.x,q.y,q.width,q.height,parseFloat(s.borderRadius)*k);g.fill()}const d=page_.querySelector('.date'),fine=d&&dates.get(dateKey(d.textContent));words(page_);if(fine?.ok&&d.getClientRects().length){font(getComputedStyle(d));const r=document.createRange();r.selectNodeContents(d);const q=r.getClientRects()[0];if(q)g.drawImage(fine.i,q.x,base(q)-fine.size*1.4*k,fine.w*k,fine.size*2*k)}
    for(const e of page_.querySelectorAll('svg')){const q=e.getBoundingClientRect();if(!q.width)continue;const s=getComputedStyle(e),v=e.viewBox.baseVal,f=q.width/v.width,way=new Path2D;g.save();g.translate(q.x,q.y);g.scale(f,f);for(const a of e.children)if(a.localName==='circle'){const n=t=>+a.getAttribute(t);way.moveTo(n('cx')+n('r'),n('cy'));way.arc(n('cx'),n('cy'),n('r'),0,7)}else way.addPath(new Path2D(a.getAttribute('d')));if(s.fill!=='none'){g.fillStyle=s.color;g.fill(way)}else{g.strokeStyle=s.color;g.lineWidth=parseFloat(s.strokeWidth);g.lineCap=g.lineJoin='round';g.stroke(way)}g.restore()}
    const e=page_.querySelector('.one');if(e?.getClientRects().length){const q=e.getBoundingClientRect(),s=getComputedStyle(e),t=e.value||e.placeholder;font(s);if(!e.value)g.fillStyle=getComputedStyle(page_.querySelector('.weekday')).color;g.save();g.beginPath();g.rect(q.x,q.y,q.width,q.height);g.clip();g.textAlign='left';const m=g.measureText('x'),h=(parseFloat(s.height)-parseFloat(s.borderBottomWidth))*k;g.fillText(t,q.x+parseFloat(s.paddingLeft)*k,q.y+(h-m.fontBoundingBoxAscent-m.fontBoundingBoxDescent)/2+m.fontBoundingBoxAscent);g.restore();g.fillStyle=s.borderBottomColor;g.fillRect(q.x,q.bottom-1.5*k,q.width,1.5*k)}
    const five_=page_.querySelector('.feel canvas'),q=five_?.getBoundingClientRect();if(q?.width){if(page_===day)g.drawImage(five_,q.x,q.y,q.width,q.height);else{const f=blobs({...F,mood,night:ctx.isNight()});for(let n=0;n<50;n++)f.step(1/60,0,q.width,q.height);g.translate(q.x,q.y);f.paint(g,q.width,q.height,0)}}
    // What one writes on tells nobody where its words are, so a plain copy of it does
    const t=page_.querySelector('textarea');if(t?.value){const s=getComputedStyle(t),d=el('div');d.dir='auto';Object.assign(d.style,{position:'absolute',left:t.offsetLeft+'px',top:t.offsetTop+'px',width:t.clientWidth+'px',height:t.clientHeight+'px',padding:s.padding,font:s.font,letterSpacing:s.letterSpacing,color:s.color,whiteSpace:'pre-wrap',overflowWrap:'anywhere',overflow:'hidden',unicodeBidi:'plaintext',textAlign:'start'});d.textContent=t.value;page_.append(d);d.scrollTop=t.scrollTop;words(d);d.remove()}
    return c;
  }
  const prints=()=>({[BACK]:{c:print(day),o:1},[ON]:{c:print(write),o:1}}),feltSay=(d,j)=>j==null?d===today()?'How do you feel?':'How did it feel?':faces.names[j],moodOf=async d=>{const m=get().life?.list.find(a=>a.id==='mood');if(!m?.on)return null;const v=d===today()?m.now:await past.days('mood',1,d).then(([l])=>l.full==null?null:Math.round(l.full*5)).catch(()=>null);return v?v-1:null};
  /** Both pages of a day that is not open yet. The pictures come into the leaves as soon as Drift has told what stands there. */
  function ahead(d){
    if(soon?.date===d)return soon.next;const next={[BACK]:{c:null,o:0},[ON]:{c:null,o:0}};soon={date:d,next};
    Promise.all([read(d),moodOf(d),yearBefore(d),lining(dateSay(d))]).then(([r,m,s])=>{const a=day.cloneNode(true),b=write.cloneNode(true),E=parts(a,b),p=drafts.get(d)?.text??r.text;E.facts.replaceChildren();E.one.value='';a.querySelector('.found').hidden=true;a.querySelector('.about').hidden=false;desk.body.append(a,b);dress(E,d,r,p);put(E.felt,feltSay(d,m));put(E.told,p&&!drafts.has(d)?'Kept':'');put(E.ago.lastChild,s);E.ago.hidden=!s;try{next[BACK].c=print(a,m);next[ON].c=print(b)}finally{a.remove();b.remove()}}).catch(e=>{if(!e?.say&&!e?.error)console.error(e)});return next;
  }
  /** The page takes over from the pictures: when everything lies still, or when somebody begins to write. */
  function bare(){if(!root.hasAttribute('data-turning'))return;delete root.dataset.turning;book.words();flags();spot.poke()}
  function settle(){if(!turning&&!book.flying)bare()}
  /** Turns the book to another day. The words of this one are kept first. */
  async function turn(d,mark=null){
    if(!at||d>today()||d<FIRST)return;if(d===at){if(mark)fill(d,known.get(d)||{text:page.value,line:one.value,facts:[]},mark);search('');return}
    keep();line();const from=at,mine=++wish,dir=d>at?1:-1,far=Math.abs(W.gap(at,d)),moved=ctx.motion,was=moved&&!root.hasAttribute('data-turning')?prints():null;at=d;page.readOnly=one.readOnly=true;root.dataset.turning='';search('');word.value='';let down;const landed=new Promise(go=>down=go);turning++;
    if(moved){book.turn(dir,far<2?1:far<8?2:far<45?3:5,{land:down,was,next:ahead(d)});spot.poke();setTimeout(down,2600);setTimeout(()=>{if(mine===wish&&!turning)bare()},4200)}else down();
    let r;try{[r]=await Promise.all([read(d),landed])}catch(e){turning--;if(mine!==wish)return;ctx.say(e.say||W.late);if(moved)book.turn(-dir);return fill(from,known.get(from)||{text:drafts.get(from)?.text||'',line:'',facts:[]})}
    turning--;soon=null;if(mine===wish){fill(d,r,mark);if(d<W.plus(today(),-45))colour()}
  }
  // ---- writing, and keeping it without being asked
  const says=(t,wrong=false)=>{put(told,t);told.toggleAttribute('data-wrong',wrong);wrong?told.setAttribute('role','status'):told.removeAttribute('role')},look=()=>blank(LIVE);
  for(const e of [page,one])for(const n of ['input','pointerdown'])e.addEventListener(n,()=>{if(!turning)bare()});five.addEventListener('keydown',e=>{const to={ArrowLeft:-1,ArrowRight:1}[e.key],all=[...five.children];if(!to||e.ctrlKey||e.altKey||e.metaKey)return;e.preventDefault();e.stopPropagation();all[(all.indexOf(e.target)+to+5)%5].focus()});page.addEventListener('input',()=>{look();drafts.set(bound,{text:page.value,sent:null});says('');clearTimeout(typing);typing=setTimeout(keep,500)});page.addEventListener('blur',()=>keep());
  const cut=(t,n)=>/[\ud800-\udbff]$/.test(t.slice(0,n))?t.slice(0,n-1):t.slice(0,n);let most=MOST;
  /** Everything that Drift does not have yet goes to Drift, at once. An answer only counts for the letters it was given for. */
  function keep(){clearTimeout(typing);clearTimeout(again);for(const [d,p] of drafts)if(p.sent!==p.text)send(d,p)}
  async function send(d,p){
    const text=p.text,had=known.get(d)?.text||'',part=text.length>most?cut(text,most):text;p.sent=text;const mine=()=>drafts.get(d)===p&&p.text===text&&p.sent===text,shown=()=>bound===d;
    try{
      const r=await ctx.ask('journal.set',{date:d,text:part});known.set(d,{line:'',facts:[],...known.get(d),date:d,text:part});if(!mine())return;
      if(part===text){drafts.delete(d);if(shown())says(text?'Kept':'')}else if(shown())says(`The first ${part.length.toLocaleString('en')} letters are kept, ${(text.length-part.length).toLocaleString('en')} are too many for one day.`,true);
      if(r.undo!==lastUndo&&2*text.length<had.length)ctx.undo(r.undo,text.trim()?'Most of the page is gone now.':'The page is empty now.');lastUndo=r.undo;if(!had!==!text)flags();
    }catch(e){
      if(!mine())return;p.sent=null;if(e.error==='bad'&&part.length>4000&&most>4000){most=4000;return send(d,p)}   // This Drift takes shorter pages.
      if(shown())says(e.error==='unsaved'?`${e.say||W.unsaved} Your words are still here.`:'Not kept yet. Drift will be asked again.',true);clearTimeout(again);again=setTimeout(keep,2500);
    }
  }
  let pause=0;one.addEventListener('input',()=>{clearTimeout(pause);pause=setTimeout(line,900)});one.addEventListener('blur',()=>line());one.addEventListener('keydown',e=>{if(e.key==='Enter'){e.preventDefault();line();page.focus()}});
  async function line(){clearTimeout(pause);const d=bound,p=known.get(d),v=one.value.trim();if(!p||v===(p.line||''))return;const was=p.line||'';known.set(d,{...p,line:v});try{await ctx.ask('day.line',{date:d,text:v});flags()}catch(e){if(e.error==='unsaved')return;known.set(d,{...known.get(d),line:was});ctx.say(e.say||W.late);if(bound===d&&document.activeElement!==one)one.value=v}}
  const away=()=>{keep();line()};document.addEventListener('visibilitychange',()=>document.hidden&&away());addEventListener('pagehide',away);ctx.link.onWindow(v=>{if(['Hidden','Minimized','Covered'].includes(v))away()});
  ctx.link.onDone(what=>{if(what!=='undo')return;past.forget();if(bound&&bound!==today()&&!drafts.has(bound))read(bound).then(r=>{if(bound===r.date&&!turning){bare();fill(r.date,r)}}).catch(()=>{})});
  // ---- how it felt
  async function feeling(){const d=bound;feel.hidden=!get().life?.list.find(a=>a.id==='mood')?.on;if(feel.hidden)return;const j=await moodOf(d);if(bound!==d)return;show5(j);if(root.hasAttribute('data-turning')){const [w,h]=mild.size();for(let n=0;n<50;n++)faces.step(1/60,stage.time,w,h);mild.poke()}}
  function show5(j){F.mood=faces.mood=j;put(felt,feltSay(bound,j));[...five.children].forEach((b,n)=>b.setAttribute('aria-pressed',String(n===j)));mild.poke()}
  async function mood(j){if(turning)return;bare();const d=bound,same=faces.mood===j,value=same?null:j+1;show5(same?null:j);if(!same)faces.pick(j);mild.poke();try{await ctx.act('track.set',{id:'mood',date:d,value},d===today()?t=>{const a=t.life.list.find(a=>a.id==='mood');a.now=value;a.say=same?'':faces.names[j]}:undefined);past.forget();same?moods.delete(d):moods.set(d,j);flags()}catch{feeling()}}
  // ---- finding a word: Drift says on which days it stands. A Drift that cannot is asked for every day, the newest first
  let asked=[],looking=0;const nap=ms=>new Promise(r=>setTimeout(r,ms));
  async function* everyDay(q){
    try{const {days}=await ctx.ask('journal.find',{text:q}),mine=[...new Set([bound,...drafts.keys()])].filter(d=>d&&!days.includes(d));for(const d of days)if(d!==today())older.add(d);yield*mine;yield*days;return}catch{}
    const first=written(),had=new Set(first);yield*first;let end=W.plus(first.at(-1)||today(),-1);const start=get().life?.list.find(a=>a.id==='journal')?.first||'';
    while(start&&end>=start){const l=await past.days('journal',30,end);for(const d of l.reverse())if(d.full!=null&&!had.has(d.date)){older.add(d.date);yield d.date}end=W.plus(end,-30)}
  }
  async function words(d){if(d===bound)return{text:page.value,line:one.value};if(drafts.has(d))return{...known.get(d),text:drafts.get(d).text};if(known.has(d))return known.get(d);
    const t=Date.now();asked=asked.filter(a=>t-a<1e4);if(asked.length>120)await nap(1e4-(t-asked[0]));asked.push(Date.now());return read(d)}   // Drift answers 200 questions in ten seconds, and others ask too.
  const hit=a=>{const li=el('li'),b=el('button','hit','',{type:'button'}),w=el('b'),s=el('span','','',{dir:'auto'});b.append(w,s);li.append(b);b.addEventListener('click',()=>a.date===at?turn(at,a.mark):turn(a.date,a.mark));return{root:li,set(n){a=n;put(w,n.date===today()?'Today':W.date(n.date)+(n.date.slice(0,4)===today().slice(0,4)?'':' '+n.date.slice(0,4)));const [x,m,z]=n.bit;s.replaceChildren(x,el('mark','',m),z)}}};
  async function search(q){
    const mine=++looking,[want]=fold(q.trim());root.toggleAttribute('data-finding',!!want);found.hidden=!want;about.hidden=!!want;if(!want){rows(hits,[],a=>a.date,hit);return}const list=[];put(foundSay,'Looking through the pages');rows(hits,[],a=>a.date,hit);
    const wait=[];const test_=async d=>{let p;try{p=await words(d)}catch{return}if(mine!==looking)return;for(const [src,mark] of [[p.text||'',true],[p.line||'',false]]){const [f,ix]=fold(src),n=f.indexOf(want);if(n<0)continue;const a=ix[n],b=ix[n+want.length],x=Math.max(0,a-34),lead=x?src.slice(x,a).replace(/^\S*\s/,''):src.slice(0,a);list.push({date:d,mark:mark?[a,b]:null,bit:[(x?'… ':'')+lead.replace(/\s+/g,' '),src.slice(a,b),src.slice(b,b+90).replace(/\s+/g,' ')]});list.sort((a,b)=>a.date<b.date?1:-1);rows(hits,list.slice(0,60),a=>a.date,hit);put(foundSay,`${W.number(list.length)} ${list.length===1?'day has':'days have'} “${q.trim()}”`);break}};
    try{for await(const d of everyDay(q.trim())){if(mine!==looking)return;wait.push(test_(d));if(wait.length>=6)await Promise.all(wait.splice(0))}}catch{}await Promise.all(wait);if(mine===looking&&!list.length)put(foundSay,`No page has “${q.trim()}” on it.`);
  }
  let later=0;word.addEventListener('input',()=>{clearTimeout(later);if(!word.value.trim())return search('');later=setTimeout(()=>search(word.value),140)});
  word.addEventListener('keydown',e=>{if(e.key==='Enter'){e.preventDefault();clearTimeout(later);const go=()=>hits.querySelector('.hit')?.click();found.hidden?search(word.value).then(go):go()}if(e.key==='Escape'){e.preventDefault();word.value='';search('');word.blur()}});
  // ---- what Drift says
  function show(t,names,whole){
    const has=n=>whole||names.includes(n);if(!t.journal||!t.life)return;
    if(!at){known.set(t.journal.date,t.journal);fill(t.journal.date,t.journal);place();colour();return}
    if(whole){place();feeling();colour();if(bound!==today())read(bound).then(r=>{if(bound===r.date&&!drafts.has(r.date)&&!root.hasAttribute('data-turning'))fill(r.date,r)}).catch(()=>{})}
    if(has('journal')&&t.journal.date===today()){known.set(t.journal.date,t.journal);if(bound===t.journal.date){side(t.journal);if(!drafts.has(bound)&&!same(t.journal.text,page.value)){page.value=t.journal.text;look();says(page.value?'Kept':'')}}if(!root.hasAttribute('data-turning'))flags()}
    if(has('life')&&!root.hasAttribute('data-turning')&&bound===today())feeling();
  }
  return{show,book,get at(){return at},hide(){away();search('');word.value=''},resize:place,
    open({date,id}){if(date&&date<=today())turn(date);else if(id==='find')word.focus()},
    /** A new day has begun: its page is opened, unless somebody is still writing about the old one. */
    newday(){known.clear();const mine=document.activeElement===page||document.activeElement===one||drafts.size;if(!at)return;if(mine||at!==W.plus(today(),-1)){on.hidden=at>=today();now.hidden=at===today();put(on.firstChild,W.plus(at,1)===today()?'Today':'The day after');put(back.firstChild,'The day before');if(bound===at)known.set(bound,{date:bound,text:page.value,line:one.value,facts:[]});flags()}else turn(today())},
    key(e){
      const field=e.target.closest?.('input,textarea'),plain=!e.ctrlKey&&!e.metaKey&&!e.altKey;if(field)return false;
      if(plain&&(e.key==='ArrowLeft'||e.key==='PageUp')){step(-1);return true}if(plain&&(e.key==='ArrowRight'||e.key==='PageDown')){step(1);return true}if(plain&&e.key==='Home'){turn(today());return true}if(e.key==='Escape'&&!found.hidden){word.value='';search('');return true}
      // Whoever begins to type here wants to write: the page takes the caret, and the letter goes to it by itself.
      if(plain&&[...e.key].length===1&&/[\p{L}\p{N}"'(]/u.test(e.key)&&!page.readOnly){page.focus();page.setSelectionRange(page.value.length,page.value.length);return true}return false;
    }};
}
