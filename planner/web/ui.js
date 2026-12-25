// The few pieces every page is made of: a card, a button, a tick, and one sheet to write things down in.
import icons from './icons.js';
import {W} from './words.js';
export const el=(tag,cls='',text='',more={})=>{const e=document.createElement(tag);if(cls)e.className=cls;if(text||text===0)e.textContent=text;for(const k in more){const v=more[k];if(k.startsWith('on')&&typeof v==='function')e.addEventListener(k.slice(2),v);else if(v===true)e.setAttribute(k,'');else if(v!==false&&v!=null)e.setAttribute(k,v)}return e};
const PARSER=new DOMParser();
/** An outline icon by its name in icons.js. It is a decoration: the button around it needs words of its own. */
export const icon=name=>{const s=document.importNode(PARSER.parseFromString(icons[name]||icons.dot,'image/svg+xml').documentElement,true);s.setAttribute('aria-hidden','true');s.classList.add('icon');return s};
const CHECK='<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 18 18"><path d="M4 9.5 7.6 13 14 5.8"/></svg>';
/** The round mark of everything that can be done. It is drawn by CSS from aria-pressed of the button around it. */
export const mark=()=>{const m=el('span','tick');m.append(document.importNode(PARSER.parseFromString(CHECK,'image/svg+xml').documentElement,true));return m};
/** A button that ticks: tick('Morning walk',true,on=>...). Set b.set(on) when Drift says otherwise. */
export function tick(label,on,fn){const b=el('button','ticker','',{type:'button','aria-label':label,'aria-pressed':String(!!on)});b.append(mark());b.addEventListener('click',e=>{e.stopPropagation();fn(b.getAttribute('aria-pressed')!=='true')});b.set=v=>b.setAttribute('aria-pressed',String(!!v));return b}
/** kind: 'go' the one main button of a card, 'soft' a second one, 'round' an icon or sign alone (say what it does), 'link' words only. */
export function button(label,fn,{kind='go',sign='',name='',...more}={}){const b=el('button',kind,'',{type:'button',...(sign||name?{'aria-label':label,title:label}:{}),...more});if(name)b.append(icon(name));else b.textContent=sign||label;b.addEventListener('click',fn);return b}
/** card({cls, title, say, thing, foot:[buttons], more}) -> {root, title(t), say(t), body, foot, canvas}
    cls: colour classes of look.css (paper water sand night blush leaf mist sky lilac) and a width (w3 w4 w5 w6 w8 w12). thing: true for a canvas behind the words.
    more: a function, shown as three dots at the top right. */
export function card({cls='paper w4',title='',say='',thing=false,foot=[],more=null,label=''}={}){
  const root=el('section',`card ${cls}`,'',{'aria-label':label||title||null}),head=el('header'),h=el('h2','',title),p=el('p','',say),body=el('div','body');let canvas=null;
  if(thing){canvas=el('canvas','','',{'aria-hidden':'true'});root.append(canvas)}
  head.append(h,p);root.append(head,body);const f=el('footer');f.append(...foot);if(foot.length)root.append(f);if(more)root.append(button('Change this',more,{kind:'dots',name:'more'}));
  const put=(e,t)=>{t=String(t??'');if(e.textContent!==t)e.textContent=t;e.hidden=!t};p.hidden=!say;h.hidden=!title;
  return{root,head,body,foot:f,canvas,title:t=>put(h,t),say:t=>put(p,t)};
}
/** Keeps a list on the page in step with data without building it anew: rows(box, items, item=>key, make(item)->{root, set(item)}). */
export function rows(box,items,key,make){
  const old=box.rows||(box.rows=new Map),now=new Map;let before=null;
  for(const a of items){const k=key(a);let r=old.get(k);if(!r){r=make(a);r.root.dataset.key=k}r.set?.(a);now.set(k,r);const next=before?before.nextSibling:box.firstChild;if(r.root!==next)box.insertBefore(r.root,next);before=r.root}
  for(const [k,r] of old)if(!now.has(k)){r.gone?.();r.root.remove()}box.rows=now;return now;
}
/** Segments to choose one of: chips([['mood','Mood'],...], 'mood', value=>...) -> {root, set(value)} */
export function chips(list,value,fn,label=''){const root=el('div','chips','',{role:'group','aria-label':label||null}),all=list.map(([v,name])=>{const b=el('button','chip',name,{type:'button','aria-pressed':String(v===value)});b.addEventListener('click',()=>{set(v);fn(v)});b.value_=v;root.append(b);return b});const set=v=>{for(const b of all)b.setAttribute('aria-pressed',String(b.value_===v))};return{root,set}}

