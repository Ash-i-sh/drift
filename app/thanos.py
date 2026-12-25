"""Thanos stands on a fragment of Titan. The same gauntlet controls all five games."""
from math import atan2, cos, pi, sin
from PySide6.QtCore import QPointF, Qt
from airborne import Airborne, around, span, mix
from motion import clamp, lerp, smooth
from screen_play import ink
from suit_fx import line
from thanos_fx import SPACE, POWER, TIME, platform, vortex, snap, stream

# The drawing hand never swaps sides. The torso turns and the arm crosses the chest.
LENGTHS = dict(awaken=16, snap=17, aim=25, reach=7, cast=17, cross=17, draw=21)
REST = 4*2*pi/2.45   # one round of his rest lasts as long as the shard needs to float up and down four times
STEP = 18.           # units of floor in one round of his walk
# Two stories find him tired: he sits down on his rock and gets up in time. Seconds, and the picture of "act-sigh" that is reached then.
SEATED = dict(low_power=((0,0),(.9,13),(3.32,46),(3.72,57)), wake_up=((0,0),(.7,14),(1.,28),(1.85,44),(2.2,57)))


def between(parts,a,b):
    """The pictures painted for the way from one pose of the gauntlet to the next."""
    return getattr(parts,'between',{}).get((a,b),())


def place(parts,name,key):
    """Where a picture stands in a track, also one that lies between two poses. None if it is not part of it."""
    seq = parts.motion['stone-'+name]
    if key in seq:return seq.index(key)
    for i,pair in enumerate(zip(seq,seq[1:])):
        if key in (way:=between(parts,*pair)):return i+(way.index(key)+1)/(len(way)+1)


def strolls(b):
    """Whether his walk is painted step by step. Then the sink and the sway are in the pictures, and his soles stay where they are."""
    return b.c.id=='thanos' and bool(b.c.parts and b.hoverer) and len(b.c.parts.motion.get('walk',()))>=16


def resting(parts):
    """The pictures of his rest, in two rows because one row holds 64."""
    return (*parts.motion.get('stone-rest-a',()),*parts.motion.get('stone-rest-b',()))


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


