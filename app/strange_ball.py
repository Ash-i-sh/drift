"""Intercept the real bounce with a floor portal, then catch the ball over an open palm."""
from math import dist, pi, sin

from airborne import inside, mix, rounds
from motion import clamp, smooth
from play_ball import Ball
from portal_fx import AMBER, CORE, EMBER, crossing, gate, gate_box
from strange import Sorcerer
from suit_ball import ahead

COLOURS = [AMBER,CORE,EMBER]


class PortalBall(Ball):
    passage = None

    def shadow(self,p,r):
        if self.passage is None:super().shadow(p,r)

    def draw(self,p):
        if self.passage is None or self.held:
            return super().draw(p)
        # Render the same rotating ball through two complementary clips.
        def paint(q):
            q.rotate(-90)
            q.translate(-self.x,-self.y)
            super(PortalBall,self).draw(q)
        gates = self.passage
        crossing(p,gates.entry,gates.exit,gates.depth,self.r*1.4,paint,90)


class Pair:
    def __init__(self,entry,exit,r):
        self.entry,self.exit = entry,exit
        self.radius = 1.86*r
        self.depth = self.open = 0.

    def rects(self):
        for at in (self.entry,self.exit):
            yield gate_box(at,self.radius)

    def draw(self,p,t):
        for side,pt in ((1,self.entry),(-1,self.exit)):
            gate(p,pt,self.radius,t,self.open,angle=90,width=.38,spin=side)


def palm(g,ball):
    x,y = g.hand()
    return x+6,y-ball.r-8+2*sin(5*g.stage.clock)


def wait(g):
    t = g.stage.clock-g.since
    u = clamp(t/.88)
    center = inside(g,g.start[0]-90,g.stage.floor*.52)
    x,y = mix(g.start,center,smooth(u))
    g.pose(g.launch(u) if u<1 else g.hover(t),(x,y+5*sin(t*3)),4*sin(pi*u),u)


def watch(g,ball):
    ball.fixed = ball.front = False
    ball.passage = g.catch = None
    x,y = g.center
    start = g.stage.clock
    while ball.held:
        age = g.stage.clock-start
        g.power = smooth(age/.42)
        g.pose(g.aim_at((ball.x,ball.y)),(x,y+4*sin(3*age)),4*sin(age*4))
        yield 0


def chase(g,ball):
    s = g.stage
    while ball.flying<.23:
        g.pose(g.aim_at((ball.x,ball.y)),g.center,g.angle*.9)
        yield 0
    # Choose a descending segment, including a rolled ball that has already settled.
    for duration,x,y,vx,vy,height in ahead(s,ball):
        if duration>.6 and (vy>=0 and height<124 or duration>1.16):break
    base = g.center
    dest = inside(g,base[0],max(166,base[1]))
    for u in g.frames(duration):
        key = g.lower(u/.24) if u<.24 else g.frame('channel',15*smooth((u-.24)/.76))
        g.pose(key,mix(base,dest,smooth(u)),-6*sin(pi*u))
        g.power = .5+.5*sin(pi*u)
        px,py = palm(g,ball)
        if not g.catch:g.catch = Pair((x,y+ball.r),(px,py-4*ball.r),ball.r)
        g.catch.exit = px,py-4*ball.r
        g.catch.open = smooth((u-.3)/.63)
        yield 0
    ball.fixed = ball.front = True
    ball.vx = ball.vy = ball.spin = 0.
    ball.past.clear()
    pair = ball.passage = g.catch
    pair.entry = ball.x,ball.y+ball.r
    try:
        for u in g.frames(.68):
            pair.depth = ball.r*(5*u-1)
            pair.open = 1-smooth((u-.61)/.39)
            px,py = palm(g,ball)
            pair.exit = px,py-4*ball.r
            x,y = pair.entry if pair.depth<0 else pair.exit
            ball.x,ball.y = x,y+pair.depth
            ball.turn += 280*s.dt
            g.power = 1-.8*u
            yield 0
    finally:
        ball.passage = g.catch = None
    s.spark(ball.x,ball.y,9,COLOURS,92)


def offer(g,ball):
    s = g.stage
    start = s.clock
    goal = None
    rest = 0.
    while rest<7 and s.clock-start<15:
        if goal is None or dist(s.pointer(),goal)>114:
            goal = s.pointer()
            origin = g.center
            x,y = palm(g,ball)
            dest = inside(g,goal[0]+origin[0]-x,goal[1]+origin[1]-y)
            for u in g.frames(.61+dist(origin,dest)/1500):
                x,y = mix(origin,dest,smooth(u))
                lift = sin(pi*u)**2
                g.wind = lift*clamp((dest[0]-origin[0])*.14,-19,19)
                g.pose(g.frame('channel',15-lift),(x,y-lift*36),.34*g.wind)
                ball.x,ball.y = palm(g,ball)
                yield 0
        g.pose(g.frame('channel',15),(dest[0],dest[1]+3*sin(3*rest)))
        ball.x,ball.y = palm(g,ball)
        rest += s.dt
        yield 0


def game(stage,ball,islands):
    yield from rounds(Sorcerer(stage),ball,islands,wait,watch,chase,offer,COLOURS)
