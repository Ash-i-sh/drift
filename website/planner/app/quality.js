// How much of the lake this computer can draw. A guess from the name of the graphics chip, then the truth from the clock.
export const LEVELS=['high','mid','low','still'];
const lower=l=>LEVELS[Math.min(2,LEVELS.indexOf(l)+1)];
function strength(r){                                                 // 3 strong, 2 good, 1 fair, 0 weak
  if(/nvidia|geforce|quadro/i.test(r)){if(/rtx|titan|gtx\s*(1070|1080|16[67]0|980)/i.test(r))return 3;if(/gtx/i.test(r))return/gtx\s*(9[0-5]0|[4-8]\d0)\b/i.test(r)?1:2;return/quadro/i.test(r)?2:1;}
  if(/apple/i.test(r))return/m\d+ (pro|max|ultra)/i.test(r)?3:2;
  if(/radeon|amd/i.test(r)){if(/rx\s*(5[67]00|[679]\d{3})/i.test(r))return 3;if(/rx\s*\d|radeon pro|vega (56|64)/i.test(r))return 2;return 1;}
  if(/arc/i.test(r)&&/intel/i.test(r))return 2;
  if(/iris/i.test(r))return 1;
  return 0;
}
export function pick({renderer='',battery=false,saved='auto',width=1920,height=1080}={}){
  if(/swiftshader|basic render|llvmpipe|software/i.test(renderer))return'still';
  if(LEVELS.includes(saved))return saved;
  const s=strength(renderer),dots=width*height;let l=s>=2?'high':s===1?'mid':'low';
  if(s<3&&dots>5e6)l=lower(l);
  return battery?lower(l):l;
}
// Tell it how long the work for each frame took. It answers 'down' once one frame in ten was over the limit for three seconds.
export function createWatch({limit=14,frames=180,share=.1}={}){
  let ring=new Uint8Array(frames),at=0,n=0,slow=0;const reset=()=>{ring.fill(0);at=n=slow=0;};
  return{reset,frame(ms){if(!(ms>=0)||ms>400)return null;const s=ms>limit?1:0;slow+=s-ring[at];ring[at]=s;at=(at+1)%frames;if(n<frames)n++;if(n===frames&&slow>=frames*share){reset();return'down';}return null;}};
}
