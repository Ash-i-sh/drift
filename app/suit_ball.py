"""Iron Man and the ball of `screen_play.fetch`: he watches it fly, goes after it, catches it, and brings it back in his hand.

`Glider` carries him, with the posture of `suit_flight`. A throw gets its time: he looks after the ball first, then picks a
place on its way (`plan`), best at the top of a bounce, and is there together with the ball. After the catch comes one of
`TRICKS`, then he flies to the pointer and holds the ball out until it is taken. He never throws it by himself.

Every part starts from the speed he has, and arms, view and posture are eased, so nothing about him jumps."""
import random
from math import atan2, cos, degrees, exp, hypot, pi, radians, sin
from motion import clamp, lerp, smooth
from suit_flight import Pilot, Wings, shortest
from suit_idle import blend
from performer import Follow

FAR = 300              # from here on he flies instead of running
LOOK = .55             # seconds he watches a throw before he leaves
CALM = 900.            # his speed when nothing presses
REST = (15,22,26)
CARRY = (26,74,96)     # the ball in front of him
SHOW = (150,172,176)   # high over his head
GIVE = (66,88,96)      # held out to the pointer
READY = (52,96,120)
SIDE = (-15,-22,-26)


class Glider:
    def __init__(self, stage):
        import suit_idle
        import suit_show
        self.stage,self.body = stage,stage.hero
        self.scene = suit_show.Scene(stage,'homeward',suit_idle)
        self.right,self.left = REST,SIDE
        self.lift = Follow((0.,),12.)  # over the floor of the next display, if it is higher
        self.limit,self.free = 0.,0.  # how much of the flying posture he has, and how busy his right hand is

    def take_off(self):
        """Down into the knees and up."""
        from suit_show import attach, take_off
        s,b,stage = self.scene,self.body,self.stage
        b.running = False
        b.vx = 0.
        if b.mode == 'floor' and abs(b.armour.walk.yaw) > .02:
            yield lambda:abs(b.armour.walk.yaw) < .03
        ground = b.mode == 'floor'
        take_off(stage)
        b.armour.float.snap(1.)
        s.base = b.x,b.y
        self.pilot = Pilot(b.x,b.y)
        s.wings = Wings(random.choice(('cruise','fist')))
        attach(stage,s)
        start = stage.clock
        while ground and (k:=(stage.clock-start)/.32) < 1:
            self.dress(REST,SIDE)
            s.ground = True
            s.duck = .5*sin(pi*k)
            s.thrust = .8*smooth(k*2-1)
            s.fly(0.)
            s.set_pose()
            yield 0
        s.ground = False
        if ground:
            stage.dust(b.x,stage.ground(b.x),6)
            self.pilot.vy,self.pilot.ay = -60.,-1500.

    def dress(self, right, left, soft=1.):
        s = self.scene
        s.t = -1.
        s.reset()
        self.right,self.left = blend(self.right,right,soft),blend(self.left,left,soft)
        s.right,s.left = self.right,self.left
        s.thrust = .42

    def inside(self, x, y, room=6):
        s,b = self.stage,self.body
        x = clamp(x,s.left+46,s.right-46)
        return x,clamp(y,64,s.ground(x)-b.foot*b.u-room)

    def pose(self, right, left, limit, arm, nod=0., yaw=0., change=None):
        """The picture for the place he has reached."""
        s,dt = self.scene,self.stage.dt
        p,b = self.pilot,self.body
        x,y = self.inside(p.x,p.y,0)[0],max(64.,p.y)
        if (x,y) != (p.x,p.y):
            p.vx *= x == p.x
            p.vy *= y == p.y
            p.x,p.y = x,y
        # The floor of the next display may be higher. He looks ahead and rises before he gets there. The way itself
        # stays as it is, so nothing stops him all of a sudden.
        ground,soon = (self.stage.ground(at)-b.foot*b.u for at in (x,x+.6*p.vx))
        y = min(y-self.lift.step((max(0.,y-min(ground,soon)),),dt)[0],ground)
        self.dress(right,left,1-exp(-dt*9))
        s.nod,s.yaw = nod,yaw
        if change:
            change(s)
        soft = 1-exp(-dt*9)
        self.limit += (limit-self.limit)*soft
        self.free += (arm-self.free)*soft
        self.sway = 3*sin(self.stage.clock*3.1)*(1-s.wings.amount)*self.limit
        s.base = x,y+self.sway
        s.cup = self.free
        s.fly(self.limit,1,self.free)
        s.set_pose()

    def step(self, goal, right=REST, left=SIDE, limit=1., nod=0., yaw=0., arm=0, top=CALM):
        """One frame of the way to a place. `arm` is 1 while the right hand is busy."""
        far = self.pilot.step(self.inside(*goal),self.stage.dt,top)
        self.pose(right,left,limit,arm,nod,yaw)
        return far

    def reach(self, goal, speed, left, right, other, limit=1., arm=0, land=False, **more):
        """One frame of the way that ends at `goal` at this speed. After the frame `left` seconds remain."""
        x,y = self.inside(*goal)
        # Close to the floor he comes in level.
        self.pilot.reach((x,y),(speed[0],speed[1] if y == goal[1] or land else 0.),left+self.stage.dt,self.stage.dt)
        self.pose(right,other,limit,arm,**more)

    def place(self, x, y, right, left, limit=1., arm=1, change=None):
        """One frame at a place that a trick has worked out."""
        self.pilot.put(x,y,self.stage.dt)
        self.pose(right,left,limit,arm,change=change)

    def face(self, side):
        """Turn the drawing round. The arms change places, so nothing is seen of it."""
        b = self.body
        if b.face != side:
            b.face = side
            self.right,self.left = tuple(-a for a in self.left),tuple(-a for a in self.right)

    def aim(self, x, y):
        """An arm that points to a place on the display."""
        b = self.body
        a = degrees(atan2(x-b.x,y-(b.y-9*b.u)))+b.turn.v
        # Of the two ways round the one closer to where the arm is, but never through the back.
        a = clamp(shortest(a*b.face,self.right[0]),-70,195)
        return a-7,a,a+3


