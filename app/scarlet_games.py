"""Transform bubbles, trace the crown, charm paper planes and weave light with the pointer."""
from math import cos, sin, pi
from airborne import around, mix, span
from motion import clamp, smooth
from scarlet_fx import LIGHT, RED, ROSE, hexagon, thread, wings, wisp
from bubble_finale import Finale
from screen_play import Picture, Planes, Ribbon, Stars, fade, ink
from suit_fx import flare, line


class Metamorphosis(Finale):
    """Wind the bubbles into two spirals and release them as butterflies."""
    accent = RED
    station = (.5,.63)

    def arrange(self):
        self.last.sort(key=lambda b:b['phase'])
        for i,b in enumerate(self.last):
            b['hit'] = 1.87+1.52*i/len(self.last)
            b['turn'] = 1 if i%2 else -1

    def action(self,pose):
        u = self.beat
        if u>=0:
            if u<.42:return self.actor.lower(u/.42),0.
            self.actor.power = self.power_level()
            pose.y -= 48*sin(pi*clamp((u-.42)/3.03))
            if u<2.15:return self.actor.frame('ward',10*smooth((u-.42)/1.73)),5*sin(3*u)
            return self.actor.frame('ward',10+8*smooth((u-2.15)/1.84)),0.
        if self.t<1.3:return self.actor.frame('channel',5*smooth((self.t-.86)/.44)),0.
        pull = self.charge()-self.recoil/(7*self.k)
        return self.actor.aim_at(self.aim,self.side*pull),-4*self.side*pull

    def place(self,b,t=None):
        x,y,age = super().place(b,t)
        if 'hit' in b:
            u = (self.t if t is None else t)-self.sweep
            f = smooth((u-b['hit']+1.32)/1.32)
            left,top,w,h = b['screen']
            a = b['phase']+b['turn']*f*3.8
            goal = left+w*(.5+.23*cos(a)),top+h*(.45+.26*sin(a))
            x,y = mix((x,y),goal,f)
        return x,y,age

    def finale(self,p,k):
        hexagon(p,self.actor.center,min(159,self.h*.23)*k,self.t*.43,k*.8)
        other = self.actor.point(*self.actor.body.art_point('other'))
        for hand in (self.hand,other):wisp(p,hand,39,self.t,k)
        for b in self.last:
            side = b['turn']
            x,y,_ = self.place(b,b['popped'])
            if b['popped'] is None:
                u = clamp(1+(self.beat-b['hit'])/1.32)
                if u:
                    thread(p,self.hand if side>0 else other,(x,y),self.t+b['phase'],k*sin(pi*u)*.65)
                    wisp(p,(x,y),b['size'],self.t,u)
                continue
            u = (self.t-b['popped'])/1.65
            if u>=1:continue
            angle = 32*sin(self.t*5+b['phase'])
            pt = x+side*(u*190+18*sin(9*u)),y-u*203+27*sin(8*u+b['phase'])*u
            wings(p,pt,26+9*sin(b['phase']),self.t+b['phase'],k*(1-smooth((u-.6)/.4)),angle)

    def burst(self,p,b,x,y,r,gone,left):
        k = left*(1-gone)
        flare(p,x,y,1.5*r,RED,k)
        for side in (-1,1):
            a = b['phase']+gone*3
            pt = x+side*r*gone*cos(a),y-r*gone*(.9+.3*sin(a))
            wings(p,pt,.42*r,self.t+side,k,side*38)

    def rects(self):
        yield from super().rects()
        yield around(self.hand,31)
        if self.power:yield span(*self.beam(),22)

    def front(self,p):
        wisp(p,self.hand,25,self.t,self.charge())
        if self.power:thread(p,*self.beam(),self.t,self.power)


# One continuous stroke round the diadem, then the central red jewel.
CROWN = [(.5,.79),(.36,.55),(.17,.52),(.05,.71),(.04,.07),(.15,.28),(.36,.32),
         (.5,.47),(.64,.32),(.85,.28),(.96,.07),(.95,.71),(.83,.52),(.64,.55),
         (.43,.52),(.5,.62),(.57,.52)]
LINES = [(i,(i+1)%14) for i in range(14)]+[(7,14),(14,15),(15,16),(16,7)]


