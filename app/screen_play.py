"""Playing with a companion: a ball to throw, a stroke, and performances that fill the display.

The companion on the stage does all of it. In a show it leaves the notch, and effects follow the actor’s pose (`performer`). A show is one game on all displays with a notch, which are one long field for it
(`Show.field`). Shows are drawn in the click-through windows of `suit_display.Theatre`, all in the coordinates of the stage. They follow the stage clock and keep their own seeded random numbers; only the pointer changes what happens."""
from math import acos, atan2, cos, degrees, hypot, pi, sin
import random
from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QPainterPath, QPen, QRadialGradient, QRegion
from motion import clamp, lerp, smooth
from performer import Pose, performer

SHOWS = dict(bubbles='Bubble pop', stars='Star picture', planes='Paper planes', ribbon='Light ribbon')
PLAY = dict(fetch='Throw a ball', **SHOWS)
LEVELS = ('When asked', 'Sometimes')
INKS = ('#ff8fa3', '#ffc46b', '#8fe3b0', '#7cc7ff', '#c3a2ff')
HEART = dict(rows=['.PP.PP.', 'PWPPPPP', 'PPPPPPP', '.PPPPP.', '..PPP..', '...P...'], colors=dict(P='#ff7d9c', W='#ffe0e8'))


def ink(colour, alpha):
    c = QColor(colour)
    c.setAlphaF(clamp(alpha))
    return c


def fade(t, life, start=.5, end=.8):
    return smooth(t/start)*smooth((life-t)/end)


def stick(p, start, end, colour='#9a6234', width=3.2):
    for c,w in (('#4a2c14',width+1.6),(colour,width)):
        p.setPen(QPen(QColor(c),w,Qt.SolidLine,Qt.RoundCap))
        p.drawLine(QPointF(*start),QPointF(*end))


class Show:
    """One game for all displays: they are one long field, and the companion goes to and fro over the whole of it."""
    life = 12.

    def __init__(self, width, height, seed, actor, screens=None):
        self.w, self.h = width, height
        self.screens = screens or [(0.,0.,width,height)]  # the display of the companion comes first
        self.rng = random.Random(seed)
        self.left,self.right = min(q[0] for q in self.screens),max(q[0]+q[2] for q in self.screens)
        self.top,self.bottom = min(q[1] for q in self.screens),max(q[1]+q[3] for q in self.screens)
        self.many = len(self.screens)
        # The displays in a row, from left to right, or from the top if they are above each other.
        self.tall = self.many > 1 and max(q[1] for q in self.screens)-self.top > max(q[0] for q in self.screens)-self.left
        self.row = sorted(self.screens,key=lambda q:q[1] if self.tall else q[0])
        self.own = (self.row.index(self.screens[0])+.5)/self.many  # where on the field its own display is
        self.actor = actor
        self.start = actor.start
        self.k = actor.scale/.68  # distances from the hand are made for a figure of 160 pixels
        self.t = 0.
        self.pointer = None
        self.hand = self.start
        self.moved = 0.  # how far the pointer went in all
        self.prepare()

    def step(self, dt, pointer):
        self.t += dt
        if self.pointer:
            self.moved += hypot(pointer[0]-self.pointer[0], pointer[1]-self.pointer[1])
        self.pointer = pointer
        self.steer(dt)
        self.actor.take(self.pose(),self.t,dt)
        self.hand = self.actor.hand()
        self.follow(dt)

    def settle(self):
        """The limbs of some companions move after the script. What is held stays in the hand."""
        self.hand = self.actor.hand()

    def steer(self, dt):
        """Movement that depends on the pointer, before the pose is taken."""

    def on(self):
        """How far the companion is in its role. It is at rest when it leaves the notch and before it flies home."""
        return smooth((self.t-.3)/.8)*smooth((self.life-self.t-.1)/.7)

    def field(self, along, across):
        """A place on the whole field: `along` runs from 0 to 1 over all displays, `across` from 0 to 1 over the one there."""
        def at(n, f):
            x,y,w,h = self.row[n]
            return (x+w*across,y+h*f) if self.tall else (x+w*f,y+h*across)
        edge = .1
        a = clamp(along)*self.many
        n = min(self.many-1,int(a))
        f = a-n
        # From one display to the next in a line, as they may differ in height.
        if f < edge and n:
            return tuple(lerp(u,v,.5+f/edge/2) for u,v in zip(at(n-1,1-edge),at(n,edge)))
        if f > 1-edge and n < self.many-1:
            return tuple(lerp(u,v,(f-1+edge)/edge/2) for u,v in zip(at(n,1-edge),at(n+1,edge)))
        return at(n,f)

    def patrol(self, reach, pace):
        """To and fro over the field, beginning on its own display. `pace` is in turns of the sine per second and display."""
        first = acos(clamp((self.own-.5)/reach,-1.,1.))
        return .5+reach*cos(first+self.t*pace/self.many**.8)

    def inside(self, x, y):
        """The nearest place where the companion is completely on a display."""
        left,top,w,h = min(self.screens,key=lambda q:hypot(x-clamp(x,q[0],q[0]+q[2]),y-clamp(y,q[1],q[1]+q[3])))
        # Where another display follows it goes straight on.
        open_ = lambda u,v:any(q[0] <= u < q[0]+q[2] and q[1] <= v < q[1]+q[3] for q in self.screens)
        y = clamp(y,top,top+h-1)
        x = clamp(x,left+50*(not open_(left-2,y)),left+w-50*(not open_(left+w+2,y)))
        return x,clamp(y,top+90*(not open_(x,top-2)),top+h-60*(not open_(x,top+h+4)))

    def come(self, place, arrive=1.5):
        """On its way from the notch to where it would be now."""
        k = smooth(self.t/arrive)
        return lerp(self.start[0],place[0],k),lerp(self.start[1],place[1],k)

    def gaze(self):
        """Where it looks."""
        return self.pointer

    def front(self, p):
        """What the hand holds in front of the companion."""

    def region(self):
        area = QRegion()
        for r in self.rects():
            area += r.adjusted(-3,-3,3,3).toAlignedRect()
        return area


