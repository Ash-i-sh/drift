"""Iron Man's actions for the whole display: a suit-up, a fly-by with a unibeam, and a HUD.

Everything is a function of the scene clock, in overlay pixels. The suit grows to a size that suits the display and
returns to its own on the way home. `Theatre` shows these scenes in a window that lets every click through, because the
stage reacts to the mouse wherever something is drawn."""
from bisect import bisect_right
from math import atan2, cos, degrees, exp, hypot, pi, sin
import time
from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QLinearGradient, QPainter, QPainterPath, QPen, QRadialGradient, QRegion
from PySide6.QtWidgets import QWidget
import native
import suit_show
from armour import ORIGIN, UNIT, interval
from motion import clamp, lerp, smooth
from suit_fx import flare, line, ring
from suit_idle import blend, window

DURATIONS = dict(suit_up=6.2, flyby=6.3, hud=6.6)
GROUND = frozenset()
HOVER = frozenset(DURATIONS)
ICE = '#88efff'
WHITE = '#f2feff'
GOLD = '#ffc76a'


class Theatre(QWidget):
    """Shows a stage during a display action. The stage keeps the clock and the state."""
    def __init__(self, stage):
        super().__init__(None,Qt.FramelessWindowHint|Qt.WindowStaysOnTopHint|Qt.Tool|Qt.WindowDoesNotAcceptFocus|
                         Qt.NoDropShadowWindowHint|Qt.WindowTransparentForInput)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        self.setWindowTitle('Drift display action')
        self.stage = stage
        self.ready = False
        self.setScreen(stage.i.scr)
        native.overlay(self)
        self.setGeometry(stage.area)

    def paintEvent(self, e):
        if self.stage is None:
            return
        p = QPainter(self)
        try:
            if not self.stage.failed:
                self.stage.paint(p)
        except Exception as ex:
            self.stage.fail(ex)
        finally:
            p.end()
        if not self.ready:
            # The stage clears its own copy only now, so the suit never blinks.
            self.ready = True
            if self.stage:
                self.stage.update()

    def done(self):
        self.stage = None
        self.hide()
        self.deleteLater()


def open_window(stage):
    if stage.isVisible() and stage.theatre is None:
        stage.theatre = Theatre(stage)
        stage.theatre.show()
        native.lift(stage.i)


def close_window(stage):
    if stage.theatre is not None:
        # It closes after the stage has painted itself again.
        stage.theatre,stage.leaving = None,stage.theatre
        stage.update()


