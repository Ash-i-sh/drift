"""Doctor Doom. The cape, gaze and joints move together in each rendered pose."""
from math import atan2, cos, pi, sin
from PySide6.QtCore import QPointF, Qt
from airborne import Airborne, around, inside, mix, span
from doom_fx import JADE, jets, lightning, seal, shield
from motion import clamp, lerp, smooth
from suit_fx import flare

ID = 'doctor-doom'
MOVES = dict(mirror_gate='Open the Mirror Gate', iron_ward='Cast a force field', gauntlet_charge='Charge the gauntlets')
EVENTS = dict(timer_done='gauntlet_charge',needs_you='iron_ward',meeting='iron_ward',returned='mirror_gate',hour='gauntlet_charge')
LENGTHS = dict(rise=14, drift=16, flight=14, channel=19, ward=19, bolt=17, sweep=25)


def ready(look):
    if not look or look.id!=ID or not look.parts:return False
    p = look.parts
    if not p.point('hang','grip'):return False
    for name,count in LENGTHS.items():
        seq = p.motion.get('doom-'+name,())
        if len(seq)!=count or not all(p.point(key,'carry') and p.point(key,'other') for key in seq):
            return False
    return True


def sample(parts,name,index):
    seq = parts.motion['doom-'+name]
    return seq[round(clamp(index,0,len(seq)-1))]


class Monarch(Airborne):
    glow = JADE
    portal_colour = JADE

    @staticmethod
    def rings(p,r,t):
        seal(p,(0,0),r,t)

    def arc(self,p,target,t,power):
        lightning(p,self.hand(),target,t,power)

    def __init__(self,stage):
        from doom_games import GAMES
        self.games = GAMES
        super().__init__(stage)
        self.field = self.double = None
        self.power = self.shield = self.wind = 0.

    def frame(self,name,index):
        return sample(self.body.c.parts,name,index)

    def hover(self,t):
        return self.frame('drift',int(t*9)%16)

    @staticmethod
    def rest_frame(b):
        return sample(b.c.parts,'drift',int(b.s.clock*9)%16)

    @staticmethod
    def greeting(u):
        return 'doom-channel',u

    @staticmethod
    def support(p,b,lift=.68,wind=0.):
        transform = b.picture_transform()
        feet = [transform.map(QPointF(*pt)) for name in ('left','right') if (pt:=b.art_point(name))]
        p.save()
        if b.aperture is not None:p.setClipPath(b.aperture,Qt.IntersectClip)
        jets(p,[(pt.x(),pt.y()) for pt in feet],b.s.clock,lift*min(1.,b.scale.v),wind)
        p.restore()

    def launch(self,u):
        return self.frame('rise',13-4*sin(pi*u))

    def aim_at(self,target,kick=0.):
        dx = target[0]-self.center[0]
        dy = target[1]-self.center[1]+6*self.body.u
        # The right arm crosses the chest and reaches round the far shoulder.
        goal = 12+clamp(dx/44,-1,1)*clamp(6-4.3*atan2(dy,abs(dx)+3),0,12)
        previous, = self.aim.now
        index, = self.aim.step((clamp(goal+kick,0,24),),self.stage.dt)
        limit = 70*self.stage.dt
        index = clamp(index,previous-limit,previous+limit)
        self.aim.now = (index,)
        return self.frame('sweep',index)

    def lower(self,u):
        return self.frame('sweep',lerp(self.aim.now[0],14,smooth(u)))

    def take(self,pose,t,dt):
        show = self.stage.spectacle
        u = clamp(t/.86)
        if u<1:
            key,lean = self.launch(u),-6*sin(pi*u)
        else:
            key,lean = show.action(pose)
        target = show.inside(pose.x,pose.y+4*sin(3*t))
        x,y = self.place.step(mix(self.start,target,smooth((t-.09)/.6)),dt)
        vx,_ = self.place.speed
        self.wind = clamp(vx*.04,-20,20)
        bank, = self.roll.step((clamp(lean+.014*vx,-15,15),),dt)
        self.pose(key,(x,y+8*sin(pi*u)),bank,u)

    def home(self):
        self.field = self.double = None
        self.wind = self.power = 0.
        from air_travel import journey
        yield from journey(self)

    def charge(self,u):
        self.shield = sin(pi*u)**2
        return self.frame('ward',18*u)

    def ignite(self):
        self.power = 1.

    def transit(self,u,side,center,amount):
        self.wind = side*16*u
        self.pose(self.frame('flight',13*smooth(u/.78)),center,side*7*sin(pi*u),amount)
        self.body.face = side

    def step(self,dt):
        if self.travelling:self.power = max(0.,self.power-dt*3)

    def rect(self):
        box = around(self.center,118*self.body.u*self.body.scale.v/4+42)
        if self.field:box = box.united(span(self.hand(),self.field[0],53))
        if self.double:box = box.united(around(self.double[0],125))
        return box

    def draw(self,p):
        b,t = self.body,self.stage.clock
        p.save()
        if self.shield:
            shield(p,self.center,21*b.u*b.scale.v*self.shield,t,self.shield)
        if self.double:
            center,key,k = self.double
            seal(p,center,86*k,-t,k)
            p.save()
            p.translate(*center)
            p.scale(-3.6*k,3.6*k)
            p.translate(0,6)
            p.setOpacity(.83*k)
            b.c.parts.draw(p,key)
            p.restore()
            px,py = b.c.parts.point(key,'carry')
            reflected = center[0]-3.6*k*px,center[1]+3.6*k*(py+6)
            lightning(p,self.hand(),reflected,t,k)
        if self.field:
            pt,k = self.field
            seal(p,pt,30+3*sin(t*9),t,k)
            lightning(p,self.hand(),pt,t,k)
        if self.power:
            a,c = self.hand(),self.point(*b.art_point('other'))
            for pt in (a,c):
                seal(p,pt,25*self.power,t,self.power)
                flare(p,*pt,18,JADE,self.power)
            lightning(p,a,c,t,self.power)
        if not b.hidden:self.support(p,b,.68+.32*smooth(b.scale.v-1+abs(self.wind)*.04),self.wind)
        p.restore()


def perform(stage,trick):
    """A reflected double, a suit shield or a circuit closed between the gloves."""
    g = Monarch(stage)
    try:
        x = g.start[0]
        if trick=='mirror_gate':x = min(x-82,stage.right-282)
        center = inside(g,x,stage.floor*.48)
        for u in g.frames(.88):
            g.pose(g.launch(u),mix(g.start,center,smooth(u)),6*sin(pi*u),u)
            yield 0
        for u in g.frames(3.4):
            t = u*3.4
            k = smooth(t/.7)*smooth((3.4-t)/.76)
            x,y = center
            if trick=='mirror_gate':
                key = g.frame('channel',6*k+2*k*sin(t*4))
                at = inside(g,x+174+18*cos(t*3),y+17*sin(4*t))
                g.double = at,g.frame('bolt',16*smooth((t-.76)/1.7)),k
            elif trick=='iron_ward':
                key = g.frame('ward',k*(11+2*sin(5*t)))
                g.shield = k*(.95+.05*cos(t*9))
            else:
                key = g.frame('ward',k*(6+2*sin(6*t)))
                g.power = k
                y -= 20*k
            g.pose(key,(x,y+6*sin(5*t)),3*k*sin(t*4))
            yield 0
        yield from g.home()
    finally:
        g.done()
