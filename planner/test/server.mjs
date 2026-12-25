// A small file server for tests, on a free port of this computer only. node planner/test/server.mjs [port]
//   /web/...   the page          /test/...  the stand-in for Drift and what the tests need
import http from 'node:http';import fs from 'node:fs';import path from 'node:path';import {fileURLToPath,pathToFileURL} from 'node:url';
const HOME=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'..'),TYPES={html:'text/html; charset=utf-8',js:'text/javascript; charset=utf-8',mjs:'text/javascript; charset=utf-8',css:'text/css; charset=utf-8',json:'application/json',jpg:'image/jpeg',png:'image/png',webp:'image/webp',svg:'image/svg+xml',woff2:'font/woff2',bin:'application/octet-stream',wav:'audio/wav'};
export function startServer({port=0,home=HOME}={}){
  const server=http.createServer((q,r)=>{
    let p;try{p=decodeURIComponent(new URL(q.url,'http://x').pathname)}catch{r.writeHead(400);return r.end()}
    const file=path.resolve(home,'.'+p);
    if(!file.startsWith(home+path.sep)||!fs.statSync(file,{throwIfNoEntry:false})?.isFile()){r.writeHead(404,{'content-type':'text/plain'});return r.end('no such file: '+p)}
    r.writeHead(200,{'content-type':TYPES[path.extname(file).slice(1)]||'application/octet-stream','cache-control':'no-store','x-content-type-options':'nosniff'});fs.createReadStream(file).pipe(r);
  });
  return new Promise((yes,no)=>{server.once('error',no);server.listen(port,'127.0.0.1',()=>yes({url:`http://127.0.0.1:${server.address().port}`,port:server.address().port,close:()=>new Promise(d=>{server.closeAllConnections();server.close(d)})}))});
}
if(process.argv[1]&&import.meta.url===pathToFileURL(process.argv[1]).href){const s=await startServer({port:+process.argv[2]||0});console.log(s.url+'/test/harness.html?module=slate&day=normal&light=morning')}
