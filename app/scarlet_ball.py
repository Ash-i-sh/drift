"""Catch the player's throw in midair, then float it back over the open hand."""
from math import cos, dist, pi, sin
from airborne import inside, mix, rounds
from motion import clamp, smooth
from scarlet import Witch
from scarlet_fx import LIGHT, RED, ROSE
from suit_ball import ahead

COLOURS = [RED,ROSE,LIGHT]


def palm(g,ball):
    x,y = g.hand()
    return x+7,y-ball.r-11+3*sin(4*g.stage.clock)


def wait(g):
    t = g.stage.clock-g.since
    u = clamp(t/.86)
    x,y = mix(g.start,inside(g,g.start[0]-84,g.stage.floor*.52),smooth(u))
    key = g.launch(u) if u<1 else g.hover(t-.86)
    g.pose(key,(x,y+6*sin(t*3)),5*sin(pi*u),u)


def watch(g,ball):
    # A press can interrupt the catch, orbit or handoff.
    ball.fixed = ball.front = False
    g.field = None
    g.wind = g.power = 0.
    x,y = g.center
    start = g.stage.clock
    while ball.held:
        age = g.stage.clock-start
        g.power = smooth(age/.4)
        g.pose(g.aim_at((ball.x,ball.y)),(x,y+4*sin(3*age)),4*sin(age*4))
        yield 0


def chase(g,ball):
    s = g.stage
    while ball.flying<.24:
        g.pose(g.aim_at((ball.x,ball.y)),g.center,g.angle*.9)
        yield 0
    origin = g.center
    for duration,x,y,*_ in ahead(s,ball):
        dest = inside(g,x-105,y-28)
        if duration>.5+dist(origin,dest)/1400:break
    for u in g.frames(duration):
        x,y = mix(origin,dest,smooth(u))
        arch = sin(pi*u)**2
        g.wind = clamp((dest[0]-origin[0])*.1,-17,17)*arch
        g.pose(g.aim_at((ball.x,ball.y)),(x,y-43*arch),g.wind*.7)
        g.field = (ball.x,ball.y),smooth((u-.54)/.46)
        yield 0

    # The forecast guides flight only. Lock onto the actual bounce at contact.
    origin = ball.x,ball.y
    ball.fixed = ball.front = True
    ball.vx = ball.vy = ball.spin = 0.
    s.spark(*origin,10,COLOURS,115)
    for u in g.frames(1.18+dist(dest,origin)/1450):
        k = smooth(u)
        key = g.lower(u/.23) if u<.23 else g.frame('channel',15*smooth((u-.23)/.77))
        g.pose(key,(dest[0],dest[1]+9*sin(pi*u)),5*sin(2*pi*u))
        # Curl the ball around the spell as she pulls the hand back across her chest.
        x,y = mix(origin,palm(g,ball),k)
        r = 46*sin(pi*u)**2
        ball.x = clamp(x+r*cos(2*pi*u),s.left+ball.r,s.right-ball.r)
        ball.y = min(y-r*(1.2+sin(2*pi*u)),s.ground(ball.x)-ball.r)
        ball.turn += s.dt*360*(1-k)
        g.field = (ball.x,ball.y),1-.58*k
        yield 0


def offer(g,ball):
    s = g.stage
    start = s.clock
    goal = None
    rest = 0.
    while rest<7 and s.clock-start<15:
        if goal is None or dist(s.pointer(),goal)>150:
            goal = s.pointer()
            origin = g.center
            # Solve for the body position with the palm over the actual pointer.
            x,y = palm(g,ball)
            dest = inside(g,goal[0]+origin[0]-x,goal[1]+origin[1]-y)
            for u in g.frames(.62+dist(origin,dest)/1450):
                x,y = mix(origin,dest,smooth(u))
                arc = sin(pi*u)**2
                g.wind = arc*clamp((dest[0]-origin[0])*.1,-18,18)
                g.pose(g.frame('channel',15-2*arc),(x,y-32*arc),g.wind*.32)
                ball.x,ball.y = palm(g,ball)
                g.field = (ball.x,ball.y),.42+.43*arc
                yield 0
        g.pose(g.frame('channel',15-.84*sin(2.5*rest)**2),(dest[0],dest[1]+3*sin(3*rest)))
        ball.x,ball.y = palm(g,ball)
        g.field = (ball.x,ball.y),.42+.11*sin(6*rest)
        rest += s.dt
        yield 0


def game(stage,ball,islands):
    yield from rounds(Witch(stage),ball,islands,wait,watch,chase,offer,COLOURS)
