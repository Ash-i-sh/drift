"""Robin's flower choreography, foreground and background passes share one simulation."""
from math import pi, sin
from PySide6.QtCore import QPointF, QRectF
from PySide6.QtGui import QCursor, QPainter
from motion import clamp, lerp
from sprite_adventures import Adventure, arc, ramp
from petal_fx import Bloom
import fleur_fx
import fleur_guests
import puppet_fx


THEATRE=('headpats','cradle','puppets','tickles')
CREW=('lunchtrap','wrongturn','heartcatch','chartroom')


def position(stage,kind):
    b=stage.hero
    k=b.u/3.1
    side=1 if stage.right-b.x>=216*k or stage.right-b.x>=b.x-stage.left else -1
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
            find('clip-smitten','clip-thunder'),find('clip-monster','clip-guardpoint'))


def stair(n):
    return 21+23*n, -13-14*n


class FleurScene(Adventure):
    def __init__(self,stage,clip):
        super().__init__(stage,clip)
        self.luffy,self.usopp,self.zoro,self.sanji,self.nami,self.chopper=_crew(stage)
        self.arm=Bloom(self.parts)
        self.original=(self.hero.face,self.hero.scale.v,self.hero.hidden)
        self.remote=self.closed=False
        self.cursor=(93.,-64.)
        self.room=min(182.,self.roof+64.)
        self.stairs=[(0.,0.)]+[stair(i) for i in range(6)]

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
        k=self.kind
        x=y=angle=0.
        scale=1.
        b.face=self.side
        if k=='demonio':
            # Keep the wing tips clear of the notch on short displays.
            grow=ramp(t,-.05,.73)*(1-ramp(t,2.96,3.65))
            scale=1+(min(2.17,self.room/79)-1)*grow
            x=34*ramp(t,.74,2.09)
            y=-min(27,self.roof*.46)*arc(t,.31,2.09)
            angle=-4*arc(t,.47,1.16)+4*arc(t,1.43,2.08)
        elif k=='wings':
            flight=clamp(t/3.62)
            x=144*ramp(t,0,3.62)
            lift=arc(flight,0,1)
            y=-min(95,self.roof)*lift+6*sin(10*pi*flight)*lift
            angle=6*sin(pi*flight)-9*arc(t,2.78,3.62)
            scale=1+.29*ramp(t,-.08,.21)*(1-ramp(t,3.35,3.7))
        elif k=='stairs':
            i=min(5,int(6*clamp(t/2.4)))
            u=clamp((t-i*.4)/.4)
            a,c=self.stairs[i],self.stairs[i+1]
            x=lerp(a[0],c[0],ramp(u,0,1))
            y=lerp(a[1],c[1],ramp(u,0,.86))-2.4*arc(u,0,1)
            y*=1-ramp(t,2.94,3.76)
            x+=32*ramp(t,2.94,3.76)
            y-=17*arc(t,2.94,3.76)+4*arc(t,3.76,4.01)
        elif k=='petaljump':
            away=.40<=t<2.85
            b.hidden=self.original[2] or (away and self.remote)
            x=126. if away and not self.remote else 0.
            # Preserve the actor for picking and cancellation in the home window.
            scale=1-.94*max(arc(t,-.03,.83),arc(t,2.46,3.24))
            y=-12*(1-scale)
            if x:b.face=-self.side
        elif k=='cuerpo':
            # Bring both palms into contact at the peak of the jump.
            reach=self.contact('frame-26')[0] if self.parts.can('frame-26') else 23
            x=-9*arc(t,.29,1.33)+clamp(77-2*reach,16,42)*ramp(t,1.79,2.12)
            y=-7*arc(t,1.80,2.39)
        elif k=='cursorbloom':
            q=self.stage.mapFromGlobal(QCursor.pos())
            target=(clamp((q.x()-self.x)*self.side/self.k,53,164),
                    clamp((q.y()-self.y)/self.k,-129,-38))
            # Exponential smoothing tracks the pointer consistently at 30–120 Hz.
            blend=1-.82**(60*getattr(self.stage,'dt',1/60))
            self.cursor=tuple(lerp(v,w,blend) for v,w in zip(self.cursor,target))
            angle=clamp((self.cursor[1]+63)*.095,-6,4)*arc(t,-.82,3.25)
        elif k=='milfleur':
            y=-35*ramp(t,.28,1.46)*(1-ramp(t,2.66,3.73))
            x=28*ramp(t,.4,1.83)
        elif k=='gigantesco':
            angle=-5*arc(t,.82,1.2)
        elif k=='poneglyph':
            x=11*ramp(t,-1.8,-.74)
            angle=3*arc(t,.06,.72)
        elif k=='booknap':
            angle=2*arc(t,.16,2.57)
        self.dx,self.dy=x,y
        b.scale.snap(scale)
        b.x=self.x+self.side*x*self.k
        b.y=self.y+y*self.k-b.foot*b.u*scale
        b.tilt.snap(angle*self.side)

    def bounds(self):
        return QRectF(self.x-226*self.k,self.y-212*self.k,452*self.k,226*self.k)

    def draw(self,p,behind=False):
        t=self.stage.clock-self.time
        k=self.kind
        p.save()
        try:
            p.translate(self.x,self.y)
            p.scale(self.side*self.k,self.k)
            p.setRenderHints(QPainter.Antialiasing|QPainter.SmoothPixmapTransform)
            if k in THEATRE:
                puppet_fx.draw(p,k,t,behind,self.arm,self.chopper,self.luffy,self.usopp)
            elif k in CREW:
                fleur_guests.draw(p,k,t,behind,self.arm,self.luffy,self.zoro,self.sanji,self.nami)
            else:
                fleur_fx.draw(p,self,t,behind)
        finally:
            p.restore()

