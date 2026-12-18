"""Block the cook's footwork, airborne stunts and service around registered contacts."""
from math import pi, sin
from PySide6.QtCore import QPointF, QRectF
from PySide6.QtGui import QColor, QPainter, QPainterPath
from motion import clamp
from sprite_adventures import Adventure, arc, ramp
from suit_fx import burst, flare, line, ring
from suit_views import disk
import galley_fx
import jambe_fx
import rivals_fx


GALLEY = ('dinner', 'buffet', 'flambe', 'snackraid')
SPARRING = ('rivals', 'argument', 'trio')
TRAINING = ('diable', 'ifrit', 'concasse', 'tablekick')
# Target in stage space and time of each contact, relative to the first kick.
STRIKES = {
    'rivals': ((0, 47,-47), (.65,47,-47), (1.20,47,-47)),
    'argument': ((0,68,-76), (1.24,68,-76)),
    'trio': ((0,72,-63),),
    'diable': ((0,38,-53),),
    'ifrit': ((0,52,-47), (.32,52,-47), (.64,52,-47), (1.13,56,-48)),
}
STEPS = (-1.76, -1.32, -.88, -.44, 0.)


def position(stage, kind):
    b = stage.hero
    k = b.u/3.1
    back, front = (116,216)
    if kind in ('coffee','shine','prep'):
        back,front = 65,82
    if kind == 'skywalk':
        back,front = 112,162
    side = 1 if stage.right-b.x >= k*front or stage.right-b.x >= b.x-stage.left else -1
    lo = stage.left + k*(back if side>0 else front)
    hi = stage.right - k*(front if side>0 else back)
    return side, clamp(b.x,lo,hi) if hi>=lo else (lo+hi)/2


def _guest(stage, first, second):
    cast = getattr(getattr(stage.h,'packs',None),'cast',{})
    visitors = getattr(stage.c,'guest_actors',()) or cast.values()
    for c in visitors:
        if c is stage.c or not getattr(c,'parts',None):
            continue
        clips = getattr(c,'clips',{})
        if first in clips and second in clips:
            return c


