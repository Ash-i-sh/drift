"""Clock, hand sockets and handoff rules shared by companions with rendered flying poses."""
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
