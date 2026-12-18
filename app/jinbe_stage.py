"""Pose, motion and guest timing for the helmsman."""
from math import pi, sin
from PySide6.QtCore import QPointF, QRectF
from PySide6.QtGui import QPainter
from motion import clamp
from sprite_adventures import Adventure, arc, ramp
import jinbe_crossing
import jinbe_friends
import jinbe_crew
import jinbe_water
import jinbe_helm


FRIENDS=('bottomless','splitwave','steamkick','stormtide')
CREW=('watersling','bubbleride','readingpool','backfire','washaway')
HELM=('fullsail','tiller','lookout','lifeguard')


def position(stage,kind):
    if kind=='deepdive':
        return jinbe_crossing.position(stage)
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
            find('clip-seis','clip-demonio'),find('clip-superpose','clip-strongright'),
            find('clip-soulking','clip-ghostvisit'))


class JinbeScene(Adventure):
    def __init__(self,stage,clip):
        super().__init__(stage,clip)
        (self.luffy,self.usopp,self.zoro,self.sanji,self.nami,
         self.chopper,self.robin,self.franky,self.brook)=_crew(stage)
        self.original=(self.hero.face,self.hero.scale.v,self.hero.hidden)
        self.closed=self.remote=False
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


    def step(self):
        t=self.stage.clock-self.time
        b=self.hero
        b.face=self.side
        k=self.kind
        x=y=tilt=0.
        scale=1.
        if k=='deepdive':
            x,y,tilt,scale=jinbe_crossing.step(self,t)
        elif k in CREW+FRIENDS:
            tilt=-5*arc(t,2.03,2.95)
        elif k=='karate':
            x=12*ramp(t,-.16,.13)+15*ramp(t,.51,.86)+16*ramp(t,1.4,1.77)
            y=-17*arc(t,1.77,2.2)
            tilt=4*arc(t,1.45,1.86)
        elif k=='brickfist':
            x=23*ramp(t,-.21,.08)+15*ramp(t,1.25,1.5)
            y=-28*arc(t,1.49,2.1)
            tilt=6*arc(t,-.3,.11)-5*arc(t,1.48,1.96)
        elif k=='waterbullet':
            x=-4*sum(arc(t,a,a+.33) for a in (0,.99,1.93))
        elif k=='whirlthrow':
            x=23*ramp(t,.12,.65)
            tilt=-10*arc(t,-.75,.3)+7*arc(t,.3,1.)
        elif k=='waterguard':
            x=-5*sum(arc(t,a,a+.35) for a in (.71,1.42,2.19))
        elif k=='surfbreak':
            x=139*(ramp(t,-.4,1.36)-ramp(t,1.98,3.63))
            swim=(ramp(t,-.24,0)-ramp(t,1.06,1.38)+ramp(t,1.93,2.22)-ramp(t,3.33,3.62))
            y=19*swim-24*arc(t,-.53,-.12)-76*arc(t,1.22,2.18)-44*arc(t,3.48,3.97)
            if 1.57<=t<3.96:b.face=-self.side
        elif k=='stillwater':
            y=-(13+3*sin(t*3))*arc(t,-.37,3.24)
            tilt=5*arc(t,3.12,3.75)
        elif k=='splashdown':
            x=94*ramp(t,-.09,1.29)
            y=-min(104,self.roof)*arc(t,-.07,1.25)-8*arc(t,1.25,1.68)
            tilt=360*ramp(t,.15,1.2)
        elif k=='currentride':
            x=153*(ramp(t,-.29,1.6)-ramp(t,2.03,4.16))
            y=-(29+8*sin(t*5))*arc(t,-.86,4.08)-50*arc(t,1.37,2.16)
            tilt=14*sin(t*4)*arc(t,-.5,4.)
            if 1.75<=t<4.08:b.face=-self.side
        elif k in ('tiller','fullsail'):
            v=ramp(t,-2.36,-1.25)-ramp(t,3.99,4.85)
            tilt=(6*sin(3.15*t)+2.3*sin(5*t))*v
            x=(47+11*sin(t*2.25))*v
            y=-(41+6*sin(4*t)+12*arc(t,.35,1.6))*v
            if k=='fullsail':scale=1-.25*v
        elif k=='lookout':
            tilt=4*sin(3*t)*arc(t,-1.11,2.67)
        elif k=='lifeguard':
            x=32*ramp(t,-.64,.76)
            tilt=5*arc(t,.72,1.28)+4*arc(t,2.8,3.2)
        self.dx,self.dy=x,y
        b.scale.snap(scale)
        self.height=self.parts.box[b.clip_frame].height()*3.1*scale
        b.x=self.x+self.side*x*self.k
        b.y=self.y+y*self.k-b.foot*b.u*scale
        b.tilt.snap(tilt*self.side)

    def bounds(self):
        if self.kind=='deepdive':return jinbe_crossing.bounds(self)
        return QRectF(self.x-228*self.k,self.y-208*self.k,456*self.k,252*self.k)

    def draw(self,p,behind=False):
        t=self.stage.clock-self.time
        p.save()
        try:
            p.translate(self.x,self.y)
            p.scale(self.side*self.k,self.k)
            p.setRenderHints(QPainter.Antialiasing|QPainter.SmoothPixmapTransform)
            fx=(jinbe_friends if self.kind in FRIENDS else jinbe_crew if self.kind in CREW
                else jinbe_helm if self.kind in HELM else jinbe_crossing if self.kind=='deepdive'
                else jinbe_water)
            if self.kind in FRIENDS+CREW and not behind:
                jinbe_water.gather(p,self,t)
            fx.draw(p,self,t,behind)
        finally:
            p.restore()

