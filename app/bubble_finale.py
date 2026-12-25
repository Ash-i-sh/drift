"""Shared timing and hit detection for the last wave of superhero bubbles."""
from math import dist
from PySide6.QtCore import QRectF
from airborne import mix
from motion import clamp, smooth
from screen_play import Bubbles, ink
from suit_fx import flare


class BoundedBubbles(Bubbles):
    """Keep late targets on the display where they were born."""
    def prepare(self):
        super().prepare()
        for b in self.rows:
            x,y = b['spot']
            b['screen'] = next(q for q in self.screens if q[0]<=x<=q[0]+q[2] and q[1]<=y<=q[1]+q[3])

    def place(self,b,t=None):
        x,y,age = super().place(b,t)
        left,top,w,h = b['screen']
        def reflect(v,start,length):
            margin = b['size']+8
            span = max(1.,length-2*margin)
            return start+margin+span-abs((v-start-margin)%(2*span)-span)
        return reflect(x,left,w),reflect(y,top,h),age


class Finale(BoundedBubbles):
    """Keep ordinary shots until the final wave, then give the character the field.

    All times in the finale are relative to sweep. Capture launches after the
    performer moves, so a projectile always leaves the visible hand. The pointer
    gets first chance at a bubble, even on the frame of impact.
    """
    accent = '#abddff'
    station = (.5,.72)

    def prepare(self):
        super().prepare()
        self.last = None

    @property
    def beat(self):
        return self.t-self.sweep

    def choose(self):
        if self.beat<-.75:return super().choose()

    def steer(self,dt):
        if self.beat<0:return super().steer(dt)
        self.shot = None
        self.power = self.recoil = 0.
        x,y = self.station
        self.body = mix(self.course(),(self.w*x,self.h*y),smooth(self.beat/1.12))

    def make_room(self):
        # Look ahead to the cast. Bubbles that would be hidden by the performer
        # drift to either side as the performer moves into position.
        x,y = self.station
        for b in self.last:
            if b['screen']!=self.screens[0]:continue
            u,v,_ = self.place(b,self.sweep+2.2)
            dx = u-x*self.w
            space = min(self.w*.21,b['size']+max(72.,83*self.k))
            if dist((u,v),(x*self.w,y*self.h))<space:
                b['shift'] = (space if dx>=0 else -space)-dx

    def place(self,b,t=None):
        x,y,age = super().place(b,t)
        if 'shift' in b:
            u = (self.t if t is None else t)-self.sweep
            margin = b['size']+8
            x = clamp(x+b['shift']*smooth(u/1.12),margin,self.w-margin)
        return x,y,age

    def arrange(self):
        """Plan the remaining targets once, including those on other displays."""

    def advance(self):
        """Capture a gesture or a launch at its cue."""

    def reached(self,b):
        return self.beat>=b['hit']

    def follow(self,dt):
        super().follow(dt)
        if self.beat<0 or self.over is not None:return
        if self.last is None:
            self.last = self.targets()
            if self.last:
                self.make_room()
                self.arrange()
        if self.last:
            self.advance()
            for b in self.last:
                if b['popped'] is None and self.reached(b):
                    b['popped'] = self.t
                    self.count += 1
        if self.count==len(self.rows):
            self.over = self.t
            self.life = self.t+2.6

    def power_level(self):
        return smooth(self.beat/.86)*(smooth(1-(self.t-self.over)/1.36) if self.over else 1.)

    def farthest(self,origin):
        return max(dist(origin,(x,y)) for x in (self.left,self.right) for y in (self.top,self.bottom))

    def rects(self):
        if self.last:
            for screen in self.screens:yield QRectF(*screen)
        yield from super().rects()

    def paint(self,p):
        if self.last and (k:=self.power_level()):
            p.save()
            for x,y,w,h in self.screens:
                p.fillRect(QRectF(x,y,w,h),ink('#061023',.32*k))
                flare(p,x+w*.5,y+h*.5,min(h,.7*w),self.accent,.16*k)
            self.finale(p,k)
            p.restore()
        super().paint(p)
