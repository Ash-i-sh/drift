"""Wanda's levitation, chaos magic, dreamwalking and travel between displays."""
from math import cos, pi, sin
from PySide6.QtCore import QPointF, Qt
from airborne import Conjurer, around, inside, mix, span, spell_frame, spell_tracks
from motion import clamp, smooth
from scarlet_fx import LIGHT, RED, hexagon, thread, wings, wisp
from suit_fx import flare

ID = 'scarlet-witch'
PREFIX = 'hex-'
MOVES = dict(weave_hex='Weave the Hex',dreamwalk='Dreamwalk',chaos_bloom='Release scarlet butterflies')
EVENTS = dict(timer_done='chaos_bloom',needs_you='weave_hex',meeting='weave_hex',returned='dreamwalk',hour='chaos_bloom')


RISE = 2*pi/2.45     # seconds in which she rises and sinks once: Stage.grip in cast.py
BEAT = 4.9           # the fingers knead and the light answers, in the same beat


def ready(look):
    if not spell_tracks(look,ID,PREFIX):return False
    motion = look.parts.motion
    if 'hex-greet' not in motion:
        # The greeting passes every picture there is, also the ones painted for the way.
        seq = motion['hex-channel']
        motion['hex-greet'] = (*(k for pair in zip(seq,seq[1:]) for k in (pair[0],*look.parts.between.get(pair,()))),seq[-1])
    return True


def sample(parts,name,index):
    """The picture nearest to a place in a row, the ones painted for the way between two poses included."""
    seq = parts.motion[PREFIX+name]
    index = clamp(index,0,len(seq)-1)
    i = min(int(index),len(seq)-2)
    steps = seq[i],*parts.between.get((seq[i],seq[i+1]),()),seq[i+1]
    return steps[round((index-i)*(len(steps)-1))]


def place(parts,name,key):
    """The opposite: how far along a row a picture is."""
    seq = parts.motion[PREFIX+name]
    if key in seq:return seq.index(key)
    for i,pair in enumerate(zip(seq,seq[1:])):
        way = parts.between.get(pair,())
        if key in way:return i+(way.index(key)+1)/(len(way)+1)


