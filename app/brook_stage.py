"""Soul King choreography. The body, loose pieces and visitors share the stage clock."""
from math import pi, sin

from PySide6.QtCore import QPointF, QRectF
from PySide6.QtGui import QColor, QCursor, QPainter

import brook_crossing
import brook_fx
import brook_haunts
import brook_music
import brook_visits
from motion import clamp
from sprite_adventures import Adventure, arc, ramp
from suit_fx import flare
from suit_views import disk


VISITS=('wigtheft','skulltest','ampoverload','milkservice')
HAUNTS=('iceduel','ghoststorm','ghostreader','campfire')
MUSIC=('soulking','midnightshow','crewjam','serenade','spotlight')


def position(stage,kind):
    if kind=='ghostvisit':
        return brook_crossing.position(stage)
    b=stage.hero
    k=b.u/3.1
    room=stage.right-b.x
    side=1 if room>=216*k or room>=b.x-stage.left else -1
    left=stage.left+k*(118 if side>0 else 216)
    right=stage.right-k*(216 if side>0 else 118)
    return side,clamp(b.x,left,right) if left<=right else (left+right)/2


def _crew(stage):
    actors=getattr(stage.c,'guest_actors',()) or getattr(getattr(stage.h,'packs',None),'cast',{}).values()
    def find(a,b):
        for visitor in actors:
            clips=getattr(visitor,'clips',{})
            if visitor is not stage.c and getattr(visitor,'parts',None) and a in clips and b in clips:
                return visitor
    return (find('clip-pistol','clip-lunch'),find('clip-kabuto','clip-rubberlaunch'),
            find('clip-crosscut','clip-vortex'),find('clip-dinner','clip-ifrit'),
            find('clip-smitten','clip-thunder'),find('clip-monster','clip-guardpoint'),
            find('clip-seis','clip-demonio'),find('clip-superpose','clip-strongright'))


