"""Four field games driven by Mjolnir and Stormbreaker. A throw follows the same clock on every display."""
from collections import deque
from math import atan2, degrees, dist, hypot, pi, sin
from PySide6.QtCore import QRectF, Qt
from airborne import around, mix, span
from motion import clamp, smooth
from screen_play import Bubbles, Picture, Planes, Ribbon, Stars, fade, ink
from suit_fx import flare, line, ring
from thunder import GOLD, HOT, ICE, SKY, bolt, flash, impact, lightning, sky, storm


class ChainLightning(Bubbles):
    """Land, charge Stormbreaker and let each struck bubble light the next pair."""
    CHARGE = .36
    REACH = .095

    def prepare(self):
        super().prepare()
        self.release = self.sweep+2.72
        self.arcs = []
        for b in self.rows:
            x,y = b['spot']
            b['screen'] = next(q for q in self.screens if q[0]<=x<=q[0]+q[2] and q[1]<=y<=q[1]+q[3])

    def place(self,b,t=None):
        # A late target should still be visible when the chain reaches it.
        x,y,age = super().place(b,t)
        left,top,w,h = b['screen']
        def reflect(v,start,length):
            margin = b['size']+8
            span = max(1.,length-2*margin)
            return start+margin+span-abs((v-start-margin)%(2*span)-span)
        return reflect(x,left,w),reflect(y,top,h),age

    def choose(self):
        # Finish the last aimed shot before bringing the axe overhead.
        if self.t<self.sweep-.65:return super().choose()

    def steer(self,dt):
        if self.t<self.sweep:return super().steer(dt)
        self.shot = None
        self.power = self.recoil = 0.
        f = smooth((self.t-self.sweep)/1.28)
        self.body = mix(self.course(),(.5*self.w,self.h-60),f)

    def action(self,pose):
        if self.t>=self.sweep:
            from thor import touchdown
            u = self.t-self.sweep
            if u<.28:return self.actor.lower(u/.28),0.
            if u<1.38:return touchdown(self.actor.body.c.parts,1,(u-.28)/1.1),0.
            i = 9*smooth((u-1.38)/.79)+5*smooth((self.t-self.release+.33)/.33)
            if self.over:i += 4*smooth((self.t-self.over)/1.2)
            return self.actor.frame('ward',i),0.
        if self.t<1.49:return self.actor.frame('ward',9*smooth((self.t-.86)/.63)),0.
        return self.actor.aim_at(self.aim),self.side*(4*self.charge()-self.recoil/self.k*.37)

    def surge(self):
        k = smooth((self.t-self.sweep-1.24)/.94)
        return k*smooth((self.over+1.12-self.t)/1.12) if self.over else k

    def power_up(self):
        if self.t>self.sweep+1.02:
            self.actor.plant(self.h-6,weight=smooth((self.t-self.sweep-1.02)/.36))
        self.actor.charge = .19+.81*max(self.charge(),self.surge())

    def fork(self):
        """Schedule a tree of strikes. Each hop starts after its parent has burst."""
        remaining = self.targets()
        queue = deque([(None,self.t)])
        while remaining:
            source,at = queue.popleft()
            start = self.beam_origin() if source is None else self.place(source,at)[:2]
            for i in range(min(len(remaining),3 if source is None else 2)):
                launch = at+.075*i
                def distance(b):return dist(start,self.place(b,launch)[:2])
                target = min(remaining,key=distance)
                remaining.remove(target)
                hit = launch+.18+min(.33,distance(target)/1750)
                self.arcs.append((source,target,launch,hit))
                queue.append((target,hit+.06))

    def follow(self,dt):
        super().follow(dt)  # The pointer may beat a bolt to its target.
        if self.t<self.release or self.over:return
        if not self.arcs:self.fork()
        for source,b,_,hit in self.arcs:
            if b['popped'] is None and self.t>=hit:
                b['popped'] = self.t
                self.count += 1
                if source is None:self.shots.append((self.beam_origin(),self.place(b)[:2]))
        if self.count==len(self.rows):
            self.over = self.t
            self.life = self.t+2.6
            self.actor.project()

    def beam_origin(self):
        return self.actor.blade()

    def rects(self):
        if self.surge():
            for screen in self.screens:yield QRectF(*screen)
        yield from super().rects()
        yield around(self.beam_origin(),44)
        if self.power:yield span(*self.beam(),47)

    def paint(self,p):
        if k:=self.surge():
            for x,y,w,h in self.screens:
                p.save()
                p.translate(x,y)
                p.setClipRect(QRectF(0,0,w,h),Qt.IntersectClip)
                sky(p,w,h,self.t,k)
                p.restore()
            age = self.t-self.release
            storm(p,self.w,self.h,self.beam_origin(),self.t,k*(1-.88*smooth(age/.28)))
            lightning(p,self.actor.head(),self.beam_origin(),self.t,.78*k)
            if 0<=age<1:impact(p,self.w,self.h,(self.body[0],self.h-6),self.t,age)
        super().paint(p)

    def front(self,p):
        if k:=self.surge():
            for source,b,start,hit in self.arcs:
                if not start<=self.t<hit+.39:continue
                if b['popped'] is not None and b['popped']<hit:continue
                a = self.beam_origin() if source is None else self.place(source,source['popped'])[:2]
                end = self.place(b,b['popped'])[:2]
                tip = mix(a,end,smooth((self.t-start)/(hit-start)))
                strength = k*smooth((hit+.39-self.t)/.39)
                bolt(p,a,tip,self.t+start,strength,1.34 if source is None else .96)
                flare(p,*tip,25,HOT,strength)
        if k:=self.charge():flash(p,self.beam_origin(),24,self.t,k)
        if self.power:
            a,b = self.beam()
            lightning(p,a,b,self.t,self.power,1.18)
            flare(p,*b,26,HOT,self.power)

    def burst(self,p,b,x,y,r,gone,left):
        k = left*(1-gone)
        ring(p,x,y,r*(1+gone*.6),ink(ICE,k),1.7)
        flash(p,(x,y),1.56*r,self.t,k)


