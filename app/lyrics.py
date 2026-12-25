"""The words of a song: reading them, finding the line being sung, and drawing it as it is sung."""
import re,math,time
from bisect import bisect_right
from functools import lru_cache
from art import *
from motion import *
from PySide6.QtCore import QRectF,QPointF,Qt
from PySide6.QtGui import QFontMetricsF,QLinearGradient,QPen,QBrush
STAMP=r'\[(\d+):(\d+(?:[.:]\d+)?)\]'
PAUSE=3   # Seconds without words that are worth showing.
def parse(text):
    """Timed lines as (seconds, words). A long pause stays in as a line without words."""
    rows=[]
    for line in (text or '').splitlines():
        m=re.match(rf'\s*((?:{STAMP}\s*)+)(.*)',line)
        if not m:continue
        words=' '.join(re.sub(r'<\d+:[\d.]+>','',m[m.lastindex]).split())
        rows+=[(60*int(a)+float(b.replace(':','.')),words) for a,b in re.findall(STAMP,m[1])]
    rows.sort(key=lambda r:r[0]);out=[]
    if rows and rows[0][1] and rows[0][0]>PAUSE:out.append((0.,''))
    for j,(at,words) in enumerate(rows):
        if words:out.append((at,words))
        elif j+1<len(rows) and rows[j+1][0]-at>=PAUSE and not (out and not out[-1][1]):out.append((at,''))
    return out if any(r[1] for r in out) else []
def spot(lines,pos):return max(0,bisect_right([r[0] for r in lines],pos)-1)
def sung(lines,n,pos,length=0):
    """How much of a line has been sung, 0 to 1. Short lines are over well before the next one starts."""
    at,words=lines[n];until=lines[n+1][0] if n+1<len(lines) else max(at+6,length or 0)
    room=max(.3,until-at)
    if words:room=min(room*.94,1.4+.11*len(words))
    return clamp((pos-at)/room)
@lru_cache(400)
def wrap(words,size,width):
    """Lines that fit, with their widths."""
    m=QFontMetricsF(font(size,True));out=[];row=''
    for w in words.split(' '):
        more=(row+' '+w).strip()
        if row and m.horizontalAdvance(more)>width:out.append(row);row=w
        else:row=more
    out.append(row);return tuple((r,m.horizontalAdvance(r)) for r in out)
def fill(p,x,y,h,row,size,width,k,color,rest=.4,alpha=1.):
    """One line of words, bright up to where the singer is, with a soft edge."""
    p.setFont(font(size,True))
    if k<=0 or k>=1:pen=QPen(col(color,alpha*(rest if k<=0 else 1)))
    else:
        g=QLinearGradient(x,0,x+max(1,width),0);edge=min(.12,16/max(1,width))
        k=k*(1+2*edge)-edge
        for at,a in ((0,1),(clamp(k-edge),1),(clamp(k+edge),rest),(1,rest)):g.setColorAt(at,col(color,alpha*a))
        if k-edge<=0:g.setColorAt(0,col(color,alpha*lerp(rest,1,clamp((k+edge)/(2*edge)))))
        pen=QPen(QBrush(g),1)
    p.setPen(pen);p.drawText(QRectF(x,y,width+8,h),Qt.AlignVCenter|Qt.AlignLeft|Qt.TextDontClip,row)
def dots(p,x,y,k,color,t,alpha=1.,r=3.4):
    """Three dots that fill up during a part without words."""
    for j in range(3):
        on=clamp(k*3-j);a=r*(1+.16*math.sin(t*3.2-j*.7)*on)
        rect(p,x+j*r*3.6+r-a,y-a,a*2,a*2,a,col(color,alpha*lerp(.28,1,on)))
class Flow:
    """The lines moving up, one step for every line that is sung."""
    SIZE,BIG=15,1.36
    def __init__(self):self.at=Spring(0,.002);self.song=None;self.last=0.
    def draw(self,p,box,lines,pos,length,fg,motion=True,hit=None):
        now=time.perf_counter();dt=clamp(now-self.last,0,.05);self.last=now
        n=spot(lines,pos);self.at.to=float(n)
        if self.song is not lines or abs(self.at.to-self.at.v)>3 or not motion:self.song=lines;self.at.snap()
        else:self.at.step(dt,'soft',.62)
        v=self.at.v;width=(box.width()-44)/self.BIG;x=box.x()+22
        rows=lambda j:wrap(lines[j][1],self.SIZE,width) if lines[j][1] else (('',0),)
        near=lambda j:smooth(1-abs(j-v))
        tall=lambda j:(len(rows(j))*20)*lerp(1,self.BIG,near(j))+11
        base=min(len(lines)-1,max(0,math.floor(v)));mid=box.y()+box.height()*.43
        step=(tall(base)+tall(min(len(lines)-1,base+1)))/2*(v-base)
        spots={base:mid-step};y=spots[base]
        for j in range(base+1,len(lines)):
            y+=(tall(j-1)+tall(j))/2
            if y-tall(j)/2>box.bottom():break
            spots[j]=y
        y=spots[base]
        for j in range(base-1,-1,-1):
            y-=(tall(j+1)+tall(j))/2
            if y+tall(j)/2<box.y():break
            spots[j]=y
        p.save();p.setClipRect(box,Qt.IntersectClip)
        for j,y in spots.items():
            f=near(j);h=tall(j);edge=clamp(min(y-box.y(),box.bottom()-y)/34);far=abs(j-v)
            a=edge*lerp(lerp(.5,.2,clamp((far-1)/2.5)),1,f)
            if a<=.01:continue
            if hit:hit(f'Line:{j}',box.x()+8,max(box.y(),y-h/2),box.width()-16,min(box.bottom(),y+h/2)-max(box.y(),y-h/2))
            k=sung(lines,j,pos,length) if j==n else 1. if j<n else 0.
            if not lines[j][1]:dots(p,x,y,k,fg,now if motion else 0.,edge*lerp(.45,1,f));continue
            z=lerp(1,self.BIG,f);p.save();p.translate(x,y);p.scale(z,z);parts=rows(j);total=sum(w for _,w in parts) or 1;gone=k*total
            for r,(row,w) in enumerate(parts):
                q=clamp(gone/max(1,w));gone-=w
                # Away from the middle every line has one even tone.
                fill(p,0,(r-len(parts)/2)*20,20,row,self.SIZE,w,q if f>.02 else 1.,fg,lerp(1,.42,f),a)
            p.restore()
        p.restore()