class ChefScene(Adventure):
    def __init__(self,stage,clip):
        super().__init__(stage,clip)
        self.luffy = _guest(stage,'clip-pistol','clip-lunch')
        self.zoro = _guest(stage,'clip-crosscut','clip-vortex')
        self.navigator = _guest(stage,'clip-smitten','clip-thunder') if self.kind=='hearts' else None

    def kick(self,t):
        # A short compression before takeoff, then recover on the planted foot.
        # The entire pass uses the same foot offset, including the wind-up frames.
        beats = STRIKES[self.kind]
        toe_x,toe_y = self.tip
        x=y=angle=0.
        for i,(at,tx,ty) in enumerate(beats):
            d = t-at
            lead = min(.30, (at-beats[i-1][0]-.11)*.43) if i else .25
            tail = min(.30, (beats[i+1][0]-at-.11)*.57) if i+1<len(beats) else .29
            hold = .103 if i+1<len(beats) else .14
            if not -lead-.14 < d < hold+tail:
                continue
            rise = clamp(1+d/lead)
            fall = clamp((d-hold)/tail)
            lift = 1-(1-rise)**2-fall**2
            drive = ramp(d,-lead,0)*(1-ramp(d,hold,hold+tail))
            x += clamp(tx-toe_x,-42,84)*drive-7*arc(d,-lead-.14,0)
            y += clamp(ty-toe_y,-72,0)*lift
            angle += -6*arc(d,-lead-.14,0)+5*arc(d,hold,hold+tail)
        return x,y,angle

    @staticmethod
    def somersault(t,start,invert,straighten,end):
        # The second drawing is already upside down. Switch at the quarter turns
        # and subtract its half-turn to keep the rotation going in one direction.
        if t < invert:
            return 90*clamp((t-start)/(invert-start))**1.5
        if t < straighten:
            return -90+180*(t-invert)/(straighten-invert)
        return -90*clamp((end-t)/(end-straighten))**1.5

    def sky(self,t):
        # Four invisible steps. Each impulse leaves its own expanding pressure ring.
        top = self.roof
        if t<0:
            i = max(0, min(3,int((t-STEPS[0])/.44)))
            a,b = STEPS[i:i+2]
            s = clamp((t-a)/(b-a))
            u = (i+s)/4
            return -58*u,-top*(i+s*(1.45-.45*s))/4-6*arc(t,a,b),-6*arc(t,a,b)
        descent = clamp((t-.2)/1.148)
        return (-58+148*ramp(t,0,1.348), -top*(1-descent**2)-3*arc(t,1.35,1.53),
                self.somersault(t,0,.197,.403,.557)+14*arc(t,.557,.97)-7*arc(t,.99,1.34))

    def step(self):
        b = self.hero
        t = self.stage.clock-self.time
        k = self.kind
        x=y=angle=0.
        if k in STRIKES:
            x,y,angle = self.kick(t)
        elif k=='concasse':
            x = clamp(76-self.tip[0],0,92)*ramp(t,-1.22,0)
            y = -min(98,self.roof)*arc(t,-1.22,0) + clamp(-7-self.tip[1],-10,0)*arc(t,-.08,.08)
            angle = self.somersault(t,-.925,-.733,-.547,-.449)-14*arc(t,-.449,-.09)
        elif k=='skywalk':
            x,y,angle = self.sky(t)
        elif k=='dodge':
            x = -12*arc(t,-.22,.38) + 27*ramp(t,1.18,1.73)
            angle = -9*arc(t,-.24,.26)+5*arc(t,.39,.98)
            y = -38*arc(t,1.183,1.714)
        elif k=='flambage':
            x = 15*ramp(t,-.211,0)
        elif k=='hearts':
            y = -18*arc(t,0,.64)-14*arc(t,.762,1.39)
            angle = 9*sin(8*t)*arc(t,0,1.68)
        elif k=='coffee':
            angle = -4*arc(t,-.29,.37)-4*arc(t,.84,1.316)
        elif k=='shine':
            angle = 1.8*sin(18*t)*arc(t,-1.6,1.1)
        elif k=='prep':
            angle = 1.8*sin(2*pi*(t+1.9)/.22)*arc(t,-1.9,-.56)
        elif k=='snackraid':
            y = -14*arc(t,-.35,.05)
        elif k=='flambe':
            x = -11*arc(t,0,.89)
        elif k=='buffet':
            angle = -7*arc(t,2.26,2.92)
        elif k=='dinner':
            y = -3.5*arc(t,-2.11,-1.66)
        self.dx,self.dy = x,y
        b.x = self.x + self.side*x*self.k
        b.y = self.y + y*self.k-b.foot*b.u
        b.tilt.snap(angle*self.side)

    def bounds(self):
        height = self.roof+116 if self.kind=='skywalk' else 208
        return QRectF(self.x-220*self.k,self.y-height*self.k,440*self.k,(height+10)*self.k)

    def draw(self,p,behind=False):
        t = self.stage.clock-self.time
        k = self.kind
        p.save()
        try:
            p.translate(self.x,self.y)
            p.scale(self.k*self.side,self.k)
            p.setRenderHint(QPainter.SmoothPixmapTransform)
            p.setRenderHint(QPainter.Antialiasing)
            tip = self._point() if self.hero.art_point('carry') else None
            if k in GALLEY or k in TRAINING or k in SPARRING:
                fx = galley_fx if k in GALLEY else jambe_fx if k in TRAINING else rivals_fx
                if k in SPARRING and behind:
                    power = max(arc(t,at-.24,at+.29) for at,_,_ in STRIKES[k])
                    jambe_fx.fire(p,t,tip,k=='trio',power*.8)
                fx.draw(p,k,t,behind,self.dx,self.dy,tip,self.luffy,self.zoro)
            elif k=='hearts' and behind and self.navigator:
                from navigator_guests import visit_chef
                visit_chef(p,t,self.navigator)
            elif k=='skywalk' and behind:
                for mark in STEPS[:4]+(1.35,):
                    age = (t-mark)/.54
                    if not 0<age<1:
                        continue
                    x,y,_ = self.sky(mark)
                    p.save()
                    p.translate(x,y-1)
                    p.scale(1,.27)
                    p.setOpacity(1-age)
                    ring(p,0,0,5+23*age,'#e8ffff',2)
                    ring(p,0,0,5+15*age,'#8fcfff',1.2)
                    p.restore()
                    burst(p,x,y-7,t-mark,'#b1f4ff',18,8,.43)
            elif k in ('coffee','shine') and behind:
                p.save()
                start,end = (-1.38,2.36) if k=='coffee' else (-1.65,1.25)
                appear = ramp(t,start,start+.18)*(1-ramp(t,end-.19,end))
                if appear:
                    p.scale(appear,appear)
                    # The seat meets the underside of the seated pose.
                    for sign in (-1,1):
                        line(p,sign*11,-20,sign*15,-1,'#4f2931',3.3)
                        line(p,sign*11,-20,sign*15,-1,'#d39359',1.3)
                    line(p,-13,-8,13,-8,'#ba7044',1.6)
                    disk(p,(0,-20),20,4,QColor('#733527'),'#382438')
                    disk(p,(0,-22),20,3.1,QColor('#e6a45e'),'#582d2a')
                p.restore()
            elif k=='flambage':
                self.fuse(p,t,tip,behind)
            elif k=='dodge':
                self.dodge(p,t,behind)
            elif k=='prep':
                self.prep(p,t,tip,behind)
            elif not behind:
                self.break_time(p,k,t,tip)
        finally:
            p.restore()


    def fuse(self,p,t,tip,behind):
        # Redirect a lit shell to the sky and let it bloom into fireworks.
        x,y = 15+self.tip[0],self.tip[1]
        if behind:
            jambe_fx.fire(p,t,tip,False,ramp(t,-1.2,-.33)*(1-ramp(t,.12,.69)))
            if -1.34<t<.71:
                u=max(0,t)/.71
                x += 9-94*min(0,t)+74*u
                y -= 25*min(0,t)**2+65*(1-(1-u)**2)
                p.save()
                p.translate(x,y)
                p.rotate(t*320)
                line(p,0,-8,4,-15,'#ce945a',2)
                flare(p,4,-15,8,'#ff8032',.94)
                disk(p,(4,-15),2,2,QColor('#ffe08e'))
                disk(p,(0,0),9,9,QColor('#1e2443'),'#b9c1e1')
                disk(p,(-3,-4),2,1,QColor('#afb9d5'))
                p.restore()
        else:
            burst(p,x,y,t,'#fff393',27,11,.35)
            for i,c in enumerate(('#f78b45','#53eaff','#ff85ac','#ffdd74')):
                burst(p,x+83+25*sin(i*2.1),y-65+18*sin(4.3*i),t-.71-i*.16,c,39,25,.78)

    @staticmethod
    def dodge(p,t,behind):
        if behind:
            for beat,height in ((0,-63),(.62,-77),(1.45,-14)):
                age=t-beat
                if -.84<age<.5:
                    x=-218*age
                    flare(p,x,height,10,'#fa7780',.48)
                    line(p,x,height,x+23,height,'#f98856',2)
                    line(p,x,height,x+12,height,'#ffefb3',1.4)
                    disk(p,(x,height),3.4,3.4,QColor('#ffe59e'),'#f2733c')
                burst(p,-107,height,age-.49,'#ffbc53',14,6,.24)
        elif -1.17<t<-.17:
            u=arc(t,-1.17,-.17)
            flare(p,7,-58,14*u,'#ef1959')
            line(p,7-23*u,-58,7+23*u,-58,'#fff1eb',1.4*u)
            ring(p,7,-58,22*(1-u),'#ff4958',u)

    @staticmethod
    def prep(p,t,tip,behind):
        if behind:
            return
        if -2.31<t<.66:
            p.save()
            p.setOpacity(ramp(t,-2.31,-2.1)*(1-ramp(t,.36,.66)))
            line(p,6,-1,6,-18,'#633a29',3)
            line(p,38,-1,38,-18,'#633a29',3)
            line(p,1,-18,43,-18,'#a45634',4)
            line(p,1,-20,43,-20,'#ffcc80',1.8)
            for i in range(7):
                age=t+1.9-i*.22
                if age<0:
                    continue
                x=20+(4+i*2.4)*ramp(age,0,.26)
                y=-23-11*arc(age,0,.26)-2*(i%2)
                disk(p,(x,y),2.6,2.4,QColor(('#fc6e47','#80c755','#ffbd39')[i%3]),'#ffe49d')
                burst(p,20,-23,age,'#fbc059',9,4,.15)
            if tip and -.4<t<.51:
                for i in range(14):
                    a=(t*2.5+i/14)%1
                    disk(p,(tip[0]+sin(i*2)*6,tip[1]+28*a*a),.75,.75,QColor('#fffad1'))
            p.restore()
        if tip and 2.04<t<2.62:
            galley_fx._steam(p,t,tip[0]-5,tip[1]-6)

    def break_time(self,p,k,t,tip):
        if k=='coffee' and tip and -1<t<2.05:
            galley_fx._steam(p,t,*tip,.55)
        elif k=='shine' and tip and -1.24<t<.93:
            for i in range(5):
                age=t+1.14-i*.4
                if 0<age<.25:
                    self.spark(p,tip[0]-3,tip[1]-3,age/.25)
        elif k=='shine' and 1.2<t<1.99:
            self.spark(p,15,-4,(t-1.2)/.79)
        elif k=='hearts' and -.4<t<2.33:
            heart=QPainterPath(QPointF(0,4))
            heart.cubicTo(-11,-4,-2,-8,0,-3)
            heart.cubicTo(2,-8,11,-4,0,4)
            for i in range(10):
                a=(t+.35-.151*i)/1.11
                if 0<a<1:
                    p.save()
                    p.translate((1 if i%2 else -1)*(22+8*sin(i+a*5)),-51-68*a)
                    p.rotate(sin(i+4*a)*25)
                    s=sin(pi*a)**.65
                    p.scale(s,s)
                    p.fillPath(heart,QColor('#ff497b' if i%2 else '#ffacc2'))
                    p.restore()

    @staticmethod
    def spark(p,x,y,u):
        r=sin(pi*u)
        flare(p,x,y,9*r,'#ffe7a2')
        line(p,x-5*r,y,x+5*r,y,'#fff9e0',1.3)
        line(p,x,y-6*r,x,y+6*r,'#fff9e0',1.3)

