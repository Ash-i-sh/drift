"""Clock, hand sockets and handoff rules shared by companions with rendered flying poses."""
from math import atan2, dist, pi, sin
from PySide6.QtCore import QPointF, QRectF
from shiboken6 import isValid
from motion import clamp, lerp, smooth
from performer import Follow


def around(pt,r):
    return QRectF(pt[0]-r,pt[1]-r,r*2,r*2)


def span(a,b,pad):
    return QRectF(QPointF(*a),QPointF(*b)).normalized().adjusted(-pad,-pad,pad,pad)


def mix(a,b,u):
    return lerp(a[0],b[0],u),lerp(a[1],b[1],u)


class Airborne:
    def __init__(self,stage):
        self.stage = stage
        b = self.body = stage.hero
        self.full = clamp(stage.floor*.15/(31*b.u),1.12,1.65)
        self.scale = 31*b.u*self.full/240
        self.start = b.x,b.y-6*b.u
        self.place = Follow(self.start,19.)
        self.roll = Follow((b.tilt.v+b.turn.v,),15.)
        self.aim = Follow((18.,),30.)
        self.center = self.start
        self.since = stage.clock
        self.travelling = False
        self.angle = self.roll.now[0]
        b.mode = 'show'
        b.hop = b.vx = b.vy = 0.
        b.running = False
        b.tilt.snap(0.)
        b.squash.snap(0.)
        stage.rope = None
        stage.strings.append(self)

    def hand(self):
        return self.body.hand()

    def point(self,x,y):
        p = self.body.picture_transform().map(QPointF(x,y))
        return p.x(),p.y()

    def frames(self,duration):
        start = self.stage.clock
        while self.stage.clock-start<duration:
            yield (self.stage.clock-start)/duration
        yield 1.

    def pose(self,key,center,angle=0.,amount=1.):
        b = self.body
        self.center,self.angle = center,angle
        b.clip_frame = key
        b.face = 1
        b.scale.snap(lerp(1.,self.full,smooth(amount)))
        b.turn.snap(angle)
        b.x,b.y = center[0],center[1]+6*b.u*b.scale.v

    def done(self):
        s,b = self.stage,self.body
        if self in s.strings:s.strings.remove(self)
        b.aperture = b.clip_frame = None
        b.scale.snap(1.)
        b.turn.snap(0.)
        b.look.to = 0.
        if b.mode=='show' and isValid(s):
            from stories import rope_pose
            rope_pose(s)


LENGTHS = dict(rise=14, drift=16, flight=14, channel=19, ward=19, bolt=17, sweep=25)


def spell_tracks(look,actor,prefix):
    if not look or look.id!=actor or not look.parts:return False
    p = look.parts
    if not p.point('hang','grip'):return False
    for name,count in LENGTHS.items():
        seq = p.motion.get(prefix+name,())
        if len(seq)!=count or not all(p.point(key,'carry') and p.point(key,'other') for key in seq):
            return False
    return True


def spell_frame(parts,prefix,name,index):
    seq = parts.motion[prefix+name]
    return seq[round(clamp(index,0,len(seq)-1))]


class Conjurer(Airborne):
    """The sorcerers use matching pose tracks and a hand that sweeps across the body."""
    def frame(self,name,index):
        return spell_frame(self.body.c.parts,self.prefix,name,index)

    def hover(self,t):
        return self.frame('drift',int(t*9)%16)

    def launch(self,u):
        return self.frame('rise',13-4*sin(pi*u))

    def aim_at(self,target,kick=0.):
        dx = target[0]-self.center[0]
        dy = target[1]-self.center[1]+6*self.body.u
        # The right arm crosses the chest and reaches round the far shoulder.
        goal = 12+clamp(dx/44,-1,1)*clamp(6-4.3*atan2(dy,abs(dx)+3),0,12)
        previous, = self.aim.now
        index, = self.aim.step((clamp(goal+kick,0,24),),self.stage.dt)
        limit = 70*self.stage.dt
        index = clamp(index,previous-limit,previous+limit)
        self.aim.now = (index,)
        return self.frame('sweep',index)

    def lower(self,u):
        return self.frame('sweep',lerp(self.aim.now[0],14,smooth(u)))

    def take(self,pose,t,dt):
        show = self.stage.spectacle
        u = clamp(t/.86)
        if u<1:
            key,lean = self.launch(u),-6*sin(pi*u)
        else:
            key,lean = show.action(pose)
        target = show.inside(pose.x,pose.y+4*sin(3*t))
        x,y = self.place.step(mix(self.start,target,smooth((t-.09)/.6)),dt)
        vx,_ = self.place.speed
        self.wind = clamp(vx*.04,-20,20)
        bank, = self.roll.step((clamp(lean+.014*vx,-15,15),),dt)
        self.pose(key,(x,y+8*sin(pi*u)),bank,u)

    def transit(self,u,side,center,amount):
        self.wind = side*16*u
        self.pose(self.frame('flight',13*smooth(u/.78)),center,side*7*sin(pi*u),amount)
        self.body.face = side


