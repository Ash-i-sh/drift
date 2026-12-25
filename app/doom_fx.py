"""Latverian technology and sorcery, sampled from the stage clock."""
from math import cos, sin, pi, hypot
from PySide6.QtCore import QPointF, Qt
from PySide6.QtGui import QPainterPath, QPen, QColor
from airborne import mix
from motion import clamp
from screen_play import ink
from suit_fx import disk, flare, line, ring

JADE = '#35ffa0'
ICE = '#d7fff1'
GOLD = '#ffda80'
DARK = '#07352e'


def seal(p,center,r,t,alpha=1.):
    """Counter-rotating squares inside a brass dial, with a rune at each point."""
    if r<1 or alpha<=0:return
    p.save()
    p.translate(*center)
    p.setOpacity(p.opacity()*clamp(alpha))
    disk(p,(0,0),r,r,ink(DARK,.32))
    flare(p,0,0,r*1.25,JADE,.32)
    ring(p,0,0,r,JADE,1.5)
    ring(p,0,0,r*.76,ink(ICE,.75),.8)
    for i in range(8):
        a = i*pi/4+t*1.2
        x,y = r*cos(a),r*sin(a)
        line(p,x*.53,y*.53,-y*.53,x*.53,ink(JADE,.87),1.)
        p.save()
        p.rotate(45*i-t*38)
        ring(p,0,0,r*.93,GOLD,.9,7,31)
        d = r*.84
        line(p,-r*.06,d,0,d-r*.1,ICE,1.)
        line(p,r*.06,d,0,d-r*.1,ICE,1.)
        if i%2:line(p,0,d,0,d+r*.14,GOLD,1.2)
        p.restore()
    p.restore()


def lightning(p,a,b,t,power=1.,width=1.):
    """Keep both ends attached, even on a moving target. Only the interior discharges wander."""
    if power<=0:return
    dx,dy = b[0]-a[0],b[1]-a[1]
    length = hypot(dx,dy)
    if length<.1:return
    n = max(5,min(70,round(length/10)))
    phase = int(t*24)
    path = QPainterPath(QPointF(*a))
    for j in range(1,n):
        u = j/n
        k = min(8*width,.1*length)*sin(pi*u)**.45/length
        d = k*(sin(j*4.61+phase*1.8)+.65*sin(j*1.3-phase))
        x,y = mix(a,b,u)
        path.lineTo(x+dy*d,y-dx*d)
    path.lineTo(*b)
    p.save()
    p.setBrush(QColor(0,0,0,0))
    for w,c,k in ((10,JADE,.16),(4,JADE,.58),(1.45,ICE,1.)):
        pen = QPen(ink(c,power*k),w*width)
        pen.setJoinStyle(Qt.RoundJoin)
        p.setPen(pen)
        p.drawPath(path)
    p.restore()


def jets(p,points,t,lift,drift=0.):
    """Plumes light independently under each boot and bend against the motion."""
    if lift<.01:return
    for i,(x,y) in enumerate(points):
        h = lift*(23+4*sin(36*t+3*i))
        tail = x-drift*lift,y+h
        flare(p,x,y+4,17*lift,JADE,.86)
        for w,c,k in ((9,JADE,.21),(4,JADE,.58),(1.9,ICE,1.)):
            line(p,x,y,*mix((x,y),tail,1-w*.045),ink(c,lift*k),w*lift)
        for j in range(3):
            u = (t*2.6+j/3+i*.5)%1
            a,b = mix((x,y),tail,u)
            disk(p,(a+5*u*sin(j*7+i),b+7*u),1.,1.5,ink(GOLD,lift*(1-u)))


def shield(p,center,r,t,alpha):
    """A curved lattice of energy, brightest along the rim of the armour's field."""
    if r<1:return
    p.save()
    p.translate(*center)
    p.setOpacity(p.opacity()*alpha)
    disk(p,(0,0),r,r,ink(DARK,.26))
    ring(p,0,0,r,ink(JADE,.21),5.)
    ring(p,0,0,r,JADE,1.6)
    p.rotate(8*sin(t*2))
    for i in range(-3,4):
        for j in range(-3,4):
            x,y = i*.27,j*.312+(i%2)*.156
            d = hypot(x,y)
            if d>1:continue
            hexagon = QPainterPath()
            pulse = .5+.5*sin(d*12-t*6)
            for n in range(6):
                a = n*pi/3
                u,v = x+.165*cos(a),y+.165*sin(a)
                k = r*.96/max(1.,hypot(u,v))
                if n:hexagon.lineTo(k*u,k*v)
                else:hexagon.moveTo(k*u,k*v)
            hexagon.closeSubpath()
            p.fillPath(hexagon,ink(JADE,(.025+.16*pulse)*d))
            p.strokePath(hexagon,QPen(ink(ICE,(.15+.48*pulse)*d),.86))
    for j in range(3):ring(p,0,0,r*.945,GOLD,1.4,t*50+120*j,48)
    p.restore()