class Diadem(Stars):
    def prepare(self):
        self.picture = Picture(self,1.5,(CROWN,LINES))
        self.done = self.picture.done
        self.life = self.done+3.4

    def action(self,pose):
        z,t = self.picture,self.t
        if t<z.thrown+.42:
            k = smooth((t-.86)/.73)
            return self.actor.frame('channel',k*(6+1.15*cos(10*pi*(t-z.thrown)))),3*k*sin(t*4)
        if t<self.done:return self.actor.aim_at(z.pen(t)),pose.tilt*.42
        age = t-self.done
        if age<.4:return self.actor.lower(age/.4),0.
        return self.actor.frame('ward',18*smooth((age-.4)/2.7)),0.

    def rects(self):
        yield from super().rects()
        yield around(self.hand,24)
        if self.beam():yield span(self.hand,self.picture.pen(self.t),24)
        if self.t>self.done:yield around(self.picture.points[15],53)

    def paint(self,p):
        z = self.picture
        k = fade(self.t,self.life,.8,1.2)
        self.sky(p,z,k)
        if self.t>self.done:
            wisp(p,z.points[15],44,self.t,k*smooth((self.t-self.done)/.4))

    def front(self,p):
        if self.beam():thread(p,self.hand,self.picture.pen(self.t),self.t,self.beam())
        wisp(p,self.hand,18,self.t,self.on())


class Charms(Planes):
    def prepare(self):
        super().prepare()
        for i,b in enumerate(self.rows):b['hue'] = (RED,ROSE,'#ffab86')[i%3]

    def action(self,pose):
        for b in self.rows:
            age = self.t-b['born']
            if age>.24:continue
            k = smooth((age+.48)/.48)
            follow = clamp(age/.24)
            pose.y -= 10*sin(pi*k)
            if b['side']<0:
                return self.actor.frame('channel',10*k+8*follow),6*sin(pi*k)
            return self.actor.frame('bolt',10*k+6*follow),-8*sin(pi*k)
        age = self.t-self.rows[-1]['born']-.24
        return self.actor.frame('ward',18*clamp(age/4.2)),3*sin(age*3)

    def rects(self):
        yield from super().rects()
        for *_,trail in self.flying():
            if len(trail)>5:yield around(trail[5],22)

    def paint(self,p):
        for b,x,y,angle,trail in self.flying():
            if len(trail)>5:
                wings(p,trail[5],9,self.t+b['born'],.92,angle+90)
            self.plane(p,b,x,y,angle,trail)

    def front(self,p):
        if b:=self.holding():
            u = smooth((self.t-b['born']+.3)/.3)
            hexagon(p,self.hand,31-14*u,3*self.t,u)
        super().front(p)


class Weave(Ribbon):
    def end(self):
        return mix(self.hand,self.goal,.97)

    def action(self,pose):
        if self.t<1.26:return self.actor.frame('channel',4*smooth((self.t-.86)/.4)),0.
        if self.t>self.life-.5:return self.actor.lower(1-2*(self.life-self.t)),0.
        return self.actor.aim_at(self.goal,1.3*sin(5*self.t)),clamp(self.speed[0]*.017,-9,9)

    def rects(self):
        yield from super().rects()
        if self.tip:yield span(self.hand,self.tip,32)

    def paint(self,p):
        k = fade(self.t,self.life)
        last = beat = None
        for at,x,y in self.path:
            u = clamp(1-(self.t-at)/self.LAG)
            pts = [(x+side*9*u*cos(11*at),y+side*9*u*sin(11*at)) for side in (-1,0,1)]
            if last:
                line(p,*last[1],x,y,ink(RED,.26*u*k),14*u+.2)
                for a,b,c in zip(last,pts,(ROSE,LIGHT,RED)):
                    line(p,*a,*b,ink(c,k*u),.6+1.72*u)
            if int(4*at)!=beat:
                beat = int(4*at)
                wings(p,(x,y),8*u,self.t+at,k*u,33*cos(at*4))
            last = pts

    def front(self,p):
        if self.tip:
            thread(p,self.hand,self.tip,self.t,self.on())
            wisp(p,self.tip,25,self.t,self.on())


GAMES = dict(bubbles=Metamorphosis,stars=Diadem,planes=Charms,ribbon=Weave)
