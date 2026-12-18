"""Sea adventures. Time is relative to contact, positive x points away from the hero."""
from math import cos, exp, pi, sin

from PySide6.QtCore import Qt, QPointF, QRectF
from PySide6.QtGui import QColor, QLinearGradient, QPainter, QPainterPath, QPen, QTransform

from motion import clamp, smooth
from suit_fx import flare, line, ring
from suit_views import disk, metal, panel


def _spark(p, x, y, r):
    panel(p, QColor('#fffbe1'), (x, y-r), (x+.2*r, y-.2*r), (x+.76*r, y),
          (x+.2*r, y+.2*r), (x, y+r), (x-.2*r, y+.2*r), (x-.76*r, y),
          (x-.2*r, y-.2*r), edge=None)


def _hit(p, t, strength=1.):
    """A spray of short, tapered streaks directed away from the contact surface."""
    if not 0 <= t < .2:
        return
    p.save()
    u = t / .2
    p.scale(strength, strength)
    p.setOpacity(p.opacity() * (1-u*u))
    if u < .36:
        flare(p, 3, 0, 14, '#ffaf21', .92)
        _spark(p, 2, 0, 14*(1-u))
    for i in range(9):
        angle = (i-4) * .39
        x, y = cos(angle), sin(angle)
        r = (17 + 7*cos(i*21)) * (1-(1-u)**3)
        tail = r*u*u
        line(p, x*tail, y*tail, x*r, y*r, '#ff871f', 2.1-u)
        line(p, x*tail, y*tail, x*r, y*r, '#fff9bf', 1.15-u)
    p.restore()


