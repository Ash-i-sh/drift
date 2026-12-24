"""Paired gateways and hand-drawn light. All motion follows the caller's clock."""
from math import cos, pi, sin, tau

from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QRadialGradient

from motion import clamp, smooth
from screen_play import ink
from suit_fx import disk, flare, line, ring


EMBER = '#ff510c'
AMBER = '#ffb334'
CORE = '#fff2bc'


def gate_box(at,r):
    """Include airborne fragments, even when the gate is tipped on its side."""
    extent = 1.76*r+5
    return QRectF(at[0]-extent,at[1]-extent,2*extent,2*extent)


def gate(p,at,r,t,opening=1.,angle=0.,width=.46,spin=1):
    """A rotating lip and hot sparks peeling away from it in the direction of spin."""
    if r<1 or opening<=0:return
    p.save()
    p.translate(*at)
    p.rotate(angle)
    p.setOpacity(p.opacity()*smooth(opening*3))
    r *= smooth(opening)**.5
    p.save()
    p.scale(width,1.)
    halo = QRadialGradient(0,0,r*1.36)
    for f,c,a in ((0,'#110e2a',.66),(.53,'#21153b',.74),(.67,EMBER,.36),
                  (.733,AMBER,.84),(.79,EMBER,.38),(1,EMBER,0)):
        halo.setColorAt(f,ink(c,a))
    disk(p,(0,0),r*1.36,r*1.36,halo)
    ring(p,0,0,r,ink(EMBER,.72),r*.15+.8)
    ring(p,0,0,r,CORE,1.5+.023*r)
    for j in range(13):
        a = spin*t*(90+20*(j%5))+j*137.5
        size = r*(.88+.24*sin(j*5.74)**2)
        ring(p,0,0,size,ink(AMBER if j%3 else CORE,.85),.84+.009*r,a,18+j*2)
    p.restore()
    # Each spark has an immutable birth time and velocity. Gravity bends older trails.
    for j in range(min(84,16+int(r))):
        life = .22+.22*sin(2.72*j)**2
        u = (t/life+j*.618)%1
        a = j*2.4+spin*(t-u*life)*3.4
        x,y = cos(a),sin(a)
        vx,vy = .21*x-spin*.52*y,.21*y+spin*.52*x
        v = max(0,u-.16)
        line(p,r*width*(x+v*vx),r*(y+v*vy+.27*v*v),
             r*width*(x+u*vx),r*(y+u*vy+.27*u*u),
             ink(CORE if j%4==0 else AMBER,1-u*u),.72+.008*r)
    p.restore()


def crossing(p,entry,exit,distance,extent,draw,angle=0.):
    """Draw complementary slices of one object at the two mouths of a portal.

    Distance is signed along the direction of travel. draw(p) paints at local
    origin facing right. There is no interpolated position between displays.
    """
    for at,side in ((entry,-1),(exit,1)):
        if side*distance<=-extent:continue
        p.save()
        try:
            p.translate(*at)
            p.rotate(angle)
            p.translate(distance,0)
            if abs(distance)<extent:
                left,right = (-extent,-distance) if side<0 else (-distance,extent)
                p.setClipRect(QRectF(left,-extent,right-left,2*extent),Qt.IntersectClip)
            draw(p)
        finally:
            p.restore()


def compass(p,at,r,t,k=1.):
    """Counter-rotating arcs, a lattice and a sliding scale around a light source."""
    if r<1 or k<=0:return
    p.save()
    p.translate(*at)
    p.setOpacity(p.opacity()*clamp(k))
    flare(p,0,0,r*1.29,EMBER,.6)
    ring(p,0,0,r,ink(EMBER,.48),4)
    for f in (.34,.76,.9,1.):
        ring(p,0,0,r*f,AMBER if f<1 else CORE,1.1)
    for i in range(32):
        a = i*tau/32+t*.8
        x,y = r*cos(a),r*sin(a)
        length = .14 if i%4==0 else .055
        line(p,x*.96,y*.96,x*(.96-length),y*(.96-length),AMBER,1.)
    for side in (-1,1):
        points = [(r*.77*cos(a+side*t),r*.77*sin(a+side*t)) for a in (0,pi/2,pi,1.5*pi)]
        for a,b in zip(points,points[1:]+points[:1]):
            line(p,*a,*b,ink(CORE,.84),1)
        ring(p,0,0,r*.51,CORE,1.3,side*91-t*88,78)
    flare(p,0,0,r*.49,AMBER)
    p.restore()


def strand(p,start,end,t,k=1.):
    """Two braids tied down at both ends, with one moving knot of light."""
    if k<=0:return
    p.save()
    p.setOpacity(p.opacity()*clamp(k))
    x,y = start
    dx,dy = end[0]-x,end[1]-y
    length = (dx*dx+dy*dy)**.5
    for side in (-1,1):
        prev = start
        for j in range(1,31):
            u = j/30
            h = min(.095,9/max(1,length))*sin(pi*u)*sin(4*pi*u-9*t)*side
            q = x+u*dx-h*dy,y+u*dy+h*dx
            line(p,*prev,*q,ink(EMBER,.28),4.6)
            line(p,*prev,*q,CORE if side<0 else AMBER,1.25)
            prev = q
    phase = (t*1.7)%1
    flare(p,x+dx*phase,y+dy*phase,10,CORE)
    p.restore()