def ahead(stage, ball, dt=1/100, long=4.5):
    """Where the ball will be: (seconds from now, x, y, speed, height over the floor). The same fall and bounces as `cast.Thing`."""
    from cast import G
    x,y,vx,vy = ball.x,ball.y,ball.vx,ball.vy
    half = min(ball.p.w,ball.p.h)*ball.u/2
    for n in range(int(long/dt)):
        low = stage.ground(x)-half
        yield n*dt,x,y,vx,vy,low-y
        vy += G*dt
        x += vx*dt
        y += vy*dt
        if y > low:
            y = low
            vy,vx = (-vy*ball.bounce,vx*.72) if vy > 90 else (0.,vx*exp(-dt*5))
        if not stage.left+ball.r < x < stage.right-ball.r:
            x = clamp(x,stage.left+ball.r,stage.right-ball.r)
            vx *= -.6


def plan(g, ball):
    """In how many seconds he meets it. As soon as he can without hurry, but rather at the top of a bounce than close to
    the floor or while it shoots past."""
    p = g.pilot
    best = None
    for t,x,y,vx,vy,high in ahead(g.stage,ball):
        way = hypot(x-p.x,y-p.y)
        need = max(.95,1.9*way/(1050+clamp((way-1000)*.4,0,800)))
        if t < need:
            continue
        cost = t+abs(vy)/650+.5*smooth((90-high)/90)
        if best is None or cost < best[0]:
            best = cost,t
        elif t > best[1]+1.2:
            break
    # The ball lies still long before he would get there.
    return best[1] if best else max(.95,1.9*hypot(x-p.x,y-p.y)/1850)


