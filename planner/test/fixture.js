// Believable days for the stand-in: "normal" (3 meetings, 4 tasks), "full" (8 and 10), "empty". All on 23 December 2026, 07:40.
// The household too: full has money on, six plants, four bills, a trip and a shelf of books; normal two or three of each and money off; empty has nothing.
// Times are written as people say them; fake.js turns them into Drift's topics.
import {FIRST} from './fakelife.js';
export const DATE='2026-12-23';
const place={name:'Mumbai, IN',lat:19.08,lon:72.88,zone:330};
const done=[['91ab','Water the garden',432,10],['7e20c4d1b3','Reply to the school',445,5]];
const T=(id,text,mins,more={})=>({id,text,mins,...more});
const normal={
  meetings:[{key:'m:7c1f',title:'Team call',at:570,mins:15,join:true},{key:'m:2b90',title:'Design review',at:870,mins:60,join:true},{key:'m:e41a',title:'Dinner with Asha',at:1215,mins:90,join:false}],
  tasks:[T('4f0c2a91be','Send the invoice',45,{date:DATE,at:1110,deadline:true,spot:{date:DATE,at:600}}),
    T('0b77d1c9e2','Water the plants',10,{date:DATE,at:1140}),
    T('c81e5fa034','Renew the passport',30,{date:'2027-01-08',at:1080,deadline:true}),
    T('5d3a90be17','Call Meera about Sunday',15)],
};
const full={
  meetings:[{key:'m:10aa',title:'Stand-up',at:540,mins:15,join:true},{key:'m:7c1f',title:'Team call',at:570,mins:30,join:true},{key:'m:31c0',title:'Interview with Kavya',at:630,mins:60,join:true},
    {key:'m:88d2',title:'Supplier call',at:720,mins:30,join:true},{key:'m:2b90',title:'Design review',at:840,mins:60,join:true},{key:'m:5f07',title:'Quarterly planning with the Chennai and Pune teams',at:915,mins:45,join:true},
    {key:'m:c3e8',title:'One to one with Daniel',at:990,mins:30,join:true},{key:'m:e41a',title:'School concert',at:1080,mins:90,join:false}],
  tasks:[T('4f0c2a91be','Send the invoice',45,{date:DATE,at:1110,deadline:true,spot:{date:DATE,at:750}}),
    T('b2a6640f1d','Send the draft',30,{date:DATE,at:720,deadline:true,spot:{date:DATE,at:600}}),
    T('0b77d1c9e2','Water the plants',10,{date:DATE,at:1200}),
    T('9930ce7a41','Pay the electricity bill',5,{date:'2026-12-22',at:1080,deadline:true}),
    T('c81e5fa034','Renew the passport',30,{date:'2027-01-08',at:1080,deadline:true}),
    T('e7145b0c88','Evening run',40,{repeat:'weekdays',at:1260,streak:4}),
    T('5d3a90be17','Call Meera about Sunday',15),
    T('a90f31d276','Read the contract from the new landlord, all forty pages',90),
    T('1c6de8f350','Book the train to Mysuru',20),
    T('66b1f0a9cd','Order ink for the printer',10)],
};
const days=[['2026-01-26','Republic Day'],['2026-03-04','Holi'],['2026-08-15','Independence Day'],['2026-10-02','Gandhi Jayanti'],['2026-10-20','Dussehra',false],['2026-11-08','Diwali',false],['2026-12-25','Christmas'],['2027-01-01','New Year\'s Day']].map(([date,name,sure=true])=>({date,name,kind:'holiday',sure}));
const births=[['03-14','Asha'],['07-02','Daniel'],['12-27','Meera']],births2=[['01-19','Appa'],...births];
/** A year as somebody really lives it: work days brighter than weekends, two weeks away in May, better in autumn. 14 July is known: 3 done, 1 h 50 min. */
function log(){
  const out={};let r=7;const chance=()=>(r=(r*1103515245+12345)%2147483648)/2147483648;
  for(let n=32;n<356;n++){
    const d=new Date(2026,0,1+n),iso=`2026-${String(d.getMonth()+1).padStart(2,'0')}-${String(d.getDate()).padStart(2,'0')}`,end=d.getDay()%6===0,away=n>128&&n<142,a=chance(),b=chance(),c=chance();
    if(away||a<.06)continue;const lift=.7+.5*n/356;
    out[iso]={done:Math.round((end?a*3:1+a*6)*lift),focus:Math.round((end?b*b*50:20+b*150)*lift/5)*5,rest:c>.6?Math.round(c*10)*60:0,line:n===194?'The first swim of the summer.':''};
  }
  out['2026-07-14']={done:3,focus:110,rest:300,line:'The first swim of the summer.'};return out;
}
// ---- what somebody keeps an eye on, as in example.json of the plan
const iso_=d=>`${d.getFullYear()}-${String(d.getMonth()+1).padStart(2,'0')}-${String(d.getDate()).padStart(2,'0')}`,ago=(date,n)=>{const [y,m,d]=date.split('-').map(Number);return iso_(new Date(y,m-1,d-n))},wday=iso=>{const [y,m,d]=iso.split('-').map(Number);return(new Date(y,m-1,d).getDay()+6)%7};
const H=(id,text,mins,row,seen,done,more={})=>({id,text,mins,row,seen,done,repeat:'daily',...more});
const HABITS=[H('4be0c1a27d','Read 20 minutes',20,13,[25,28],true),H('9f21d07c3e','Morning walk',30,0,[21,28],false),H('07aa41be90','Stretch',10,4,[19,28],true),H('c3d81f6e02','Practise guitar',25,0,[8,12],false,{repeat:'weekdays'}),H('51be77a0c4','Take the vitamins',5,40,[28,28],true),H('e0c9912f5b','Write one page',20,2,[9,28],false),H('88d4e61b7a','Swim',45,6,[10,12],false,{repeat:'weekly',days:[1,5,6],at:480})];
const MORE=[H('2c5b7710fe','Water the balcony',10,3,[17,28],false),H('6d0e94ab31','Tidy the desk before the evening meal, with the radio on',10,1,[11,28],true),H('ab41c7702d','Letters with Nila',15,0,[5,12],false,{repeat:'weekdays'}),H('17d6c02e9b','Cook something new',50,2,[7,12],false,{repeat:'weekly',days:[5]})];
/** The days a habit was done on, so that the run and the number of the last ones come out as they are written above. */
function done_on(h,date,from){
  const asks=iso=>h.repeat==='daily'||(h.repeat==='weekdays'?wday(iso)<5:h.days.includes(wday(iso))),out=[],run=h.row-h.done,b=h.seen[1]-h.done,left=h.seen[0]-h.done-run,room=Math.max(1,b-run-1);
  for(let n=1,k=0;ago(date,n)>=from;n++){const iso=ago(date,n);if(!asks(iso))continue;if(k<run)out.push(iso);else if(k>run){const j=k-run-1;if(Math.floor((j+1)*left/room)>Math.floor(j*left/room))out.push(iso)}k++}
  return h.done?[date,...out]:out;
}
const S=(...a)=>a.map(([text,done=0,task=''],n)=>({id:'s'+(n+1),text,done,task})),t=(iso,h)=>Math.round(new Date(+iso.slice(0,4),iso.slice(5,7)-1,+iso.slice(8),h).getTime()/1000);
const GOALS=[
  {id:'g7a1',name:'Learn Tamil letters',date:'',made:'2026-11-14',steps:S(['The twelve vowels',t('2026-11-24',10)],['The first six consonants',t('2026-12-05',20)],['Read a shop sign'],['Write my name'],['Read one page aloud'])},
  {id:'g3c9',name:'Fix the balcony',date:'2027-01-30',made:'2026-11-14',steps:S(['Measure the railing',t('2026-12-16',11)],['Buy the paint'],['Sand the wood'],['Two coats of paint'],['Put the plants back'])},
  {id:'g90e',name:'Run 5 km',date:'2027-03-28',made:'2026-11-14',steps:S(['Walk 3 km',t('2026-12-04',7)],['Run 1 km',t('2026-12-07',7)],['Run 2 km twice',t('2026-12-10',7)],['Run 3 km',t('2026-12-13',7)],['Run 4 km'],['Run 5 km'])},
  {id:'g5d2',name:'A book of recipes',date:'',made:'2026-11-14',steps:S(['Ask Amma for the first one'],['Cook it and write it down'])}];
