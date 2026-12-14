let connection=null,active=null,heartbeat;
function close(){
  clearInterval(heartbeat);
  if(connection)connection.close();
  connection=null;active=null;
  chrome.action.setBadgeText({text:''});
}
chrome.tabs.onRemoved.addListener(id=>{if(id===active)close()});
chrome.tabs.onUpdated.addListener((id,change)=>{if(id===active&&change.status==='loading')close()});
chrome.runtime.onMessage.addListener((m,src,reply)=>{
  if(src.url!==chrome.runtime.getURL('popup.html'))return;
  if(m.type==='status'){chrome.storage.local.get('key').then(({key})=>reply({paired:active!==null,linked:!!key}));return true}
  if(m.type==='link'){link(m.code).then(reply);return true}
  if(m.type==='unlink'){chrome.storage.local.remove('key').then(()=>reply({}));return true}
  if(m.type==='stop'){close();reply({});return}
  if(m.type!=='start')return;
  close();
  chrome.scripting.executeScript({target:{tabId:m.tab},files:['video.js']}).then(()=>{
    const ws=connection=new WebSocket('ws://127.0.0.1:49731');
    let paired=false,playing=null;
    ws.onopen=()=>ws.send(m.code);
    ws.onclose=()=>{
      if(!paired)reply({error:'Check the pairing code and keep the Drift pairing window open.'});
      if(connection===ws)close();
    };
    ws.onmessage=async({data})=>{
      if(connection!==ws)return;
      if(data==='paired'){
        paired=true;active=m.tab;
        chrome.action.setBadgeText({text:'ON'});
        heartbeat=setInterval(()=>{if(ws.readyState===1)ws.send('ping')},18000);
        reply({paired:true});return;
      }
      if(!paired||!['play','frame'].includes(data))return;
      try{
        const result=await chrome.tabs.sendMessage(m.tab,{action:data},{frameId:0});
        if(ws!==connection||data!=='frame')return;
        if(result?.frame&&result.playing!==playing){
          playing=result.playing;
          ws.send(playing?'running':'still');
        }
        const image=result?.frame||result;
        if(image?.startsWith('data:image/jpeg;base64,')){
          const raw=atob(image.split(',')[1]);
          const bytes=new Uint8Array(raw.length);
          for(let i=0;i<raw.length;i++)bytes[i]=raw.charCodeAt(i);
          ws.send(bytes);
        } else ws.send(image==='blocked'?'blocked':'missing');
      }catch{if(connection===ws)close()}
    };
  }).catch(()=>reply({error:'Choose a video in a regular web tab.'}));
  return true;
});

// Downloads. While one runs, its name and size go to Drift on this computer. The connection closes when it is done.
const LOADS='ws://127.0.0.1:49732',finished=new Set();
let line=null;
function link(code){
  return new Promise(done=>{
    const ws=new WebSocket(LOADS);let ok=false;
    ws.onopen=()=>ws.send(JSON.stringify({code}));
    ws.onmessage=async({data})=>{ok=true;await chrome.storage.local.set({key:JSON.parse(data).key});ws.close();done({linked:true});report()};
    ws.onclose=()=>{if(!ok)done({loadError:'That code did not work. Press Connect in Drift again for a new one.'})};
  });
}
async function report(){
  if(line)return;
  line=true;
  const {key}=await chrome.storage.local.get('key');
  if(!key){line=null;finished.clear();return}
  const ws=line=new WebSocket(LOADS);let clock,idle=0;
  const send=async()=>{
    const ended=[...finished],going=await chrome.downloads.search({state:'in_progress'});
    const rows=going.filter(a=>a.filename);
    for(const id of ended){const [a]=await chrome.downloads.search({id});if(a)rows.push(a)}
    if(ws.readyState!==1)return;
    ws.send(JSON.stringify({downloads:rows.slice(0,20).map(a=>({path:a.filename,got:Math.round(a.bytesReceived),total:Math.max(0,Math.round(a.totalBytes)),state:a.state}))}));
    ended.forEach(id=>finished.delete(id));
    idle=going.length||finished.size?0:idle+1;
    if(idle>2)ws.close();
  };
  ws.onopen=()=>{ws.send(JSON.stringify({key}));send();clock=setInterval(send,400)};
  ws.onclose=()=>{clearInterval(clock);finished.clear();if(line===ws)line=null};
}
chrome.downloads.onCreated.addListener(report);
chrome.downloads.onChanged.addListener(d=>{if(d.state?.current==='complete')finished.add(d.id);report()});
