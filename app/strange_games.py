"""Magic from the hands, with one field and one clock over all the displays."""
from math import atan2, cos, degrees, pi, sin
from airborne import around, mix, span
from motion import clamp, smooth
from portal_fx import AMBER, CORE, compass, crossing, gate, gate_box, strand
from bubble_finale import Finale
from screen_play import Picture, Planes, Ribbon, Stars, fade, ink
from suit_fx import flare, line, ring


class Refraction(Finale):
    """Bend the shot through paired openings. The pointer can still beat the shot."""
    CHARGE = .34
    REACH = .10

    accent = AMBER
    station = (.5,.63)

    def arrange(self):
        # Trace a circle. A separate sling ring opens beneath each bubble in turn.
        def angle(b):
            x,y,_ = self.place(b)
            return atan2(y-self.h*.5,x-self.w*.5)
        self.last.sort(key=angle)
        for i,b in enumerate(self.last):b['hit'] = 1.93+1.71*i/len(self.last)

    def action(self,pose):
        u = self.beat
        if u>=0:
            if u<.34:return self.actor.lower(u/.34),0.
            self.actor.power = self.power_level()
            spin = smooth((u-.34)/2.6)
            pose.y -= 32*sin(spin*pi)
            return self.actor.frame('bolt',16*spin),-8*sin(2*pi*spin)
        if self.t<1.44:return self.actor.frame('channel',7*smooth((self.t-.86)/.58)),0.
        kick = self.charge()-self.recoil/(6*self.k)
        return self.actor.aim_at(self.aim,self.side*kick),self.side*4*kick

    def opening(self,b):
        x,y,age = super().place(b,b['popped'])
        _,top,_,h = b['screen']
        return x,y+min(37,top+h-y-18)

    def place(self,b,t=None):
        x,y,age = super().place(b,t)
        if 'hit' in b:
            u = (self.t if t is None else t)-self.sweep-b['hit']
            x,y = mix((x,y),self.opening(b),smooth(1+u/.52))
        return x,y,age

    def radius_of(self,b):
        if 'hit' not in b:return b['size']
        t = self.t if b['popped'] is None else b['popped']
        return b['size']*(1-.89*smooth((t-self.sweep-b['hit']+.44)/.44))

    def finale(self,p,k):
        u = self.beat
        at = self.actor.center
        compass(p,at,min(self.h*.28,175)*smooth(u/.98),self.t*.6,k*.87)
        for i,b in enumerate(self.last):
            age = u-b['hit']
            if not -1.02<age<.5:continue
            if b['popped'] and b['popped']<self.sweep+b['hit']:continue
            pt = self.opening(b)
            strength = smooth((age+1.02)/.41)*smooth(1-age/.5)
            if age<-.58:
                f = smooth((age+1.02)/.44)
                strand(p,self.hand,mix(self.hand,pt,f),self.t,.63*sin(pi*f))
            gate(p,pt,1.08*b['size']+6,self.t,strength,angle=90,width=.72,spin=1 if i%2 else -1)
            if age>=0:flare(p,*pt,54,CORE,(1-age/.5)**3)

    def mouths(self):
        x,y = self.hand
        a,b = self.end if self.power else self.aim
        dy = 48 if b<self.top+100 else -48
        return (x+41*self.side,y-14),(a,b+dy)

    def rects(self):
        yield from super().rects()
        if self.charge():
            for at in self.mouths():yield gate_box(at,22)
            yield around(self.hand,62)
            yield around(self.end if self.power else self.aim,63)

    def front(self,p):
        k = self.charge()
        if not k:return
        a,b = self.mouths()
        gate(p,a,21,self.t,k,angle=-19*self.side)
        gate(p,b,21,self.t,k,angle=90,spin=-1)
        if self.power:
            z = self.shot
            u = clamp((self.t-z['fire'])/self.REACH) if z and not z['going'] and z['hit'] is None else 1.
            strand(p,self.hand,mix(self.hand,a,clamp(u*2)),self.t,self.power)
            if u>.5:strand(p,b,mix(b,self.end,2*u-1),self.t,self.power)

    def burst(self,p,b,x,y,r,gone,left):
        k = left*(1-gone)
        ring(p,x,y,r*(1+.52*gone),ink(AMBER,k),2)
        for j in range(8):
            a = b['phase']+pi*j/4+gone
            d = r*(1.6-gone*1.6)
            flare(p,x+d*cos(a),y+d*sin(a),7,CORE,k)
        flare(p,x,y,r*.91,AMBER,k)


