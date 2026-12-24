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


def ready(look):
    return spell_tracks(look,ID,PREFIX)


def sample(parts,name,index):
    return spell_frame(parts,PREFIX,name,index)


def enchant(p,b,story):
    # The sockets are projected from each rendered head turn, in the same
    # local coordinates as the artwork (including a mirrored story pose).
    from kinds import sprite_frame
    rig = getattr(story,'rig',None)
    key = rig.key if rig else sprite_frame(b)
    parts = b.c.parts
    if not parts.point(key,'iris'):return
    for track,peak in (('ward',10),('channel',8),('bolt',9)):
        poses = parts.motion[PREFIX+track]
        if key not in poses:continue
        k = smooth(1-abs(poses.index(key)-peak)/5)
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

    @staticmethod
    def rest_frame(b):
        tick = int(b.s.clock*9)
        blink = b.c.parts.motion.get('hex-blink',())
        if tick%32<len(blink):return blink[tick%32]
        return sample(b.c.parts,'drift',tick%16)

    @staticmethod
    def greeting(u):
        return 'hex-channel',u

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
                wisp(p,pt,size*(4.2+2*power+.62*sin(t*5+j)),t+j,.76+.24*power)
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
                frame = self.frame('channel',9+7*sin(t*3+side))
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
