import {summarize} from './stats.mjs'
const q=s=>document.querySelector(s),all=s=>Array.from(document.querySelectorAll(s))
const format=n=>n.toLocaleString('en-US')
function render(data,live){
  for(const el of all('[data-stat]'))el.textContent=format(data[el.dataset.stat])
  for(const [i,key] of ['windows','apple','intel'].entries()){
    const part=q('.lib-bars').children[i]
    part.style.width=data.total?100*data[key]/data.total+'%':'0'
  }
  if(live)q('#stats-source').textContent='Updated from GitHub ↗'
}
async function counts(){
  const url='https://api.github.com/repos/Vijay-Janarthanan/drift/releases?per_page=100&page='
  const releases=[]
  for(let page=1;page<=20;page++){
    const r=await fetch(url+page,{signal:AbortSignal.timeout(6500),credentials:'omit',referrerPolicy:'no-referrer'})
    if(!r.ok)throw Error('Release data unavailable')
    const batch=await r.json()
    releases.push(...batch)
    if(batch.length<100){render(summarize(releases),true);return}
  }
}
const cached=Object.fromEntries(all('[data-stat]').map(el=>[el.dataset.stat,Number(el.textContent.replaceAll(',',''))]))
render(cached,false)
counts().catch(()=>{}) // The pre-rendered release snapshot remains usable offline.
function guide(key){
  for(const b of all('[data-guide]')){
    b.setAttribute('aria-pressed',b.dataset.guide===key)
    q('#guide-'+b.dataset.guide).hidden=b.dataset.guide!==key
  }
}
for(const b of all('[data-guide]'))b.onclick=()=>guide(b.dataset.guide)
guide(/Mac/.test(navigator.platform||navigator.userAgent)?'mac':'win')
const reels=all('[data-reel]')
function showReel(id){
  for(const b of reels){
    const panel=document.getElementById(b.dataset.reel)
    panel.hidden=panel.id!==id
    b.setAttribute('aria-pressed',!panel.hidden)
    if(panel.hidden)panel.querySelector('video').pause()
  }
}
for(const b of reels)b.onclick=()=>{
  showReel(b.dataset.reel)
  history.replaceState(null,'','#'+b.dataset.reel)
}
q('.reel-choice').hidden=false
function reelFromLink(){showReel(location.hash==='#visits'?'visits':'stories')}
reelFromLink()
addEventListener('hashchange',reelFromLink)
for(const panel of all('.lib-screen')){
  const film=panel.querySelector('video'),chapters=Array.from(panel.querySelectorAll('[data-cue]'))
  for(const b of chapters)b.onclick=()=>{
    film.currentTime=Number(b.dataset.cue)
    film.play().catch(()=>film.focus())
  }
  film.addEventListener('timeupdate',()=>{
    const current=chapters.filter(b=>Number(b.dataset.cue)<=film.currentTime).pop()
    for(const b of chapters)b.setAttribute('aria-pressed',b===current)
  })
}
function gallery(entries,stories){
  const list=q('#artwork'),filters=q('.lib-filters'),more=q('.more-art'),field=q('#cast-search')
  const groups=['Miniatures','Drift originals',...new Set(entries.filter(e=>!e.starter).map(e=>e.group)),'All']
  let selected='Miniatures',style='pixel',expanded=false
  const inGroup=(e,g)=>g==='All'||(g==='Miniatures'?!e.starter:e.group===g)
  function el(tag,txt){const x=document.createElement(tag);if(txt)x.textContent=txt;return x}
  function refresh(){
    const term=field.value.trim().toLowerCase()
    const matches=entries.filter(e=>inGroup(e,selected)&&
      [e.name,e.group,e.action,...(stories[e.key]||[])].join(' ').toLowerCase().includes(term))
    for(const b of filters.children)b.setAttribute('aria-pressed',b.dataset.collection===selected)
    q('#style-choice').hidden=!matches.some(e=>e.starter)
    for(const b of all('[data-look]'))b.setAttribute('aria-pressed',b.dataset.look===style)
    list.replaceChildren()
    const shown=expanded?matches:matches.slice(0,6)
    q('#found').textContent=matches.length?'Showing '+shown.length+' of '+matches.length+(matches.length===1?' character':' characters'):'No matches. Try another name or collection.'
    for(const e of shown){
      const li=el('li'),img=new Image(240,300)
      img.alt='';img.loading='lazy';img.decoding='async'
      img.src=e.looks[e.starter?style:'real']
      const pixel=e.starter&&style==='pixel'
      const [role,...scenes]=stories[e.key]||[]
      li.append(img,el('strong',e.name),el('small',role||e.action||e.group))
      if(scenes.length){
        const details=el('details'),summary=el('summary',e.key==='iron-man'?'Highlights':'4 stories')
        summary.setAttribute('aria-label',summary.textContent+' for '+e.name)
        details.append(summary)
        for(const title of scenes)details.append(el('div',title))
        if(term&&scenes.some(s=>s.toLowerCase().includes(term)))details.open=true
        li.append(details)
      }
      li.append(el('span',pixel?'Included':(e.bytes/1e6).toFixed(1)+' MB'))
      list.append(li)
    }
    more.hidden=matches.length<=6
    more.textContent=expanded?'Show fewer':'Show all '+matches.length
  }
  for(const name of groups){
    const b=el('button',name+' ');b.type='button';b.dataset.collection=name
    b.append(el('span',String(entries.filter(e=>inGroup(e,name)).length)))
    b.onclick=()=>{selected=name;expanded=false;field.value='';refresh()}
    filters.append(b)
  }
  field.oninput=()=>{if(field.value.trim())selected='All';expanded=false;refresh()}
  for(const b of all('[data-look]'))b.onclick=()=>{style=b.dataset.look;refresh()}
  more.onclick=()=>{expanded=!expanded;refresh();if(!expanded)q('.cast-shelf').scrollIntoView()}
  refresh()
}
async function load(){
  const r=await fetch('library.json?v=150')
  if(!r.ok)throw Error('Catalog unavailable')
  const stories=await fetch('stories.json?v=150').then(r=>r.json()).catch(()=>({}))
  gallery(await r.json(),stories)
}
load().catch(()=>{
  q('#found').textContent='Pictures are unavailable. Open Settings → Characters in Drift to browse the full catalog.'
  q('#cast-search').disabled=true
  const image=new Image();image.src='assets/characters-page.webp?v=150';image.alt='Characters in Drift'
  q('#artwork').replaceWith(image)
})
