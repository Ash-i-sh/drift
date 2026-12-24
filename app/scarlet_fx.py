"""Chaos magic in stage coordinates. The clock also drives the motes and wingbeats."""
from math import cos, hypot, pi, sin
from PySide6.QtCore import QPointF, Qt
from PySide6.QtGui import QPainterPath, QPen
from airborne import mix
from motion import clamp
from screen_play import ink
from suit_fx import disk, flare, line, ring

RED = '#ff163c'
ROSE = '#ff6287'
LIGHT = '#ffe4c2'


def thread(p,a,b,t,k=1.):
    """Intertwined strands with a travelling spark. The two ends stay on the sockets."""
    if k<=0:return
    dx,dy = b[0]-a[0],b[1]-a[1]
    d = hypot(dx,dy)
    if d<1:return
    p.save()
    p.setOpacity(p.opacity()*clamp(k))
    p.setBrush(Qt.NoBrush)
    for side in (-1,1):
        path = QPainterPath(QPointF(*a))
        for i in range(1,30):
            u = i/30
            x,y = mix(a,b,u)
            offset = sin(pi*u)*min(.2,12/d)*sin(11*u-7*t)*side
            path.lineTo(x+dy*offset,y-dx*offset)
        path.lineTo(*b)
        for c,w,alpha in ((RED,9,.19),(RED,3,.85),(LIGHT if side>0 else ROSE,1,.92)):
            p.setPen(QPen(ink(c,alpha),w,Qt.SolidLine,Qt.RoundCap,Qt.RoundJoin))
            p.drawPath(path)
        q = path.pointAtPercent((t*1.48+.25*side)%1)
        flare(p,q.x(),q.y(),8,ROSE)
    p.restore()


def wisp(p,pt,r,t,k=1.):
    if r<1 or k<=0:return
    p.save()
    p.setOpacity(p.opacity()*clamp(k))
    x,y = pt
    flare(p,x,y,r,RED,.88)
    flare(p,x,y,r*.42,ROSE)
    for j in range(7):
        u = (t*.85+j/7)%1
        a = 2*pi*u+2.4*j
        q = r*u*.76
        z = 1.7*sin(pi*u)
        disk(p,(x+q*cos(a),y+q*(sin(a)-.34)),z,z*.84,ink(LIGHT if j%2 else ROSE,1-u))
    p.restore()


def hexagon(p,pt,r,t,k=1.):
    if r<1 or k<=0:return
    p.save()
    p.translate(*pt)
    p.setOpacity(p.opacity()*clamp(k))
    flare(p,0,0,r*1.22,RED,.31)
    for side in (1,-1):
        d = r*(.92+.08*side)
        points = [(d*cos(i*pi/3+t*side),d*sin(i*pi/3+t*side)) for i in range(6)]
        for a,b in zip(points,points[1:]+points[:1]):
            line(p,*a,*b,ink(RED,.7),3.)
            line(p,*a,*b,LIGHT if side>0 else ROSE,1.)
            flare(p,*a,min(d*.2,12),ROSE)
            line(p,*mix(a,b,.4),a[0]*.61,a[1]*.61,ROSE,1.)
    ring(p,0,0,r*.7,ROSE,1.)
    p.restore()


def wings(p,pt,r,t,k=1.,angle=0.):
    if r<.25 or k<=0:return
    p.save()
    p.setOpacity(p.opacity()*clamp(k))
    p.translate(*pt)
    p.rotate(angle)
    flare(p,0,0,1.63*r,RED,.57)
    p.scale(r*(.32+.68*abs(cos(12*t))),r)
    for side in (-1,1):
        for y,w,h,c in ((-.32,.57,.36,ROSE),(.23,.4,.28,RED)):
            p.save()
            p.translate(side*w*.86,y)
            p.rotate(side*(-37 if y<0 else 44))
            disk(p,(0,0),w,h,ink(c,.98))
            disk(p,(side*.17,0),.11,.096,ink(LIGHT,.94))
            p.restore()
    line(p,0,.34,0,-.36,LIGHT,.12)
    p.restore()
