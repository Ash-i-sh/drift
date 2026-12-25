"""What keeps the suit alive between two moves and inside every one of them.

`Life` belongs to one `Armour`. It hovers him with small corrections (he leans first, a boot answers, only then does he
move), carries every change of pose over instead of cutting, lets shoulder plates, legs and idle hands arrive late, turns
the head calmly after the pointer, dims and flares the eyes and the reactor, and tends the flames of boots and palms. On
the ground he rests on one leg and then on the other. The scenes, their poses and their times stay as they are: everything here is added on top and is zero until `step` runs, so a still picture is the plain pose.

Below that is how a bent torso and the lights are painted. Angles as in `armour`: 0 to the feet, positive to the side he
faces. Lengths are pixels of the 240 high suit, except for the hover, which is in display pixels."""
from math import ceil, cos, exp, hypot, radians, sin
import random
from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QImage, QPainter, QRadialGradient, QTransform
from motion import clamp, lerp, smooth

SIDES = (-1,1)
WAIST = 118-144, 149-144   # between these rows, seen from the pivot of the chest, the belly bends
HIPS = 155-144


def near(angle):
    """The same turn, the short way round."""
    return (angle+180)%360-180


class Late:
    """A value that follows another one with a delay and swings past it once."""
    def __init__(self, pace, damp, value=None):
        self.pace,self.damp = pace,damp
        self.at,self.speed = value,0.

    def step(self, goal, dt):
        if self.at is None:
            self.at = goal
        n = max(1,ceil(dt/.006))
        h = dt/n
        for _ in range(n):
            self.speed += ((goal-self.at)*self.pace**2-2*self.damp*self.pace*self.speed)*h
            self.at += self.speed*h
        return self.at


# How a joint finds its new place after a change of scene. A hand swings past it a little, the body does not.
EASE = dict(lean=(13.,.85), head=(12.,.75), yaw=(12.,1.), turn=(14.,1.), upper=(15.,.8), lower=(14.,.62), hand=(14.,.5),
            thigh=(13.,.8), shin=(12.,.62), toe=(12.,.5), roll=(26.,.95), flex=(26.,.95), curl=(24.,.95))
# Three of them are no angles: they go from -1 to 1.
SMALL = dict(yaw=.02, turn=.02, curl=.02)
THRUST = .34    # what the boots give while he hovers
# In these scenes somebody else holds him, or the scene itself says when the boots burn.
COLD = {'battle','assembly','suit_up','invert_suit'}


def apart(name, value):
    return value if name in SMALL else near(value)


