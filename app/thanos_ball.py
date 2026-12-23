"""The Space Stone carries Thanos to the throw. The Time Stone arrests the ball and brings it into his palm."""
from math import dist, pi, sin
from motion import clamp, lerp, smooth
from suit_ball import ahead
from thanos import Gauntlet
from thanos_fx import SPACE, TIME, MIND, mix


def inside(g,x,y):
    """Fetch extends the stage over adjacent displays. Respect each display's own ceiling and floor."""
    s = g.stage
    top,floor = 0.,s.floor
    if s.ground_rows:
        left,_,floor = min(s.ground_rows,key=lambda row:abs(x-clamp(x,row[0],row[1])))
        top = next((area[1] for _,area in s.displays()[1:] if area[0]==left),0.)
    return clamp(x,s.left+65,s.right-75),clamp(y,top+84,floor-82)


def chase(g,ball):
    s = g.stage
    g.colour = SPACE
    draw = s.c.parts.motion['stone-draw']
    index = draw.index(g.body.clip_frame) if g.body.clip_frame in draw else 0
    angle = g.angle
    while ball.flying<.32:
        # Raise the fist while the throw still has its own momentum.
        u = smooth(ball.flying/.32)
        at = lerp(index,16 if index>=14 else 4,u)
        g.pose(g.frame('draw',at),g.center,angle*(1-u))
        yield 0
    start = g.center
    for t,x,y,*_ in ahead(s,ball):
        target = inside(g,x-112,y-78)
        if t>=.46+dist(start,target)/1520:break
    path = []
    for u in g.frames(t):
        x,y = mix(start,target,smooth(u))
        lift = sin(pi*u)**2
        g.pose(g.frame('draw',4+4*smooth(u)),(x,y-32*lift),clamp((start[0]-x)*.025,-9,9)*lift)
        if u>.55:
            path.append((s.clock,ball.x,ball.y,ball.turn))
            g.colour = TIME
            g.field = (ball.x,ball.y),smooth((u-.55)/.45)
        yield 0

    # Stop exactly where the physics put it, even if a bounce differed from the prediction.
    path.append((s.clock,ball.x,ball.y,ball.turn))
    ball.fixed = ball.front = True
    ball.spin = ball.vx = ball.vy = 0.
    s.spark(ball.x,ball.y,8,[TIME,'#ccffe1'],108)
    # Rewind just the last bounce. Sample the recorded times, including the spin,
    # so a dragged ball or a change of frame rate can't alter its earlier track.
    end = path[-1][0]
    for u in g.frames(.36):
        then = end-min(.26,end-path[0][0])*smooth(u)
        while len(path)>2 and path[-2][0]>then:path.pop()
        if len(path)>1:
            a,b = path[-2:]
            k = clamp((then-a[0])/max(.0001,b[0]-a[0]))
            ball.x,ball.y,ball.turn = (lerp(a[i],b[i],k) for i in (1,2,3))
        g.field = (ball.x,ball.y),1.
        g.pose(g.frame('draw',8+sin(pi*u)),target,-3*sin(pi*u))
        yield 0
    origin = ball.x,ball.y
    for u in g.frames(.7+min(.42,dist(origin,g.center)/1200)):
        weight = sin(pi*u)
        g.pose(g.frame('draw',8+8*smooth(u)),(target[0]-14*weight,target[1]+7*weight),-6*weight)
        ball.x,ball.y = mix(origin,palm(g,ball),smooth(u))
        ball.y -= 31*weight
        g.field = (ball.x,ball.y),1-smooth((u-.68)/.32)
        yield 0
    g.field = None


def palm(g,ball):
    x,y = g.point(*g.body.art_point('hold'))
    return x,y-ball.r*.84


def watch(g,ball):
    """Stay at the handoff point and track the user's wind-up with the raised fist."""
    s = g.stage
    g.field = None
    ball.fixed = ball.front = False
    start = s.clock
    draw = s.c.parts.motion['stone-draw']
    index = draw.index(g.body.clip_frame) if g.body.clip_frame in draw else 0
    x,y = g.center
    while ball.held:
        age = s.clock-start
        side = clamp((ball.x-x)/180,-1,1)
        g.body.look.to = side
        # Let a quick rethrow continue from the current arm position.
        if age>.38:
            u = smooth((age-.38)/.52)
            goal = 16 if index>=14 else 4
            at = lerp(index,goal,u)+u*sin(age*4)
            g.pose(g.frame('draw',at),(x,y+3*u*sin(age*3)),lerp(g.angle,4*side,clamp(s.dt*9)))
        yield 0


def offer(g,ball):
    """Carry the ball back, then wait with an open hand. Never start another throw."""
    s = g.stage
    at = g.center
    start = s.clock
    goal = None
    waiting = 0.
    while s.clock-start<15 and waiting<7:
        cursor = s.pointer()
        if goal is None or dist(cursor,goal)>195:
            first = goal is None
            goal = cursor
            g.colour = SPACE
            x,y = inside(g,goal[0]-72,goal[1]+23)
            for u in g.frames(.58+dist(at,(x,y))/1360):
                a,b = mix(at,(x,y),smooth(u))
                lift = sin(pi*u)**2
                g.pose(g.frame('draw',16+4*smooth(u) if first else 20-2*lift),(a,b-24*lift),-5*lift)
                ball.x,ball.y = palm(g,ball)
                yield 0
            at = x,y
            g.colour = MIND
        g.pose(g.frame('draw',20-1.55*sin(waiting*2)**2),(at[0],at[1]+3*sin(waiting*3)))
        ball.x,ball.y = palm(g,ball)
        waiting += s.dt
        yield 0


def game(stage,ball,islands):
    g = Gauntlet(stage)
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
                t = stage.clock-g.since
                u = clamp(t/.91)
                center = mix(g.start,inside(g,g.start[0]-74,stage.floor*.53),smooth(u))
                key = g.frame('awaken',15*u) if u<1 else g.frame('draw',2-2*sin(2.9*t))
                g.pose(key,(center[0],center[1]+4*sin(t*2.6)),0,u)
                yield 0
                continue
            # Catching the ball with the mouse cancels even a half-finished pull immediately.
            for _ in chase(g,ball):
                yield 0
                if not live() or ball.held:break
            else:
                caught += 1
                for _ in offer(g,ball):
                    yield 0
                    if not live() or ball.held:break
                else:break
        stage.pocket(ball,[SPACE,TIME,MIND])
        yield from g.home()
    finally:
        if stage.grab is ball:stage.grab = None
        ball.held = ball.grab = False
        ball.gone = True
        g.done()
