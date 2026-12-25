"""Thor. The hammer stays in the fist until release and returns to its moving socket."""
from math import atan2, cos, degrees, dist, pi, radians, sin, tau
from PySide6.QtCore import QRectF
from shiboken6 import isValid
from airborne import Conjurer, around, inside, mix, spell_frame, spell_tracks
from motion import clamp, smooth
from screen_play import ink
from suit_fx import flare, ring
from thunder import SKY, ICE, HOT, aurora, bolt, bridge, flash, hammer, impact, lightning, sky, storm, tip

ID = 'thor'
PREFIX = 'storm-'
MOVES = dict(sky_strike='Call the thunder',hammer_recall='Throw and recall Mjolnir',cyclone='Fly on Mjolnir',bifrost='Open the Bifrost')
EVENTS = dict(timer_done='sky_strike',meeting='hammer_recall',needs_you='hammer_recall',
              hour='cyclone',returned='bifrost')
TRANSFER = 'Ride the Bifrost to the next notch'
LIGHTS = ('eye','eye2','l0','r0','l1','r1','l2','r2')
SOCKETS = ('haft','axe','hammer','blade','left','right',*LIGHTS)


def ready(look):
    if not spell_tracks(look,ID,PREFIX) or not look.parts.can('mjolnir'):return False
    if len(look.parts.motion.get(PREFIX+'blink',()))!=2:return False
    for side in (-1,1):
        for index in range(32):
            key = sail(side,index)
            if not look.parts.can(key) or not all(look.parts.point(key,p) for p in SOCKETS):return False
    return all(look.parts.point(key,point) for name,track in look.parts.motion.items()
               if name.startswith(PREFIX) for key in track for point in SOCKETS)


def sample(parts,name,index):
    return spell_frame(parts,PREFIX,name,index)


def equip(p,b,story):
    from kinds import sprite_frame
    actor = getattr(b,'thunder',None)
    key = story.rig.key if story and story.body is b and story.rig else sprite_frame(b)
    parts = b.c.parts
    if not key or not parts.point(key,'haft'):return
    t = b.s.clock
    power = actor.charge if actor else .15+.14*sin(t*3)
    if power<.27:return
    # The weapons and fingers share the same rendered geometry.
    if actor and not actor.loose and key.startswith(('bolt-','rise-','ward-','sweep-','east-','west-')):
        pt = parts.point(key,'blade' if key.startswith(('ward-','sweep-')) else 'hammer')
        flash(p,pt,3.36,t,power*.67)
    for name in LIGHTS:
        if pt:=parts.point(key,name):
            r = .57 if name.startswith('eye') else 1.4 if name.endswith('0') else 1.
            flare(p,*pt,r*1.77,SKY,power)
            flare(p,*pt,r,ICE,power)
            flare(p,*pt,r*.56,HOT,power)


def sail(side,index):
    return f'{"east" if side>0 else "west"}-{index:02}'


def glide(parts,side,lift,phase,braking):
    """Bring the lowered hand through shoulder height before a new reach."""
    if lift>=1:return sail(side,8+int(phase)%16)
    if braking:return sail(side,31-round(7*lift))
    if lift<.4:return sample(parts,'rise',6*lift/.4)
    return sail(side,min(7,int(8*(lift-.4)/.6)))


def touchdown(parts,side,u):
    """Reach out for balance, fold the knees on contact and stand back up."""
    if u<.32:return sample(parts,'rise',6*smooth(u/.32))
    if u<.64:return sail(side,round(4*smooth((u-.32)/.32)))
    return sail(side,25+round(6*smooth((u-.64)/.36)))