class BrookScene(Adventure):
    def __init__(self,stage,clip):
        super().__init__(stage,clip)
        (self.luffy,self.usopp,self.zoro,self.sanji,self.nami,
         self.chopper,self.robin,self.franky)=_crew(stage)
        self.original=(self.hero.face,self.hero.scale.v,self.hero.hidden)
        self.closed=self.remote=False
        self.cursor=(68.,-83.)
        self.target=self.hook
        self.height=75.

    def reset(self):
        if self.closed:return
        self.closed=True
        b=self.hero
        b.face,scale,b.hidden=self.original
        b.scale.snap(scale)
        super().reset()

    def point(self,name='carry'):
        tip=self.hero.art_point(name)
        if tip:
            pos=self.hero.picture_transform().map(QPointF(*tip))
            return ((pos.x()-self.x)*self.side/self.k,(pos.y()-self.y)/self.k)

    def piece(self,p,pose,x,y,length,angle=0,face=1,*,width=False,pivot=None):
        """Place a separate sprite using an optional authored contact, in stage units."""
        key=f'frame-{pose:02d}'
        if length<=.02 or not self.parts.can(key):return
        box=self.parts.box[key]
        centre=(self.parts.point(key,pivot) if pivot else None) or (box.center().x(),box.center().y())
        k=length/max(.01,box.width() if width else box.height())
        p.save()
        p.translate(x,y)
        p.rotate(angle)
        p.scale(k*face,k)
        p.translate(-centre[0],-centre[1])
        self.parts.draw(p,key)
        p.restore()

    def wig(self,p,x,y,size=1,angle=0):
        self.piece(p,76,x,y,43*size,angle,width=True,pivot='carry')

    def ghost(self,p,x,y,t,size=1,face=1,angle=0,pose=None):
        if size<.01:return
        if pose is None:pose=67 if (t*2)%1<.5 else 68
        flare(p,x,y,43*size,'#18ffb7',.44)
        if self.parts.can(f'frame-{pose:02d}'):
            self.piece(p,pose,x,y,65*size,angle,face,width=pose in (69,70))
        else:
            disk(p,(x,y),10*size,13*size,QColor('#aa95ffe3'))
        for i in range(5):
            a=(t*1.2+i*.2)%1
            r=1.7*(1-a)*size
            disk(p,(x+size*(24*sin(13*i+t)),y+size*(15-51*a)),r,r,QColor('#d5ffe2'))

    def step(self):
        t=self.stage.clock-self.time
        b=self.hero
        b.face=self.side
        k=self.kind
        x=y=angle=0.
        scale=1.
        if k=='ghostvisit':
            x,y,angle,scale=brook_crossing.step(self,t)
        elif k=='wigtheft':
            chase=arc(t,.97,2.55)
            x=47*chase
            y=-5*sin(t*15)**2*chase
            angle=3*sin(15*t)*chase
        elif k=='ampoverload':
            a=arc(t,1.05,2.21)
            x=-75*ramp(t,1.05,2.21)
            y=-min(84,self.roof)*a
            angle=-32*a
        elif k=='ghoststorm':
            a=arc(t,2.56,3.45)
            y=-11*a
            angle=6*sin(45*t)*a
        elif k=='iceduel':
            x=28*arc(t,-.27,.68)+28*arc(t,.91,1.89)+60*ramp(t,1.96,2.42)-31*ramp(t,2.61,3.25)
            y=-20*arc(t,1.96,2.52)
        elif k=='soulsolid':
            x=29*ramp(t,-.15,.36)-13*ramp(t,1.69,2.4)
            angle=3*arc(t,.23,.87)
        elif k=='humming':
            x=-11*arc(t,-.89,.04)+155*ramp(t,0,.48)
            y=-4*arc(t,0,.48)
            if t>.8:b.face=-self.side
        elif k=='iceglide':
            x=150*ramp(t,-.53,1.54)*(1-ramp(t,2.41,4.28))
            y=-53*arc(t,1.44,2.53)
            angle=-360*ramp(t,1.48,2.48)
            if 2.04<t<4.29:b.face=-self.side
        elif k=='hookedcane':
            ax,ay=self.stage.anchor()
            hx=(ax-self.x)*self.side/self.k
            hy=(ay-self.y)/self.k
            pull=23*ramp(t,.35,1.14)*(1-ramp(t,1.75,2.26))
            self.target=(hx,hy+5+pull)
            u=ramp(t,-1.35,.05)*(1-ramp(t,2.37,3.66))
            # Match the hook to the moving underside of the island.
            tx,ty=self.contact('frame-93') if self.parts.can('frame-93') else (21.,-73.)
            if b.clip_frame=='frame-94':
                tx,ty=self.contact(b.clip_frame)
            x=(hx-tx)*u
            y=min(0.,hy+5+pull-ty)*u
        elif k in MUSIC:
            if k=='spotlight':
                q=self.stage.mapFromGlobal(QCursor.pos())
                target=(clamp((q.x()-self.x)*self.side/self.k,-60,151),
                        clamp((q.y()-self.y)/self.k,-135,-52))
                blend=1-.84**(60*getattr(self.stage,'dt',1/60))
                self.cursor=tuple(v+(w-v)*blend for v,w in zip(self.cursor,target))
                x=self.cursor[0]*.62*arc(t,-1.7,4.56)
                b.face=self.side*(-1 if self.cursor[0]<0 else 1)
            if k=='soulking':
                y=-43*arc(t,1.60,2.36)
                x=47*ramp(t,1.61,2.72)
            if k=='crewjam':
                y=-5*arc((t*2)%1,0,1)*arc(t,-.52,4.09)
            if k=='serenade':
                angle=3*sin(3.3*t)*arc(t,-1.43,4.44)
            else:
                angle=4*sin(t*2*pi)*arc(t,-1.4,4.3)
        elif k=='afropanic':
            y=-7*sum(arc(t,a,a+.32) for a in (0,.81,1.67,2.58))
        elif k=='yohoho':
            angle=6*sin(13*t)*arc(t,-1.5,0)
        self.dx,self.dy=x,y
        b.scale.snap(scale)
        self.height=self.parts.box[b.clip_frame].height()*3.1*scale
        b.x=self.x+self.side*x*self.k
        b.y=self.y+y*self.k-b.foot*b.u*scale
        b.tilt.snap(angle*self.side)

    def bounds(self):
        if self.kind=='ghostvisit':return brook_crossing.bounds(self)
        area=QRectF(self.x-231*self.k,self.y-222*self.k,462*self.k,234*self.k)
        if self.kind=='hookedcane':
            hx,hy=self.target
            area=area.united(QRectF(self.x+(self.side*hx-96)*self.k,self.y+(hy-56)*self.k,
                                    192*self.k,164*self.k))
        return area

    def draw(self,p,behind=False):
        t=self.stage.clock-self.time
        p.save()
        try:
            p.translate(self.x,self.y)
            p.scale(self.side*self.k,self.k)
            p.setRenderHints(QPainter.Antialiasing|QPainter.SmoothPixmapTransform)
            fx=(brook_visits if self.kind in VISITS else brook_haunts if self.kind in HAUNTS
                else brook_music if self.kind in MUSIC else brook_crossing if self.kind=='ghostvisit'
                else brook_fx)
            fx.draw(p,self,t,behind)
        finally:
            p.restore()