# The round window, four spokes and a diamond of stars at the centre.
WINDOW = [(.5+.46*cos(i*pi/6),.5+.46*sin(i*pi/6)) for i in range(12)]
WINDOW += [(.5+.21*cos(i*pi/2),.5+.21*sin(i*pi/2)) for i in range(4)]
LINES = [(i,(i+1)%12) for i in range(12)]+[(0,12),(12,13),(13,3),(3,6),(6,14),
        (14,13),(13,15),(15,14),(14,12),(12,15),(15,9),(9,0)]


class Observatory(Stars):
    def prepare(self):
        self.picture = Picture(self,1.5,(WINDOW,LINES))
        self.done = self.picture.done
        self.life = self.done+3.6

    def action(self,pose):
        z = self.picture
        if self.t<z.thrown+.46:
            beat = sin((self.t-z.thrown)*pi*10)
            return self.actor.frame('bolt',(8+2*beat)*smooth((self.t-.86)/.66)),3*beat
        if self.t<self.done:return self.actor.aim_at(z.pen(self.t)),pose.tilt*.47
        u = self.t-self.done
        if u<.5:return self.actor.lower(2*u),0.
        return self.actor.frame('ward',18*smooth((u-.5)/2.88)),0.

    def center(self):
        x,y,w,h = self.picture.box
        return (x+w/2,y+h/2),min(w,h)*.53

    def rects(self):
        yield from super().rects()
        yield around(self.hand,28)
        if self.beam():yield span(self.hand,self.picture.pen(self.t),24)
        if self.t>self.done:
            at,r = self.center()
            yield gate_box(at,r)

    def paint(self,p):
        if self.t>self.done:
            k = smooth((self.t-self.done)/.78)*smooth((self.life-self.t)/1.2)
            at,r = self.center()
            gate(p,at,r,self.t,k,width=1.)
            compass(p,at,r*.54,self.t,k)
        self.sky(p,self.picture,fade(self.t,self.life,.8,1.2))

    def front(self,p):
        if self.beam():strand(p,self.hand,self.picture.pen(self.t),self.t,self.beam())
        compass(p,self.hand,16,self.t,self.on())


