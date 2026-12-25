// Every sentence more than one page needs. Drift's own sentences arrive ready made; a page keeps its own beside itself.
// State the fact, then the time. Never blame, no praise, no long dashes.
const DAYS=['Sunday','Monday','Tuesday','Wednesday','Thursday','Friday','Saturday'],MONTHS=['January','February','March','April','May','June','July','August','September','October','November','December'];
const NUMBERS=['No','One','Two','Three','Four','Five','Six','Seven','Eight','Nine','Ten','Eleven','Twelve'];
const parts=iso=>{const [y,m,d]=iso.split('-').map(Number);return{y,m,d,on:new Date(y,m-1,d)}};
let clock24=true,ampm=true;
export const W={
  set(look){clock24=look?.clock24!==false;ampm=look?.ampm!==false},
  // Numbers and times
  /** 570 -> 09:30, or 9:30 AM */
  clock(min){min=((Math.round(min)%1440)+1440)%1440;const h=Math.floor(min/60),m=String(min%60).padStart(2,'0');return clock24?`${String(h).padStart(2,'0')}:${m}`:`${h%12||12}:${m}${ampm?h<12?' AM':' PM':''}`},
  /** 45 min, 1 h, 1 h 50 min */
  span(min){min=Math.max(0,Math.round(min));const h=Math.floor(min/60),m=min%60;return!h?`${m} min`:m?`${h} h ${m} min`:`${h} h`},
  number(n){return NUMBERS[n]??String(n)},things(n){return`${W.number(n)} ${n===1?'thing':'things'}`},days(n){return n===1?'1 day':`${n} days`},from(a,b){return`${W.clock(a)} to ${W.clock(b)}`},
  // Dates
  /** Wednesday 23 December */
  date(iso){const p=parts(iso);return`${DAYS[p.on.getDay()]} ${p.d} ${MONTHS[p.m-1]}`},
  /** 23 December */
  day(iso){const p=parts(iso);return`${p.d} ${MONTHS[p.m-1]}`},
  /** Fri 25 Dec */
  short(iso){const p=parts(iso);return`${DAYS[p.on.getDay()].slice(0,3)} ${p.d} ${MONTHS[p.m-1].slice(0,3)}`},
  /** Fri */
  week(iso){return DAYS[parts(iso).on.getDay()].slice(0,3)},
  /** today, tomorrow, Friday, 8 Jan */
  near(iso,today){const n=W.gap(today,iso),p=parts(iso);return n===0?'today':n===1?'tomorrow':n===-1?'yesterday':n>1&&n<7?DAYS[p.on.getDay()]:`${p.d} ${MONTHS[p.m-1].slice(0,3)}`},
  /** in 3 days, tomorrow, today */
  until(n){return n===0?'today':n===1?'tomorrow':`in ${n} days`},
  /** Whole days from one date to another. */
  gap(a,b){return Math.round((parts(b).on-parts(a).on)/864e5)},
  /** The date n days later, as 2026-12-24 */
  plus(iso,n=1){const p=parts(iso),d=new Date(p.y,p.m-1,p.d+n);return`${d.getFullYear()}-${String(d.getMonth()+1).padStart(2,'0')}-${String(d.getDate()).padStart(2,'0')}`},
  /** The date of a day of the year, counted from 0. */
  dayOf(year,n){return W.plus(`${year}-01-01`,n)},
  months:MONTHS,monthsShort:MONTHS.map(a=>a.slice(0,3)),weekdays:DAYS,
  // The frame
  title:'Drift planner',plusLabel:'Add something',pages:{today:'Today',week:'Week',habits:'Habits',health:'Health',goals:'Goals',home:'Home',money:'Money',books:'Books',journal:'Journal',calm:'Calm',year:'Year',settings:'Settings'},
  minimise:'Minimise',maximise:'Maximise',restore:'Restore',close:'Close',noPage:'This page could not be opened. The others still work.',
  undo:'Undo',undone:'Taken back.',nothingToUndo:'Nothing to take back.',
  waiting:'Getting your day from Drift.',outside:'Open this from the year tab in Drift.',late:'Drift did not answer. Please try again.',slow:'Drift needs longer than usual. This closes as soon as it is kept.',kept:'It is kept now.',away:'Drift is not answering. What you see may be old.',unsaved:'Not saved. The disk may be full.',wrong:'That did not work.',
  // Buttons
  tick:'Done',untick:'Not done',edit:'Edit',remove:'Remove',join:'Join',start:'Start',stop:'Stop',save:'Save',cancel:'Cancel',add:'Add',
};

