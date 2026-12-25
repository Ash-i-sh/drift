"""Superman's two lead arms, cape flight, desktop reactions and handoff between displays."""
from math import atan2, cos, degrees, dist, pi, radians, sin, tau
import super_cape
from airborne import Conjurer, around, inside, mix, spell_frame, spell_tracks
from motion import clamp, smooth
from screen_play import ink
from suit_fx import disk, flare, line, ring

ID = 'superman'
PREFIX = 'sky-'
MOVES = dict(sonic_clap='Break the sound barrier', solar_charge='Solar recharge', sky_rescue='Stop a meteor')
EVENTS = dict(timer_done='sonic_clap',needs_you='sky_rescue',meeting='sky_rescue',
              returned='solar_charge',hour='solar_charge')
TRANSFER = 'Fly to the next notch'
RED, BLUE, GOLD = '#ff3946','#79dfff','#ffd274'


def sample(parts,name,index):
    return spell_frame(parts,PREFIX,name,index)


def ready(look):
    if not spell_tracks(look,ID,PREFIX):return False
    p = look.parts
    return all(p.point(key,pt) for name in ('sweep','bolt','ward','channel','drift','flight','rise')
               for key in p.motion[PREFIX+name] for pt in ('eye','eye2','mouth','shield'))


def shock(p,at,r,k):
    if k<=0:return
    for offset,col in ((1.,BLUE),(.87,'#fff7d3'),(.71,RED)):
        ring(p,*at,r*offset,ink(col,k),1+2*k)
    for j in range(16):
        a = j*tau/16
        d = r*(1+.2*(j%2))
        line(p,at[0]+d*cos(a),at[1]+d*sin(a),at[0]+d*.8*cos(a),at[1]+d*.8*sin(a),ink(GOLD,k),1.6)


def solar(p,at,r,t,k):
    flare(p,*at,r*1.45,GOLD,k)
    for j in range(14):
        a = j*tau/14+t*.36
        f = .75+.22*sin(3*t+j)
        line(p,at[0]+r*f*cos(a),at[1]+r*f*sin(a),at[0]+r*.3*cos(a),at[1]+r*.3*sin(a),ink(GOLD,k),1.7)
    disk(p,at,r*.46,r*.46,ink('#ffea92',k))
    flare(p,*at,r*.65,'#fffbd1',k)