const GOALS2=[
  {id:'g1be',name:'Swim one kilometre',date:'2026-09-30',made:'2026-05-02',steps:S(['Ten lengths',t('2026-05-20',8)],['Half an hour without a break',t('2026-07-11',8)],['Seven hundred metres',t('2026-08-16',8)],['One kilometre, with Daniel in the next lane',t('2026-09-27',9)])},
  {id:'g2cc',name:'A quilt for the new room, from the shirts in the big box',date:'2027-06-12',made:'2026-10-01',steps:S(...Array.from({length:40},(_,n)=>[n?`Square ${n+1}, sewn on`:'Cut all the squares',n<17?t('2026-10-05',18)+n*3*86400:0]))},
  {id:'g44f',name:'Papers in one folder',date:'2026-12-20',made:'2026-12-01',steps:S(['Insurance',t('2026-12-06',17)],['School'],['The flat'])},
  {id:'g6e0',name:'Learn to whistle',date:'',made:'2026-12-22',steps:[]},
  {id:'g8a7',name:'Letters to old friends',date:'2027-01-06',made:'2026-12-02',steps:S(['Find the addresses',t('2026-12-10',19)],['Write to Ruth',t('2026-12-12',19)],['Write to Omar'],['Write to Lena and Tim'])}];
// ---- the household
const every=(n,unit='days')=>({type:'every',n,unit}),monthly=day=>({type:'month',day}),once=date=>({type:'once',date});
/** One thing at home. last and next: how many days ago, and in how many days. */
const thing=(date,id,kind,name,rhythm,last,next,more={})=>({id,kind,name,note:'',rhythm,last:last==null?'':ago(date,last),next:ago(date,-next),made:'2026-09-06',amount:0,who:[],turn:more.who?.[0]||'',remind:false,at:null,...more});
const list=(id,name,...items)=>({id,name,items:items.map(([text,done=false],n)=>({id:id+'-'+(n+1),text,done}))}),two=['Anita','Vikram'];
const home=(d,all)=>{
  const h=(...a)=>thing(d,...a),items=[
    h('h01','plant','Monty',every(7),7,0,{note:'The big one by the balcony door'}),h('h02','plant','Tulsi',every(2),1,1,{remind:true,at:450}),h('h03','plant','Curry leaf',every(5),1,4,{note:'Only the soil, not the leaves'}),
    h('h11','bill','Rent',monthly(1),22,9,{amount:12000,remind:true,at:600}),h('h12','bill','Broadband',monthly(26),27,3,{amount:799}),
    h('h21','person','Amma',every(1,'weeks'),5,2,{remind:true,at:1140}),h('h22','person','Kabir',every(1,'months'),11,19,{note:'He is in Pune until spring'}),
    h('h31','chore','Take the bins out',every(2),1,1,{who:two}),h('h32','chore','Change the bed sheets',every(2,'weeks'),9,5,{who:two,turn:'Vikram'}),
    h('h41','trip','Goa',once(ago(d,-22)),null,22,{note:'Train at 07:10 from CSMT'})],lists=[
    list('h41','Goa',['Train tickets',true],['Sunscreen'],['Swimsuits'],['Hats'],['Phone charger'],['Book for the train',true],['Rain jackets'],['Medicines for the road',true],['Snacks']),
    list('l01','Shopping',['Milk'],['Coriander and mint'],['Toor dal',true],['Tomatoes'],['Coffee powder',true],['Candles for Sunday'],['Dish soap'])];
  if(!all)return{items:[...items,h('h42','trip','Mysuru',once('2027-02-06'),null,45)],lists:[list('h41','Goa',['Train tickets',true],['Sunscreen'],['Phone charger']),lists[1],list('h42','Mysuru')]};
  return{items:[...items.map(a=>a.id==='h31'?{...a,last:ago(d,2),next:d,turn:'Vikram'}:a),
    h('h04','plant','Boston fern',every(3),5,-2,{note:'Likes the bathroom window'}),h('h05','plant','Jasmine',every(4),2,2),h('h06','plant','Aloe',every(2,'weeks'),5,9),
    h('h13','bill','Cooking gas',monthly(30),23,7,{amount:905}),h('h14','bill','School fees',monthly(5),19,13,{amount:6500,note:'For Tara, by bank transfer',remind:true,at:570}),
    h('h23','person','Farida',every(2,'weeks'),23,-9),h('h33','chore','Clean the water filter',every(1,'months'),26,5,{who:two})],lists:[...lists,list('l02','For the flat',['Bulb for the hall'],['Hooks for the kitchen door'],['Curtain rod',true],['Someone to look at the tap'])]};
};
/** What December cost so far: day, sum, kind, what for. Thirty of them, and the day is written in the tracker too. */
const SPENT=[[1,12000,'bills','Rent'],[1,96,'food','Milk and bread'],[2,340,'food','Vegetables'],[2,500,'travel','Metro card'],[3,180,'food','Lunch'],[4,6500,'bills','School fees'],[5,1840,'food','Groceries for the week'],[6,620,'fun','Film with Anita'],[7,85,'travel','Auto to the station'],[8,460,'health','Medicine for Appa'],[9,150,'food','Lunch'],[10,780,'food','Ten kilos of rice'],[11,650,'food','Birthday cake'],[12,1720,'food','Groceries for the week'],[13,1499,'shopping','Shoes for Tara'],[14,600,'travel','Petrol'],[15,250,'other','Haircut'],[16,700,'home','Plumber'],[17,310,'food','Vegetables'],[18,420,'shopping','Second hand books'],[18,120,'food','Tea and snacks'],[19,1960,'food','Groceries for the week'],[19,640,'fun','Concert in the park'],[20,380,'home','Lights for the window'],[20,900,'shopping','Gift for Meera'],[21,520,'health','Dentist'],[22,110,'travel','Auto in the rain'],[22,135,'food','Filter coffee and idli'],[23,180,'food','Lunch'],[23,60,'travel','Auto to the station']].map(([day,amount,kind,text],n)=>({id:'x'+String(n+1).padStart(2,'0'),date:`2026-12-${String(day).padStart(2,'0')}`,amount,kind,text}));
/** The money of the tracker: December from the list above, five months before it as sums that somebody wrote down day by day. */
function paid(out,date){
  for(const iso in out)delete out[iso].money;let r=5;const chance=()=>(r=(r*1103515245+12345)%2147483648)/2147483648,put=(iso,v)=>{if(iso<=date)(out[iso]??={}).money=(out[iso].money||0)+v};for(const s of SPENT)put(s.date,s.amount);
  for(const [m,sum] of [['07',38420],['08',41150],['09',36900],['10',43780],['11',39640]]){put(`2026-${m}-01`,12000);put(`2026-${m}-05`,6500);let left=sum-18500;for(let d=2;d<28&&left>0;d+=1+Math.round(chance()*1.4)){const v=Math.min(left,10*Math.round(20+chance()*190));put(`2026-${m}-${String(d).padStart(2,'0')}`,v);left-=v}if(left)put(`2026-${m}-28`,left)}
}
const money=all=>all?{on:true,hide:false,budgets:{'2026-07':40000,'2026-10':42000},spends:SPENT,jars:[{id:'j1',name:'Trip to the sea',have:4200,goal:10000,by:'2027-03-31'},{id:'j2',name:'Bike',have:21500,goal:60000,by:'2027-06-30'},{id:'j3',name:'Mixer for Amma',have:3600,goal:3600,by:''}]}:{on:false,hide:false,budgets:{},spends:[],jars:[]};
const B=(id,title,by,pages,state,more={})=>({id,title,by,pages,at:state==='done'?pages:0,state,began:'',ended:'',...more}),read=(id,title,by,pages,began,ended)=>B(id,title,by,pages,'done',{began:'2026-'+began,ended:'2026-'+ended});
const books=(d,all)=>{
  const now=B('b01','The Lantern Keeper','Ila Menon',320,'now',{at:142,began:ago(d,7)}),pile=[B('b02','Salt on the Window','R. Devan',264,'next'),B('b03','A House of Small Rivers','Nalini Rao',312,'next'),B('b04','How Trains Sleep','Thomas Kurien',176,'next'),B('b05','Letters to a Banyan','Zoya Mirza',228,'next')];
  const done=[read('b11','The Clockmaker of Fort Kochi','Anand Pillai',286,'11-24','12-15'),read('b12','Nine Kinds of Rain','Leela Bose',204,'10-30','11-23'),read('b13','The Night Ferry Cook','S. Fernandes',338,'10-02','10-29'),read('b14','Paper Elephants','Mira Sen',192,'09-12','10-01'),read('b15','The Map of Aunt Roshni','Farah Khan',256,'08-20','09-11'),read('b16','Cardamom Winter','Joseph Mathew',310,'07-22','08-19'),read('b17','What the Well Remembers','Usha Nair',274,'06-28','07-20'),read('b18','A Short History of Buttons','Dev Malhotra',168,'06-10','06-27'),read('b19','The Tiffin Thief','Rukmini Das',222,'04-19','05-06'),read('b20','Blue Door, Yellow Door','Kiran Shetty',240,'03-02','04-18'),read('b21','The Last Tuesday Market','Harini Iyer',298,'01-28','03-01')];
  return all?{list:[now,...pile,...done],goal:12}:{list:[{...now,pages:248,at:64},...pile.slice(0,2),...done.slice(0,3)],goal:0};
};
/** Home, money, books and the dinners of one day. */
const household=(kind,date)=>kind==='empty'?{home:{items:[],lists:[]},money:money(false),books:{list:[],goal:0},meals:{}}:{home:home(date,kind==='full'),money:money(kind==='full'),books:books(date,kind==='full'),meals:Object.fromEntries((kind==='full'?['Dal, rice and beans','Lemon rice and papad','Vegetable biryani','','Dosa and chutney','Chapati and paneer']:['Dal and rice','','Vegetable biryani']).map((a,n)=>[ago(date,-n),a]).filter(a=>a[1]))};
/** Sixty days of small things written down, and today as in the example. */
function track(date,all){
  let r=11;const chance=()=>(r=(r*1103515245+12345)%2147483648)/2147483648,out={},pages={};
  for(let n=59;n>0;n--){const iso=ago(date,n),end=wday(iso)>4,a={};
    if(chance()>.06)a.sleep=[-15*Math.round(chance()*5),(end?435:360)+15*Math.round(chance()*5)];if(chance()>.1)a.mood=2+Math.round(chance()*(end?3:2));if(chance()>.14)a.energy=1+Math.round(chance()*3+(end?.6:0));if(chance()>.3)a.reading=5*(1+Math.round(chance()*4));if(chance()>.4)a.movement=10*(1+Math.round(chance()*4));if(chance()>.12)a.medicine=[7,7,7,3,5,1][Math.floor(chance()*6)];if(chance()>.45)a.money=[40,120,240,310,65,890,150][Math.floor(chance()*7)];if(chance()>.5)a.t4c01b7=1+Math.round(chance());
    if(n===13||n===41)a.without=1;if([14,15,16,42,43,44].includes(n))a.cycle=1;out[iso]=a;if(n===1)pages[iso]='Long day. The invoice is out.';if([3,5,8,16,29].includes(n))pages[iso]=['Rain all morning, then the light came back over the roofs.','Walked to the canal with Meera and forgot the time.','A quiet one.','The first page of the new notebook.','Soup, bread and an early night.'][[3,5,8,16,29].indexOf(n)]}
  out[date]={sleep:[-30,410],mood:4,energy:2,reading:12,medicine:3,money:240,t4c01b7:1};if(all){out[date].movement=20;paid(out,date);[10,20,30,10,25,15,20,15,25,15,30,20,20,25].forEach((v,n)=>{out[ago(date,n+1)].reading=v})}pages[date]='Woke before the alarm. The street was still.\nCalled Amma about the recipe.';return{track:out,pages};
}
/** Everything of it for one day. habits: also the rows that repeat, with their kites, and what Drift counted by itself today. */
function lived(kind,date,log,habits){
  if(kind==='empty')return{trackers:structuredClone(FIRST),track:{},pages:{},goals:[],did:{}};const all=kind==='full',on=['reading','movement','medicine','money','without'],trackers=structuredClone(FIRST).map(t=>({...t,on:t.on||on.includes(t.id)||all}));
  Object.assign(trackers.find(t=>t.id==='medicine'),{parts:['Vitamin D','Iron','B12']});Object.assign(trackers.find(t=>t.id==='without'),{name:'Without sugar',since:'2026-12-12'});trackers.push({...trackers[0],id:'t4c01b7',name:'Calls home',thing:'stone',goal:2,unit:'calls',own:true,order:13});
  for(let n=59;n>0;n--){const d=log[ago(date,n)];if(d)d.water=3+(n*7+wday(ago(date,n)))%6}
  const rows=!habits?[]:all?[...HABITS,...MORE]:HABITS,run=H('e7145b0c88','Evening run',40,4,[9,12],false,{repeat:'weekdays'}),at=t(date,7)+720;return{trackers,...track(date,all),goals:structuredClone(all?[...GOALS,...GOALS2]:GOALS),did:Object.fromEntries([...rows,...(habits&&all?[run]:[])].map(h=>[h.id,done_on(h,date,ago(date,59))])),
    kites:rows.map(({row,seen,done,...a})=>({...a,last:done?date:'',doneAt:done?at:0,streak:row})),ticked:rows.filter(h=>h.done).map((h,n)=>[h.id,h.text,432+n*3,h.mins])};
}
/** The meetings of the coming days and what the sky will do, counted from the day of the fixture. */
const soon=(kind,date)=>kind==='empty'?{meets:{},skies:{}}:{meets:Object.fromEntries([[2,[['a110','Lunch at Meera\u2019s',750,120]]],[5,[['51aa','Client call',600,45]]],[6,[['9b3e','Interview with Kavya',660,60]]],[13,[['c001','Quarterly planning',840,90]]]].map(([n,a])=>[ago(date,-n),a.map(([key,title,at,mins])=>({key:'m:'+key,title,at,mins,join:mins<100}))])),skies:Object.fromEntries([['Sun and clouds',29,21,'clear'],['Clear',30,21,'clear'],['Some rain',26,20,'rain'],['Cloudy',27,20,'cloud'],['Clear',30,20,'clear']].map(([say,high,low,kind],n)=>[ago(date,-n),{say,high,low,kind}]))};
/** fixture('normal'|'full'|'empty', changes) -> a new model, free to change. weather: 'fine' 'cloudy' 'rain' 'snow' 'none'.
    habits: true adds the rows with a kite, 7 or 12, and what was done today for them. Without it the list of tasks is the short one the older tests count. */
export function fixture(kind='normal',more={}){
  const base={date:DATE,now:460,hours:[8,22],place,weather:'fine',days,births:{normal:births,full:births2}[kind]||[],log:kind==='empty'?{}:log(),done:kind==='empty'?[]:done,water:{now:kind==='empty'?0:3,goal:8},
    look:{motion:true,clock24:true,ampm:true,accent:'#7FE3C4',start:8,end:22,battery:false,level:'auto',theme:'auto',big:false,hidden:[],weather:true,sound:{music:'',scene:'',volume:.8},opened:'2026-12-22',sky:'',festive:true,page:'now'},song:{playing:false,call:false},
    ...({normal,full}[kind]||{meetings:[],tasks:[]})};
  const {habits=false,...rest}=more,out={...base,...rest},{kites=[],ticked=[],...life}=lived(kind,out.date,out.log,habits);
  if(habits&&kind!=='empty'){out.tasks=[...out.tasks,...kites];out.done=[...out.done,...ticked];out.log[out.date]={done:0,focus:50,rest:240,line:'',...out.log[out.date]}}
  return structuredClone({...life,...soon(kind,out.date),...household(kind,out.date),...out});
}
