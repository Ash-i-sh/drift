const files={
  'Drift-Setup-x64.exe':'windows',
  'Drift-Windows-x64.zip':'windows',
  'Drift-Apple-Silicon.dmg':'apple',
  'Drift-Apple-Silicon.zip':'apple',
  'Drift-Intel.dmg':'intel',
  'Drift-Intel.zip':'intel'
}
export function summarize(releases){
  const stable=releases.filter(r=>!r.draft&&!r.prerelease&&/^v\d+\.\d+\.\d+$/.test(r.tag_name))
    .sort((a,b)=>Date.parse(b.published_at)-Date.parse(a.published_at))
  if(!stable.length)throw new Error('No stable release')
  const latest=stable[0], out={tag:latest.tag_name,published:latest.published_at,count:stable.length,total:0,windows:0,apple:0,intel:0,assets:{}}
  for(const release of stable)for(const a of release.assets){
    if(release===latest&&Object.hasOwn(files,a.name))out.assets[a.name]={size:a.size,count:a.download_count}
    if(!Object.hasOwn(files,a.name))continue
    if(!Number.isSafeInteger(a.download_count)||a.download_count<0||!(a.size>0))throw new Error('Bad asset data')
    out[files[a.name]]+=a.download_count
    out.total+=a.download_count
  }
  if(!Object.keys(files).every(k=>out.assets[k]))throw new Error('Incomplete download set')
  return out
}
