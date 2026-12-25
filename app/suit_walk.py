"""Ground locomotion for the miniature. Contact distances use the same units as its plates."""
from math import sin, cos, pi, atan2, degrees, hypot, exp, floor, sqrt
from PySide6.QtCore import Qt, QPointF, QRectF
from PySide6.QtGui import QColor, QRadialGradient, QPainter
from motion import clamp, lerp, smooth
from armour import UNIT, hinge, offset, joint, shoulder, ELBOW_RADIUS, WRIST_RADIUS
from suit_views import views, disk

STEP = 40.  # distance between consecutive contacts, in model pixels
LONG = 110. # how much longer a step gets in a full run: he covers ground in the air instead of tapping along
EASE = .32  # seconds in which a start, a stop or a turn settles


class Gait:
    """How long the steps are and how much of a run they are, from 0 for a walk to 1.

    A walking foot stays down for a whole step. The faster the run, the shorter the contact, and between two contacts
    both feet are in the air. `levels` belong to the moments at which a foot lands. In between the pace changes evenly, so
    his speed never jumps from one step to the next, and whatever is known already stays as it is: a planted sole never
    slides."""
    def __init__(self,levels=(),scale=1.):
        self.levels = []
        self.paces = []
        self.sums = [0.]
        self.ahead = 0.    # for the steps nobody has decided yet
        for level in levels:
            self.add(level,scale if level else 1.)

    def add(self,level,scale=1.):
        self.levels.append(level)
        self.paces.append((STEP+LONG*level)*scale)
        if len(self.paces)>1:
            self.sums.append(self.sums[-1]+.5*(self.paces[-2]+self.paces[-1]))

    @property
    def count(self):
        return max(0,len(self.paces)-1)

    def level(self,n):
        if n<len(self.levels):
            return self.levels[n] if n>=0 else 0.
        # From one step to the next it changes only so much. The legs could not follow.
        last = self.levels[-1] if self.levels else 0.
        most = .28*(n-len(self.levels)+1)
        return last+clamp(self.ahead-last,-most,most)

    def pace(self,n):
        """The way he makes per step as step n begins."""
        return STEP if n<0 else self.paces[n] if n<len(self.paces) else STEP+LONG*self.level(n)

    def slope(self,steps):
        n = floor(steps)
        return lerp(self.pace(n),self.pace(n+1),steps-n)

    def travelled(self,steps):
        n = floor(steps)
        if n<0:
            return steps*STEP
        known = min(n,self.count)
        way = self.sums[known]+sum(.5*(self.pace(i)+self.pace(i+1)) for i in range(known,n))
        u = steps-n
        return way+self.pace(n)*u+.5*(self.pace(n+1)-self.pace(n))*u*u

    def contact(self,n):
        """The part of a step for which the foot that lands at step n carries him, and how far ahead it lands."""
        down = 1-.65*self.level(n)
        a,b = self.pace(n),self.pace(n+1)
        # As far ahead of him as it stays behind.
        return down,.5*down*(a+.5*(b-a)*down)

    def run(self,steps):
        n = floor(steps)
        return lerp(self.level(n),self.level(n+1),smooth(steps-n))

    def flight(self,steps):
        n = floor(steps)
        down = self.contact(n)[0]
        return self.level(n)*sin(pi*(steps-n-down)/(1-down))**2 if steps-n>down else 0.


WALK = Gait()


def feet(steps,direction,gait=WALK):
    """Two contact arcs. The supporting sole moves exactly opposite the root."""
    hop = 7*gait.flight(steps)
    for side in (-1,1):
        u = (steps + (1 if side == -direction else 0))%2
        n = round(steps-u)
        down,ahead = gait.contact(n)
        if u < down:
            yield side, direction*(ahead-gait.travelled(steps)+gait.travelled(n)), 0., 0.
            continue
        # The free foot keeps the speed of the ground as it leaves and picks it up again before it lands.
        span = 2-down
        w = (u-down)/span
        a = ahead-gait.travelled(n+down)+gait.travelled(n)
        b = gait.contact(n+2)[1]
        va,vb = (-.7*span*gait.pace(k) for k in (n+1,n+2))
        x = (a*(2*w**3-3*w*w+1)+va*(w**3-2*w*w+w)+b*(3*w*w-2*w**3)+vb*(w**3-w*w))
        level = gait.level(n+1)
        arc = sin(pi*w**.86)**2
        yield side,direction*x,arc*(9+20*level)+hop,direction*arc*(13+24*level+(21+16*level)*cos(pi*w))


