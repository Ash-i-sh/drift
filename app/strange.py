"""Cloak flight, sling-ring travel and Doctor Strange's three solo spells."""
from collections import deque
from math import cos, pi, sin, tau
from types import SimpleNamespace
from PySide6.QtCore import Qt

from airborne import Conjurer, around, inside, mix, spell_tracks
from motion import clamp, smooth
from portal_fx import AMBER, CORE, compass, crossing, gate, strand
from screen_play import ink
from suit_fx import disk, flare, line, ring

ID = 'doctor-strange'
PREFIX = 'gate-'
MOVES = dict(sling_ring='Open the gates', time_loop='Rewind time', mirror_shields='Mirror shields')
EVENTS = dict(timer_done='time_loop',needs_you='mirror_shields',meeting='sling_ring',
              returned='sling_ring',hour='time_loop')
JADE = '#50ffc3'
BOB = 2.45          # how fast he bobs under the notch: Stage.grip
PACE = 12.,20.,330. # pictures a second on the way to another pose: at least, more for each one still to go, at most
FREE = 30.,15.,240. # the same where nothing is timed: he sets off more softly, and is there as soon
ARMS = 60.          # pictures a second for arms that come up from his sides or go down again
TUG = .42           # the part of a start in which the cloak goes first


def ready(look):
    return spell_tracks(look,ID,PREFIX)


def painted(parts,a,b):
    """The pictures for the way from one pose to the next, in this order. Every pose without them is a cut."""
    return parts.between.get((a,b)) or parts.between.get((b,a),())[::-1]


def sample(parts,name,index):
    """A place in one of his rows. Between two poses it gives the picture painted for that part of the way."""
    row = parts.motion[PREFIX+name]
    index = clamp(index,0,len(row)-1)
    i = min(int(index),max(0,len(row)-2))
    if index==i:return row[i]
    way = row[i],*painted(parts,row[i],row[i+1]),row[i+1]
    return way[round((index-i)*(len(way)-1))]


