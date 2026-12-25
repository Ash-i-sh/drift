// One task, written down or changed. Every page that shows tasks opens this same sheet.
import {W} from './words.js';
const LENGTHS=[[15,'15 min'],[30,'30 min'],[45,'45 min'],[60,'1 h'],[90,'1 h 30'],[120,'2 h']],REPEAT=[['','Once'],['daily','Every day'],['weekdays','Weekdays'],['weekly','Every week'],['monthly','Every month'],['yearly','Every year']];
const DAYS=['Mon','Tue','Wed','Thu','Fri','Sat','Sun'],dated=r=>r==='monthly'||r==='yearly',dayAt=t=>{const d=new Date(t*1000);return`${d.getFullYear()}-${String(d.getMonth()+1).padStart(2,'0')}-${String(d.getDate()).padStart(2,'0')}`},weekday=iso=>{const [y,m,d]=iso.split('-').map(Number);return(new Date(y,m-1,d).getDay()+6)%7};
/** taskSheet(ctx, row) changes a task of the topic "tasks"; taskSheet(ctx, null, {text, date, at}) writes a new one. */
export function taskSheet(ctx,row,start={}){
  const today=ctx.state.get().day.date,was=row||{text:start.text||'',date:start.date||'',at:start.at??null,mins:30,repeat:'',spot:null},spot=was.spot||{date:'',at:null};
  // Due and planned are two things for what has a due date or repeats: both have fields then. For everything else the place is its day and time.
  const both=!!row&&(was.repeat?!!was.spot:was.deadline),placed=!!was.spot&&!both,date=placed?spot.date:dated(was.repeat)&&was.due?dayAt(was.due):was.date||'',at=(placed?spot.at:was.at)??null;
  const lengths=LENGTHS.some(([v])=>v===was.mins)?LENGTHS:[[was.mins,W.span(was.mins)],...LENGTHS];
  return ctx.sheet({
    title:row?'Change this':'A new thing to do',say:row?.line||'',
    fields:[{key:'text',label:'What',max:200,value:was.text,placeholder:'Send the invoice'},{key:'date',label:was.deadline?'Due':'Day',type:'date',value:date,min:row?undefined:today,when:v=>!v.repeat||dated(v.repeat)},{key:'at',label:was.deadline?'Due at':'Time',type:'time',value:at},...(both?[{key:'day',label:'Planned for',type:'date',value:spot.date},{key:'from',label:'Planned at',type:'time',value:spot.at}]:[]),
      {key:'mins',label:'How long',type:'chips',options:lengths,value:was.mins},{key:'repeat',label:'How often',type:'chips',options:REPEAT,value:was.repeat||''}],
    save:row?W.save:W.add,remove:row?W.remove:'',
    async onSave(v){
      if(!v.text)throw{say:'Write a few words first.'};if(both&&!spot.date&&!v.day&&v.from!=null)throw{say:'On which day is it planned?'};
      if(!row){
        const words=[v.text,...(v.repeat==='daily'?['every day']:v.repeat==='weekdays'?['weekdays']:v.repeat==='weekly'?[`every ${W.weekdays[(weekday(v.date||today)+1)%7]}`]:[])].join(' '),plain=v.repeat==='daily'||v.repeat==='weekdays'||v.repeat==='weekly';
        const made=await ctx.act('task.add',{text:words+(plain&&v.at!=null?` at ${`${String(Math.floor(v.at/60)).padStart(2,'0')}:${String(v.at%60).padStart(2,'0')}`}`:''),mins:v.mins,...(!plain&&v.date&&v.at!=null?{date:v.date,at:v.at}:{})});
        const plan={};if(!plain&&v.date&&v.at==null)plan.date=v.date;if(!plain&&!v.date&&v.at!=null)plan.at=v.at;if(dated(v.repeat)){const [,m,d]=(v.date||today).split('-').map(Number);Object.assign(plan,{repeat:v.repeat,day:d,month:m,...(v.at!=null?{at:v.at}:{})})}
        const more=Object.keys(plan).length&&await ctx.act('task.edit',{id:made.id,plan});return ctx.undo([made.undo,more?.undo],more?.say||made.say||'Kept.');
      }
      const plan={},undos=[],other=v.date!==date,moved=other||v.at!==at;let say='';const act=async(what,more)=>{const r=await ctx.act(what,{id:row.id,...more});undos.push(r.undo);if(what!=='task.edit'||!placed||plan.date||plan.repeat)say||=r.say||''};   // Of what only has a place in the plan, Drift would say that it has no date.
      const place=(date,at)=>date&&at==null?act('week.move',{date}):act('task.place',date?{date,at}:{date:null,at:null});   // Without a time it keeps its day, and Drift finds a time and says it.
      if(both){if(v.day!==spot.date||v.from!==spot.at)await place(v.day,v.from)}else if(placed&&(moved||v.repeat))await place(v.repeat?'':v.date,v.at);
      if(v.text!==was.text)plan.text=v.text;if(v.repeat!==(was.repeat||'')){plan.repeat=v.repeat;if(v.repeat==='weekly')plan.days=was.days?.length?was.days:[weekday(v.date||today)]}
      // A repeat has a day of the month and no date. The next date may be another day, like 28 February for the 31st, so only a day somebody chose counts.
      if(dated(v.repeat)){const chosen=other&&v.date||!dated(was.repeat)||plan.repeat==='yearly',[,m,d]=(v.date||today).split('-').map(Number);if(chosen)plan.day=d;if(chosen||plan.repeat)plan.month=m}
      if(v.repeat){if(v.at!==at||placed)plan.at=v.at}else if(was.repeat||moved&&!placed){if(!both&&!was.repeat&&!was.date&&v.date&&v.at!=null)await place(v.date,v.at);else{plan.date=v.date;plan.at=v.at}}
      if(Object.keys(plan).length)await act('task.edit',{plan});if(v.mins!==was.mins)await act('task.mins',{mins:v.mins});if(undos.length)ctx.undo(undos,say||`Changed: ${v.text}`);
    },
    onRemove:row?async()=>{const r=await ctx.act('task.remove',{id:row.id},t=>{t.tasks=t.tasks.filter(a=>a.id!==row.id);t.day.list=t.day.list.filter(a=>a!==row.id)});ctx.undo(r.undo,`Removed: ${row.text}`)}:null,
  });
}
/** The change a tick makes, shown before Drift answers. */
export const ticked=(id,on)=>t=>{const a=t.tasks.find(a=>a.id===id);if(a){a.done=on;a.doneAt=on?Date.now()/1000:0}const h=t.life?.habits?.find(a=>a.id===id);if(h&&h.done!==on){h.done=on;t.life.out[0]+=on?1:-1}};
export {DAYS};
