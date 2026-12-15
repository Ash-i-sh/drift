// Run from the project root after publishing a stable release.
import fs from 'node:fs'
import crypto from 'node:crypto'
import {summarize} from '../website/stats.mjs'
const releases=[]
for(let page=1;;page++){
  const response=await fetch('https://api.github.com/repos/Vijay-Janarthanan/drift/releases?per_page=100&page='+page,{headers:{'User-Agent':'Drift-site-builder',...(process.env.GH_TOKEN?{Authorization:'Bearer '+process.env.GH_TOKEN}:{})}})
  if(!response.ok)throw new Error('GitHub '+response.status)
  const batch=await response.json()
  releases.push(...batch)
  if(batch.length<100)break
}
const snapshot=summarize(releases)
const read=p=>JSON.parse(fs.readFileSync(p))
const starters=read('build/starter-characters.json'), miniatures=read('build/miniatures.json')
const catalog=read('characters/catalogue.json').characters
const entries=[]
fs.mkdirSync('website/assets/library',{recursive:true})
for(const key of [...Object.keys(miniatures),...starters]){
  const row=catalog.find(r=>r.id===key)
  const manifest=read('characters/'+key+'/character.json')
  const starter=starters.includes(key)
  const digest=data=>crypto.createHash('sha256').update(data).digest('hex')
  if(!row||digest(fs.readFileSync('characters/'+row.file))!==row.sha256||manifest.version!==row.version)throw new Error('Archive mismatch '+key)
  const looks={}
  for(const [look,pic] of Object.entries(row.previews)){
    const data=fs.readFileSync('characters/'+pic.file)
    if(digest(data)!==pic.sha256)throw new Error('Invalid preview '+pic.file)
    const path='assets/library/'+key+'-'+look+'.webp'
    fs.writeFileSync('website/'+path,data)
    looks[look]=path+'?v='+pic.sha256.slice(0,10)
  }
  entries.push({key,starter,looks,name:row.name,group:row.collection,bytes:row.size,action:manifest.routine||manifest.role||''})
}
if(entries.length!==catalog.length||entries.length!==new Set(entries.map(e=>e.key)).size)throw new Error('Duplicate or missing entry')
fs.writeFileSync('website/library.json',JSON.stringify(entries))
fs.writeFileSync('website/downloads.json',JSON.stringify(snapshot,null,2)+'\n')
console.log(snapshot.tag,snapshot.total,snapshot.count,'releases',entries.length,'characters')
