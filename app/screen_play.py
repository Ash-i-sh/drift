"""Playing with a companion: a ball to throw, a stroke, and effects that fill the display.

Every companion can do all of this with the poses it already has. An effect is drawn behind the companion in the
click-through window of `suit_display.Theatre`. It follows the stage clock and keeps its own seeded random numbers;
only the pointer changes what happens."""
from math import atan2, cos, degrees, hypot, pi, sin
import random
from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QPainterPath, QPen, QRadialGradient, QRegion
from motion import clamp, lerp, smooth

SHOWS = dict(bubbles='Bubble pop', stars='Star picture', planes='Paper planes', ribbon='Light ribbon')
PLAY = dict(fetch='Throw a ball', **SHOWS)
LEVELS = ('When asked', 'Sometimes')
INKS = ('#ff8fa3', '#ffc46b', '#8fe3b0', '#7cc7ff', '#c3a2ff')
BALL = dict(rows=['..MMCC..', '.MMMCCC.', 'MMMSSCCC', 'MMSSSSCC', 'CCSSSSMM', 'CCCSSMMM', '.CCCMMM.', '..CCMM..'],
            colors=dict(M='#3fc7a4', C='#fff1d6', S='#ff7f6e'))
HEART = dict(rows=['.PP.PP.', 'PWPPPPP', 'PPPPPPP', '.PPPPP.', '..PPP..', '...P...'], colors=dict(P='#ff7d9c', W='#ffe0e8'))


def ink(colour, alpha):
    c = QColor(colour)
    c.setAlphaF(clamp(alpha))
    return c


def fade(t, life, start=.5, end=.8):
    return smooth(t/start)*smooth((life-t)/end)


class Show:
    life = 12.

    def __init__(self, width, height, seed=0):
        self.w, self.h = width, height
        self.rng = random.Random(seed)
        self.t = 0.
        self.pointer = None
        self.moved = 0.  # how far the pointer went in all
        self.prepare()

    def step(self, dt, pointer):
        self.t += dt
        if self.pointer:
            self.moved += hypot(pointer[0]-self.pointer[0], pointer[1]-self.pointer[1])
        self.pointer = pointer
        self.follow(dt)

    def region(self):
        area = QRegion()
        for r in self.rects():
            area += r.adjusted(-3,-3,3,3).toAlignedRect()
        return area


class Bubbles(Show):
    """Soap bubbles rise over the display. The pointer pops them."""
    life = 14.

    def prepare(self):
        r = self.rng
        self.rows = [dict(born=r.uniform(0,7.5), x=r.uniform(.05,.95)*self.w, size=r.uniform(17,46), speed=r.uniform(.8,1.25),
                          phase=r.uniform(0,6.3), hue=r.choice(INKS), popped=None) for _ in range(30)]
        self.count = 0

    def place(self, b, t=None):
        age = (self.t if t is None else t)-b['born']
        rise = age*b['speed']*(self.h+140)/6.4
        return b['x']+26*sin(age*1.3+b['phase'])+9*sin(age*3.1), self.h+60-rise, age

    def follow(self, dt):
        for b in self.rows:
            x,y,age = self.place(b)
            if b['popped'] is None and age>0 and y>-60 and hypot(x-self.pointer[0],y-self.pointer[1]) < b['size']+8:
                b['popped'] = self.t
                self.count += 1

    def shown(self):
        for b in self.rows:
            x,y,age = self.place(b,b['popped'])
            gone = 0. if b['popped'] is None else (self.t-b['popped'])/.45
            if age>0 and y>-60 and gone<1:
                yield b,x,y,age,gone

    def rects(self):
        for b,x,y,_,_ in self.shown():
            r = b['size']*1.75+6
            yield QRectF(x-r,y-r,2*r,2*r)
        yield QRectF(self.w/2-160,self.h*.3-40,320,80)

    def paint(self, p):
        left = smooth((self.life-self.t)/.7)
        for b,x,y,age,gone in self.shown():
            r = b['size']*smooth(age/.6+.3)
            if gone:
                p.setPen(QPen(ink(b['hue'],(1-gone)*left),2))
                for k in range(9):
                    a = k*2*pi/9+b['phase']
                    p.drawLine(QPointF(x+cos(a)*r*(.8+.5*gone),y+sin(a)*r*(.8+.5*gone)),QPointF(x+cos(a)*r*(.9+.8*gone),y+sin(a)*r*(.9+.8*gone)))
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
        k = smooth((self.t-self.life+2.6)/.4)*left
        if k and self.count:
            caption(p,self.w/2,self.h*.3,f'{self.count} popped',k)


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