class Gauntlet(Airborne):
    stands = True   # on his rock, with both feet
    deep = 2.1   # so much deeper than others he breathes in a pose he holds
    glow = POWER
    portal_colour = SPACE

    @staticmethod
    def rings(p,r,t):
        vortex(p,(0,0),r,t,SPACE)

    def arc(self,p,target,t,power):
        stream(p,self.hand(),target,t,SPACE,power)

    def __init__(self,stage):
        from thanos_games import GAMES
        self.games = GAMES
        self.late = .26 if stage.hero.mode=='floor' else 0.
        super().__init__(stage)
        self.colour = POWER
        self.flash = self.field = None
        self.trail = []
        self.shown = '',0.,-1.

    def frame(self,action,index):
        """A pose of a track. Between two of them the pictures of the way are shown, and no pose is left out on a quick one."""
        parts = self.body.c.parts
        seq = parts.motion['stone-'+action]
        index = clamp(index,0,len(seq)-1)
        now = self.stage.clock
        name,before,since = self.shown
        self.shown = action,index,now
        i = min(int(index),len(seq)-2)
        way = between(parts,seq[i],seq[i+1])
        if not way:return seq[round(index)]
        if name==action and 0<now-since<.1 and .3<abs(index-before)<1.6:
            passed = round((before+index)/2)
            if min(before,index)+.2<passed<max(before,index)-.2:return seq[passed]
        n = round((index-i)*(len(way)+1))
        return (seq[i],*way,seq[i+1])[n]

    def at(self,name):
        """Where the picture he is seen in stands in a track, 0 if it is from another one."""
        return place(self.body.c.parts,name,self.body.clip_frame) or 0

    @staticmethod
    def rest_frame(b):
        """Slow heavy breath, the weight from foot to foot, fingers that close one by one. It begins anew when he comes back to it."""
        t = b.s.clock
        row = resting(b.c.parts)
        if not row:return b.c.parts.motion['stone-draw'][round(1-cos(t*1.48))]
        since,last,back = getattr(b,'rested',None) or (t,t,0.)
        if not 0<=t-last<.2:since,back = t,0.
        if back:
            # On the way to an action of his own: the shorter way to the first picture, a little quicker.
            u = ((t-since)/REST)%1
            since -= (t-last)*(back if u>.5 else -back-2)
            if u<.02 or u>.98:since,back = t,0.
        b.rested = since,t,back
        return row[int((t-since)/REST%1*len(row))]

    @staticmethod
    def settle(stage):
        """Back to the first picture of the rest, where all his own actions begin."""
        b = stage.hero
        if not resting(b.c.parts):return
        b.hoverer.rest_frame(b)
        since,t,_ = b.rested
        b.rested = since,t,1.6
        until = stage.clock+2.2
        while stage.clock<until:
            b.hoverer.rest_frame(b)
            if not b.rested[2]:return
            yield 0

    @staticmethod
    def way(parts,a,b):
        """The way between two pictures where a whole row stands behind one of them: back to the first of his rest, and out of a step that has both feet down."""
        rest,walk = resting(parts),parts.motion.get('walk',())
        start = parts.motion['stone-snap'][0]
        painted = getattr(parts,'between',{})
        if a in parts.motion.get('act-sigh',())[-7:]:a = start   # up from his rock again
        def step(key):
            if key not in walk:return key
            n,i = len(walk),walk.index(key)
            return next((walk[k] for k in (0,n//2) if min((i-k)%n,(k-i)%n)<=n//8),key)
        if a in rest:
            if b in rest:return ()
            n,i = len(rest),rest.index(a)
            i -= n*(i>n/2)
            back = tuple(rest[round(i*k)] for k in ((.6,.25) if abs(i)>8 else (.5,) if abs(i)>2 else ()))
            return back+painted.get((start,step(b)),())
        if b in rest:return painted.get((step(a),start),()) if a!=start else ()
        if len(walk)<16 or (a in walk)==(b in walk):return ()
        return painted.get((step(a),step(b)),())

    @staticmethod
    def breathes(b):
        """Breath and sway are painted into what he is seen in."""
        row = resting(b.c.parts)
        return bool(row) and (b.mode in ('rope','fly') or b.give.key in row or b.give.key in b.c.parts.motion.get('act-sigh',()))

    @staticmethod
    def waits(b,key):
        """A story in which he only stands and waits: there he goes on resting, instead of standing still."""
        return key=='focus_mode' and bool(resting(b.c.parts))

    @staticmethod
    def seated(b,key,t):
        """The picture of him on his rock at this moment of a story, or None when he is on his feet."""
        row = b.c.parts.motion.get('act-sigh',())
        for (a,i),(c,j) in zip(SEATED[key],SEATED[key][1:]):
            if len(row)>57 and a<=t<c:return row[round(lerp(i,j,(t-a)/(c-a)))]

    @staticmethod
    def greeting(u):
        return 'stone-cast',(.35+.045*sin(6*pi*u))*sin(pi*u)

    @staticmethod
    def support(p,b,colour=POWER):
        foot = b.picture_transform().map(QPointF(0,9.44))
        p.save()
        if b.aperture is not None:p.setClipPath(b.aperture,Qt.IntersectClip)
        platform(p,(foot.x(),foot.y()),b.turn.v+b.tilt.v,b.u*b.scale.v/4.6,b.s.clock,colour)
        p.restore()

    def launch(self,u):
        """From the floor the gauntlet comes up first, then he pushes off."""
        return self.frame('awaken',15-5*sin(pi*clamp((u-self.late)/(1-self.late))))

    @staticmethod
    def raised(parts,u,t):
        """The open hand under the moon rock: it goes up and sinks with the weight. u: how much of the way out of the rest is done."""
        row = parts.motion['stone-draw']
        at = u*(3+2*sin(t*3))
        i = min(int(at),len(row)-2)
        steps = (row[i],*between(parts,row[i],row[i+1]),row[i+1])
        return steps[round((at-i)*(len(steps)-1))]

    def aim_at(self,target,offset=0.):
        # Map the direction from the shoulders to the nearest frame of the wide sweep.
        x,y = self.center
        dx,dy = target[0]-x,target[1]-y+7*self.body.u
        a = atan2(dy,abs(dx)+8)
        side = clamp(dx/46,-1,1)
        goal = 12+side*clamp(6-5*a,0,11)
        before, = self.aim.now
        index, = self.aim.step((clamp(goal+offset,1,24),),self.stage.dt)
        limit = 110*self.stage.dt   # a heavy arm: it swings from side to side, it does not jump
        index = clamp(index,before-limit,before+limit)
        self.aim.now = (index,)
        return self.frame('aim',index)

    def retract(self,u):
        # Return through the outward-facing pose shared by the two sequences.
        if u<.6:
            return self.frame('aim',lerp(self.aim.now[0],18,smooth(u/.6)))
        return self.frame('reach',6*smooth((1-u)/.4))

    def take(self,pose,t,dt):
        show = self.stage.spectacle
        if t<.85:
            key = self.launch(t/.85)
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
        self.pose(key,(x,y+11*sin(pi*clamp(t/.8))),angle,clamp(t/.85))

    def pulse(self):
        self.flash = self.hand(),self.stage.clock

    def home(self):
        """A last snap, then the Space Stone carries the shard back to the notch."""
        b = self.body
        self.field = None
        start = self.center
        bank = self.angle
        # If the user left the ball in the offered hand, fold the elbow before snapping.
        if index := self.at('draw'):
            for u in self.frames(.38):
                if index>=16 and u<.5:
                    at = lerp(index,16,smooth(u*2))
                elif index>=16:
                    at = 4*smooth((1-u)*2)
                else:
                    at = index*(1-smooth(u))
                self.pose(self.frame('draw',at),start,bank)
                yield 0
        from air_travel import journey
        yield from journey(self)

    # The flash is tied to the point in the sequence where the fingers meet.
    def charge(self,u):
        return self.frame('snap',16*u)

    def ignite(self):
        self.pulse()
        self.colour = SPACE

    def transit(self,u,side,center,amount):
        # Keep the gauntlet on the same arm even when pointing into a left-hand gate.
        k = smooth(u/.77)
        key = self.frame('reach',6*k) if side>0 else self.frame('cross',9*k)
        self.pose(key,center,side*7*sin(pi*u),amount)

    # Scenery lives with the performer so it survives the last frame of a show and follows the ball.
    def step(self,dt):
        now = self.stage.clock
        if self.flash and now-self.flash[1]>.65:self.flash = None
        if self.colour==SPACE and not self.travelling:
            self.trail.append((now,self.point(0,9.44)))
        while self.trail and now-self.trail[0][0]>.22:self.trail.pop(0)

    def size(self):
        return self.body.u*self.body.scale.v/4.6

    def rect(self):
        k = self.size()
        box = around(self.point(0,9.44),60*k)
        if self.flash:box = box.united(around(self.flash[0],114*k+3))
        if self.field:box = box.united(span(self.hand(),self.field[0],58))
        for _,point in self.trail:box = box.united(around(point,25))
        return box

    def draw(self,p):
        t,k = self.stage.clock,self.size()
        p.save()
        for (at,(x,y)),(_,end) in zip(self.trail,self.trail[1:]):
            u = clamp(1-(t-at)/.22)
            for dy in (7,13,19):
                line(p,x,y+dy,end[0],end[1]+dy,ink(SPACE,.46*u),.4+u*3)
        if not self.body.hidden:self.support(p,self.body,self.colour)
        if self.flash:snap(p,self.flash[0],t-self.flash[1],k)
        if self.field:
            target,strength = self.field
            vortex(p,target,33+5*cos(t*8),t,TIME,strength)
            stream(p,self.hand(),target,t,TIME,strength)
        p.restore()
