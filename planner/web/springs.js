// Springs, solved exactly, so they move the same at 30 and at 144 pictures a second and no pause can blow them up.
/** createSpring({k, c, v}) -> to and v and vel can be read and set at any moment; step(seconds) gives the new v. */
export function createSpring({k=180,c=22,v=0,eps=.01}={}){
  const w=Math.sqrt(k),z=c/(2*w);
  return{to:v,v,vel:0,eps,
    step(s){
      if(!(s>0))return this.v;const x=this.v-this.to,u=this.vel,a=z*w,e=Math.exp(-a*s);let X,U;
      if(Math.abs(z-1)<1e-4){const b=u+w*x;X=(x+b*s)*e;U=(b-w*(x+b*s))*e}
      else if(z<1){const d=w*Math.sqrt(1-z*z),b=(u+a*x)/d,C=Math.cos(d*s),S=Math.sin(d*s);X=e*(x*C+b*S);U=e*((b*d-a*x)*C-(x*d+a*b)*S)}
      else{const d=w*Math.sqrt(z*z-1),p=-a+d,q=-a-d,A=(u-q*x)/(p-q),B=x-A;X=A*Math.exp(p*s)+B*Math.exp(q*s);U=A*p*Math.exp(p*s)+B*q*Math.exp(q*s)}
      this.v=this.to+X;this.vel=U;if(this.still()){this.v=this.to;this.vel=0}return this.v;
    },
    set(v){this.v=this.to=v;this.vel=0;return v},
    still(){return Math.abs(this.v-this.to)<=this.eps&&Math.abs(this.vel)<=this.eps*12},
  };
}
/** Calls step(seconds) once a picture until it answers false. No timer is left behind while nothing moves. */
export function moving(step){
  let id=0,last=0,on=false;const beat=t=>{const s=Math.min(.05,last?(t-last)/1000:1/60);last=t;if(step(s)===false){on=false;last=0}else id=requestAnimationFrame(beat)};
  return{start(){if(!on){on=true;last=0;id=requestAnimationFrame(beat)}},stop(){on=false;last=0;cancelAnimationFrame(id)},on:()=>on};
}
export const clamp=(x,a=0,b=1)=>Math.min(b,Math.max(a,x));
export const mix=(a,b,t)=>a+(b-a)*t;
/** Slow start, slow end. */
export const ease=t=>{t=clamp(t);return t*t*(3-2*t)};
