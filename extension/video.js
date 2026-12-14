(()=>{
  if(globalThis.driftInstalled)return;
  globalThis.driftInstalled=true;
  let canvas=document.createElement('canvas');
  function score(v){
    const r=v.getBoundingClientRect();
    const area=Math.max(0,Math.min(innerWidth,r.right)-Math.max(0,r.left))*Math.max(0,Math.min(innerHeight,r.bottom)-Math.max(0,r.top));
    return area*(v.paused?1:1000);
  }
  chrome.runtime.onMessage.addListener(({action},sender,reply)=>{
    if(sender.id!==chrome.runtime.id)return;
    const videos=[...document.querySelectorAll('video')].filter(v=>v.readyState>=2&&v.videoWidth&&score(v)>0);
    const v=videos.sort((a,b)=>score(b)-score(a))[0];
    if(!v){reply('missing');return}
    if(action==='play'){
      if(v.paused)v.play().catch(()=>{});else v.pause();
      reply('ok');return
    }
    if(action!=='frame')return;
    if(v.mediaKeys){reply('blocked');return}
    const ratio=Math.min(1,640/v.videoWidth,480/v.videoHeight);
    const w=Math.max(1,Math.round(v.videoWidth*ratio)),h=Math.max(1,Math.round(v.videoHeight*ratio));
    try{
      if(canvas.width!==w||canvas.height!==h){canvas.width=w;canvas.height=h}
      const ctx=canvas.getContext('2d',{alpha:false});
      ctx.drawImage(v,0,0,w,h);
      const frame=canvas.toDataURL('image/jpeg',.76);
      ctx.clearRect(0,0,w,h);
      reply({frame,playing:!v.paused});
    }catch{canvas=document.createElement('canvas');reply('blocked')}
  });
})();
