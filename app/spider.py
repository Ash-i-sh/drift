"""Spider-Man's web travel. Both play and the desktop routines use the same two wrists and ankle."""
from math import atan2, ceil, cos, degrees, dist, pi, sin, sqrt
from PySide6.QtCore import QPointF
from motion import clamp, lerp, smooth
from spider_web import Webs

ID = 'spider-man-stark'
TRANSFER = 'Swing to the next notch'
MOVES = {'web_patrol':'Web patrol', 'wall_run':'Run up the screen', 'spider_sense':'Spider-Sense dodge',
         'web_sling':'Web slingshot', 'web_greeting':'Upside-down hello'}
EVENTS = {'timer_done':'web_sling','needs_you':'spider_sense','meeting':'spider_sense',
          'returned':'web_greeting','hour':'wall_run'}
SILK = ['#b6ebff','#ffffff','#81cfff']
GREETING_TIME = 1.6
# Two alternating reaches in the rendered cycle, in character units.
WALL_STRIDE = 80/7.36
SWING = tuple(f'swing-{n:02}' for n in range(36))
LOAD = ('web-carry', *(f'load-{n:02}' for n in range(1,11)))
FLICK = ('web-carry', *(f'flick-{n:02}' for n in range(1,9)), 'web-zip')
DRAW = (SWING[28], *(f'draw-{n:02}' for n in range(1,9)))
BRACE = tuple('web-brace' if n==3 else f'brace-{n:02}' for n in range(11))
TUCK = ('leap', *(f'tuck-{n:02}' for n in range(1,10)))
LAND = tuple(f'land-{n:02}' for n in range(12))
STRIDE = tuple(f'stride-{n:02}' for n in range(12))
ALERT = tuple(f'alert-{n:02}' for n in range(8))


def sample(parts,frames,u,fallback):
    key = frames[round(clamp(u)*(len(frames)-1))]
    return key if key in parts.box else fallback


def hanging(b,shift=0.):
    """Keep both hands locked. The mask leads a glance and the knees trail the rope."""
    s = b.s
    drift = .32*sin(2.35*s.clock)+.13*sin(3.6*s.clock)
    weight = b.face*(b.lag.v/5+clamp(s.gvy/420,-.55,.55))
    n = round(4*clamp(drift+.45*b.look.v+weight+shift,-1,1))
    key = f'invert-flex-{4+n:02}'
    parts = b.c.parts
    return key if n and parts.point(key,'ankle') and parts.point(key,'ankle')==parts.point('invert','ankle') else 'invert'


def somersault(g,start,end,side,duration,rise):
    """Gravity carries the centre. Pulling in the limbs speeds up the turn."""
    for u in g.frames(duration):
        x,y = mix(start,end,u)
        roll = u-.68*sin(2*pi*u)/(2*pi)
        frame = sample(g.s.c.parts,TUCK,sin(pi*u)**2,'act')
        g.pose(frame,(x,y-rise*4*u*(1-u)),side*360*roll,side)
        yield 0


def story_pose(scene):
    """Select the miniature's joint pose using travel, floor contact and the scene clock."""
    b,parts = scene.body,scene.body.c.parts
    t,pose = scene.t,scene.pose
    if abs(b.turn.v)>=90:
        return hanging(b)
    if t<0:
        return sample(parts,TUCK,abs(b.turn.v)/90,'leap')
    if pose=='walk':
        # The planted foot covers 54 model units per half-step.
        steps = scene.dx*7.36/(b.u*108)
        key = STRIDE[round(steps*len(STRIDE))%len(STRIDE)]
        return key if parts.can(key) else None
    if scene.slot==0 and .84<t<5.14:
        # Aim high, crouch under the return pull, and release the finished web.
        reach = smooth((t-.84)/.36)*smooth((5.14-t)/.46)
        return sample(parts,LAND,(7+reach*(3+sin(t*6)))/11,'react')
    if scene.slot==1 and 1.24<t<2.57:
        return sample(parts,LAND,(8+3*sin(pi*(t-1.24)/1.33))/11,'react')
    if pose in ('idle','listen','react'):
        return sample(parts,ALERT,.5+.28*sin(3*t)+scene.nod/36+.16*scene.look,'idle')
    if pose=='crouch':
        return sample(parts,LAND,.42+.16*sin(10*t),'crouch')
    if pose=='leap':
        return sample(parts,TUCK,.74*sin(6*t)**2,'leap')
    if pose=='act':
        return sample(parts,SWING,.52+.23*sin(5*t),'act')