# The striking face, neck and wrapped haft of the hammer.
POINTS = [(.09,.21),(.17,.13),(.83,.13),(.91,.21),(.91,.41),(.83,.49),(.17,.49),(.09,.41),
          (.43,.49),(.43,.88),(.57,.88),(.57,.49),(.5,.21),(.4,.36),(.6,.36)]
LINES = [(i,(i+1)%8) for i in range(8)]+[(8,9),(9,10),(10,11),(12,13),(13,14),(14,12)]


class RuneSmith(Stars):
    def prepare(self):
        self.picture = Picture(self,1.5,(POINTS,LINES))
        self.done = self.picture.done
        self.life = self.done+3.7

    def action(self,pose):
        z = self.picture
        if self.t<z.thrown+.45:
            beat = sin(pi*10*(self.t-z.thrown))
            return self.actor.frame('channel',(14+beat)*smooth((self.t-.86)/.8)),4*beat
        if self.t<self.done:return self.actor.aim_at(z.pen(self.t)),pose.tilt*.43
        return self.actor.frame('ward',18*smooth((self.t-self.done)/3.19)),0.

    def power_up(self):
        self.actor.charge = .24+.74*max(self.beam(),smooth((self.t-self.done)/.7)*self.on())

    def reveal(self):
        return smooth((self.t-self.done)/.58)*smooth((self.life-self.t)/1.22)

    def rects(self):
        if self.reveal():yield QRectF(0,0,self.w,self.h)
        yield from super().rects()
        yield around(self.hand,36)
        if self.beam():
            yield span(self.actor.head(),self.hand,48)
            yield span(self.hand,self.picture.pen(self.t),48)
        if self.t>self.done:
            for a,b in LINES:yield span(self.picture.points[a],self.picture.points[b],45)

    def paint(self,p):
        k = self.reveal()
        if k:
            sky(p,self.w,self.h,self.t,k)
            storm(p,self.w,self.h,self.picture.points[12],self.t,.82*k)
        self.sky(p,self.picture,fade(self.t,self.life,.8,1.2))
        if k:
            for j,(a,b) in enumerate(LINES):
                a,b = self.picture.points[a],self.picture.points[b]
                line(p,*a,*b,ink(ICE if j<8 else GOLD,k),3.5)
                lightning(p,a,b,self.t,k*.56,.61,False)

    def front(self,p):
        if k:=self.beam():
            lightning(p,self.actor.head(),self.hand,self.t,k*.63,.63,False)
            lightning(p,self.hand,self.picture.pen(self.t),self.t,k,.82)
        flare(p,*self.hand,21,ICE,self.on())


