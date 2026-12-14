const msg=document.querySelector('#msg'),form=document.querySelector('form'),stopButton=document.querySelector('#stop');
function show(r){
  if(r?.error)msg.textContent=r.error;
  if(r?.paired){
    msg.textContent='Connected. Hover over Drift to see the video. Audio stays in the tab.';
    form.hidden=true;
    stopButton.hidden=false;
  }
}
chrome.runtime.sendMessage({type:'status'}).then(show);
form.onsubmit=async e=>{
  e.preventDefault();
  const [tab]=await chrome.tabs.query({active:true,currentWindow:true});
  msg.textContent='Connecting…';
  try{show(await chrome.runtime.sendMessage({type:'start',tab:tab.id,code:document.querySelector('#code').value.trim().toLowerCase()}))}
  catch{msg.textContent='Open a regular video tab and try again.'}
};
stopButton.onclick=async()=>{await chrome.runtime.sendMessage({type:'stop'});window.close()};
