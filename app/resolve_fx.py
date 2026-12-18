"""A pressure wave scatters the shadows. All positions are relative to the hero's feet."""
from math import cos, exp, pi, sin

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QPainter, QPainterPath, QPen

from motion import clamp, lerp, smooth
from suit_fx import flare, line
from suit_views import disk, metal, panel


def _glint(p, x, y, r):
    panel(p, QColor('#fff6ac'), (x,y-r), (x+r*.17,y-r*.14), (x+r*.62,y),
          (x+r*.16,y+r*.17), (x,y+r), (x-r*.16,y+r*.17), (x-r*.62,y),
          (x-r*.17,y-r*.14), edge=None)


def _imp(p, i, t, hit):
    """Crescent horns, a lit rim and a little curl of smoke for each silhouette."""
    flame = ('#ff9560','#70faff','#f88dff')[i]
    tail = 4*sin(8*t+i)
    ink = metal((-4,-7),19,('#a28ccf','#523483','#241641','#0c081a','#46316e'))
    panel(p, ink, (-9,2), (-7,15,tail-3,10,tail-2,18),
          (tail+1,14,6,17,9,3), edge='#211235')
    disk(p, (tail-2,19+sin(11*t)), 1.1,1.5, QColor('#312051'))
    disk(p, (0,0), 11.8,11, ink, '#281238')
    for side in (-1,1):
        p.save()
        p.scale(side,1)
        bone = metal((7,-11), 7, ('#dcc7ff','#704693','#251339'))
        if i == 2:
            panel(p, bone, (4,-9),(9,-13,16,-10,14,-3),
                  (13,-1,11,-1,10,-3),(13,-7,10,-8,8,-5),edge='#271133')
        else:
            h = 13 if not i else 17
            panel(p, bone, (4,-9),(7,-9,9,-10,11,-h),(12,-11,12,-7,9,-5),
                  edge='#271133')
        x = 4.6
        flare(p, x, .4, 6, flame,.65)
        if hit:
            for d in (-1,1):
                line(p, x-1.9,d*2, x+1.9,-d*2, '#fff8bd',1.5)
        else:
            panel(p,QColor(flame),(1.5,1),(8.5,-2.4),(7.7,4.8,1.5,1),
                  edge='#251633',width=.45)
            disk(p,(5,.6),1.2,.85,QColor('#fffbdc'))
        p.restore()
    if hit:
        disk(p,(0,5.7),1.8,2.2,QColor('#110b20'),'#b67ca2')
    else:
        panel(p, QColor('#fff6d5'), (-4.8,3.4),(0,6,4.8,3.4),
              (2.8,7.9,-2.8,7.5,-4.8,3.4), edge=None)
        for x in (-2.3,2.3):
            line(p,x,4.1,x*.82,5.3,'#190a2c',.77)
    disk(p,(-3,-7.1),2.45,.82,QColor('#9286cc'))


def _wisp(p, i, t):
    # Stagger the arrivals and the shock front. The third wisp dives from above.
    side, delay, contact, life = ((-1,0,.067,.75),(1,.23,.083,.89),(0,.42,.105,.99))[i]
    u = smooth((t+2.10-delay)/1.06)
    if u <= 0:
        return
    age = t-contact
    if age > life+.48:
        return
    bob = min(t, contact)*5.6+i*1.9
    if side:
        x = side*(lerp(134,58,u)+4*sin(bob*.85))
        y = lerp(-69,-38,u)+5*cos(bob)
    else:
        x,y = 8*sin(bob*.8), lerp(-141,-111,u)+4*cos(bob)
    fly = clamp(age/life)
    recoil = 1-(1-fly)**2
    x += (side*64 if side else -31)*recoil
    y += (-6*recoil-43*sin(fly*pi)) if side else -19*recoil-9*sin(fly*pi)
    p.save()
    p.translate(x,y)
    alpha = p.opacity()*smooth(u*4)
    if age < life:
        p.save()
        p.setOpacity(alpha)
        p.rotate(8*sin(bob)-side*7+(side or -1)*427*fly**1.6)
        s = (1.,.94,1.08)[i]*(.69+.31*u)*(1-.78*smooth((fly-.79)/.21))
        dent = .29*sin(pi*clamp(age/.12))
        p.scale(s*(1-dent),s*(1+dent))
        _imp(p,i,t,age>=0)
        p.restore()
    if age > life-.09:
        f = clamp((age-life+.09)/.57)
        p.setOpacity(alpha*(1-smooth(f)))
        for j in range(11):
            angle = j*2.4+i
            r = (12+11*sin(17*j)**2)*(1-(1-f)**3)
            dx,dy = r*cos(angle),r*sin(angle)+16*f*f
            if j%4:
                rad = (2+sin(j*8))*(1-.8*f)
                disk(p,(dx,dy),rad,rad,QColor('#321953' if j%2 else '#734a9c'))
            else:
                _glint(p,dx,dy,3.4-2*f)
    p.restore()