class Gale(Planes):
    """Spin the hammer to accelerate each launch, keeping the player's dodge intact."""
    def prepare(self):
        super().prepare()
        for i,b in enumerate(self.rows):b['born'] = 2+i*1.04
        self.life = self.rows[-1]['born']+4.6+1.2*(self.many-1)

    def beat(self):
        return next((self.t-b['born'] for b in self.rows if self.t-b['born']<.53),None)

    def action(self,pose):
        age = self.beat()
        if age is None:return self.actor.hover(self.t),0.
        f = clamp((age+.51)/1.04)
        pose.y -= 11*sin(pi*f)
        if age<-.51:return self.actor.hover(self.t),0.
        if f<.13 or f>.87:
            key = self.actor.frame('rise',6*smooth(min(f,1-f)/.13))
        else:
            key = self.actor.frame('bolt',1+int(30*(f-.13)/.74)%15)
        return key,-9*sin(2*pi*f)

    def power_up(self):
        age = self.beat()
        if age is None:return
        f = clamp((age+.51)/1.04)
        self.actor.charge = .24+.73*sin(pi*f)

    def course(self,b,t):
        x,y = super().course(b,t)
        age = t-b['born']
        thrust = smooth(age/.61)*smooth((b['long']-age)/1.19)
        return x+b['side']*96*thrust,y-49*thrust+16*sin(12*age)*thrust

    def launches(self):
        for b,x,y,_,trail in self.flying():
            f = (self.t-b['born'])/.61
            if f<1:yield (x,y),sin(pi*f)

    def rects(self):
        yield from super().rects()
        yield around(self.actor.held(),68)
        for pt,k in self.launches():yield span(self.actor.head(),pt,51)

    def front(self,p):
        super().front(p)
        g = self.actor
        for i in (1,2):
            r = (4.44+i*1.37)*g.body.u*g.body.scale.v
            ring(p,*g.held(),r,ink(ICE,g.charge*.61),1.67,(self.t*840+180*i)%360,124)
        for at,k in self.launches():
            lightning(p,g.head(),at,self.t,k,.66)
            flare(p,*at,28,SKY,k)


class StormChase(Ribbon):
    """Thor flies behind the hammer, tracing the pointer's path."""
    def end(self):
        return self.actor.head()

    def prepare(self):
        super().prepare()
        self.facing = 0
        self.lift = self.phase_at = self.turn = 0.

    def action(self,pose):
        from thor import glide
        vx,vy = self.speed
        dt = self.actor.stage.dt
        speed = hypot(vx,vy)
        # Fold the near arm and drop the legs before changing which shoulder
        # faces the viewer. A little hysteresis keeps a vertical chase steady.
        side = self.facing or (1 if vx>=0 else -1)
        reverse = side*vx<-95
        if not self.lift and (reverse or not self.facing):
            self.facing = 1 if vx>=0 else -1
            reverse = False
        target = 0 if reverse or speed<45 or self.life-self.t<.59 else 1
        self.lift += clamp(target-self.lift,-4*dt,4*dt)
        if self.lift==1:
            self.phase_at = (self.phase_at+dt*(15+min(15,speed/32)))%16
        elif not target:self.phase_at = 0.
        key = glide(self.actor.body.c.parts,self.facing,self.lift,self.phase_at,not target)
        goal = degrees(atan2(vx,-vy))-self.actor.lead(key)
        # Ease the roll out while the boots descend, including near-vertical turns.
        self.bank = ((goal+180)%360-180)*smooth(self.lift) if speed>45 else 0.
        return key,0.

    def power_up(self):
        g = self.actor
        delta = (self.bank-self.turn+180)%360-180
        self.turn += clamp(delta,-340*g.stage.dt,340*g.stage.dt)
        self.turn = (self.turn+180)%360-180
        g.pose(g.body.clip_frame,g.center,self.turn)
        g.drive = self.lift*smooth(hypot(*self.speed)/136)
        g.charge = .22+.78*g.drive

    def rects(self):
        yield from super().rects()
        if self.tip:
            yield span(self.actor.held(),self.end(),47)
            yield span(self.tip,self.end(),47)

    def paint(self,p):
        k = fade(self.t,self.life,.5,.94)
        for (at,x,y),(_,u,v) in zip(self.path,self.path[1:]):
            age = clamp(1-(self.t-at)/self.LAG)
            for j,col in enumerate((ICE,SKY,GOLD)):
                d = (j-1)*age*10*sin(at*17)
                line(p,x,y+d,u,v+d,ink(col,k*age*.45),8*age+.13)
                line(p,x,y+d,u,v+d,ink(HOT,k*age*.93),1.5*age+.1)

    def front(self,p):
        if self.tip:
            lightning(p,self.tip,self.end(),self.t,self.on(),.78)


GAMES = dict(bubbles=ChainLightning,stars=RuneSmith,planes=Gale,ribbon=StormChase)