class Scene(suit_show.Scene):
    """A scene in stage coordinates, with a suit that can grow."""
    def __init__(self, stage, key, module):
        super().__init__(stage,key,module)
        b = self.body
        self.wide = stage.right-stage.left
        self.high = stage.floor
        self.mid = (stage.left+stage.right)/2
        # He stays a small figure on a large display: the action fills it, not the suit.
        self.full = clamp(stage.floor*.135/(240*UNIT*b.u),1.,1.5)
        self.start = b.x,b.y

    def set_pose(self):
        b = self.body
        b.armour.stamp = None
        b.scale.snap(max(.01,self.size))
        b.x = self.base[0]+self.dx
        b.y = self.base[1]+self.bob+(9*self.duck+16*self.kneel)*self.size
        b.turn.snap(self.roll)
        if self.ground:
            # Bending the knees shortens each leg differently. The lower boot decides the height.
            sole = max(self.world(self.boot(side))[1] for side in (-1,1))+4*UNIT*b.u*self.size
            b.y += self.surface-sole
            b.armour.stamp = None

    def stood(self, size):
        """Height of the body when the boots are on the floor."""
        return self.surface-self.body.foot*self.body.u*size

    def effects(self, p, front):
        p.save()
        p.setRenderHint(QPainter.Antialiasing)
        p.setPen(Qt.NoPen)
        if self.t >= 0:
            (paint if front else behind)(p,self,self.t)
        if not front:
            p.setWorldTransform(self.matrix(),True)
            self.exhaust(p)
        p.restore()

    def plate_from(self, index):
        """Where a plate enters: the four edges of the display in turn, in the suit's model space."""
        s = self.stage
        along = .5+.42*sin(index*2.4+.7)
        x,y = ((s.left-30,along*self.high),(s.right+30,(1-along)*self.high),
               (s.left+along*self.wide,-40),(s.left+(1-along)*self.wide,self.high+40))[index%4]
        z = max(.01,self.size)*self.body.u*UNIT
        return ORIGIN[0]+(x-self.body.x)*self.body.face/z,ORIGIN[1]+(y-self.body.y)/z

    def plate_at(self, index, home, u):
        x,y = self.plate_from(index)
        # A curved approach, so that the pieces do not slide along straight lines.
        dx,dy = x-home[0],y-home[1]
        arc = .16*sin(pi*u)*(1 if index%2 else -1)
        return home[0]+dx*u-dy*arc,home[1]+dy*u+dx*arc

    def flights(self):
        """The plates in the air: index, socket and how far away each still is."""
        if self.assembly is None:
            return
        rig = self.body.armour.pose()
        for side in (-1,1):
            n = int(side == 1)
            leg,arm = rig.legs[side],rig.arms[side]
            for index,at in ((n,leg[4]),(2+n,leg[2]),(4+n,leg[0]),(7+n,arm[0]),(9+n,arm[2])):
                yield index,at,self.away(index)
        yield 6,(84,120),self.away(6)
        yield 13,rig.neck,self.away(13)

    def away(self, index):
        delay = index*.057
        return 1-interval(self.assembly,delay,delay+.255)

    def model(self, point):
        return self.world(self.pixels(point))

    def bounds(self):
        return QRectF(self.body.x-10,self.body.y-10,20,20)

    def region(self):
        """Only what this frame covers. A full display every frame would cost far more."""
        b,z = self.body,self.size
        out = QRegion(QRectF(b.x-62*z-40,b.y-62*z-40,124*z+80,136*z+80).toAlignedRect())
        if self.t >= 0:
            for r in REGIONS[self.key](self,self.t):
                out += r.toAlignedRect()
        return out


def prepare(s):
    s.surface = s.stage.floor
    if s.key == 'flyby':
        track(s)
    elif s.key == 'hud':
        s.extra['rows'] = readings(s.stage.h)


def animate(s, t):
    dict(suit_up=suit_up,flyby=flyby,hud=hud)[s.key](s,t)


def behind(p, s, t):
    dict(suit_up=suit_up_behind,flyby=flyby_behind,hud=hud_behind)[s.key](p,s,t)


def paint(p, s, t):
    dict(suit_up=suit_up_paint,flyby=flyby_paint,hud=hud_paint)[s.key](p,s,t)


def shade(colour, alpha):
    c = QColor(colour)
    c.setAlphaF(clamp(alpha))
    return c


def approach(s, t, end, goal, size):
    """Fly from the notch to a place on the display while growing."""
    k = smooth(t/end)
    s.size = lerp(1.,size,k)
    x,y = s.start
    s.base = lerp(x,goal[0],k),lerp(y,goal[1],k)
    s.thrust = lerp(.34,.95,sin(pi*clamp(t/end)))
    return k


# Suit-up: the armour comes off, then every plate flies in from an edge of the display.
def suit_up(s, t):
    # Without boots nobody flies, so the change happens standing on the lower edge of the display.
    approach(s,t,.95,(s.mid,s.stood(s.full)),s.full)
    s.ground = t >= .95
    spread = interval(t,.75,1.2)*interval(t,5.15,4.75)
    s.right = blend((15,22,26),(64,74,80),spread)
    s.left = blend((-15,-22,-26),(-64,-74,-80),spread)
    if .95 < t < 1.5:
        s.assembly = 1-clamp((t-.95)/.5)
    elif 1.5 <= t < 4.85:
        s.assembly = clamp((t-1.55)/3.2)
    if s.assembly is not None:
        # Each plate that locks on pushes him a little.
        knock = sum(exp(-9*(t-at))*sin(26*(t-at)) for at in locks() if t > at)
        s.lean = 3.2*knock
        s.nod = -10*interval(t,3.6,4.2)*interval(t,4.8,4.5)
    power = window(t,4.8,5.05,5.35,6.1)
    s.right = blend(s.right,(38,20,10),power)
    s.left = blend(s.left,(-38,-20,-10),power)
    s.nod += 7*power
    if s.ground:
        s.thrust = 0.


def locks():
    return [1.55+3.2*(index*.057+.235) for index in (*range(11),13)]