class Kryptonian(Conjurer):
    prefix = PREFIX
    glow = GOLD

    def __init__(self,stage):
        from super_games import GAMES
        self.games = GAMES
        super().__init__(stage)
        self.effect = None
        self.thrust = 0.

    bob = staticmethod(super_cape.bob)
    shape = staticmethod(super_cape.shape)
    paint = staticmethod(super_cape.draw)

    @staticmethod
    def rest_frame(b):
        return super_cape.frame(b,Kryptonian.hold)

    @staticmethod
    def hold(b):
        """The rest of a download without the pictures for the new one."""
        tick = int(b.s.clock*9)
        blink = b.c.parts.motion.get(PREFIX+'blink',())
        if tick%48<len(blink):return blink[tick%48]
        return sample(b.c.parts,'drift',tick%16)

    @staticmethod
    def greeting(u):
        return PREFIX+'ward',u

    @staticmethod
    def support(p,b):
        # Air curling under the boots. He has no jets, platform or tether.
        u = b.u*b.scale.v
        for i in (0,1):
            f = (b.s.clock*.67+i*.5)%1
            p.save()
            p.translate(b.x,b.y+(9+f*3)*u)
            p.scale(1,.19)
            ring(p,0,0,(3.6+f*4.1)*u,ink(BLUE,.56*sin(pi*f)),2.5,210*f,273)
            p.restore()

    def socket(self,name):
        return self.point(*self.body.art_point(name))

    def pose(self,key,center,angle=0.,amount=1.):
        super().pose(key,center,angle,amount)
        # Bank around the chest instead of swinging the whole body around the hips.
        b = self.body
        a = radians(angle)
        r = 6*b.u*b.scale.v
        b.x,b.y = center[0]-r*sin(a),center[1]+r*cos(a)
        self.thrust = 0.

    def launch(self,u):
        return self.frame('ward',5*sin(pi*u)*smooth(u/.4))     # first the knee comes down

    def soar(self,center,direction,power,amount=1.):
        # Opposite arms have separate frames to keep the badge the right way round.
        self.pose(self.frame('flight' if direction>=0 else 'rise',13*power),center,direction*power,amount)
        self.thrust = power

    def take(self,pose,t,dt):
        super().take(pose,t,dt)
        show = self.stage.spectacle
        if t>=.86 and hasattr(show,'bank'):show.bank(self)

    def dash(self,target,duration=None,arc=0.,shrink=False):
        start = self.center
        length = dist(start,target)
        if duration is None:duration = .85+length/875
        dx,dy = target[0]-start[0],target[1]-start[1]
        for u in self.frames(duration):
            k = smooth(u)
            x,y = mix(start,target,k)
            tangent = dy-arc*pi*cos(k*pi)
            heading = degrees(atan2(dx,-tangent)) if length>12 else 0.
            drive = smooth(u/.31)*smooth((1-u)/.32)*smooth(length/116)
            self.soar((x,y-arc*sin(pi*k)),heading,drive,1-smooth((u-.62)/.38) if shrink else 1.)
            yield 0

    def home(self):
        from air_travel import landing
        if self.body.clip_frame==self.frame('channel',15):
            for u in self.frames(.27):
                self.pose(self.frame('channel',15+3*smooth(u)),self.center)
                yield 0
        self.effect = None
        end = landing(self.stage)
        yield from self.dash(end,arc=min(38,abs(self.center[1]-end[1])*.19),shrink=True)
        for u in self.frames(.32):
            self.pose(self.rest_frame(self.body),(end[0],end[1]+5*sin(pi*u)),0,0)
            yield 0

    def transfer(self,other,side,vertical,patrol):
        from air_travel import landing
        s = self.stage
        if other is self:
            mid = inside(self,s.right*(.75 if self.start[0]<s.right/2 else .25),s.floor*.52)
            yield from self.dash(mid,1.12)
            yield from self.home()
            return
        start,end = self.start,landing(other.stage)
        if patrol:
            # The longer rescue patrol dips into the display before accelerating away.
            start = inside(self,start[0]+side*56,s.floor*.54)
            yield from self.dash(start,.91)
            for u in self.frames(.78):
                self.pose(self.frame('ward',9*sin(pi*u)),start)
                yield 0
        if vertical:
            edge = start[0],s.floor+95 if side>0 else -95.
            arrival = end[0],-95. if side>0 else other.stage.floor+95
            heading = 176. if side>0 else 0.
        else:
            edge = (s.right+100 if side>0 else s.left-100),min(s.floor*.6,start[1]+91)
            arrival = (other.stage.left-100 if side>0 else other.stage.right+100),min(other.stage.floor*.6,end[1]+91)
            heading = side*89
        # Brake only after crossing the seam. The destination owns the second half.
        for u in self.frames(1.32):
            k = u*u
            x,y = mix(start,edge,k)
            self.soar((x,y+18*sin(pi*k)),heading,smooth(u/.6),1. if patrol else smooth(u/.4))
            yield 0
        self.body.hidden,other.body.hidden = True,False
        for u in self.frames(1.32):
            k = 1-(1-u)**2
            x,y = mix(arrival,end,k)
            other.soar((x,y+18*sin(pi*k)),heading,smooth((1-u)/.61),1-smooth((u-.6)/.4))
            yield 0
        for u in self.frames(.34):
            other.pose(other.rest_frame(other.body),end,0,0)
            yield 0

    def step(self,dt):
        pass

    def rect(self):
        r = 29*self.body.u*self.body.scale.v+32
        if self.effect:r = max(266,r)
        if self.thrust:r += 92
        return around(self.center,r)

    def draw(self,p):
        b = self.body
        if b.hidden:return
        t = self.stage.clock
        if self.thrust:
            p.save()
            p.translate(*self.center)
            p.rotate(self.angle)
            power = self.thrust
            for j in range(8):
                u = (t*2.7+.618*j)%1
                x = (j-3.5)*3.5*b.u
                y = 22+u*(30+72*power)
                line(p,x,y,x*.79,y+30*power,ink((BLUE,RED,GOLD)[j%3],power*(1-u)*.78),1.8)
            p.restore()
        elif self.effect:
            self.paint_move(p,*self.effect)
        else:self.support(p,b)

    def paint_move(self,p,key,u):
        x,y = self.center
        t = self.stage.clock
        k = smooth(u/.18)*smooth((1-u)/.19)
        if key=='sonic_clap':
            at = mix(self.hand(),self.socket('other'),.5)
            if u<.55:
                for point in (self.hand(),self.socket('other')):flare(p,*point,22,GOLD,k)
            else:
                f = clamp((u-.55)/.44)
                shock(p,(x,y-4),12+186*f,1-f)
                flare(p,*at,64,GOLD,(1-f)**4)
        elif key=='solar_charge':
            at = self.socket('shield')
            sun = (x-106,y-78)
            solar(p,sun,43,t,k)
            for i in range(9):
                a = (u*2+i/9)%1
                px,py = mix(sun,at,a)
                flare(p,px,py+26*sin(pi*a)*cos(t*3+i),10,GOLD,k*sin(pi*a))
            flare(p,*at,54,GOLD,k)
        else:
            at = self.hand()
            f = smooth((u-.12)/.45)
            pos = mix((x+145,y-118),(at[0]+14,at[1]-14),f)
            if u<.57:
                for j in range(6):
                    flare(p,pos[0]+j*7,pos[1]-j*5,22-j*2,RED,k*(1-j/6))
            else:
                shock(p,pos,78*smooth((u-.57)/.32),1-smooth((u-.57)/.32))
            disk(p,pos,17,17,ink('#8d4939',k))
            for i in range(8):
                a = i*2.4+t*(1-f)
                r = 4+i%4*2.56
                disk(p,(pos[0]+r*cos(a),pos[1]+r*sin(a)),3,3,ink('#391e2a',k))
            flare(p,*pos,26,GOLD,k*(1-f))


def perform(stage,trick):
    g = Kryptonian(stage)
    try:
        center = inside(g,stage.right*.5,stage.floor*.57)
        for u in g.frames(.81):
            g.pose(g.launch(u),mix(g.start,center,smooth(u)),4*sin(pi*u),u)
            yield 0
        for u in g.frames(3.2):
            lift = sin(pi*u)**2
            g.effect = trick,u
            if trick=='sonic_clap':
                key = g.frame('ward',12*smooth(u/.55)+6*smooth((u-.55)/.45))
                offset = 0.,-12*lift
            elif trick=='solar_charge':
                key = g.frame('ward',5*min(smooth(u/.31),smooth((1-u)/.31)))
                offset = 8*sin(tau*u),-34*lift
            else:
                key = g.frame('channel',15*smooth(u/.57)+3*smooth((u-.57)/.43))
                offset = -14*sin(tau*u),-21*lift
            g.pose(key,(center[0]+offset[0],center[1]+offset[1]),offset[0]*.27)
            yield 0
        yield from g.home()
    finally:
        g.done()
