"""The companion on the stage as the performer of a show from `screen_play`.

A show says where the companion is and what its arms do (`Pose`). A performer turns that into the companion's own
movement. The performer supplies the hand or weapon position for each effect.
Characters with their own travel use jets, webs, portals or flight. The others swing from the notch."""
from math import ceil, atan2, cos, degrees, hypot, radians, sin
from types import SimpleNamespace
from PySide6.QtCore import QRectF
from PySide6.QtGui import QRegion
from armour import ORIGIN, UNIT, hinge
from motion import clamp, lerp, smooth
from suit_flight import Wings
from suit_idle import blend

REST = (15,22,26)
TALL = .135        # height on the display, as a part of the display's height


class Pose:
    """Angles are 0 towards the feet, 90 towards `side` and 180 up. `aim` is a place for the working hand instead."""
    def __init__(self, x, y, side=1, front=REST, back=(-15,-22,-26), aim=None, tilt=0., lean=0., nod=0., yaw=0., grip=0., light=0., on=1., idle=False):
        self.x,self.y,self.side = x,y,side
        self.front,self.back,self.aim = front,back,aim
        self.tilt,self.lean,self.nod,self.yaw = tilt,lean,nod,yaw
        self.grip,self.light = grip,light
        self.idle = idle  # the hand has nothing to do, and is free for the flight
        self.on = on  # 0 at rest, 1 in the middle of the show


def hoverer(look):
    """The same painted suit or platform supports these actors between shows."""
    if look.id=='thor':
        from thor import Asgardian, ready
        if ready(look):return Asgardian
    if look.id=='superman':
        from superman import Kryptonian, ready
        if ready(look):return Kryptonian
    if look.id=='doctor-strange':
        from strange import Sorcerer, ready
        if ready(look):return Sorcerer
    if look.id=='scarlet-witch':
        from scarlet import Witch, ready
        if ready(look):return Witch
    if look.id=='doctor-doom':
        from doom import Monarch, ready
        if ready(look):return Monarch
    if look.id=='thanos':
        from thanos import Gauntlet, ready
        if ready(look):return Gauntlet


def performer(stage):
    if actor:=hoverer(stage.c):return actor(stage)
    if stage.c.id=='spider-man-stark':
        from spider_games import WebPlayer, ready
        if ready(stage.c):return WebPlayer(stage)
    return Flyer(stage) if stage.hero.armour and stage.hovers else Swinger(stage)


class Follow:
    """Numbers that go where they are told without a jump in place or speed."""
    def __init__(self, start, pace):
        self.now,self.speed,self.pace = tuple(start),(0.,)*len(start),pace

    def step(self, goal, dt):
        w = self.pace
        n = max(1,ceil(dt/.01))
        h = dt/n
        for _ in range(n):
            self.speed = tuple(v+((b-a)*w*w-2*w*v)*h for a,b,v in zip(self.now,goal,self.speed))
            self.now = tuple(a+v*h for a,v in zip(self.now,self.speed))
        return self.now