def suit_up_behind(p, s, t):
    k = window(t,.8,1.2,4.6,5.1)
    x,y = s.world(s.chest())
    z = s.size
    if k:
        flare(p,x,y,150*z,'#3fb9ff',.34*k)
        r = 74*z
        for i in range(3):
            ring(p,x,y,r+i*9*z,shade(ICE,k*(.75-.2*i)),1.6,t*(70-46*i)+i*50,(110,70,150)[i])
            ring(p,x,y,r+i*9*z,shade(ICE,k*(.75-.2*i)),1.6,t*(70-46*i)+i*50+180,(110,70,150)[i])
    # The flight of each plate, seen as a streak of light from the edge.
    if s.assembly is not None:
        for index,home,u in s.flights():
            if not .01 < u < .995:
                continue
            trail(p,[s.model(s.plate_at(index,home,min(1,u+.022*j))) for j in range(8)],
                  5.5*z,GOLD if index%3 == 0 else ICE,.75)


def suit_up_paint(p, s, t):
    x,y = s.world(s.chest())
    z = s.size
    if s.assembly is not None and t > 1.5:
        for index,home,_ in s.flights():
            age = t-(1.55+3.2*(index*.057+.235))
            if 0 < age < .34:
                q = s.model(home)
                flare(p,*q,30*z*(1-age),WHITE,1-age/.34)
                ring(p,*q,(8+70*age)*z,shade(ICE,1-age/.34),2)
    power = window(t,4.72,4.95,5.1,5.9)
    if power:
        flare(p,x,y,34*z,WHITE,.8*power)
    u = (t-4.9)/.95
    if 0 < u < 1:
        out = 1-(1-u)**3
        for n in (0,1):
            c = shade((WHITE,ICE)[n],(1-u)*(.9-.35*n))
            ring(p,x,y,(24+(230-70*n)*out)*z,c,(5-2*n)*(1-u)+1)


def suit_up_region(s, t):
    x,y = s.world(s.chest())
    z = s.size
    r = 152*z if .8 < t < 5.15 else 70*z
    if 4.88 < t < 5.9:
        r = 262*z
    yield QRectF(x-r,y-r,2*r,2*r)
    if s.assembly is not None:
        for index,home,u in s.flights():
            if u > .001:
                a,b = (QPointF(*s.model(s.plate_at(index,home,min(1,u+k)))) for k in (0,.16))
                m = 42*z
                yield QRectF(a,b).normalized().adjusted(-m,-m,m,m)


def trail(p, points, width, colour, strength):
    """A tapering streak through points, brightest at the first."""
    n = len(points)-1
    for i in range(n):
        k = 1-i/n
        a,b = points[i],points[i+1]
        if hypot(a[0]-b[0],a[1]-b[1]) > .4:
            line(p,*a,*b,shade(colour,strength*k*k),max(.8,width*k))


# Fly-by: a lap of the display, a landing on its lower edge and a beam from the chest.
LAP,LAND = 2.55,2.95
FIRE,CEASE = 4.15,5.45


def track(s):
    """Points along the lap with their direction, spaced evenly in time."""
    d = s.body.face
    w,h = s.wide,s.high
    x,y = s.start
    s.extra['side'] = d
    s.extra['land'] = land = s.mid-d*w*.24
    knots = [(x,y),(s.mid+d*w*.30,h*.20),(s.mid+d*w*.40,h*.48),(s.mid+d*w*.12,h*.66),
             (s.mid-d*w*.22,h*.56),(s.mid-d*w*.38,h*.30),(land,h*.20)]
    line_ = [knots[0],*knots,knots[-1]]
    points = []
    for i in range(1,len(line_)-2):
        a,b,c,e = line_[i-1:i+3]
        for j in range(20):
            u = j/20
            points.append(tuple(.5*(2*b[n]+(c[n]-a[n])*u+(2*a[n]-5*b[n]+4*c[n]-e[n])*u*u+
                                    (3*b[n]-a[n]-3*c[n]+e[n])*u**3) for n in (0,1)))
    points.append(knots[-1])
    lengths = [0.]
    for a,b in zip(points,points[1:]):
        lengths.append(lengths[-1]+hypot(b[0]-a[0],b[1]-a[1]))
    angles = []
    for i in range(len(points)):
        a,b = points[max(0,i-1)],points[min(len(points)-1,i+1)]
        angle = degrees(atan2(b[0]-a[0],a[1]-b[1]))
        if angles:
            angle = angles[-1]+(angle-angles[-1]+180)%360-180
        angles.append(angle)
    s.extra.update(points=points,lengths=lengths,angles=angles)