class HammerPull:
    """Follow the hammer's accelerating arc with a damped, gravity-loaded body."""
    def __init__(self,start,end,duration):
        self.start,self.end,self.duration = start,end,duration
        self.side = 1 if end[0]>=start[0] else -1
        self.height = min(68,abs(end[0]-start[0])*.21)
        # An almost vertical ascent bows out to the hammer side. The boots
        # follow the change in heading as he levels out under the notch.
        rise = max(0.,start[1]-end[1])
        self.bow = min(66.,rise*.16)*smooth(1-abs(end[0]-start[0])/max(1.,rise*.75))
        self.x,self.y = start
        self.vx = self.vy = self.age = 0.
        self.cycles = max(1,round(duration*.86))

    def advance(self,u):
        # Integrate in seconds even if a display drops a frame. The hammer
        # accelerates first and comes to rest before the cape and boots settle.
        while self.age<u*self.duration:
            dt = min(1/120,u*self.duration-self.age)
            self.age += dt
            t = self.age/self.duration
            f = smooth((t-.062)/.758)
            x,y = mix(self.start,self.end,f)
            x += self.side*self.bow*sin(pi*f)
            y -= self.height*sin(pi*f)
            w = 21/max(1.,self.duration*.58)
            self.vx += dt*(w*w*(x-self.x)-1.46*w*self.vx)
            self.vy += dt*(w*w*(y-self.y)-1.46*w*self.vy+1250*sin(pi*t))
            self.x += self.vx*dt
            self.y += self.vy*dt
        return mix((self.x,self.y),self.end,smooth((u-.86)/.14))

    def frame(self,u):
        if u<.24:index = int(8*u/.24)
        elif u<.73:index = 8+int(16*self.cycles*(u-.24)/.49)%16
        else:index = 24+min(7,int(8*(u-.73)/.27))
        return sail(self.side,index)


