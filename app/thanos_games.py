"""The Power, Mind and Reality Stones, then a ribbon woven from all six colours."""
from math import cos, sin, pi, hypot, dist
from motion import clamp, smooth
from screen_play import Bubbles, Picture, Planes, Ribbon, Stars, fade, ink
from suit_fx import burst, flare, line, ring
from airborne import around, span, mix
from thanos_fx import POWER, MIND, REALITY, SOUL, TIME, SPACE, STONES, stone, stream, facet


def reach(actor,t):
    """Unfold the elbow between the landing and the first sweep."""
    return actor.frame('reach',6*smooth((t-.85)/.32)),0.


class Power(Bubbles):
    colour = POWER

    def prepare(self):
        super().prepare()
        self.origin = None

    def choose(self):
        # Reserve the final wave for one snap. Touching a bubble still pops it first.
        return super().choose() if self.t<self.sweep-1.55 else None

    def action(self,pose):
        t = self.t
        if t<1.17:return reach(self.actor,t)
        beat = t-self.sweep
        if beat>.7:
            return self.actor.frame('draw',3*sin(pi*(beat-.7)/2.65)**2),0.
        if beat>=-.55:
            pose.y -= 11*sin(pi*clamp((beat+.55)/1.25))
            return self.actor.frame('snap',16*(beat+.55)/1.25),0.
        wind = 1-self.charge()
        recoil = self.recoil/(15*self.k)
        if beat>-1.12:
            return self.actor.retract((beat+1.12)/.57),0.
        return self.actor.aim_at(self.aim,self.side*(wind-2.8*recoil)),self.side*(5*recoil-3*wind)

    def follow(self,dt):
        super().follow(dt)
        if self.t<self.sweep+.2:return
        if not self.origin:
            self.origin = self.hand
            self.actor.pulse()
        for b in self.rows:
            if b['popped'] is None and dist(self.origin,self.place(b)[:2])<=self.radius():
                b['popped'] = self.t
                self.count += 1
        if self.count==len(self.rows) and self.over is None:
            self.over = self.t
            self.life = self.t+2.6

    def radius(self):
        return max(self.right-self.left,self.bottom-self.top)*(self.t-self.sweep-.2)*1.4

    def burst(self,p,b,x,y,r,gone,left):
        # Flakes drift upwards like ash, with a small glowing edge.
        k = left*(1-gone)
        ring(p,x,y,r*(1+.38*gone),ink(POWER,k*k),2.5*k+.2)
        for n in range(17):
            a = b['phase']+n*2.4
            d = r*(.62+.73*gone+.19*sin(n*3))
            u,v = x+d*cos(a),y+d*sin(a)-r*.55*gone*gone
            s = (2.6+sin(n*5))*(1-.6*gone)
            facet(p,[(u-s,v),(u+s,v-s),(u+s*.6,v+s)],ink((POWER,'#f4dcff',b['hue'])[n%3],k))

    def wave(self):
        return self.origin and self.over is None

    def rects(self):
        yield from super().rects()
        if self.wave():
            yield around(self.origin,self.radius()+10)

    def front(self,p):
        super().front(p)
        if self.power:
            stream(p,*self.beam(),self.t,POWER,self.power,self.k)
        if self.wave():
            r = self.radius()
            for w,alpha in ((14,.14),(3,.68),(1.,.96)):
                ring(p,*self.origin,r,ink(POWER if w>1 else '#f5e3ff',alpha),w)


# A left gauntlet, from its flared cuff to the four knuckles and folded thumb.
FIST = [(.24,.97),(.3,.65),(.19,.43),(.19,.14),(.32,.14),(.32,.05),(.46,.05),(.46,.01),
        (.61,.01),(.61,.07),(.75,.07),(.75,.34),(.84,.22),(.94,.3),(.84,.53),(.69,.66),(.76,.97),
        (.25,.27),(.39,.23),(.54,.21),(.68,.24),(.80,.43),(.48,.46)]
OUTLINE = [(i,(i+1)%17) for i in range(17)]
JEWELS = (SOUL,REALITY,SPACE,POWER,TIME,MIND)


class Constellation(Stars):
    colour = MIND

    def prepare(self):
        lines = OUTLINE+[(1,15),(2,17),(17,18),(18,19),(19,20),(20,11),(11,21),(21,22),(22,2)]
        self.picture = Picture(self,1.5,(FIST,lines))
        self.done = self.picture.done
        self.life = self.done+3.4

    def action(self,pose):
        t,z = self.t,self.picture
        if t<z.thrown+.28:
            # Draw up the stars, opening the hand slightly for each individual release.
            at = min(z.throws,key=lambda u:abs(t-u))
            flick = 1-smooth(abs(t-at)/.1)
            lift = smooth((t-.85)/.7)*smooth((z.thrown+.28-t)/.3)
            pose.y -= 9*sin(3*t)
            return self.actor.frame('draw',lift*(4.7+1.1*sin(3*t)+flick)),-4*lift
        if t<z.thrown+.75:
            return self.actor.frame('reach',6*smooth((t-z.thrown-.28)/.47)),0.
        if t<self.done:
            return self.actor.aim_at(z.pen(t)),pose.tilt*.4
        u = t-self.done
        if u<.6:return self.actor.retract(u/.6),0.
        return self.actor.frame('snap',16*smooth((u-.6)/1.45)),0.

    def paint(self,p):
        z = self.picture
        alpha = fade(self.t,self.life,.8,1.2)
        self.sky(p,z,alpha)
        for i,colour in enumerate(JEWELS,17):
            u = smooth((self.t-z.throws[i]-.5)/.27)
            if not u:continue
            p.save()
            p.setOpacity(alpha*u)
            r = 9+3*z.warm[i]+sin(4*self.t+i)
            stone(p,*z.points[i],r,colour)
            p.restore()

    def front(self,p):
        if self.beam():stream(p,self.hand,self.picture.pen(self.t),self.t,MIND,self.beam(),.8)
        if self.t<self.picture.thrown+.18:
            flare(p,*self.hand,17,MIND,self.on()*(.67+.27*cos(10*pi*self.t)))


