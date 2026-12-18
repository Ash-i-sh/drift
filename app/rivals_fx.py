"""Choreography for three encounters. Times are relative to the cook's first kick."""
from math import cos, pi, radians, sin

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QPainter, QPainterPath, QPen

from crew_fx import _jump, _pose, _ramp, _steps, _sweat
from motion import clamp, lerp
from suit_fx import burst, flare, line, ring
from suit_views import disk, metal, panel
from treasure_fx import _gleam


def _walk(p, zoro, a, b, u):
    stride = abs(b-a)*u/(24*zoro.unit)
    _pose(p,zoro,13+int(stride*8)%8,lerp(a,b,u),-1.4*sin(2*pi*stride)**2,1 if b>a else -1)


def _contact(actor, frame, target, tilt=0., side=-1):
    """Solve for the feet from the actual attack pose's blade or fist point."""
    point = actor.parts.point(f'frame-{frame:02}', 'carry')
    if not point:
        return target[0]-side*54, target[1]+40
    dx,dy = point[0]*actor.unit*side, (point[1]-10)*actor.unit
    a = radians(tilt)
    return target[0]-dx*cos(a)+dy*sin(a), target[1]-dx*sin(a)-dy*cos(a)


def _temper(p, x, y, age):
    """Four curling red veins, then a small puff of steam."""
    if not 0 < age < .87:
        return
    p.save()
    p.translate(x, y-6*age)
    p.rotate(-19+6*sin(30*age))
    k = min(_ramp(age,0,.11),1-_ramp(age,.49,.64))*(1+.14*sin(18*age))
    if k > .01:
        p.save()
        p.scale(k,k)
        mark = QPainterPath(QPointF(1.6,-7))
        mark.quadTo(1,-1,7,-1.6)
        p.setBrush(Qt.NoBrush)
        for _ in range(4):
            for col,w in (('#661b21',4.5),('#ff5751',3.),('#ffb092',.85)):
                p.setPen(QPen(QColor(col),w,Qt.SolidLine,Qt.RoundCap))
                p.drawPath(mark)
            p.rotate(90)
        p.restore()
    if age>.48:
        u = (age-.48)/.39
        p.setOpacity(p.opacity()*sin(pi*u)*.76)
        for i in (-1,0,1):
            disk(p,(7*i*u,-14*u+3*abs(i)),4*u,5*u,QColor('#fff9ee'))
    p.restore()


def _strike(p, at, age, angle, big=False):
    """A short white core, a tapering edge, then a separate shower of sparks."""
    if not -.085 < age < .56:
        return
    p.save()
    p.translate(*at)
    p.rotate(angle)
    if big:
        p.scale(1.47,1.47)
    if age < .13:
        u = (age+.085)/.215
        p.save()
        p.setOpacity(p.opacity()*sin(pi*u))
        p.scale(.36+u,.55+u)
        panel(p,QColor('#9b32ffc1'),(67,-18),(31,7,-35,12,-64,-6),
              (-20,4,23,1,67,-18),edge=None)
        panel(p,QColor('#e9ffff'),(67,-18),(20,4,-30,9,-64,-6),
              (-23,6,17,3,67,-18),edge=None)
        p.restore()
    if age >= 0:
        burst(p,0,0,age,'#64f7cd',41,12,.39)
        burst(p,0,0,age,'#ffbe59',53,15,.54)
        if age < .24:
            u = age/.24
            p.save()
            p.setOpacity(p.opacity()*(1-u)**1.5)
            p.scale(.55,1)
            ring(p,0,0,10+36*u,'#c6fbff',2.8)
            ring(p,0,0,7+35*u,'#23d9ff',1.2)
            p.restore()
        if age < .14:
            pulse = 1-age/.14
            flare(p,0,0,33*pulse,'#fff9cc')
            for i in range(10):
                p.rotate(36)
                r = (24 if i%2 else 14)*pulse
                panel(p,QColor('#fffce4'),(0,-2),(r,0),(0,2),edge=None)
        for i in range(6):
            v = (age-.047*i)/.24
            if 0<v<1:
                d = 15+22*v
                _gleam(p,d*cos(i*2.4),d*sin(i*2.4),3.5*sin(pi*v))
    p.restore()


