"""One short-lived choreography per stage. World paths and local poses run on Drift's clock."""
import random
from math import exp, sin, cos, pi, radians, hypot, atan2, degrees
from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QPen, QPainter, QPainterPath
from armour import local, offset, pin, glow, plume, interval
from motion import clamp, lerp, smooth
from suit_flight import Route, Wings
from suit_idle import GESTURES

SIGNATURE = dict(assembly='Suit assembly', landing='Three-point landing', workshop='Holographic workshop',
                 misfire='Thruster trouble', service='Taskbar tune-up', escape='Meteor dodge', loop='Barrel roll')
BOT = dict(tools='Tool delivery', heist='Helmet thief', foam='Foam mishap', repair='Repair crew',
           catch_ball='Play catch', guard='Night watch')
DESKTOP = dict(charging='Plug in', low_power='Low battery', cooling='Cooling fan', delivery='Package drop',
               dance_music='Dance break', terminal='Code console', focus_mode='Focus visor', wake_up='Welcome back',
               transfer='Display flight')
PHYSICS = dict(ledge='Window walk', perch_edge='Window seat', invert_suit='Upside down',
               boundary='Screen push', cursor='Cursor grab')
RARE = dict(shower='Meteor shower', invasion='Drone visitors', blackout='Power rescue',
            portal='Portal crossing', orrery='Midnight workshop', fireworks='Fireworks')
DISPLAY = dict(suit_up='Full suit-up', battle='Portal fight', hud='HUD scan')
SCENES = {**DISPLAY, **SIGNATURE, **BOT, **DESKTOP, **PHYSICS, **RARE}


class Scene:
    grows = False  # whether he has another size than beside the notch, and has to shrink on the way home

    def __init__(self,stage,key,module):
        self.stage = stage
        self.body = stage.hero
        self.key = key
        self.module = module
        self.duration = module.DURATIONS[key]
        self.ground = key in module.GROUND
        self.hover = key in getattr(module,'HOVER',())
        self.t = 0.
        self.trail = []
        self.extra = {}
        self.surface = stage.floor
        self.wings = None  # how he flies, see `suit_flight`
        self.flown = 0.
        self.approach = 0.  # until when he flies to the place of the scene
        self.base = self.body.x,self.body.y
        self.reset()

    def reset(self):
        self.right = (15,22,26)
        self.left = (-15,-22,-26)
        self.yaw = self.nod = self.lean = self.sit = self.bob = self.dx = 0.
        self.dim = self.fold = self.light = self.kneel = self.duck = self.roll = self.thrust = 0.
        self.alpha = self.helmet = self.glove = self.size = 1.
        self.stride = self.legs = self.fingers = self.assembly = None
        self.eyes_closed = False
        self.jets = self.palms = None
        self.exhaust_direction = (0.,1.)
        self.work = 1   # hand acting on an object or target
        self.cup = self.push = self.wave = 0.
        self.fist = 0   # the side whose hand is closed
        self.turn = 0.  # how far he shows his side, from -1 to 1
        self.wrist = self.toe = 0.
        self.edge_walk = False
        self.hold = 0. if self.hover or self.ground else 1.

    def fly(self, limit=1., arm=0, free=1.):
        """The posture for the way he is moving. To be called after everything else about the pose is set."""
        if not self.wings:
            self.wings = Wings()
        # From the display he is on to the next picture. The place is already set, the pose follows.
        dt = self.stage.clock-self.flown if self.flown else 0.
        self.flown = self.stage.clock
        self.wings.step(self.base,min(dt,.1))
        self.wings.wear(self,limit,arm,free)

    def matrix(self):
        tr = self.body.picture_transform()
        tr.scale(1/self.body.u,1/self.body.u)
        return tr

    def to_local(self,x,y):
        pt = self.matrix().inverted()[0].map(QPointF(x,y))
        return pt.x(),pt.y()

    def world(self,point):
        pt = self.matrix().map(QPointF(*point))
        return pt.x(),pt.y()

    def pixels(self,point):
        x,y = local(point)
        return x*self.body.u,y*self.body.u

    def head(self):
        r = self.body.armour.pose()
        return self.pixels(offset(r.neck,-40,-r.head))

    def chest(self):
        return self.pixels(pin((84,107),self.body.armour.pose().lean))

    def hand(self,side=1):
        return self.pixels(self.body.armour.pose().arms[side][-1])

    def boot(self,side=1):
        key = 'boot-left' if side<0 else 'boot-right'
        x,y = self.body.armour.pose().points[key]
        return x*self.body.u,y*self.body.u

    def set_pose(self):
        b = self.body
        b.armour.stamp = None
        if b.mode=='show':
            b.x = self.base[0]+b.face*self.dx
            b.y = self.base[1]+self.bob+15*self.sit+9*self.duck+16*self.kneel
            b.turn.snap(b.face*self.roll)
            b.scale.snap(max(.01,self.size))
        if self.thrust>.12 and (not self.trail or self.t-self.trail[-1][0]>.024):
            for side in (-1,1):
                if self.jets is None or self.jets[side]>0:
                    self.trail.append((self.t,*self.world(self.boot(side)),side))
        while self.trail and self.t-self.trail[0][0]>.34:
            self.trail.pop(0)

    def effects(self,p,front):
        p.save()
        p.setRenderHint(QPainter.Antialiasing)
        p.setPen(Qt.NoPen)
        if not front:
            for at,x,y,side in self.trail:
                k = clamp((self.t-at)/.34)
                p.setBrush(QColor(135,222,255,int(175*(1-k)**2)))
                p.drawEllipse(QPointF(x+side*k*6,y+k*15),2.4-k*2,2.4-k*2)
        p.setWorldTransform(self.matrix(),True)
        if front:
            if self.t>=0:self.module.paint(p,self,self.t)
        else:
            if self.t>=0 and hasattr(self.module,'behind'):
                self.module.behind(p,self,self.t)
            self.exhaust(p)
        p.restore()

    def exhaust(self,p):
        for side,key in ((-1,'left'),(1,'right')):
            strength = self.thrust if self.jets is None else self.jets[side]
            if strength<.025:continue
            origin = self.boot(side)
            x,y = self.body.armour.pose().points['boot-'+key+'-tip']
            direction = x*self.body.u-origin[0],y*self.body.u-origin[1]
            plume(p,QPointF(*origin),direction,(40+6*sin(self.t*39+side))*strength,
                  4.4*strength,self.t,side+1)
        if not self.palms:
            return
        rig = self.body.armour.pose()
        for side,strength in rig.power.items():
            if strength < .05:continue
            points = rig.points
            name = 'palm-left' if side<0 else 'palm-right'
            (x,y),(u,v) = ((a*self.body.u for a in points[k]) for k in (name,name+'-tip'))
            # At desktop size the first few pixels are behind the glove.
            # Give the core enough length to clear the wrist even in a glide.
            fire = smooth(strength/.18)
            plume(p,QPointF(x,y),(u-x,v-y),fire*(7+(33+4*sin(self.t*43+side))*strength),
                  fire*(.7+2.45*strength),self.t,side+4)

    def bounds(self):
        r = QRectF(self.body.x-242,self.body.y-206,484,398)
        if 'gate' in self.extra:
            x,y=self.extra['gate']
            r=r.united(QRectF(x-75,y-114,150,228))
        for _,x,y,_ in self.trail:
            r = r.united(QRectF(x-14,y-14,28,52))
        return r


