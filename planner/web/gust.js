// The only wind in the planner. Grass, trees, mist, water and the sound of wind all ask here, with the same clock:
// seconds = performance.now()/1000. The answer is 0 (still) to 1 (the height of a strong gust).
// One gust, then quiet. It comes up in about two seconds and takes three times as long to leave.
export const GUST_CALM=.12;
const SLOT=25,dice=(n,k)=>{let t=Math.imul(n*2+k*7919+1,0x6D2B79F5);t=Math.imul(t^t>>>15,t|1);t^=t+Math.imul(t^t>>>7,t|61);return((t^t>>>14)>>>0)/4294967296;};
const ease=u=>u<=0?0:u>=1?1:u*u*(3-2*u);
function one(n,t){                                                    // the gust that belongs to slot n, if there is one
  if(dice(n,0)<.14)return 0;
  const start=n*SLOT+dice(n,1)*9,x=t-start;if(x<=0)return 0;
  const up=1.9+dice(n,2)*1.1,down=5.5+dice(n,3)*3.5,force=.5+.38*dice(n,4);if(x>=up+down)return 0;
  const body=x<up?ease(x/up):1-ease((x-up)/down);return force*body*(1+.09*Math.sin(x*2.3+n)*body);
}
export function gust(seconds){
  const n=Math.floor(seconds/SLOT),rest=GUST_CALM*(1+.3*Math.sin(seconds*.21)+.2*Math.sin(seconds*.53+1));
  return Math.min(1,Math.max(0,rest+one(n-1,seconds)+one(n,seconds)));
}