def _duel(p, zoro, t, tip, argument):
    """The swordsman alternates a thrust, a rising cut and a final guard."""
    blows = ((0.,30,0.), (1.24,39,0.)) if argument else ((0.,30,-8.),(.65,31,8.),(1.2,30,-8.))
    target = (68,-76) if argument else (47,-47)
    stop = 138 if argument else 110
    end = 4.2 if argument else 3.5
    start = -2.7 if argument else -2.8
    p.save()
    p.setOpacity(p.opacity()*_ramp(t,start,start+.21)*(1-_ramp(t,end-.28,end)))
    if t < -1.94:
        _walk(p,zoro,180,stop,_ramp(t,start,-1.94))
    elif t < -.61:
        frame = 2 if t < -1.64 else 45 if t < -1.09 else 46 if t < -.81 else 34
        _pose(p,zoro,frame,stop+1.2*sin(t*60),-2*_jump(t,-1.1,-.81))
        _temper(p,stop+17,-80,t+1.57)
    elif t < -.23:
        _pose(p,zoro,25 if t<-.44 else 26 if t<-.33 else 27,stop)
    elif t < blows[-1][0]+.39:
        i = min(range(len(blows)),key=lambda j:abs(t-blows[j][0]))
        beat,frame,tilt = blows[i]
        d = t-beat
        # Only lock on a contact frame. Other poses can have unrelated anchors.
        at = tip if tip and 0 <= d < .085 else target
        tx,ty = _contact(zoro,frame,at,tilt)
        if -.075 <= d < .125:
            pre = 1-_ramp(d,-.075,0)
            _pose(p,zoro,frame,tx+15*pre,ty+3*pre,-1,tilt)
        elif d < -.075:
            spring = _ramp(d,-.23,-.075)
            _pose(p,zoro,27 if d<-.19 else 28 if d<-.13 else 29,
                  lerp(stop+11,tx+15,spring),ty*spring)
        else:
            recoil = _ramp(d,.125,.32)
            _pose(p,zoro,32 if d<.245 else 10 if d<.31 else 27,
                  lerp(tx,stop+11,recoil),ty*(1-recoil)-10*_jump(d,.125,.32))
    elif t < end-.76:
        after = t-blows[-1][0]
        frame = 41 if after<.58 else 42 if after<.79 else 4 if argument else 2
        _pose(p,zoro,frame,stop+11)
        if argument:
            _sweat(p,stop+25,-65,after-.89)
        else:
            _temper(p,stop+28,-78,after-.79)
    else:
        if t < end-.6:
            _pose(p,zoro,21 if t<end-.68 else 1,stop+11,side=1)
        else:
            _walk(p,zoro,stop+11,180,_ramp(t,end-.6,end))
    p.restore()


def _snack(p, luffy, t):
    """Keep the seated legs planted, with a separate upper-body bite cycle."""
    p.save()
    p.setOpacity(p.opacity()*_ramp(t,-2.7,-2.41)*(1-_ramp(t,3.85,4.2)))
    if t < -2.19:
        _pose(p,luffy,9 if t< -2.32 else 10,68,-81*(1-_ramp(t,-2.7,-2.32)))
    elif t < 3.49:
        duck = 0.
        for strike in (0.,1.24):
            duck += _ramp(t,strike-.24,strike-.04)*(1-_ramp(t,strike+.16,strike+.45))
        cycle = (t+2.19)%.81
        n = 33 if cycle<.21 else 34 if cycle<.34 else 35 if cycle<.5 else 36
        if t>2.37:
            n = 37 if t<2.71 else 38 if t<3.05 else 39
        p.save()
        p.translate(68,0)
        p.save()
        p.setClipRect(QRectF(-40,-85,80,75),Qt.IntersectClip)
        p.translate(0,-15+3*duck)
        p.rotate(21*duck)
        _pose(p,luffy,n,-.5,27+.45*sin(16*t))
        p.restore()
        # Trace the two rolled cuffs from the seated pose, hiding the original
        # hands while the roast and his shoulders move independently.
        knees = QPainterPath(QPointF(-32,-21))
        knees.lineTo(-12,-21)
        knees.cubicTo(-4,-17,-7,-11.5,0,-11.5)
        knees.cubicTo(6,-11.5,5,-18,10,-21)
        knees.lineTo(32,-21)
        knees.lineTo(32,1)
        knees.lineTo(-32,1)
        knees.closeSubpath()
        p.setClipPath(knees,Qt.IntersectClip)
        _pose(p,luffy,40,0)
        p.restore()
        if t<2.37 and cycle>.38:
            burst(p,56+10*duck,-30+5*duck,cycle-.38,'#ffbc44',11,5,.34)
        if 2.7<t<3.18:
            _gleam(p,54,-29,4*sin((t-2.7)*pi/.48))
    else:
        _pose(p,luffy,7 if t<3.82 else 31,68,-19*_jump(t,3.78,4.2))
    p.restore()