class Flyer:
    """Iron Man. The arms, the head and the jets are those of his own scenes."""
    glow = '#88efff'

    def __init__(self, stage):
        import suit_display
        import suit_show
        if stage.c.id=='iron-man':
            from gadget_games import Salvo
            from screen_play import KINDS
            self.games = dict(KINDS,bubbles=Salvo)
        self.stage,self.body = stage,stage.hero
        self.start = self.body.x,self.body.y
        suit_show.take_off(stage)
        self.body.face = 1

        class Scene(suit_display.Scene):
            def effects(self, p, front):
                if not front:
                    p.save()
                    p.setWorldTransform(self.matrix(),True)
                    self.exhaust(p)
                    p.restore()

            def region(self):
                b,z = self.body,self.size
                return QRegion(QRectF(b.x-62*z-40,b.y-62*z-40,124*z+80,136*z+80).toAlignedRect())

        self.scene = Scene(stage,'show',SimpleNamespace(DURATIONS={'show':0.},GROUND=(),HOVER=('show',)))
        self.scale = UNIT*self.body.u*self.scene.full  # display pixels per pixel of the 240 high suit
        self.right,self.left = REST,tuple(-a for a in REST)
        self.wings = self.scene.wings = Wings(scale=1.1)
        # He follows what a show asks for like something with weight: place, arms and bearing.
        self.place = Follow(self.start,15.)
        self.arms = Follow((*self.right,*self.left),25.)
        self.bearing = Follow((0.,)*4,16.)
        self.side = 1.  # which hand works: passing something to the other one takes a moment
        suit_show.attach(stage,self.scene)

    def take(self, pose, t, dt):
        s,rig = self.scene,self.body.armour
        flight = self.wings.amount
        s.t = t
        s.reset()
        s.size = lerp(1.,s.full,smooth(t/1.2))
        s.base = self.place.step((pose.x,pose.y),dt)
        tilt,s.lean,s.nod,s.yaw = self.bearing.step((pose.tilt*pose.on,*(v*pose.side*pose.on for v in (pose.lean,pose.nod,pose.yaw))),dt)
        s.roll = tilt*(1-flight)
        s.work = pose.side
        s.push = pose.on if pose.aim is not None and not pose.grip else 0.
        s.fold = pose.grip*pose.on
        s.light = pose.light*pose.on
        s.thrust = .42
        # The arm that works stays free on the way. The other one, the body and the legs follow the path.
        work = pose.side if pose.on > .3 and not pose.idle else 0
        s.right,s.left = self.right,self.left
        s.fly(1.,work)
        s.set_pose()
        front = pose.front
        if pose.aim is not None:
            front = self.towards(pose.aim,pose.side,rig.pose().arms[pose.side][0])
        rest = blend(REST,front,pose.on),blend(tuple(-a for a in REST),pose.back,pose.on)
        # He is seen from the front, so he works with the hand on the side he turns to.
        right,left = (rest if pose.side>0 else (tuple(-a for a in rest[1]),tuple(-a for a in rest[0])))
        right,left = self.wings.reach(1,right),self.wings.reach(-1,left)
        # Limit the lead on a sudden hand-off. Keep the shoulder on its
        # anatomical arc even if the target circles him repeatedly.
        goal = tuple(a+clamp(b-a,-62,62) for a,b in zip(self.arms.now,(*right,*left)))
        arms = self.arms.step(goal,dt)
        self.right,self.left = arms[:3],arms[3:]
        s.right,s.left = self.right,self.left
        self.side += (pose.side-self.side)*min(1.,dt*18)
        s.set_pose()

    def towards(self, place, side, shoulder):
        x,y = self.scene.to_local(*place)
        z = UNIT*self.body.u
        dx,dy = ORIGIN[0]+x/z-shoulder[0],ORIGIN[1]+y/z-shoulder[1]
        far = hypot(dx,dy) or 1.
        k = clamp(far,16,47)/far
        upper,lower = (side*a for a in hinge(shoulder,(shoulder[0]+dx*k,shoulder[1]+dy*k),24,25,side))
        # Straight up is 180 from both sides. The seam lies behind the back, where the arm does not go.
        upper,lower = ((a+90)%360-90 for a in (upper,lower))
        return upper,lower,lower

    def hand(self):
        k = .5+.5*self.side
        return tuple(lerp(a,b,k) for a,b in zip(*(self.scene.world(self.scene.hand(side)) for side in (-1,1))))

    def home(self):
        from suit_show import home
        yield from home(self.stage,self.scene)

    def done(self):
        from suit_show import attach
        attach(self.stage,None)
        b = self.body
        if b.mode == 'show':
            # Cut short: he drops, and comes back like after any other fall.
            b.mode = 'air'
            b.vx = b.vy = 0.
        b.scale.snap(1.)
        b.turn.snap(0)
        b.tilt.snap(0)
        self.stage.idle()