class Asgardian(Conjurer):
    prefix = PREFIX
    glow = ICE

    def __init__(self,stage):
        from thor_games import GAMES
        super().__init__(stage)
        self.games = GAMES
        self.body.thunder = self
        self.charge = self.drive = self.rainbow = 0.
        self.strike = self.loose = self.gate = None
        self.trail = []
        self.ground = None
        self.origin = self.start
        self.projecting = self.owns_window = False

    def project(self):
        # A ball and the other games already manage their own windows.
        from suit_display import open_window
        self.projecting = True
        if not self.stage.theatre:
            open_window(self.stage)
            self.owns_window = self.stage.theatre is not None

    @staticmethod
    def rest_frame(b):
        tick = int(9*b.s.clock)
        if tick%49<2:return sample(b.c.parts,'blink',tick%49)
        return sample(b.c.parts,'drift',tick%16)

    @staticmethod
    def greeting(u):
        return PREFIX+'bolt',u

    @staticmethod
    def support(p,b):
        t = b.s.clock
        u = b.u*b.scale.v
        p.save()
        p.translate(b.x,b.y+11.3*u)
        p.scale(1,.24)
        for side in (-1,1):
            y = side*3*u
            lightning(p,(-7*u,y),(7*u,-y),t,.62,.72,False)
            ring(p,0,0,8*u,ink(ICE,.58),2.2,(t*110)%360+side*90,125)
        flare(p,0,0,10*u,SKY,.59)
        p.restore()

    def launch(self,u,follow=False):
        # Follow through at shoulder height for a throw. Otherwise lower the arm.
        end = 1. if follow else .8
        if u<.22:return self.frame('rise',6*smooth(u/.22))
        if u>=end:return self.frame('rise',6 if follow else 6*smooth((1-u)/.2))
        return self.frame('bolt',1+int(30*(u-.22)/(end-.22))%15)

    def socket(self,name):
        pt = self.body.art_point(name)
        return self.point(*pt) if pt else self.center

    def held(self):
        return self.socket('haft')

    def blade(self):
        return self.socket('blade')

    def head(self):
        return self.loose[0] if self.loose else self.socket('hammer')

    def heading(self):
        hx,hy = self.held()
        x,y = self.socket('hammer')
        return degrees(atan2(x-hx,hy-y))

    def pose(self,key,center,angle=0.,amount=1.):
        super().pose(key,center,angle,amount)
        b = self.body
        r = 6*b.u*b.scale.v
        b.x,b.y = center[0]-r*sin(radians(angle)),center[1]+r*cos(radians(angle))
        self.drive = 0.

    def plant(self,surface,lift=0.,weight=1.):
        """Align the supporting boot after the pose, scale and lean have been applied."""
        feet = max(self.socket(side)[1] for side in ('left','right'))
        dy = (surface-lift-feet)*weight
        self.center = self.center[0],self.center[1]+dy
        self.body.y += dy
        self.ground = surface

    def descend(self,x):
        start = self.center
        side = 1 if x>=start[0] else -1
        surface = self.stage.floor-6
        height = max(0.,surface-start[1]-16*self.body.u*self.full)
        for u in self.frames(.76+min(.65,height/1400)):
            key = touchdown(self.body.c.parts,side,u)
            f = smooth(u/.8)
            lean = side*12*sin(pi*f)
            self.charge = .63*sin(pi*u)
            self.pose(key,mix(start,(x,start[1]+height),f),lean,smooth(u/.72))
            if u>.58:self.plant(surface,weight=smooth((u-.58)/.22))
            self.drive = sin(pi*f) if u<.8 else 0.
            yield 0

    def lead(self,key):
        # Aim from the centre of mass through the actual projected hammer head.
        px,py = self.body.c.parts.point(key,'hammer')
        return degrees(atan2(px,-6-py))

    def fly(self,dest,duration,shrink=False):
        """Wind up on the strap, catch the haft and follow Mjolnir through the arc."""
        x,y = self.center
        start_angle = (self.angle+180)%360-180
        amount = 0 if self.body.scale.v<=1 else 1
        side = 1 if dest[0]>=x else -1
        self.loose = None
        surface = self.ground
        for u in self.frames(.86):
            tension = smooth((u-.48)/.52)
            # Brace against the pull. The hips counter the rotating arm.
            phase = 2*tau*clamp((u-.22)/.78)
            self.charge = smooth(u)
            shift = 11*side*tension+4*sin(phase)*self.charge
            center = x-shift*(.25 if surface is not None else 1.),y+9*tension+3*sin(phase)
            self.pose(self.launch(u,follow=True),center,start_angle*(1-smooth(u))-side*9*tension,max(amount,u))
            if surface is not None:self.plant(surface,18*smooth((u-.84)/.16))
            yield 0
        self.ground = None
        self.origin = self.center
        pull = HammerPull(self.center,dest,duration)
        # Unwrap the heading through vertical dives. Keep the last heading
        # through braking, when a small recoil may briefly reverse velocity.
        heading = degrees(atan2(dest[0]-x,y-dest[1]+pi*pull.height))
        lead = 0.
        for u in self.frames(duration):
            center = pull.advance(u)
            key = pull.frame(u)
            drive = smooth(u/.24)*smooth((1-u)/.27)
            if u<.80:
                if u>.12 and abs(pull.vx)+abs(pull.vy)>8:
                    course = degrees(atan2(pull.vx,-pull.vy))
                    heading += (course-heading+180)%360-180
                lead = self.lead(key)
            angle = (heading-lead)*drive-side*9*(1-smooth(u/.18))
            self.pose(key,center,angle,1-smooth((u-.68)/.32) if shrink else 1)
            self.drive = drive
            self.charge = 1-smooth((u-.76)/.24)
            yield 0

    def home(self):
        from air_travel import landing
        if self.loose:
            # The ball has left the palm. Bring the hovering hammer back by
            # the handle before the next swing, including after a timed offer.
            start,angle = self.loose
            for u in self.frames(.58):
                if u<.3:
                    key = self.frame('channel',15+2*smooth(u/.3))
                else:
                    key = self.frame('flight',13-6*smooth((u-.3)/.7))
                self.pose(key,self.center)
                x,y = mix(start,self.catch_point(),smooth(u))
                self.loose = (x+44*sin(pi*u),y-7*sin(pi*u)),angle+(360+self.heading()-angle)*smooth(u)
                self.charge = .26+.48*sin(pi*u)
                yield 0
            self.loose = None
            for u in self.frames(.29):
                self.pose(self.frame('flight',6*(1-smooth(u))),self.center)
                yield 0
        self.strike = self.loose = None
        end = landing(self.stage)
        yield from self.fly(end,.95+dist(self.center,end)/890,True)
        for u in self.frames(.35):
            x,y = mix(end,landing(self.stage),smooth(u))
            self.pose(self.rest_frame(self.body),(x,y+6*sin(u*pi)),0,0)
            yield 0

    def lift_center(self,at):
        # The blade peaks on the way up, just before the overhead hold.
        parts = self.body.c.parts
        top = min(parts.box[k].top() for k in parts.motion[PREFIX+'ward'])
        ceiling = self.stage.anchor()[1]+11
        reach = -(top+6)*self.body.u*self.full
        return at[0],max(at[1],ceiling+reach)

    def transfer(self,other,side,vertical,patrol):
        """Stormbreaker opens the bridge. Warp only under cover of the light."""
        from air_travel import landing
        # Enter at ground level and emerge below the receiving notch.
        x = self.stage.right*(.73 if side>0 else .27)
        self.project()
        yield from self.descend(x)
        if other is not self:other.project()
        b = landing(other.stage)
        exit_at = other.lift_center(b)
        try:
            for u in self.frames(1.49):
                self.pose(self.frame('ward',9*smooth(u/.52)),self.center)
                self.plant(self.ground)
                self.gate = self.center
                self.charge = smooth(u/.49)
                self.rainbow = smooth((u-.4)/.53)
                yield 0
            entry = self.center
            self.ground = None
            self.body.hidden = True
            for u in self.frames(.23):
                if other is self:
                    self.gate = entry if u<.5 else exit_at
                    self.rainbow = abs(2*u-1)
                else:
                    self.rainbow = 1-u
                    other.gate = exit_at
                    other.rainbow = u
                yield 0
            self.rainbow = 0
            self.gate = None
            other.body.hidden = False
            for u in other.frames(1.32):
                other.gate = mix(exit_at,b,smooth((u-.47)/.53))
                other.pose(other.frame('ward',9*(1-smooth((u-.34)/.66))),other.gate,0,1-smooth((u-.36)/.64))
                other.charge = 1-smooth((u-.24)/.73)
                other.rainbow = 1-smooth(u/.63)
                yield 0
        finally:
            self.gate = other.gate = None
            self.rainbow = other.rainbow = 0.
            self.body.hidden = other.body.hidden = False

    def catch_point(self):
        # The free hammer is drawn from the grip. End its path at exactly
        # that grip, regardless of hand rotation, foreshortening or scale.
        b = self.body
        return tip(self.held(),self.heading(),b.u*b.scale.v)

    def cast(self,u,target):
        """Use the closed hand only while it actually holds Mjolnir."""
        self.loose = None
        if u<=0 or u>=1:return
        f = sin(pi*u)**2
        start = self.catch_point()
        x,y = mix(start,target,f)
        sweep = min(65,dist(start,target)*.23)
        spin = self.heading()+1080*smooth(u)
        self.loose = (x,y-sweep*sin(tau*u)*sin(pi*u)),spin

    def take(self,pose,t,dt):
        self.loose = None
        self.charge = .23
        super().take(pose,t,dt)
        if t>=.86:self.stage.spectacle.power_up()
        else:self.charge = smooth(t/.54)*smooth((.86-t)/.22)

    def visibility(self):
        return 1-smooth((self.rainbow-.65)/.35)

    def rect(self):
        r = 35*self.body.u*self.body.scale.v+100
        box = around(self.center,r)
        if self.projecting:
            box = box.united(QRectF(0,0,self.stage.right,self.stage.floor+2))
        if self.gate:box = box.united(around(self.gate,330))
        for _,head,blade in self.trail:
            box = box.united(around(head,46)).united(around(blade,46))
        if self.loose:box = box.united(around(self.head(),13*self.body.u*self.body.scale.v+49))
        return box

    def step(self,dt):
        # Save the actual paths of both weapons. A turn bends the wake, and
        # braking shortens it as samples at the tail age out on the stage clock.
        if not self.drive:
            self.trail.clear()
            return
        t = self.stage.clock
        while self.trail and t-self.trail[0][0]>.24:self.trail.pop(0)
        if not self.trail or t-self.trail[-1][0]>=1/60-1e-6:
            self.trail.append((t,self.head(),self.blade()))

    def wake(self,p,t):
        for index,point in ((1,self.head()),(2,self.blade())):
            for row in reversed(self.trail):
                end = row[index]
                if dist(point,end)<13:continue
                k = self.drive*(1-smooth((t-row[0])/.25))
                lightning(p,point,end,t+row[0]*.24,k,.42+.22*k,False)
                point = end

    def draw(self,p):
        b = self.body
        t = self.stage.clock
        u = b.u*b.scale.v
        w,h = self.stage.right,self.stage.floor
        if self.gate and self.rainbow:
            sky(p,w,h,t,self.rainbow,'#7465f5')
            aurora(p,w,h,self.gate,t,self.rainbow)
            bridge(p,self.gate,t,self.rainbow,min(100,max(68,21*u)))
            flare(p,*self.gate,max(103,30*u),HOT,self.rainbow)
        if b.hidden or not b.clip_frame:return
        if self.gate:
            bolt(p,self.blade(),(self.gate[0],0.),t,self.charge)
            flash(p,self.blade(),35,t,self.charge)
        elif self.drive:
            if self.projecting:
                sky(p,w,h,t,self.drive*.63)
                # Trail the launch point even when he banks through vertical.
                bolt(p,self.origin,self.blade(),t,self.drive*.78,.93)
            self.wake(p,t)
        elif self.ground is None:self.support(p,b)
        if b.clip_frame.startswith('bolt-'):
            radius = dist(self.head(),self.held())
            if radius:
                a = 90-self.heading()
                for i in (0,1):
                    ring(p,*self.held(),radius+4*i,ink(ICE,self.charge*.81),1.9,a,153-51*i)
                flash(p,self.head(),17,t,self.charge)
        if self.loose:
            at,angle = self.loose
            grip = tip(at,angle,-u)
            arc = bolt if self.strike else lightning
            arc(p,self.held(),grip,t,self.charge*.72,.75)
            flash(p,at,46 if self.strike else 23,t,self.charge*.77)
            hammer(p,b.c.parts,grip,angle,u,t,self.charge)
        if not self.strike:return
        name,f = self.strike
        sky(p,w,h,t,self.charge)
        if name=='sky_strike':
            if f<.66:
                storm(p,w,h,self.blade(),t,self.charge)
            else:
                impact(p,w,h,(self.center[0],self.ground),t,clamp((f-.66)/.34))
        else:
            # Charge from the far edge. The hammer pulls the arc back to his fist.
            bolt(p,(w,.07*h),self.head(),t,self.charge,1.2)
            bolt(p,(0,.29*h),self.head(),t+.7,self.charge*.67,.81)

    def done(self):
        if self.owns_window and isValid(self.stage):
            from suit_display import close_window
            close_window(self.stage)
        self.body.thunder = None
        super().done()


