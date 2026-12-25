// Cloth that really hangs: a net of small weights held by its pegs and moved by the air, and the light on its folds.
// line.js says what the pieces are and where the pegs sit. Here they get weight and wind, and the graphics card draws them.
import {TAU,mix,clamp} from './draw.js';
const CELL=8,FALL=1500,MOST=2600,PAD=4,SIZE=9;   // CELL: from point to point of a net. SIZE: numbers for one corner: place, normal, place in the picture, how deep it lies.

// ---- the net of a piece, made once for its shape
/** {w, h, pegs, stiff: how much it wants to keep its shape, taut: it does not hang, somebody else places its points} and draw(g), which draws the outline -> the points that lie on cloth, what ties them together, and how they hang when it is still. */
export function netOf({w,h,pegs,stiff=0,taut=false},draw,z,M){
  const c=document.createElement('canvas'),W=c.width=Math.ceil(w+2*PAD),H=c.height=Math.ceil(h+2*PAD),g=c.getContext('2d',{willReadFrequently:true});g.translate(PAD,PAD);draw(g);g.fill();const ink=g.getImageData(0,0,W,H).data,solid=(x,y)=>x>=0&&y>=0&&x<W&&y<H&&ink[(y*W+x)*4+3]>40;
  // Columns run through the pegs, and one row does, so that every peg holds a point.
  let top=0;for(const u of pegs){let y=0;while(y<H&&!solid(Math.round(u*w+PAD),y))y++;top=Math.max(top,y-PAD)}
  const cuts=stops=>{const out=[stops[0]];for(let n=1;n<stops.length;n++){const m=Math.max(1,Math.round((stops[n]-stops[n-1])/CELL));for(let k=1;k<=m;k++)out.push(mix(stops[n-1],stops[n],k/m))}return out},xs=cuts([-PAD,...pegs.map(u=>u*w),w+PAD]),ys=cuts([-PAD,top+3,h+PAD]),nx=xs.length,ny=ys.length,cell=new Uint8Array(nx*ny),id=new Int16Array(nx*ny).fill(-1);
  for(let j=0;j<ny-1;j++)for(let i=0;i<nx-1;i++)scan:for(let y=Math.floor(ys[j]+PAD);y<=ys[j+1]+PAD;y+=2)for(let x=Math.floor(xs[i]+PAD);x<=xs[i+1]+PAD;x+=2)if(solid(x,y)){cell[j*nx+i]=1;break scan}
  const X=[],Y=[],on=(i,j)=>i>=0&&j>=0&&i<nx-1&&j<ny-1&&cell[j*nx+i];for(let j=0;j<ny;j++)for(let i=0;i<nx;i++)if(on(i,j)||on(i-1,j)||on(i,j-1)||on(i-1,j-1)){id[j*nx+i]=X.length;X.push(xs[i]);Y.push(ys[j])}
  // Threads across and down hold firmly, those from corner to corner a little, and over two points the cloth does not like to be folded sharply.
  const N=X.length,at=(i,j)=>i<0||j<0||i>=nx||j>=ny?-1:id[j*nx+i],ties=[],firm=[],bends=[],tris=[],near=new Int16Array(N*4),across=(i,j)=>on(i,j)||on(i,j-1),down=(i,j)=>on(i,j)||on(i-1,j);
  for(let n=0;n<N;n++)near.fill(n,n*4,n*4+4);
  for(let j=0;j<ny;j++)for(let i=0;i<nx;i++){const a=at(i,j);if(a<0)continue;
    if(down(i,j)){const b=at(i,j+1);ties.push(a,b);firm.push(1);near[a*4+3]=b;near[b*4+2]=a;if(down(i,j+1))bends.push(a,at(i,j+2))}
    if(across(i,j)){const b=at(i+1,j);ties.push(a,b);firm.push(1);near[a*4+1]=b;near[b*4]=a;if(across(i+1,j))bends.push(a,at(i+2,j))}
    if(on(i,j)){const b=at(i+1,j),c=at(i,j+1),d=at(i+1,j+1);ties.push(a,d,b,c);firm.push(stiff?.95:.3,stiff?.95:.3);if(stiff&&on(i+1,j+1)&&on(i+1,j)&&on(i,j+1)){ties.push(a,at(i+2,j+2),at(i+2,j),at(i,j+2));firm.push(1,1)}(i+j)%2?tris.push(a,b,d,a,d,c):tris.push(a,b,c,b,d,c)}}
  const long=(l,f=1)=>Float32Array.from({length:l.length/2},(_,n)=>Math.hypot(X[l[2*n]]-X[l[2*n+1]],Y[l[2*n]]-Y[l[2*n+1]])*f),row=ys.indexOf(top+3),pins=pegs.map(u=>at(xs.findIndex(x=>Math.abs(x-u*w)<.01),row)),far=pins.map(p=>Float32Array.from(X,(x,n)=>Math.hypot(x-X[p],Y[n]-Y[p])));
  // The middle of the piece from top to bottom: what the pointer and the tests ask for.
  const spine=Array.from({length:7},(_,n)=>{const y=mix(top+3,h,n/6);let best=0,d=1e9;for(let k=0;k<N;k++){const q=Math.abs(Y[k]-y)*3+Math.abs(X[k]-w/2);if(q<d){d=q;best=k}}return best});
  const net={N,w,h,pegs,pins,far,near,spine,keep:stiff||26,lie:Float32Array.from(X,(x,n)=>z(x/w,Y[n]/h)),X:Float32Array.from(X),Y:Float32Array.from(Y),ties:Int16Array.from(ties),firm:Float32Array.from(firm),rest:long(ties),bends:Int16Array.from(bends),bow:long(bends,.86),tris:Uint16Array.from(tris),uv:Float32Array.from({length:N*2},(_,n)=>n%2?(Y[n>>1]+M)/(h+2*M):(X[n>>1]+M)/(w+2*M)),buffer:null,calm:null};
  // How it hangs when nobody touches it: let it fall once, unseen.
  if(taut)return net;const s=sway(net),p=net.pegs.map(u=>[(u-.5)*w*TIGHT,0]).flat();for(let n=0;n<N;n++){s.P[3*n]=X[n]-w/2;s.P[3*n+1]=Y[n]-top-3;s.P[3*n+2]=net.lie[n]}for(let n=0;n<130;n++){hang(s,p,1,1/60,null);for(let i=0;i<3*N;i++)s.V[i]*=.9}net.calm=s.P.slice();return net;
}
/** The pegs sit a little closer than the cloth is wide, so it bends between them. */
export const TIGHT=.90;
/** One piece of a net: where its points are, how fast, which way they look. */
export const sway=net=>({net,P:new Float32Array(net.N*3),V:new Float32Array(net.N*3),D:new Float32Array(net.N*3),O:new Float32Array(net.N),pins:null});
/** Hangs it up at once, quiet, at this place. */
export function put(s,x,y,k){const {calm,N}=s.net;for(let n=0;n<N;n++){s.P[3*n]=x+calm[3*n]*k;s.P[3*n+1]=y+calm[3*n+1]*k;s.P[3*n+2]=calm[3*n+2]*k}s.V.fill(0);s.pins=null;look(s)}
export function shift(s,x,y){for(let n=0,l=s.P.length;n<l;n+=3){s.P[n]+=x;s.P[n+1]+=y}if(s.pins)for(let n=0;n<s.pins.length;n+=2){s.pins[n]+=x;s.pins[n+1]+=y}}
/** A push of air that is over at once, stronger at the lower end. */
export function blow(s,x,z){const {N,Y,h}=s.net;for(let n=0;n<N;n++){const q=clamp(Y[n]/h);s.V[3*n]+=x*q;s.V[3*n+2]+=z*q}}
/** pins: x and y of every peg, or null when it falls. k: its size. air(x, y, n) fills the wind at a point into AIR. */
export const AIR=new Float32Array(2);const wind=new Float32Array(2048);
export function hang(s,pins,k,dt,air){
  const {net,P,V,D}=s,{N,ties,firm,rest,bends,bow,far,lie,keep}=net,m=Math.max(1,Math.min(8,Math.ceil(dt/.0057))),h=dt/m,stay=Math.exp(-h*.75),from=s.pins||pins,Q=s.last||(s.last=new Float32Array(N*3)),held=net.pins;
  for(let n=0;n<N;n++){if(air){air(P[3*n],P[3*n+1],n);wind[2*n]=AIR[0];wind[2*n+1]=AIR[1]}else wind[2*n]=wind[2*n+1]=0}
  // Cloth remembers its folds: every point wants to lie a little before or behind the others.
  for(let q=1;q<=m;q++){
    for(let n=0,i=0;n<N;n++,i+=3){
      // Air pushes only against the face of the cloth. So it bellies, and so it comes to rest.
      const a=D[i],b=D[i+1],c=D[i+2],f=clamp(((wind[2*n]-V[i])*a-V[i+1]*b+(wind[2*n+1]-V[i+2])*c)*3.6,-4200,4200)*h;
      V[i]+=(wind[2*n]-V[i])*.9*h;V[i]=clamp((V[i]+a*f)*stay,-MOST,MOST);V[i+1]=clamp((V[i+1]+b*f+FALL*h)*stay,-MOST,MOST);V[i+2]=clamp((V[i+2]+c*f+(lie[n]*k-P[i+2])*keep*h)*stay,-MOST,MOST);
      Q[i]=P[i];Q[i+1]=P[i+1];Q[i+2]=P[i+2];P[i]+=V[i]*h;P[i+1]+=V[i+1]*h;P[i+2]+=V[i+2]*h}
    const pin=()=>{if(pins)for(let j=0;j<held.length;j++){const i=held[j]*3,u=q/m;P[i]=mix(from[2*j],pins[2*j],u);P[i+1]=mix(from[2*j+1],pins[2*j+1],u);P[i+2]=0}};pin();
    for(let n=0,e=rest.length;n<e;n++){const i=ties[2*n]*3,j=ties[2*n+1]*3,x=P[j]-P[i],y=P[j+1]-P[i+1],z=P[j+2]-P[i+2],d=Math.sqrt(x*x+y*y+z*z)||1,o=(d-rest[n]*k)/d*.5*firm[n];P[i]+=x*o;P[i+1]+=y*o;P[i+2]+=z*o;P[j]-=x*o;P[j+1]-=y*o;P[j+2]-=z*o}
    for(let n=0,e=bow.length;n<e;n++){const i=bends[2*n]*3,j=bends[2*n+1]*3,x=P[j]-P[i],y=P[j+1]-P[i+1],z=P[j+2]-P[i+2],d=Math.sqrt(x*x+y*y+z*z)||1,l=bow[n]*k;if(d<l){const o=(d-l)/d*.10;P[i]+=x*o;P[i+1]+=y*o;P[i+2]+=z*o;P[j]-=x*o;P[j+1]-=y*o;P[j+2]-=z*o}}
    pin();
    // No thread gets longer: nothing is further from a peg than the cloth allows.
    if(pins)for(let j=0;j<held.length;j++){const a=held[j]*3,x0=P[a],y0=P[a+1],l=far[j];for(let n=0,i=0;n<N;n++,i+=3){const x=P[i]-x0,y=P[i+1]-y0,z=P[i+2],r=l[n]*k*1.01,d=x*x+y*y+z*z;if(d>r*r&&r>0){const o=r/Math.sqrt(d);P[i]=x0+x*o;P[i+1]=y0+y*o;P[i+2]=z*o}}}
    const e=1/h;for(let i=0,l=N*3;i<l;i++)V[i]=(P[i]-Q[i])*e;
  }
  if(pins){(s.pins||(s.pins=new Float32Array(pins.length))).set(pins)}look(s);
}
/** Cloth thrown over something round, as a piece lies among others in a basket. It falls once, unseen. -> a net at rest and the room it takes. */
export function heaped(net,seed){
  const {N,X,Y,w,h}=net,s=sway({...net,keep:0,buffer:null}),R=Math.min(w,h)*.40,a=.5+seed*1.9,c=Math.cos(a),q=Math.sin(a),balls=[[0,R,0,R],[-R*.8,R*1.25,R*.25,R*.72],[R*.85,R*1.2,-R*.1,R*.76],[R*.1,R*1.35,R*.7,R*.7]],{P,V}=s;
  for(let n=0;n<N;n++){const x=X[n]-w/2,y=Y[n]-h/2;P[3*n]=x*c-y*q;P[3*n+1]=-3+2.4*Math.sin(x*.21+seed)*Math.cos(y*.17+seed*2);P[3*n+2]=x*q+y*c}
  for(let t=0;t<64;t++){hang(s,null,1,1/60,null);for(let i=0;i<3*N;i++)V[i]*=.94;for(let i=0;i<3*N;i+=3)for(const [x,y,z,r] of balls){const u=P[i]-x,v=P[i+1]-y,o=P[i+2]-z,d=Math.sqrt(u*u+v*v+o*o)||1;if(d<r){const k=r/d;P[i]=x+u*k;P[i+1]=y+v*k;P[i+2]=z+o*k;V[i]*=.4;V[i+1]*=.4;V[i+2]*=.4}}}
  look(s);let x0=1e9,x1=-1e9,y0=1e9;for(let i=0;i<3*N;i+=3){x0=Math.min(x0,P[i]);x1=Math.max(x1,P[i]);y0=Math.min(y0,P[i+1]+P[i+2]*.3)}return{s,x0,x1,y0};
}
/** Which way every point looks, and how deep it lies between its neighbours. */
export function look({net:{N,near},P,D,O}){
  for(let n=0,i=0;n<N;n++,i+=3){const l=near[4*n]*3,r=near[4*n+1]*3,u=near[4*n+2]*3,d=near[4*n+3]*3,ax=P[r]-P[l],ay=P[r+1]-P[l+1],az=P[r+2]-P[l+2],bx=P[d]-P[u],by=P[d+1]-P[u+1],bz=P[d+2]-P[u+2],x=ay*bz-az*by,y=az*bx-ax*bz,z=ax*by-ay*bx,s=1/(Math.sqrt(x*x+y*y+z*z)||1);D[i]=x*s;D[i+1]=y*s;D[i+2]=z*s;const o=P[i+2]-(P[l+2]+P[r+2])*.5;O[n]+=(o-O[n])*.6}
}

