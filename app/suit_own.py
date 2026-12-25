"""Small things only Iron Man does, where he hovers, between his great moves.

Written like the scenes of `suit_show`: `animate` sets the pose for a moment, `paint` adds what is made of light and
loose plates. Every action begins and ends in his pose at rest. `suit_life` adds weight, so the poses here say only what
he wants."""
from math import cos, exp, sin
from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QLinearGradient, QRadialGradient
from armour import ORIGIN, UNIT, interval, offset
from motion import clamp, lerp, settle, smooth
from suit_fx import burst, flare, ring
from suit_views import GOLD, RUBY, disk, metal, panel

OWN = {key:dict(title=title,place='rope',times=1,big=False) for key,title in (
    ('gauntlet_check','Gauntlet check'),('visor_flip','Visor flip'),('boot_hiccup','Boot hiccup'),
    ('plate_check','Plate check'),('light_toss','Light toss'))}
DURATIONS = dict(gauntlet_check=4.7,visor_flip=3.7,boot_hiccup=4.3,plate_check=3.5,light_toss=4.4)
GROUND = HOVER = frozenset()
THRUST = .34
ICE = '#88efff'
REST = (15,22,26)


def window(t, a, b, c, d):
    return interval(t,a,b)*interval(t,d,c)


def mix(a, b, k):
    return tuple(lerp(u,v,k) for u,v in zip(a,b))


def kick(t, at, pace=26., fade=7.):
    """A blow that dies away: nought before `at`, then a swing."""
    return exp(-fade*(t-at))*sin(pace*(t-at)) if t > at else 0.


def once(s, name, t, at):
    """True in the first picture at or after a moment."""
    if t < at or name in s.extra:
        return False
    s.extra[name] = t
    return True


def animate(s, t):
    s.thrust = THRUST
    s.eyes = s.core = s.mask = s.near = 0.
    s.split = None
    globals()[s.key](s,t)


# The gauntlet opens, every finger is tried, and it shuts again plate by plate.
SHUT = 3.02,3.13,3.24


def opened(t, n):
    """How far plate `n` of the gauntlet stands off."""
    return settle((t-1.0-.12*n)/.5)*(1-smooth((t-SHUT[n])/.07))


def gauntlet_check(s, t):
    back = window(t,0,.22,.24,.5)
    arm = [settle((t-.3-d)/.95)*interval(t,4.5,3.75+d) for d in (0.,.07,.14)]
    # The motors shake the arm while plates move, and every plate that shuts knocks it.
    hum = .9*sin(t*71)*window(t,1.,1.1,1.45,1.65)
    knock = sum(kick(t,at,34,9) for at in SHUT)
    goal = 44+hum+2.5*knock,148+1.6*hum-6*knock,163+2*hum-9*knock
    s.near = .55*clamp(arm[1])   # held towards us, so that every finger can be seen
    s.right = tuple(lerp(a-9*back,b,k) for a,b,k in zip(s.right,goal,arm))
    s.left = tuple(a-6*arm[0] for a in s.left)
    look = window(t,.12,.6,3.5,4.1)
    s.yaw = .34*look
    s.nod = 9*look+3*back-5*window(t,3.3,3.45,3.55,3.9)
    s.lean = 3.5*back-4*arm[0]
    def finger(j):
        first = window(t,1.52+.13*j,1.66+.13*j,1.72+.13*j,1.9+.13*j)
        again = window(t,2.38+.05*j,2.46+.05*j,2.5+.05*j,2.62+.05*j)
        fist = window(t,2.8,2.95,3.34,3.52)
        return clamp(lerp(.36,.06,arm[2])+.92*max(first,again,fist))
    if .3 < t < 4.35:
        s.fingers = [finger(4-j) for j in range(5)]
    s.light = window(t,3.4,3.52,3.62,3.95)*.95
    s.eyes = .4*window(t,3.4,3.5,3.6,4.)+.15*look
    s.core = .3*window(t,1.,1.2,3.1,3.3)
    for n,at in enumerate(SHUT):
        if once(s,f'shut{n}',t,at):
            s.body.armour.life.lift.speed += 9.


