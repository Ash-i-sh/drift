"""Thanos stands on a fragment of Titan. The same gauntlet controls all five games."""
from math import atan2, cos, dist, pi, sin
from PySide6.QtCore import QPointF
from motion import clamp, lerp, smooth
from performer import Follow
from screen_play import ink
from suit_fx import line
from thanos_fx import SPACE, POWER, TIME, around, span, mix, platform, vortex, snap, stream

# The drawing hand never swaps sides. The torso turns and the arm crosses the chest.
LENGTHS = dict(awaken=16, snap=17, aim=25, reach=7, cast=17, cross=17, draw=21)


def ready(look):
    """Leave earlier packs on the normal rope, including when the new art is still downloading."""
    parts = look.parts
    if look.id!='thanos' or not parts or not parts.point('hang','grip'):
        return False
    for name,count in LENGTHS.items():
        seq = parts.motion.get('stone-'+name,())
        if len(seq)!=count or not all(parts.point(k,'carry') for k in seq):
            return False
    return all(parts.point(k,'hold') for k in parts.motion['stone-draw'])


class Gauntlet:
    glow = POWER

    def __init__(self,stage):
        from thanos_games import GAMES
        self.games = GAMES
        self.stage = stage
        b = self.body = stage.hero
        self.full = clamp(stage.floor*.15/(31*b.u),1.12,1.65)
        self.scale = 31*b.u*self.full/240
        self.start = b.x,b.y-6*b.u
        self.place = Follow(self.start,19.)
        self.roll = Follow((b.tilt.v+b.turn.v,),15.)
        self.aim = Follow((18.,),30.)
        self.center = self.start
        self.colour = POWER
        self.since = stage.clock
        self.arrival = self.flash = self.field = None
        self.trail = []
        self.lift = 0.
        self.angle = self.roll.now[0]
        b.mode = 'show'
        b.hop = b.vx = b.vy = 0.
        b.running = False
        b.tilt.snap(0.)
        b.squash.snap(0.)
        stage.rope = None
        stage.strings.append(self)

    def frame(self,action,index):
        seq = self.body.c.parts.motion['stone-'+action]
        return seq[round(clamp(index,0,len(seq)-1))]

    def hand(self):
        return self.body.hand()

    def point(self,x,y):
        p = self.body.picture_transform().map(QPointF(x,y))
        return p.x(),p.y()

    def frames(self,duration):
        start = self.stage.clock
        while self.stage.clock-start<duration:
            yield (self.stage.clock-start)/duration
        yield 1.

    def pose(self,key,center,angle=0.,amount=1.):
        b = self.body
        self.center,self.angle = center,angle
        self.lift = smooth(amount/.44)
        b.clip_frame = key
        b.face = 1
        b.scale.snap(lerp(1.,self.full,smooth(amount)))
        b.turn.snap(angle)
        b.x,b.y = center[0],center[1]+6*b.u*b.scale.v

    def aim_at(self,target,offset=0.):
        # Map the direction from the shoulders to the nearest frame of the wide sweep.
        x,y = self.center
        dx,dy = target[0]-x,target[1]-y+7*self.body.u
        a = atan2(dy,abs(dx)+8)
        side = clamp(dx/46,-1,1)
        goal = 12+side*clamp(6-5*a,0,11)
        index, = self.aim.step((clamp(goal+offset,1,24),),self.stage.dt)
        return self.frame('aim',index)

    def retract(self,u):
        # Return through the outward-facing pose shared by the two sequences.
        if u<.6:
            return self.frame('aim',lerp(self.aim.now[0],18,smooth(u/.6)))
        return self.frame('reach',6*smooth((1-u)/.4))

    def take(self,pose,t,dt):
        show = self.stage.spectacle
        if t<.85:
            key = self.frame('awaken',15*t/.85)
            lean = -4*sin(t*pi/.85)
        else:
            key,lean = show.action(pose)
        self.colour = show.colour
        x,y = show.inside(pose.x,pose.y)
        k = smooth((t-.18)/.58)
        target = mix(self.start,(x,y+4*sin(t*2.4)),k)
        x,y = self.place.step(target,dt)
        vx,_ = self.place.speed
        angle, = self.roll.step((clamp(lean-vx*.009,-11,11),),dt)
        # The support rises into the boots as he drops onto it.
        self.pose(key,(x,y+11*sin(pi*clamp(t/.8))),angle,clamp(t/.85))

    def pulse(self):
        self.flash = self.hand(),self.stage.clock

    def home(self):
        """A last snap, then the Space Stone carries the shard back to the notch."""
        s,b = self.stage,self.body
        self.field = None
        start = self.center
        bank = self.angle
        # If the user left the ball in the offered hand, fold the elbow before snapping.
        draw = b.c.parts.motion['stone-draw']
        if b.clip_frame in draw[1:]:
            index = draw.index(b.clip_frame)
            for u in self.frames(.38):
                if index>=16 and u<.5:
                    at = lerp(index,16,smooth(u*2))
                elif index>=16:
                    at = 4*smooth((1-u)*2)
                else:
                    at = index*(1-smooth(u))
                self.pose(self.frame('draw',at),start,bank)
                yield 0
        fired = False
        for u in self.frames(.86):
            self.pose(self.frame('snap',u*16),(start[0],start[1]-7*sin(pi*u)),bank*(1-u))
            if u>=.59 and not fired:
                self.pulse()
                fired = True
            yield 0
        self.colour = SPACE
        gx,gy = b.c.parts.point('hang','grip')
        length = .83+dist(start,s.anchor())/1280
        for u in self.frames(length):
            ax,ay = s.anchor()
            end = ax-gx*b.u,ay+s.want-(gy+6)*b.u
            x,y = mix(start,end,smooth(u))
            arc = sin(pi*u)**2
            self.arrival = end,smooth(u/.35)*(1-smooth((u-.76)/.24))
            amount = smooth((1-u)/.57)
            self.pose(self.frame('awaken',15*amount),(x, y-24*arc),clamp((x-end[0])*.015,-7,7)*arc,amount)
            yield 0

    def done(self):
        s,b = self.stage,self.body
        if self in s.strings:s.strings.remove(self)
        b.clip_frame = None
        b.scale.snap(1.)
        b.turn.snap(0.)
        b.look.to = 0.
        if b.mode=='show':
            from stories import rope_pose
            rope_pose(s)

    # Scenery lives with the performer so it survives the last frame of a show and follows the ball.
    def step(self,dt):
        now = self.stage.clock
        if self.flash and now-self.flash[1]>.65:self.flash = None
        if self.colour==SPACE and self.lift>.8:
            self.trail.append((now,self.point(0,9.44)))
        while self.trail and now-self.trail[0][0]>.22:self.trail.pop(0)

    def size(self):
        return self.body.u*self.body.scale.v/4.6

    def rect(self):
        k = self.size()
        box = around(self.point(0,9.44),60*k)
        if self.arrival:box = box.united(around(self.arrival[0],95))
        if self.flash:box = box.united(around(self.flash[0],114*k+3))
        if self.field:box = box.united(span(self.hand(),self.field[0],58))
        for _,point in self.trail:box = box.united(around(point,25))
        if self.stage.clock-self.since<.86:box = box.united(around(self.start,102))
        return box

    def draw(self,p):
        t,k = self.stage.clock,self.size()
        p.save()
        age = t-self.since
        if age<.85:vortex(p,self.start,74*sin(pi*age/.85),t,SPACE,.78)
        if self.arrival:vortex(p,self.arrival[0],72*self.arrival[1],t,SPACE)
        for (at,(x,y)),(_,end) in zip(self.trail,self.trail[1:]):
            u = clamp(1-(t-at)/.22)
            for dy in (7,13,19):
                line(p,x,y+dy,end[0],end[1]+dy,ink(SPACE,.46*u),.4+u*3)
        platform(p,self.point(0,9.44),self.angle,k*self.lift,t,self.colour)
        if self.flash:snap(p,self.flash[0],t-self.flash[1],k)
        if self.field:
            target,strength = self.field
            vortex(p,target,33+5*cos(t*8),t,TIME,strength)
            stream(p,self.hand(),target,t,TIME,strength)
        p.restore()