class Bubbles(Show):
    """Soap bubbles appear all over the field. The companion flies among them and pops them with a beam from its hand,
    one at a time, and those that are left at the end in one long sweep. The pointer pops them too."""
    READY = 1.6    # the first shot
    CHARGE = .26   # from the choice of a bubble to the shot
    REACH = .06    # from the hand to the bubble

    def prepare(self):
        r = self.rng
        many = self.many
        # At the end comes one beam through everything that is left.
        self.sweep = self.READY+(10.6 if many == 1 else 9.+3.5*many)
        first,last = (9,9) if many == 1 else (7*many,6*many)
        births = [(.2+i*1.2/first,i%many) for i in range(first)]
        births += [(2.1+i*.64/many**.4,None) for i in range(int((self.sweep-3.6)/.64*many**.4))]
        births += [(self.sweep-1.5+i/last,i%many) for i in range(last)]
        self.rows = []
        taken = [self.start]
        for born,where in births:
            # Of several places, the one farthest from the bubbles before it, so they cover the displays evenly.
            spots = []
            for _ in range(12):
                x,y,w,h = self.screens[where] if where is not None else r.choice(self.screens)
                spots.append((r.uniform(x+60,x+w-60),r.uniform(y+80,y+h-60)))
            spot = max(spots,key=lambda q:min(hypot(q[0]-x,q[1]-y) for x,y in taken[-9*many:]))
            taken.append(spot)
            self.rows.append(dict(born=born+r.uniform(0,.06), spot=spot, size=r.uniform(20,44), rise=r.uniform(3,11), drift=r.uniform(-7,7),
                                  phase=r.uniform(0,6.3), hue=r.choice(INKS), popped=None))
        # At the latest. It ends sooner when nothing is left.
        self.life = self.sweep+5.5+.17*max(8,len(births)-self.sweep/.52)
        self.count = 0
        self.shot = None    # the bubble it aims at, and when it fires
        self.shots = []     # where every beam started, and what it hit
        self.side = 1
        self.aim = None     # where the hand points
        self.end = None     # where the beam ends
        self.power = 0.
        self.recoil = 0.
        self.over = None    # when nothing was left

    def place(self, b, t=None):
        age = (self.t if t is None else t)-b['born']
        return (b['spot'][0]+b['drift']*age+9*sin(age*1.1+b['phase']), b['spot'][1]-b['rise']*age+7*sin(age*1.6+b['phase']), age)

    def targets(self):
        """The bubbles that can be shot."""
        return [b for b in self.rows if b['popped'] is None and self.t-b['born'] > .4]

    def choose(self):
        rows = self.targets()
        x,y = self.hand
        sweep = self.t >= self.sweep
        if not rows:
            if sweep and self.over is None:
                self.over = self.t
                self.life = min(self.life,self.t+2.6)
            return None
        def cost(b):
            u,v,_ = self.place(b)
            turn = (u > self.body[0])*2-1 != self.side
            if sweep:
                # The beam goes from one bubble to the next, first everything on this side.
                return turn*1e5+hypot(u-self.aim[0],v-self.aim[1])
            return abs(hypot(u-x,v-y)-250*self.k)+turn*110*self.k
        b = min(rows,key=cost)
        u,v,_ = self.place(b)
        side = 1 if u > self.body[0] else -1
        if side != self.side and self.power > 0:
            return None  # the hand changes when the beam is out
        going = sweep and self.power > .5
        self.side = side
        return dict(b=b, at=self.t, fire=self.t+(.15 if going else .42 if sweep else self.CHARGE), sweep=sweep, going=going, since=self.aim, hit=None)

    def steer(self, dt):
        t,z = self.t,self.shot
        self.recoil *= max(0.,1-8*dt)
        self.body = self.course()
        if self.aim is None:
            self.aim = self.body[0]+150*self.k,self.body[1]-40*self.k
        if z and (z['b']['popped'] is not None if z['hit'] is None else z['sweep'] or t >= z['hit']+.24):
            z = None  # done, or the pointer was faster
        if z is None and self.READY <= t < self.life-1.8:
            z = self.choose()
        self.shot = z
        if z:
            x,y,_ = self.place(z['b'],z['b']['popped'])
            k = smooth((t-z['at'])/(z['fire']-z['at']))
            self.aim = lerp(z['since'][0],x,k),lerp(z['since'][1],y,k)
        # A single shot is a flash. In the sweep the beam stays on between two bubbles.
        firing = z is not None and (z['going'] or t >= z['fire']) and (z['sweep'] or t < z['fire']+.15)
        self.power = clamp(self.power+(dt/.05 if firing else -dt/.12))
        if firing:
            self.end = self.aim

    def course(self):
        """Its way over the whole field, slow enough to aim."""
        t = self.t-self.READY
        # A smaller round for the sweep.
        k = 1-smooth((self.t-self.sweep+1.2)/1.4)
        if self.many == 1:
            k = .25+.75*k
            place = self.field(.5-.31*k*cos(t*.62),.55+.17*k*sin(t*.97))
        else:
            place = self.field(self.patrol(.38,.95)*k+(self.patrol(.38,.95)*.5+.25)*(1-k),.55+.2*(.4+.6*k)*sin(t*.97))
        x,y = self.come(place)
        return x,y+7*sin(t*2.4)

    def pose(self):
        t,z,on = self.t,self.shot,self.on()
        x,y = self.body
        dx,dy = self.aim[0]-x,self.aim[1]-y
        far = hypot(dx,dy) or 1.
        x,y = x-dx/far*self.recoil,y-dy/far*self.recoil
        if self.over and t > self.over+.3:
            # Nothing left: a fist in the air.
            beat = abs(sin((t-self.over)*6))
            return Pose(x,y-10*self.k*beat,self.side,front=(168,176,178),back=(-52,28,44),nod=-6,yaw=.2,grip=1.,on=on)
        if t < self.READY-.5:
            return Pose(x,y,1,front=(58,96,100),back=(-24,-30,-26),nod=-3,yaw=.3,on=on)
        return Pose(x,y,self.side,aim=self.aim,back=(-34,-58,-66),tilt=clamp(-dx*.012,-8,8),lean=-.25*self.recoil,nod=clamp(dy*.03,-9,9),yaw=.32,light=self.charge(),on=on)

    def follow(self, dt):
        t,z = self.t,self.shot
        if z and z['hit'] is None and t >= z['fire']+(0. if z['going'] else self.REACH):
            z['hit'] = t
            z['b']['popped'] = t
            self.count += 1
            self.shots.append((self.beam_origin(),self.place(z['b'],t)[:2]))
            self.recoil = max(self.recoil,(5. if z['going'] else 15.)*self.k)
        for b in self.rows:
            x,y,age = self.place(b)
            if b['popped'] is None and age > 0 and hypot(x-self.pointer[0],y-self.pointer[1]) < b['size']+8:
                b['popped'] = t
                self.count += 1

    def gaze(self):
        return self.aim or self.pointer

    def shown(self):
        for b in self.rows:
            x,y,age = self.place(b,b['popped'])
            gone = 0. if b['popped'] is None else (self.t-b['popped'])/.5
            if age > 0 and gone < 1:
                yield b,x,y,age,gone

    def beam_origin(self):
        return self.hand

    def beam_reach(self):
        z = self.shot
        return clamp((self.t-z['fire'])/self.REACH) if z and not z['going'] and z['hit'] is None else 1.

    def beam(self):
        """Start and end of the beam, which needs a moment to reach the first bubble."""
        x,y = self.beam_origin()
        k = self.beam_reach()
        return (x,y),(lerp(x,self.end[0],k),lerp(y,self.end[1],k))

    def charge(self):
        z = self.shot
        return max(self.power,smooth((self.t-z['at'])/(z['fire']-z['at'])) if z and z['hit'] is None else 0.)

    def rects(self):
        for b,x,y,_,_ in self.shown():
            r = b['size']*2.1+8
            yield QRectF(x-r,y-r,2*r,2*r+20)
        if self.power > 0:
            a,b = self.beam()
            r = 46*self.k
            parts = 1+int(hypot(b[0]-a[0],b[1]-a[1])/160)
            for n in range(parts):
                u,v = (QPointF(lerp(a[0],b[0],k/parts),lerp(a[1],b[1],k/parts)) for k in (n,n+1))
                yield QRectF(u,v).normalized().adjusted(-r,-r,r,r)
        if self.charge() > 0:
            r = 40*self.k
            yield QRectF(self.hand[0]-r,self.hand[1]-r,2*r,2*r)
        if self.t > self.life-2.6:
            x,y,w,h = self.screens[0]
            yield QRectF(x+w/2-100,y+h*.3-30,200,60)

    def paint(self, p):
        left = smooth((self.life-self.t)/.7)
        for b,x,y,age,gone in self.shown():
            # It swells up a little too far and settles.
            grow = clamp(age/.5)
            r = b['size']*(smooth(grow)+.16*sin(pi*grow))
            if gone:
                self.burst(p,b,x,y,r,gone,left)
                continue
            wobble = 1+.05*sin(age*5+b['phase'])
            skin = QRadialGradient(x,y,r*1.06)
            for at,c,a in ((0,'#ffffff',.03),(.7,b['hue'],.10),(.92,b['hue'],.42),(1,'#ffffff',.55)):
                skin.setColorAt(at,ink(c,a*left))
            p.setPen(Qt.NoPen)
            p.setBrush(skin)
            p.drawEllipse(QPointF(x,y),r*wobble,r/wobble)
            p.setBrush(ink('#ffffff',.75*left))
            p.drawEllipse(QPointF(x-r*.38,y-r*.42),r*.17,r*.11)
        k = smooth((self.t-self.life+2.4)/.4)*left
        if k and self.count:
            x,y,w,h = self.screens[0]
            caption(p,x+w/2,y+h*.3,f'{self.count} popped',k)

    def burst(self, p, b, x, y, r, gone, left):
        """The skin tears open in a ring, and drops fly off and fall."""
        k = (1-gone)*left
        p.setBrush(Qt.NoBrush)
        p.setPen(QPen(ink('#ffffff',.8*k*k),2.4*(1-gone)+.4))
        p.drawEllipse(QPointF(x,y),r*(1+.7*gone),r*(1+.7*gone))
        p.setPen(Qt.NoPen)
        for n in range(12):
            a = n*pi/6+b['phase']
            far = r*(.9+(.6+.4*sin(n*2.4+b['phase'])**2)*(1-(1-gone)**2))
            size = (1.4+.07*r)*(1-.7*gone)*(1.3 if n%3 == 0 else .8)
            p.setBrush(ink(b['hue'] if n%2 else '#ffffff',k))
            p.drawEllipse(QPointF(x+cos(a)*far,y+sin(a)*far+22*gone*gone),size,size)

    def front(self, p):
        """The beam starts at the hand, so it is drawn over the companion."""
        glow,charge = self.actor.glow,self.charge()
        if self.power > 0:
            a,b = self.beam()
            for width,colour,alpha in ((26,glow,.13),(13,glow,.32),(6.5,glow,.8),(2.6,'#ffffff',1.)):
                p.setPen(QPen(ink(colour,alpha*self.power),width*self.k*(.5+.5*self.power)*(1+.09*sin(self.t*70)),Qt.SolidLine,Qt.RoundCap))
                p.drawLine(QPointF(*a),QPointF(*b))
            self.flare(p,*b,34*self.k,self.power)
        if charge > 0:
            self.flare(p,*self.hand,(12+22*charge)*self.k,charge)

    def flare(self, p, x, y, r, k):
        light = QRadialGradient(x,y,r)
        for at,c,a in ((0,'#ffffff',1.),(.25,'#ffffff',.75),(.45,self.actor.glow,.45),(1,self.actor.glow,0.)):
            light.setColorAt(at,ink(c,a*k))
        p.setPen(Qt.NoPen)
        p.setBrush(light)
        p.drawEllipse(QPointF(x,y),r,r)