def _firework(p, x, y, r, u, color, n):
    if not 0 <= u < 1:
        return
    p.save()
    p.translate(x, y)
    flare(p, 0, 0, r*.72, color, .94*(1-4*u))
    # Golden willow trails curve down as the stars cool, with staggered burn times.
    alpha = p.opacity()
    for i in range(n):
        a = i*2*pi/n + .08*sin(i*7)
        length = r*(.76+.23*sin(i*17.77))
        dx, dy = length*cos(a), length*sin(a)
        tint = '#ffd166' if i%4 == 1 else color
        p.setOpacity(alpha*clamp((1-u)*3-.6*sin(i*43)**2))
        x0, y0 = 0., 0.
        for j in range(4):
            age = max(0., u-(3-j)*.059)
            reach = 1-exp(-4.5*age)
            x1, y1 = dx*reach, dy*reach+r*.56*age*age
            if j:
                line(p, x0, y0, x1, y1, tint, .23+j*.46)
            x0, y0 = x1, y1
        if i%3 == 0:
            _spark(p, x0, y0, 2.3+.8*sin(28*u+i))
        else:
            disk(p, (x0, y0), .77, .77, QColor('#fffad6'))
    if u < .54:
        # The shorter inner stars burn white, then go out before the outer ones.
        p.setOpacity(alpha * clamp((.54-u)*4))
        for i in range(n//2):
            angle = i*4*pi/n + .1
            reach = r*.4*(1-exp(-5*u))
            _spark(p, reach*cos(angle), reach*sin(angle)+r*.26*u*u, 1.5+sin(i+u*31))
    p.restore()


def _flight(t):
    if t < 0:
        return 8-97.6*t, 6*t-13.12*t*t
    if t < .08:
        return 8-3*sin(pi*t/.08), 0.
    # The rebound is much steeper than the incoming shot.
    u = (t-.08)/.82
    return 8+90*u+22*u*(1-u), -95*u-94*u*(1-u)


def _cannonball(p, t):
    x, y = _flight(t)
    p.save()
    alpha = p.opacity()
    for j in range(7, 0, -1):
        when = t-j*.021
        if when < -1.25 or (t > 0 and when < .08):
            continue
        px, py = _flight(when)
        p.setOpacity(alpha * (8-j) * .08)
        disk(p, (px, py), 7-j*.73, 7-j*.73, QColor('#ffc651' if t>0 else '#daedf4'))
    p.setOpacity(alpha)
    p.translate(x, y)
    dent = sin(pi*t/.08) if 0 < t < .08 else 0.
    p.scale(1-.37*dent, 1+.28*dent)
    # The wick drags behind the projectile and swings over as it rebounds.
    p.rotate(32-109*smooth(t/.36)+7*sin(t*13))
    line(p, 0, -7, 2, -12, '#432b24', 2.8)
    line(p, 0, -7, 2, -12, '#ffbf54', 1.4)
    panel(p, QColor('#c48a3a'), (-3.2,-6), (-2.6,-9), (2.6,-9), (3.2,-6),
          edge='#492d25')
    line(p,-2.1,-8.5, .3,-8.5, '#ffed96', 1)
    flare(p, 2,-12, 8, '#ff690d')
    for i in range(5):
        u = (13*t+i/5)%1
        a = i*2.4+t*11
        line(p,2+3*u*cos(a),-12+3*u*sin(a), 2+7*u*cos(a),-12+7*u*sin(a),
             '#ffdc46' if i%2 else '#ff7620', 1.15-.8*u)
    _spark(p, 2,-12, 3+sin(42*t))
    p.restore()
    # Keep the polished metal's reflected light fixed while the shell turns.
    p.save()
    p.translate(x, y)
    p.scale(1-.37*dent, 1+.28*dent)
    iron = metal((-3.1,-4.4), 13.2, ('#d2e8f4','#687f99','#29354d','#10111f','#637893'))
    disk(p, (0,0), 8,8, iron, '#1a192c')
    ring(p, 0,0, 6.8, '#e0faff', .85, 90, 52)
    ring(p, 0,0, 7.2, '#ffa53f', .75, 277, 40)
    disk(p, (-2.9,-4.1), 1.45,.93, QColor('#ffffff'))
    p.restore()


def balloon(p, t):
    """Catch the incoming shell, deflect it and pop it into a three-part salute."""
    if not -1.25 <= t < 1.9:
        return
    p.save()
    p.setRenderHint(QPainter.Antialiasing)
    p.setOpacity(p.opacity()*smooth((t+1.25)/.1))
    if t < .90:
        _cannonball(p, t)
        if 0 <= t < .2:
            p.setClipRect(QRectF(0, -26, 30, 52), Qt.IntersectClip)
        _hit(p, t)
    else:
        _firework(p, 98,-95, 48, t-.90, '#ffb739', 28)
        _firework(p, 55,-69, 29, (t-1.09)/.81, '#5af6ff', 15)
        _firework(p, 125,-57, 26, (t-1.22)/.68, '#ff5475', 15)
    p.restore()


def _chute(p, x, y, bob, release, barrel):
    """Parachute stays attached through the quick jabs, then lifts away."""
    if release >= .56:
        return
    p.save()
    p.setOpacity(p.opacity()*(1-smooth((release-.28)/.28)))
    canopy = QTransform().translate(x, y-39).rotate(7*bob)
    p.setWorldTransform(canopy, True)
    local = canopy.inverted()[0]
    for i in (-1, 1):
        # Hook the cords to the actual barrel rim through every recoil and tilt.
        end = local.map(barrel.map(QPointF(i*9.,-14.)))
        end += (QPointF(i*(10+release*7),26+2*bob)-end)*smooth(release/.1)
        for tip in (19, 6):
            line(p, i*tip, 0, end.x(),end.y(), '#564143', 1.35)
            line(p, i*tip, 0, end.x(),end.y(), '#ffe5ab', .78)
    for i in (1,-1):
        p.save()
        p.scale(i, 1)
        panel(p, metal((5,-16),21,('#ffb492','#e94731','#9a151e')),
              (0,-16), (14,-16,20,-8,20,1), (16,-3,12,1), (7,-5,0,-16),
              edge='#812536')
        panel(p, metal((3,-10),18,('#ffffed','#ffebc1','#d79459')),
              (0,-16), (10,-14,12,-5,12,1), (8,-3,4,1), (1,-1,0,-16),
              edge='#af6742',width=.5)
        p.restore()
    panel(p,metal((-1,-12),16,('#ff8551','#e32b28','#8c0e25')),
          (0,-16), (4,-11,4,1), (0,-2,-4,1), (-4,-11,0,-16),edge='#a42b29')
    disk(p,(0,-16.2),1.9,1.1,QColor('#fbe470'),'#ab641f')
    p.restore()


def _barrel(p, hits):
    staves = QLinearGradient(-14,0,14,0)
    for u, color in ((0,'#75401d'),(.26,'#ffbc59'),(.57,'#c76c25'),(1,'#4b2515')):
        staves.setColorAt(u, QColor(color))
    panel(p,staves,(-12,-15),(-16,0,-12,15),(0,19,12,15),(16,0,12,-15),
          edge='#462517',width=1)
    for x in (-9,-4,2,8):
        path = QPainterPath()
        path.moveTo(x,-14)
        path.quadTo(x*1.42,0,x,16)
        p.setBrush(Qt.NoBrush)
        p.setPen(QPen(QColor('#652f13'),.88))
        p.drawPath(path)
    steel = metal((-6,-11),26,('#fcf9c4','#c0c4b4','#5d6270','#262a3a'))
    for y in (-13,9):
        panel(p,steel,(-12.8,y),(0,y+2,12.8,y),(13.2,y+3.6),
              (0,y+5.9,-13.2,y+3.6),edge='#35202a')
        for x in (-10,-5,3,10):
            disk(p,(x,y+2.8-.006*x*x), .7,.7,QColor('#ffda7e'),'#54342c')
    disk(p,(0,-15),12,2.05,QColor('#e6984a'),'#49221a')
    disk(p,(0,-15),9.9,1.2,QColor('#894628'))
    for r,c in ((10.55,'#552619'),(9.6,'#fff5c8'),(8,'#d4262b'),(5.5,'#fff1bf'),(3,'#cb1c22')):
        disk(p,(-1,.2),r,r,QColor(c))
    for a in range(min(hits//2, 3)):
        p.save()
        p.rotate(a*118+17)
        for x,y,xx,yy in ((1,-3,4,-6),(4,-6,3,-7),(3,-7,6,-11)):
            line(p,x,y,xx,yy,'#562614',1.1)
        p.restore()


def _shatter(p, t):
    p.save()
    p.translate(15,0)
    flare(p, 0,0, 28, '#ffed90', 1-5*t)
    if t < .25:
        ring(p,0,0,27*smooth(t/.25),'#ffd976',1.75-6*t)
    # Chunks have distinct masses, angular velocities and one bounce on the floor.
    alpha = p.opacity()
    for i in range(23):
        u = t / (.74+.16*sin(i*43))
        if u >= 1:
            continue
        x = (74+58*sin(i*11.7)) * (1-exp(-2*u)) + 12*cos(i)
        v = min(1.,u/.78)
        height = 66+52*sin(i*17.3)
        y = 10*sin(i)*(1-v)+26*v-height*4*v*(1-v)
        if u > .78:
            y -= .087*height*sin(pi*(u-.78)/.22)
        p.save()
        p.setOpacity(alpha*clamp((1-u)*3.6))
        p.translate(x,y)
        p.rotate(137*i+u*515*cos(i))
        if i%5 == 0:
            ring(p,0,0,4.5,'#394055',2.7,80,156)
            ring(p,0,0,4.5,'#cfcbb7',1.5,80,156)
        elif i%4 == 0:
            panel(p,QColor('#dc3329'),(-4,0),(3,-3),(4,3),edge='#ffecaa',width=1)
        else:
            panel(p,QColor('#ce6d22'),(-5,-2),(4,-1),(2,1),(5,2),(-3,2),edge='#64321c')
            line(p,-4,-1,2,-.5,'#ffc660',1.2)
        p.restore()
    p.restore()


def barrage(p, t):
    """Parachute target for seven quick punches and a delayed finishing blow."""
    if not -1.45 <= t < 2.45:
        return
    p.save()
    p.setRenderHint(QPainter.Antialiasing)
    p.setOpacity(p.opacity()*smooth((t+1.45)/.14))
    bob = sin(t*6)
    y = -88*(1-smooth((t+1.45)/1.39))
    x = 15 + 8*bob*smooth(-t/.4)
    release = max(0.,t-1.55)
    hits = 0 if t < 0 else min(7,1+int(t/.18))
    age = t-(hits-1)*.18
    u = clamp(age/.18) if hits else 0.
    kick = sin(pi*u)*(1.6-u)
    barrel = QTransform().translate(x+kick*(3+.82*hits),y-kick*2)
    barrel.rotate(6*bob*smooth(-t/.45)+kick*(6+hits))
    barrel.scale(1-.12*kick,1+.07*kick)
    _chute(p, x+4*bob+61*release, y-152*release, bob, release, barrel)
    if t < 1.55:
        p.save()
        p.setWorldTransform(barrel, True)
        _barrel(p,hits)
        p.restore()
        if hits:
            _hit(p,age,.51+.065*hits)
    else:
        _shatter(p,release)
        _hit(p,release,1.34)
    p.restore()