// ---- the picture, made by the graphics card
const SEE=`#version 300 es
in vec3 p,n;in vec2 t;in float o;uniform vec4 view;uniform vec2 away;uniform float layer;out vec3 N;out vec2 T;out float O;
void main(){N=n;T=t;O=o;vec2 q=(p.xy+vec2(0.,p.z*.30)+away)*view.xy+view.zw;gl_Position=vec4(q,layer-clamp(p.z,-90.,90.)*.00001,1.);}`;
const PAINT=`#version 300 es
precision highp float;in vec3 N;in vec2 T;in float O;uniform sampler2D art,folds;uniform float kind,seen,lit,night,rough;uniform vec3 deep,mid,high;out vec4 c;
const vec3 SUN=vec3(-.52,-.50,.69);
void main(){
  if(kind>8.5){float a=kind<9.5?texture(art,T).a:1.;c=vec4(a*seen);return;}
  vec3 n=normalize(N);bool back=n.z<0.;if(back)n=-n;
  if(kind<.5){   // Cloth
    vec4 k=texture(art,T);if(k.a<.012)discard;vec3 f=texture(folds,T).xyz*2.-1.;n=normalize(n+vec3(f.xy*rough*(back?-1.:1.),0.));
    float d=dot(n,SUN),l=smoothstep(-.30,.96,d),hollow=clamp(1.+(O*.085+f.z*.10*rough),.62,1.10);vec3 a=k.rgb/max(k.a,.001);if(back)a=mix(a,vec3(dot(a,vec3(.3,.59,.11))),.25)*.86;
    // What the sun does not reach has the light of the sky, and some of the sun comes through the thin cloth.
    vec3 day=a*(mix(vec3(.63,.66,.82),vec3(1.10,1.08,1.03),l)*hollow)+a*a*vec3(.22,.17,.12)*(1.-l)*smoothstep(0.,.8,1.-abs(n.z)+.35);day+=vec3(.05,.05,.045)*smoothstep(.80,1.,d);
    vec3 dark=a*(mix(vec3(.27,.30,.50),vec3(.50,.54,.80),l)*hollow)+a*vec3(.60,.40,.18)*exp(-T.y*3.4)*(.35+.65*clamp(-n.y+.6,0.,1.));
    c=vec4(mix(day,dark,night)*(1.+.13*lit),1.)*k.a*seen;return;}
  if(kind<1.5){   // A ribbon of satin: narrow bright bands where it turns to the light
    float w=min(T.x,1.-T.x),e=fwidth(T.x)*1.2,end=1.-T.y-.055*(1.-2.*w),A=clamp(w/e+.5,0.,1.)*clamp(end/max(fwidth(end),.0001)+.5,0.,1.);if(A<.02)discard;
    float d=dot(n,SUN),s=pow(clamp(dot(n,normalize(SUN+vec3(0.,0.,1.))),0.,1.),22.);vec3 a=mix(deep,mid,smoothstep(-.35,.62,d));a=mix(a,high,smoothstep(.50,1.,d)*.55+s*.45);if(back)a=mix(a,deep,.30);a*=1.-.22*smoothstep(.10,.0,w);
    c=vec4(mix(a,a*vec3(.50,.55,.78)+vec3(.14,.09,.02)*exp(-T.y*3.),night)*(1.+.16*lit),1.)*A*seen;return;}
  float d=dot(n,SUN);vec3 a=mix(deep,mid,smoothstep(-.2,.55,d));a=mix(a,high,smoothstep(.45,.98,d));a*=.97+.05*fract(sin(dot(floor(T*60.),vec2(12.9,78.2)))*43758.5);   // Folded paper
  c=vec4(mix(a,a*vec3(.56,.54,.66)+vec3(.10,.06,.0),night)*(1.+.13*lit),1.)*seen;}`;