def available(look):
    # Keep the original patrol for the first pack and the pixel fallback.
    if look.id != ID or not look.parts or look.upright:
        return False
    parts = look.parts
    return bool(parts.can('wall-a','wall-b','crouch','leap','act','hang','invert','invert-cast')
            and 'invert-greeting' in parts.motion and 'web-invert' in parts.motion
            and all(parts.point(k,'ankle') for k in ('invert','invert-cast',*parts.motion['invert-greeting']))
            and parts.point('invert-cast','carry') and parts.point('act','grip') and parts.point('hang','grip')
            and all(parts.point(k,'grip') and parts.point(k,'carry') for k in
                    ('web-cast','web-carry','web-zip','web-snag','web-brace')))


def mix(a,b,u):
    return tuple(lerp(x,y,u) for x,y in zip(a,b))


def sweep(start,end,hook,f,floor):
    """Follow the taut line through the low point, reeling in on short displays."""
    x,y = mix(start,end,f)
    length = lerp(dist(start,hook),dist(end,hook),f)
    under = hook[1]+sqrt(max(0.,length**2-(x-hook[0])**2))
    slack = max(0.,floor-65-max(start[1],end[1]))
    # Scale the whole arc for clearance so the rider never skates along a flat bottom.
    radius = (dist(start,hook)+dist(end,hook))*.5
    depth = radius-max(0.,(start[1]+end[1])*.5-hook[1])
    return x,lerp(y,under,clamp(slack/max(1.,depth)))