def follow(g, ball, long):
    """He stays where he is and looks after the ball. Before he leaves he leans that way."""
    stage,b = g.stage,g.body
    goal = g.pilot.x+g.pilot.vx*.25,g.pilot.y+g.pilot.vy*.25
    start = stage.clock
    while not ball.held and not ball.gone and (t:=stage.clock-start) < long:
        side = 1 if ball.x > b.x else -1
        k = smooth(t/.2)
        back = smooth((t-long+.3)/.3)
        ready = tuple(v*(1-.3*back) for v in READY)
        g.step((goal[0]-side*16*back,goal[1]+10*back),blend(REST,ready,k),blend(SIDE,tuple(-v for v in ready),k),
               nod=clamp((ball.y-b.y)*.03,-10,10)*side*b.face*k,yaw=.45*side*b.face*k)
        yield 0


def chase(g, ball):
    """After the ball, until it is in his hand. Ends early if the user takes it first."""
    stage,b = g.stage,g.body
    yield from follow(g,ball,max(.15,LOOK-ball.flying))
    if ball.held or ball.gone:
        return False
    until = stage.clock+plan(g,ball)
    side = 1 if ball.x > b.x else -1
    while not ball.held and not ball.gone:
        left = until-stage.clock
        x,y,vx,vy = ball.x,ball.y,ball.vx,ball.vy
        if left > 0:
            for t,x,y,vx,vy,_ in ahead(stage,ball,long=left+.02):
                pass
            side = 1 if x-g.pilot.x > 24 else -1 if x-g.pilot.x < -24 else side
        # The hands go out to the ball over the last stretch.
        out = smooth((.62-left)/.42)
        arm = g.aim(ball.x,ball.y)
        speed = clamp(.55*vx+side*110,-420,420),clamp(.25*vy,-120,120)
        g.reach((x-side*9*b.u,y+3*b.u),speed,max(left,.04),blend(REST,arm,out),blend(SIDE,(arm[0]-12,arm[1]-8,arm[2]-6),out*smooth(g.scene.wings.amount*2)),
                arm=out,limit=1-.25*out)
        yield 0
        if left <= stage.dt and not ball.held:
            return True
    return False


def clutch(g, ball, to, long=.2):
    """The ball into the right hand, while he glides on."""
    stage,b = g.stage,g.body
    a,start = (ball.x,ball.y),stage.clock
    v = clamp(ball.vx-g.pilot.vx,-500,500),clamp(ball.vy-g.pilot.vy,-500,500)
    ball.fixed,ball.front = True,True
    g.face(1 if to > b.x else -1)
    from_ = a[0]-b.x,a[1]-b.y
    vx,vy = g.pilot.vx,g.pilot.vy
    while not ball.held and (k:=(t:=stage.clock-start)/long) < 1:
        slow = 1-.6*k
        g.pilot.ax = g.pilot.ay = 0.
        g.pilot.vx,g.pilot.vy = vx*slow,vy*slow
        g.pilot.x += g.pilot.vx*stage.dt
        g.pilot.y += g.pilot.vy*stage.dt
        g.pose(CARRY,SIDE,.9,1.)
        x,y = cradle(b,ball)
        e,push = smooth(k),t*exp(-t/.05)
        ball.x,ball.y = lerp(b.x+from_[0]+v[0]*push,x,e),lerp(b.y+from_[1]+v[1]*push,y,e)
        yield 0


def cradle(body, ball):
    """The lower edge of the ball rests in the fingers, including through a roll."""
    x,y = body.hand()
    angle = body.armour.pose().arms[1][-2]
    # Above shoulder height he balances it over the fingertips.
    up = clamp(angle-9,25,90)
    bearing = radians(body.face*(90-up)+body.turn.v+body.tilt.v)
    return x+ball.r*sin(bearing),y-ball.r*cos(bearing)


def hold(g, ball):
    ball.x,ball.y = cradle(g.body,ball)
    ball.turn += (round(ball.turn/360)*360-ball.turn)*min(1.,g.stage.dt*5)


