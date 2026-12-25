// A picture of a page of the planner, with the stand-in behind it, as the window shows it:
//   node planner/test/look.mjs out.png page=today 1600x1000 day=full hour=9.6 js="..." scroll=600 full wait=400 contrast overlaps
// hour holds the light still, full takes the whole page, js runs in the page before the picture. Prints errors, and what is wrong with contrast or words that overlap.
import {studio,asWindow} from './shoot.mjs';
const arg=process.argv.slice(2),val=(k,d='')=>{const a=arg.find(a=>a.startsWith(k+'='));return a?a.slice(k.length+1):d},out=arg.find(a=>/\.(png|jpe?g)$/i.test(a)),[w,h]=(arg.find(a=>/^\d+x\d+$/.test(a))||'1600x1000').split('x').map(Number),t=await studio({gpu:!arg.includes('soft')});let bad=0;
try{
  const p=await t.page('',{url:t.url+'/web/index.html',w,h,init:asWindow(val('day','full'),val('more','{habits:true}')),motion:arg.includes('still')?'reduce':''}),page=val('page','today');
  await p.until('document.documentElement.dataset.ready==="yes"');if(page!=='today')await p.eval(`planner.ctx.go(${JSON.stringify(page)})`);await p.wait(300);
  if(val('hour'))await p.eval(`(()=>{const s=planner.ctx.scene;s.peek(${+val('hour')});if(s.living){const m=s;m.run(1)}})()`);if(val('js'))console.log(JSON.stringify(await p.eval(val('js'))));
  if(arg.includes('full')){const n=await p.eval('document.getElementById("pages").scrollHeight+44');await p.size(w,Math.min(4000,Math.max(h,n)))}if(val('scroll'))await p.eval(`document.getElementById('pages').scrollTop=${+val('scroll')}`);
  await p.wait(+val('wait','900'));if(out)console.log(await p.shot(out));if(arg.includes('contrast')){const c=(await p.contrast()).filter(a=>a.ratio<a.need);for(const a of c.slice(0,12)){bad=1;console.log(`LOW ${a.ratio} (${a.need}) ${a.text}`)}console.log('contrast looked at')}
  if(arg.includes('overlaps')){const o=await p.overlaps();for(const a of o.slice(0,12)){bad=1;console.log('OVERLAP '+JSON.stringify(a))}}
  for(const e of p.errors){bad=1;console.log(e.slice(0,600))}
}catch(e){console.error(e.message);bad=1}finally{await t.close()}
process.exit(bad);