def steps(parts):
    """Which picture follows which, over all his rows and the ways between them."""
    if (found:=parts.__dict__.get('steps')) is None:
        found = parts.__dict__['steps'] = {}
        def join(*row):
            for a,b in zip(row,row[1:]):
                if a!=b:
                    found.setdefault(a,{})[b] = found.setdefault(b,{})[a] = None
        rest,drift = (parts.motion.get(PREFIX+name,()) for name in ('rest','drift'))
        for name,row in parts.motion.items():
            if name.startswith((PREFIX,'act-')) or name=='walk':
                if name in (PREFIX+'rest',PREFIX+'drift','walk'):row = *row,row[0]
                for a,b in zip(row,row[1:]):join(a,*painted(parts,a,b),b)
        for (a,b),way in parts.between.items():join(a,*way,b)
        # The rest was painted over two rounds of the drift.
        for i,key in enumerate(rest):
            if 32*i%len(rest)==0:join(key,drift[32*i//len(rest)%16])
        parts.__dict__['routes'] = {}
    return found


def route(parts,a,b):
    """The shortest way from one picture to another, without the first, or nothing."""
    near = steps(parts)
    if a not in near or b not in near:return ()
    known = parts.__dict__['routes']
    if (a,b) not in known:
        came,edge = {a:None},deque([a])
        while edge and b not in came:
            for key in near[now:=edge.popleft()]:
                if key not in came:
                    came[key] = now
                    edge.append(key)
        way,key = [],b
        while came.get(key):
            way.append(key)
            key = came[key]
        known[a,b] = tuple(way[::-1])
    return known[a,b]


def resting(parts,clock):
    """He floats: one round for two of the bob, so that chest, cape and boots go with it."""
    rest = parts.motion.get(PREFIX+'rest')
    if not rest:return sample(parts,'drift',int(clock*9)%16)
    wink = parts.motion.get(PREFIX+'wink',())      # once in every round he shuts his eyes
    return between(parts,(rest[0],*wink,*rest[len(wink)+1:]),clock*BOB/(4*pi)%1)


def between(parts,row,u):
    """A row that goes round, at u of 1. After each picture comes the one painted for the way to the next."""
    at = clamp(u)*len(row)
    i = min(int(at),len(row)-1)
    way = row[i],*painted(parts,row[i],row[(i+1)%len(row)])
    return way[min(len(way)-1,int((at-i)*len(way)))]


def held(parts,key,t):
    """A pose that has been held for t seconds: he breathes in it and goes a little way to and fro, on the pictures
    that lead to it and on from it. In flight that is the cape in the wind. A pose outside his rows has no such pictures
    near enough: there the breath of supple.py carries it alone."""
    if key==parts.motion[PREFIX+'drift'][0]:return resting(parts,t)
    known = parts.__dict__.setdefault('holds',{})
    if key not in known:
        name = key.rpartition('-')[0]
        row = parts.motion[PREFIX+name] if name in ('rise','flight','channel','ward','bolt','sweep') else ()
        if key in row:
            i = row.index(key)
            back,on = (painted(parts,key,row[n]) if 0<=n<len(row) else () for n in (i-1,i+1))
        else:
            near = tuple(steps(parts).get(key,())) if '-to-' in key else ()
            back,on = near[:1],near[1:2]
        known[key] = *back[::-1],key,*on
    row = known[key]
    at,wave = row.index(key),sin(t*(13 if key.startswith('flight') else BOB))
    on = len(row)-1-at
    if not at or not on:wave = abs(wave) if on else -abs(wave)
    return row[at+round(wave*(on if wave>0 else at))]


def dial(p,at,r,t,k):
    if k<=0:return
    p.save()
    p.translate(*at)
    p.setOpacity(p.opacity()*clamp(k))
    flare(p,0,0,1.32*r,JADE,.42)
    for a in (.73,1.):
        ring(p,0,0,r*a,ink(JADE,.26),4)
        ring(p,0,0,r*a,JADE,1.2)
    for j in range(24):
        a = j*pi/12-t*.4
        x,y = r*cos(a),r*sin(a)
        d = .73 if j%2==0 else .85
        line(p,x*d,y*d,x*.98,y*.98,JADE,1.4)
    for n,d in ((1,.46),(6,.72)):
        line(p,0,0,d*r*sin(n*t),-d*r*cos(n*t),CORE,2)
    flare(p,0,0,r*.23,CORE)
    p.restore()


class Sorcerer(Conjurer):
    prefix = PREFIX
    glow = portal_colour = AMBER
    gate_extent = 1.8

    def __init__(self,stage):
        from strange_games import GAMES
        self.games = GAMES
        super().__init__(stage)
        self.wind = self.power = 0.
        self.spell = self.catch = None

    @staticmethod
    def glide(b,key):
        """The picture to show on the way to the one that is wanted. He never cuts from one pose to another: he goes
        there over the pictures painted between them, the faster the farther it is, and is there within a quarter of a
        second. A pose he holds goes on living."""
        parts,(name,u) = b.c.parts,getattr(b,'sprite_action',None) or ('',0.)
        if name.startswith(('act-',PREFIX)) and key in (row:=parts.motion.get(name,())):key = between(parts,row,u)      # his own actions and the greeting
        now,g = b.s.clock,b.__dict__.setdefault('gliding',SimpleNamespace(at=-9.,since=0.,start='',left=0.,rest=0.,want='',there=0.))
        if now!=g.at:g.at,g.since,g.start,g.left = now,now-g.at,b.give.key,g.rest
        if key!=g.want:g.want,g.there = key,None
        if g.there is None or g.since>.25:
            way = route(parts,g.start,key) if 0<g.since<.25 and g.start!=key else ()
            least,more,most = PACE if b.clip_frame or getattr(b.s,'suit_scene',None) else FREE
            step = g.since*min(most,least+more*len(way))
            if way and way[0].startswith('idle-to-'):step = min(step,g.since*ARMS)
            go = g.left+step if way else 0.
            if go<len(way):
                g.rest = go%1
                b.give.held = 0.
                return way[int(go)-1] if go>=1 else g.start
            g.rest,g.there = 0.,now
        stands = now-g.there
        # A picture that stood for a moment fades into the next one. On a painted way that would only be a ghost.
        if stands<.2 or key==parts.motion[PREFIX+'drift'][0]:b.give.held = 0.
        return held(parts,key,stands)

    @staticmethod
    def rest_frame(b):
        parts = b.c.parts
        if not parts.motion.get(PREFIX+'rest'):
            tick = int(b.s.clock*9)
            blink = parts.motion.get('gate-blink',())
            if tick%48<len(blink):return blink[tick%48]
            return sample(parts,'drift',tick%16)
        # Pulled along, cape and boots stay behind. It takes a clear pull to begin and a calm moment to end.
        pull = -b.lag.v if b.mode=='rope' else 0.
        b.pulled = abs(pull)>(1.3 if b.__dict__.get('pulled') else 2.4)
        if not b.pulled:return resting(parts,b.s.clock)
        return sample(parts,'flight',1.05*pull-1) if pull>0 else sample(parts,'pull',.8*-pull-1)

    def frame(self,name,index):
        return sample(self.body.c.parts,name,index)

    def hover(self,t):
        return resting(self.body.c.parts,self.stage.clock)

    def launch(self,u):
        # The cloak wants to go first. It fills, takes him by the shoulders, and he comes along.
        if PREFIX+'tug' not in self.body.c.parts.motion:return super().launch(u)
        if u<TUG:return self.frame('tug',9*u/TUG)
        return super().launch((u-TUG)/(1-TUG))

    @staticmethod
    def greeting(u):
        return 'gate-ward',u

    @staticmethod
    def support(p,b,power=0.,wind=0.):
        # A thin trail lifts from the boots. Leave the casting hand clear for props.
        p.save()
        if b.aperture is not None:p.setClipPath(b.aperture,Qt.IntersectClip)
        size = b.u*b.scale.v
        if abs(wind)<9 and b.aperture is None and size>0:
            p.save()
            p.translate(b.x,b.y+size*11.6)
            p.scale(1,.24)
            compass(p,(0,0),size*7.6,b.s.clock,.72*(1-abs(wind)/9))
            p.restore()
        for j,name in enumerate(('left','right')):
            if pt:=b.art_point(name):
                q = b.picture_transform().map(*pt)
                for i in range(4):
                    u = (i*.25+b.s.clock*.71+.16*j)%1
                    a = 6*u+i+j
                    x = q[0]+size*1.6*cos(a)-wind*u
                    y = q[1]+size*(1.4-u*6)
                    flare(p,x,y,size*(.8+.6*power),AMBER,.74*sin(pi*u))
        p.restore()

    @staticmethod
    def rings(p,r,t):
        gate(p,(0,0),r,t,width=1.)

    def arc(self,p,target,t,power):
        strand(p,self.hand(),target,t,power)

    def charge(self,u):
        self.power = smooth(u/.54)
        return self.frame('channel',15*smooth(u/.85))

    def ignite(self):
        self.power = 1.

    def step(self,dt):
        if self.travelling:self.power = max(0.,self.power-2.6*dt)

    def home(self):
        from air_travel import journey
        self.catch = self.spell = None
        self.power = self.wind = 0.
        yield from journey(self)

    def rect(self):
        box = around(self.center,27*self.body.u*self.body.scale.v+42)
        if self.spell:box = box.united(around(self.center,291))
        if self.catch:
            for r in self.catch.rects():box = box.united(r)
        return box

    def draw(self,p):
        if self.body.hidden:return
        t = self.stage.clock
        self.support(p,self.body,self.power,self.wind)
        if self.catch:self.catch.draw(p,t)
        if self.spell:self.cast(p,*self.spell,t)
        elif self.power:compass(p,self.hand(),27,t,self.power)

    def cast(self,p,name,u,t):
        k = self.power
        x,y = self.center
        if name=='sling_ring':
            a,b = (x-116,y+40),(x+119,y-57)
            gate(p,a,55,t,k)
            gate(p,b,55,t,k,spin=-1)
            strand(p,self.hand(),b,t,k)
            # One orb emerges at the other end as it disappears into the first.
            d = (u-.52)*430
            def orb(p):
                flare(p,0,0,36,AMBER,k)
                disk(p,(0,0),9,9,ink(CORE,k))
            crossing(p,b,a,d,37,orb)
        elif name=='time_loop':
            phase = 2*pi*sin(pi*u)**2
            dial(p,(x,y),114,phase,k)
            for j in range(6):
                a = phase+j*pi/3
                flare(p,x+125*cos(a),y+125*sin(a),21,JADE,k)
        else:
            for side in (-1,1):
                at = (x+side*103*k,y-28*cos(u*tau)*k)
                compass(p,at,54*k,t*side,k)
                hand = self.hand() if side>0 else self.point(*self.body.art_point('other'))
                strand(p,hand,at,t,k)


def perform(stage,trick):
    g = Sorcerer(stage)
    try:
        center = inside(g,g.start[0],stage.floor*.54)
        for u in g.frames(.86):
            g.pose(g.launch(u),mix(g.start,center,smooth(u)),5*sin(pi*u),u)
            yield 0
        for u in g.frames(3.8):
            k = g.power = smooth(u/.27)*smooth((1-u)/.25)
            g.spell = trick,u
            if trick=='time_loop':
                # Rewind the gesture, the clock hands and the flight along the same path.
                v = sin(pi*u)**2
                key = g.frame('bolt',14*v)
                offset = 32*sin(tau*v),-22*v
            elif trick=='sling_ring':
                key = g.frame('channel',18*u)
                offset = 14*sin(tau*u),-14*k
            else:
                key = g.frame('ward',18*smooth(u))
                offset = 9*sin(tau*u),-26*k
            g.pose(key,(center[0]+offset[0],center[1]+offset[1]),offset[0]*.19)
            yield 0
        yield from g.home()
    finally:
        g.done()
