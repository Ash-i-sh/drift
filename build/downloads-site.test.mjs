import assert from 'node:assert/strict'
import test from 'node:test'
import {readFileSync} from 'node:fs'
import {summarize} from '../website/stats.mjs'

const asset=(name,n)=>({name:'Drift-'+name,download_count:n,size:1234})
const current={tag_name:'v2.1.0',published_at:'2026-03-02',assets:[
  asset('Setup-x64.exe',6),asset('Windows-x64.zip',1),asset('Apple-Silicon.dmg',2),asset('Apple-Silicon.zip',3),
  asset('Intel.dmg',4),asset('Intel.zip',5),asset('Browser.zip',100),
  {name:'SHA256SUMS.txt',download_count:150,size:20}
]}
test('only desktop installers and archives across stable releases count',()=>{
  const old={tag_name:'v2.0.0',published_at:'2026-03-01',assets:[asset('Intel.zip',2)]}
  const results=summarize([old,{...current,draft:true},{...current,prerelease:true},current])
  assert.equal(results.tag,'v2.1.0')
  assert.equal(results.count,2)
  assert.deepEqual([results.total,results.windows,results.apple,results.intel],[23,7,5,11])
  assert.equal(results.assets['Drift-Setup-x64.exe'].count,6)
  assert.equal(results.assets['Drift-Intel.zip'].count,5)
})
test('never present partial data as a complete total',()=>{
  assert.throws(()=>summarize([]))
  assert.throws(()=>summarize([{...current,assets:current.assets.slice(1)}]))
  assert.throws(()=>summarize([{...current,assets:current.assets.filter(a=>a.name!=='Drift-Windows-x64.zip')}]))
  assert.throws(()=>summarize([{...current,assets:[...current.assets,asset('Intel.zip',-1)]}]))
})
test('snapshot, release links, app version and gallery match',()=>{
  const read=file=>JSON.parse(readFileSync(file))
  const data=read('website/downloads.json'),html=readFileSync('website/index.html','utf8')
  assert.equal(data.tag,'v'+read('app/channel.json').version)
  assert.equal(data.total,data.apple+data.intel+data.windows)
  for(const key of ['apple','intel','windows','total','count'])assert.ok(html.includes('data-stat="'+key+'">'+data[key]+'<'))
  const readme=readFileSync('README.md','utf8')
  for(const [name,asset] of Object.entries(data.assets)){
    const path='/releases/download/'+data.tag+'/'+name
    assert.ok(html.includes(path),name)
    assert.ok(readme.includes(path),name)
    const size=(asset.size/1e6).toFixed(1)+' MB'
    assert.ok(readme.includes(size+'](https://github.com/Vijay-Janarthanan/drift'+path+')'),name)
    if(html.includes('data-file="'+name+'"')){
      const card=html.split('data-file="'+name+'"')[1].split('</a>')[0]
      const platform=name.includes('Intel')?'Intel processor':name.includes('Apple')?'Apple silicon · M series':'10 or 11 · x64'
      assert.ok(card.includes('<small>'+platform+'</small>'),name)
      assert.ok(card.split('class="lib-format"')[1].includes('<small>'+size+'</small>'),name)
    }
  }
  assert.ok(html.includes('data-platform="windows" data-file="Drift-Setup-x64.exe"'))
  assert.ok(html.includes('Drift-Windows-x64.zip">Windows portable</a>'))
  const row=read('characters/catalogue.json').characters, web=read('website/library.json')
  assert.equal(row.length,web.length)
  for(const {key,bytes,looks} of web){
    const card=row.find(e=>e.id===key)
    assert.equal(card.size,bytes)
    for(const [kind,shot] of Object.entries(card.previews)){
      assert.deepEqual(readFileSync('website/'+looks[kind].split('?')[0]),readFileSync('characters/'+shot.file))
    }
  }
})
