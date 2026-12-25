"""Heat vision, a constellation, freeze breath and a high-speed ribbon."""
from math import atan2, cos, degrees, dist, pi, sin
from airborne import around, mix, span
from motion import clamp, smooth
from bubble_finale import Finale
from screen_play import Picture, Planes, Ribbon, Stars, fade, ink
from suit_fx import flare, line, ring
from superman import BLUE, GOLD, RED, shock, solar


class HeatVision(Finale):
    CHARGE = .31
    REACH = .09

    accent = BLUE
    station = (.5,.8)
    clap = 2.95

    def arrange(self):
        self.origin = None
        for b in self.last:
            x,_,_ = self.place(b)
            # The breath travels left to right, including across a second screen.
            b['ice'] = .82+1.32*(x-self.left)/(self.right-self.left)

    def action(self,pose):
        u = self.beat
        if u>=0:
            if u<.36:return self.actor.lower(u/.36),0.
            if u<2.14:
                turn = smooth((u-.36)/1.78)
                return self.actor.frame('channel',18*turn),11*sin(2*pi*turn)
            pose.y -= 34*sin(pi*clamp((u-2.14)/1.65))
            index = 12*smooth((u-2.14)/.81)+6*smooth((u-self.clap)/1.03)
            return self.actor.frame('ward',index),0.
        if self.t<1.32:return self.actor.frame('channel',15*smooth((self.t-.86)/.46)),0.
        kick = self.charge()-self.recoil/(6*self.k)
        return self.actor.aim_at(self.aim),self.side*4*kick

    def advance(self):
        if self.beat>=self.clap and not self.origin:
            self.origin = mix(self.hand,self.actor.socket('other'),.5)

    def radius(self):
        return self.farthest(self.origin)*max(0.,self.beat-self.clap)/.94

    def reached(self,b):
        return self.origin and dist(self.origin,self.place(b)[:2])<=self.radius()

    def breath(self,p,mouth,goal,f,k):
        # A tapering cloud and flakes carried along the same air current.
        a = atan2(goal[1]-mouth[1],goal[0]-mouth[0])
        dx,dy = -sin(a),cos(a)
        def gust(v,n):
            x,y = mix(mouth,goal,v)
            drift = (5+29*v)*sin(pi*v)**.6*sin(v*9-self.t*8+n*1.4)
            return x+dx*drift,y+dy*drift
        for n in range(4):
            last = mouth
            for i in range(1,15):
                v = i*f/14
                pt = gust(v,n)
                if n==0:flare(p,*pt,13+33*v,BLUE,.27*k)
                line(p,*last,*pt,ink('#c5efff',.4*k),1.3+n*.87)
                last = pt
            for offset in (0,.5):
                v = f*((self.t*1.91+.16*n+offset)%1)
                line(p,*gust(v,n),*gust(min(f,v+.013),n),ink('#ffffff',.9*k),2.4)
        flare(p,*last,32,BLUE,k)

    def finale(self,p,k):
        mouth = self.actor.socket('mouth')
        for b in self.last:
            if b['popped'] is not None:continue
            x,y,_ = self.place(b)
            age = self.beat-b['ice']
            if -.44<age<.17:
                self.breath(p,mouth,(x,y),smooth(1+age/.44),k*smooth(1-age/.17))
            if age<0:continue
            # Six arms grow out of the ice before the pressure front reaches it.
            r = b['size']*smooth(age/.24)
            flare(p,x,y,1.57*r,BLUE,.6)
            for i in range(6):
                a = i*pi/3+b['phase']
                dx,dy = r*cos(a),r*sin(a)
                line(p,x,y,x+dx,y+dy,'#ddfbff',1.6)
                for d in (-1,1):
                    line(p,x+.51*dx,y+.51*dy,x+.72*dx-d*.23*dy,y+.72*dy+d*.23*dx,'#c3f4ff',1.5)
        if self.origin:
            shock(p,self.origin,self.radius(),k)
            flare(p,*self.origin,133,BLUE,1-smooth((self.beat-self.clap)/.46))
        elif self.beat>2.14:
            for hand in (self.hand,self.actor.socket('other')):
                flare(p,*hand,30,GOLD,smooth((self.beat-2.14)/.75))

    def beam_origin(self):
        return mix(*self.eyes(),.5)

    def eyes(self):
        return self.actor.socket('eye'),self.actor.socket('eye2')

    def rects(self):
        yield from super().rects()
        if self.charge():
            for eye in self.eyes():
                yield span(eye,self.end,24) if self.power else around(eye,24)

    def front(self,p):
        k = self.charge()
        if not k:return
        reach = self.beam_reach()
        for eye in self.eyes():
            flare(p,*eye,16,RED,k)
            flare(p,*eye,5,'#fff0bf',k)
            if not self.power:continue
            tip = mix(eye,self.end,reach)
            for width,c,a in ((9,RED,.22),(3.8,RED,.95),(1.35,'#fff4c6',1)):
                line(p,*eye,*tip,ink(c,a*self.power),width)
            flare(p,*tip,19,GOLD,self.power)

    def burst(self,p,b,x,y,r,gone,left):
        k = left*(1-gone)
        if 'ice' in b and b['popped']>=self.sweep+b['ice']:
            for n in range(14):
                a = n*2.4+b['phase']
                d = r*(.65+1.94*gone)*(.74+.26*sin(n))
                ax,ay = x+d*cos(a),y+d*sin(a)+39*gone**2
                line(p,ax,ay,ax+9*cos(a+gone),ay+9*sin(a+gone),ink('#d4f9ff',k),3)
            flare(p,x,y,1.69*r,BLUE,k)
            return
        ring(p,x,y,r*(1+gone*.67),ink(RED,k),2)
        for j in range(10):
            a = b['phase']+j*pi/5
            d = r*(.7+gone*1.18)
            flare(p,x+d*cos(a),y+d*sin(a),7,GOLD,k)
        flare(p,x,y,r*.94,RED,k)


