// What stands printed in the open book: quiet sentences of our own, set in a real book face, line by line, both edges straight.
// They belong to no book. Every page begins at another place among them, so no two look alike.
import {PI,seeded} from './draw.js';
import {sheet,still} from './sill.js';
const PROSE=`The house was quiet when she came down, and the kettle was already warm. Nobody had wound the clock since Tuesday. Outside, the lane shone after the rain, and a boy went by with a ladder on his shoulder. “You are early,” said her grandmother, without looking up. She put the letter back where she had found it. There are evenings that seem to have been kept in a drawer, folded, for exactly this use. He counted the steps again and came to the same number. The boat had no name yet, only a colour. “Tell me about the hill,” she said, “and leave out nothing, not even the goats.” So he began with the goats. All along the shore the lamps were lit, one after the other, as if somebody walked there with a match. The bread was still too hot to cut. In those days the post came twice, and both times it was for the neighbours. They sat on the wall and ate the last of the plums. It is not far, he thought, if one does not hurry. The door had always stuck a little, and it stuck now. “Who taught you to whistle like that?” asked the man with the baskets. A moth had got into the lantern and drew large shadows on the ceiling. By noon the whole street smelled of oranges. She had forgotten the word, but she remembered the page it stood on. The river was low that year, and one could walk to the island with dry sleeves. Something moved behind the curtain, and it was only the wind, and then it was the cat. He wrote down the hour, the weather and the name of the ship. “Come in,” called a voice from the kitchen, “and mind the paint.” The mountains were blue in the morning and no colour at all by four. An old map hung over the stairs, and half of it was guesswork. They waited for the tea to grow cool and spoke about roofs. It had been a good summer for figs and a poor one for shoes. The train stood in the fields for an hour, and nobody complained. She opened the window, and the room filled with crickets. On the last page somebody had drawn a small fish. “It was never locked,” he said, and he sounded surprised himself. The garden went down in steps to the well, and the well went down much further. Before supper there was time for one more story, if it was a short one. The youngest of them had already fallen asleep with a spoon in his hand. Grey birds sat in a row on the wire like a line of music. He had brought two umbrellas and needed neither. At the corner she turned and waved, as she had promised. There was salt on the glass, and behind it the sea. “We could stay,” said the girl. Nobody answered, and that was the answer. The path was older than the village and knew it.`.split(/(?<=[.?!]”?) (?=[“A-Z])/),FACE='"Sitka Text",Georgia,serif',INK='44,34,30',RED='rgb(153,58,43)';
/** The size of the type and the width of a column, in widths of a page. */
const TYPE=.0372,WIDE=.765,FIRST=.104,STEP=.0338,LINES=25,EM=100*WIDE/TYPE,left=side=>side>0?.115:.12,PH=1.40;
const kept=new Map,ruler=()=>ruler.g??=sheet(4,4).getContext('2d');
/** Page n as it was set: {lines:[{y, words:[[from, wide, text]]}] in widths of the column, head: a chapter begins here}. */
function set(n,seed){
  const key=n+'|'+seed;let a=kept.get(key);if(a)return a;const r=seeded((n*7919+seed)|0),g=ruler(),head=n>0&&(n+seed%17)%19===0,lines=[];g.font=`400 100px ${FACE}`;const gap=g.measureText(' ').width,long=t=>g.measureText(t).width;
  let at=r()*PROSE.length|0,k=head?7:0,first=head;
  while(k<LINES){
    const words=[];for(let m=3+r()*5|0;m--;)words.push(...PROSE[at++%PROSE.length].split(' '));let line=[],w=0,x=first?0:EM*.045;const cap=first?words[0][0]==='“'?words[0].slice(0,2):words[0][0]:'';if(cap)words[0]=words[0].slice(cap.length);let drop=cap?2:0;const inset=cap?EM*.022+long(cap)*2.75:0;if(cap)lines.push({y:FIRST+(k+1)*STEP,words:[[0,0,cap]],cap:true});first=false;
    const close=end=>{if(!line.length||k>=LINES)return;const from=drop-->0?inset:x,free=EM-from-w-gap*(line.length-1),more=end||line.length<2?0:free/(line.length-1);let p=from;lines.push({y:FIRST+k*STEP,words:line.map(([t,b])=>{const q=[p/EM,b/EM,t];p+=b+gap+more;return q})});k++;x=0;line=[];w=0};
    for(const t of words){const b=long(t),from=drop>0?inset:x;if(line.length&&from+w+gap*.80*line.length+b>EM)close(false);line.push([t,b]);w+=b}close(true);
  }
  if(kept.size>120)kept.delete(kept.keys().next().value);kept.set(key,a={lines,head});return a;
}
/** What stands above a chapter: a small flower between two lines. */
const ornament=side=>{const c=left(side)+WIDE/2,y=.200;return[Array.from({length:49},(_,k)=>{const a=k/48*2*PI,e=.040*(1+.30*Math.cos(a*8));return[c+Math.cos(a)*e,y+Math.sin(a)*e/PH]}),...[-1,1].map(k=>[[c+k*.075,y],[c+k*.23,y]])]};
/** Lays page n flat: word(text, x, y, wide, large) for every word, line(points) for the ornament of a chapter, all in widths of a page. */
function each(n,seed,side,word,line){
  const p=set(n,seed),x0=left(side);for(const l of p.lines)for(const [x,w,t] of l.words)word(t,x0+x*WIDE,l.y,w*WIDE,l.cap?2.75:1);
  if(p.head)ornament(side).forEach(line);
  word(String(n),x0+WIDE/2,.955,0,1.12);
}
/** Prints page n where it lies. F(x, v) -> a point of the picture: x over the page from its left edge, v from its top, both 0..1. */
export function print(g,F,n,side,U,seed){
  if(n<1)return;g.save();const M=g.getTransform();g.textBaseline='alphabetic';g.lineCap='round';let face='';
  each(n,seed,side,(t,x,v,w,k)=>{const size=TYPE*k,e=w||.06,mid=!w&&k<2,a=F(x,v),b=F(x+e,v),c=F(x,v-size/PH);let q=(b[1]-a[1])/e/1000;const p=(b[0]-a[0])/e/1000;if(Math.abs(q)<Math.abs(p)*.004)q=p*.004;   // Type that lies quite level would be drawn bolder than the rest
    g.setTransform(M);g.transform(p,q,(a[0]-c[0])/size/1000,(a[1]-c[1])/size/1000,a[0],a[1]);if(face!==k+','+mid){face=k+','+mid;g.textAlign=mid?'center':'left';g.font=`400 ${size*1000}px ${FACE}`;g.fillStyle=k>2?RED:`rgba(${INK},.94)`}g.fillText(t,0,0)},
    l=>{g.setTransform(M);g.strokeStyle=RED;g.lineWidth=U*.0046;g.beginPath();l.forEach((q,j)=>{const p=F(q[0],q[1]);g[j?'lineTo':'moveTo'](p[0],p[1])});g.stroke()});
  g.restore();
}
/** The same page as a flat picture, for paper that moves: whole lines at once, which is quick. U: how many points of the screen a page is wide. */
export function flat(n,side,U,seed,number=true){
  const k=Math.round(U*1.35),c=sheet(k,k*PH),g=c.getContext('2d',{willReadFrequently:true});if(n<1)return still(c);const p=set(n,seed),x0=left(side)*k,size=TYPE*k,body=`400 ${size}px ${FACE}`;g.fillStyle=`rgba(${INK},.94)`;g.font=body;const gap=g.measureText(' ').width;
  for(const l of p.lines){if(l.cap){g.font=`400 ${size*2.75}px ${FACE}`;g.fillStyle=RED;g.fillText(l.words[0][2],x0,l.y*PH*k);g.font=body;g.fillStyle=`rgba(${INK},.94)`;continue}const w=l.words,m=w[1]?(w[1][0]-w[0][0]-w[0][1])*WIDE*k-gap:0;g.wordSpacing=m+'px';g.fillText(w.map(q=>q[2]).join(' '),x0+w[0][0]*WIDE*k,l.y*PH*k)}
  g.wordSpacing='0px';g.textAlign='center';if(number)g.fillText(n,x0+WIDE*k/2,.955*PH*k);if(p.head){g.strokeStyle=RED;g.lineWidth=k*.0046;g.beginPath();for(const l of ornament(side))l.forEach((q,j)=>g[j?'lineTo':'moveTo'](q[0]*k,q[1]*PH*k));g.stroke()}return still(c);
}
/** Lays a flat picture over a bent sheet, cell by cell. F as in print, cols: how often the sheet is divided, seen(k): is that part turned to us. */
export function wrap(g,art,F,cols,seen,rows=7){
  const M=g.getTransform(),W=art.width/cols,H=art.height/rows;g.imageSmoothingQuality='medium';
  for(let i=0;i<cols;i++){if(!seen(i))continue;let a=F(i/cols,0),b=F((i+1)/cols,0);for(let j=0;j<rows;j++){const c=F(i/cols,(j+1)/rows),d=F((i+1)/cols,(j+1)/rows),ux=(b[0]-a[0]+d[0]-c[0])/2,uy=(b[1]-a[1]+d[1]-c[1])/2,vx=(c[0]-a[0]+d[0]-b[0])/2,vy=(c[1]-a[1]+d[1]-b[1])/2,x=(a[0]+b[0]+c[0]+d[0])/4,y=(a[1]+b[1]+c[1]+d[1])/4;g.setTransform(M);g.transform(ux/W,uy/W,vx/H,vy/H,x,y);g.drawImage(art,i*W,j*H,W,H,-W/2,-H/2,W,H);a=c;b=d}}
  g.setTransform(M);
}
