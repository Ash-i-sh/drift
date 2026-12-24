"""Fly into the bounce, gather the ball with both hands, then offer it back."""
from math import cos, dist, pi, radians, sin
from airborne import inside, mix, rounds
from motion import clamp, smooth
from suit_ball import ahead
from superman import BLUE, GOLD, RED, Kryptonian

COLOURS = [BLUE,GOLD,RED]


def palm(g,ball):
    x,y = g.hand()
    return x+4,y-ball.r-2


def cradle(g,ball,index):
    between = mix(g.hand(),g.socket('other'),.5)
    scoop = mix(g.hand(),palm(g,ball),smooth((index-4)/4))
    return mix(scoop,between,smooth((index-6)/4)*smooth((15-index)/4))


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


def game(stage,ball,islands):
    yield from rounds(Kryptonian(stage),ball,islands,wait,watch,chase,offer,COLOURS)