def forearm(p, s, t):
    """Side plates on hinges and a lid, with the light of the machine between them."""
    rig = s.body.armour.pose()
    _,_,elbow,lower,wrist,_,_ = rig.arms[1]
    gaps = [opened(t,n) for n in range(3)]
    if max(gaps) < .02:
        return
    p.save()
    p.scale(UNIT*s.body.u,UNIT*s.body.u)
    p.translate(-ORIGIN[0],-ORIGIN[1])
    size = rig.near[1]
    p.translate(*offset(elbow,14*size,lower))
    p.scale(size,size)
    p.rotate(-lower)
    p.setPen(Qt.NoPen)
    flare(p,0,0,25,ICE,.75*max(gaps))
    glow = QColor('#c9fbff')
    for x in (-3.4,0,3.4):
        glow.setAlphaF(clamp(.95*max(gaps)))
        p.setBrush(glow)
        p.drawRoundedRect(QRectF(x-.9,-9,1.8,16+3*sin(t*17+x)),.9,.9)
    for n,side in ((0,-1),(1,1)):
        k = gaps[n]
        p.save()
        # Hinged at the wrist.
        p.translate(side*(8+3.5*k),9)
        p.rotate(side*-38*k)
        panel(p,metal((-side*2,-14),21,RUBY),(-side*2.6,0),(side*4.6,-2),(side*5.4,-15),(side*2,-22),(-side*2.8,-19))
        panel(p,metal((0,-14),12,GOLD),(-side*1,-5),(side*2.6,-6),(side*3,-12),(-side*1,-13),edge='#6b4419')
        p.restore()
    k = gaps[2]
    p.save()
    p.translate(0,-10-7*k)
    p.scale(1,.35+.65*k)
    panel(p,metal((-2,-3),14,RUBY),(-8,3),(8,3),(7,-5),(0,-7),(-7,-5))
    p.restore()
    p.restore()


# The faceplate goes up, he takes a breath, and it falls shut with a flash of the eyes.
UP,DOWN = .42,2.55


def visor_flip(s, t):
    lift = settle((t-UP)/.5)*(1-smooth((t-DOWN)/.09))
    s.mask = clamp(lift)
    s.nod = 9*window(t,0,.3,.36,.5)-13*kick(t,UP,15,6)-6*window(t,.55,.8,2.2,2.5)+15*kick(t,DOWN+.04,24,7)
    # With the visor up he turns his ear to one side, then to the other.
    s.nod += 11*window(t,.95,1.2,1.4,1.62)-9*window(t,1.55,1.8,2.0,2.25)
    breath = window(t,.75,1.25,1.7,2.3)
    s.lean = -3*breath
    s.right = mix(REST,(34,30,18),breath)
    s.left = mix(tuple(-a for a in REST),(-34,-30,-18),breath)
    s.core = .45*breath
    # Dark while the plate falls, two flickers, then full light.
    after = t-DOWN-.1
    s.eyes = -.9*window(t,DOWN-.05,DOWN,DOWN+.12,DOWN+.2)
    if after > 0:
        s.eyes += (1.25 if after > .24 or int(after*24)%2 else -.6)*interval(after,1.05,.35)
    if once(s,'shut',t,DOWN+.06):
        s.body.armour.life.lift.speed += 16.


# One boot fires by itself, throws him off balance, and he catches himself.
POP = .95