class Reality(Planes):
    colour = REALITY

    def prepare(self):
        super().prepare()
        for i,b in enumerate(self.rows):
            b['hue'] = ('#ff616b','#ffd197','#ff94a9')[i%3]

    def action(self,pose):
        b = next((r for r in self.rows if self.t<r['born']+.24),None)
        if b:
            beat = self.t-b['born']
            # A forehand and a backhand share their start and recovery poses.
            u = 10*smooth((beat+.48)/.48)+6*clamp(beat/.24)
            side = b['side']
            pose.x += side*9*sin(pi*u/16)
            return self.actor.frame('cast' if side>0 else 'cross',u),-side*5*sin(pi*u/8)
        t = self.t-self.rows[-1]['born']-.24
        # Guide the last planes through their loops, then close the fist.
        if t<.36:return self.actor.frame('reach',6*smooth(t/.36)),0.
        if self.t>self.life-.62:return self.actor.retract(1-(self.life-self.t)/.62),0.
        return self.actor.aim_at(self.gaze(),3*sin(t*4)),4*sin(t*3)

    def gaze(self):
        last = self.rows[-1]
        if last['sent']:return self.course(last,min(self.t,last['born']+last['long']))
        return super().gaze()

    def paint(self,p):
        for plane in self.flying():
            b,x,y,angle,trail = plane
            age = self.t-b['born']
            if age<.75:
                # The red wake curls out of the launch point before the plane coasts.
                k = 1-smooth(age/.75)
                stream(p,b['sent'],(x,y),self.t,REALITY,k,.84)
                burst(p,*b['sent'],age,REALITY,34,12,.44)
            self.plane(p,*plane)

    def front(self,p):
        # The Reality Stone folds loose red facets into a paper plane at the hand.
        for b in self.rows:
            age = self.t-b['born']
            if not -.44<age<.24:continue
            u = smooth((age+.44)/.38)
            alpha = sin(pi*(age+.44)/.68)
            x,y = self.hand if not b['sent'] else b['sent']
            flare(p,x,y,25,REALITY,alpha)
            for j in range(9):
                a = j*2.4+self.t*8
                r = 11+29*(1-u)+35*max(age,0)
                dx,dy = r*cos(a),r*sin(a)*.72
                facet(p,[(x+dx,y+dy),(x+.77*dx-3,y+.77*dy),(x+dx+3,y+dy-3)],ink(REALITY,alpha))
        super().front(p)

    def rects(self):
        yield from super().rects()
        for b in self.rows:
            if b['sent'] and self.t-b['born']<.75:
                yield around(b['sent'],53)
                x,y = self.course(b,self.t)
                a,c = b['dodge'][:2]
                yield span(b['sent'],(x+a,y+c),10)


class Infinity(Ribbon):
    colour = SOUL
    phase = 0.

    def action(self,pose):
        if self.t<1.17:return reach(self.actor,self.t)
        if self.t>self.life-.6:return self.actor.retract(1-(self.life-self.t)/.6),0.
        self.colour = STONES[int(self.t*1.5)%6]
        return self.actor.aim_at(self.goal,1.2*cos(self.t*3)),clamp(self.speed[0]*.017,-8,8)

    def end(self):
        return mix(self.hand,self.goal,.94)

    def paint(self,p):
        k = fade(self.t,self.life,.5,.85)
        previous = None
        for n,(at,x,y) in enumerate(self.path):
            age = clamp(1-(self.t-at)/self.LAG)
            # Sample the tangent across several ticks so fast corners stay round.
            _,a,b = self.path[max(0,n-2)]
            _,c,d = self.path[min(n+2,len(self.path)-1)]
            length = hypot(c-a,d-b) or 1.
            strands = []
            for j,colour in enumerate(STONES):
                r = age*13*sin(j*pi/3+at*9)/length
                point = x+(d-b)*r,y-(c-a)*r
                if previous:
                    line(p,*previous[j],*point,ink(colour,k*age),max(.55,2.35*age))
                strands.append(point)
            previous = strands
        if self.tip:line(p,*self.tip,*self.end(),ink('#fff4d8',k),1.5)

    def rects(self):
        yield from super().rects()
        if self.tip:yield around(self.tip,30)

    def front(self,p):
        if not self.tip:return
        k = self.on()
        stream(p,self.hand,self.end(),self.t,self.colour,k,.78)
        p.save()
        p.setOpacity(k)
        for j,colour in enumerate(STONES):
            a = self.t*3+j*pi/3
            stone(p,self.tip[0]+14*cos(a),self.tip[1]+14*sin(a),3.6,colour)
        p.restore()


GAMES = dict(bubbles=Power,stars=Constellation,planes=Reality,ribbon=Infinity)