def caption(p, x, y, text, alpha):
    from art import font
    p.setFont(font(20,True))
    box = QRectF(x-90,y-22,180,44)
    p.setPen(Qt.NoPen)
    p.setBrush(ink('#141824',.82*alpha))
    p.drawRoundedRect(box,22,22)
    p.setPen(ink('#ffffff',alpha))
    p.drawText(box,Qt.AlignCenter,text)


# Points in a 0 to 1 square, and the order in which they are joined.
PICTURES = dict(
    kite=([(.5,.02),(.82,.34),(.5,.72),(.18,.34),(.5,.34),(.56,.82),(.44,.90),(.54,.99)],
          [(0,1),(1,2),(2,3),(3,0),(0,4),(4,2),(3,4),(4,1),(2,5),(5,6),(6,7)]),
    boat=([(.08,.68),(.92,.68),(.74,.90),(.26,.90),(.48,.68),(.48,.08),(.84,.56),(.16,.56),(.60,.14)],
          [(0,4),(4,1),(1,2),(2,3),(3,0),(4,5),(5,6),(6,4),(5,7),(7,4),(5,8)]),
    whale=([(.04,.60),(.16,.36),(.42,.28),(.66,.42),(.82,.50),(.90,.30),(.99,.22),(.97,.44),(.72,.70),(.40,.80),(.14,.76),(.22,.52),(.34,.12),(.26,.02),(.43,.03)],
           [(0,1),(1,2),(2,3),(3,4),(4,5),(5,6),(6,7),(7,4),(4,8),(8,9),(9,10),(10,0),(2,12),(12,13),(12,14)]))


