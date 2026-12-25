'use strict'
const $=(s,r=document)=>r.querySelector(s),$$=(s,r=document)=>[...r.querySelectorAll(s)]
const calm=matchMedia('(prefers-reduced-motion:reduce)').matches,clamp=(v,a=0,b=1)=>Math.max(a,Math.min(b,v)),smooth=k=>(k=clamp(k),k*k*(3-2*k))
for(const e of $$('[data-icon]'))e.innerHTML=icons[e.dataset.icon]||''

// The same springs the app uses.
class Spring{
 constructor(v,k=280,d=22){Object.assign(this,{v,to:v,vel:0,k,d})}
 step(dt,pace=1,bounce='subtle'){
  let z=this.d/(2*Math.sqrt(this.k));z=bounce==='none'?Math.max(1,z):bounce==='playful'?z*.55:z
  const k=this.k*pace*pace,d=2*z*Math.sqrt(k),n=Math.max(1,Math.ceil(dt/.004)),h=dt/n
  for(let i=0;i<n;i++){this.vel+=((this.to-this.v)*k-d*this.vel)*h;this.v+=this.vel*h}
  if(Math.abs(this.to-this.v)<.05&&Math.abs(this.vel)<1.5){this.v=this.to;this.vel=0}
  return this.v!==this.to||this.vel!==0
 }
}

// The bar is clear over the hero.
const header = $('#bar'), hero = $('#top')
function barContrast(){header.classList.toggle('over', hero.getBoundingClientRect().bottom > header.offsetHeight)}
addEventListener('scroll',barContrast,{passive:true})
addEventListener('resize',barContrast)
barContrast()

// The menu of narrow screens closes behind whoever has used it.
{
 const menu=$('.menu');document.addEventListener('click',e=>{if(menu.open&&(e.target.closest('.menu a')||!menu.contains(e.target)))menu.open=false})
 menu.addEventListener('keydown',e=>{if(e.key==='Escape'&&menu.open){menu.open=false;$('summary',menu).focus()}})
}

// Films play only while they can be seen. Each one has a button, and whoever stopped a film finds it stopped. Their first pictures load shortly before they are needed.
function holdable(v,host){
 const b=document.createElement('button');b.type='button';b.className='hold';host.append(b)
 const name=v.dataset.name||v.closest(':is(figure,article,section,.pair,.film):has(h2,h3)')?.querySelector('h2,h3')?.textContent,draw=()=>{b.innerHTML=icons[v.held?'play-fill':'pause-fill'];b.setAttribute('aria-label',(v.held?'Play the film':'Stop the film')+(name?': '+name:''))}
 b.addEventListener('click',()=>{v.held=!v.held;draw();if(v.held)v.pause();else v.play().catch(()=>{})});v.addEventListener('play',()=>{if(v.held){v.held=false;draw()}});draw()
}
if(matchMedia('(max-width:767px)').matches)for(const v of $$('video[data-phone]')){v.width=720;v.height=900;v.src=v.dataset.phone+'.mp4';v.dataset.poster=v.dataset.phone+'.jpg'}   // Filmed upright and closer.
const watch=new IntersectionObserver(es=>es.forEach(({target:v,isIntersecting:on})=>{if(on&&!v.held)v.play().catch(()=>{});else if(!on)v.pause()}),{threshold:.25})
for(const v of $$('video[data-play]')){if(calm)v.controls=true;else{watch.observe(v);holdable(v,v.parentElement)}}
const near=new IntersectionObserver(es=>es.forEach(({target:v,isIntersecting:on})=>{if(on){near.unobserve(v);if(!v.poster)v.poster=v.dataset.poster}}),{rootMargin:'900px 0px'})
for(const v of $$('video[data-poster]'))near.observe(v)

// While the second notch slides out in the film, the steps beside it light up in turn.
{
 const film=$('.screen video'),steps=$$('#story li'),from=[.15,1.25,2.6,4.6];let on=false
 const loop=()=>{if(film.paused){on=false;return}const t=film.currentTime;steps.forEach((e,i)=>e.style.setProperty('--on',smooth((t-from[i])/.25)*(1-smooth((t-from[i+1])/.25))));requestAnimationFrame(loop)}
 if(!calm)film.addEventListener('playing',()=>{if(!on){on=true;loop()}})
 $('[data-alert]').addEventListener('click',e=>drift.notice(e.detail===0&&e.currentTarget))
}