def landing(g, ball, colours):
    """Down on one knee and one fist, the ball held high."""
    stage,b = g.stage,g.body
    x = g.inside(g.pilot.x+clamp(g.pilot.vx*.5,-190,190),0)[0]
    y = stage.ground(x)-b.foot*b.u-6
    long = clamp((max(1.,y-g.pilot.y)/900)**.6,.5,1.15)
    start = stage.clock
    while not ball.held and (left:=long-(stage.clock-start)) > 0:
        near = smooth((.34-left)/.3)
        g.reach((x,y),(0.,330.),left,blend(CARRY,(84,120,132),near),blend(SIDE,(-46,-20,-8),near),limit=1-near,arm=1,land=True)
        hold(g,ball)
        yield 0
    if ball.held:
        return
    stage.dust(x,stage.ground(x),12)
    stage.spark(x,stage.ground(x)-6,10,('#ffffff','#88efff','#ffd98a'),230)
    start = stage.clock
    while not ball.held and (t:=stage.clock-start) < 1.75:
        # The knees take up the speed.
        k = (1-(1-clamp(t/.13))**2)*(1-smooth((t-1.05)/.6))
        up = smooth((t-.3)/.35)
        def kneel(s):
            s.lean,s.nod = -30*k,-16*k+26*k*up
            s.bob = 17*k
            s.legs = {side:tuple(lerp(u,v,k) for u,v in zip((side*7,side*2,side*3),(29,86,45) if side > 0 else (-83,11,0))) for side in (-1,1)}
            s.thrust = .42*smooth((t-1.2)/.4)
        g.place(x,y,blend((84,120,132),SHOW,up),blend(SIDE,(-14,-14,0),k),limit=0.,change=kneel)
        hold(g,ball)
        yield 0


def loop(g, ball, colours):
    """Once head over heels with the catch."""
    stage,b = g.stage,g.body
    # A little run first, so that he comes into it with speed.
    side = (1 if g.pilot.vx > 0 else -1) if abs(g.pilot.vx) > 60 else b.face
    r = min(40*b.u,(g.pilot.y-84)/2)
    if r < 20*b.u or not stage.left+r+150 < g.pilot.x+side*150 < stage.right-r-150:
        yield from raised(g,ball,colours)
        return
    pace = 50*r**.5
    start,run = stage.clock,.5
    goal = g.pilot.x+side*(abs(g.pilot.vx)+pace)*.25,g.pilot.y
    while not ball.held and (left:=run-(stage.clock-start)) > 0:
        g.reach(goal,(side*pace,0.),left,CARRY,SIDE,arm=1)
        hold(g,ball)
        yield 0
    x,y = goal
    start,long = start+run,2*pi*r/pace
    wings = g.scene.wings
    wings.side = side
    while not ball.held and (k:=(stage.clock-start)/long) < 1:
        wings.loop = True
        a = 2*pi*k
        g.place(x+side*r*sin(a),y-r*(1-cos(a)),blend(CARRY,(120,150,160),smooth(k*4)*smooth((1-k)*4)),SIDE)
        hold(g,ball)
        if k%.09 < stage.dt/long:
            stage.spark(ball.x,ball.y,2,colours,70)
        yield 0
    wings.loop = False


def raised(g, ball, colours):
    """The ball in the air, and a nod to the crowd."""
    stage,b = g.stage,g.body
    start = stage.clock
    x,y = g.inside(g.pilot.x+g.pilot.vx*.3,g.pilot.y-40)
    done = False
    while not ball.held and (t:=stage.clock-start) < 1.7:
        up = smooth((t-.15)/.4)
        beat = sin(max(0.,t-.55)*6)**2*smooth((t-.55)/.2)*(1-smooth((t-1.4)/.3))
        g.step((x,y-14*beat),blend(CARRY,SHOW,up),blend(SIDE,(-52,28,44),up),limit=1-.5*up,nod=-9*up*b.face,arm=1)
        hold(g,ball)
        if t > .55 and not done:
            done = True
            stage.spark(ball.x,ball.y,12,colours,190)
        yield 0