class Swing:
    """The torso follows the arc. The load-bearing web ends on the transformed fist or ankle."""
    def __init__(self,stage):
        self.s = stage
        b = self.b = stage.hero
        self.web = Webs(stage)
        self.animated = all(b.c.parts.point(k,'grip') and b.c.parts.point(k,'carry')
                            for k in SWING)
        grounded = b.mode=='floor'
        self.pin = None if grounded else stage.anchor()
        # Fetch temporarily widens stage.right across the entire row. Keep the
        # original width and the vertical offset of each actual playing field.
        tops = {x:y for _,(x,y,w,h) in stage.displays()[1:]} if stage.ground_rows else {}
        self.screens = [(left,tops.get(left,0.),right,floor) for left,right,floor in stage.ground_rows]
        self.center = self.point(0,-7)
        self.angle = b.turn.v+b.tilt.v
        stage.rope = None
        b.mode = 'show'
        b.vx = b.vy = b.hop = 0.
        b.running = False
        b.tilt.snap(0)
        b.squash.snap(0)
        b.scale.snap(1.)
        self.pose('crouch' if grounded else 'invert',self.center,self.angle,b.face)

    def point(self,x,y):
        q = self.b.picture_transform().map(QPointF(x,y))
        return q.x(),q.y()

    def joint(self,name):
        return self.point(*self.b.art_point(name))

    def frames(self,duration):
        start = self.s.clock
        while self.s.clock-start < duration:
            yield (self.s.clock-start)/duration
        yield 1.

    def pose(self,frame,center,angle=0.,side=1,hold=None):
        self.web.clear()
        b = self.b
        self.angle = angle
        self.center = center
        self.inverted = frame.startswith('invert')
        b.clip_frame = frame
        b.face = side
        b.turn.snap(angle)
        b.x,b.y = center
        x,y = self.point(0,-7)
        b.x += center[0]-x
        b.y += center[1]-y
        if self.pin:
            grip = self.joint(hold or ('ankle' if self.inverted else 'grip'))
            self.web.lines.append((grip,self.pin,1.))

    def shoot(self,target,carry=False):
        """Keep the old web until the fresh one sticks. With the ball, cast from the other wrist."""
        side = 1 if target[0]>self.center[0] else -1
        if self.inverted:
            frame,side = 'invert-cast',-side
            # Free one wrist before firing. Older packs go straight to the cast.
            parts = self.s.c.parts
            release = parts.motion.get('invert-release')
            if release and all(k.startswith('invert') and parts.point(k,'ankle') for k in release):
                for u in self.frames(.2):
                    self.pose(release[min(len(release)-1,int(u*len(release)))],self.center,self.angle,side)
                    yield 0
        elif carry:
            frame,side = 'web-zip',self.b.face
            if self.pin:
                self.web.release()
                self.pin = None
        elif self.b.clip_frame=='crouch' and self.s.c.parts.can(*LAND):
            # Plant the soles throughout the rise. Release the wrist on the last push.
            for u in self.frames(.3):
                key = sample(self.s.c.parts,LAND,lerp(4/11,1,smooth(u)),'crouch')
                self.plant(key,self.center[0],side)
                yield 0
            frame = LAND[-1]
        elif self.animated and self.b.clip_frame==SWING[28]:
            # A reversal sometimes needs the other hand. Pass the weight across
            # the shoulders before letting the free wrist aim back the other way.
            if self.b.face!=side:
                for u in self.frames(.16):
                    self.pose(SWING[round(28+7*u)],self.center,0,-side,'grip' if u<.5 else 'carry')
                    yield 0
            frame = SWING[28]
        else:
            frame = SWING[28] if self.animated and self.b.clip_frame!='crouch' else 'web-cast'
        angle = self.angle
        start = self.center
        reach = clamp((target[0]-start[0])*.04,-9,9)
        for u in self.frames(.17+min(.19,dist(self.center,target)/4600)):
            # A small wind-up, then the wrist leads the body into the pull.
            x = start[0]+reach*(smooth(u)-.42*sin(pi*u))
            y = start[1]+4*sin(pi*u)
            key = sample(self.s.c.parts,FLICK,smooth(u/.55),frame) if carry else frame
            if frame==LAND[-1]:
                self.plant(key,start[0],side)
            else:
                self.pose(key,(x,y),angle+side*6*sin(pi*u),side)
            progress = smooth((u-.4)/.6) if carry else smooth(u)
            self.web.lines.append((self.joint('grip' if carry else 'carry'),target,progress))
            yield 0
        if self.pin and not carry:
            self.web.release()
        self.pin = target
        self.s.spark(*target,5,SILK,85)

    def plant(self,key,x,side):
        depth = self.s.c.parts.box[key].bottom()+7-.18
        self.pose(key,(x,self.s.ground(x)-depth*self.b.u),0,side)

    def landing(self,side,duration):
        x = self.center[0]
        for u in self.frames(duration):
            bend = 5*sin(min(1.,u/.42)*pi/2)-smooth((u-.42)/.58)
            self.plant(sample(self.s.c.parts,LAND,bend/11,'crouch'),x,side)
            yield 0
        self.plant('crouch',x,side)
        yield 0

    def inside(self,x,y):
        x = clamp(x,self.s.left+65,self.s.right-65)
        return x,clamp(y,self.ceiling(x)+91,self.s.ground(x)-63)

    def ceiling(self,x):
        return next((top for left,top,right,_ in self.screens if left<=x<right),0.)

    def clearance(self,x,y):
        # Start lifting before crossing onto a higher display, not at the seam.
        for left,top,right,floor in self.screens:
            gap = max(left-x,x-right,0.)
            if gap<240:
                limit = clamp(y,top+65,floor-60)
                y = lerp(y,limit,smooth((240-gap)/180))
        return y

    def ride(self,center,side,angle,phase,changing=False):
        """The first ten poses unfold the knees. The last seven change hands."""
        n = round(clamp(phase,0,35))
        if self.animated:
            self.pose(SWING[n],center,angle,side,'carry' if changing else 'grip')
        else:
            self.pose('act' if n<22 else 'web-cast',center,angle,side,'carry' if changing else 'grip')

    def catch_line(self,center,side,u):
        """Catch the line between the boots before folding the shooting hand back in."""
        release = self.s.c.parts.motion.get('invert-release',())
        frames = ('invert-cast',*reversed(release),'invert')
        key = frames[round(clamp(u)*(len(frames)-1))]
        if not self.s.c.parts.point(key,'ankle') or not key.startswith('invert'):
            key = 'invert'
        self.pose(key,center,180,side)
        if u<.36 and self.b.art_point('carry'):
            self.web.lines.append((self.joint('carry'),self.pin,1-smooth(u/.36)))

    def arc(self,end,duration,carry=False,returning=False):
        """Accelerate through the low point. Keep the hand free on the way back with the ball."""
        start = self.center
        sign = 1 if end[0]>start[0] else -1
        launch = self.inverted
        side = self.b.face
        ground = self.s.ground
        floor = min(ground(x) for x in (start[0],end[0],self.pin[0]))
        for u in self.frames(duration):
            x,y = sweep(start,end,self.pin,.5-.5*cos(pi*u),floor)
            margin = lerp(min(60,ground(start[0])-start[1]),60,smooth(u/.18))
            center = x,self.clearance(x,min(y,ground(x)-margin))
            lean = clamp(degrees(atan2(self.pin[0]-x,max(40,center[1]-self.pin[1]))),-62,62)
            lean *= 1-smooth((u-.73)/.27)
            if carry:
                # Tuck the ball against the chest at peak speed. Reach out again on braking.
                load = sin(pi*u)**1.45
                key = sample(self.s.c.parts,LOAD,load,'web-carry')
                self.pose(key,center,(lean*.55-sign*9*load)*sin(pi*u),side)
            elif launch:
                turn = smooth(u/.43)
                angle = lerp(180*sign,lean*.83,turn)
                self.ride(center,sign,angle,28*u)
            elif u<.16:
                # Keep the just-fired wrist on the line while the old hand lets go.
                self.ride(center,side,lean*.6*smooth(u/.16),28+7*u/.16,changing=True)
            elif returning:
                turn = smooth((u-.4)/.42)
                angle = lerp(lean*.6,-180*side,turn)
                if u<.82:
                    self.ride(center,-side,angle,28*(.82-u)/.66)
                else:
                    self.catch_line(center,side,(u-.82)/.18)
            else:
                phase = 28-14*sin(pi*(u-.16)/.84)
                self.ride(center,-side,lean*.6,phase)
            yield 0

    def move(self,goal,carry=False):
        """Long crossings need several successive attachments, not one line spanning all displays."""
        start = self.center
        end = self.inside(*goal)
        count = max(1,ceil(dist(start,end)/880))
        for j in range(count):
            x,y = self.inside(*mix(start,end,(j+1)/count))
            hook = lerp(self.center[0],x,.56)
            yield from self.shoot((hook,self.ceiling(hook)+22.),carry)
            length = dist(self.center,(x,y))
            yield from self.arc((x,y),clamp(.42+length/1150,.6,1.22),carry)

    def home(self):
        s = self.s
        x,y = s.anchor()
        # At 180 degrees the ankle is above the body centre.
        ax,ay = s.c.parts.point('invert','ankle')
        side = 1 if x>self.center[0] else -1
        dest = x+side*ax*self.b.u,y+s.want+(ay+7)*self.b.u
        if dist(self.center,dest)>1000:
            yield from self.move(mix(self.center,dest,.76))
        if self.inverted:
            # Already on the ankle line. Reel up without an extra somersault.
            start = self.center
            for u in self.frames(clamp(dist(start,dest)/760,.5,1.2)):
                self.pose(hanging(self.b),mix(start,dest,smooth(u)),180,self.b.face)
                yield 0
        else:
            yield from self.shoot((x,y))
            yield from self.arc(dest,clamp(.65+dist(self.center,dest)/1250,.83,1.6),returning=True)

    def close(self):
        from stories import rope_pose
        if self.web in self.s.strings:
            self.s.strings.remove(self.web)
        self.b.clip_frame = None
        self.b.look.to = 0.
        self.s.pivot = None
        if self.b.mode == 'show':
            rope_pose(self.s)


