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
const doc=fs.readFileSync('README.md','utf8')
const page=fs.readFileSync('website/index.html','utf8')
const root='https://github.com/Vijay-Janarthanan/drift/releases/download/'+snapshot.tag+'/'
if(snapshot.tag!=='v'+read('app/channel.json').version)throw new Error('Release and app versions differ')
for(const name of Object.keys(snapshot.assets)){
  if(!doc.includes(root+name+')')||!page.includes(root+name+'"'))throw new Error('Update the release links for '+name)
}
const label=name=>(snapshot.assets[name].size/1e6).toFixed(1)+' MB'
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
