"""Timed sword, training and crew routines for the sprite player."""
from math import cos, pi, sin
from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QPainter, QPainterPath, QPen
from motion import clamp
from sprite_adventures import Adventure, arc, ramp
from suit_fx import burst, flare, line, ring
from suit_views import disk
import blade_fx
import crew_fx


def position(stage, kind):
    b=stage.hero
    k=b.u/3.1
    left,right=stage.left,stage.right
    # Preserve the side of the scar and earrings where the natural facing fits.
    back,front={
        'weights':(64,64), 'toast':(60,74), 'polish':(64,78), 'vortex':(107,110),
        'lost':(114,183), 'asura':(92,191), 'drawcut':(80,198), 'crosscut':(72,205)
    }.get(kind,(70,212))
    side=1 if right-b.x>=k*front or right-b.x>=b.x-left else -1
    a=left+k*(back if side>0 else front)
    z=right-k*(front if side>0 else back)
    return side,clamp(b.x,a,z) if z>=a else (a+z)/2


def _guest(stage):
    visitor=getattr(stage.c,'guest_actor',None)
    if visitor and visitor.parts:return visitor
    # Imports may be installed independently. Never resolve paths from action data.
    collection=getattr(stage.h.packs,'cast',{})
    for c in collection.values():
        if c is not stage.c and getattr(c,'parts',None) and {'clip-pistol','clip-lunch'}<=getattr(c,'clips',{}).keys():
            return c


def _glint(p,x,y,t,life=.37,colour='#fef1b4'):
    if not 0<t<life:return
    r=sin(pi*t/life)**.5
    p.save()
    p.translate(x,y)
    flare(p,0,0,15*r,colour,.8)
    p.rotate(140*t)
    for _ in range(2):
        line(p,-6*r,0,6*r,0,colour,1.3*r)
        p.rotate(90)
    p.restore()


def _portal(p,x,amount,t,front=False):
    if amount<.015:return
    p.save()
    p.translate(x,-39)
    p.scale(amount,amount)
    if not front:
        flare(p,0,0,55,'#25efb6',.59)
        disk(p,(0,0),18,42,QColor('#eb082b32'))
    p.scale(.43,1.)
    ring(p,0,0,42,'#33e4bf',2.7,90,180 if front else -180)
    ring(p,0,0,41,'#ddfff7',1.05,90,180 if front else -180)
    for i in range(11):
        a=i*2*pi/11+t*3.6
        if front==(cos(a)>0):continue
        disk(p,(46*cos(a),45*sin(a)),2.3,1.1,QColor('#ffda76'))
    p.restore()