# Long ones for several displays in a row, from the far end to the near one.
WIDE = dict(
    train=([(.02,.86),(.02,.40),(.20,.40),(.20,.86),(.27,.86),(.27,.40),(.45,.40),(.45,.86),(.52,.86),(.52,.20),(.68,.20),(.68,.46),(.80,.46),(.80,.18),(.88,.18),(.88,.46),(.97,.60),(.97,.86)],
           [(0,1),(1,2),(2,3),(3,0),(3,4),(4,5),(5,6),(6,7),(7,4),(7,8),(8,9),(9,10),(10,11),(11,12),(12,13),(13,14),(14,15),(15,16),(16,17),(17,8)]),
    dragon=([(.02,.30),(.10,.62),(.22,.78),(.34,.52),(.40,.06),(.56,.12),(.50,.50),(.64,.74),(.76,.52),(.83,.22),(.88,.04),(.92,.20),(.99,.38),(.90,.46),(.84,.72),(.66,.96),(.44,.80)],
            [(0,1),(1,2),(2,3),(3,4),(4,5),(5,6),(3,6),(6,8),(8,9),(9,10),(10,11),(11,12),(12,13),(13,14),(14,7),(7,15),(15,16),(16,2)]),
    rocket=([(.02,.30),(.02,.70),(.12,.50),(.27,.40),(.27,.60),(.33,.08),(.33,.92),(.43,.34),(.43,.66),(.72,.30),(.72,.70),(.86,.36),(.86,.64),(.98,.50)],
            [(0,2),(2,1),(2,3),(3,4),(4,2),(3,5),(5,7),(7,9),(9,11),(11,13),(13,12),(12,10),(10,8),(8,6),(6,4),(9,10),(11,12)]))


class Picture:
    """The star picture and its timetable. Over several displays it is one long picture, and goes across all of them."""
    def __init__(self, show, arrive, pattern=None):
        r = show.rng
        if show.many == 1:
            left,top,w,h = show.screens[0]
            points,self.lines = pattern or PICTURES[r.choice(sorted(PICTURES))]
            size = min(h*.56,w*.42)
            x,y = left+w/2-size/2,top+h*.55-size/2
            self.points = [(x+a*size,y+b*size) for a,b in points]
            order = range(len(points))
        else:
            points,self.lines = pattern or WIDE['rocket' if show.tall else r.choice(sorted(WIDE))]
            # It throws from its own end of the field to the far one, and draws on the way back.
            near = 1. if show.own >= .5 else 0.
            self.points = []
            for a,b in points:
                a = .1+.8*(a if near else 1-a)
                if show.many*a%1 < .035 or show.many*a%1 > .965:
                    a += .04  # not across the edge of two displays
                self.points.append(show.field(a,.25+.55*b))
            order = sorted(range(len(points)),key=lambda i:-points[i][0])
        self.order = list(order)
        xs,ys = zip(*self.points)
        self.box = min(xs),min(ys),max(xs)-min(xs),max(ys)-min(ys)
        self.warm = [0.]*len(points)
        self.sent = [None]*len(points)
        self.dust = [(r.uniform(.04,.96)*w+left,r.uniform(.12,.94)*h+top,r.uniform(.8,2.1),r.uniform(0,6.3)) for left,top,w,h in show.screens for _ in range(46)]
        # When each star leaves the hand, and when each line is drawn. A line that starts elsewhere needs a hop first.
        far = lambda a,b:hypot(a[0]-b[0],a[1]-b[1])
        self.throws = [0.]*len(points)
        t = arrive+.2
        last = None
        for i in self.order:
            t += .2 if last is None or show.many == 1 else max(.18,abs(self.points[i][0]-last[0])/1250)
            self.throws[i] = t
            last = self.points[i]
        self.thrown = t
        t += .95
        self.draws = []
        last = None
        for a,b in self.lines:
            if last is not None and a != last:
                t += .3 if show.many == 1 else max(.22,far(self.points[last],self.points[a])/2600)
            long = .42 if show.many == 1 else clamp(far(self.points[a],self.points[b])/1100,.3,.75)
            self.draws.append((t,t+long))
            t += long
            last = b
        self.done = t

    def pen(self, t):
        """The point that is being drawn."""
        spot = self.points[self.lines[0][0]]
        end = self.thrown+.35
        for (a,b),(start,stop) in zip(self.lines,self.draws):
            if t < start:
                k = smooth((t-end)/max(.01,start-end))
                return lerp(spot[0],self.points[a][0],k),lerp(spot[1],self.points[a][1],k)
            if t < stop:
                k = smooth((t-start)/(stop-start))
                return lerp(self.points[a][0],self.points[b][0],k),lerp(self.points[a][1],self.points[b][1],k)
            spot,end = self.points[b],stop
        return spot