def module_for(key):
    if key in DISPLAY:
        import suit_display as module
    elif key in GESTURES:
        import suit_idle as module
    elif key in BOT:
        import suit_bot as module
    elif key in SIGNATURE or key in PHYSICS or key in ('portal','transfer'):
        import suit_actions as module
    else:
        import suit_events as module
    return module


def attach(stage,scene):
    stage.suit_scene = scene
    if stage.hero.armour:
        stage.hero.armour.scene = scene
        stage.hero.armour.stamp = None


def take_off(stage):
    h=stage.hero
    if h.mode=='rope':
        stage.release()
    h.vx=h.vy=0.
    h.goal=None
    h.mode='show'
    h.turn.snap(0)
    h.tilt.snap(0)
    h.squash.snap(0)
    h.lag.snap(0)
    h.stand('air',True)


def home(stage,scene):
    """Fly back to the grip point, on a curve and in one of several ways, and blend the supporting arm onto the line."""
    b = stage.hero
    if b.mode=='rope':
        stage.idle()
        return
    x,y = b.x,b.y
    b.armour.walk.control = False
    scene.base = x,y
    scene.ground = False
    scene.hover = True
    scene.trail.clear()
    scene.t = -1.
    size = b.scale.v if scene.grows else 1.
    turn = (b.turn.v+180)%360-180
    b.scale.snap(size)
    if stage.hovers:b.armour.float.snap(1.)
    if not scene.wings:
        scene.wings = Wings()
        scene.wings.roll = turn
    wings = scene.wings
    wings.style = random.choice(('cruise','cruise','fist'))
    place = b.armour.catch_goal()
    dx,dy = place[0]-x,place[1]-y
    # Low over the ground first and up in one sweep, or straight there. On a long way he may add a loop, if there is room for it.
    sweep = abs(dx) > 200 and dy < -240 and random.random() < .6
    route = Route((x,y),place,*(((dx*.78,-46.),(-dx*.05,clamp(-dy*.5,0,300))) if sweep else ()))
    r = 37*b.u
    if not sweep and abs(dx) > 620 and route.curve(.55)[1]-2*r > 70 and random.random() < .5:
        route = Route((x,y),place,loop=r)
    start = stage.clock-stage.dt  # this frame already moves
    length = route.seconds()
    bent = None
    # He may still be moving, and his arms may still be busy. That fades instead of stopping dead.
    arms = scene.right,scene.left
    vx,vy = (clamp(v,-900,900) for v in ((wings.vx,wings.vy) if scene.flown and stage.clock-scene.flown < .1 else (0.,0.)))
    while (k:=(stage.clock-start)/length)<1:
        goal = b.armour.catch_goal()
        scene.reset()
        e = smooth(k)
        t = stage.clock-start
        rest = t*exp(-t/.2)*(1-e)
        scene.base = tuple(a+(b-c)*e+v*rest for a,b,c,v in zip(route.at(k),goal,place,(vx,vy)))
        scene.hold = interval(k,.56,.97)
        ease = smooth(t/.35)
        scene.right,scene.left = (tuple(lerp(u,v,ease) for u,v in zip(old,new)) for old,new in zip(arms,(scene.right,scene.left)))
        scene.thrust = max(.5*sin(k*pi),.34*b.armour.float.v)
        scene.size = lerp(size,1.,e)
        scene.t = -1.+k*.99
        wings.loop = route.looping(k)
        scene.fly((1-interval(k,.86,1))*(1-scene.hold*(1-clamp(b.armour.float.v))))
        # Whatever turned him before, he straightens up from there.
        ahead = 1 if scene.grows else b.face
        if bent is None:
            bent = (turn-scene.roll*ahead+180)%360-180
        scene.roll += bent*(1-smooth(t/.5))*ahead
        scene.set_pose()
        yield 0
    b.x,b.y = b.armour.catch_goal()
    stage.gx,stage.gy = stage.anchor()
    stage.gy+=stage.want
    stage.gvx=stage.gvy=0.
    stage.len.snap(stage.want)
    stage.join()
    stage.idle()