let count=0;
const FIELD={
  text:f=>{const i=el('input','','',{type:'text',maxlength:f.max||80,placeholder:f.placeholder,autocomplete:'off',spellcheck:'true'});i.value=f.value??'';return[i,()=>i.value.trim()]},
  long:f=>{const i=el('textarea','','',{rows:f.rows||4,maxlength:f.max||4000,placeholder:f.placeholder});i.value=f.value??'';return[i,()=>i.value]},
  number:f=>{const i=el('input','','',{type:'number',inputmode:'decimal',min:f.min,max:f.max,step:f.step||1,placeholder:f.placeholder});i.value=f.value??'';return[i,()=>i.value===''?null:+i.value]},
  date:f=>{const i=el('input','','',{type:'date',min:f.min,max:f.max});i.value=f.value||'';return[i,()=>i.value]},
  time:f=>{const i=el('input','','',{type:'time',step:300});i.value=f.value==null||f.value===''?'':`${String(Math.floor(f.value/60)).padStart(2,'0')}:${String(f.value%60).padStart(2,'0')}`;return[i,()=>{if(!i.value)return null;const [h,m]=i.value.split(':').map(Number);return h*60+m}]},
  chips:f=>{let v=f.value;const c=chips(f.options,v,x=>{v=x;c.root.dispatchEvent(new Event('input',{bubbles:true}))},f.label);return[c.root,()=>v]},
  switch:f=>{const i=el('button','switch','',{type:'button',role:'switch','aria-checked':String(!!f.value)});i.addEventListener('click',()=>{i.setAttribute('aria-checked',String(i.getAttribute('aria-checked')!=='true'));i.dispatchEvent(new Event('input',{bubbles:true}))});return[i,()=>i.getAttribute('aria-checked')==='true']},
};
/** The one place where things are written down. Opens over the page, Esc and a click beside it close it, the keyboard stays inside.
    sheet({title, say, fields:[{key, label, type, value, options, placeholder, min, max, hint, when(values)}], save:'Save', onSave(values), remove:'Remove', onRemove(), body})
    onSave may be async; when it rejects with {say} the sentence is shown and the sheet stays open. */
export function sheet({title='',say='',fields=[],save='Save',onSave=null,remove='',onRemove=null,body=null,cls=''}={}){
  const d=el('dialog',`sheet ${cls}`,'',{'aria-label':title}),form=el('form','','',{method:'dialog',novalidate:true}),wrong=el('p','wrong','',{role:'alert',hidden:true}),read={},boxes=[];
  const head=el('header');head.append(el('h2','',title));if(say)head.append(el('p','',say));form.append(head);
  for(const f of fields){const id=`f${++count}`,[input,get]=FIELD[f.type||'text'](f),wrap=el('div',`field ${f.type||'text'}`),l=el('label','',f.label);if(input.matches('input,textarea,button')){input.id=id;l.htmlFor=id}else input.setAttribute('aria-label',f.label);wrap.append(l,input);if(f.hint){const h=el('p','hint',f.hint,{id:id+'h'});input.setAttribute('aria-describedby',id+'h');wrap.append(h)}read[f.key]=get;boxes.push([f,wrap]);form.append(wrap)}
  if(body)form.append(body);const values=()=>Object.fromEntries(Object.entries(read).map(([k,g])=>[k,g()])),look=()=>{const v=values();for(const [f,w] of boxes)if(f.when)w.hidden=!f.when(v)};form.addEventListener('input',look);
  const foot=el('footer'),close=()=>d.open&&d.close(),leave=button(onSave?'Cancel':'Close',close,{kind:'soft'}),busy=on=>{for(const b of foot.children)b.disabled=on&&b!==leave},tell=text=>{wrong.textContent=text;wrong.hidden=false},fail=e=>{busy(false);tell(e?.say||(e?.error==='late'?W.late:W.wrong))};
  if(onSave)foot.append(el('button','go',save,{type:'submit'}));foot.append(leave);if(remove)foot.append(button(remove,async()=>{busy(true);try{await onRemove();close()}catch(e){fail(e)}},{kind:'link away'}));
  form.append(wrong,foot);d.append(form);look();
  form.addEventListener('submit',async e=>{e.preventDefault();if(!onSave)return close();busy(true);wrong.hidden=true;try{await onSave(values());close()}catch(x){if(!x?.say)console.error(x);fail(x)}});
  let down=false;d.addEventListener('pointerdown',e=>{down=e.target===d});d.addEventListener('click',e=>{if(down&&e.target===d&&e.detail<2)close()});d.addEventListener('close',()=>d.remove());
  document.body.append(d);d.showModal();(form.querySelector('.field input,.field textarea')||foot.firstChild).focus();
  return{root:d,close,values,fail,tell,set(key,v){const b=boxes.find(([f])=>f.key===key);const i=b?.[1].querySelector('input,textarea');if(i){i.value=v;look()}}};
}
/** Shown where a page has nothing yet: what it is for, and the one button that begins it. */
export function empty({title,say,label,fn}){const e=el('div','empty');e.append(el('h3','',title),el('p','',say));if(label)e.append(button(label,fn));return e}
/** Lets cards that are seen fill whole rows of twelve, when some are left out: pack([[root, span], ...]). Without a gap the spans of the style sheet stay. */
export function pack(cards,all=12){let row=[],used=0;const close=()=>{let free=all-used;for(let n=0;free>0&&row.length;n++,free--)row[n%row.length].n++;for(const r of row)r.root.style.gridColumn=`span ${r.n}`;row=[];used=0};for(const [root,n] of cards){if(used+n>all)close();row.push({root,n:Math.min(all,n)});used+=Math.min(all,n)}if(row.length)close()}