class Stars(Show):
    """The companion throws the stars into place, then goes from one to the next and draws the picture. They glow near the
    pointer."""

    def prepare(self):
        self.picture = Picture(self,1.5)
        self.done = self.picture.done
        self.life = self.done+3.4

    def where(self):
        z,t = self.picture,self.t
        ahead = [z.pen(t+k) for k in (-.36,-.18,0,.18,.36)]
        x,y = (sum(q[i] for q in ahead)/5 for i in (0,1))
        end = smooth((t-z.done-.1)/.9)
        k = smooth((t-z.thrown-.2)/.8)*(1-end)
        left,top,w,h = z.box
        if self.many == 1:
            # Below the picture to throw, beside every line while it is drawn, and on the other side to look at it.
            _,_,_,high = self.screens[0]
            size = max(w,h)
            rest = left+w/2+size*lerp(-.75,.78,end),lerp(min(high-110,top+h*.8),top+h*.55,end)
        else:
            # Along the picture while it throws, a little ahead of the next star.
            row = [(z.throws[i],z.points[i]) for i in z.order]
            place = [next((lerp(a[1][0],b[1][0],smooth((q-a[0])/(b[0]-a[0]))) for a,b in zip(row,row[1:]) if q < b[0]),row[-1][1][0]) for q in (t-.2,t-.05,t+.1,t+.25)]
            high = [next((lerp(a[1][1],b[1][1],smooth((q-a[0])/(b[0]-a[0]))) for a,b in zip(row,row[1:]) if q < b[0]),row[-1][1][1]) for q in (t-.4,t-.15,t+.1,t+.35)]
            u,v = self.inside(sum(place)/4,lerp(sum(high)/4,top+h*.5,.45)+70*self.k)
            last = z.points[z.lines[-1][1]]
            rest = lerp(u,last[0]-150*self.k,end),lerp(v,last[1]+40*self.k,end)
        return lerp(rest[0],x-58*self.k,k),lerp(rest[1],y+30*self.k,k)+4*sin(t*2.3)

    def pose(self):
        t,on,z = self.t,self.on(),self.picture
        x,y = self.come(self.inside(*self.where()))
        k = smooth((t-z.thrown-.2)/.8)
        if t > self.done+.1:
            # Proud of it: one arm up towards the picture, the other on the hip.
            return Pose(x,y,-1,front=(112,146+10*sin(t*7),138),back=(-46,18,40),nod=-5,yaw=.3,on=on)
        if t > z.thrown+.3:
            tilt = clamp((z.pen(t+.36)[0]-z.pen(t-.36)[0])*.05,-16,16)*k
            return Pose(x,y,1,aim=z.pen(t),back=(-30,-44,-38),tilt=tilt,nod=-5,yaw=.3,light=k,on=on)
        beat = smooth(max((clamp((t-at+.12)/.2) for at in z.throws if t > at-.12 and t < at+.3),default=0.))
        return Pose(x,y,1,front=(lerp(172,96,beat),lerp(214,104,beat),lerp(200,100,beat)),back=(-34,-52,-44),nod=-8,lean=lerp(-6,5,beat),yaw=.3,on=on)

    def follow(self, dt):
        z = self.picture
        for i,(x,y) in enumerate(z.points):
            near = clamp(1-hypot(x-self.pointer[0],y-self.pointer[1])/130)
            z.warm[i] += (near-z.warm[i])*min(1,dt*9)
            if z.sent[i] is None and self.t >= z.throws[i]:
                z.sent[i] = self.hand

    def beam(self):
        z = self.picture
        return smooth((self.t-z.thrown-.8)/.15)*smooth((z.done+.1-self.t)/.1)

    def rects(self):
        z = self.picture
        for i,(u,v) in enumerate(z.points):
            on = (self.t-z.throws[i])/.55
            if z.sent[i]:
                a,b = z.sent[i] if on<1 else (u,v)
                on = clamp(on)
                yield QRectF(lerp(a,u,on)-42,lerp(b,v,on)-60*sin(pi*on)-42,84,84)
        for (a,b),(start,_) in zip(z.lines,z.draws):
            if self.t > start:
                # In pieces: the frame of a long diagonal would cover half a display.
                (x,y),(u,v) = z.points[a],z.points[b]
                parts = 1+int(hypot(u-x,v-y)/150)
                for n in range(parts):
                    c,d = (QPointF(lerp(x,u,q/parts),lerp(y,v,q/parts)) for q in (n,n+1))
                    yield QRectF(c,d).normalized().adjusted(-9,-9,9,9)
        for x,y,r,_ in z.dust:
            yield QRectF(x-r-2,y-r-2,2*r+4,2*r+4)
        if self.beam():
            yield QRectF(QPointF(*self.hand),QPointF(*self.picture.pen(self.t))).normalized().adjusted(-8,-8,8,8)

    def paint(self, p):
        k = fade(self.t,self.life,.8,1.2)
        self.sky(p,self.picture,k)
        beam = self.beam()
        if beam:
            for width,alpha in ((8,.2),(2.6,.95)):
                p.setPen(QPen(ink(self.actor.glow,alpha*beam),width,Qt.SolidLine,Qt.RoundCap))
                p.drawLine(QPointF(*self.hand),QPointF(*self.picture.pen(self.t)))

    def sky(self, p, z, k):
        p.setPen(Qt.NoPen)
        for x,y,r,f in z.dust:
            p.setBrush(ink('#dbe7ff',k*(.45+.4*sin(self.t*2.2+f))))
            p.drawEllipse(QPointF(x,y),r,r)
        for n,(a,b) in enumerate(z.lines):
            start,stop = z.draws[n]
            reach = smooth((self.t-start)/(stop-start))
            if not reach:
                continue
            (x,y),(u,v) = z.points[a],z.points[b]
            u,v = lerp(x,u,reach),lerp(y,v,reach)
            for width,alpha in ((9,.12),(4,.22),(1.7,.9)):
                p.setPen(QPen(ink(INKS[n%len(INKS)],alpha*k),width,Qt.SolidLine,Qt.RoundCap))
                p.drawLine(QPointF(x,y),QPointF(u,v))
        p.setPen(Qt.NoPen)
        for i,(x,y) in enumerate(z.points):
            on = clamp((self.t-z.throws[i])/.55)
            if not on or not z.sent[i]:
                continue
            if on<1:
                # On its way from the hand, in a low arc.
                u,v = z.sent[i]
                x,y = lerp(u,x,on),lerp(v,y,on)-60*sin(pi*on)
                on = .55+.45*on
            r = (5+1.3*sin(self.t*3+i)+7*z.warm[i])*on
            glow = QRadialGradient(x,y,r*3)
            glow.setColorAt(0,ink('#fff6d8',.7*k))
            glow.setColorAt(1,ink('#ffd98a',0))
            p.setBrush(glow)
            p.drawEllipse(QPointF(x,y),r*3,r*3)
            star = QPainterPath()
            for j in range(10):
                q = r*(1.25 if j%2==0 else .52)
                a = j*pi/5-pi/2+.2*sin(self.t+i)
                star.lineTo(x+cos(a)*q,y+sin(a)*q) if j else star.moveTo(x+cos(a)*q,y+sin(a)*q)
            star.closeSubpath()
            p.setBrush(ink('#fffaf0',k))
            p.drawPath(star)