def boot_hiccup(s, t):
    b = s.body
    life = b.armour.life
    cough = window(t,.18,.3,.8,.92)
    stutter = clamp(1-cough*(.55+.45*sin(t*47)))
    bang = window(t,POP-.03,POP,POP+.16,POP+.34)
    s.jets = {-1:THRUST*(1+.5*window(t,POP+.15,POP+.35,POP+.7,POP+1.2)),1:THRUST*stutter+1.05*bang}
    s.thrust = 0.   # no trail: he is not going anywhere
    if once(s,'bang',t,POP):
        life.vx -= 105*b.face
        life.vy -= 62
        life.lean.speed -= 150*b.face
        life.spark = .9
    age = max(0.,t-POP)
    fight = 1.25*exp(-2.3*age)*smooth(age/.19)
    wave = cos(8.2*age)
    looks = window(t,.24,.55,.8,.95)
    s.yaw = .3*looks+.32*window(t,2.45,2.75,3.35,3.7)
    s.nod = 15*looks-20*fight*wave+13*window(t,2.45,2.75,3.35,3.7)
    s.lean = -21*fight*wave
    # The arms go round for balance, one ahead of the other.
    a,k = 11*age,min(1.,1.5*fight)
    s.right = mix(REST,(84+34*sin(a),104+42*sin(a-.6),112+40*sin(a-1.1)),k)
    s.left = mix(tuple(-v for v in REST),(-86+34*sin(a+1.4),-106+42*sin(a+.8),-114+40*sin(a+.3)),k)
    # The boot that did it flies up, and later he shakes it out.
    shake = window(t,2.45,2.8,3.35,3.75)
    jerk = sin(t*24)*window(t,2.8,2.86,3.22,3.32)
    up = max(0.,fight*(.7+.3*wave))
    s.legs = {1:(7+48*up+27*shake+5*jerk,2-34*up-26*shake+15*jerk,3-30*up-14*shake+22*jerk),
              -1:(-7-15*fight*wave,-2+14*up,-3+10*up)}
    s.eyes = .6*bang-.35*cough


# From the boots to the helmet every plate lifts off for a moment and locks again.
def plate_check(s, t):
    def lift(n):
        at = .38+.12*n
        return settle((t-at)/.3)*(1-smooth((t-at-.5)/.1))
    s.split = [lift(n) for n in range(14)]
    ready = window(t,0,.4,2.6,3.2)
    s.right = mix(REST,(33,38,30),ready)
    s.left = mix(tuple(-a for a in REST),(-33,-38,-30),ready)
    s.legs = {side:(side*(7+6*ready),side*(2+1*ready),side*3) for side in (-1,1)}
    s.nod = 7*window(t,.1,.5,1.1,1.6)-7*window(t,1.9,2.2,2.5,2.9)
    s.core = .75*window(t,1.05,1.3,1.6,2.0)
    s.eyes = .95*window(t,2.35,2.5,2.62,3.2)-.35*window(t,2.0,2.1,2.3,2.4)
    s.lean = 1.6*sin(t*9)*window(t,.5,.8,2.1,2.4)


# A spark of the repulsor goes from palm to palm in an arc, and ends in his fist.
THROWS = ((1.0,1.62,-1),(1.72,2.34,1),(2.44,3.06,-1))
CATCH = 3.06


def light_toss(s, t):
    ready = settle((t-.12)/.8)*interval(t,4.2,3.6)
    right,left = [46,98,116],[-46,-98,-116]
    for start,end,side in THROWS:
        arm,other = (right,left) if side > 0 else (left,right)
        # Down a little, up with a flick, and the other hand gives way under the catch.
        dip = window(t,start-.2,start-.05,start-.03,start+.1)
        flick = window(t,start-.03,start+.08,start+.12,start+.4)
        give = window(t,end-.05,end+.06,end+.08,end+.3)
        for n,k in enumerate((8,13,17)):
            arm[n] += side*(-k*dip+1.4*k*flick)
            other[n] -= -side*k*.9*give if side > 0 else side*k*.9*give
    fist = window(t,3.28,3.42,3.6,3.95)
    s.right,s.left = mix(REST,right,ready),mix(tuple(-a for a in REST),left,ready)
    s.cup = ready
    s.fold = fist
    x = spark(s,t)[0] if .55 < t < 3.4 else 0.
    look = window(t,.2,.6,3.4,3.9)
    s.yaw = .3*clamp(x/18,-1,1)*look
    s.nod = 5*clamp(x/18,-1,1)*look+2*look
    s.lean = -2.5*clamp(x/18,-1,1)*look
    s.eyes = .2*look+.7*window(t,3.4,3.46,3.5,3.95)
    s.core = .2*look