def boot(p,rig,side,front,ankle,roll,turn,tip=0.):
    """The boot from the front or from the side. When he turns, one fades into the other."""
    base = p.opacity()
    def paint(facing,k):
        p.setOpacity(base*k)
        if not facing:
            rig.plates.place(p,'boot-r' if side>0 else 'boot',front,roll)
            return
        p.save()
        p.translate(*ankle)
        p.rotate(roll+tip*facing)
        p.scale(facing,1)
        p.drawImage(QRectF(-13,-6,40,26),views(rig.parts).boot)
        p.restore()
    new,old,k = rig.life.fade(('boot',side),0 if abs(turn) < .25 else 1 if turn > 0 else -1)
    if k < 1:
        paint(old,1-smooth(2*k-1))
    paint(new,smooth(2*k))
    p.setOpacity(base)


class Walk:
    def __init__(self,rig):
        self.rig = rig
        self.control = False
        self.yaw = self.gaze = self.steps = 0.
        self.direction = 1
        self.strength = 0.
        self.soles = {}
        self.gait = WALK
        self.faced = 1
        self.offset,self.since = None,0.

    def active(self):
        b = self.rig.body
        return (b.mode=='floor' and b.c.parts is self.rig.parts and
                not b.sprite_action and (self.control or b.running or b.stance=='stand'))

    def follow(self,dx,dt):
        # Unscripted walking and recovery after a drag use the measured displacement.
        b = self.rig.body
        if self.control:
            self.faced = b.face
            return
        if b.face != self.faced:
            # The drawing is mirrored. He still looks where he did, and turns through the front from there.
            def turn():
                self.faced = b.face
                self.yaw,self.gaze = -self.yaw,-self.gaze
            self.change(turn,True)
        speed = abs(b.vx)
        # He walks on while he slows down, and puts his feet together over the last bit.
        moves = speed > 12 if b.running else speed > 60 and self.gait is not WALK
        self.strength += (clamp(speed/60)*moves-self.strength)*(1-exp(-dt*12))
        self.direction = 1
        if moves:
            if self.gait is WALK:
                def start():
                    self.gait = Gait((0.,))
                    self.steps = 0.
                self.change(start)
            gait = self.gait
            # A faster pace takes longer steps before it takes quicker ones.
            gait.ahead = clamp((speed-70)/190)
            while gait.count <= floor(self.steps):
                gait.add(gait.level(len(gait.levels)))
            self.steps += abs(dx)/(gait.slope(self.steps)*b.u*UNIT)
        elif self.gait is not WALK:
            # Bring both feet under him from wherever the last step ended.
            def stop():
                self.gait = WALK
                self.steps = 0.
            self.change(stop)
        self.yaw += (self.strength-self.yaw)*(1-exp(-dt*9))
        self.gaze = self.yaw

    def change(self,what,mirrored=False):
        """Something about the gait changes at once. The picture stays as it is and gets there within `EASE` seconds."""
        old = self.pose()
        what()
        if mirrored:
            hip,lean,xl,ul,rl,xr,ur,rr,al,ar,bl,br = old
            old = hip,-lean,-xr,ur,-rr,-xl,ul,-rl,-ar,-al,-br,-bl
        self.offset = None
        self.offset = [a-b for a,b in zip(old,self.pose())]
        self.since = self.rig.body.s.clock

    def pose(self):
        """Hip, lean, both feet (place, height, angle), both upper arms and both forearms, in model pixels and degrees."""
        b = self.rig.body
        speed = self.strength
        depth = abs(self.yaw)
        # Which way he bends. It goes through nought while he turns.
        side_on = clamp(self.yaw*4,-1,1)
        cycle = self.steps*pi
        arc = sin(cycle)**2
        run = self.gait.run(self.steps)
        # Walking, he is highest above the supporting foot. Running, he sinks into it and rises in between.
        hip = -74.5 + 1.5*depth - 2.0*arc*speed*(1-run) + 42*clamp(b.squash.v,0,.28)
        hip += run*(5+3.4*cos(2*pi*(self.steps-.3))) - 9*self.gait.flight(self.steps)
        lean = (5+1.8*cos(cycle*2)+11*run)*speed*side_on + 1.1*sin(b.s.clock*3)*(1-speed)
        age = b.s.clock-self.rig.recovery
        settle = exp(-age*4) if 0<=age<1.5 else 0.
        lean += 25*sin(age*13)*settle
        hip += 9*settle
        soles = {side:(x,lift,roll) for side,x,lift,roll in feet(self.steps,self.direction,self.gait)}
        # Arms pass behind and in front of the torso on opposite beats.
        upper = [side*(11*(1-depth)-32*cos(cycle)*speed*(1+.3*run))+side*74*settle for side in (-1,1)]
        lower = [a+side_on*(8+14*speed+54*run+8*sin(cycle)*speed*side) for a,side in zip(upper,(-1,1))]
        pose = [hip,lean,*soles[-1],*soles[1],*upper,*lower]
        if self.offset:
            k = (b.s.clock-self.since)/EASE
            if 0 <= k < 1:
                rest = 1-smooth(k)
                pose = [a+d*rest for a,d in zip(pose,self.offset)]
                # A foot that has to go somewhere is lifted on the way.
                for i in (2,5):
                    pose[i+1] = max(0.,pose[i+1]+3*sin(pi*k)*clamp(abs(self.offset[i])/6))
        return pose

    def legs(self,pose=None):
        """Hip, thigh, knee, shin, ankle and boot of each leg, on the ground as the feet of the gait ask for."""
        hip_y,_,*rest = pose or self.pose()
        yaw = self.yaw
        facing = 1 if yaw>=0 else -1
        depth = abs(yaw)
        targets = {-1:rest[:3],1:rest[3:6]}
        # Standing, the hips go over one leg and the knee of the other one gives.
        over = self.rig.life.shift()
        aside = 7*over
        hip_y += 1.7*abs(over)+max(-1.,self.rig.life.dip.at)
        # The hips never rise further than the legs reach. They come up to that softly, so no knee snaps straight.
        for side,(x,lift,_) in targets.items():
            low = -20-lift-sqrt(max(0.,55.**2-(x-aside-side*(17-13*depth))**2))
            hip_y = (hip_y+low+sqrt((hip_y-low)**2+9))/2
        legs = {}
        for side,(x,lift,roll) in targets.items():
            root = (aside+side*(17-13*depth),hip_y)
            ankle = (x,-20-lift)
            upper,lower = hinge(root,ankle,30,26,facing)
            knee = offset(root,30,upper)
            # A straight-on knee bends in depth. Keep the cap centred on the thigh.
            if depth<.55:
                knee = (lerp((x+root[0])/2+5*side*max(0.,-side*over),knee[0],smooth(depth/.55)),knee[1])
                upper = degrees(atan2(knee[0]-root[0],knee[1]-root[1]))
                lower = degrees(atan2(x-knee[0],ankle[1]-knee[1]))
            legs[side] = root,upper,knee,lower,ankle,roll,lift
        return hip_y,legs

    def joints(self,shown=False):
        """The same names as in the pose of the rig, so that one can go over into the other."""
        pose = self.pose()
        lean = pose[1]
        life = self.rig.life
        over = life.shift()
        look = life.yaw()*(1-clamp(self.strength*4))
        out = {('lean',0):lean+3.2*over,('head',0):lean*.5-2.5*self.strength*self.direction-3.4*over+5*life.pitch.at*(1 if look>=0 else -1)*min(1.,6*abs(look)),
               ('yaw',0):clamp(self.gaze+look,-1.,1.),('turn',0):self.yaw}
        _,legs = self.legs(pose)
        for side,(_,upper,_,lower,_,roll,_) in legs.items():
            out.update({('thigh',side):upper,('shin',side):lower,('toe',side):-roll})
        late = life.loose.at*(1-clamp(self.strength*4))-over
        for side,upper,lower in ((-1,pose[8],pose[10]),(1,pose[9],pose[11])):
            upper,lower = upper+7*late,lower+13*late
            # A hand on the hip: the elbow stands out, the fist lies on the belt.
            k = life.hip[side].at*(1-smooth(abs(self.yaw)/.35))
            out.update({('upper',side):lerp(upper,side*56,k),('lower',side):lerp(lower,-side*44,k),('hand',side):lerp(lower+5*late,-side*78,k)})
        if shown:
            rest = self.rig.life.rest
            out = {k:v+(rest[k][0] if k in rest and k[0] not in ('thigh','shin','toe','turn') else 0.) for k,v in out.items()}
        return out

    def draw(self,p):
        b = self.rig.body
        atlas = views(self.rig.parts)
        plates = self.rig.plates
        life = self.rig.life
        speed = self.strength
        # The ground stays fixed through landing compression and torso rotation.
        scale = b.u*b.scale.v
        p.translate(b.x,b.y+b.foot*scale)
        p.scale(b.face*UNIT*scale,UNIT*scale)
        p.setRenderHint(QPainter.SmoothPixmapTransform)
        p.setPen(Qt.NoPen)
        shadow = QRadialGradient(0,0,53)
        shadow.setColorAt(0,QColor(7,10,22,115))
        shadow.setColorAt(1,QColor(8,14,26,0))
        p.save()
        p.scale(1,.11)
        disk(p,(0,-2),54,47,shadow)
        p.restore()
        yaw = self.yaw
        facing = 1 if yaw>=0 else -1
        depth = abs(yaw)
        cycle = self.steps*pi
        pose = self.pose()
        hip_y,legs = self.legs(pose)
        joints = self.joints()
        lean = life.blend('lean',joints['lean',0])
        head = life.blend('head',joints['head',0])
        gaze = life.blend('yaw',joints['yaw',0])
        # Standing he breathes, running the chest gives a little with every step.
        rise = 3.4*(.5+.5*sin(b.s.clock*2.1))*(1-.75*speed)-life.lift.at*speed
        aside = 7*life.shift()
        def leg(side):
            root,upper,knee,lower,ankle,roll,lift = legs[side]
            x = ankle[0]
            self.soles[side] = (b.x+b.face*x*UNIT*scale,b.y+b.foot*scale-lift*UNIT*scale,lift)
            suffix = '-r' if side>0 else ''
            joint(p,root,13)
            plates.place(p,'thigh'+suffix,root,(-2 if side>0 else -4)-upper)
            joint(p,knee,11)
            plates.place(p,'shin'+suffix,knee,(-2 if side>0 else 9)-lower)
            joint(p,ankle,9)
            boot(p,self.rig,side,(x,-26-lift),ankle,roll,yaw)

        def arm(side):
            sx = aside+side*(39-32*depth)+lean*.9
            root = (sx,hip_y-56+side*lean*.65-rise)
            upper = life.blend('upper',joints['upper',side],side)
            lower = life.blend('lower',joints['lower',side],side)
            hand = life.blend('hand',joints['hand',side],side)
            elbow = offset(root,24,upper)
            wrist = offset(elbow,25,lower)
            shoulder(p,root,side,lean)
            joint(p,elbow,ELBOW_RADIUS)
            joint(p,wrist,WRIST_RADIUS)
            plates.place(p,'bicep',root,15*side-upper,side>0)
            plates.place(p,'cap',root,life.bearing(side),side>0)
            plates.place(p,'gauntlet',elbow,31*side-lower,side>0)
            p.save()
            p.translate(*wrist)
            p.rotate(-hand)
            p.scale(facing,1)
            p.drawImage(QRectF(-12,-4,29,26),atlas.fist)
            p.restore()

        arm(facing)
        leg(facing)
        self.rig.torso(p,(aside,hip_y-10),yaw,lean,lean*.35-4.5*life.shift(),rise)
        leg(-facing)
        arm(-facing)
        p.save()
        p.translate(aside+lean*1.2+2*gaze,hip_y-70+1.3*sin(2*cycle)*speed-1.2*rise)
        p.rotate(head)
        atlas.face(p,gaze,0.,life.eyes)
        p.restore()