# Draw the shield perimeter, then the S in one stroke.
POINTS = [(.04,.31),(.2,.12),(.8,.12),(.96,.31),(.5,.9),
          (.74,.3),(.63,.23),(.38,.23),(.29,.32),(.4,.42),(.63,.44),(.7,.51),(.51,.68),(.38,.59)]
LINES = [(i,(i+1)%5) for i in range(5)]+[(i,i+1) for i in range(5,len(POINTS)-1)]


class HouseOfEl(Stars):
    def prepare(self):
        self.picture = Picture(self,1.5,(POINTS,LINES))
        self.done = self.picture.done
        self.life = self.done+3.6

    def action(self,pose):
        z = self.picture
        if self.t<z.thrown+.48:
            beat = sin((self.t-z.thrown)*pi*10)
            return self.actor.frame('channel',(14+beat)*smooth((self.t-.86)/.78)),3*beat
        if self.t<self.done:return self.actor.aim_at(z.pen(self.t)),pose.tilt*.5
        u = self.t-self.done
        if u<.5:return self.actor.lower(2*u),0.
        return self.actor.frame('ward',18*smooth((u-.5)/2.88)),0.

    def rects(self):
        yield from super().rects()
        yield around(self.hand,29)
        if self.beam():yield span(self.hand,self.picture.pen(self.t),28)
        if self.t>self.done:
            for a,b in LINES:yield span(self.picture.points[a],self.picture.points[b],19)

    def paint(self,p):
        self.sky(p,self.picture,fade(self.t,self.life,.8,1.2))
        k = smooth((self.t-self.done)/.48)*smooth((self.life-self.t)/1.2)
        if not k:return
        for i,(a,b) in enumerate(LINES):
            x,y = self.picture.points[a],self.picture.points[b]
            line(p,*x,*y,ink(RED,.48*k),14)
            line(p,*x,*y,ink(GOLD if i<5 else RED,k),3 if i<5 else 6)

    def front(self,p):
        if k:=self.beam():
            at = self.picture.pen(self.t)
            line(p,*self.hand,*at,ink(GOLD,k),2)
            solar(p,at,14,self.t,k)
        flare(p,*self.hand,23,GOLD,self.on())