def lap(s, t):
    """Place and heading at a time of the lap."""
    e = s.extra
    u = clamp((t-.3)/(LAP-.3))
    # Ease out of the notch, cruise, and slow down before the drop.
    at = (.55*u+.45*smooth(u))*e['lengths'][-1]
    i = min(len(e['points'])-2,max(0,bisect_right(e['lengths'],at)-1))
    k = clamp((at-e['lengths'][i])/max(1e-6,e['lengths'][i+1]-e['lengths'][i]))
    a,b = e['points'][i],e['points'][i+1]
    return lerp(a[0],b[0],k),lerp(a[1],b[1],k),lerp(e['angles'][i],e['angles'][i+1],k)


def flyby(s, t):
    b = s.body
    d = s.extra['side']
    s.size = lerp(1.,s.full,interval(t,.35,1.9))
    if t < LAP:
        x,y,heading = lap(s,t)
        fly = interval(t,.3,.62)*interval(t,LAP,LAP-.34)
        level = 360*round(heading/360)
        s.base = x,y
        s.roll = lerp(level,heading,fly) if t > 1 else heading*fly
        s.thrust = .34+.66*interval(t,.12,.5)
        s.right = blend((15,22,26),(168,176,180),fly)
        s.left = blend((-15,-22,-26),(-12,-9,-5),fly)
        s.legs = {1:(lerp(9,3,fly),lerp(-4,-2,fly),0),-1:(lerp(-9,-3,fly),lerp(4,2,fly),0)}
        s.duck = .5*window(t,0,.2,.28,.45)
        return
    x,top = s.extra['points'][-1]
    floor = s.stood(s.full)
    drop = clamp((t-LAP)/(LAND-LAP))
    s.base = x,lerp(top,floor,drop*drop)
    s.ground = drop == 1
    if drop < 1:
        s.right,s.left = (70+30*drop,58+40*drop,40),(-70-30*drop,-58-40*drop,-40)
        s.legs = {1:(24,-14,0),-1:(-24,14,0)}
        s.thrust = .5*(1-drop)
        return
    down = interval(t,LAND-.01,LAND+.05)*interval(t,3.78,3.3)
    s.kneel = down
    s.lean = 34*down
    s.nod = 22*down
    s.right = blend((15,22,26),(-2,14,0),down)
    s.left = blend((-15,-22,-26),(-78,-60,-40),down)
    s.fold = down
    ready = interval(t,3.7,4.05)*interval(t,CEASE+.5,CEASE)
    fire = interval(t,FIRE-.03,FIRE+.06)*interval(t,CEASE+.14,CEASE-.05)
    s.yaw = .34*ready*(1 if b.face == d else -1)
    s.lean += -7*ready-7*fire+1.2*fire*sin(t*47)
    s.nod += -5*ready
    s.duck = .16*ready+.12*fire
    s.right = blend(s.right,(48+16*fire,34+10*fire,20),ready)
    s.left = blend(s.left,(-48-16*fire,-34-10*fire,-20),ready)
    # The push of the beam moves him back along the floor.
    s.dx = -d*16*s.size/1.9*smooth((t-FIRE)/(CEASE-FIRE))*interval(t,6.2,5.8)


def aim(s, t):
    """Start, direction and length of the beam. It rises slowly while it burns."""
    d = s.extra['side']
    x,y = s.world(s.chest())
    angle = lerp(.03,.21,smooth((t-FIRE)/(CEASE-FIRE)))
    reach = (s.stage.right-x if d > 0 else x-s.stage.left)/cos(angle)
    return x,y,d*cos(angle),-sin(angle),max(1.,reach)


