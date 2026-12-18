"""Usopp's timed slingshot, crew adventures and grappling line."""
from math import atan2, cos, degrees, exp, pi, sin

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QCursor, QPainter, QPainterPath, QPen
from motion import clamp, lerp
from sprite_adventures import Adventure, arc, ramp
from suit_fx import burst, flare, line, ring, tile
from suit_views import disk, metal, panel
from treasure_fx import _gleam
import sniper_guests
import star_fx
import prank_fx


SHOTS=('kabuto','firebird','greens','wolf','triple')
PRACTICE=('stray','treasurehit')
LUFFY=('beetle','talltale','candy','rubberlaunch')
TEAL=('#7fffe7','#249b87','#10545a','#0a293a')
INK='#172039'


def position(stage,kind):
    b=stage.hero
    k=b.u/3.1
    back,front=118,216
    side=1 if stage.right-b.x>=front*k or stage.right-b.x>=b.x-stage.left else -1
    a=stage.left+k*(back if side>0 else front)
    z=stage.right-k*(front if side>0 else back)
    return side,clamp(b.x,a,z) if z>=a else (a+z)/2


def _envelope(t,a,b,d=.25):
    return ramp(t,a,a+d)*(1-ramp(t,b-d,b))


def _visitors(stage):
    cast=getattr(getattr(stage.h,'packs',None),'cast',{})
    actors=getattr(stage.c,'guest_actors',()) or cast.values()
    def member(first,second):
        for guest in actors:
            clips=getattr(guest,'clips',{})
            if (guest is not stage.c and getattr(guest,'parts',None)
                    and first in clips and second in clips):
                return guest
    return (member('clip-dinner','clip-ifrit'),member('clip-pistol','clip-lunch'),
            member('clip-crosscut','clip-vortex'),member('clip-smitten','clip-thunder'))


def _ball(p,x,y,r,color):
    disk(p,(x,y),r,r,metal((x-.32*r,y-.49*r),1.7*r,('#fff9cd',color,INK)),INK)


def _lever(p,a,b,w):
    line(p,*a,*b,INK,w+1.5)
    line(p,*a,*b,'#1b8c71',w)
    line(p,a[0]-.53,a[1]-.6,b[0]-.53,b[1]-.6,'#8ae7a8',.75)


def sling(p,d,hand,pouch,origin,color):
    """Register the handle to the forward fist. Draw and snap the two bands independently."""
    x,y=hand
    mx,my=x+6,y-4
    pull=clamp((mx-pouch[0])/49.)
    if d<0:
        px,py=pouch
    elif d<.1:
        # Zero initial speed. The same contact point starts the free flight.
        u=1-cos(d*5*pi)
        px,py=lerp(pouch[0],origin[0],u),lerp(pouch[1],origin[1],u)
    else:
        age=d-.1
        px=mx-2+7.1*sin(age*71)*exp(-age*16)
        py=my+1.9*sin(age*59)*exp(-age*13)
    p.save()
    p.setOpacity(p.opacity()*_envelope(d,-1.85,.49,.17))
    # Leave the middle of the leather-wrapped grip visible inside the hand.
    line(p,x-1,y+2,x-3,y+12,INK,4.3)
    line(p,x-1,y+2,x-3,y+12,'#8f4229',2.6)
    for i in range(4):
        line(p,x-3-i*.46,y+4+2*i,x+.1-i*.46,y+4.7+2*i,'#ffcc67',.9)
    _ball(p,x-3,y+12,1.95,'#ffe272')
    root=(x+1,y-2)
    for sign in (-1,1):
        end=(mx+sign*1.5,my+sign*9)
        _lever(p,root,(mx+4,my+sign*4),3.2)
        _lever(p,(mx+4,my+sign*4),end,3.)
        point=(px,py+sign*.9)
        line(p,*end,*point,'#4f342b',2.3-.51*pull)
        line(p,*end,*point,'#ffde78',1.32-.51*pull)
        _ball(p,*end,2.15,'#ffc843')
    _ball(p,*root,2.4,'#65fbc9')
    if d<.1:
        disk(p,(px-1.6,py),2.7,4.4,QColor('#7a3d28'),INK)
        _ball(p,px,py,3.36,color)
    if 0<=d<.22:
        burst(p,*origin,d-.092,'#fff6b3',14,6,.15)
    p.restore()