class Life:
    def __init__(self, rig):
        self.rig = rig
        self.body = rig.body
        self.rng = random.Random(11)   # his own dice: the order of his adventures does not depend on them
        # What the pose asks for, what is shown, how fast that moved, and what is left of the last change.
        self.raw,self.shown,self.before,self.speeds,self.rest = {},{},{},{},{}
        self.key = None
        self.asked,self.pace = {},{}
        # Hovering.
        self.x = self.y = self.vx = self.vy = 0.
        self.lean = Late(10.,.75,0.)
        self.goal = 0.,0.
        self.turn_at = 1.5
        self.jets = {side:Late(26.,.8,1.) for side in SIDES}
        # What arrives late.
        self.caps = {side:Late(15.,.42) for side in SIDES}
        self.trail = Late(8.5,.42,0.)
        self.lift = Late(9.,.5,0.)
        self.place = None
        self.speed = 0.,0.
        # Looking.
        self.gaze = Late(5.,1.,0.)
        self.pitch = Late(5.,1.,0.)
        self.want = 0.,0.
        self.look_at = 0.
        self.keen = True
        # Flames: length and width at each boot, and the strength of each palm.
        self.fire = {side:(0.,0.) for side in SIDES}
        self.palm = {side:0. for side in SIDES}
        self.burnt = None
        self.steady = {side:Late(9.,.8,0.) for side in SIDES}
        self.hold = {side:-9. for side in SIDES}
        # Standing.
        self.weight = Late(5.,.8,0.)
        self.dip = Late(13.,.62,0.)
        self.loose = Late(6.5,.32,0.)
        self.hip = {side:Late(7.,.8,0.) for side in SIDES}
        self.leg = self.rests = 0
        self.stood = self.shift_at = 0.
        # Light.
        self.eyes = self.core = 0.
        self.spark = 0.
        # Hands: the way each one is painted, and the one it is changing from.
        self.grips = {}
        self.views = {}
        self.squeeze = {side:Late(13.,.7,0.) for side in SIDES}
        self.closing = {side:-9. for side in SIDES}
        self.fist_at = 3.

    # Every change of pose
    def blend(self, name, value, side=0, hold=False):
        """The value to show for one the pose asks for. `hold` is for a hand on the line, which must stay where it is."""
        key = name,side
        self.raw[key] = value
        if hold:
            self.rest.pop(key,None)
        elif key in self.rest:
            value += self.rest[key][0]
        self.shown[key] = value
        return value

    def context(self):
        """What decides about the pose. When it changes, the new pose may be anywhere."""
        b,scene = self.body,self.rig.scene
        if self.rig.walk.active() or scene and scene.edge_walk:
            return ('walk',)
        return (b.mode,b.sprite_action[0] if b.sprite_action else '',id(scene) if scene else 0,bool(scene and scene.t<0),
                b.mode=='air' and b.stance=='flail',b.s.grab is b)

    def carry(self, dt):
        """Start every joint of a new pose from where it is and how it moves, and let the difference die away."""
        for key,(off,speed) in list(self.rest.items()):
            w,z = EASE[key[0]]
            n = max(1,ceil(dt/.006))
            h = dt/n
            for _ in range(n):
                speed += (-off*w*w-2*z*w*speed)*h
                off += speed*h
            if abs(off)+abs(speed)*.05 < .05*SMALL.get(key[0],1.):
                del self.rest[key]
            else:
                self.rest[key] = off,speed
        key = self.context()
        if key != self.key:
            if self.key is not None:
                if self.key[0]=='air' and key==('walk',):
                    self.dip.speed += 290.   # the knees take the landing
                fresh = self.sample()
                for k,value in fresh.items():
                    if k in self.before:
                        speed = clamp(self.speeds.get(k,0.),-420.,420.)
                        off = apart(k[0],self.before[k]+(0. if k[0] in SMALL else speed*dt)-value)
                        if abs(off) > .4*SMALL.get(k[0],1.):
                            self.rest[k] = off,speed*.5
            self.key = key
            self.asked,self.pace = {},{}
        now = self.sample(True)
        if self.jumped(dt):
            now = self.sample(True)
        self.speeds = {k:near(v-self.before[k])/dt for k,v in now.items() if k in self.before} if dt > 0 else {}
        self.before = now

    def jumped(self, dt):
        """Inside a scene a pose may also change from one picture to the next. The body never does, so what is missing is
        added and dies away like at the start of a scene."""
        asked = {} if self.key==('walk',) or dt <= 0 else dict(self.raw)
        pace,found = {},False
        for k,value in asked.items():
            if k not in self.asked:
                continue
            step = apart(k[0],value-self.asked[k])
            odd = step-self.pace[k]*dt if k in self.pace else 0.
            if abs(odd) > (6+380*dt)*SMALL.get(k[0],1.):
                off,speed = self.rest.get(k,(0.,0.))
                # At once on its way, so that a blow still lands in time, but never shot out like a spring.
                most = 260*SMALL.get(k[0],1.)
                self.rest[k] = off-odd,speed+clamp(8*odd,-most,most)
                found = True   # how fast it goes on is only known from the next picture
            else:
                pace[k] = step/dt
        self.asked,self.pace = asked,pace
        return found

    def sample(self, shown=False):
        rig = self.rig
        if self.context()==('walk',):
            return rig.walk.joints()
        if not rig.active():
            return {}
        rig.stamp = None
        rig.pose()
        return dict(self.shown if shown else self.raw)

    # Hovering
    def balance(self, dt):
        """A small pilot in his boots. It holds a place that wanders a little, and it can only push along his body."""
        b,free = self.body,clamp(self.rig.float.v)
        t = b.s.clock
        if t >= self.turn_at:
            self.turn_at = t+self.rng.uniform(1.5,3.3)
            side = -1 if self.goal[0] > 0 else 1
            self.goal = side*self.rng.uniform(1.5,7.),self.rng.uniform(-3.2,3.2)
            if self.rng.random() < .3:
                # A breath of air. It pushes him first, and he answers, with a palm as well.
                push = self.rng.choice((-1,1))
                self.vx += push*self.rng.uniform(12,20)
                self.hold[push*b.face] = t+.12
        calm = b.mode=='rope' and b.s.grab is not b
        gx,gy = self.goal if calm else (0.,0.)
        # What he wants is a slope of the body. The slope takes its time, and only the slope moves him.
        ax = clamp(11*(gx-self.x)-5.2*self.vx,-95,95)
        ay = clamp(13*(gy-self.y)-6.5*self.vy,-80,80)
        lean = self.lean.step(ax*.13,dt)
        self.vx += lean/.13*dt
        self.vy += ay*dt
        self.x += self.vx*dt
        self.y += self.vy*dt
        flicker = .05*sin(t*7.3)+.04*sin(t*11.9+1)
        for side,jet in self.jets.items():
            # To move to the right the left boot pushes harder, and a drop in height calls both.
            jet.step(1+flicker*side+free*(clamp(-side*b.face*self.lean.speed*.016,-.45,.75)-ay*.007),dt)

    def jet(self, side):
        return clamp(self.jets[side].at,.25,2.4)

    def steadies(self, dt):
        """The palm on the side he is pushed to turns down and gives a short blast."""
        b = self.body
        calm = b.mode=='rope' and not b.sprite_action and not self.rig.scene and b.s.grab is not b
        for side,late in self.steady.items():
            late.step(float(calm and 0 <= b.s.clock-self.hold[side] < .62),dt)

    def drop(self):
        """How fast he falls, -1 to 1, how far he is into braking above the ground, and how much fire that needs, 0 to 1.
        The fall itself is not touched."""
        b = self.body
        left = b.s.ground(b.x)-b.foot*b.u*b.scale.v-b.y
        soon = left/b.vy if b.vy > 200 else 9.
        brake = smooth((.36-soon)/.19)
        return clamp(b.vy/850,-1,1),brake,brake*smooth((soon-.03)/.07)

    # Flames
    def wanted(self, side):
        """Length and width of the flame at a boot, as the moment asks for them."""
        rig,b,s = self.rig,self.body,self.rig.scene
        hover = THRUST*clamp(rig.float.v)
        jet = self.jet(side)
        if s:
            want = s.thrust if s.jets is None else s.jets[side]
            if s.jets is None and s.t >= 0 and not s.ground and s.key not in COLD:
                want = max(want,hover*clamp(s.alpha))   # nobody hangs in the air on cold boots
            want *= 1+.35*(jet-1)
            return want,want
        if b.mode in ('rope','fly'):
            if b.mode=='fly':
                hover *= clamp(1-3.*b.jet)   # `do_repulsor` paints the big flames itself. These carry him until they burn
            return hover*jet,hover*(.6+.4*jet)
        if b.mode=='air' and rig.active() and b.stance!='flail':
            fast,_,brake = self.drop()
            push = max(.95*brake,.5*clamp(-fast))
            return push,.8*push
        return 0.,0.

    def burn(self, dt):
        """No flame starts or ends from one picture to the next, whichever scene begins or is over."""
        rig,b = self.rig,self.body
        exact = b.mode=='air' or rig.scene and rig.scene.jets is not None   # a boot that stutters must stutter
        power = rig.power if rig.active() and rig.stamp else {}
        def near(now, want, up, down):
            return now+(want-now)*(1-exp(-dt*(up if want > now else down)))
        for side in SIDES:
            up,down = (90,60) if exact else (34,15)
            self.fire[side] = tuple(near(a,c,up,down) for a,c in zip(self.fire[side],self.wanted(side)))
            self.palm[side] = near(self.palm[side],0. if b.mode=='fly' else power.get(side,0.),*((90,60) if b.mode=='air' else (45,17)))
        self.burnt = b.s.clock

    def flame(self, side):
        # A still picture, or a second display that only borrows him, shows what the pose asks for.
        return self.fire[side] if self.burnt==self.body.s.clock else self.wanted(side)

    def blast(self, side):
        return self.palm[side] if self.burnt==self.body.s.clock and self.body.mode!='fly' else self.rig.power.get(side,0.)

    # Standing
    def still(self):
        walk = self.rig.walk
        return self.key==('walk',) and walk.active() and not self.body.running and walk.strength < .06

    def stand(self, dt):
        """Nobody stands on both legs alike. The weight goes over to one side, the shoulders answer, the arms swing after,
        and when it takes long a hand comes to the hip."""
        now,still = self.body.s.clock,self.still()
        if not still:
            self.stood,self.shift_at,self.leg,self.rests = now,now+.35,0,0
            if self.key==('walk',):
                self.keen,self.look_at = True,now+2.5
        elif now >= self.shift_at:
            self.shift_at = now+self.rng.uniform(2.1,3.6)
            self.leg = -self.leg or self.rng.choice(SIDES)
            self.rests = self.leg if now-self.stood > 1. and not self.rig.walk.control and self.rng.random() < .6 else 0
        self.weight.step(self.leg,dt)
        self.dip.step(0.,dt)
        self.loose.step(self.leg,dt)
        for side,late in self.hip.items():
            late.step(float(self.rests==side),dt)

    def shift(self):
        """How far the hips have gone over to a side, -1 to 1, as long as he stands."""
        walk = self.rig.walk
        return self.weight.at*(1-clamp(walk.strength*4))*(1-.6*clamp(abs(walk.yaw)))

    # Looking
    def watch(self, dt):
        s,b = self.body.s,self.body
        standing = self.still() and not self.rig.walk.control
        idle = b.mode=='rope' and not b.sprite_action and not self.rig.scene and s.grab is not b or standing
        if s.clock >= self.look_at:
            self.look_at = s.clock+self.rng.uniform(2.2,4.6)
            glance = self.rng.choice((-.42,-.3,0.,0.,.3,.42))
            self.want = glance*b.face,self.rng.uniform(-.5,.5)
            self.keen = not self.keen
        yaw,pitch = self.want
        mouse = getattr(s,'mouse',None)
        if mouse and mouse!=(0.,0.) and getattr(s,'mousestill',9.) < 5.:
            dx,dy = mouse[0]-b.x,mouse[1]-(b.y-15*b.u)
            far = hypot(dx,dy)
            if far > 26:
                yaw,pitch = .46*clamp(dx/180,-1,1),clamp(dy/260,-1,1)
        if standing:
            # A ball on the ground is more interesting than the pointer. While it waits for a throw he looks from one to the other.
            ball = next((a for a in s.things if getattr(a,'grab',False)),None)
            if ball:
                to = clamp((ball.x-b.x)/90,-1,1) if self.keen or ball.held or not ball.landed else 0.
            else:
                to = b.look.to
            if abs(to) > .05:
                yaw,pitch = .46*clamp(1.6*to,-1,1),.6
        k = float(idle)
        self.gaze.step(yaw*k,dt)
        self.pitch.step(pitch*k,dt)

    def yaw(self):
        return self.gaze.at*self.body.face

    # What arrives late
    def drag(self, dt):
        """Legs and idle arms have weight: they stay behind when he starts and swing on when he stops."""
        b = self.body
        if self.place is None or dt <= 0 or hypot(b.x-self.place[0],b.y-self.place[1]) > 160:
            self.place,self.speed = (b.x,b.y),(0.,0.)
        vx,vy = (b.x-self.place[0])/dt if dt > 0 else 0.,(b.y-self.place[1])/dt if dt > 0 else 0.
        self.place = b.x,b.y
        k = 1-exp(-dt*16)
        old = self.speed
        self.speed = lerp(old[0],vx,k),lerp(old[1],vy,k)
        # In flight the body lies along its path already. Only the change of speed counts there.
        push = ((self.speed[0]-old[0])/dt,(self.speed[1]-old[1])/dt) if dt > 0 else (0.,0.)
        roll = radians(b.turn.v+b.tilt.v)
        across = push[0]*cos(roll)+push[1]*sin(roll)
        along = -push[0]*sin(roll)+push[1]*cos(roll)
        size = max(.6,b.scale.v)
        self.trail.step(clamp(-across/size*.021,-17,17)*b.face,dt)
        self.lift.step(clamp(-along/size*.004,-3.,3.),dt)

    # Light
    def shine(self, dt):
        rig,s,b = self.rig,self.rig.scene,self.body
        t = b.s.clock
        breath = .5+.5*sin(1.45*t-.5)
        eyes = .10+.16*breath
        core = .08+.34*breath
        eyes += .55*max(0.,self.jets[-1].at-1.35,self.jets[1].at-1.35)
        core += .5*max(0.,self.jets[-1].at-1.25,self.jets[1].at-1.25)
        power = max(rig.charge,rig.aim,rig.holo*.6) if rig.stamp else 0.
        if s:
            power = max(power,s.light,s.push*.8,clamp((s.thrust-.45)*.9))
            eyes -= 1.5*clamp(s.dim)
            core -= 1.2*clamp(s.dim)
            eyes += getattr(s,'eyes',0.)
            core += getattr(s,'core',0.)
        elif b.mode=='fly':
            power = max(power,.7*rig.air)
        eyes += .75*power
        core += .9*power
        if b.blink and not s:
            eyes = -.9
        eyes += self.spark
        core += .7*self.spark
        self.spark *= exp(-dt*4.2)
        for name,goal in (('eyes',eyes),('core',core)):
            now = getattr(self,name)
            goal = clamp(goal,-1.,1.25)
            setattr(self,name,now+(goal-now)*(1-exp(-dt*(30 if goal > now or goal < -.3 else 6))))

    def grip(self, dt):
        """An idle hand closes now and then, to feel the plates move."""
        s,b = self.body.s,self.body
        if s.clock >= self.fist_at:
            self.fist_at = s.clock+self.rng.uniform(3.5,7.5)
            self.closing[self.rng.choice(SIDES)] = s.clock
        for side,late in self.squeeze.items():
            t = s.clock-self.closing[side]
            late.step(1. if t < .75 and b.mode=='rope' and not self.rig.scene else 0.,dt)

    def step(self, dt):
        rig,b = self.rig,self.body
        old = self.key
        self.balance(dt)
        self.steadies(dt)
        self.stand(dt)
        self.watch(dt)
        self.drag(dt)
        self.carry(dt)
        if old is not None and self.key!=old and (self.key[0]!=old[0] or self.key[2:3]!=old[2:3]):
            self.spark = max(self.spark,.5)   # something begins: the lights answer
        for side,late in self.caps.items():
            if ('upper',side) in self.before:
                late.step(cap(self.before['lean',0],self.before['upper',side],side),dt)
        self.grip(dt)
        self.burn(dt)
        self.shine(dt)
        rig.stamp = None

    def fade(self, name, kind, long=.1):
        """Which view of a plate is shown, which one it had before, and how far the new one is there."""
        now = self.body.s.clock
        last = self.views.get(name)
        if last is None or not last[3] <= now <= last[3]+.3:
            last = [kind,kind,-9.,now]
        elif kind != last[0]:
            last = [kind,last[0],now,now]
        last[3] = now
        self.views[name] = last
        return last[0],last[1],clamp((now-last[2])/long)

    # For the pose
    def clasp(self, side, hand, hold=False):
        """A hand goes from one shape to the next: it rolls, bends and closes on the way."""
        return type(hand)(self.blend('roll',hand.turn,side,hold),self.blend('flex',hand.flex,side,hold),self.blend('curl',hand.curl,side,hold))

    def swing(self, side):
        """How far an arm hangs behind, in degrees for the upper arm. Forearm and hand add to it."""
        s = self.rig.scene
        if s and (s.t >= 0 and side==s.work or s.ground or s.kneel or s.fist==side):
            return 0.
        return self.trail.at

    def legs(self):
        s = self.rig.scene
        return 0. if s and (s.ground or s.kneel or s.sit or s.duck) else self.trail.at

    def bearing(self, side):
        """The angle at which the shoulder plate is shown."""
        now = cap(self.shown.get(('lean',0),0.),self.shown.get(('upper',side),0.),side)
        return now if self.caps[side].at is None else now+clamp(self.caps[side].at-now,-32,32)


