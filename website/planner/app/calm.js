// The timing of the calm sessions, without a page: ask what should be true at a moment. One clock for everything, so that flower, words and sound never part.
import {clamp,mix} from './springs.js';
const PARTS=['in','hold','out','rest'],CUES={in:'Breathe in',hold:'Hold',out:'Breathe out',rest:'Rest'},REST={night:0,wind:.3,dim:0};
/** Slow at both ends, as breath is. */
export const swell=u=>.5-.5*Math.cos(Math.PI*clamp(u));
/** Lays a session out in time. seconds: how long, near one of its lengths. silent: nothing can be heard, so nothing is said about it. */
export function lay(s,{seconds=s.lengths[0],silent=false}={}){
  const steps=s.steps.map(a=>({...a}));if(seconds<s.lengths[0])for(const a of steps)if(a.brief)a.secs=a.brief;
  for(const a of steps)if(a.kind==='breath'){a.cycle=a.shape.reduce((x,y)=>x+y);a.secs=a.cycle*a.times}
  const main=steps.filter(a=>a.main),left=seconds-steps.reduce((x,a)=>x+(a.main?0:a.secs),0);   // What carries the session grows or shrinks, the words at both ends stay.
  if(main.length===1&&main[0].kind==='breath'){const a=main[0];a.times=Math.max(1,Math.round(left/a.cycle));a.secs=a.times*a.cycle}else{const k=left/main.reduce((x,a)=>x+a.secs,0);for(const a of main)a.secs*=k}
  let at=0,from={...REST};
  for(const a of steps){
    a.at=at;at+=a.secs;a.from=from;from=a.goal={...from,...a.to};let free=a.at;a.lines=[];
    for(const v of a.say||[]){
      const n=v.breath<0?Math.max(1,a.times+1+v.breath):v.breath,text=silent&&v.silent||v.text;if(n>a.times)continue;   // -2 is the breath before the last, at every length.
      let t=a.at+(n?(n-1)*a.cycle:v.at);if(n)for(const [j,p] of PARTS.entries()){if(p===v.part)break;t+=a.shape[j]}
      const last=a.at+a.secs-v.secs;if(t>last+1e-6&&n||t<free-1e-6)continue;t=Math.min(t,Math.max(a.at,last));a.lines.push({at:t,secs:Math.min(v.secs,a.secs),text});free=t+v.secs;
    }
  }
  return{id:s.id,steps,total:at,sound:s.sound};
}
/** What is true t seconds in: {step, a, u, done, part, level: 0 out to 1 in, breath, of, land:{night, wind, dim}, say, cue}. */
export function read(plan,t){
  t=Math.max(0,t);const i=plan.steps.findIndex(a=>t<a.at+a.secs),step=i<0?plan.steps.length-1:i,a=plan.steps[step],x=Math.min(t-a.at,a.secs),out={step,a,u:x/a.secs,done:i<0,part:'',level:0,breath:0,of:0,cue:'',say:'',land:{}};
  if(a.kind==='breath'){
    const n=Math.min(a.times-1,Math.floor(x/a.cycle+1e-9));let y=x-n*a.cycle;out.breath=n+1;out.of=a.times;
    for(const [j,p] of PARTS.entries()){const len=a.shape[j];if(!len)continue;if(y<len||!a.shape.slice(j+1).some(Boolean)){const u=Math.min(1,y/len);Object.assign(out,{part:p,past:y,len,level:p==='in'?swell(u):p==='hold'?1:p==='out'?1-swell(1-(1-u)**1.3):0});if(n<(a.cue||0))out.cue=CUES[p];break}y-=len}
  }
  const l=a.lines.find(w=>t>=w.at&&t<w.at+w.secs);if(l){out.say=l.text;out.line=l;out.cue=''}
  for(const k in a.goal)out.land[k]=mix(a.from[k],a.goal[k],swell(out.u));return out;
}
/** The words of a moment: {text, key, on}. A cue comes a third of a second before the breath turns, as a person says it, and on ends early enough for the words to be gone when the next ones come.
    every: at every breath, for somebody who has just come back from a pause or sees no movement. */
export function wordsAt(plan,t,every=false){
  const r=read(plan,t);if(r.line)return{text:r.say,key:'s'+r.line.at,on:t<r.line.at+r.line.secs-.9};
  const q=read(plan,t+.35),text=q.part&&!q.say&&!q.done?every?CUES[q.part]:q.cue:'';return text?{text,key:`c${q.step}.${q.breath}${q.part}`,on:q.len-q.past>.55}:{text:'',key:'',on:false};
}
/** After a pause: the start of the breath that was running, or of the line that was up. */
export function again(plan,t){const r=read(plan,t);return r.done?plan.total:r.breath?r.a.at+(r.breath-1)*r.a.cycle:r.line?r.line.at:t}
/** When every breath begins, for the sound. */
export function* breaths(plan){for(const a of plan.steps)if(a.kind==='breath')for(let n=0;n<a.times;n++)yield{at:a.at+n*a.cycle,shape:a.shape}}
/** What fits now: {id, seconds, why}. Something that begins soon comes first, then the evening, then a long meeting that has just ended. now: seconds, on the clock of the meetings. */
export function choose(t,now,sessions){
  const min=t.day?.now??720,end=(t.look?.end??22)*60,all=t.meetings||[],gap=Math.min(Infinity,...all.filter(a=>a.start>now).map(a=>(a.start-now)/60)),night=min<240||min>=end-60;
  const why=gap<=10?'soon':night?'night':all.some(a=>a.end<=now&&now-a.end<=900&&a.end-a.start>=2700)||t.timer?.label==='Focus'&&t.timer.until>0?'long':'',id={soon:'minute',night:'lastlight',long:'sitting'}[why]||'longout';
  const s=sessions.find(a=>a.id===id),seconds=s.lengths.filter(a=>a<=s.lengths[0]&&a+120<=gap*60).sort((a,b)=>b-a)[0];return why==='soon'||!seconds?{id:'minute',seconds:60,why:'soon'}:{id,seconds,why};
}
