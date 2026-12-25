// The link to Drift: one JSON message at a time, through the window this page lives in. No port, no address, nothing stored here.
export const V=1;
/** What says how something should be: doing it twice does no harm. Everything else adds, pays or opens something each time. */
const SAYS=/^(?!goal\.set|rest\.)\w+\.(set|tick|edit|place|mins|step|change|move|meal|page|begin|end|start|stop|line|goal)$/,part=what=>what.split('.')[0];
const MOST=65536,names=v=>v&&typeof v==='object'&&!Array.isArray(v);
/** The bridge of the window on Windows, or on a Mac, or null in a plain browser. */
export function bridge(w=globalThis){
  const win=w.chrome?.webview;if(win)return{post:m=>win.postMessage(m),listen:fn=>{const f=e=>fn(e.data);win.addEventListener('message',f);return()=>win.removeEventListener('message',f)}};
  const mac=w.webkit?.messageHandlers?.drift;if(mac)return{post:m=>mac.postMessage(m),listen:fn=>{w.fromDrift=fn;return()=>{delete w.fromDrift}}};   // Drift calls fromDrift({...}) with evaluateJavaScript.
  return null;
}
/** createLink({post, listen}) -> call, on, get, live, onLive, onOpen, and for the frame around the page: window, onWindow. */
export function createLink({post,listen,wait=4000,again=1500,report=e=>console.error(e)}={}){
  if(!post){const b=bridge();if(!b)throw Error('no Drift here');({post,listen}=b)}
  const topics={},open=new Map(),last=new Map(),ears=new Map(),lives=new Set(),frames=new Set(),dones=new Set(),opens=new Set();let went=null,n=0,rev=-1,live=false,known=false,hello=0,closed=false;
  const each=(set,...a)=>{for(const fn of [...set||[]])try{fn(...a)}catch(e){report(e)}};
  const setLive=v=>{if(v!==live){live=v;each(lives,v)}};
  const greet=()=>{post({t:'hello',v:V});hello=setTimeout(()=>{if(!known&&!closed)greet()},again);hello.unref?.()};
  const put=(name,data)=>{topics[name]=data;each(ears.get(name),data,name);each(ears.get('*'),data,name)};
  function heard(m){
    if(closed||!names(m))return;
    if(typeof m.window==='string')return each(frames,m.window);
    if(m.t==='reply'){
      const q=open.get(m.n);if(known)setLive(true);if(!q)return;open.delete(m.n);clearTimeout(q.timer);
      if(m.ok){each(dones,q.what,q.args,m.data||{});q.yes(m.data||{})}
      else{if(m.error==='unsaved')each(dones,q.what,q.args,m.data||{});q.no({error:String(m.error||'bad'),say:String(m.say||''),...(m.data?{data:m.data}:{})})}
    }else if(m.t==='all'&&names(m.topics)){
      if(!(m.rev>=rev))return;rev=m.rev;known=true;clearTimeout(hello);for(const k in m.topics)topics[k]=m.topics[k];for(const k in m.topics)put(k,m.topics[k]);setLive(true);
    }else if(m.t==='topic'&&typeof m.name==='string'&&'data' in m){
      if(!known||!(m.rev>=rev))return;rev=m.rev;put(m.name,m.data);setLive(true);
    }else if(m.t==='open'&&typeof m.view==='string'){const {t:_,...to}=m;if(opens.size)each(opens,to);else went=to}
  }
  const quiet=listen(heard);greet();let calm=null;
  /** The same number as before when it is sent again: Drift does nothing twice. */
  function send(q){
    q.timer=setTimeout(()=>{setLive(false);if(q.calm){q.calm();return send(q)}const {no}=q,later=new Promise((yes,no)=>{Object.assign(q,{yes,no,late:true})});later.catch(()=>{});no({error:'late',say:'',later})},wait);
    post({t:'do',n:q.n,do:q.what,...Object.fromEntries(Object.entries(q.args).filter(([k])=>!['t','n','do'].includes(k)))});
  }
  return{
    /** Ask Drift for something. Say how it should be, never "turn it round". Rejects with {error, say}, and when it is late with {later}: the answer that may still come.
        Whoever asks for the same once more meanwhile gets the answer to the first question, so nothing is added or paid twice. Only what says how something should be is asked
        anew when the same part of Drift was asked something else in between: there and back again has to end where somebody wanted it last. */
    call(what,args={}){return new Promise((yes,no)=>{
      const m={...args,t:'do',n:n+1,do:what};let size=0;try{size=new TextEncoder().encode(JSON.stringify(m)).length}catch{size=MOST+1}
      if(closed)return no({error:'late',say:''});if(size>MOST)return no({error:'bad',say:''});
      const key=JSON.stringify([what,args]);let q=[...open.values()].find(q=>q.late&&q.key===key&&(q.n===last.get(part(what))||!SAYS.test(what)));if(q)Object.assign(q,{yes,no,calm,late:false});else last.set(part(what),++n),open.set(n,q={n,yes,no,calm,what,args,key});send(q);
    })},
    /** What fn asks for is asked again until Drift answers, for what must go on where it was. slow() when that takes longer than usual. */
    async patiently(fn,slow=()=>{}){const mine=calm=()=>slow();try{return await fn()}finally{if(calm===mine)calm=null}},
    /** fn(data, name) now, when it is known, and at every change. '*' hears every topic. */
    on(topic,fn){if(!ears.has(topic))ears.set(topic,new Set());ears.get(topic).add(fn);for(const k of topic==='*'?Object.keys(topics):topic in topics?[topic]:[])try{fn(topics[k],k)}catch(e){report(e)}return()=>ears.get(topic).delete(fn)},
    get:topic=>topics[topic],all:()=>({...topics}),
    /** onLive: fn(bool) now, when Drift is there, and whenever that changes. */
    live:()=>live,onLive(fn){lives.add(fn);if(live)try{fn(true)}catch(e){report(e)}return()=>lives.delete(fn)},
    /** fn({view, id, date, session}) when somebody came for something: a line, a thing or a day in the notch. The last wish waits until somebody listens. */
    onOpen(fn){opens.add(fn);if(went){const a=went;went=null;try{fn(a)}catch(e){report(e)}}return()=>opens.delete(fn)},
    /** fn(command, fields, answer) after everything Drift has done. */
    onDone(fn){dones.add(fn);return()=>dones.delete(fn)},
    /** 'min' 'max' 'close' 'ready' 'frame' 'warm': words for the window itself. onWindow hears Hidden, Minimized, Covered, Maximized, Normal. */
    window(word){post(word)},onWindow(fn){frames.add(fn);return()=>frames.delete(fn)},
    close(){closed=true;clearTimeout(hello);for(const q of open.values())clearTimeout(q.timer);open.clear();quiet?.()},
  };
}