class Stars(Show):
    """Stars come out one by one and join up into a picture. They glow near the pointer."""
    life = 12.5

    def prepare(self):
        r = self.rng
        points,self.lines = PICTURES[r.choice(sorted(PICTURES))]
        size = min(self.h*.56,self.w*.42)
        self.x,self.y = self.w/2-size/2,self.h*.55-size/2
        self.points = [(self.x+a*size,self.y+b*size) for a,b in points]
        self.dust = [(r.uniform(.04,.96)*self.w,r.uniform(.12,.94)*self.h,r.uniform(.8,2.1),r.uniform(0,6.3)) for _ in range(46)]
        self.size = size
        self.warm = [0.]*len(points)

    def follow(self, dt):
        for i,(x,y) in enumerate(self.points):
            near = clamp(1-hypot(x-self.pointer[0],y-self.pointer[1])/130)
            self.warm[i] += (near-self.warm[i])*min(1,dt*9)

    def rects(self):
        yield QRectF(self.x-40,self.y-40,self.size+80,self.size+80)
        for x,y,r,_ in self.dust:
            yield QRectF(x-r-2,y-r-2,2*r+4,2*r+4)

    def paint(self, p):
        k = fade(self.t,self.life,.8,1.2)
        p.setPen(Qt.NoPen)
        for x,y,r,f in self.dust:
            p.setBrush(ink('#dbe7ff',k*(.45+.4*sin(self.t*2.2+f))))
            p.drawEllipse(QPointF(x,y),r,r)
        first,each = 1.3+.16*len(self.points),.42
        for n,(a,b) in enumerate(self.lines):
            reach = smooth((self.t-first-n*each)/.55)
            if not reach:
                continue
            (x,y),(u,v) = self.points[a],self.points[b]
            u,v = lerp(x,u,reach),lerp(y,v,reach)
            for width,alpha in ((9,.12),(4,.22),(1.7,.9)):
                p.setPen(QPen(ink(INKS[n%len(INKS)],alpha*k),width,Qt.SolidLine,Qt.RoundCap))
                p.drawLine(QPointF(x,y),QPointF(u,v))
        p.setPen(Qt.NoPen)
        for i,(x,y) in enumerate(self.points):
            on = smooth((self.t-.5-i*.16)/.4)
            if not on:
                continue
            r = (5+1.3*sin(self.t*3+i)+7*self.warm[i])*on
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
    """Paper planes sail across in loops and swerve around the pointer."""
    life = 12.

    def prepare(self):
        r = self.rng
        self.rows = [dict(born=.2+i*.52+r.uniform(0,.3), y=r.uniform(.2,.82)*self.h, side=1 if i%3 else -1, long=r.uniform(4.2,5.6),
                          loop=r.uniform(.3,.62), size=r.uniform(.85,1.35), wave=r.uniform(24,60), phase=r.uniform(0,6.3),
                          hue=INKS[i%len(INKS)], dodge=[0.,0.,0.,0.]) for i in range(11)]

    def course(self, b, t):
        f = (t-b['born'])/b['long']
        x = -90+f*(self.w+180)
        y = b['y']+b['wave']*sin(f*7+b['phase'])
        turn = clamp((f-b['loop'])/.17)
        ring = 78*b['size']
        x += ring*sin(2*pi*turn)
        y -= ring*(1-cos(2*pi*turn))
        return (x if b['side']>0 else self.w-x), y

    def follow(self, dt):
        for b in self.rows:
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

    def paint(self, p):
        k = smooth((self.life-self.t)/.6)
        for b,x,y,angle,trail in self.flying():
            p.setPen(Qt.NoPen)
            for n,(u,v) in enumerate(trail[2:]):
                p.setBrush(ink(b['hue'],.75*k*(1-n/14)))
                p.drawEllipse(QPointF(u,v),2.6-n*.13,2.6-n*.13)
            p.save()
            p.translate(x,y)
            p.rotate(angle)
            p.scale(b['size'],b['size']*(-1 if abs(angle)>90 else 1))
            p.setOpacity(k)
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
    """A ribbon of light follows the pointer. While the pointer rests it draws figures by itself."""
    life = 13.
    LAG = 1.25

    def prepare(self):
        self.path = []
        self.rest = 9.
        self.tip = None

    def follow(self, dt):
        last = getattr(self,'last',self.pointer)
        self.rest = 0. if hypot(self.pointer[0]-last[0],self.pointer[1]-last[1])>1.5 else self.rest+dt
        self.last = self.pointer
        a = self.t*1.25
        goal = self.pointer if self.rest<1.1 else (self.w*(.5+.34*sin(a)),self.h*(.54+.27*sin(2*a+.4)))
        if self.tip is None:
            self.tip = goal
        pull = min(1,dt*(24 if self.rest<1.1 else 5))
        self.tip = lerp(self.tip[0],goal[0],pull),lerp(self.tip[1],goal[1],pull)
        self.path.append((self.t,*self.tip))
        while self.path and self.t-self.path[0][0]>self.LAG:
            self.path.pop(0)

    def rects(self):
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


