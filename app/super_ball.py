"""Fly into the bounce, gather the ball with both hands, then offer it back."""
from math import cos, dist, radians, sin
from airborne import deliver, inside, mix, palm, rounds, wait, watch
from motion import smooth
from suit_ball import ahead
from superman import BLUE, GOLD, RED, Kryptonian

COLOURS = [BLUE,GOLD,RED]


def cradle(g,ball,index):
    between = mix(g.hand(),g.socket('other'),.5)
    scoop = mix(g.hand(),palm(g,ball),smooth((index-4)/4))
    return mix(scoop,between,smooth((index-6)/4)*smooth((15-index)/4))


def chase(g,ball):
    s = g.stage
    start = s.clock
    while s.clock-start<.18:
        g.pose(g.lower((s.clock-start)/.18),g.center,g.angle*.82)
        yield 0
    # Aim at the first reachable descending bounce, including a stationary ball.
    for duration,x,y,_,vy,height in ahead(s,ball,dt=max(.006,s.dt)):
        if duration>.67+dist(g.center,(x,y))/1050 and (vy>=0 or duration>1.48):break
    index,angle = (4,34.) if height<68 else (8,6.)
    scale = g.body.u*g.full
    dx,dy = g.body.c.parts.point(g.frame('channel',index),'carry')
    a = radians(angle)
    reach = (dx*cos(a)-(dy+6)*sin(a))*scale
    down = (dx*sin(a)+(dy+6)*cos(a))*scale
    target = inside(g,x-reach,y-down)
    catch = target[0],min(s.ground(x)-14*scale,max(target[1],y-down))
    # Open his arms before contact, while the ball is still moving.
    then = s.clock
    yield from g.dash(target,duration-.29,arc=min(41,duration*35))
    while True:
        f = smooth(1-(duration-(s.clock-then))/.29)
        g.pose(g.frame('channel',index*f),mix(target,catch,f),angle*f)
        if f>=1:break
        yield 0
    start = ball.x,ball.y
    ball.fixed = ball.front = True
    ball.vx = ball.vy = ball.spin = 0.
    ball.past.clear()
    for u in g.frames(.17):
        ball.x,ball.y = mix(start,cradle(g,ball,index),smooth(u))
        yield 0
    s.spark(ball.x,ball.y,8,COLOURS,84)
    base = g.center
    for u in g.frames(.58):
        f = smooth(u)
        i = index+(10-index)*f
        g.pose(g.frame('channel',i),(base[0],base[1]-49*f),angle*(1-f))
        ball.x,ball.y = cradle(g,ball,i)
        yield 0


def offer(g,ball):
    yield from deliver(g,ball,cradle)


def game(stage,ball,islands):
    yield from rounds(Kryptonian(stage),ball,islands,wait,watch,chase,offer,COLOURS)