def _bolt(p, nodes):
    """Stroke the contour first to retain the tapered black core at small sizes."""
    path = QPainterPath(QPointF(*nodes[0]))
    for x,y in nodes[1:]:
        path.lineTo(x,y)
    path.closeSubpath()
    for edge, weight in (('#71ff2810',5.),('#ff3418',2.5),('#ff8224',.75)):
        p.strokePath(path,QPen(QColor(edge),weight,Qt.SolidLine,Qt.RoundCap,Qt.RoundJoin))
    p.fillPath(path,QColor('#100718'))


def _discharge(p, t):
    if not 0 <= t < .79:
        return
    p.save()
    p.setOpacity(p.opacity()*(1-smooth((t-.25)/.54)))
    p.translate(0,-40)
    stretch = .23+.75*(1-exp(-19*t))
    p.scale(stretch,stretch)
    bend = 6*sin(9*t)
    _bolt(p,((-6,0),(-19,-48),(-7,-41),(-11,-82),(1,-71),(-6+bend,-121),
             (0,-100),(5,-61),(-6,-71),(3,-25),(-10,-35),(7,0)))
    for side in (-1,1):
        p.save()
        p.scale(side,1)
        # Deliberately different forks on each side. Long edges flex as the charge ebbs.
        k = bend*side
        p.rotate(side*3)
        _bolt(p,((14,3),(42,-27),(44,-18),(73,-59+k),(74,-44+k),
                 (112,-81+side*20),(70,-37+k),(69,-47+k),(42,-8),
                 (39,-17),(24,6)))
        if side < 0:
            _bolt(p,((9,-4),(35,5),(31,-6),(69,2+k),(64,-6+k),
                     (120,-15),(113,-7),(146,-17),(109,-5),(114,-12),
                     (70,-3+k),(78,8+k),(40,1),(46,14),(12,6)))
        else:
            _bolt(p,((9,4),(43,-12),(38,-2),(79,-15+k),(72,-5+k),(106,-9),
                     (101,-5),(150,-2),(98,-3),(102,-7),(65,0+k),(69,-7+k),
                     (28,9),(34,-2),(13,13)))
        if .07 < t < .48:
            age = (t-.07)/.41
            _glint(p, 68,k,7*sin(pi*age))
            _glint(p, 73,-40+bend*side,5*sin(pi*age))
        p.restore()
    p.restore()


def _shock(p, u, light=False):
    if not 0 <= u < 1:
        return
    p.save()
    p.setOpacity(p.opacity()*(1-smooth(u))*(.6 if light else 1.))
    r = 13+136*(1-(1-u)**3)
    # The lower edge of the elliptical wave skims the ground.
    wave = QRectF(-r,-r*.97,2*r,r*.97)
    p.setBrush(Qt.NoBrush)
    for color,width in (('#ff4e1a',3.5),('#fff4aa' if light else '#200919',1.6)):
        p.setPen(QPen(QColor(color),width*(1-u*.85)))
        p.drawEllipse(wave)
    p.restore()


def _embers(p,t):
    for i in range(17):
        a = (i+.5+.43*sin(i*13.8))*pi/17
        if t < 0:
            u = clamp(1+(t+.16*sin(i*17))/.71)
            radius = 106-88*u
            alpha = sin(pi*u)*smooth(-t/.18)
        else:
            u = clamp(t/(1.25+.4*sin(i*29)))
            radius = 19+(95+32*sin(i*13))*(1-exp(-4*u))
            alpha = 1-smooth(u)
        if alpha < .01:
            continue
        dx,dy = cos(a),-sin(a)*.85
        x,y = radius*dx, -31+radius*dy
        p.save()
        p.setOpacity(alpha*p.opacity())
        length = (7+4*sin(5*i))*alpha if t < .54 else 2.4*alpha
        line(p,x-dx*length,y-dy*length,x,y,'#ff6b19',1.8)
        disk(p,(x,y),.8,.8,QColor('#fff4a9'))
        p.restore()


def _steam(p, t):
    # Thin curls unwind on both sides of the shoulders after the pressure wave.
    for side in (-1,1):
        for i in range(2):
            u = (t-.46-.38*i-.12*side)/1.29
            if not 0 < u < 1:
                continue
            p.save()
            p.setOpacity(p.opacity()*.62*sin(pi*u))
            p.translate(side*(23+12*u+6*i), -9-66*u)
            p.scale(side*(.7+.54*u),1)
            wave = 3*cos(u*6+i)
            panel(p,QColor('#fff5df'),(0,10),(-4,2,10+wave,1,4,-6),
                  (1,-11,-4,-10,0,-20),(-1,-9,12,-10,10,-2),
                  (8,5,1,2,0,10),edge=None)
            p.restore()


def resolve(p, t, behind):
    """Paint both passes with the same timestamp so the hero occludes the main discharge."""
    if not -2.1 <= t < 2.25:
        return
    p.save()
    p.setRenderHint(QPainter.Antialiasing)
    if behind:
        power = smooth((t+1.02)/1.02)*(1-smooth(t/.78))
        if power:
            flare(p,0,-42,43,'#ff4711',power*.92)
        if -.84 < t < 0:
            _shock(p, -t/.84, True)
        _shock(p,t/.65)
        _shock(p,(t-.49)/.88,True)
        _discharge(p,t)
        if -.88 < t < 1.66:
            _embers(p,t)
        for i in range(3):
            _wisp(p,i,t)
    else:
        _steam(p,t)
    p.restore()