def cap(lean, upper, side):
    """Where the shoulder plate rests: it goes with the arm once that is raised."""
    raised = smooth((abs(near(upper))-35)/105)
    return lean*.6-near(upper)*.21-side*13*raised


# Painting
def bent(p, image, left, top, at, lean, hips, rise):
    """The torso with a soft waist. The chest turns as one piece, the hips keep to the legs, and the rows in between go
    from one to the other. They are painted from below, each a little over the next, so no light gets through."""
    chest = QTransform()
    chest.translate(at[0],at[1])
    chest.rotate(lean)
    chest.translate(0,-rise)
    pelvis = QTransform()
    pelvis.translate(at[0],at[1]+HIPS)
    pelvis.rotate(hips)
    pelvis.translate(0,-HIPS)
    a,b = WAIST
    base = p.transform()
    w,h = image.width(),image.height()
    def band(y, high, tr):
        p.setTransform(tr*base)
        source = QRectF(0,y-top,w,high)
        p.drawImage(QRectF(left,y,w,high),image,source)
    if abs(lean-hips) < .05 and rise < .05:
        p.setTransform(chest*base)
        p.drawImage(QPointF(left,top),image)
        p.setTransform(base)
        return
    # The further he bends, the finer the steps from the hips to the chest.
    count = max(5,min(12,ceil(abs(lean-hips)/1.6)+2))
    # Two pixels of the screen over the next band, whatever his size: with less, the light shines through the edges.
    # And as much more as the step of a band opens at the edge of the waist when he bends far.
    over = max(1.,2./max(.05,hypot(base.m11(),base.m12())))+45*radians(abs(lean-hips))/count
    band(b,top+h-b,pelvis)
    high = (b-a)/count
    for n in range(1,count+1):
        y = b-n*high
        k = smooth((y+high/2-a)/(b-a))
        m = [lerp(u,v,k) for u,v in zip((chest.m11(),chest.m12(),chest.m21(),chest.m22(),chest.dx(),chest.dy()),
                                        (pelvis.m11(),pelvis.m12(),pelvis.m21(),pelvis.m22(),pelvis.dx(),pelvis.dy()))]
        band(y,high+min(over,top+h-y-high),QTransform(*m))
    band(top,a-top+1+over,chest)
    p.setTransform(base)