class Swinger:
    """Any other companion: the line grows and carries it over the display."""
    glow = '#fff0b8'

    def __init__(self, stage):
        if stage.c.id=='batman':
            from gadget_games import Ricochet
            from screen_play import KINDS
            self.games = dict(KINDS,bubbles=Ricochet)
        self.stage,self.body = stage,stage.hero
        b = self.body
        self.full = clamp(stage.floor*TALL/(24*b.u),1.,1.5)
        self.scale = 8.8*b.u*self.full/58
        # Shows place the middle of the body. The line ends above it.
        self.drop = b.y-stage.gy
        self.start = b.x,b.y
        self.docks = stage.displays()
        self.pivot = stage.anchor()
        self.reach = 0.

    def hold(self, x, y, dt):
        """Where the line is held: at the notch of the display the companion is on. It slides over when that changes."""
        s = self.stage
        if len(self.docks) < 2:
            return
        out = lambda q:hypot(x-clamp(x,q[0],q[0]+q[2]),y-clamp(y,q[1],q[1]+q[3]))
        island = min(self.docks,key=lambda row:out(row[1]))[0]
        goal = s.dock(island) if island is not s.i and s.shares(island) else s.anchor()
        k = min(1.,dt*5)
        s.pivot = self.pivot = tuple(lerp(a,b,k) for a,b in zip(self.pivot,goal))

    def take(self, pose, t, dt):
        s,b = self.stage,self.body
        self.hold(pose.x,pose.y,dt)
        size = lerp(1.,self.full,smooth(t/1.2))
        b.scale.snap(size)
        s.gx,s.gy = pose.x,pose.y-self.drop*size
        s.gvx = s.gvy = 0.
        ax,ay = s.rope_anchor()
        s.len.snap(max(12.,hypot(s.gx-ax,s.gy-ay)))
        s.towards(pose.side)
        s.hang()
        if pose.on < .05:
            s.idle()
            self.reach = 0.
            return
        if b.c.id=='spider-man-stark' and b.stance=='invert' and b.c.parts and 'invert-release' in b.c.parts.motion:
            # Keep his supporting hand on the web while the other hand works.
            goal = 0. if pose.idle else pose.on*(.84+.16*sin(t*5))
            self.reach += clamp(goal-self.reach,-dt*4,dt*4)
            b.sprite_action = ('invert-release',self.reach) if self.reach>.05 else None
            return
        t = radians(b.turn.v+b.tilt.v)
        x,y = b.spot(3,-6)
        for n in (0,1):
            a = radians(pose.front[n])
            dx,dy = (pose.side*sin(a),cos(a)) if pose.aim is None else (pose.aim[0]-x,pose.aim[1]-y)
            joint = b.joints[n]
            angle = degrees(atan2((dx*cos(t)+dy*sin(t))*b.face,-dx*sin(t)+dy*cos(t)))
            joint.to = joint.v+(angle-joint.v+180)%360-180

    def hand(self):
        return self.body.hand()

    def home(self):
        # Reeled in at an even pace. Left to the spring, a line this long would throw it over the top.
        s,b = self.stage,self.body
        s.idle()
        x,y,size,start = s.gx,s.gy,b.scale.v,s.clock
        ax,ay = s.anchor()
        far = hypot(x-ax,y-ay-s.want)
        length = clamp(far/800,.7,1.45)+max(0.,far-1500)/2600  # longer from another display
        held = s.pivot
        while (k:=(s.clock-start)/length) < 1:
            e = smooth(k)
            if held:
                s.pivot = tuple(lerp(a,b,smooth(k*1.25)) for a,b in zip(held,s.anchor()))
            ax,ay = s.rope_anchor()
            s.gx,s.gy = lerp(x,ax,e),lerp(y,ay+s.want,e)
            s.gvx = s.gvy = 0.
            s.len.snap(max(12.,hypot(s.gx-ax,s.gy-ay)))
            b.scale.snap(lerp(size,1.,e))
            yield 0

    def done(self):
        s = self.stage
        s.pivot = None
        if not s.left <= s.gx <= s.right:
            # Cut short on another display, where nothing is painted any more: it swings home from the edge of its own.
            s.gx,s.gy = clamp(s.gx,s.left,s.right),clamp(s.gy,60,s.floor-60)
            s.gvx = s.gvy = 0.
            s.len.snap(max(12.,hypot(s.gx-s.anchor()[0],s.gy-s.anchor()[1])))
            s.join()
        s.len.to = s.want
        self.body.scale.to = 1.
        self.body.look.to = 0.
        s.idle()