def patrol(g,side):
    s = g.s
    for fraction in (.85,.15,.73):
        x = s.right*(fraction if side>0 else 1-fraction)
        yield from g.move((x,s.floor*(.42 if fraction==.15 else .52)))
    # Finish with a drop to the dock, knees bent, then fire home.
    g.pin = None
    start = g.center
    foot = s.c.parts.box.get(LAND[0],s.c.parts.box['crouch']).bottom()
    end = s.right*.5,s.floor-(foot+6.82)*g.b.u
    for u in g.frames(.52+abs(end[0]-start[0])/1500):
        x,y = mix(start,end,u)
        frame = sample(s.c.parts,TUCK,.83*sin(pi*u)**2,'leap')
        g.pose(frame,(x,y-4*u*(1-u)*(36+.16*abs(end[1]-start[1]))),-side*24*sin(pi*u),-side)
        yield 0
    s.dust(end[0],s.floor,6)
    yield from g.landing(-side,.42)


def wall_pose(parts,cycles):
    """Advance the root by exactly the distance the planted limbs travel in the artwork."""
    frames = parts.motion['wall-crawl']
    tick = round(cycles*len(frames))
    return frames[tick%len(frames)],tick*WALL_STRIDE/len(frames)


def wall_contact(parts,u):
    """Hands first, then feet, then the compression before a push-off."""
    frames = parts.motion.get('wall-plant',('wall-a',))
    return frames[round(clamp(u)*(len(frames)-1))]