def flyby_behind(p, s, t):
    z = s.size
    if .3 < t < LAP+.35:
        points = []
        for i in range(17):
            q = lap(s,max(.3,t-i*.02))
            if t-i*.02 < .3:
                break
            points.append(q[:2])
        fade = interval(t,LAP+.35,LAP)
        if len(points) > 1:
            trail(p,points,30*z,'#2f9dff',.30*fade)
            trail(p,points,13*z,ICE,.6*fade)
            trail(p,points,5*z,WHITE,.85*fade)
    age = t-LAND
    if 0 < age < 1.05:
        impact(p,s,age)
    k = window(t,3.75,FIRE,CEASE,CEASE+.5)
    if k:
        x,y = s.world(s.chest())
        flare(p,x,y,120*z,'#3fb9ff',.5*k)


def impact(p, s, age):
    """Light and dust that run along the lower edge from the point of the landing."""
    x = s.extra['land']
    y = s.surface
    u = age/1.05
    out = 1-(1-u)**3
    z = s.size/1.9
    for n in (0,1,2):
        k = clamp(out*1.1-.13*n)
        if not k:
            continue
        rx = (.14+.44*k)*s.wide*(1-.12*n)*out
        c = shade((WHITE,ICE,GOLD)[n],(1-u)*(.95-.2*n))
        p.setPen(QPen(c,(6-1.5*n)*z*(1-u)+1))
        p.setBrush(Qt.NoBrush)
        p.drawArc(QRectF(x-rx,y-rx*.13,2*rx,rx*.26),0,180*16)
    p.setPen(Qt.NoPen)
    half = s.wide*.75*out
    run = QLinearGradient(x-half,0,x+half,0)
    for stop,a in ((0,0),(.12,.9),(.5,.25),(.88,.9),(1,0)):
        run.setColorAt(stop,shade(ICE,a*(1-u)))
    p.setBrush(run)
    p.drawRect(QRectF(x-half,y-3,2*half,4))
    flare(p,x,y,190*z*(1-u)+20,GOLD,.8*(1-u)**2)
    for i in range(26):
        # Debris on ballistic arcs. The numbers only spread it, they do not change between runs.
        side = 1 if i%2 else -1
        v = .35+.65*abs(sin(i*12.99))
        lift = .3+.7*abs(sin(i*78.2))
        qx = x+side*(34+300*v*u*1.15)*z
        qy = y-4-(520*lift*age-640*age*age)*z*.62
        if qy < y:
            r = (2+3.4*abs(sin(i*4.7)))*z
            p.setBrush(shade(('#ffe2a8','#d9f8ff','#8b97aa')[i%3],(1-u)*1.3))
            p.drawEllipse(QPointF(qx,qy),r,r)


def flyby_paint(p, s, t):
    z = s.size
    # Light is drawn into the chest before the shot.
    charge = window(t,3.7,3.95,FIRE,FIRE+.1)
    if charge:
        x,y = s.world(s.chest())
        for i in range(22):
            u = (t*1.35+i*.137)%1
            a = i*2.4
            r = (96*(1-u)**1.4+5)*z
            r2 = r+15*z*(1-u)
            line(p,x+r*cos(a),y+r*sin(a),x+r2*cos(a),y+r2*sin(a),shade(ICE if i%4 else GOLD,charge*u),2.2)
        flare(p,x,y,(20+26*interval(t,3.7,FIRE))*z,WHITE,charge)
    on = interval(t,FIRE-.02,FIRE+.07)*interval(t,CEASE+.2,CEASE)
    if not on:
        return
    x,y,dx,dy,length = aim(s,t)
    grow = interval(t,FIRE-.02,FIRE+.16)
    length *= grow
    w = 25*z*on*(1+.07*sin(t*61)+.05*sin(t*97))
    p.save()
    p.translate(x,y)
    p.rotate(degrees(atan2(dy,dx)))
    p.setPen(Qt.NoPen)
    for half,colour,a in ((w*1.9,'#1f8bff',.34),(w*1.05,'#5fdcff',.72),(w*.55,WHITE,1.)):
        band = QLinearGradient(0,-half,0,half)
        for stop,k in ((0,0),(.3,.62),(.5,1),(.7,.62),(1,0)):
            band.setColorAt(stop,shade(colour,a*k*on))
        p.setBrush(band)
        shape = QPainterPath(QPointF(0,-half*.45))
        shape.quadTo(26*z,-half,70*z,-half)
        shape.lineTo(length,-half)
        shape.lineTo(length,half)
        shape.lineTo(70*z,half)
        shape.quadTo(26*z,half,0,half*.45)
        p.drawPath(shape)
    # Rings race along the beam.
    for i in range(7):
        q = (t*1.9+i/7)%1
        c = shade(WHITE,.75*on*(1-q)*interval(q,0,.08))
        p.setPen(QPen(c,2.2))
        p.setBrush(Qt.NoBrush)
        p.drawEllipse(QPointF(q*length,0),w*.32,w*(1.05+.35*q))
    p.setPen(Qt.NoPen)
    p.restore()
    flare(p,x,y,(44+5*sin(t*53))*z,WHITE,on)
    # The tip glows from the first moment, so the beam never ends in a cut.
    ex,ey = x+dx*length,y+dy*length
    flare(p,ex,ey,(70+35*grow)*z,WHITE,on*(1-interval(grow,.8,1)))
    if grow > .95:
        flare(p,ex,ey,(105+12*sin(t*43))*z,'#7fe6ff',on)
        flare(p,ex,ey,46*z,WHITE,on)
        for i in range(18):
            u = (t*2.1+i*.391)%1
            a = pi*(.5+.9*(abs(sin(i*7.7))-.5)*2*.5)
            r = (20+170*u)*z
            qx = ex-(1 if dx > 0 else -1)*r*sin(a)
            qy = ey+r*cos(a)*1.1+70*u*u*z
            line(p,qx,qy,qx+(1 if dx > 0 else -1)*9*z*sin(a),qy-9*z*cos(a),
                 shade(GOLD if i%2 else WHITE,on*(1-u)),2.4)