class Hover:
    """Where she is in her rest. Everything she does ends in its first picture, so a rest begins there, and goes over
    into the beat of the rise and fall little by little. Pulled, carried or thrown, hair and coat stream after her: the
    middle of both rows is that first picture too, so she passes through it and nothing is ever seen twice."""
    def __init__(self,b):
        self.b = b
        self.was = -9.
        self.begin()

    def begin(self):
        self.at = self.shown = 0.
        self.row = 'rest'
        self.seen = 'rest',''
        self.spot = self.b.x,self.b.y
        self.speed = 0.,0.
        self.loose = dict(sway=[0.,0.],lift=[0.,0.])     # how far hair and coat are, and how fast they go on
        self.calm = 9.

    def turn(self):
        """One step on, in turns of the loop."""
        b,t = self.b,self.b.s.clock
        dt = t-self.was
        self.was = t
        if not 0<=dt<=.25:
            self.begin()
            return 0.
        if dt:
            x,y = self.spot
            self.spot = b.x,b.y
            if abs(b.x-x)+abs(b.y-y)>90:x,y = b.x,b.y     # through a portal there is no wind
            k = min(1.,dt/.07)
            self.speed = tuple(v+(clamp((now-old)/dt,-900,900)-v)*k for v,now,old in zip(self.speed,self.spot,(x,y)))
        return dt

    def onward(self,dt):
        off = (self.was/RISE/2-self.at+.25)%.5-.25     # half a turn is one rise
        self.at += dt/RISE/2+clamp(off,-dt*.04,dt*.04)

    def picture(self,at):
        motion = self.b.c.parts.motion
        rest,shut = motion['hex-rest'],motion.get('hex-rest-blink',())
        i = int(at%1*len(rest))
        return shut[i] if at>=1 and i<len(shut) else rest[i]

    def blown(self,much=1.):
        seq = self.b.c.parts.motion[PREFIX+self.row]
        return seq[round((.5+.5*clamp(self.shown*much,-1,1))*(len(seq)-1))]

    def long(self):
        """Seconds for an unhurried way back to the first picture."""
        at = self.at%1
        far = 1.1*min(at,1-at) if self.row=='rest' else .16*abs(self.shown)
        return .16+far if far>.02 else 0.

    def home(self,k):
        """The shorter way back to it."""
        if self.row!='rest':return self.blown(1-smooth(k))
        at = self.at%1
        return self.picture((at+(round(at)-at)*smooth(k))%1)

    def out(self,k):
        """Home, and on over the last steps to the pose every spell begins in."""
        steps = self.b.c.parts.motion.get('hex-home',())
        n = int(9*k)-6
        return steps[min(n,len(steps))-1] if steps and n>0 else self.home(min(1.,k*9/7))

    def hurry(self,dt):
        """Back to the first picture at once, but through all that lies between. Whether she is there."""
        at = self.at%1
        step = 4.4*dt
        if min(at,1-at)>step:
            self.at = at-step if at<.5 else at+step
            return False
        self.at = 0.
        return True

    def stream(self,dt):
        """Hair and coat are heavy: they come late, go too far and swing back."""
        b = self.b
        goal = dict(sway=clamp(-self.speed[0]*b.face/300,-1,1),lift=clamp(self.speed[1]/(46*b.u),-1,1))
        for name,to in goal.items():
            if abs(to)>.7:to -= .13*to*(1+sin(self.was*8.5))     # in a steady wind they flutter
            now = self.loose[name]
            n = 1+int(dt*90)
            for _ in range(n):
                now[1] += ((to-now[0])*190-12.*now[1])*dt/n
                now[0] += now[1]*dt/n
        sway,lift = (abs(self.loose[k][0]) for k in ('sway','lift'))
        most = max(sway,lift)
        self.calm = 0. if most>(.3 if self.row=='rest' else .12) else self.calm+dt
        if self.calm>.15:want = 'rest'
        elif self.row=='rest':want = 'sway' if sway>=lift else 'lift'
        else:want = self.row if (sway if self.row=='sway' else lift)>most-.2 else 'sway' if sway>=lift else 'lift'
        if self.row=='rest':
            if want=='rest':self.onward(dt)
            elif self.hurry(dt):self.row,self.shown = want,0.
            return
        one = 2/(len(b.c.parts.motion[PREFIX+self.row])-1)
        to = clamp(self.loose[self.row][0],-1,1) if want==self.row else 0.
        self.shown += clamp(to-self.shown,-66*one*dt,66*one*dt)     # no picture is left out
        if want!=self.row and abs(self.shown)<one/2:self.row,self.shown,self.at = want,0.,0.

    def key(self):
        """The picture for hovering: under the notch, in a story, in the hand and in the air."""
        dt = self.turn()
        if PREFIX+'sway' not in self.b.c.parts.motion:self.onward(dt)
        elif dt:self.stream(dt)
        row,key = self.row,self.picture(self.at) if self.row=='rest' else self.blown()
        if key!=self.seen[1] and (row!='rest' or self.seen[0]!='rest'):
            give = self.b.give
            give.held = min(give.held,.07)     # it follows its neighbour, so there is nothing to fade
        self.seen = row,key
        return key


def hover(b):
    if not hasattr(b,'hover_rest'):b.hover_rest = Hover(b)
    return b.hover_rest


def enchant(p,b,story):
    # The sockets are projected from each rendered head turn, in the same
    # local coordinates as the artwork (including a mirrored story pose).
    from kinds import sprite_frame
    rig = getattr(story,'rig',None)
    key = rig.key if rig else sprite_frame(b)
    parts = b.c.parts
    if not parts.point(key,'iris'):return
    for track,peak in (('ward',10),('channel',8),('bolt',9)):
        at = place(parts,track,key)
        if at is None:continue
        k = smooth(1-abs(at-peak)/5)
        for eye in ('iris','iris2'):
            if pt:=parts.point(key,eye):
                flare(p,*pt,1.46,RED,k*.87)
                flare(p,*pt,.52,LIGHT,k)
        break


