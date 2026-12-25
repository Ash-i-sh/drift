// Run from the project root after publishing a stable release. Pass --gallery to refresh only the artwork offline.
import fs from 'node:fs'
import crypto from 'node:crypto'
import {summarize} from '../website/stats.mjs'
const read=p=>JSON.parse(fs.readFileSync(p))
const starters=read('build/starter-characters.json'), miniatures=read('build/miniatures.json')
const {characters,companions=[],bodies=[]}=read('characters/catalogue.json')
const catalog=[...characters,...companions]
const stories=read('website/stories.json')
const entries=[]
const digest=data=>crypto.createHash('sha256').update(data).digest('hex')
fs.mkdirSync('website/assets/library',{recursive:true})
for(const key of [...companions.map(row=>row.id),...Object.keys(miniatures),...starters]){
  const row=catalog.find(r=>r.id===key)
  // Characters with a body rendered in one piece stand in a list of their own, which only Drift 1.7.0 and later read.
  const card=bodies.find(r=>r.id===key)||row
  for(const pack of [row,card])if(!pack||digest(fs.readFileSync('characters/'+pack.file))!==pack.sha256)throw new Error('Archive mismatch '+key)
  const starter=starters.includes(key)
  let action
  if(companions.includes(row)){
    // Timed companions ship as ZIP archives. The gallery lists each routine in menu order.
    action=stories[key]?.[1]
    if(!action)throw new Error('Missing routine list for '+key)
  }else{
    const manifest=read('characters/'+key+'/character.json')
    if(manifest.version!==row.version||card!==row&&manifest.bodyVersion!==card.version)throw new Error('Manifest mismatch '+key)
    action=manifest.routine||manifest.role||''
  }
  const looks={}
  for(const [look,pic] of Object.entries(card.previews)){
    const data=fs.readFileSync('characters/'+pic.file)
    if(digest(data)!==pic.sha256)throw new Error('Invalid preview '+pic.file)
    const path='assets/library/'+key+'-'+look+'.webp'
    fs.writeFileSync('website/'+path,data)
    looks[look]=path+'?v='+pic.sha256.slice(0,10)
  }
  entries.push({key,starter,looks,name:row.name,group:row.collection,bytes:card.size,action})
}
if(entries.length!==catalog.length||entries.length!==new Set(entries.map(e=>e.key)).size)throw new Error('Duplicate or missing entry')
fs.writeFileSync('website/library.json',JSON.stringify(entries))
if(process.argv.includes('--gallery')){
  console.log(entries.length,'characters')
  process.exit(0)
}
const releases=[]
for(let page=1;;page++){
  const response=await fetch('https://api.github.com/repos/Vijay-Janarthanan/drift/releases?per_page=100&page='+page,{headers:{'User-Agent':'Drift-site-builder',...(process.env.GH_TOKEN?{Authorization:'Bearer '+process.env.GH_TOKEN}:{})}})
  if(!response.ok)throw new Error('GitHub '+response.status)
  const batch=await response.json()
  releases.push(...batch)
  if(batch.length<100)break
}
const snapshot=summarize(releases)
const doc=fs.readFileSync('README.md','utf8')
const page=fs.readFileSync('website/index.html','utf8')
const root='https://github.com/Vijay-Janarthanan/drift/releases/download/'+snapshot.tag+'/'
if(snapshot.tag!=='v'+read('app/channel.json').version)throw new Error('Release and app versions differ')
for(const name of Object.keys(snapshot.assets)){
  if(!doc.includes(root+name+')')||!page.includes(root+name+'"'))throw new Error('Update the release links for '+name)
}
const label=name=>(snapshot.assets[name].size/1e6).toFixed(1)+' MB'
fs.writeFileSync('website/downloads.json',JSON.stringify(snapshot,null,2)+'\n')
const {total,count,windows,apple,intel}=snapshot
const date=new Date().toLocaleDateString('en-GB',{day:'numeric',month:'short',year:'numeric',timeZone:'UTC'})
const summary='**'+total+' desktop downloads** across '+count+' stable releases as of '+date+' UTC. Windows accounts for '+windows+', Apple silicon '+apple+' and Intel Macs '+intel+'.'
const docsWithSizes=doc.replace(/\[([^\]\n]+)\]\(([^)\n]+)\)/g,(match,title,url)=>{
  const name=url.startsWith(root)&&url.slice(root.length)
  if(!Object.hasOwn(snapshot.assets,name))return match
  return '['+title.replace(/ · [0-9.]+ MB$/,'')+' · '+label(name)+']('+url+')'
})
fs.writeFileSync('README.md',docsWithSizes.replace(/<!-- download-counts -->[\s\S]*?<!-- \/download-counts -->/,'<!-- download-counts -->\n'+summary+'\n<!-- /download-counts -->'))
const pageWithSizes=page.replace(/(data-file="([^"]+)"[^>]*>(?:(?!<\/a>)[\s\S])*?<span class="lib-format"><b>[^<]+<\/b><small>)[^<]*(?=<\/small>)/g,
  (_,prefix,name)=>prefix+label(name))
fs.writeFileSync('website/index.html',pageWithSizes.replace(/(data-stat="(total|count|windows|apple|intel)">)[0-9,]+/g,(_,prefix,key)=>prefix+snapshot[key]))
console.log(snapshot.tag,snapshot.total,snapshot.count,'releases',entries.length,'characters')