class ArcticGust(Planes):
    def prepare(self):
        super().prepare()
        # Each release has time for a wind-up, a breath and a recovery.
        for i,b in enumerate(self.rows):b['born'] = 2+i*1.12
        self.life = self.rows[-1]['born']+4.6+1.2*(self.many-1)

    def action(self,pose):
        for b in self.rows:
            age = self.t-b['born']
            if age>.73:continue
            if age<-.39:return self.actor.hover(self.t),0.
            f = smooth((age+.39)/.48)*smooth((.73-age)/.4)
            pose.y -= 9*f
            if b['side']<0:
                # The arm sweeps across his chest as he aims over the opposite shoulder.
                return self.actor.frame('sweep',12-7*f),-8*f
            return self.actor.frame('bolt',16*(age+.39)/1.12),8*f
        return self.actor.hover(self.t),2*sin(self.t*3)

    def course(self,b,t):
        x,y = super().course(b,t)
        age = t-b['born']
        push = smooth((age-.08)/.52)*smooth((b['long']-age)/1.2)
        return x+b['side']*91*push,y-43*push

    def gusts(self):
        for b,x,y,_,_ in self.flying():
            age = self.t-b['born']
            k = smooth((age-.06)/.15)*smooth((.61-age)/.22)
            if k:yield self.actor.socket('mouth'),(x,y),k

    def rects(self):
        yield from super().rects()
        for a,b,k in self.gusts():yield span(a,b,38)

    def front(self,p):
        super().front(p)
        for a,b,k in self.gusts():
            p.save()
            p.translate(*a)
            dx,dy = b[0]-a[0],b[1]-a[1]
            p.rotate(degrees(atan2(dy,dx)))
            length = (dx*dx+dy*dy)**.5
            for j in range(-2,3):
                x = y = 0
                for i in range(1,13):
                    f = i/12
                    u = f*length
                    v = f*(7*j+5*sin(12*f-13*self.t+j))
                    line(p,x,y,u,v,ink(BLUE,.26*k),4)
                    line(p,x,y,u,v,ink('#eafcff',.84*k),1)
                    x,y = u,v
                f = (self.t*3+.39*j)%1
                flare(p,f*length,11*j*f,7,'#f6ffff',k)
            p.restore()


class Slipstream(Ribbon):
    """Track the pointer with a leading fist and leave three strands in the wake."""
    def end(self):
        return self.goal

    def action(self,pose):
        return self.actor.hover(self.t),0.

    def bank(self,actor):
        vx,vy = actor.place.speed
        angle = degrees(atan2(vx,max(75,214-vy*.43)))
        power = smooth(abs(angle)/68)*smooth((self.t-.86)/.39)*smooth((self.life-self.t)/.56)
        if power>.01:actor.soar(actor.center,angle,power)

    def rects(self):
        yield from super().rects()
        if self.tip:yield span(self.hand,self.tip,30)

    def paint(self,p):
        k = fade(self.t,self.life,.5,.94)
        for (at,x,y),(_,u,v) in zip(self.path,self.path[1:]):
            age = clamp(1-(self.t-at)/self.LAG)
            a = atan2(v-y,u-x)
            for j,col in enumerate((RED,GOLD,BLUE)):
                r = (j-1)*7*age
                dx,dy = r*sin(a),-r*cos(a)
                for width,opacity in ((10,.23),(3.4,1)):
                    line(p,x+dx,y+dy,u+dx,v+dy,ink(col,k*age*opacity),width*age+.1)

    def front(self,p):
        if self.tip:
            k = self.on()
            line(p,*self.hand,*self.tip,ink(GOLD,.71*k),1.5)
            solar(p,self.tip,17,self.t,k)


GAMES = dict(bubbles=HeatVision,stars=HouseOfEl,planes=ArcticGust,ribbon=Slipstream)
