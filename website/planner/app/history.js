// What was written down on earlier days, for a tracker of the topic "life". Drift is asked once for each stretch of 30 days.
import {W} from './words.js';
const kept=new WeakMap();
/** history(ctx) -> {days(id, n, end) -> Promise<[{date, full: 0..1 or null, words, value: what was written down itself}]>, month(id, end) -> Promise<Drift's own answer to life.month>} */
export function history(ctx){
  if(kept.has(ctx))return kept.get(ctx);let all=new Map,seen='';
  // Anything written down anew makes the stretch with that day stale. It is only asked for again when somebody looks.
  ctx.state.on((t,names)=>{if(!names.includes('life')&&!names.includes('journal'))return;const now=JSON.stringify([t.day?.date,(t.life?.list||[]).map(a=>[a.id,a.now,a.goal,a.since]),t.journal?.text?.length]);if(now!==seen){seen=now;all=new Map}});
  ctx.link.onDone((what,args)=>{if(what==='undo'||what==='plus.add'||/^(track|journal)\.set$/.test(what)&&args.date!==ctx.state.get().day?.date)all=new Map});   // An earlier day changes nothing of today.
  function month(id,end){const key=id+'|'+end;if(!all.has(key))all.set(key,ctx.ask('life.month',{id,date:end}).catch(e=>{all.delete(key);throw e}));return all.get(key)}
  async function days(id,n=30,end=ctx.state.get().day.date){
    const out=[];for(let last=end;out.length<n;last=W.plus(last,-30)){let m;try{m=await month(id,last)}catch{m={from:W.plus(last,-29),days:Array(30).fill(null),words:Array(30).fill(null)}}out.unshift(...m.days.map((full,j)=>({date:W.plus(m.from,j),full,words:m.words[j],value:m.values?.[j]??null})))}
    return out.slice(-n);
  }
  const it={days,month,/** After track.set for an earlier day. */forget(){all=new Map}};kept.set(ctx,it);return it;
}