def flyby_region(s, t):
    z = s.size
    if .3 < t < LAP+.37:
        old = None
        for i in range(0,17,2):
            q = lap(s,max(.3,t-i*.02))
            if old:
                yield QRectF(QPointF(*old),QPointF(*q[:2])).normalized().adjusted(-17*z,-17*z,17*z,17*z)
            old = q[:2]
    age = t-LAND
    if 0 < age < 1.05:
        x = s.extra['land']
        m = s.wide*.09
        yield QRectF(s.stage.left,s.surface-m,s.wide,m+4)
        yield QRectF(x-420*z/1.9,s.surface-215*z/1.9,840*z/1.9,217*z/1.9)
    if 3.68 < t < CEASE+.52:
        x,y = s.world(s.chest())
        yield QRectF(x-122*z,y-122*z,244*z,244*z)
    if FIRE-.03 < t < CEASE+.22:
        x,y,dx,dy,length = aim(s,t)
        m = 60*z
        for i in range(8):
            a,b = (QPointF(x+dx*length*k/8,y+dy*length*k/8) for k in (i,i+1))
            yield QRectF(a,b).normalized().adjusted(-8,-m,8,m)
        # The glowing tip on its way, then the place where the beam meets the edge.
        far = length*interval(t,FIRE-.02,FIRE+.16)
        ex,ey = x+dx*far,y+dy*far
        yield QRectF(ex-200*z,ey-215*z,400*z,480*z)