class Witch(Conjurer):
    prefix = PREFIX
    glow = portal_colour = RED

    def __init__(self,stage):
        from scarlet_games import GAMES
        self.games = GAMES
        super().__init__(stage)
        self.wind = self.power = self.veil = 0.
        self.field = self.spell = None
        self.last = None,0.
        self.held = self.idle = 0.
        still = hover(self.body)
        self.rest = still if 0<=stage.clock-still.was<.1 and 'hex-rest' in self.body.c.parts.motion else None

    def frame(self,name,index):
        """Every picture there is while she moves slowly enough for them. In a quick turn the poses alone, so none is left out."""
        quick = self.last[0]==name and abs(index-self.last[1])>1/3
        self.last = name,index
        return spell_frame(self.body.c.parts,PREFIX,name,index) if quick else sample(self.body.c.parts,name,index)

    def hover(self,t):
        return self.rest_frame(self.body)

    def pose(self,key,*place):
        """Wherever a spell leaves her standing with open arms, she breathes on from there."""
        motion = self.body.c.parts.motion
        if 'hex-rest' in motion:
            dt = self.stage.dt
            if key==motion['hex-ward'][0]:
                self.held += dt
                if self.held>.12:
                    self.idle += dt/RISE/2
                    key = hover(self.body).picture(self.idle)
            else:
                self.held = 0.
                at = self.idle%1
                step = 4.4*dt
                if min(at,1-at)>step:
                    self.idle = at-step if at<.5 else at+step
                    key = hover(self.body).picture(self.idle)
                else:self.idle = 0.
        super().pose(key,*place)

    @staticmethod
    def aloft(b):
        """In the hand and in the fall she floats as well: she holds on to nothing."""
        return 'hex-sway' in b.c.parts.motion

    def launch(self,u):
        # Out of whatever moment of the rest she is in, back to its first picture, and from there into the spell.
        if self.rest and u<.24:return self.rest.out(u/.24)
        return super().launch((u-.24)/.76 if self.rest else u)

    @staticmethod
    def settle(stage):
        """Before an action of her own, which begins in the first picture of the rest."""
        b = stage.hero
        still = hover(b)
        if 'hex-rest' not in b.c.parts.motion or not 0<=b.s.clock-still.was<.25:return
        start = b.s.clock
        long = still.long()
        try:
            while b.s.clock-start<long:
                b.clip_frame = still.home((b.s.clock-start)/long)
                yield 0
        finally:
            b.clip_frame = None

    @staticmethod
    def gather(stage):
        """Before a wave, which begins in the first pose of a spell: there without a cut, and quickly."""
        b = stage.hero
        still = hover(b)
        if 'hex-home' not in b.c.parts.motion or not 0<=b.s.clock-still.was<.25:return
        start = b.s.clock
        try:
            while b.s.clock-start<.2:
                b.clip_frame = still.out((b.s.clock-start)/.2)
                yield 0
        finally:
            b.clip_frame = None

    @staticmethod
    def rest_frame(b):
        if 'hex-rest' in b.c.parts.motion:
            return hover(b).key()
        tick = int(b.s.clock*9)
        blink = b.c.parts.motion.get('hex-blink',())
        if tick%32<len(blink):return blink[tick%32]
        return sample(b.c.parts,'drift',tick%16)

    @staticmethod
    def greeting(u):
        return 'hex-greet',u

    @staticmethod
    def support(p,b,power=0.,wind=0.):
        """Light follows the open palms, even when a story is posing the body."""
        t = b.s.clock
        transform = b.picture_transform()
        def point(name):
            if rig:=getattr(getattr(b.s,'suit_scene',None),'rig',None):
                pt = rig.parts.point(rig.key,name)
                if pt:pt = pt[0]*b.s.suit_scene.direction,pt[1]
            else:pt = b.art_point(name)
            if pt:
                q = transform.map(QPointF(*pt))
                return q.x(),q.y()
        p.save()
        if b.aperture is not None:p.setClipPath(b.aperture,Qt.IntersectClip)
        size = b.u*b.scale.v
        for j,name in enumerate(('carry','other')):
            if pt:=point(name):
                wisp(p,pt,size*(4.2+2*power+.62*cos(t*BEAT+2.2*(1-j))),t+j,.76+.24*power)
        # Embers spiral up through the trailing coat instead of anchoring to a line.
        for j,name in enumerate(('left','right')):
            if pt:=point(name):
                for i in range(6):
                    u = (i/6+t*.84+.24*j)%1
                    x = pt[0]+size*2.3*sin(t*3+u*5+pi*j)-wind*(1-u)
                    y = pt[1]+size*(4.4-u*9)
                    flare(p,x,y,size*(1.1+sin(pi*u)),RED,.45*sin(pi*u))
        p.restore()

    @staticmethod
    def rings(p,r,t):
        hexagon(p,(0,0),r*1.04,t)

    def arc(self,p,target,t,power):
        thread(p,self.hand(),target,t,power)

    def charge(self,u):
        self.veil = sin(pi*u)**2
        return self.frame('ward',18*u)

    def ignite(self):
        self.power = 1.

    def step(self,dt):
        if self.travelling:self.power = max(0.,self.power-2.7*dt)

    def home(self):
        self.wind = self.power = self.veil = 0.
        self.field = self.spell = None
        from air_travel import journey
        yield from journey(self)

    def rect(self):
        box = around(self.center,26*self.body.u*self.body.scale.v+38)
        if self.field:box = box.united(span(self.hand(),self.field[0],54))
        if self.spell:box = box.united(around(self.center,268))
        return box

    def draw(self,p):
        b,t = self.body,self.stage.clock
        if b.hidden:return
        p.save()
        if self.veil:hexagon(p,self.center,19*b.u*b.scale.v*self.veil,t,self.veil)
        if self.spell:
            name,u = self.spell
            self.cast(p,name,u,t)
        if self.field:
            pt,k = self.field
            thread(p,self.hand(),pt,t,k)
            hexagon(p,pt,24+3*sin(7*t),-2*t,k)
        self.support(p,b,self.power,self.wind)
        p.restore()

    def cast(self,p,name,u,t):
        x,y = self.center
        k = self.power
        if name=='weave_hex':
            # Expand one cell into a honeycomb as the hands spread.
            r = min(58,self.stage.floor*.151)*k
            for i in range(6):
                a = i*pi/3+u*2*pi
                pt = x+1.64*r*cos(a),y+1.64*r*sin(a)
                hexagon(p,pt,r*.91,pi/6+u*2*pi,k*.82)
            hexagon(p,self.center,r*1.2,-t,k)
        elif name=='dreamwalk':
            for side in (-1,1):
                pt = x+side*k*(128+16*sin(t*3)),y+23*k*cos(t*4+side)
                frame = sample(self.body.c.parts,'channel',9+7*sin(t*3+side))
                hexagon(p,pt,76*k,t*side,.62*k)
                p.save()
                p.translate(*pt)
                p.scale(-side*3.9,3.9)
                p.translate(0,6)
                p.setOpacity(p.opacity()*.62*k)
                self.body.c.parts.draw(p,frame)
                p.restore()
                a,b = self.body.c.parts.point(frame,'carry')
                hand = self.hand() if side>0 else self.point(*self.body.art_point('other'))
                thread(p,hand,(pt[0]-side*3.9*a,pt[1]+3.9*(b+6)),t,k)
        else:
            for j in range(18):
                v = clamp((u-.15-.019*j)/.52)
                if not 0<v<1:continue
                side = 1 if j%2 else -1
                a = self.hand() if side>0 else self.point(*self.body.art_point('other'))
                at = x+side*(104+87*sin(j*2.4)**2),y-135+67*cos(j*3.4)
                px,py = mix(a,at,v)
                py += sin(v*pi)*(47*cos(j)+12*sin(10*v))
                wings(p,(px,py),10+3*cos(j),t+j,sin(pi*v),side*30)


def perform(stage,trick):
    g = Witch(stage)
    try:
        center = inside(g,g.start[0],stage.floor*.54)
        for u in g.frames(.86):
            g.pose(g.launch(u),mix(g.start,center,smooth(u)),-5*sin(pi*u),u)
            yield 0
        for u in g.frames(3.85):
            k = g.power = smooth(u/.28)*smooth((1-u)/.24)
            g.spell = trick,u
            if trick=='weave_hex':
                key = g.frame('ward',18*smooth(u))
            elif trick=='dreamwalk':
                key = g.frame('channel',18*u)
            else:
                key = g.frame('ward',k*(13+1.7*sin(17*u)))
            g.pose(key,(center[0]+k*7*sin(9*u),center[1]-k*23+4*sin(13*u)),k*4*sin(11*u))
            yield 0
        yield from g.home()
    finally:
        g.done()