class Shortcuts(Planes):
    """Each plane keeps its momentum through the cut. Never bridge the gap with a trail."""
    def action(self,pose):
        for b in self.rows:
            age = self.t-b['born']
            if age>.24:continue
            u = smooth((age+.48)/.48)
            pose.y -= 11*sin(pi*u)
            index = 10*u+6*clamp(age/.24)
            if b['side']<0:return self.actor.frame('ward',index),6*sin(pi*u)
            return self.actor.frame('bolt',index),-8*sin(pi*u)
        last = self.rows[-1]
        return self.actor.aim_at(self.course(last,self.t)),3*sin(self.t*4)

    def passage(self,b):
        when = b['born']+min(.76,b['long']*b['loop']*.7)
        a = super().course(b,when)
        # Move the openings with the local dodge to keep the tips aligned.
        side = b['side']
        x,y = a
        target = self.inside(x+side*74,y+(113 if y<self.h*.49 else -113))
        return when,a,target

    def course(self,b,t):
        x,y = super().course(b,t)
        when,a,z = self.passage(b)
        if t<when:return x,y
        k = 1-smooth((t-when-.36)/1.31)
        return x+k*(z[0]-a[0]),y+k*(z[1]-a[1])

    def flying(self):
        for b in self.rows:
            age = self.t-b['born']
            if not 0<age<b['long']:continue
            when,a,z = self.passage(b)
            dx,dy = b['dodge'][:2]
            x,y = self.course(b,self.t)
            show_entry = self.t<when
            trail = []
            for n in range(15):
                t = self.t-n*.07
                if t<b['born'] or (t<when)!=show_entry:break
                u,v = self.course(b,t)
                trail.append((u+dx*(1-n/15)**2,v+dy*(1-n/15)**2))
            # Use a tangent from the same side of the crossing as the plane.
            course = super().course if show_entry else self.course
            u,v = course(b,self.t)
            f,g = course(b,self.t+.01)
            yield b,x+dx,y+dy,degrees(atan2(g-v,f-u)),trail

    def openings(self,b):
        when,a,z = self.passage(b)
        u = self.t-when
        k = smooth((u+.51)/.23)*smooth((.51-u)/.23)
        dx,dy = b['dodge'][:2]
        return (a[0]+dx,a[1]+dy),(z[0]+dx,z[1]+dy),k

    def rects(self):
        yield from super().rects()
        for b,x,y,_,_ in self.flying():
            a,z,k = self.openings(b)
            if k:
                yield gate_box(a,55)
                yield gate_box(z,55)

    def paint(self,p):
        for b,x,y,angle,trail in self.flying():
            a,z,k = self.openings(b)
            if not k:
                self.plane(p,b,x,y,angle,trail)
                continue
            gate(p,a,41,self.t,k)
            gate(p,z,41,self.t,k,spin=-1)
            before = self.t<self.passage(b)[0]
            ox,oy = a if before else z
            if k<1 or abs(x-ox)>35*b['size']:
                self.plane(p,b,x,y,angle,trail)
                continue
            def draw(p):
                p.translate(0,y-oy)
                self.plane(p,b,0,0,angle,[])
            if b['side']<0:a,z = z,a
            crossing(p,a,z,x-ox,35*b['size'],draw)

    def front(self,p):
        if b:=self.holding():compass(p,self.hand,24,self.t,smooth((self.t-b['born']+.3)/.15))
        super().front(p)


class MirrorRibbon(Ribbon):
    """Write one line with the pointer and reflect it in a second dimension."""
    def end(self):
        return mix(self.hand,self.goal,.98)

    def action(self,pose):
        if self.t<1.25:return self.actor.frame('channel',6*smooth((self.t-.86)/.39)),0.
        if self.t>self.life-.46:return self.actor.lower(1-(self.life-self.t)/.46),0.
        return self.actor.aim_at(self.goal,sin(7*self.t)),clamp(.018*self.speed[0],-11,11)

    def mirror(self,x,y):
        return self.left+self.right-x,self.top+self.bottom-y

    def rects(self):
        yield from super().rects()
        if not self.tip:return
        yield span(self.hand,self.tip,31)
        yield gate_box(self.mirror(*self.tip),23)
        for (_,x,y),(_,u,v) in zip(self.path,self.path[1:]):
            yield span(self.mirror(x,y),self.mirror(u,v),15)

    def paint(self,p):
        k = fade(self.t,self.life,.5,.94)
        for (at,x,y),(_,u,v) in zip(self.path,self.path[1:]):
            age = clamp(1-(self.t-at)/self.LAG)
            for a,b,col in (((x,y),(u,v),AMBER),(self.mirror(x,y),self.mirror(u,v),'#7acbff')):
                line(p,*a,*b,ink(col,.32*k*age),12*age+.1)
                line(p,*a,*b,ink(col,k*age),3.3*age+.1)
                line(p,*a,*b,ink(CORE,.84*k*age),1.1*age+.1)

    def front(self,p):
        if self.tip:
            k = self.on()
            strand(p,self.hand,self.tip,self.t,k)
            compass(p,self.tip,19,self.t,k)
            gate(p,self.mirror(*self.tip),22,self.t,k,width=.96,spin=-1)


GAMES = dict(bubbles=Refraction,stars=Observatory,planes=Shortcuts,ribbon=MirrorRibbon)
