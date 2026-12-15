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

// Video with transparency: the picture sits above its matte in one ordinary file.
class Clear{
 constructor(canvas,src){
  this.canvas=canvas;const v=this.video=document.createElement('video');Object.assign(v,{muted:true,playsInline:true,preload:'auto',src})
  const gl=this.gl=canvas.getContext('webgl',{premultipliedAlpha:true});if(!gl)throw Error('no webgl')
  const make=(t,s)=>{const o=gl.createShader(t);gl.shaderSource(o,s);gl.compileShader(o);return o},p=gl.createProgram()
  gl.attachShader(p,make(gl.VERTEX_SHADER,'attribute vec2 a;varying vec2 v;void main(){v=vec2(a.x*.5+.5,.5-a.y*.5);gl_Position=vec4(a,0.,1.);}'))
  gl.attachShader(p,make(gl.FRAGMENT_SHADER,'precision mediump float;varying vec2 v;uniform sampler2D t;void main(){float y=clamp(v.y,.003,.997)*.5;float m=clamp((texture2D(t,vec2(v.x,y+.5)).r-.02)/.96,0.,1.);gl_FragColor=vec4(min(texture2D(t,vec2(v.x,y)).rgb,vec3(m)),m);}'))
  gl.linkProgram(p);gl.useProgram(p);gl.bindBuffer(gl.ARRAY_BUFFER,gl.createBuffer());gl.bufferData(gl.ARRAY_BUFFER,new Float32Array([-1,-1,3,-1,-1,3]),gl.STATIC_DRAW)
  gl.enableVertexAttribArray(0);gl.bindAttribLocation(p,0,'a');gl.vertexAttribPointer(gl.getAttribLocation(p,'a'),2,gl.FLOAT,false,0,0)
  gl.bindTexture(gl.TEXTURE_2D,gl.createTexture());for(const k of [gl.TEXTURE_WRAP_S,gl.TEXTURE_WRAP_T])gl.texParameteri(gl.TEXTURE_2D,k,gl.CLAMP_TO_EDGE);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MIN_FILTER,gl.LINEAR)
 }
 draw(){const {gl,video}=this;if(video.readyState<2)return false;gl.viewport(0,0,this.canvas.width,this.canvas.height);gl.texImage2D(gl.TEXTURE_2D,0,gl.RGB,gl.RGB,gl.UNSIGNED_BYTE,video);gl.drawArrays(gl.TRIANGLES,0,3);return true}
}

// The bar is clear over the hero.
new IntersectionObserver(([e])=>$('#bar').classList.toggle('over',e.isIntersecting),{rootMargin:'-60px 0px -90% 0px'}).observe($('#top'))

// The second notch follows the scroll position while its section is on screen.
{
 const box=$('#alerts'),steps=$$('#story li');let film,seen=false
 try{film=new Clear($('#split'),'assets/split.mp4?v=130-demos2')}catch{}
 const v=film&&film.video;let shown=0,last=-1
 const put=k=>{[[.05,.36],[.36,.74],[.74,1.1]].forEach(([a,b],i)=>steps[i].style.setProperty('--on',smooth((k-a+.05)/.08)*(1-smooth((k-b)/.08))))}
 const loop=()=>{
  if(!seen)return
  const r=box.getBoundingClientRect(),k=clamp(-r.top/(r.height-innerHeight));shown+=(k-shown)*.18;if(Math.abs(k-shown)<.0005)shown=k;put(shown)
  if(v&&v.duration&&!v.seeking){const t=Math.round(shown*(v.duration-.05)*60)/60;if(t!==last){last=t;v.currentTime=t}}
  try{film&&film.draw()}catch{film=null}
  requestAnimationFrame(loop)
 }
 if(calm){if(v)v.addEventListener('loadeddata',()=>{v.currentTime=1.5;v.addEventListener('seeked',()=>{try{film.draw()}catch{}},{once:true})},{once:true})}
 else new IntersectionObserver(([e])=>{const was=seen;seen=e.isIntersecting;if(seen&&!was)loop()}).observe(box)
}

// Recordings play only while they can be seen.
const watch=new IntersectionObserver(es=>es.forEach(({target:v,isIntersecting:on})=>{if(on)v.play().catch(()=>{});else v.pause()}),{threshold:.25})
for(const v of $$('video[data-play]'))calm?v.controls=true:watch.observe(v)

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

// Put the visitor's system first.
{const mac=/Mac/.test(navigator.platform||navigator.userAgent),best=$(`[data-os=${mac?'mac':'win'}]`);best.classList.add('best');best.parentNode.prepend(best)}

// Panels rise once as they arrive.
if(!calm){const up=new IntersectionObserver(es=>es.forEach(e=>{if(e.isIntersecting){e.target.classList.add('in');up.unobserve(e.target)}}),{threshold:.12});for(const e of $$('.grid>*,.stage,.wear,.sheet,.files a')){e.classList.add('rise');up.observe(e)}}
