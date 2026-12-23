"""Chase a user's throw on a web, reel the ball to the palm, then offer it without letting go."""
from math import dist, pi, sin
from motion import clamp, smooth
from spider import Swing, mix, SILK
from suit_ball import ahead


def intercept(g,ball):
    """Aim for the first reachable bounce. A wrist web covers the last few body lengths."""
    for t,x,y,vx,vy,high in ahead(g.s,ball):
        travel = dist(g.center,(x,y))
        if t > .2+max(.6,travel/1150+.38) and (vy>-130 or high<30):
            break
    side = 1 if x>g.center[0] else -1
    # Keep a little room to shoot on a short throw, too.
    return g.inside(x-side*91,y-91)


def palm(g,ball):
    x,y = g.b.hand()
    return x,y-ball.r*.76


def collect(g,ball):
    s = g.s
    # Wait for the throw, follow its predicted path, then correct for bounces off a screen edge.
    while ball.flying<.35:
        g.b.look.to = clamp((ball.x-g.center[0])/160,-1,1)
        yield 0
    yield from g.move(intercept(g,ball))
    if dist(g.center,(ball.x,ball.y))>370:
        yield from g.move(intercept(g,ball))
    side = 1 if ball.x>g.center[0] else -1
    for u in g.frames(.23):
        g.pose('web-snag',g.center,side*6*sin(pi*u),side)
        g.web.lines.append((g.joint('carry'),(ball.x,ball.y),u))
        yield 0
    # The ball is still physical until the strand actually reaches it.
    origin = ball.x,ball.y
    ball.fixed = ball.front = True
    ball.vx = ball.vy = ball.spin = 0.
    s.spark(*origin,8,SILK,150)
    for u in g.frames(.31+min(.3,dist(origin,g.center)/930)):
        g.pose('web-snag' if u<.5 else 'web-carry',g.center,-side*9*sin(pi*u),side)
        # Aim at the receiving palm throughout the change of pose.
        end = g.point(*s.c.parts.point('web-carry','carry'))
        ball.x,ball.y = mix(origin,(end[0],end[1]-ball.r*.76),smooth(u))
        ball.y -= 19*sin(pi*u)
        g.web.net = (ball.x,ball.y,1-smooth((u-.48)/.52))
        g.web.lines.append((g.joint('carry'),(ball.x,ball.y),1-smooth((u-.48)/.52)))
        yield 0
    s.spark(ball.x,ball.y,7,SILK,115)


def deliver(g,ball,n):
    s = g.s
    # A little victory swing, alternating a side-to-side sway with a higher lift.
    x,y = g.center
    for u in g.frames(.59):
        reach = sin(u*pi)
        g.pose('web-carry',g.inside(x+12*sin(2*pi*u),y-(34 if n%2 else 12)*reach),
               -g.b.face*(17 if n%2 else 9)*reach,g.b.face)
        yield 0
    start = s.clock
    waited = 0.
    goal = None
    while waited<7 and s.clock-start<15:
        x,y = s.pointer()
        # Hold still as the pointer approaches. Recast only if the user moves away.
        if goal is None or dist((x,y),goal)>240:
            goal = x,y
            dest = g.inside(x-g.b.face*74,y+21)
            if dist(dest,g.center)>45:
                yield from g.move(dest,carry=True)
            at = g.center
        g.pose('web-carry',(at[0],at[1]-4*sin(waited*3)),0,g.b.face)
        waited += s.dt
        yield 0


def game(stage,ball,islands):
    """Grabbing the ball at any point interrupts a shot, a catch or a return immediately."""
    swing = Swing(stage)
    idle = caught = 0
    thrown = False
    try:
        while idle<9 and caught<6 and not ball.gone and all(stage.shares(i) for i in islands):
            if ball.held:
                thrown = True
                idle = 0.
                ball.fixed = ball.front = False
                # Let the player take it even in mid-reel. The old web must not
                # remain on screen or follow the cursor into the next throw.
                swing.pose('invert' if swing.inverted else 'hang',swing.center,swing.angle,swing.b.face)
                stage.hero.look.to = clamp((ball.x-swing.center[0])/160,-1,1)
                yield 0
            elif not thrown:
                idle += stage.dt
                yield 0
            else:
                for _ in collect(swing,ball):
                    yield 0
                    if ball.held or ball.gone or not all(stage.shares(i) for i in islands):
                        break
                else:
                    caught += 1
                    for _ in deliver(swing,ball,caught):
                        ball.x,ball.y = palm(swing,ball)
                        yield 0
                        if ball.held or ball.gone or not all(stage.shares(i) for i in islands):
                            break
                    else:
                        break
        stage.pocket(ball,SILK)
        yield from swing.home()
    finally:
        if stage.grab is ball:
            stage.grab = None
        ball.held = ball.grab = False
        ball.gone = True
        swing.close()