def recover(stage):
    b = stage.hero
    b.slow = 0.
    b.bounce = b.c.rebound
    b.turn.snap(0)
    b.running = False
    yield .2
    g = stage.hoverer(stage)
    try:
        start = g.start
        end = inside(g,*start)
        for u in g.frames(.46):
            g.pose(g.launch(u),mix(start,end,smooth(u)),0,u)
            yield 0
        yield from g.home()
    finally:
        g.done()


def inside(g,x,y):
    """Fetch extends the stage over adjacent displays. Respect each display's own ceiling and floor."""
    s = g.stage
    top,floor = 0.,s.floor
    if s.ground_rows:
        left,_,floor = min(s.ground_rows,key=lambda row:abs(x-clamp(x,row[0],row[1])))
        top = next((area[1] for _,area in s.displays()[1:] if area[0]==left),0.)
    return clamp(x,s.left+65,s.right-75),clamp(y,top+84,floor-82)


def palm(g,ball):
    x,y = g.hand()
    return x+4,y-ball.r-2


def wait(g):
    t = g.stage.clock-g.since
    u = clamp(t/.88)
    center = inside(g,g.start[0]-90,g.stage.floor*.46)
    x,y = mix(g.start,center,smooth(u))
    g.pose(g.launch(u) if u<1 else g.hover(t),(x,y+5*sin(t*3)),4*sin(pi*u),u)


def watch(g,ball):
    ball.fixed = ball.front = False
    x,y = g.center
    start,angle = g.stage.clock,g.angle
    # A mid-delivery grab can start with either a cupped or an extended hand.
    # Start the tracking sweep at the closest wrist pose, then follow the pointer.
    hand = g.body.art_point('carry') or g.body.c.parts.point(g.frame('drift',0),'carry')
    def error(i):
        return dist(g.body.c.parts.point(g.frame('sweep',i),'carry'),hand)
    g.aim.now = (min(range(25),key=error),)
    g.aim.speed = (0.,)
    while ball.held:
        age = g.stage.clock-start
        key = g.aim_at((ball.x,ball.y))
        g.pose(key,(x,y+4*sin(3*age)),angle*(1-smooth(age/.23)))
        yield 0


def deliver(g,ball,cradle):
    s = g.stage
    start = s.clock
    goal = None
    rest = 0.
    while rest<7 and s.clock-start<15:
        if goal is None or dist(s.pointer(),goal)>114:
            origin = g.center
            goal = s.pointer()
            dx,dy = g.body.c.parts.point(g.frame('channel',15),'carry')
            scale = g.body.u*g.full
            dest = inside(g,goal[0]-dx*scale-4,goal[1]-(6+dy)*scale+ball.r+2)
            angle = clamp((dest[0]-origin[0])*.055,-20,20)
            first = rest==0.
            for u in g.frames(.78+dist(origin,dest)/990):
                x,y = mix(origin,dest,smooth(u))
                lift = sin(pi*u)**2
                i = 10+5*smooth((u-.52)/.48) if first else 15-5*lift
                g.pose(g.frame('channel',i),(x,y-lift*34),angle*lift)
                ball.x,ball.y = cradle(g,ball,i)
                yield 0
        g.pose(g.frame('channel',15),(dest[0],dest[1]+3*sin(3*rest)))
        ball.x,ball.y = palm(g,ball)
        rest += s.dt
        yield 0


def rounds(g,ball,islands,wait,watch,chase,offer,colours):
    """The player owns every throw. Picking up the ball cancels any part of a catch or delivery."""
    stage = g.stage
    caught = idle = 0
    thrown = False
    def live():
        return not ball.gone and all(stage.shares(i) for i in islands)
    try:
        while live() and caught<6 and idle<9:
            if ball.held:
                thrown = True
                idle = 0.
                for _ in watch(g,ball):
                    yield 0
                    if not live():break
                continue
            if not thrown:
                idle += stage.dt
                wait(g)
                yield 0
                continue
            for _ in chase(g,ball):
                yield 0
                if not live() or ball.held:break
            else:
                caught += 1
                for _ in offer(g,ball):
                    yield 0
                    if not live() or ball.held:break
                else:break
        stage.pocket(ball,colours)
        yield from g.home()
    finally:
        if stage.grab is ball:stage.grab = None
        ball.held = ball.grab = False
        ball.gone = True
        g.done()
