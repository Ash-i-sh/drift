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
function reelFromLink(){
  const id=location.hash.slice(1)
  showReel(reels.some(b=>b.dataset.reel===id)?id:'one-piece')
}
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
  const groups=new Set(['All','One Piece','Miniatures','Drift originals',...entries.filter(e=>!e.starter).map(e=>e.group)])
  let selected='One Piece',style='pixel',expanded=false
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
    const crew=selected==='One Piece'
    list.classList.toggle('crew',crew)
    const shown=expanded||crew?matches:matches.slice(0,6)
    q('#found').textContent=matches.length?'Showing '+shown.length+' of '+matches.length+(matches.length===1?' character':' characters'):'No matches. Try another name or collection.'
    for(const e of shown){
      const li=el('li'),img=new Image(240,300)
      img.alt='';img.loading='lazy';img.decoding='async'
      img.src=e.looks[e.starter?style:'real']
      const pixel=e.starter&&style==='pixel'
      const [role,...scenes]=stories[e.key]||[]
      li.append(img,el('strong',e.name),el('small',role||e.action||e.group))
      if(scenes.length){
        const label=e.group==='One Piece'?scenes.length+' routines':e.key==='iron-man'?'Highlights':scenes.length+' stories'
        const details=el('details'),summary=el('summary',label)
        summary.setAttribute('aria-label',summary.textContent+' for '+e.name)
        details.append(summary)
        const titles=el('div')
        titles.className='scene-list'
        const filtered=term?scenes.filter(s=>s.toLowerCase().includes(term)):[]
        for(const title of scenes){
          const row=el('div',title)
          if(filtered.includes(title))row.className='match'
          titles.append(row)
        }
        details.append(titles)
        if(filtered.length){
          details.open=true
          const first=titles.querySelector('.match')
          requestAnimationFrame(()=>{titles.scrollTop=first.offsetTop})
        }
        li.append(details)
      }
      li.append(el('span',pixel?'Included':(e.bytes/1e6).toFixed(1)+' MB'))
      list.append(li)
    }
    more.hidden=crew||matches.length<=6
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
// The list, and a picture or two, make the page longer after it has jumped to an address like #download. Whoever came for that place stands there again, unless he has moved on himself.
let moved=false
for(const k of ['wheel','touchmove','keydown','pointerdown'])addEventListener(k,e=>{if(!e.target.closest?.('a[href^="#"]'))moved=true},{passive:true})
function land(){
  const to=location.hash&&document.getElementById(location.hash.slice(1))
  if(!to||moved)return
  const eye=new ResizeObserver(()=>{if(moved)eye.disconnect();else to.scrollIntoView({behavior:'instant'})})
  eye.observe(document.body);setTimeout(()=>eye.disconnect(),6000)
}
async function load(){
  const r=await fetch('library.json?v=170')
  if(!r.ok)throw Error('Catalog unavailable')
  const stories=await fetch('stories.json?v=160').then(r=>r.json()).catch(()=>({}))
  gallery(await r.json(),stories)
  land()
}
load().catch(()=>{
  q('#found').textContent='Pictures are unavailable. Open Settings → Companion → Change in Drift to browse the full catalog.'
  q('#cast-search').disabled=true
  const image=new Image();image.src='assets/characters-page.webp?v=170';image.alt='Characters in Drift'
  q('#artwork').replaceWith(image)
})