def _mine(p,t):
    """A spinning steel casing around a tracking eye. Break it into its own fins."""
    enter = _ramp(t,-3.,-.84)
    x = 170-98*enter+3*_jump(t,-.44,-.2)
    y = -146+83*enter+4*_jump(t,-.44,-.2)+3*sin(8*t)*(1-enter)
    p.save()
    p.translate(x,y)
    p.setOpacity(p.opacity()*_ramp(t,-3,-2.73)*(1-_ramp(t,.52,.91)))
    if t < -.84:
        # Twin exhaust jets swing into line behind the incoming mine.
        p.save()
        p.rotate(-39.)
        p.setOpacity(p.opacity()*(1-_ramp(t,-1.37,-.84)))
        for j in (-1,1):
            reach = 39+4*sin(43*t+j)
            flare(p,18,7*j,13,'#ff7f2d',.88)
            panel(p,QColor('#e7ff7b28'),(13,7*j-4),(reach,7*j),(13,7*j+4),edge=None)
            panel(p,QColor('#ffeda4'),(14,7*j-2),(reach-10,7*j),(14,7*j+2),edge=None)
        p.restore()
    p.rotate(82*t)
    shell = metal((-5,-7),24,('#d6edf8','#68889b','#354960','#121625'))
    if t < 0:
        flare(p,0,0,33,'#ea4975',.55)
        disk(p,(0,0),17,17,shell,'#0f192d')
        ring(p,0,0,15,'#b4c7dd',.8)
    for i in range(8):
        p.save()
        p.rotate(i*45.)
        u = clamp(t/.9)
        distance = (1-(1-u)**3)*(61+26*sin(17*i))
        p.translate(2*sin(i)*distance*.1,-15-distance)
        p.rotate((-1 if i%2 else 1)*u*519)
        panel(p,QColor('#93aec5'),(-4,1),(-2,-5),(0,-10),(3,-5),(4,1),
              edge='#152138',width=.94)
        panel(p,QColor('#35415b'),(0,-9),(3,-5),(4,1),(0,1),edge=None)
        line(p,-2,-3,2,-3,'#ffbb65',1.4)
        disk(p,(0,0),1.55,1.55,QColor('#0c1e31'))
        if t>=0:
            flare(p,0,0,9*(1-u),'#50dfff')
        p.restore()
    if t < 0:
        disk(p,(0,0),11,11,QColor('#171c2c'),'#83a2b9')
        ring(p,0,0,9.6,'#ef5260',1.5,-53,263)
        ring(p,0,0,8.,'#ffca83',.75,40,100)
        flare(p,0,0,14,'#ff1140',.85)
        disk(p,(1,-1),5+.7*sin(15*t),5,QColor('#ffad6b'),'#ec2630')
        disk(p,(-.5,-2),2.4,2.4,QColor('#fffbe6'))
        if t>=-.44:
            line(p,-2,-17,-1,-9,'#fff2a4',1.35)
            line(p,-1,-9,3,-13,'#fff2a4',1.35)
        if t>=-.18:
            line(p,-14,9,14,-9,'#caffdc',2.1)
    p.restore()


def _captain(p,luffy,t):
    """Leap, drive the stretched fist down, recoil and land on the left."""
    p.save()
    p.setOpacity(p.opacity()*_ramp(t,-2.56,-2.35)*(1-_ramp(t,2.93,3.49)))
    if t < -1.71:
        _steps(p,luffy,-79,-56,_ramp(t,-2.56,-1.71))
    elif t < -1.33:
        _pose(p,luffy,13,-56,side=1)
    elif t < -.34:
        # The fist reaches the top of the mine, above both other teammates.
        tx,ty = _contact(luffy,28,(72,-78),60.,1)
        u = _ramp(t,-1.33,-.50)
        x = lerp(-56,tx,u)
        y = lerp(0,ty,u)-38*_jump(t,-1.33,-.50)
        frame = (31 if t<-.93 else 24 if t<-.68 else 26 if t<-.57 else
                 27 if t<-.46 else 28)
        _pose(p,luffy,frame,x,y,1,60*_ramp(t,-.91,-.52))
    elif t<.59:
        u = (t+.34)/.93
        tx,ty = _contact(luffy,28,(72,-78),60.,1)
        _pose(p,luffy,27 if u<.08 else 29 if u<.29 else 9,
              lerp(tx,-61,sin(u*pi/2)),lerp(ty,0,u*u),1,60*(1-_ramp(u,0,.43)))
    elif t<2.72:
        frame = 10 if t<.84 else 13 if t<1.07 else 31 if t<1.70 else 7 if t<2.48 else 21
        _pose(p,luffy,frame,-61,-13*_jump(t,1.06,1.56),1)
    else:
        _steps(p,luffy,-61,-81,_ramp(t,2.72,3.5))
    p.restore()