def paces(count,level):
    """Speeds up over the first steps and slows down again. The first and the last step are a walk, from and to both feet."""
    return [level*smooth(max(0,min(i-1,count-1-i))/3.) for i in range(count+1)]


def route(distance,level):
    """The steps that cover a distance exactly at about this pace."""
    count = 2
    while count<24 and Gait(paces(count,level)).sums[-1] < distance-STEP:
        count += 2
    plain,double = (Gait(paces(count,level),k).sums[-1] for k in (1.,2.))
    return Gait(paces(count,level),1+(distance-plain)/(double-plain) if double>plain else 1.)


def patrol(stage):
    """Stroll away, look around, turn through front and run back."""
    b = stage.hero
    walk = b.armour.walk
    walk.control = True
    walk.steps = walk.gaze = walk.yaw = walk.strength = 0
    try:
        # Correct drift in the air, before the first foot comes down.
        home = clamp(b.armour.catch_goal()[0],stage.left+46,stage.right-46)
        b.stand('air')
        stage.release()
        b.vx = 0.
        x,y = b.x,b.y
        ground = stage.ground(b.x)-b.foot*b.u
        while b.mode == 'air':
            b.x = lerp(x,home,smooth((b.y-y)/max(1,(ground-y)*.75)))
            yield 0
        b.x = home
        b.vx = b.slow = 0.
        b.turn.snap(0)
        b.stand('stand')
        yield .52
        side = 1 if home < (stage.left+stage.right)/2 else -1
        pitch = STEP*b.u*UNIT
        room = stage.right-46-home if side>0 else home-stage.left-46
        away = Gait(paces(max(2,min(8,2*int(room/(pitch*2.2)))),.07))
        distance = away.sums[-1]
        back = route(distance,.62) if distance>STEP*5 else away
        for direction,gait,beat in ((side*b.face,away,.35),(-side*b.face,back,.35 if back is away else .25)):
            before = walk.yaw
            start = stage.clock
            length = .70 if before==0 else 1.21
            while (f:=(stage.clock-start)/length)<1:
                # Lead with the eyes and let the three-quarter silhouette read
                # for a beat before the first step.
                walk.gaze = lerp(before,.38*direction,smooth(f/.45))
                walk.yaw = lerp(before,.38*direction,smooth((f-.12)/.45))
                walk.gaze = lerp(walk.gaze,direction,smooth((f-.66)/.27))
                walk.yaw = lerp(walk.yaw,direction,smooth((f-.74)/.26))
                yield 0
            walk.yaw = walk.gaze = direction
            walk.direction = direction
            walk.gait = gait
            walk.steps = 0
            steps = gait.count
            start = stage.clock
            x = b.x
            duration = steps*beat
            while (f:=(stage.clock-start)/duration)<1:
                # Constant pace with a short acceleration and deceleration.
                ease = .115
                k = min(f,1-f)
                walk.strength = smooth(k/ease)
                d = k*k/(2*ease) if k<ease else k-ease*.5
                walk.steps = steps*(d/(1-ease) if f<.5 else 1-d/(1-ease))
                b.x = x+b.face*direction*gait.travelled(walk.steps)*b.u*UNIT
                yield 0
            walk.steps = steps
            walk.strength = 0
            b.x = x+b.face*direction*distance*b.u*UNIT
            walk.gait = WALK
            walk.steps = 0
            yield .12
            if gait is away and before==0:
                # A look around: towards you, then ahead again.
                start = stage.clock
                while (f:=(stage.clock-start)/.95)<1:
                    walk.gaze = direction*(1-.72*smooth(f/.35)*(1-smooth((f-.62)/.38)))
                    yield 0
        start = stage.clock
        while (f:=(stage.clock-start)/.45)<1:
            walk.yaw = -side*b.face*(1-smooth(f))
            walk.gaze = -side*b.face*(1-smooth(f*1.6))
            yield 0
        walk.yaw = walk.gaze = 0
        if stage.hovers:
            from suit_show import return_home
            yield from return_home(stage)
            return
        start = stage.clock
        while (f:=(stage.clock-start)/.32)<1:
            b.sprite_action = ('catch',f)
            yield 0
        b.sprite_action = ('catch',1.)
        hand = b.picture_transform().map(QPointF(*stage.grip()))
        stage.gx,stage.gy = hand.x(),hand.y()
        stage.gvx = stage.gvy = 0.
        x,y = stage.anchor()
        distance = max(12,hypot(stage.gx-x,stage.gy-y))
        stage.len.snap(distance)
        stage.join()
        stage.idle()
        start = stage.clock
        while (f:=(stage.clock-start)/.92)<1:
            stage.len.snap(lerp(distance,stage.want,smooth(f)))
            yield 0
        stage.len.to = stage.want
        yield .48
    finally:
        walk.control = False
        walk.gait = WALK
        walk.steps = walk.strength = walk.yaw = walk.gaze = 0