// Day and evening: the line follows the slider. It moves once by itself, so that one sees that it can.
{
 const box=$('#evening'),bar=$('input',box);let touched=false
 const put=n=>{box.style.setProperty('--k',n/100);bar.setAttribute('aria-valuetext',n<4?'Evening':n>96?'Day':Math.round(n)+' percent day')}
 bar.addEventListener('input',()=>{touched=true;put(+bar.value)});put(50)
 if(!calm){
  let done=false;bar.value=100;put(100)
  new IntersectionObserver(es=>{
   if(done||!es.some(e=>e.isIntersecting))return
   done=true;const from=performance.now()
   requestAnimationFrame(function go(t){if(touched)return;const k=smooth((t-from-500)/1700);bar.value=100-52*k;put(100-52*k);if(k<1)requestAnimationFrame(go)})
  },{threshold:.6}).observe(box)
 }
}

// The notch you can pull.
{
 const svg=$('#pull'),path=$('path',svg),text=$('text',svg),W=new Spring(250,260,24),H=new Spring(58,280,22),X=new Spring(0,190,19),L=new Spring(0,620,36);let drag=null,on=false,last=0
 const pick=n=>$(`input[name=${n}]:checked`).value
 function draw(){
  const c=svg.clientWidth/2,w=Math.max(120,W.v),h=Math.max(26,H.v),r=Math.min(h*.5,30),e=h-r,f=Math.min(14,e-2),m=(f+e)/2,a=c-w/2,b=c+w/2,s=X.v*clamp((h-24)/70),t=L.v
  // Both ends of each side run straight down, so a sideways pull bends without a corner.
  path.setAttribute('d',`M${a-f} -1C${a-2} -1 ${a} 5 ${a} ${f}C${a} ${m} ${a+s} ${m} ${a+s} ${e}Q${a+s} ${h+t} ${a+s+r} ${h+t}L${b+s-r} ${h+t}Q${b+s} ${h+t} ${b+s} ${e}C${b+s} ${m} ${b} ${m} ${b} ${f}C${b} 5 ${b+2} -1 ${b+f} -1Z`)
  text.setAttribute('x',c+s);text.setAttribute('y',h+t-24)
 }
 function frame(now){const dt=Math.min(.034,(now-last)/1000||.016);last=now;const p=+pick('speed'),b=pick('bounce');let go=drag;for(const s of [W,H,X,L])go=s.step(dt,drag?1.6:p,drag?'none':b)||go;draw();on=!!go;if(on)requestAnimationFrame(frame)}
 const wake=()=>{if(!on){on=true;last=performance.now();requestAnimationFrame(frame)}},give=(x,m)=>(1-1/(Math.abs(x)*.55/m+1))*m*Math.sign(x)
 path.addEventListener('pointerdown',e=>{drag=[e.clientX,e.clientY];path.setPointerCapture(e.pointerId);W.to=266;wake()})
 path.addEventListener('pointermove',e=>{if(!drag)return;const x=e.clientX-drag[0],y=e.clientY-drag[1];H.to=58+give(Math.max(-30,y),230);W.to=266-Math.min(70,Math.max(0,y)*.22);X.to=give(x,130);wake()})
 const drop=()=>{if(!drag)return;drag=null;W.to=250;H.to=58;X.to=0;wake()};path.addEventListener('pointerup',drop);path.addEventListener('pointercancel',drop)
 $('#tug').addEventListener('click',()=>{H.vel+=1500;W.vel-=700;X.vel+=(Math.random()<.5?-1:1)*700;if(calm){H.vel=W.vel=X.vel=0}wake()})
 new ResizeObserver(draw).observe(svg)
}

// Panels rise once as they arrive.
if(!calm){const up=new IntersectionObserver(es=>es.forEach(e=>{if(e.isIntersecting){e.target.classList.add('in');up.unobserve(e.target)}}),{threshold:.12});for(const e of $$('.grid>*,.shot,.stage,.wear')){e.classList.add('rise');up.observe(e)}}
