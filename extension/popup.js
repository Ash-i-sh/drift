const $=id=>document.querySelector('#'+id),ask=m=>chrome.runtime.sendMessage(m);
function show(r){
  if(r?.error)$('msg').textContent=r.error;
  if(r?.paired){
    $('msg').textContent='Connected. Hover over Drift to see the video. Audio stays in the tab.';
    $('video').hidden=true;
    $('stop').hidden=false;
  }
}
function showLoad(r){
  if(r?.loadError)$('loadmsg').textContent=r.loadError;
  if(r?.linked){
    $('loadmsg').textContent='Connected. Names and sizes of downloads go to Drift on this computer and nowhere else.';
    $('load').hidden=true;
    $('unload').hidden=false;
  }
}
ask({type:'status'}).then(r=>{show(r);showLoad(r)});
$('video').onsubmit=async e=>{
  e.preventDefault();
  const [tab]=await chrome.tabs.query({active:true,currentWindow:true});
  $('msg').textContent='Connecting…';
  try{show(await ask({type:'start',tab:tab.id,code:$('code').value.trim().toLowerCase()}))}
  catch{$('msg').textContent='Open a regular video tab and try again.'}
};
$('load').onsubmit=async e=>{
  e.preventDefault();
  $('loadmsg').textContent='Connecting…';
  showLoad(await ask({type:'link',code:$('loadcode').value.trim().toLowerCase()}));
};
$('stop').onclick=async()=>{await ask({type:'stop'});window.close()};
$('unload').onclick=async()=>{await ask({type:'unlink'});window.close()};
