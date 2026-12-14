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
  if(m.type==='status'){reply({paired:active!==null});return}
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
