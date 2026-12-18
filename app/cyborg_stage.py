"""Franky's planted stances, launches and reactions to his visitors."""
from math import pi, sin

from PySide6.QtCore import QPointF, QRectF
from PySide6.QtGui import QPainter

import cyborg_fx
import cyborg_guests
import steel_bridge
import steel_guests
from motion import clamp, lerp
from sprite_adventures import Adventure, arc, ramp


WORKSHOP=('cannonwork','misbutton','roboeyes','shoulders','crossedwires')
SHIPMATES=('shipyard','stoneface','receipt','superchef','gps')


def position(stage,kind):
    if kind=='skybridge':
        return steel_bridge.position(stage)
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
        for guest in actors:
            clips=getattr(guest,'clips',{})
            if guest is not stage.c and getattr(guest,'parts',None) and a in clips and b in clips:
                return guest
    return (find('clip-pistol','clip-lunch'),find('clip-kabuto','clip-rubberlaunch'),
            find('clip-crosscut','clip-vortex'),find('clip-dinner','clip-ifrit'),
            find('clip-smitten','clip-thunder'),find('clip-monster','clip-guardpoint'),
            find('clip-seis','clip-demonio'))


class CyborgScene(Adventure):
    def __init__(self,stage,clip):
        super().__init__(stage,clip)
        (self.luffy,self.usopp,self.zoro,self.sanji,
         self.nami,self.chopper,self.robin)=_crew(stage)
        self.original=(self.hero.face,self.hero.scale.v,self.hero.hidden)
        self.closed=self.remote=False
        self.repair=(0.,0.)
        self.steps=[(0.,0.)]+[(20+21*i,-12-14*i) for i in range(6)]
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
        x=y=angle=0.
        scale=1.
        if k=='skybridge':
            x,y,angle,scale=steel_bridge.step(self,t)
        elif k=='cannonwork':
            kick=arc(t,.96,1.71)
            x,y,angle=-23*kick,-12*kick,-11*kick
        elif k=='misbutton':
            lift=arc(t,.43,2.52)
            y=-min(106,self.roof)*lift
            angle=-13*lift+3*sin(54*t)*arc(t,.02,.43)
        elif k in ('roboeyes','general'):
            grow=ramp(t,0,1.08)*(1-ramp(t,3.37,4.15))
            scale=1+(min((self.roof+65)/78,1.65 if k=='roboeyes' else 1.99)-1)*grow
            if k=='general':
                y=-min(self.roof*.27,34)*arc(t,2.36,3.04)
                x=26*ramp(t,2.36,3.04)
        elif k=='shoulders':
            angle=2.4*sin(t*5)*arc(t,.05,3.15)
        elif k=='crossedwires':
            x=51*(ramp(t,1.28,2.08)-ramp(t,2.36,3.25))
            y=-8*arc(t,.95,1.28)
            if 1.28<=t<2.23:b.face=-self.side
        elif k=='strongright':
            x=9*arc(t,-.25,.51)-5*arc(t,1.49,1.99)
            angle=6*arc(t,-.21,.49)-5*arc(t,1.36,1.9)
        elif k in ('weaponsleft','radical'):
            recoil=(sum(arc(t,a,a+.27) for a in (.12,.57,1.02))
                    if k=='weaponsleft' else arc(t,.38,1.83))
            x=-7*recoil
            angle=-5*recoil
        elif k=='coupvent':
            kick=arc(t,.41,1.48)
            x=-60*ramp(t,.41,1.48)
            y=-42*kick
            angle=-23*kick
        elif k=='skywalksteel':
            i=min(5,int(6*clamp(t/2.4)))
            a,c=self.steps[i],self.steps[i+1]
            u=clamp((t-i*.4)/.4)
            x=lerp(a[0],c[0],ramp(u,0,1))+28*ramp(t,2.98,3.91)
            y=lerp(a[1],c[1],ramp(u,0,.9))*(1-ramp(t,2.98,3.91))
            y-=5*arc(u,0,1)+23*arc(t,2.98,3.91)
        elif k=='jetpack':
            # Roll once in midair, rotating about the body rather than the feet.
            h=min(self.roof,104)
            x=155*ramp(t,-.43,1.92)*(1-ramp(t,2.29,4.02))
            y=-h*arc(t,-.43,4.02)-7*sin(6*t)*arc(t,.12,3.76)
            angle=360*ramp(t,.21,1.44)
            if 2.08<t<4.1:b.face=-self.side
        elif k=='notchweld':
            # The work light follows the actual island while it opens or moves.
            ax,ay=self.stage.anchor()
            hx=(ax-self.x)*self.side/self.k
            hy=(ay-self.y)/self.k
            self.repair=(hx+14*sin(t*3.8),hy+3)
            u=ramp(t,-1.72,-.13)*(1-ramp(t,2.89,4.08))
            x=(hx-31)*u
            y=min(0.,hy+85+3*sin(t*4))*u
        elif k=='speakers':
            beat=(t*2)%1
            y=-7*arc(beat,0,1)*arc(t,-.8,4.1)
            angle=6*sin(t*2*pi)*arc(t,-.8,4.1)
        elif k=='delivery':
            y=-8*arc(t,.65,1.16)
            angle=5*arc(t,.62,1.17)
        elif k=='hairdial':
            y=-5*sum(arc(t,a,a+.32) for a in (0.,.83,1.66,2.64))
        self.dx,self.dy=x,y
        b.scale.snap(scale)
        self.height=self.parts.box[b.clip_frame].height()*3.1*scale
        b.x=self.x+self.side*x*self.k
        b.y=self.y+y*self.k-b.foot*b.u*scale
        b.tilt.snap(angle*self.side)

    def bounds(self):
        if self.kind=='skybridge':return steel_bridge.bounds(self)
        r=QRectF(self.x-226*self.k,self.y-215*self.k,452*self.k,231*self.k)
        if self.kind in ('notchweld','delivery'):
            x,y=self.repair if self.kind=='notchweld' else self.hook
            r=r.united(QRectF(self.x+(self.side*x-112)*self.k,self.y+(y-34)*self.k,
                             224*self.k,175*self.k))
        return r

    def draw(self,p,behind=False):
        t=self.stage.clock-self.time
        p.save()
        try:
            p.translate(self.x,self.y)
            p.scale(self.side*self.k,self.k)
            p.setRenderHints(QPainter.Antialiasing|QPainter.SmoothPixmapTransform)
            fx=(cyborg_guests if self.kind in WORKSHOP else steel_guests if self.kind in SHIPMATES
                else steel_bridge if self.kind=='skybridge' else cyborg_fx)
            fx.draw(p,self,t,behind)
        finally:
            p.restore()