# HUD: he scans the display and his instruments open around him, with real readings.
def readings(hub):
    """Only what Drift measures on this computer, and only for features that are switched on."""
    o = getattr(hub,'o',{})
    rows = [('clock','',None)]
    # The reason for the scan comes first.
    ask = next((s for s in getattr(getattr(hub,'relay',None),'items',()) if getattr(s,'kind','')=='ask'),None)
    if ask:
        rows.append((ask.source,'Needs you',None))
    meet = getattr(getattr(hub,'handy',None),'meet',None)
    event = meet.next(timed=1800) if meet else None
    if event:
        # The title stays private, because a display may be shared in a call.
        wait = int(-(-(event['start']-time.time())//60))
        rows.append(('Meeting',f'In {wait} min' if wait>0 else 'Now',None))
    load = getattr(hub,'load',None) or (0,0)
    # Memory is never really at zero. Until the first sample there is nothing to show.
    if o.get('system') and load[1]:
        rows += [('Processor',f'{load[0]:.0f}%',load[0]/100),('Memory',f'{load[1]:.0f}%',load[1]/100)]
    battery = getattr(hub,'battery',None)
    if o.get('power') and battery:
        rows.append(('Charging' if battery.power_plugged else 'Battery',f'{battery.percent:.0f}%',battery.percent/100))
    timer = getattr(hub,'timer',None)
    if timer and getattr(timer,'until',None):
        rows.append(('timer','',None))
    studio = getattr(hub,'studio',None)
    song = studio.song() if studio and o.get('media') else {}
    if song.get('playing') and song.get('title'):
        rows.append(('Now playing',str(song['title']),None))
    return rows


def hud_place(s):
    # Every number below is for a 1080 pixel display.
    z = clamp(min(s.wide/1250,s.high/900),.24,1.35)
    return s.mid,s.high*.47,z


def hud(s, t):
    x,y,z = hud_place(s)
    size = max(1.,min(s.full,1.3))
    approach(s,t,.95,(x,y),size)
    s.bob = 3.5*sin(t*2.4)*interval(t,.7,1.2)
    s.thrust = max(s.thrust if t < .95 else 0,.46)
    open_ = window(t,.8,1.25,5.6,6.1)
    sweep = window(t,1.7,2.1,5.2,5.6)
    s.right = blend((15,22,26),(62,104+7*sin(t*2.2),112),open_)
    s.left = blend((-15,-22,-26),(-62,-104+7*sin(t*2.2+1),-112),open_)
    s.fingers = [open_*(.35+.4*sin(7*t-j*.8)) for j in range(5)]
    s.yaw = .62*sweep*sin((t-1.7)*1.55)
    s.nod = 6*sweep*sin(t*1.3)
    s.light = .55*open_


def hud_open(t):
    return window(t,.95,1.45,5.5,6.0)


def panels(s, t):
    """Rectangles for the readings, alternating between both sides."""
    x,y,z = hud_place(s)
    rows = s.extra['rows']
    columns = {1:rows[1::2],-1:rows[0::2]}
    w,h,gap = 268*z,92*z,18*z
    for side,items in columns.items():
        total = len(items)*h+(len(items)-1)*gap
        for i,row in enumerate(items):
            n = i*2+(side == 1)
            k = window(t,1.3+.13*n,1.72+.13*n,5.3+.05*n,5.62+.05*n)
            left = x+side*(192*z+26*z*k)-(w if side < 0 else 0)
            yield side,row,k,QRectF(left,y-total/2+i*(h+gap),w,h),z


def hud_behind(p, s, t):
    x,y,z = hud_place(s)
    k = hud_open(t)
    if k:
        r = 152*z*(.55+.45*k)
        disc = QRadialGradient(x,y,r*1.12)
        for stop,a in ((0,.10),(.72,.30),(.94,.46),(1,0)):
            disc.setColorAt(stop,shade('#04121f',a*k))
        p.setPen(Qt.NoPen)
        p.setBrush(disc)
        p.drawEllipse(QPointF(x,y),r*1.12,r*1.12)
        ring(p,x,y,r,shade(ICE,.9*k),2*z+.4)
        ring(p,x,y,r*.93,shade(ICE,.45*k),1,t*24,300)
        for turn,length in ((t*46,64),(t*46+180,64),(-t*30+80,34),(-t*30+260,34)):
            ring(p,x,y,r*1.055,shade(WHITE,.85*k),5*z,turn,length)
        for i in range(60):
            a = i*pi/30
            inner = r*(.955 if i%5 else .925)
            line(p,x+inner*cos(a),y+inner*sin(a),x+r*.985*cos(a),y+r*.985*sin(a),shade(ICE,(.35 if i%5 else .9)*k),1.2)
    corners(p,s,t)
    # One pass of light over the whole display.
    u = (t-1.05)/1.25
    if 0 < u < 1:
        e = smooth(u)
        w = 170*z
        at = lerp(s.stage.left-10,s.stage.right+w,e)
        light = QLinearGradient(at-w,0,at,0)
        light.setColorAt(0,shade(ICE,0))
        light.setColorAt(1,shade(ICE,.30))
        p.setPen(Qt.NoPen)
        p.setBrush(light)
        p.drawRect(QRectF(at-w,0,w,s.high))
        p.setBrush(shade(WHITE,.85))
        p.drawRect(QRectF(at-1.2,0,2.4,s.high))


def corners(p, s, t):
    k = window(t,1.0,1.4,5.5,5.95)
    if not k:
        return
    _,_,z = hud_place(s)
    m = 26*z+34*z*(1-k)
    n = 74*z
    p.setPen(QPen(shade(ICE,.9*k),3*z+.5))
    for sx in (0,1):
        for sy in (0,1):
            x = s.stage.right-m if sx else s.stage.left+m
            y = s.high-m if sy else m
            dx,dy = (-n if sx else n),(-n if sy else n)
            p.drawLine(QPointF(x,y),QPointF(x+dx,y))
            p.drawLine(QPointF(x,y),QPointF(x,y+dy))


def hud_paint(p, s, t):
    from art import font
    from core import clocktext
    hub = s.stage.h
    x,y,z = hud_place(s)
    for side,(name,value,part),k,r,_ in panels(s,t):
        if k <= .01:
            continue
        if name == 'clock':
            name,value = time.strftime('%A %d %B'),clocktext(hub.o)
        elif name == 'timer':
            left = max(0,int(hub.timer.until-time.time())) if hub.timer.until else 0
            name,value = 'Timer',f'{left//60}:{left%60:02}'
        p.save()
        p.setOpacity(p.opacity()*k)
        edge = r.left() if side > 0 else r.right()
        line(p,x+side*156*z,y+(r.center().y()-y)*.55,edge-side*4*z,r.center().y(),shade(ICE,.6),1.4)
        p.setPen(QPen(shade(ICE,.55),1.2))
        p.setBrush(shade('#04121f',.80))
        p.drawRoundedRect(r,9*z,9*z)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(ICE))
        p.drawRect(QRectF(edge-(0 if side > 0 else 4*z),r.top()+14*z,4*z,r.height()-28*z))
        inside = r.adjusted(20*z,11*z,-18*z,-11*z)
        p.setFont(font(max(5,round(14*z)),True))
        p.setPen(shade(ICE,.95))
        p.drawText(inside,Qt.AlignLeft|Qt.AlignTop,name)
        f = font(max(6,round((21 if part is None and len(value) > 9 else 34)*z)),True)
        p.setFont(f)
        p.setPen(QColor(WHITE))
        text = p.fontMetrics().elidedText(value,Qt.ElideRight,int(inside.width()))
        p.drawText(inside.adjusted(0,16*z,0,0),Qt.AlignLeft|Qt.AlignVCenter,text)
        if part is not None:
            bar = QRectF(inside.left()+98*z,inside.center().y()+7*z,inside.width()-98*z,8*z)
            p.setPen(Qt.NoPen)
            p.setBrush(shade(ICE,.2))
            p.drawRoundedRect(bar,4*z,4*z)
            fill = clamp(part)*interval(t,1.7,2.6)
            low = name == 'Battery' and part <= .2 or name in ('Processor','Memory') and part >= .85
            p.setBrush(QColor(GOLD if low else ICE))
            if fill > .01:
                p.drawRoundedRect(QRectF(bar.left(),bar.top(),max(bar.height(),bar.width()*fill),bar.height()),4*z,4*z)
        p.restore()
    u = (t-5.85)/.6
    if 0 < u < 1:
        q = s.world(s.chest())
        flare(p,*q,38*s.size*(1-u),WHITE,.8*(1-u))


def hud_region(s, t):
    x,y,z = hud_place(s)
    if .9 < t < 6.05:
        r = 176*z
        yield QRectF(x-r,y-r,2*r,2*r)
    # The panels stand still between opening and closing. Then only a changing second needs them again.
    still = 2.75 < t < 5.25
    second = int(time.time())
    if not still or second != s.extra.get('second'):
        for side,_,k,r,_ in panels(s,t):
            yield r.adjusted(-60*z,-40*z,60*z,40*z)
    s.extra['second'] = second
    if .98 < t < 1.5 or 5.45 < t < 6.05:
        n = 140*z
        for cx in (s.stage.left,s.stage.right-n):
            for cy in (0,s.high-n):
                yield QRectF(cx,cy,n,n)
    u = (t-1.05)/1.25
    if -.05 < u < 1.05:
        w = 170*z
        at = lerp(s.stage.left-10,s.stage.right+w,smooth(u))
        yield QRectF(at-w-3,0,w+8,s.high)
    if 5.8 < t < 6.5:
        q = s.world(s.chest())
        r = 72*s.size
        yield QRectF(q[0]-r,q[1]-r,2*r,2*r)


REGIONS = dict(suit_up=suit_up_region,flyby=flyby_region,hud=hud_region)