def _swordsman(p,zoro,t):
    p.save()
    p.setOpacity(p.opacity()*_ramp(t,-2.93,-2.66)*(1-_ramp(t,3.43,3.87)))
    if t < -1.82:
        _walk(p,zoro,181,146,_ramp(t,-2.93,-1.82))
    elif t < -.47:
        frame = 34 if t<-1.54 else 25 if t<-1.21 else 26 if t<-.85 else 27
        _pose(p,zoro,frame,146)
    elif t < -.04:
        tx,ty = _contact(zoro,30,(79,-63))
        u = _ramp(t,-.47,-.18)
        _pose(p,zoro,28 if t<-.36 else 29 if t<-.25 else 30,
              lerp(151,tx,u),ty*u-6*_jump(t,-.47,-.18))
    elif t < .56:
        _pose(p,zoro,31 if t<.27 else 32,140+8*_ramp(t,-.04,.56),-10*_jump(t,-.12,.41))
    elif t < 2.95:
        frame = 25 if t<.94 else 41 if t<1.36 else 42 if t<1.84 else 2 if t<2.75 else 21
        _pose(p,zoro,frame,148)
    else:
        _walk(p,zoro,148,182,_ramp(t,2.95,3.88))
    p.restore()


def _finish(p,t):
    if not 0 <= t < 1.28:
        return
    p.save()
    p.translate(72,-63)
    u = clamp(t/.78)
    for i in range(12):
        angle = 2*pi*i/12+.46*u
        r = 14+(52+14*sin(i*7))*(1-(1-u)**3)
        x,y = r*cos(angle),r*sin(angle)-14*u*u
        if u < 1.:
            # Tapered plasma streaks fan out behind the metal fragments.
            p.save()
            p.translate(x,y)
            p.rotate(angle*180/pi)
            p.scale(1-u,1-u)
            p.setOpacity(p.opacity()*(1-u))
            flare(p,0,0,19,'#28a7fe',.89)
            tail = 21+9*sin(i*31)
            panel(p,QColor('#6122c8ff'),(8,0),(-tail,-7),(0,-.8),(-tail,4),edge=None)
            panel(p,QColor('#efffff'),(7,0),(-4,-2),(-tail,0),(-3,1),edge=None)
            p.restore()
        v = (t-.38-.025*i)/.61
        if 0<v<1:
            _gleam(p,x,y-22*v,4*sin(pi*v))
    if t<.4:
        p.setOpacity(p.opacity()*(1-t/.4)**2)
        flare(p,0,0,61,'#39c7ff')
        ring(p,0,0,20+99*t,'#9afaff',1.6)
        ring(p,0,0,23+108*t,'#f9ffff',1.3)
        for i in range(18):
            p.rotate(20)
            r = 63+17*sin(i*13)
            panel(p,QColor('#c2efff'),(r,0),(29,-1.2),(21,0),(32,1.2),edge=None)
    p.restore()


def draw(p,kind,t,behind,x,y,tip,luffy,zoro):
    """Two passes around the cook. Keep all motion within the stage's dirty area."""
    if isinstance(tip,QPointF):
        tip = tip.x(),tip.y()
    if not getattr(luffy,'parts',None):
        luffy = None
    if not getattr(zoro,'parts',None):
        zoro = None
    p.save()
    try:
        p.setRenderHints(QPainter.Antialiasing | QPainter.SmoothPixmapTransform)
        p.setClipRect(QRectF(-103,-189,313,191),Qt.IntersectClip)
        if kind == 'trio':
            if behind:
                _mine(p,t)
                if zoro:
                    _swordsman(p,zoro,t)
                if luffy:
                    _captain(p,luffy,t)
            else:
                if luffy:
                    _strike(p,(72,-78),t+.44,57)
                if zoro:
                    _strike(p,(79,-63),t+.18,-26)
                _strike(p,(72,-63),t,29,True)
                _finish(p,t)
        elif kind in ('rivals','argument'):
            argument = kind=='argument'
            if behind:
                if zoro:
                    _duel(p,zoro,t,tip,argument)
                if argument and luffy:
                    _snack(p,luffy,t)
            else:
                _temper(p,x-17,y-82,t+1.32)
                if argument:
                    _sweat(p,x-23,y-71,t-2.23)
                else:
                    _temper(p,x-17,y-82,t-1.99)
                target = (68,-76) if argument else (47,-47)
                for i,beat in enumerate((0,1.24) if argument else (0,.65,1.20)):
                    _strike(p,tip if tip and 0<=t-beat<.085 else target,t-beat,36 if i%2 else -31)
    finally:
        p.restore()