def halo(p, x, y, r, strength, colour=(130,232,255)):
    glow = QRadialGradient(QPointF(x,y),r)
    for at,alpha in ((0,.95),(.3,.62),(.6,.2),(1,0)):
        glow.setColorAt(at,QColor(*colour,round(255*clamp(alpha*strength))))
    p.setPen(Qt.NoPen)
    p.setBrush(glow)
    p.drawEllipse(QPointF(x,y),r,r)


def reactor(p, x, y, level, squash=1.):
    """The light in the chest, on top of the painted one."""
    if abs(level) < .03:
        return
    p.save()
    p.translate(x,y)
    p.scale(squash,1)
    if level < 0:
        dark = QRadialGradient(0,0,9)
        for at,alpha in ((0,235),(.7,225),(.9,120),(1,0)):
            dark.setColorAt(at,QColor(26,46,62,round(alpha*clamp(-level))))
        p.setPen(Qt.NoPen)
        p.setBrush(dark)
        p.drawEllipse(QPointF(0,0),9,9)
    else:
        halo(p,0,0,13+17*level,.32+.5*level)
        p.setBrush(QColor(255,255,255,round(150*clamp(level))))
        p.drawEllipse(QPointF(0,0),6,6)
    p.restore()


def lamps(image, rows):
    """The lit parts of a painted plate, once white and once blurred: what brightens and what glows."""
    w,h = image.width(),image.height()
    lit = QImage(w+24,h+24,QImage.Format_ARGB32_Premultiplied)
    lit.fill(Qt.transparent)
    for y in range(max(0,rows[0]),min(h,rows[1])):
        for x in range(w):
            c = image.pixelColor(x,y)
            if c.alpha() > 200 and c.blue() > 165 and c.green() > 150 and c.blue()-c.red() > -4 and c.blue()+c.green() > 330:
                k = clamp((c.blue()+c.green()-330)/90)
                lit.setPixelColor(x+12,y+12,QColor(255,255,255,round(255*k)))
    soft = lit.scaled(round(w/6)+4,round(h/6)+4,Qt.IgnoreAspectRatio,Qt.SmoothTransformation)
    soft = soft.scaled(lit.size(),Qt.IgnoreAspectRatio,Qt.SmoothTransformation)
    return tinted(lit,'#f6ffff'),tinted(soft,'#86e8ff'),tinted(lit,'#2c4c60')


def tinted(image, colour):
    out = QImage(image)
    with QPainter(out) as p:
        p.setCompositionMode(QPainter.CompositionMode_SourceIn)
        p.fillRect(out.rect(),QColor(colour))
    return out


def lit(p, layers, at, level):
    """Brighten or dim what `lamps` found. `at` is the corner of the plate."""
    white,glow,dark = layers
    x,y = at[0]-12,at[1]-12
    p.save()
    base = p.opacity()
    if level < 0:
        p.setOpacity(base*clamp(-level*1.1))
        p.drawImage(QPointF(x,y),dark)
    else:
        p.setCompositionMode(QPainter.CompositionMode_SourceOver)
        for k in (level,level-.55):
            if k > .02:
                p.setOpacity(base*clamp(k*1.25))
                p.drawImage(QPointF(x,y),glow)
        p.setOpacity(base*clamp(level*.9))
        p.drawImage(QPointF(x,y),white)
    p.restore()