class Planes(Show):
    """The companion throws paper planes to both sides. They loop, swerve around the pointer and fly on over all displays."""

    def prepare(self):
        r = self.rng
        self.rows = []
        size = self.screens[0][2]
        for i in range(11 if self.many == 1 else 7+4*self.many):
            side = 1 if i%3 else -1
            # The farther the edge of the field, the longer the flight.
            self.rows.append(dict(born=2.+i*.72, side=side, pace=r.uniform(3.3,4.2)/(size*.6), long=4., goal=r.uniform(.24,.74), drop=0.,
                                  loop=r.uniform(.26,.5), size=r.uniform(.9,1.3), wave=r.uniform(14,34), phase=r.uniform(0,6.3),
                                  hue=INKS[i%len(INKS)], dodge=[0.,0.,0.,0.], sent=None))
        self.life = self.rows[-1]['born']+4.6+1.2*(self.many-1)

    def pose(self):
        t,on = self.t,self.on()
        along = .5+.17*sin(t*.55+3.3) if self.many == 1 else self.patrol(.36,.62)
        x,y = self.come(self.field(along,.4 if self.many == 1 else .45+.14*sin(t*.8)))
        y += 14*sin(t*1.7)
        # Wind up, throw and follow through, with the hand on the side the plane goes to.
        b = next((b for b in self.rows if t < b['born']+.24),None)
        if b is None:
            return Pose(x,y,1,front=(130,168+20*sin(t*9),160+18*sin(t*9)),nod=-4,yaw=.2,on=on)
        beat = t-b['born']
        go = smooth((beat+.1)/.16)
        arm = lerp(lerp(60,150,smooth((beat+.44)/.26)),82,go)
        return Pose(x,y,b['side'],front=(arm,arm+lerp(34,6,go),arm+14),back=(-30,-46,-38),lean=lerp(-7,8,smooth((beat+.12)/.18)),
                    nod=-3,yaw=.3,grip=.6,on=on)

    def holding(self):
        """The plane that is about to be thrown."""
        return next((b for b in self.rows if b['born']-.3 < self.t and b['sent'] is None),None)

    def course(self, b, t):
        f = max(0.,(t-b['born'])/b['long'])
        x,y = b['sent']
        go = (self.right-x if b['side']>0 else x-self.left)+110
        turn = clamp((f-b['loop'])*b['long']/.75)
        ring = 70*b['size']
        forward = f*go+ring*sin(2*pi*turn)
        return x+b['side']*forward, y+b['drop']*smooth(f*1.3)+b['wave']*(sin(f*8+b['phase'])-sin(b['phase']))*smooth(f*3)-ring*(1-cos(2*pi*turn))

    def follow(self, dt):
        for b in self.rows:
            if b['sent'] is None and self.t >= b['born']:
                b['sent'] = self.hand[0]+b['side']*16*self.k,self.hand[1]-4*self.k
                x = b['sent'][0]
                go = (self.right-x if b['side']>0 else x-self.left)+110
                # A short way is flown slowly, a long one in up to twice the time.
                b['long'] = clamp(go*b['pace'],2.6,min(6.2,self.life-.4-b['born']))
                b['loop'] *= clamp(3.6/b['long'],.5,1.)
                out = max(self.screens,key=lambda q:b['side']*(q[0]+q[2]/2))
                b['drop'] = out[1]+b['goal']*out[3]-b['sent'][1]
            if not b['born']<self.t<b['born']+b['long']:
                continue
            x,y = self.course(b,self.t)
            dx,dy,vx,vy = b['dodge']
            ox,oy = x+dx-self.pointer[0],y+dy-self.pointer[1]
            l = hypot(ox,oy) or 1.
            push = 5200*clamp(1-l/150)
            for _ in range(2):
                h = dt/2
                vx += (push*ox/l-42*dx-9*vx)*h
                vy += (push*oy/l-42*dy-9*vy)*h
                dx += vx*h
                dy += vy*h
            b['dodge'] = [dx,dy,vx,vy]

    def flying(self):
        for b in self.rows:
            if b['born']<self.t<b['born']+b['long']:
                dx,dy = b['dodge'][:2]
                trail = [self.course(b,self.t-.07*n) for n in range(15) if self.t-.07*n>b['born']]
                x,y = trail[0]
                u,v = self.course(b,self.t+.02)
                yield b,x+dx,y+dy,degrees(atan2(v-y,u-x)),[(q[0]+dx*(1-n/15)**2,q[1]+dy*(1-n/15)**2) for n,q in enumerate(trail)]

    def rects(self):
        for b,x,y,_,trail in self.flying():
            yield QRectF(x-40*b['size'],y-40*b['size'],80*b['size'],80*b['size'])
            for u,v in trail:
                yield QRectF(u-4,v-4,8,8)
        yield QRectF(self.hand[0]-54,self.hand[1]-54,108,108)

    def paint(self, p):
        for plane in self.flying():
            self.plane(p,*plane)

    def front(self, p):
        if b := self.holding():
            p.save()
            p.setOpacity(p.opacity()*smooth((self.t-b['born']+.3)/.1))
            self.plane(p,b,self.hand[0]+b['side']*16*self.k,self.hand[1]-4*self.k,-12 if b['side']>0 else 192,[])
            p.restore()

    def plane(self, p, b, x, y, angle, trail):
        k = smooth((self.life-self.t)/.6)
        p.setPen(Qt.NoPen)
        for n,(u,v) in enumerate(trail[2:]):
            p.setBrush(ink(b['hue'],.75*k*(1-n/14)))
            p.drawEllipse(QPointF(u,v),2.6-n*.13,2.6-n*.13)
        p.save()
        p.translate(x,y)
        p.rotate(angle)
        p.scale(b['size'],b['size']*(-1 if abs(angle)>90 else 1))
        p.setOpacity(p.opacity()*k)
        for colour,points in ((QColor(b['hue']).darker(135),((-19,-2),(28,0),(-13,13))),(QColor('#ffffff'),((-26,-17),(28,0),(-17,1))),
                              (QColor(b['hue']),((-17,1),(28,0),(-22,7)))):
            wing = QPainterPath(QPointF(*points[0]))
            for q in points[1:]:
                wing.lineTo(*q)
            wing.closeSubpath()
            p.setPen(QPen(ink('#2a3146',.35),.8))
            p.setBrush(colour)
            p.drawPath(wing)
        p.restore()