def _climb(g,side,edge,low,high):
    parts,unit = g.s.c.parts,g.b.u
    x = edge-side*parts.box['wall-a'].right()*unit
    start = g.center
    for u in g.frames(.38):
        a,b = mix(start,(x,low),1-(1-u)**2)
        frame = sample(parts,TUCK,.6*(1-u/.5),'leap') if u<.5 else wall_contact(parts,0.)
        g.pose(frame,(a,b-14*sin(pi*u)),0,side)
        yield 0
    for u in g.frames(.37):
        g.pose(wall_contact(parts,.5*u+.47*sin(pi*u)),(x,low),0,side)
        yield 0
    # Finish each pull with both palms on the wall. Pause for a look back on long climbs.
    cycles = max(1,round((low-high)/(WALL_STRIDE*unit)))
    pauses = (cycles//2,cycles) if cycles>=6 else (cycles,)
    done = 0
    for stop in pauses:
        for u in g.frames((stop-done)*clamp(1.02-.046*cycles,.55,.87)):
            phase = lerp(done,stop,u-.24*sin(2*pi*u)/(2*pi))
            frame,rise = wall_pose(parts,phase)
            g.pose(frame,(x,low-rise*unit),0,side)
            yield 0
        done = stop
        for u in g.frames(.48 if stop<cycles else .3):
            load = sin(pi*u)**2 if stop<cycles else smooth(u)
            g.pose(wall_contact(parts,.5+.5*load),g.center,0,side)
            yield 0
    for u in g.frames(.18):
        g.pose(wall_contact(parts,1-u),g.center,0,side)
        yield 0


def _short_climb(g,side,edge,low,high):
    """Original two-pose climb for packs without the full cycle."""
    s = g.s
    x = edge-side*9.3*g.b.u
    start = g.center
    for u in g.frames(.32):
        a,b = mix(start,(x,low),smooth(u))
        g.pose('leap',(a,b-20*sin(pi*u)),side*13*sin(pi*u),side)
        yield 0
    steps = max(4,min(14,round((low-high)/32)))
    for u in g.frames(steps*.24):
        beat = u*steps
        y = lerp(low,high,u)-2*sin(2*pi*beat)
        frame = 'wall-a' if int(beat)%2==0 else 'wall-b'
        # Both hands and the soles stay against the edge as the weight changes sides.
        g.pose(frame,(edge-side*s.c.parts.box[frame].right()*g.b.u,y),0,side)
        yield 0
    yield .24


def wall_run(g,side):
    s = g.s
    edge = s.right if side>0 else s.left
    low,high = s.floor-74,max(85,s.floor*.23)
    climb = _short_climb
    if 'wall-crawl' in s.c.parts.motion:
        climb = _climb
        # On tall displays the opening swing covers the extra distance.
        low = min(low,high+16*WALL_STRIDE*g.b.u)
    yield from g.move((edge-side*95,low))
    g.pin = None
    yield from climb(g,side,edge,low,high)
    start = g.center
    end = g.inside(edge-side*min(270,s.right*.38),s.floor*.52)
    yield from somersault(g,start,end,-side,.75,min(52,start[1]-55))


def greeting(g,side):
    s = g.s
    start = g.center
    mx,my = s.pointer()
    if not (0<=mx<=s.right and 0<=my<=s.floor):
        mx,my = start[0],s.floor*.72
    end = g.inside(clamp(mx,start[0]-180,start[0]+180),max(start[1]+50,my-64))
    for u in g.frames(.82):
        x,y = mix(start,end,smooth(u))
        g.pose(hanging(g.b,side*.48*sin(pi*u)),(x,y+12*sin(pi*u)),180-9*side*sin(pi*u),g.b.face)
        yield 0
    frames = s.c.parts.motion['invert-greeting']
    for u in g.frames(GREETING_TIME):
        g.pose(frames[min(len(frames)-1,int(u*len(frames)))],(x,y+3*sin(4*pi*u)),180+4*sin(2*pi*u),g.b.face)
        yield 0


def slingshot(g,side):
    s = g.s
    yield from g.move((s.right*.5,s.floor*.44))
    g.pin = None
    start = g.center
    hooks = ((16.,start[1]-42),(s.right-16.,start[1]-42))
    for u in g.frames(1.26):
        load = smooth((u-.27)/.73)
        bend = .3*smooth(u/.25)+.7*load
        g.pose(sample(s.c.parts,BRACE,bend,'web-brace'),(start[0],lerp(start[1],s.floor-59,load)))
        for name,target in zip(('grip','carry'),hooks):
            g.web.lines.append((g.joint(name),target,smooth(u/.27)))
        yield 0
    start = g.center
    high = min(102,s.floor*.36)
    for u in g.frames(.49):
        # The stretched strands accelerate the body until release, then gravity brakes it.
        phase = 1-cos(.5*pi*u/.58) if u<.58 else 1+sin(.5*pi*(u-.58)/.42)*.42/.58
        y = lerp(start[1],high,phase*.58)
        g.pose(sample(s.c.parts,BRACE,1-smooth(u/.84),'web-brace'),(start[0],y))
        for name,target in zip(('grip','carry'),hooks):
            g.web.lines.append((g.joint(name),target,1-smooth((u-.43)/.53)))
        yield 0
    s.spark(*g.center,14,SILK,195)
    end = g.inside(s.right*(.77 if side>0 else .23),s.floor*.5)
    yield from somersault(g,g.center,end,side,.84,min(48,(end[1]-high)*.25))


def dodge(g,side):
    """A scout makes a pass. Dodge the first pass, web it on the way back and hoist it away."""
    s = g.s
    x,y = g.inside(s.right*(.31 if side>0 else .69),s.floor*.43)
    yield from g.move((x,y))
    far = s.right-36 if side>0 else 36.
    near = 34 if side>0 else s.right-34
    low = min(s.floor-62,y+128)
    for u in g.frames(2.18):
        duck = smooth((u-.28)/.22)-smooth((u-.72)/.28)
        # The supporting arm takes the weight before the knees fold under the drone.
        bend = 27-15*duck-4*sin(3*pi*u)**2
        g.ride((x-side*29*sin(2*pi*u)*duck,y+duck*(low-y)),side,side*26*duck,bend)
        if .07 < u < .43:
            g.web.alert = g.point(0,-20)
        dx = lerp(far,near,smooth(u/.7)) if u<.7 else lerp(near,far,smooth((u-.7)/.3))
        g.web.drone = (dx,y-34+6*sin(u*12),0.)
        yield 0
    for u in g.frames(1.8):
        pull = smooth((u-.21)/.44)
        aim = 3*smooth(u/.19)+4.9*pull-2.7*smooth((u-.67)/.33)
        key = sample(s.c.parts,DRAW,aim/8,'web-cast')
        g.pose(key,(x-side*21*pull,y+10*sin(2*pi*u)),-side*17*sin(pi*u),side)
        target = lerp(far,x+side*111,smooth(u/.74)),y-37-10*sin(u*9)
        g.web.lines.append((g.joint('carry'),target,smooth(u/.22)))
        g.web.drone = (*target,smooth((u-.2)/.42))
        yield 0
    start = g.center
    for u in g.frames(.7):
        dx,dy = mix(target,(target[0],-44),u*u)
        g.pose(sample(s.c.parts,DRAW,.65*(1-smooth(u)),'web-cast'),
               mix(start,(x,y),smooth(u)),side*7*sin(pi*u),side)
        g.web.lines.append(((dx,0),(dx,dy),1.))
        g.web.drone = (dx,dy,1.)
        yield 0


_ROUTINES = dict(web_patrol=patrol,wall_run=wall_run,web_sling=slingshot,web_greeting=greeting,spider_sense=dodge)


def perform(stage,key):
    from suit_display import open_window,close_window
    side = 1 if stage.hero.x<stage.right/2 else -1
    g = Swing(stage)
    try:
        open_window(stage)
        yield from _ROUTINES[key](g,side)
        yield from g.home()
    finally:
        g.close()
        close_window(stage)
    yield .25


def recover(stage):
    """Catch a fall in a low crouch, then zip back up from the landing spot."""
    b = stage.hero
    b.turn.snap(0)
    b.slow = 0.
    b.bounce = b.c.rebound
    g = Swing(stage)
    try:
        yield from g.landing(b.face,.25)
        yield from g.home()
    finally:
        g.close()