def take_off(stage,surface):
    """Return from a floor trick or a ledge with the same throw used in flight."""
    actor = Asgardian(stage)
    try:
        actor.project()
        actor.ground = surface
        yield from actor.home()
    finally:
        actor.done()


def perform(stage,trick):
    g = Asgardian(stage)
    try:
        if trick=='bifrost':
            yield from g.transfer(g,1,False,True)
            return
        g.project()
        x = stage.right*(.27 if trick=='cyclone' else .38)
        yield from g.descend(x)
        center = g.center
        if trick=='cyclone':
            for x,y in ((.83,.46),(.2,.33),(.61,.68)):
                target = inside(g,x*stage.right,y*stage.floor)
                yield from g.fly(target,.87+dist(g.center,target)/980)
            yield from g.home()
            return
        for u in g.frames(3.43):
            g.strike = trick,u
            g.charge = smooth(u/.27)*smooth((1-u)/.21)
            if trick=='sky_strike':
                i = 9*smooth(u/.39)+5*smooth((u-.54)/.14)+4*smooth((u-.73)/.27)
                g.pose(g.frame('ward',i),center)
                g.plant(g.ground)
            else:
                f = clamp((u-.24)/.52)
                if 0<f<1:
                    index = 7+6*smooth(min(f,1-f)/.32)
                else:
                    index = 6*smooth(min(u,1-u)/.24)
                g.pose(g.frame('flight',index),center,-6*sin(u*tau))
                g.plant(g.ground)
                g.cast(f,(stage.right*.89,stage.floor*.36))
            yield 0
        yield from g.home()
    finally:
        g.done()
