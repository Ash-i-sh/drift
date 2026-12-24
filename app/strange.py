"""Cloak flight, sling-ring travel and Doctor Strange's three solo spells."""
from math import cos, pi, sin, tau
from PySide6.QtCore import Qt

from airborne import Conjurer, around, inside, mix, spell_frame, spell_tracks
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


def ready(look):
    return spell_tracks(look,ID,PREFIX)


def sample(parts,name,index):
    return spell_frame(parts,PREFIX,name,index)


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
    def rest_frame(b):
        tick = int(b.s.clock*9)
        blink = b.c.parts.motion.get('gate-blink',())
        if tick%48<len(blink):return blink[tick%48]
        return sample(b.c.parts,'drift',tick%16)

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