def return_home(stage):
    """After a fall, a throw or a walk: bend the knees, light the boots and fly back beside the notch."""
    import suit_idle
    b = stage.hero
    b.running = False
    scene = Scene(stage,'homeward',suit_idle)
    grounded = b.mode=='floor'
    face_on = b.armour.walk.yaw
    if grounded and abs(face_on)>.02:
        # Let the walk turn him towards the front before he leaves the ground.
        yield lambda:abs(b.armour.walk.yaw)<.03
    take_off(stage)
    scene.base = b.x,b.y
    attach(stage,scene)
    try:
        start = stage.clock
        length = .34 if grounded else .12
        while (k:=(stage.clock-start)/length)<1:
            scene.t = -1.
            scene.reset()
            scene.ground = grounded
            scene.duck = .42*sin(pi*k)*grounded
            scene.thrust = .75*interval(k,.45,1)
            scene.right = 15+13*sin(pi*k),22+9*sin(pi*k),26
            scene.left = tuple(-a for a in scene.right)
            scene.fly(0.)
            scene.set_pose()
            yield 0
        if grounded:
            stage.dust(b.x,stage.floor,5)
        yield from home(stage,scene)
    finally:
        attach(stage,None)
        b.turn.snap(0)
        b.tilt.snap(0)
        stage.idle()
    yield .35


def play(stage,key):
    b = stage.hero
    if not b.armour:
        yield from stage.do_wave()
        return
    module = module_for(key)
    scene = getattr(module,'Scene',Scene)(stage,key,module)
    if key in ('transfer','portal'):
        from suit_travel import travel
        return (yield from travel(scene))
    # Face the open side. Keep the active grip for hanging actions unless
    # there is no room there for a visitor.
    if (stage.right-b.x if b.face>0 else b.x-stage.left)<152 and key!='cursor' and key not in GESTURES and key not in DISPLAY:
        b.face *= -1
        stage.hang()
    if scene.ground or scene.hover:
        take_off(stage)
    scene.base = b.x,b.y
    attach(stage,scene)
    if key in DISPLAY:module.open_window(stage,key=='battle')
    try:
        if hasattr(module,'prepare'):
            module.prepare(scene)
        if scene.ground:
            yield from descend(scene)
        start = stage.clock
        while stage.clock-start<scene.duration:
            scene.t = stage.clock-start
            scene.reset()
            module.animate(scene,scene.t)
            if scene.approach > scene.t:
                scene.fly(1-interval(scene.t,scene.approach-.4,scene.approach))
            scene.set_pose()
            yield 0
        yield from home(stage,scene)
    finally:
        attach(stage,None)
        if key in DISPLAY:module.close_window(stage)
        b.armour.walk.control = False
        b.armour.walk.steps=b.armour.walk.strength=0.
        b.armour.walk.gaze=b.armour.walk.yaw=0.
        b.scale.snap(1.)
        b.turn.snap(0)
        b.tilt.snap(0)
        stage.idle()
    yield .35


def descend(scene):
    s,b = scene.stage,scene.body
    x,y = scene.base
    end = scene.surface-b.foot*b.u
    dst = scene.extra.get('land_x',x)
    length = clamp((abs(end-y)/940)**.5,.31,1.34)
    start = s.clock
    while (k:=(s.clock-start)/length)<1.:
        scene.t = -1.5+k*.45
        scene.reset()
        scene.base = lerp(x,dst,smooth(k)),lerp(y,end,k*k)
        scene.right = (35+44*k,51+42*k,40)
        scene.left = tuple(-a for a in scene.right)
        scene.hold = 1-interval(k,0,.42)
        scene.set_pose()
        yield 0
    scene.base = dst,end
    scene.t = 0
    scene.reset()
    scene.set_pose()
    s.dust(dst,scene.surface,6)
