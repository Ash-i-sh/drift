"""Intercept a throw with a force field and levitate the ball over an open palm."""
from math import cos, dist, pi, sin
from airborne import inside, mix, rounds
from doom import Monarch
from doom_fx import GOLD, ICE, JADE
from motion import clamp, lerp, smooth
from suit_ball import ahead


def palm(g,ball):
    x,y = g.hand()
    return x,y-ball.r-6


def wait(g):
    t = g.stage.clock-g.since
    k = clamp(t/.92)
    at = inside(g,g.start[0]-65,g.stage.floor*.48)
    x,y = mix(g.start,at,smooth(k))
    key = g.frame('rise',13*k) if k<1 else g.hover(t-.92)
    g.pose(key,(x,y+5*sin(t*3)),4*sin(k*pi),k)


def watch(g,ball):
    # Grabbing at any point, including during the orbit, breaks the spell instantly.
    ball.fixed = ball.front = False
    g.field = None
    g.shield = g.wind = 0.
    then = g.stage.clock
    x,y = g.center
    while ball.held:
        t = g.stage.clock-then
        g.body.look.to = clamp((ball.x-x)/130,-1,1)
        if t>.22:
            g.pose(g.aim_at((ball.x,ball.y),1.6*sin(t*5)),(x,y+2.6*sin(t*4)),3*g.body.look.to)
        yield 0


def chase(g,ball):
    s = g.stage
    while ball.flying<.28:
        key = g.aim_at((ball.x,ball.y)) if ball.flying<.09 else g.lower((ball.flying-.09)/.19)
        g.pose(key,g.center,lerp(g.angle,0.,clamp(s.dt*9)))
        yield 0
    start = g.center
    for duration,x,y,*_ in ahead(s,ball):
        target = inside(g,x-86,y-46)
        if duration>.48+dist(start,target)/1410:break
    for u in g.frames(duration):
        arc = sin(pi*u)**2
        a,b = mix(start,target,smooth(u))
        g.wind = clamp((target[0]-start[0])*.13,-20,20)*arc
        if u<.65:
            stretch = sin(pi*u/.65)**2
            key = g.frame('sweep',14-13*stretch) if target[0]<start[0] else g.frame('flight',13*stretch)
        else:
            k = smooth((u-.65)/.35)
            key = g.frame('channel',6*k)
            g.field = (ball.x,ball.y),k
        g.pose(key,(a,b-36*arc),.74*g.wind)
        yield 0

    # Use the actual point of impact, accounting for intervening bounces on other displays.
    origin = ball.x,ball.y
    ball.fixed = ball.front = True
    ball.spin = ball.vx = ball.vy = 0.
    s.spark(*origin,9,[JADE,GOLD,ICE],96)
    for u in g.frames(.94+dist(origin,target)/1320):
        k = smooth(u)
        g.pose(g.frame('channel',6+9*k),(target[0],target[1]+8*sin(pi*u)),-6*sin(2*pi*u))
        x,y = mix(origin,palm(g,ball),k)
        # Draw a narrowing loop around the wrist as the fingers open.
        r = 54*sin(pi*u)
        ball.x = x+r*sin(2*pi*u)
        ball.y = y-r*(1.1-.62*cos(2*pi*u))
        ball.turn += s.dt*295*(1-k)
        g.field = (ball.x,ball.y),1-.67*k
        yield 0


def offer(g,ball):
    s = g.stage
    start = s.clock
    goal = None
    rest = 0.
    while rest<7 and s.clock-start<15:
        if goal is None or dist(s.pointer(),goal)>170:
            goal = s.pointer()
            origin = g.center
            at = inside(g,goal[0]-g.body.u*g.full*12,goal[1]+ball.r+14)
            for u in g.frames(.56+dist(origin,at)/1350):
                x,y = mix(origin,at,smooth(u))
                k = sin(pi*u)**2
                g.wind = k*clamp((at[0]-origin[0])*.1,-18,18)
                g.pose(g.frame('channel',15-2*k),(x,y-34*k),g.wind*.38)
                ball.x,ball.y = palm(g,ball)
                g.field = (ball.x,ball.y),.33+.26*k
                yield 0
        g.pose(g.frame('channel',15-.82*sin(2.6*rest)**2),(at[0],at[1]+4*sin(3*rest)))
        ball.x,ball.y = palm(g,ball)
        g.field = (ball.x,ball.y),.31+.09*sin(6*rest)
        rest += s.dt
        yield 0


def game(stage,ball,islands):
    yield from rounds(Monarch(stage),ball,islands,wait,watch,chase,offer,[JADE,ICE,GOLD])