class SniperScene(Adventure):
    def __init__(self,stage,clip):
        super().__init__(stage,clip)
        self.sanji,self.luffy,self.zoro,self.nami=_visitors(stage)
        self.remote=False
        self.remote_side=self.side
        self.base_face=self.hero.face
        self.base_hidden=self.hero.hidden
        self.closed=False
        self.angle=0.
        self.cursor=(96,-92)
        # Use the last fully drawn pouch and the first releasing fist.
        self.pouch=self.contact(clip['frames'][max(0,clip['cue']-1)])
        aim=self.parts.point(self.cue,'grip')
        self.origin=(aim[0]*3.1+6,(aim[1]-self.hero.foot)*3.1-4) if aim else (33.,-54.)
        self.range=175.
        # A rider pops free briefly as the long nose tips up or down.
        self.hops=[]
        if self.kind in ('beetle','balance'):
            cue=clip['cue']
            at=0
            for i in range(cue,len(clip['frames'])-1):
                at+=clip['ms'][i]/1000
                if at>1.15:
                    break
                a,b=clip['frames'][i:i+2]
                if a!=b and self.parts.point(a,'carry') and self.parts.point(b,'carry'):
                    self.hops.append((at,self.contact(a),self.contact(b)))

    def reset(self):
        if self.closed:
            return
        self.closed=True
        self.hero.face=self.base_face
        self.hero.hidden=self.base_hidden
        super().reset()

    def shot_age(self,t):
        return t-1.4 if self.kind=='kabuto' and t>.66 else t

    def crossing(self,t):
        b=self.hero
        if self.remote and t<-.5:
            self.side=self.remote_side
        b.face=self.side
        b.hidden=self.base_hidden or (self.remote and .89<=t<2.96)
        edge=self.stage.right-self.x if self.side>0 else self.x-self.stage.left
        self.range=edge/self.k+32 if self.remote else min(164,edge/self.k-43)
        lift=clamp((t-.45)/.44)
        back=ramp(t,2.96,3.65)
        height=min(93,self.roof)
        x=self.range*lift**1.68*(1-back)+58*back
        y=-height*lift*(1-ramp(t,3.2,3.72))
        if not self.remote and .89<t<2.96:
            x-=18*arc(t,.89,2.96)*sin(4.9*(t-.89))
            y+=16*arc(t,.89,2.96)*cos(t*6.)
        if t>=2.96:
            b.face=-self.side if t<3.72 else self.side
        return x,y,-11*arc(t,.44,.89)+9*arc(t,3.,3.62)

    def step(self):
        t=self.stage.clock-self.time
        k=self.kind
        b=self.hero
        x=y=angle=0.
        if k in SHOTS or k in PRACTICE:
            d=self.shot_age(t)
            x=-7*arc(d,.10,.44)
            angle=-9*arc(d,.10,.36)
            if k=='greens':
                x-=30*ramp(t,1.76,2.19)
                y=-17*arc(t,1.8,2.17)
            elif k in PRACTICE:
                start,stop=(1.828,2.848) if k=='stray' else (2.179,2.891)
                b.face=self.side*(-1 if start<=t<stop else 1)
                x=-81*clamp((t-start)/(stop-start))
                if start<t<stop:
                    y=-3*sin(6*pi*(t-start)/(stop-start))**2
            elif k in ('kabuto','triple','wolf'):
                a={'kabuto':2.748,'triple':1.327,'wolf':2.274}[k]
                y=-7*arc(t,a,a+.4)-17*arc(t,a+.46,a+.86)
                angle+=7*sin((t-a)*16)*arc(t,a,a+.92)
        elif k=='rubberlaunch':
            # Elastic pull, release, arcing flight past the captain, bounce.
            if t<=0:
                x=-50*ramp(t,-1.30,0)
            elif t<1.28:
                u=t/1.28
                x=-50+213*(1-(1-u)**2)
                y=-91*arc(t,0,1.28)*(.61+.39*ramp(t,.19,.61))
                angle=-12*arc(t,0,.23)+14*arc(t,.51,.91)
            else:
                x=163-3*ramp(t,1.28,1.66)
                y=-9*arc(t,1.28,1.54)-3*arc(t,1.54,1.74)
                b.face=-self.side
        elif k=='beetle':
            x=-24*arc(t,-1.57,-.89)+50*ramp(t,1.47,1.834)
            y=-6*arc(t,1.23,1.51)
        elif k=='talltale':
            angle=5*arc(t,-1.9,-.97)-5*arc(t,.32,.95)
            y=-8*arc(t,2.29,2.67)
        elif k=='candy':
            x=-10*arc(t,1.09,2.13)
            y=-8*arc(t,.24,.52)
        elif k=='sniperking':
            x=113*ramp(t,0,.835)
            y=-min(self.roof,91)*arc(t,0,.835)-2*arc(t,.84,1.05)
            angle=-8*arc(t,0,.31)+12*arc(t,.35,.77)
        elif k=='haki':
            mouse=self.stage.mapFromGlobal(QCursor.pos())
            dx=(mouse.x()-self.x)*self.side/self.k
            dy=(mouse.y()-self.y)/self.k+56
            self.cursor=(clamp(dx,54,171),clamp(dy-56,-146,-23))
            if .66<t<2.23:
                key='frame-88' if dy<-36 else 'frame-89' if dy>23 else 'frame-87'
                if self.parts.can(key):
                    b.clip_frame=key
                angle=clamp(degrees(atan2(dy,max(54,dx)))*.14,-6,6)
        elif k=='balance':
            angle=5.5*sin(8*t)*arc(t,-.4,1.62)
            y=-9*arc(t,1.57,1.83)
        elif k=='hide':
            x=-18*ramp(t,-.48,.04)
            y=-8*arc(t,-.31,.035)
        elif k=='grapple':
            x,y,angle=self.crossing(t)
        elif k=='banner':
            x=8*arc(t,-1.53,-.54)+8*arc(t,-.24,.79)
        elif k=='workshop':
            x=-16*ramp(t,1.3,1.99)
        elif k=='kitchen':
            x=-10*arc(t,0,.62)
            y=-14*arc(t,0,.49)
        self.dx,self.dy,self.angle=x,y,angle
        b.x=self.x+self.side*x*self.k
        b.y=self.y+y*self.k-b.foot*b.u
        b.tilt.snap(angle*self.side)

    def bounds(self):
        left,right=-222,222
        if self.kind=='grapple':
            left=min(left,self.side*self.range-52)
            right=max(right,self.side*self.range+52)
        return QRectF(self.x+left*self.k,self.y-206*self.k,(right-left)*self.k,216*self.k)

    def point(self,name):
        art=self.hero.art_point(name)
        if not art:
            return None
        at=self.hero.picture_transform().map(QPointF(*art))
        return (at.x()-self.x)*self.side/self.k,(at.y()-self.y)/self.k

    def nose(self,t,tip):
        for at,a,b in self.hops:
            if abs(t-at)<.134:
                u=(t-at+.134)/.268
                # Finish the upward part before the new pose reaches its apex.
                w=1-(1-u)**2 if b[1]<a[1] else u*u
                x,y=lerp(a[0],b[0],w),lerp(a[1],b[1],w)
                old=a if t<at else b
                if tip:
                    x+=tip[0]-old[0]
                    y+=tip[1]-old[1]
                return (x,y-14*arc(u,0,1))
        return tip

    def draw(self,p,behind=False):
        t=self.stage.clock-self.time
        k=self.kind
        p.save()
        try:
            p.translate(self.x,self.y)
            p.scale(self.side*self.k,self.k)
            p.setRenderHint(QPainter.Antialiasing)
            p.setRenderHint(QPainter.SmoothPixmapTransform)
            tip=self.point('carry')
            hand=self.point('grip')
            if self.hops and not behind:
                tip=self.nose(t,tip)
            if k in SHOTS or k in PRACTICE or k=='grapple':
                d=self.shot_age(t)
                if not behind and hand and -1.85<d<.49:
                    color={'firebird':'#fd4521','greens':'#77ec32','triple':'#90edff',
                           'wolf':'#91aabb','grapple':'#ffc842'}.get(k,'#ffa332')
                    sling(p,d,hand,tip if d<0 and tip else self.pouch,self.origin,color)
            if k in SHOTS:
                star_fx.draw(p,k,t,behind,self.origin)
            elif k in LUFFY:
                if k=='beetle' and not -.63<=t<1.223:
                    tip=(24,-52)
                if k=='candy' and not -2.0<=t<.256:
                    tip=None
                sniper_guests.draw(p,k,t,behind,self.dx,self.dy,tip,self.luffy)
            elif k in PRACTICE or k in ('shipwright','kitchen'):
                prank_fx.draw(p,k,t,behind,self.origin,tip,self.luffy,self.zoro,self.sanji,self.nami)
            elif k=='grapple':
                self.grapple(p,t,behind,hand)
            elif k=='haki':
                self.scope(p,t,tip,behind)
            elif k=='sniperking':
                self.king(p,t,behind)
            elif k=='banner':
                self.flag(p,t,tip,behind)
            elif k=='workshop':
                self.machine(p,t,behind)
            elif k=='hide':
                self.hide(p,t,behind)
            elif k=='balance' and not behind:
                self.balance(p,t,tip)
        finally:
            p.restore()

    def grapple(self,p,t,behind,hand):
        if not .10<=t<3.69:
            return
        from sprite_crossing import _hook
        reach=self.range if self.remote else self.range+28
        height=-130 if self.remote else -min(186,self.roof+54)
        through=clamp((t-.1)/(.58 if self.remote else .37))
        back=ramp(t,3.24,3.68)
        grip=hand if hand and .45<=t<3.442 else (self.dx,self.dy-67)
        if t<.45:
            grip=lerp(self.origin[0],grip[0],ramp(t,.16,.45)),lerp(self.origin[1],grip[1],ramp(t,.16,.45))
        tx=lerp(self.origin[0],reach,through)
        ty=lerp(self.origin[1],height,through)-15*arc(through,0,1)
        tx,ty=lerp(tx,grip[0],back),lerp(ty,grip[1],back)
        if behind:
            if self.hero.hidden:
                return
            cord=QPainterPath(QPointF(*grip))
            sag=(1-through)*27+3.4*sin(15*t)
            cord.quadTo((tx+grip[0])*.5,(ty+grip[1])*.5+sag,tx,ty)
            p.setBrush(Qt.NoBrush)
            for c,w in (('#442b1e',3.5),('#ffb952',2.),('#fff6cb',.82)):
                p.setPen(QPen(QColor(c),w))
                p.drawPath(cord)
            if not self.remote or through<1 or back:
                p.save()
                p.translate(tx,ty)
                p.scale(2.2,2.2)
                _hook(p,0,0,t+.42 if t<2.4 else t-.28)
                p.restore()
        elif not self.hero.hidden and .46<t<3.44:
            _ball(p,*grip,2.9,'#ffbd42')

    def scope(self,p,t,tip,behind):
        u=_envelope(t,-1.23,3.2,.37)
        if not u:
            return
        if not behind:
            if tip and t<2.23:
                flare(p,*tip,8,'#69f6ff',u*.72)
            return
        x,y=self.cursor
        x=lerp(120+34*cos(t*5),x,ramp(t,-.29,.75))
        y=lerp(-102+34*sin(t*5),y,ramp(t,-.29,.75))
        p.save()
        p.setOpacity(p.opacity()*u)
        p.translate(x,y)
        color='#ffd563' if t>1.05 else '#65fcef'
        r=28-10*ramp(t,0,1.05)
        p.scale(u,u)
        disk(p,(0,0),r,r,QColor('#6d0f2b40'),INK)
        for n in range(4):
            ring(p,0,0,r,color,1.8,6+90*n,78)
            ring(p,0,0,r*.67,color,.79,90*n+27*t,37)
            line(p,0,-r-5,0,-r+7,'#f7ffe5',1.43)
            p.rotate(90)
        ring(p,0,0,4.1,color,1)
        disk(p,(0,0),1.65,1.65,QColor('#ff5f59'))
        if t<1.08:
            line(p,0,0,r*cos(6*t),r*sin(6*t),'#f2f98a')
        burst(p,0,0,t-1.06,'#ffd178',31,9,.43)
        p.restore()

    def king(self,p,t,behind):
        if behind:
            a=_envelope(t,-1.77,3.29,.65)
            if not a:
                return
            p.save()
            p.translate(self.dx,self.dy-48)
            p.setOpacity(p.opacity()*.81*a)
            flare(p,0,0,78,'#ff8f29',.92)
            p.rotate(t*31)
            for i in range(14):
                panel(p,QColor('#9bffdd63'),(0,0),(60+8*sin(6*t+i),-3),(35,4),edge=None)
                p.rotate(360/14)
            p.restore()
            if 0<t<.835:
                for i in range(9):
                    trail=clamp((t-i*.021)/.835)
                    flare(p,113*ramp(trail,0,1)-10,-46-91*arc(trail,0,1),22-i,'#f54328',.31)
        else:
            burst(p,0,-60,t+1.57,'#ffd768',39,12,.51)
            burst(p,113,-6,t-.835,'#ffe667',41,12,.48)
            if 1.58<t<1.91:
                _gleam(p,self.dx+30,-57,6*arc(t,1.58,1.91))

    @staticmethod
    def flag(p,t,tip,behind):
        if not behind:
            if tip and -1.7<t<1.14:
                _gleam(p,*tip,2.45+sin(18*t))
            return
        u=_envelope(t,-2.3,3.18,.37)
        p.save()
        p.setOpacity(p.opacity()*u)
        p.translate(38,0)
        line(p,0,-2,0,-91,INK,4)
        line(p,0,-2,0,-91,'#cd8249',2.1)
        _ball(p,0,-92,3.6,'#ffd268')
        # Stroke the emblem onto the fluttering pennant as the brush sweeps.
        for i in range(44):
            x=i*1.69
            wave=sin(x*.10-6*t)*(1+.064*x)
            line(p,x,-82+wave,x,-37+wave,'#1b243e' if i%20<13 else '#212d4c',2.2)
            for edge in (-82,-37):
                line(p,x,edge+wave,x+1.75,edge+wave,'#dea34d',1.4)
        p.translate(31,-59+2.3*sin(3.1-6*t))
        p.setClipRect(QRectF(-26,-22,57*ramp(t,-1.45,1.14),47),Qt.IntersectClip)
        for i in (-1,1):
            line(p,-17,-14*i,17,14*i,'#fff3d2',3.8)
            for j in (-1,1):
                disk(p,(j*17,j*14*i),3.1,3.1,QColor('#fff3d2'))
        tile(p,-7,-3,14,16,2,'#f2cf8e',INK)
        disk(p,(0,-1),13,12,QColor('#fff3d2'),INK)
        for x in (-5,5):
            disk(p,(x,-1),3,3.5,QColor(INK))
        line(p,1,4,19,4,'#e69141',3)
        disk(p,(0,-11),16,3.3,QColor('#ffb94b'),INK)
        panel(p,QColor('#ffce4a'),(-10,-11),(-7,-17,6,-21,10,-11),edge=INK)
        p.restore()

    @staticmethod
    def machine(p,t,behind):
        if not behind:
            burst(p,75,-25,t-2.07,'#ff8e38',49,23,.63)
            return
        u=_envelope(t,-1.73,2.72,.45)
        if not u:
            return
        p.save()
        p.setOpacity(p.opacity()*u)
        away=ramp(t,.42,1.62)
        x=28+134*away-96*ramp(t,1.62,2.09)
        for i in range(5):
            p.save()
            age=clamp((t-2.09)/.63)
            p.translate(x+(i-2)*24*age,-7-abs(sin(47*t))*away-(51+9*i)*arc(age,0,1))
            p.rotate((i-2)*490*age)
            if i<2:
                p.translate(-9 if i==0 else 9,0)
                disk(p,(0,0),6,6,QColor('#444861'),INK)
                p.rotate(720*away+361*ramp(t,1.62,2.09))
                line(p,-4,0,4,0,'#f7c465',2)
            elif i==2:
                tile(p,-16,-13,32,11,4,'#128889',INK)
                for j in range(4):
                    line(p,1+3*j,-10,1+3*j,-6,'#a0ffdc',1)
            elif i==3:
                tile(p,-11,-22,19,12,4,'#ecad46',INK)
                _ball(p,-4,-17,3.9,'#c4ffff')
            else:
                line(p,-1,-22,2,-29,'#cfb478',2)
                _ball(p,2,-29,2.6,'#ff3833')
                flare(p,2,-29,12,'#ff4c20',.6*sin(t*13)**2)
            p.restore()
        p.restore()

    def balance(self,p,t,tip):
        if not -1.34<t<2.97:
            return
        if t<-.4:
            s=ramp(t,-.74,-.4)
            x,y=lerp(24,8,s),lerp(-47,-72,s)-39*arc(t,-.74,-.4)
        elif t<1.333:
            x,y=tip or (9,-64)
            y-=4.1
        else:
            u=clamp((t-1.333)/.61)
            x=8+68*u+52*(1-(1-clamp((t-1.943)/.97))**2)
            y=-4-68*(1-u*u)-8*arc(u,0,1)
            y-=19*arc(t,1.943,2.31)+7*arc(t,2.31,2.57)+2*arc(t,2.57,2.71)
        p.save()
        p.setOpacity(p.opacity()*_envelope(t,-1.34,2.97,.21))
        _ball(p,x,y,4.2,'#e44337')
        if t<1.28:
            _gleam(p,x-1.4,y-1.7,1.93)
        p.restore()

    @staticmethod
    def hide(p,t,behind):
        if not behind or not -1.94<t<2.66:
            return
        p.save()
        p.setOpacity(p.opacity()*_envelope(t,-1.94,2.66,.32))
        p.translate(160-94*ramp(t,-1.84,.16)+118*ramp(t,1.32,2.65),-69+8*cos(t*5))
        for sign in (-1,1):
            line(p,0,-4,17*sign,-14,INK,4)
            line(p,9*sign,-13,25*sign,-13,'#83e1ec',2+sin(42*t))
        disk(p,(0,0),18,13,metal((-6,-9),29,TEAL),INK)
        x=4*sin(t*5)
        _ball(p,x,1,7,'#ff6551')
        flare(p,x,1,14,'#ff402f',.83)
        if -.61<t<1.81:
            beam=-59+32*sin(t*6)
            panel(p,QColor('#57ffd168'),(-4,4),(beam-24,58),(beam+28,58),(3,4),edge=None)
        p.restore()

