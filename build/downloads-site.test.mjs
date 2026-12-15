import assert from 'node:assert/strict'
import test from 'node:test'
import {readFileSync} from 'node:fs'
import {summarize} from '../website/stats.mjs'

const asset=(name,n)=>({name:'Drift-'+name,download_count:n,size:1234})
const current={tag_name:'v2.1.0',published_at:'2026-03-02',assets:[
  asset('Windows-x64.zip',1),asset('Apple-Silicon.dmg',2),asset('Apple-Silicon.zip',3),
  asset('Intel.dmg',4),asset('Intel.zip',5),asset('Browser.zip',100),
  {name:'SHA256SUMS.txt',download_count:150,size:20}
]}
test('only desktop installers and archives across stable releases count',()=>{
  const old={tag_name:'v2.0.0',published_at:'2026-03-01',assets:[asset('Intel.zip',2)]}
  const results=summarize([old,{...current,draft:true},{...current,prerelease:true},current])
  assert.equal(results.tag,'v2.1.0')
  assert.equal(results.count,2)
  assert.deepEqual([results.total,results.windows,results.apple,results.intel],[17,1,5,11])
  assert.equal(results.assets['Drift-Intel.zip'].count,5)
})
test('never present partial data as a complete total',()=>{
  assert.throws(()=>summarize([]))
  assert.throws(()=>summarize([{...current,assets:current.assets.slice(1)}]))
  assert.throws(()=>summarize([{...current,assets:[...current.assets,asset('Intel.zip',-1)]}]))
})
test('snapshot, release links, app version and gallery match',()=>{
  const read=file=>JSON.parse(readFileSync(file))
  const data=read('website/downloads.json'),html=readFileSync('website/index.html','utf8')
  assert.equal(data.tag,'v'+read('app/channel.json').version)
  assert.equal(data.total,data.apple+data.intel+data.windows)
  for(const key of ['apple','intel','windows','total','count'])assert.ok(html.includes('data-stat="'+key+'">'+data[key]+'<'))
  for(const name of Object.keys(data.assets))assert.ok(html.includes('/releases/download/'+data.tag+'/'+name))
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