class Ribbon(Show):
    """The companion chases the pointer with a ribbon of light on a stick. While the pointer rests, it draws one large
    figure over the whole field."""
    LAG = 1.25
    phase = .4

    def prepare(self):
        self.LAG *= self.many**.6  # long enough to reach from one display to the next
        self.life = 14. if self.many == 1 else 12.+3.5*self.many
        self.path = []
        self.rest = 9.
        self.tip = None
        self.at = list(self.start)
        self.speed = [0.,0.]
        self.goal = self.start
        self.side = 1

    def steer(self, dt):
        last = getattr(self,'last',self.pointer)
        self.rest = 0. if hypot(self.pointer[0]-last[0],self.pointer[1]-last[1])>1.5 else self.rest+dt
        self.last = self.pointer
        a = self.t*1.25/self.many**.75
        side = 1 if self.own >= .5 else -1
        self.goal = self.pointer if self.rest<1.1 else self.come(self.field(.5+side*(.34 if self.many == 1 else .4)*sin(a),.54+.27*sin(2*a+self.phase)))
        # It heads for a place from which the stick reaches the pointer, and stops before the end.
        if abs(self.goal[0]-self.at[0]) > 40:
            self.side = 1 if self.goal[0]>self.at[0] else -1
        want = self.inside(self.goal[0]-self.side*76*self.k,self.goal[1]+38*self.k)
        if self.t > self.life-1.2:
            want = self.at
        pull = 26*smooth(self.t/.8)
        for i in (0,1):
            self.speed[i] += ((want[i]-self.at[i])*pull-self.speed[i]*8.4)*dt
            self.at[i] += self.speed[i]*dt

    def pose(self):
        vx,vy = self.speed
        return Pose(clamp(self.at[0],self.left+40,self.right-40),max(self.at[1],min(q[1] for q in self.screens)+60),self.side,aim=self.goal,back=(-34-8*sin(self.t*3),-52,-44),
                    tilt=clamp(vx*.028,-24,24),nod=clamp(vy*.02,-10,10),yaw=.3,grip=1.,on=self.on())

    def follow(self, dt):
        if self.t < .9:
            return
        end = self.end()
        # The silk runs a little behind the stick, which rounds off every turn.
        self.tip = end if self.tip is None else tuple(lerp(a,b,min(1,dt*13)) for a,b in zip(self.tip,end))
        self.path.append((self.t,*self.tip))
        while self.path and self.t-self.path[0][0]>self.LAG:
            self.path.pop(0)

    def end(self):
        """The tip of the stick: from the hand towards the pointer."""
        x,y = self.hand
        dx,dy = self.goal[0]-x,self.goal[1]-y
        l = hypot(dx,dy) or 1.
        k = min(l,34.*self.k)/l
        return x+dx*k,y+dy*k

    def rects(self):
        end = QPointF(*self.end())
        yield QRectF(QPointF(*self.hand),end).normalized().adjusted(-8,-8,8,8)
        if self.tip:
            yield QRectF(QPointF(*self.tip),end).normalized().adjusted(-8,-8,8,8)
        for (_,x,y),(_,u,v) in zip(self.path,self.path[1:]):
            yield QRectF(QPointF(x,y),QPointF(u,v)).normalized().adjusted(-24,-24,24,24)

    def paint(self, p):
        k = fade(self.t,self.life,.4,.9)
        for (at,x,y),(_,u,v) in zip(self.path,self.path[1:]):
            young = 1-(self.t-at)/self.LAG
            colour = QColor.fromHsvF((at*.17)%1,.5,1.)
            for width,alpha in ((20,.10),(9,.28),(3.4,.95)):
                p.setPen(QPen(ink(colour,alpha*k*young),max(.5,width*young),Qt.SolidLine,Qt.RoundCap))
                p.drawLine(QPointF(x,y),QPointF(u,v))
        p.setPen(Qt.NoPen)
        for n,(at,x,y) in enumerate(self.path):
            if int(at*60)%9==0:
                age = self.t-at
                p.setBrush(ink('#ffffff',.9*k*(1-age/self.LAG)))
                p.drawEllipse(QPointF(x+13*sin(at*40)*min(1,age*2),y+13*cos(at*31)*min(1,age*2)),1.9,1.9)
        end = self.end()
        if self.tip:
            p.setPen(QPen(ink(QColor.fromHsvF((self.t*.17)%1,.5,1.),.95*k),3.4,Qt.SolidLine,Qt.RoundCap))
            p.drawLine(QPointF(*self.tip),QPointF(*end))
        p.save()
        p.setOpacity(p.opacity()*self.on())
        stick(p,self.hand,end,'#ffc46b')
        p.restore()


KINDS = dict(bubbles=Bubbles, stars=Stars, planes=Planes, ribbon=Ribbon)


def perform(stage, key):
    """The generator behind each entry of PLAY."""
    if key == 'fetch':
        yield from fetch(stage)
        return
    from suit_display import close_window, open_window
    hero = stage.hero
    actor = performer(stage)
    screens = [area for _,area in stage.displays()]
    try:
        game = getattr(actor,'games',KINDS)[key]
        show = stage.spectacle = game(stage.right,stage.floor,random.randrange(1<<30),actor,screens)
        open_window(stage,True)
        while show.t < show.life:
            show.step(stage.dt,stage.pointer())
            hero.look.to = clamp((show.gaze()[0]-hero.x)/260,-1,1)
            yield 0
        stage.spectacle = None
        yield from actor.home()
    finally:
        stage.spectacle = None
        actor.done()
        close_window(stage)
        hero.look.to = 0.
    yield .4


def field(stage):
    """The displays next to each other in one row: the ball can roll over them. Every one has its own floor."""
    rows = stage.displays()
    row = rows[:1]
    while more := [q for q in rows if q not in row and any(min(abs(q[1][0]+q[1][2]-a[0]),abs(a[0]+a[2]-q[1][0])) < 4 and
                   q[1][1] < a[1]+a[3] and a[1] < q[1][1]+q[1][3] for _,a in row)]:
        row += more
    return row


def fetch(stage):
    """Only the user throws. The companion retrieves the ball and offers it at the pointer."""
    from suit_display import close_window, open_field
    row = field(stage)
    before = stage.left,stage.right
    if len(row) > 1:
        stage.ground_rows = [(x,x+w,y+h) for _,(x,y,w,h) in row]
        stage.left,stage.right = min(q[0] for q in stage.ground_rows),max(q[1] for q in stage.ground_rows)
        open_field(stage,[island for island,_ in row[1:]])
    try:
        yield from catch(stage,before[1],[island for island,_ in row[1:]])
    finally:
        # Also when it is interrupted. The companion is back on its own display with the next step.
        stage.left,stage.right = before
        stage.ground_rows = ()
        close_window(stage)


