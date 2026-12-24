"""Mjolnir intercepts the ball. Thor follows, recalls the hammer and offers the catch."""
from math import dist, pi, sin
from airborne import deliver, inside, mix, palm, rounds, wait, watch
from motion import smooth
from suit_ball import ahead
from thor import Asgardian
from thunder import GOLD, ICE, SKY

COLOURS = [ICE,SKY,GOLD]


def tracking(g,ball):
    # Grabbing the ball interrupts both the outgoing and returning arcs.
    g.loose = None
    g.charge = .22
    yield from watch(g,ball)


def chase(g,ball):
    s = g.stage
    for duration,x,y,*_ in ahead(s,ball,dt=max(.006,s.dt)):
        if duration>1.48+dist(g.center,(x,y))/920:break
    dest = inside(g,x-74,y-94)
    yield from g.fly(dest,max(.7,duration-.71))
    # Keep the grip through flight. On braking Thor casts the hammer the final few feet.
    for u in g.frames(.29):
        g.pose(g.frame('flight',6*smooth(u)),dest)
        g.charge = smooth(u)
        yield 0
    source,angle = g.catch_point(),g.heading()
    for u in g.frames(.48):
        g.pose(g.frame('flight',7+6*smooth(u)),dest)
        hx,hy = mix(source,(ball.x,ball.y-ball.r-6),smooth(u))
        g.loose = (hx,hy-18*sin(pi*u)),angle+(360-angle)*smooth(u)
        if u<1:yield 0
    ball.fixed = ball.front = True
    ball.vx = ball.vy = ball.spin = 0.
    ball.past.clear()
    s.spark(ball.x,ball.y,8,COLOURS,84)
    catch = ball.x,ball.y
    head = g.head()
    for u in g.frames(.85):
        g.pose(g.frame('channel',17-7*smooth(u/.77)),(dest[0],dest[1]-21*sin(pi*u)))
        f = smooth(u/.89)
        # Hover clear of the open palm while the user takes the ball.
        x,y = mix(head,(g.center[0]+72,g.center[1]+56),f)
        g.loose = (x,y-26*sin(pi*f)),315*f
        # Transfer the ball to the palm while Mjolnir hovers clear of the hand.
        ball.x,ball.y = mix(catch,palm(g,ball),smooth(u/.75))
        g.charge = 1-.77*smooth(u)
        yield 0


def offer(g,ball):
    for dt in deliver(g,ball,lambda actor,item,index:palm(actor,item)):
        g.loose = (g.center[0]+72,g.center[1]+56+3*sin(g.stage.clock*4)),315.
        yield dt


def game(stage,ball,islands):
    yield from rounds(Asgardian(stage),ball,islands,wait,tracking,chase,offer,COLOURS)