const FLAT=`#version 300 es
in vec2 p;out vec2 q;void main(){q=p*.5+.5;gl_Position=vec4(p,0.,1.);}`;
const BLUR=`#version 300 es
precision highp float;in vec2 q;uniform sampler2D art;uniform vec2 step_,part;uniform vec4 ink;out vec4 c;void main(){float a=0.;for(int n=-4;n<=4;n++){float w=float(n);a+=texture(art,q*part+step_*w).a*exp(-w*w*.13);}c=ink*(a/4.83);}`;
/** The one loom of the page, or null when there is no graphics card: {draw(g, things, w, h, z, {night, shadow}), ok}.
    A thing: {s: a net with its points, art: {base, folds}, rough} or {kind, points, rows, tint}, and x, y, seen, lit, shade: false when it throws none. night: 0 to 1. */
let one;
export function loom(){if(one===undefined||one&&!one.ok)one=one===undefined?weave():null;return one}
function weave(){
  const canvas=document.createElement('canvas');canvas.width=canvas.height=4;const gl=canvas.getContext('webgl2',{alpha:true,antialias:true,depth:true,stencil:false,premultipliedAlpha:true,powerPreference:'high-performance',failIfMajorPerformanceCaveat:true});if(!gl)return null;
  let ok=true;canvas.addEventListener('webglcontextlost',e=>{e.preventDefault();ok=false});
  const program=(v,f,names)=>{const p=gl.createProgram();for(const [t,s] of [[gl.VERTEX_SHADER,v],[gl.FRAGMENT_SHADER,f]]){const o=gl.createShader(t);gl.shaderSource(o,s);gl.compileShader(o);if(!gl.getShaderParameter(o,gl.COMPILE_STATUS)&&!gl.isContextLost())throw Error('cloth: '+gl.getShaderInfoLog(o));gl.attachShader(p,o)}['p','n','t','o'].forEach((a,n)=>gl.bindAttribLocation(p,n,a));gl.linkProgram(p);const u={p};for(const n of names)u[n]=gl.getUniformLocation(p,n);return u};
  let see,soft;try{see=program(SEE,PAINT,['view','away','layer','art','folds','kind','seen','lit','night','rough','deep','mid','high']);soft=program(FLAT,BLUR,['art','step_','part','ink'])}catch(e){console.warn(e.message);return null}
  const verts=gl.createBuffer(),quad=gl.createBuffer(),room=gl.createVertexArray(),plain=gl.createVertexArray(),pictures=new WeakMap,more=gl.getExtension('EXT_texture_filter_anisotropic');let data=new Float32Array(9000),wide=4,high=4;
  gl.bindVertexArray(plain);gl.bindBuffer(gl.ARRAY_BUFFER,quad);gl.bufferData(gl.ARRAY_BUFFER,new Float32Array([-1,-1,1,-1,-1,1,1,1]),gl.STATIC_DRAW);gl.enableVertexAttribArray(0);gl.vertexAttribPointer(0,2,gl.FLOAT,false,0,0);gl.bindVertexArray(room);for(let n=0;n<4;n++)gl.enableVertexAttribArray(n);
  const picture=c=>{let t=pictures.get(c);if(t)return t;t=gl.createTexture();gl.bindTexture(gl.TEXTURE_2D,t);gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL,!c.raw);gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA,gl.RGBA,gl.UNSIGNED_BYTE,c);gl.generateMipmap(gl.TEXTURE_2D);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MIN_FILTER,gl.LINEAR_MIPMAP_LINEAR);for(const k of [gl.TEXTURE_WRAP_S,gl.TEXTURE_WRAP_T])gl.texParameteri(gl.TEXTURE_2D,k,gl.CLAMP_TO_EDGE);if(more)gl.texParameterf(gl.TEXTURE_2D,more.TEXTURE_MAX_ANISOTROPY_EXT,4);pictures.set(c,t);return t};
  // Two small pictures for the shadow: the shapes, and the shapes made soft one way.
  const dim=[0,1].map(()=>({t:gl.createTexture(),f:gl.createFramebuffer()}));let sw=0,sh=0;
  const shade=(w,h)=>{if(w<=sw&&h<=sh)return;sw=Math.max(w,sw);sh=Math.max(h,sh);for(const d of dim){gl.bindTexture(gl.TEXTURE_2D,d.t);gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA8,sw,sh,0,gl.RGBA,gl.UNSIGNED_BYTE,null);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MIN_FILTER,gl.LINEAR);for(const k of [gl.TEXTURE_WRAP_S,gl.TEXTURE_WRAP_T])gl.texParameteri(gl.TEXTURE_2D,k,gl.CLAMP_TO_EDGE);gl.bindFramebuffer(gl.FRAMEBUFFER,d.f);gl.framebufferTexture2D(gl.FRAMEBUFFER,gl.COLOR_ATTACHMENT0,gl.TEXTURE_2D,d.t,0)}gl.bindFramebuffer(gl.FRAMEBUFFER,null)};
  const bands=new Map,ordered=n=>{let b=bands.get(n);if(!b){b=gl.createBuffer();const l=[];for(let j=0;j<n-1;j++)for(let i=0;i<2;i++){const a=j*3+i;l.push(a,a+1,a+3,a+1,a+4,a+3)}gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER,b);gl.bufferData(gl.ELEMENT_ARRAY_BUFFER,new Uint16Array(l),gl.STATIC_DRAW);bands.set(n,b)}return b};
  function fill(things){
    let at=0;const need=things.reduce((n,a)=>n+(a.s?a.s.net.N:a.points.length/SIZE),0)*SIZE;if(data.length<need)data=new Float32Array(need*1.5|0);
    for(const a of things){a.base=at*4;if(a.s){const {net:{N,uv},P,D,O}=a.s;for(let n=0,i=0;n<N;n++,i+=3,at+=SIZE){data[at]=P[i]+a.x;data[at+1]=P[i+1]+a.y;data[at+2]=P[i+2];data[at+3]=D[i];data[at+4]=D[i+1];data[at+5]=D[i+2];data[at+6]=uv[2*n];data[at+7]=uv[2*n+1];data[at+8]=O[n]}}else{data.set(a.points,at);at+=a.points.length}}
    gl.bindBuffer(gl.ARRAY_BUFFER,verts);gl.bufferData(gl.ARRAY_BUFFER,data.subarray(0,at),gl.STREAM_DRAW);
  }
  function each(things,flat){
    gl.uniform1i(see.art,0);gl.uniform1i(see.folds,1);things.forEach((a,n)=>{
      if(flat&&a.shade===false)return;const net=a.s?.net,kind=net?0:a.kind;gl.uniform1f(see.kind,flat?net?9:10:kind);gl.uniform1f(see.seen,a.seen??1);gl.uniform1f(see.lit,a.lit||0);gl.uniform1f(see.layer,.95-1.9*(n+1)/(things.length+2));
      gl.vertexAttribPointer(0,3,gl.FLOAT,false,SIZE*4,a.base);gl.vertexAttribPointer(1,3,gl.FLOAT,false,SIZE*4,a.base+12);gl.vertexAttribPointer(2,2,gl.FLOAT,false,SIZE*4,a.base+24);gl.vertexAttribPointer(3,1,gl.FLOAT,false,SIZE*4,a.base+32);
      if(net){gl.activeTexture(gl.TEXTURE0);gl.bindTexture(gl.TEXTURE_2D,picture(a.art.base));if(!flat){gl.uniform1f(see.rough,a.rough??.55);gl.activeTexture(gl.TEXTURE1);gl.bindTexture(gl.TEXTURE_2D,picture(a.art.folds))}if(!net.buffer||net.of!==gl){net.of=gl;net.buffer=gl.createBuffer();gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER,net.buffer);gl.bufferData(gl.ELEMENT_ARRAY_BUFFER,net.tris,gl.STATIC_DRAW)}else gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER,net.buffer);gl.drawElements(gl.TRIANGLES,net.count??net.tris.length,gl.UNSIGNED_SHORT,0)}
      else{if(!flat){gl.uniform3fv(see.deep,a.tint[0]);gl.uniform3fv(see.mid,a.tint[1]);gl.uniform3fv(see.high,a.tint[2])}if(a.rows){gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER,ordered(a.rows));gl.drawElements(gl.TRIANGLES,(a.rows-1)*12,gl.UNSIGNED_SHORT,0)}else gl.drawArrays(gl.TRIANGLES,0,a.points.length/SIZE)}});
  }
  return{get ok(){return ok&&!gl.isContextLost()},canvas,
    draw(g,things,w,h,z,{night=false,shadow=[9,15],dark=.2,blur=3}={}){
      if(!things.length)return;const W=Math.ceil(w*z),H=Math.ceil(h*z);if(W>wide||H>high){wide=Math.max(W,wide);high=Math.max(H,high);canvas.width=wide;canvas.height=high}
      gl.bindVertexArray(room);fill(things);gl.disable(gl.CULL_FACE);gl.enable(gl.BLEND);gl.blendFunc(gl.ONE,gl.ONE_MINUS_SRC_ALPHA);gl.useProgram(see.p);gl.uniform1f(see.night,+night);
      const a=Math.ceil(w/blur),b=Math.ceil(h/blur);if(shadow){shade(a,b);gl.disable(gl.DEPTH_TEST);gl.bindFramebuffer(gl.FRAMEBUFFER,dim[0].f);gl.viewport(0,0,a,b);gl.clearColor(0,0,0,0);gl.clear(gl.COLOR_BUFFER_BIT);gl.uniform4f(see.view,2/w,-2/h,-1,1);gl.uniform2f(see.away,...shadow);each(things,true);
        gl.disable(gl.BLEND);gl.bindVertexArray(plain);gl.useProgram(soft.p);gl.activeTexture(gl.TEXTURE0);gl.uniform1i(soft.art,0);gl.uniform2f(soft.part,a/sw,b/sh);gl.uniform4f(soft.ink,1,1,1,1);gl.bindFramebuffer(gl.FRAMEBUFFER,dim[1].f);gl.clear(gl.COLOR_BUFFER_BIT);gl.bindTexture(gl.TEXTURE_2D,dim[0].t);gl.uniform2f(soft.step_,1/sw,0);gl.drawArrays(gl.TRIANGLE_STRIP,0,4)}
      gl.bindFramebuffer(gl.FRAMEBUFFER,null);gl.viewport(0,high-H,W,H);gl.enable(gl.SCISSOR_TEST);gl.scissor(0,high-H,W,H);gl.clearColor(0,0,0,0);gl.clear(gl.COLOR_BUFFER_BIT|gl.DEPTH_BUFFER_BIT);gl.disable(gl.SCISSOR_TEST);
      if(shadow){const i=night?[.01,.02,.10]:[.10,.24,.38],o=night?.62:dark;gl.bindTexture(gl.TEXTURE_2D,dim[1].t);gl.uniform2f(soft.step_,0,1/sh);gl.uniform4f(soft.ink,i[0]*o,i[1]*o,i[2]*o,o);gl.drawArrays(gl.TRIANGLE_STRIP,0,4)}
      gl.enable(gl.BLEND);gl.enable(gl.DEPTH_TEST);gl.depthFunc(gl.LEQUAL);gl.bindVertexArray(room);gl.useProgram(see.p);gl.uniform4f(see.view,2/w,-2/h,-1,1);gl.uniform2f(see.away,0,0);each(things,false);
      g.drawImage(canvas,0,0,W,H,0,0,w,h);
    }};
}
// ---- ribbons and folded paper, corner by corner
/** A tail of satin along a chain of points: x(v) and y(v) of its middle, turn(v): how far it is turned, half(v): its width. out: the numbers of the last time, to be written again. */
export function band(x,y,turn,half,rows=14,out=new Float32Array(rows*3*SIZE)){for(let j=0,o=0;j<rows;j++){const v=j/(rows-1),X=x(v),Y=y(v),a=turn(v),c=Math.cos(a),s=Math.sin(a),r=half(v);for(let i=0;i<3;i++,o+=SIZE){const u=i/2,q=(u*2-1)*r;out[o]=X+q*c;out[o+1]=Y;out[o+2]=q*s;out[o+3]=-s+(u-.5)*.5*c;out[o+4]=-.12;out[o+5]=c+(u-.5)*.5*s;out[o+6]=u;out[o+7]=v}}return out}
/** A star of folded paper with this middle, turned on its thread. */
export function star(x,y,R,turn,lean){
  const out=[],c=Math.cos(turn),s=Math.sin(turn),C=Math.cos(lean),S=Math.sin(lean),at=(a,r,z)=>{const X=r*Math.cos(a),Y=r*Math.sin(a),x1=X*c+z*s,z1=z*c-X*s;return[x+x1*C-Y*S,y+x1*S+Y*C,z1]};
  for(const f of [1,-1])for(let j=0;j<10;j++){const a=-TAU/4+j*TAU/10,m=at(0,0,f*R*.30),p=at(a,j%2?R*.44:R,0),q=at(a+TAU/10,j%2?R:R*.44,0),u=p.map((v,n)=>v-m[n]),w=q.map((v,n)=>v-m[n]);let n=[u[1]*w[2]-u[2]*w[1],u[2]*w[0]-u[0]*w[2],u[0]*w[1]-u[1]*w[0]];const l=Math.hypot(...n)*f;n=n.map(v=>v/l);if(n[2]<0)continue;[m,p,q].forEach((e,k)=>out.push(...e,...n,k*.5,j*.1,0))}
  return Float32Array.from(out);
}