def catch(stage, width, islands):
    """The ball goes back and forth between the user and the companion. It brings the ball and holds it out; only the user
    throws. Superman intercepts the bounce, Iron Man flies, Spider-Man swings, Doom raises a shield, Doctor Strange redirects the fall, Scarlet Witch uses telekinesis and Thanos uses the gauntlet."""
    from play_ball import Ball
    import spider
    h = stage.hero
    flies = bool(h.armour and stage.hovers)
    side = 1 if h.x < width/2 else -1
    portals = stage.c.id=='doctor-strange' and stage.hoverer
    if portals:
        from strange_ball import PortalBall as Ball, game as portal_game
    ball = Ball(stage,clamp(h.x+side*70,60,width-60),max(60,h.y))
    stage.things.append(ball)
    ball.vx,ball.vy,ball.spin = side*120,-120,side*160
    if stage.c.id=='thor' and stage.hoverer:
        from thor_ball import game
        yield from game(stage,ball,islands)
        return
    if stage.c.id=='superman' and stage.hoverer:
        from super_ball import game
        yield from game(stage,ball,islands)
        return
    if portals:
        yield from portal_game(stage,ball,islands)
        return
    if stage.c.id=='scarlet-witch':
        from scarlet import ready
        if ready(stage.c):
            from scarlet_ball import game
            yield from game(stage,ball,islands)
            return
    if stage.c.id=='doctor-doom':
        from doom import ready
        if ready(stage.c):
            from doom_ball import game
            yield from game(stage,ball,islands)
            return
    if stage.c.id=='thanos':
        from thanos import ready
        if ready(stage.c):
            from thanos_ball import game
            yield from game(stage,ball,islands)
            return
    if spider.available(stage.c):
        from spider_ball import game
        yield from game(stage,ball,islands)
        return
    yield from stage.land()
    caught,idle,thrown = 0,0.,False
    x = lambda:clamp(ball.x,stage.left+50,stage.right-50)
    going = False
    def halt():
        h.running = False
        # The suit comes to a stop by itself, everyone else is light.
        if not h.armour:
            h.vx *= .8
    # It ends when a display goes away, as the ball may be there.
    while caught < 6 and idle < 9 and not ball.gone and all(stage.shares(i) for i in islands):
        if ball.held:
            halt()
            ball.fixed = ball.front = False
            h.look.to = clamp((ball.x-h.x)/200,-1,1)
            idle,thrown = 0.,True
            yield 0
            continue
        far = abs(x()-h.x)
        if not thrown:
            # It waits for the first throw next to the ball.
            idle += stage.dt
            going = far > (62 if going else 100)
            if going:
                # He stops beside it, not on it.
                stage.head(x()-52*(1 if x() > h.x else -1),240)
            else:
                halt()
            yield 0
            continue
        # A throw gets its time: he looks after the ball first, and nobody picks it out of the air right away.
        if ball.flying < .4:
            halt()
            h.look.to = clamp((ball.x-h.x)/200,-1,1)
            yield 0
            continue
        high = stage.ground(ball.x)-ball.y
        if flies and (far > 300 or high > 180):
            from suit_ball import game
            yield from game(stage,ball,islands,list(INKS),False)
            return
        if far > 26 or high > 95 or ball.flying < 1.1:
            # Once he is there he stays until it has really rolled away.
            going = far > (12 if going else 34)
            if going:
                # Faster when the ball is on another display.
                stage.head(x(),360+clamp((far-700)*.4,0,340))
            else:
                halt()
            yield 0
            continue
        h.running = False
        if h.armour:
            yield lambda:abs(h.vx) < 20 or ball.held
            if ball.held:
                continue
        h.vx = 0.
        h.stand('stand')
        yield from stage.fetch(ball,.16)
        stage.spark(ball.x,ball.y,8,list(INKS),150)
        h.squash.vel += 4
        if flies:
            from suit_ball import game
            yield from game(stage,ball,islands,list(INKS),True)
            return
        caught += 1
        idle = yield from bring(stage,ball)
        thrown = ball.held
    ball.grab = False
    ball.held = False
    if stage.grab is ball:
        stage.grab = None
    stage.pocket(ball,INKS)
    yield from stage.finish()


def bring(stage, ball, wait=7.):
    """On foot: show the ball, carry it to the pointer and hold it up until it is taken. Answers how long it was not."""
    h = stage.hero
    ball.front = True
    start,waited = stage.clock,0.
    goal = None
    while not ball.held and waited < wait:
        ball.x,ball.y = h.hand()
        ball.turn *= max(0.,1-9*stage.dt)
        x = clamp(stage.pointer()[0],stage.left+60,stage.right-60)
        if stage.clock-start < .9:
            # First a look at the catch.
            h.stand('cheer')
        elif goal is None or abs(x-h.x) > 240:
            goal = x-54*(1 if x > h.x else -1)
        if goal is not None:
            if abs(goal-h.x) > 14:
                stage.head(goal,330+clamp((abs(goal-h.x)-700)*.4,0,340))
            else:
                h.running = False
                h.vx *= .8
                waited += stage.dt
                stage.towards(1 if x > h.x else -1)
                h.stand('reach')
        yield 0
    ball.fixed = ball.front = False
    h.stand('stand')
    return 0. if ball.held else 99.


class Stroke:
    """Notices when the pointer goes back and forth over the companion."""
    def __init__(self):
        self.x = None
        self.way = 0
        self.turns = []
        self.last = -9.

    def move(self, x, over, clock):
        if not over:
            self.x = None
            self.turns.clear()
            return False
        if self.x is None:
            self.x = x
            return False
        d = x-self.x
        if abs(d) < 5:
            return False
        way = 1 if d>0 else -1
        if self.way and way != self.way:
            self.turns.append(clock)
        self.x,self.way = x,way
        self.turns = [t for t in self.turns if clock-t<1.5]
        if len(self.turns) < 3 or clock-self.last < 2.5:
            return False
        self.last = clock
        self.turns.clear()
        return True


def hearts(stage):
    from cast import Sprite
    h = stage.hero
    for i in range(5):
        stage.new(Sprite(HEART,HEART['colors']),h.x+(i-2)*15,h.y-22-6*(i%2),.62,flow=(0,-52-9*(i%3)),sway=15.,life=1.1+.12*i)
    h.squash.vel += 3
    h.look.to = 0.


def menu(stage):
    """The menu of a right-click."""
    from PySide6.QtWidgets import QMenu
    m = QMenu(stage)
    for key,name in PLAY.items():
        m.addAction(name,lambda checked=False,key=key:stage.request_trick(key))
    import spider, strange, superman, thor
    for actor,ready,transfer in ((strange,strange.ready,'Portal to the next notch'),
                                 (thor,thor.ready,thor.TRANSFER),
                                 (superman,superman.ready,superman.TRANSFER),
                                 (spider,spider.available,spider.TRANSFER)):
        if not ready(stage.c):continue
        m.addSeparator()
        if stage.director and stage.director.destination() is not None:
            m.addAction(transfer,lambda checked=False:stage.request_trick('transfer'))
        for key,name in actor.MOVES.items():
            m.addAction(name,lambda checked=False,key=key:stage.request_trick(key))
    m.addSeparator()
    m.addAction('Companion settings…',lambda checked=False:stage.h.settings('Companion'))
    m.aboutToHide.connect(m.deleteLater)
    return m