KINDS = dict(bubbles=Bubbles, stars=Stars, planes=Planes, ribbon=Ribbon)


def perform(stage, key):
    """The generator behind each entry of PLAY."""
    if key == 'fetch':
        yield from fetch(stage)
        return
    from suit_display import close_window, open_window
    hero = stage.hero
    show = stage.spectacle = KINDS[key](stage.right,stage.floor,random.randrange(1<<30))
    open_window(stage)
    try:
        hero.squash.vel += 3
        while show.t < show.life:
            show.step(stage.dt,stage.pointer())
            hero.look.to = clamp((show.pointer[0]-hero.x)/260,-1,1)
            yield 0
    finally:
        stage.spectacle = None
        close_window(stage)
        hero.look.to = 0.
    hero.squash.vel += 3
    yield .4


def fetch(stage):
    """Pick the ball up and throw it. The companion runs after it and throws it back towards the pointer."""
    from cast import Sprite
    h = stage.hero
    side = 1 if h.x < stage.right/2 else -1
    ball = stage.new(Sprite(BALL,BALL['colors']),clamp(h.x+side*70,60,stage.right-60),max(60,h.y),1.15,grab=True,bounce=.62)
    ball.vx,ball.vy,ball.spin = side*120,-120,side*160
    yield from stage.land()
    returned,idle,held = 0,0.,False
    x = lambda:clamp(ball.x,50,stage.right-50)
    while returned < 5 and idle < 9 and not ball.gone:
        if ball.held:
            h.running = False
            h.vx *= .8
            h.look.to = clamp((ball.x-h.x)/200,-1,1)
            idle,held = 0.,True
            yield 0
            continue
        if not held:
            # It waits for the first throw next to the ball.
            idle += stage.dt
            if abs(x()-h.x) > 90:
                stage.head(x(),240)
            else:
                h.running = False
                h.vx *= .8
            yield 0
            continue
        if abs(x()-h.x) > 26 or ball.y < stage.floor-95:
            if abs(x()-h.x) > 12:
                stage.head(x(),360)
            else:
                h.running = False
                h.vx *= .8
            yield 0
            continue
        h.running = False
        h.vx = 0.
        h.stand('stand')
        yield from stage.fetch(ball,.16)
        stage.spark(ball.x,ball.y,8,list(INKS),150)
        h.squash.vel += 4
        yield .3
        if ball.held:
            continue
        # Back to the player, as a soft lob that comes down near the pointer.
        goal = clamp(stage.pointer()[0],80,stage.right-80)
        ball.fixed = False
        ball.vy = -760.
        ball.vx = clamp((goal-ball.x)/.85,-620,620)
        ball.spin = ball.vx
        returned += 1
        held,idle = False,0.
        yield .35
    ball.grab = False
    ball.held = False
    if stage.grab is ball:
        stage.grab = None
    stage.pocket(ball,INKS)
    yield from stage.finish()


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
    m.addSeparator()
    m.addAction('Companion settings…',lambda checked=False:stage.h.settings('Companion'))
    m.aboutToHide.connect(m.deleteLater)
    return m
