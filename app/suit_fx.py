"""Small, time-sampled effects for Drift's suit. Positions are in overlay pixels."""
from math import cos, sin, pi, exp
from PySide6.QtCore import Qt, QPointF, QRectF
from PySide6.QtGui import QColor, QPen, QPainterPath, QRadialGradient
from motion import clamp
from suit_views import disk


def line(p,x,y,x2,y2,colour,width=1.):
    p.setPen(QPen(QColor(colour),width,Qt.SolidLine,Qt.RoundCap))
    p.drawLine(QPointF(x,y),QPointF(x2,y2))


def ring(p,x,y,r,colour,width=1.,start=0,angle=360):
    p.setPen(QPen(QColor(colour),width,Qt.SolidLine,Qt.RoundCap))
    p.setBrush(Qt.NoBrush)
    p.drawArc(QRectF(x-r,y-r,2*r,2*r),round(start*16),round(angle*16))


def tile(p,x,y,w,h,r,fill,edge=None):
    p.setPen(QPen(QColor(edge),.9) if edge else Qt.NoPen)
    p.setBrush(QColor(fill))
    p.drawRoundedRect(QRectF(x,y,w,h),r,r)


def flare(p,x,y,r,colour,strength=1.):
    if r<.01 or strength<=0:
        return
    halo = QRadialGradient(x,y,r)
    c = QColor(colour)
    for stop,a in ((0,1),(.16,.76),(.45,.3),(1,0)):
        c.setAlphaF(clamp(strength*a))
        halo.setColorAt(stop,c)
    disk(p,(x,y),r,r,halo)


def burst(p,x,y,age,colour='#8ceaff',radius=35,count=14,life=.66,shape='round'):
    """Ballistic tracers, with short trails as drag slows each fragment."""
    if not (0 <= age < life):
        return
    p.save()
    u = age/life
    trail = max(0,u-.12)
    r = radius*(1-exp(-3.6*u))
    tail = radius*(1-exp(-3.6*trail))
    flare(p,x,y,radius*.63,colour,max(0,1-4*u))
    if u<.3:
        ring(p,x,y,r*.72,colour,1.3*(1-3*u))
    opacity = p.opacity()
    full = QColor(colour)
    pale = full.lighter(142)
    for i in range(count):
        a = i*2*pi/count
        if shape=='heart':
            dx = sin(a)**3
            dy = (-13*cos(a)+5*cos(2*a)+2*cos(3*a)+cos(4*a))/16
        else:
            z = .68+.32*sin(i*31.63)**2
            dx,dy = z*cos(a),z*sin(a)
        t = u*(1.07+.09*sin(i*63.2))
        p.setOpacity(opacity*clamp((1-t)*2.3))
        x2,y2 = x+r*dx,y+r*dy+radius*.38*u*u
        line(p,x+tail*dx,y+tail*dy+radius*.38*trail*trail,
             x2,y2,pale if i%3==0 else full,1.35)
        if i%2==0:
            disk(p,(x2,y2),.88,.88,QColor('#fffbdf'))
    p.restore()


def cable(p,src,dst,t,active):
    """Hanging cable with travelling beads of light at equal path distances."""
    x,y = src
    end_x,end_y = dst
    path = QPainterPath(QPointF(x,y))
    path.cubicTo(x+22,y+25,end_x+12,end_y+32,end_x,end_y)
    p.setBrush(Qt.NoBrush)
    for width,c in ((3.7,'#10192c'),(1.65,'#6689ae')):
        p.setPen(QPen(QColor(c),width,Qt.SolidLine,Qt.RoundCap))
        p.drawPath(path)
    if active>.01:
        p.save()
        p.setOpacity(p.opacity()*active)
        length = path.length()
        for i in range(5):
            u = (t*1.1+i/5)%1
            pt = path.pointAtPercent(path.percentAtLength(u*length))
            flare(p,pt.x(),pt.y(),4,'#32dfff')
            disk(p,(pt.x(),pt.y()),1.1,1.1,QColor('#efffff'))
        p.restore()