class SwordScene(Adventure):
    def __init__(self,stage,clip):
        super().__init__(stage,clip)
        self.guest=_guest(stage) if self.kind in ('practice','nap','relay','lost') else None
        self.remote=False
        self.original_hidden=self.hero.hidden
        self.first_facing=self.hero.face
        self.done=False

    def reset(self):
        if self.done:return
        self.done=True
        self.hero.hidden=self.original_hidden
        self.hero.face=self.first_facing
        super().reset()

    def step(self):
        t=self.stage.clock-self.time
        b=self.hero
        x=y=angle=0.
        k=self.kind
        if k=='crosscut':
            x=117*ramp(t,-.205,.164)
            y=-6*arc(t,-.195,.185)
        elif k=='drawcut':
            x=120*ramp(t,-.145,.128)
            y=-3*arc(t,-.151,.145)
        elif k=='vortex':
            y=-38*arc(t,-.18,1.43)-3.5*arc(t,1.43,1.58)
            x=8*sin(11*t)*arc(t,-.43,1.47)
        elif k=='inferno':
            x=26*ramp(t,-.247,0)
            y=-6*arc(t,-.27,.07)
        elif k=='asura':
            x=87*ramp(t,-.18,.16)
            y=-8*arc(t,-.17,.21)
        elif k=='practice':
            x=9*(arc(t,-1.84,-1.47)+arc(t,-.21,.21)+arc(t,.51,.94))
            x-=8*arc(t,1.32,1.96)
        elif k=='nap':
            angle=3.5*sin(4*t) if -1.7<t<0 or 1.82<t<2.54 else 0
            x=-7*arc(t,0,.55)
            y=-17*arc(t,0,.34)
        elif k=='relay':
            x=6*ramp(t,-.22,.01)-6*ramp(t,.3,.64)
        elif k=='weights':
            angle=1.6*sin(43*t) if -.59<t<-.16 or .88<t<1.56 else 0
            y=-1.8*arc(t,-.42,-.16)
        elif k=='polish':
            angle=1.4*sin(6*t)
        elif k=='toast':
            angle=-5*arc(t,0,.58)-6*arc(t,1.18,1.61)
        elif k=='lost':
            x=59*clamp((t+.7)/.7)
            b.hidden=self.original_hidden or (self.remote and 0<=t<2.6)
            if 0<=t<2.6:
                x=101+48*ramp(t,.32,.91)-48*ramp(t,1.86,2.51)
                b.face=self.side*(-1 if t>1.83 else 1)
            elif t>=2.6:
                x=59-59*clamp((t-2.6)/.72)
                b.face=self.side*(-1 if t<3.31 else 1)
        self.dx,self.dy=x,y
        b.x=self.x+self.side*x*self.k
        b.y=self.y+y*self.k-b.foot*b.u
        b.tilt.snap(angle*self.side)

    def bounds(self):
        return QRectF(self.x-229*self.k,self.y-204*self.k,458*self.k,213*self.k)

    def draw(self,p,behind=False):
        t=self.stage.clock-self.time
        k=self.kind
        p.save()
        try:
            p.translate(self.x,self.y)
            p.scale(self.k*self.side,self.k)
            p.setRenderHint(QPainter.SmoothPixmapTransform)
            tip=self._point() if self.hero.art_point('carry') else None
            if k in ('crosscut','drawcut','inferno','vortex'):
                blade_fx.draw(p,k,t,behind,self.dx,self.dy,tip)
            if k in ('practice','nap','relay'):
                crew_fx.draw(p,k,t,behind,self.dx,self.dy,tip,self.guest)
            if k=='asura':
                self.phantoms(p,t,behind)
            elif k=='lost':
                _portal(p,59,ramp(t,-.96,-.46)*(1-ramp(t,2.73,3.25)),t,not behind)
                if not self.remote:
                    _portal(p,101,ramp(t,-.36,.14)*(1-ramp(t,2.62,3.03)),-t,not behind)
                if behind and self.guest:
                    crew_fx.rescue(p,t,self.dx,self.dy,self.guest)
                if not behind and not self.hero.hidden:
                    for mark in (-1.77,1.16,3.42):self.question(p,self.dx+20,t-mark)
            elif k in ('crosscut','drawcut','inferno','relay','vortex'):
                if not behind and tip and k in ('crosscut','drawcut'):
                    _glint(p,*tip,t-.07)
            else:
                self.leisure(p,k,t,tip,behind)
        finally:
            p.restore()

    @staticmethod
    def question(p,x,t):
        if not 0<t<.66:return
        p.save()
        p.translate(x,-73-5*sin(pi*t/.66))
        p.rotate(11*sin(t*13))
        u=sin(pi*t/.66)**.38
        p.scale(u,u)
        path=QPainterPath(QPointF(-4,0))
        path.cubicTo(-4,-8,9,-7,4,0)
        path.quadTo(0,2,0,4)
        for col,w in (('#592f28',4.5),('#ffde6e',2.5)):
            p.setPen(QPen(QColor(col),w,Qt.SolidLine,Qt.RoundCap))
            p.setBrush(Qt.NoBrush)
            p.drawPath(path)
            disk(p,(0,8),w/2,w/2,QColor(col))
        p.restore()

    def phantoms(self,p,t,behind):
        u=ramp(t,-1.91,-.57)*(1-ramp(t,.85,1.91))
        if not u:return
        if behind:
            # Conjure two full, separately posed three-sword echoes. A different
            # tint and a staggered orbit keep the three silhouettes legible.
            for i,c in ((-1,'#c067ff'),(1,'#6bfff1')):
                p.save()
                v=u*(.76+.24*ramp(t,-1.65,-.88))
                x=self.dx+i*(40+8*sin(4*t))*v
                y=self.dy-(31+6*i*cos(5*t))*v
                p.translate(x,y)
                flare(p,0,-40,60,c,u*.91)
                p.rotate(i*19*v)
                p.setOpacity(.72*u)
                p.scale(3.1,3.1)
                p.translate(0,-self.hero.foot)
                pose=self.parts.motion.get('echo')
                key=pose[int(i>0)%len(pose)] if pose and not -.13<t<.47 else self.hero.clip_frame
                self.parts.draw(p,key)
                p.restore()
            flare(p,self.dx,-49,56,'#7c41eb',.67*u)
            return
        for i in range(9):
            a=t-i*.033
            if 0<=a<.38:
                p.save()
                p.setOpacity((1-a/.38)**1.4)
                p.translate(88,-49)
                p.rotate(i*40+27)
                p.scale(1,.33)
                r=44+42*ramp(a,0,.33)
                ring(p,0,0,r,'#924fff' if i%2 else '#16dfde',4.3,-83+60*a,156)
                ring(p,0,0,r-1,'#f9edff',1.65,-89+60*a,130)
                p.restore()
        burst(p,89,-42,t,'#e2abff',84,27,.78)
        for i in range(12):
            _glint(p,self.dx+63*cos(i*1.72),-47+36*sin(i*2.5),t+1.57-i*.19,.28,'#e7c3ff')


    def leisure(self,p,k,t,tip,behind):
        if k=='practice':
            # A short target drill. Each bamboo disc breaks as the sword passes.
            for impact,height in ((-1.65,44),(-.965,24),(0,45),(.775,39)):
                a=t-impact
                if -.6<a<.45:
                    if a<0 and behind:
                        x=45-63*a
                        y=-height-17*arc(a,-.6,0)+9*a
                        p.save()
                        p.translate(x,y)
                        p.rotate(500*a)
                        disk(p,(0,0),6.6,4.4,QColor('#574423'))
                        disk(p,(0,-1),6.2,3.8,QColor('#c0ce65'))
                        disk(p,(0,-1),4.4,2.3,QColor('#fbe09c'))
                        line(p,-4,-1,3,-1,'#a09238',1.)
                        p.restore()
                    if a>=0 and not behind:
                        burst(p,45,-height,a,'#fff9a3',26,8,.32)
                        if a<.2:
                            p.save()
                            p.setOpacity(1-a/.2)
                            p.translate(42,-height)
                            p.rotate(37 if height<41 else -28)
                            line(p,-22,0,25,0,'#82fff3',3)
                            line(p,-27,0,29,0,'#ffffff',1)
                            p.restore()
            if not behind:self.question(p,27,t-1.28)
        if k=='nap' and not behind:
            from sprite_stage import Accent
            p.translate(-11,-65)
            for start in (-1.84,1.74):
                if start<=t<start+1.9:Accent.sleep(p,t-start)
        if k=='weights':
            if behind:
                for hit in (0,1.657):
                    a=(t-hit)/.34
                    if 0<=a<1:
                        p.save()
                        p.setOpacity(1-a)
                        p.translate(0,-2)
                        p.scale(1,.15)
                        ring(p,0,0,24+43*a,'#ffe8a6',3*(1-a))
                        p.restore()
            else:
                for start in (-1.83,-.59,.89):
                    a=(t-start)/.53
                    if 0<a<1:
                        for i in (-1,1):
                            disk(p,(i*(19+12*a),-62+23*a*a),1.8*(1-a),3*(1-a),QColor('#84ecff'))
        if k=='polish' and not behind:
            for start in (-.38,.43,1.1):
                a=t-start
                if 0<a<.53:
                    x=3+36*ramp(a,0,.51)
                    y=-27-5*ramp(a,0,.51)
                    _glint(p,x,y,a,.53,'#b1f6ff')
            if tip:_glint(p,*tip,t-1.46,.3)
        if k=='toast':
            if behind:
                a=ramp(t,-1.59,-.4)*(1-ramp(t,1.83,2.65))
                p.setOpacity(a)
                flare(p,-27,-89,35,'#ffd669',.55)
                disk(p,(-27,-89),12,12,QColor('#f9e4af'))
                disk(p,(-24,-86),3.1,3.1,QColor('#f5d899'))
                for i in range(18):
                    _glint(p,63*cos(1.71*i),-81-20*sin(i*7.1),t+1.38-i*.19,.57)
            elif tip:
                _glint(p,*tip,t-1.71)
                burst(p,*tip,t-1.86,'#ffda72',24,7,.52)
        if k=='relay' and not self.guest:
            # The solo version cuts the same stone if the visitor isn't installed.
            if not behind:
                if -.94<t<0:
                    flare(p,53-t*90,-35+60*t,26,'#ff843a',.84)
                    disk(p,(53-t*90,-35+60*t),10,10,QColor('#663123'))
                burst(p,53,-35,t,'#ffb04c',49,15,.6)

