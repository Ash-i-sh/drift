// Habits: every one is a kite, the same one in the meadow, on its tile and in the notch.
import {KITES} from './kites.js';
import {W} from './words.js';
import {el,mark} from './ui.js';
import {ticked,taskSheet} from './task.js';
const PARSER=new DOMParser(),SHAPE={
  diamond:(a,b)=>`<path d="M22 2 38 18 22 42 6 18Z" fill="${a}"/><path d="M22 2 38 18H22ZM22 18V42L6 18Z" fill="${b}"/>`,
  delta:(a,b)=>`<path d="M22 3 42 36Q32 31 22 36 12 31 2 36Z" fill="${a}"/><path d="M22 3 32 33Q27 32 22 36 17 32 12 33Z" fill="${b}"/>`,
  rokkaku:(a,b)=>`<path d="M22 2 38 11V31L22 40 6 31V11Z" fill="${a}"/><path d="M6 16H38V26H6Z" fill="${b}"/>`,
  drop:(a,b)=>`<path d="M22 2C34 8 38 16 34 26L22 42 10 26C6 16 10 8 22 2Z" fill="${a}"/><path d="M8.6 14H35.4Q36 19 34.6 24H9.4Q8 19 8.6 14Z" fill="${b}"/>`};
/** The kite of the habit at this place, as a picture. */
export function kite(n){const [a,b,shape]=KITES[n%KITES.length],s=document.importNode(PARSER.parseFromString(`<svg xmlns="http://www.w3.org/2000/svg" class="kite" viewBox="0 0 44 50" aria-hidden="true">${SHAPE[shape](a,b)}<path d="M22 41q6 4 1 8t2 8" fill="none" stroke="${a}" stroke-width="2" stroke-linecap="round"/></svg>`,'image/svg+xml').documentElement,true);return s}
export const kiteColour=n=>KITES[n%KITES.length][0];
/** Does a habit or takes it back, with Undo. */
export async function flip(ctx,a,on){try{const r=await ctx.act('task.tick',{id:a.id,on},ticked(a.id,on));if(on&&r.undo)ctx.undo(r.undo,`Done: ${a.text}`)}catch{}}
/** A tile: the kite of its place a.n, the name, what Drift says about it. A press does it, the right mouse button and the key E open it. */
export function habitTile(ctx,a){
  const root=el('button','tile','',{type:'button'}),name=el('b'),small=el('small');let now=a,n=a.n;root.style.setProperty('--k',kiteColour(n));root.append(kite(n),mark(),name,small);
  root.addEventListener('click',()=>flip(ctx,now,!now.done));const open=e=>{e.preventDefault();const row=ctx.state.get().tasks.find(t=>t.id===now.id);if(row)taskSheet(ctx,row)};
  root.addEventListener('contextmenu',open);root.addEventListener('keydown',e=>{if(e.key==='e'||e.key==='E'){e.stopPropagation();open(e)}});
  return{root,set(b){now=b;if(b.n!==n){n=b.n;root.style.setProperty('--k',kiteColour(n));root.firstChild.replaceWith(kite(n))}root.setAttribute('aria-pressed',String(!!b.done));if(name.textContent!==b.text)name.textContent=b.text;const say=b.due||b.done?b.say||'':b.next?`Next ${W.near(b.next,ctx.state.get().day.date)}`:'Rests today';if(small.textContent!==say)small.textContent=say;root.title=b.tip||b.text}};
}
export const newHabit=ctx=>ctx.sheet({title:'A new habit',say:'Something you repeat. It gets a kite of its own, and flies on the days you do it.',fields:[{key:'text',label:'What',max:120,placeholder:'Read 20 minutes'},{key:'often',label:'How often',type:'chips',value:'every day',options:[['every day','Every day'],['weekdays','Weekdays'],['every monday','Mondays'],['every thursday','Thursdays'],['every sunday','Sundays']]},{key:'at',label:'Remind me at',type:'time',hint:'Leave it empty and nothing will ring.'}],save:'Add',
  async onSave(v){if(!v.text)throw{say:'Write a few words first.'};const r=await ctx.act('task.add',{text:`${v.text} ${v.often}${v.at==null?'':` at ${String(Math.floor(v.at/60)).padStart(2,'0')}:${String(v.at%60).padStart(2,'0')}`}`});ctx.undo(r.undo,r.say||'Kept.')}});