TRICKS = dict(landing=landing, loop=loop, raised=raised)


def bring(g, ball, wait=7.):
    """To the pointer with the ball, and hold it out. True as soon as it is taken."""
    stage,b = g.stage,g.body
    waited = 0.
    goal = None
    while not ball.held:
        x,y = stage.pointer()
        x,y = clamp(x,stage.left+20,stage.right-20),clamp(y,60,stage.ground(clamp(x,stage.left+1,stage.right-1))-30)
        # The right hand is on the side he faces, so he stops short of the pointer on the other side.
        gap = 34*b.u*b.face
        spot = x-gap if stage.left+46 < x-gap < stage.right-46 else x+gap
        # He stays where he is while the pointer comes for the ball.
        if goal is None or hypot(ball.x-x,ball.y-y) > 260:
            goal = spot,y+14
        far = hypot(goal[0]-g.pilot.x,goal[1]-g.pilot.y)
        here = 1-smooth((far-30)/120)
        side = 1 if x > g.pilot.x else -1
        if far < 40:
            waited += stage.dt
        # Now and then he lifts it a little: here you are.
        beat = max(0.,sin(waited*2.6))**6*9*here
        give = tuple(v+beat for v in GIVE)
        g.step(goal,blend(CARRY,give,here),blend(SIDE,(-34,-22,-20),here),nod=side*b.face*4*here,yaw=.36*side*b.face*here,arm=1,
               top=CALM+clamp((far-1000)*.35,0,500))
        hold(g,ball)
        if waited > wait:
            return False
        yield 0
    return True


def watch(g, ball):
    """The user has the ball. He keeps out of the way, and never lets it out of his eyes."""
    stage,b = g.stage,g.body
    ball.fixed = ball.front = False
    goal = g.pilot.x,g.pilot.y
    while ball.held:
        dx,dy = ball.x-g.pilot.x,ball.y-g.pilot.y
        far = hypot(dx,dy)
        side = 1 if dx > 0 else -1
        if far < 120 or far > 620:
            goal = g.inside(ball.x-side*230,ball.y+20)
        g.step(goal,READY,tuple(-v for v in READY),nod=clamp(dy*.05,-9,9)*side*b.face,yaw=.4*side*b.face,top=620.)
        yield 0


def game(stage, ball, islands, colours, first):
    """From his first flight to his way home. `first` is true if he has already picked the ball up on foot."""
    from suit_show import attach, home
    b = stage.hero
    g = Glider(stage)
    order = random.sample(sorted(TRICKS),len(TRICKS))
    caught = 0
    try:
        if first:
            ball.fixed = ball.front = True
        for _ in g.take_off():
            if first:
                hold(g,ball)
            yield _
        while caught < 6 and not ball.gone and all(stage.shares(i) for i in islands):
            if ball.held:
                yield from watch(g,ball)
                continue
            if not first:
                if not (yield from chase(g,ball)):
                    continue
                yield from clutch(g,ball,stage.pointer()[0])
                stage.spark(ball.x,ball.y,8,colours,150)
                if ball.held:
                    continue
                name = order[caught%len(order)]
                yield from TRICKS[name](g,ball,colours)
                if ball.held:
                    continue
            first = False
            caught += 1
            if not (yield from bring(g,ball)):
                break
        ball.grab = ball.held = False
        if stage.grab is ball:
            stage.grab = None
        stage.pocket(ball,colours)
        yield from home(stage,g.scene)
    finally:
        attach(stage,None)
        if b.mode == 'show':
            # Interrupted: he drops, and comes back like after any other fall.
            b.mode = 'air'
            b.vx = b.vy = 0.
        b.turn.snap(0)
        b.tilt.snap(0)
        stage.idle()
    yield .35