def spark(s, t):
    """Where the ball of light is, in the coordinates of the body."""
    def palm(side):
        x,y = s.hand(side)
        return x,y-6
    for start,end,side in THROWS:
        if t < start:
            return palm(side)
        if t < end:
            k = (t-start)/(end-start)
            a,b = palm(side),palm(-side)
            return lerp(a[0],b[0],k),lerp(a[1],b[1],k)-4*46*k*(1-k)
    return palm(-THROWS[-1][2])


def paint(p, s, t):
    if s.key == 'gauntlet_check':
        forearm(p,s,t)
        x,y = s.hand()
        for n,at in enumerate(SHUT):
            burst(p,x-3,y+11-3*n,t-at-.05,'#ffd98a' if n%2 else ICE,15,7,.3)
    elif s.key == 'visor_flip':
        x,y = s.head()
        # Metal on metal, at both hinges, and a streak of light out of the eyes.
        for side in (-1,1):
            burst(p,x+side*13,y+7,t-DOWN-.08,'#ffd98a',11,7,.32)
        on = window(t,DOWN+.28,DOWN+.36,DOWN+.42,DOWN+.85)
        if on:
            for side in (-1,1):
                flare(p,x+side*6,y+1,11*on,'#d8fbff',.7*on)
            streak(p,x,y+1,34*on,1.5,on)
    elif s.key == 'boot_hiccup':
        x,y = s.boot()
        for n in range(5):
            age = t-.26-.13*n
            if 0 < age < .6:
                puff(p,x+4*sin(n*3),y+4+20*age,3+9*age,.5*(1-age/.6))
        burst(p,x,y+3,t-POP,'#ffc06a',36,16,.5)
        for n in range(9):
            age = t-POP-.025*(n%4)
            if 0 < age < 1.05:
                a = 2.4*n
                far = (7+5*(n%3))*(1-exp(-4*age))
                puff(p,s.extra.setdefault('smoke',(x,y))[0]+cos(a)*far*1.5,s.extra['smoke'][1]+7+sin(a)*far*.7+8*age,
                     (4+n%4)*(.6+1.7*age),.62*(1-age/1.05))
    elif s.key == 'light_toss':
        on = window(t,.5,.72,3.3,3.42)
        if on:
            for j in range(9):
                x,y = spark(s,max(.55,t-.022*j))
                k = 1-j/9
                flare(p,x,y,(15 if j==0 else 8)*on*k,ICE,on*k*(1. if j==0 else .5))
            x,y = spark(s,t)
            disk(p,(x,y),3.1*on,3.1*on,QColor('#f4ffff'))
            ring(p,x,y,5.4*on,ICE,.9,t*420,230)
        x,y = s.hand()
        for start,end,side in THROWS:
            a,b = s.hand(-side)
            burst(p,a,b-6,t-end,ICE,13,8,.3)
        a,b = s.hand(-THROWS[-1][2])
        burst(p,a,b,t-3.36,ICE,20,9,.42)


def streak(p, x, y, far, r, strength):
    """A line of light that gets thin and faint at both ends."""
    g = QLinearGradient(QPointF(x-far,y),QPointF(x+far,y))
    for at,k in ((0.,0.),(.3,.55),(.5,1.),(.7,.55),(1.,0.)):
        g.setColorAt(at,QColor(222,252,255,round(235*clamp(strength*k))))
    p.setPen(Qt.NoPen)
    p.setBrush(g)
    p.drawPolygon([QPointF(x-far,y),QPointF(x,y-r),QPointF(x+far,y),QPointF(x,y+r)])


def puff(p, x, y, r, strength):
    """A ball of smoke, lit from above, that ends in nothing."""
    g = QRadialGradient(QPointF(x-r*.2,y-r*.3),r*1.25)
    for at,colour,k in ((0.,'#f2f5fa',1.),(.45,'#cdd5e0',.8),(1.,'#8f9aab',0.)):
        c = QColor(colour)
        c.setAlphaF(clamp(strength*k))
        g.setColorAt(at,c)
    p.setPen(Qt.NoPen)
    p.setBrush(g)
    p.drawEllipse(QPointF(x,y),r*1.1,r)
