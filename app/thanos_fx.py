"""Infinity Stone light, fragments of Titan and the gauntlet's fields. All positions are in stage coordinates."""
from math import cos, sin, pi, hypot
from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QPainterPath, QPen, QPolygonF
from motion import clamp, lerp, smooth
from screen_play import ink
from suit_fx import disk, flare, line, ring

POWER, SPACE, REALITY, SOUL, TIME, MIND = STONES = ('#b875ff','#44baff','#ff475c','#ff913b','#5affab','#ffdc5d')


def around(pt,r):
    return QRectF(pt[0]-r,pt[1]-r,r*2,r*2)


def span(a,b,pad):
    return QRectF(QPointF(*a),QPointF(*b)).normalized().adjusted(-pad,-pad,pad,pad)


def mix(a,b,u):
    return lerp(a[0],b[0],u),lerp(a[1],b[1],u)


def facet(p,points,colour):
    p.setPen(Qt.NoPen)
    p.setBrush(QColor(colour))
    p.drawPolygon(QPolygonF([QPointF(*z) for z in points]))


def stone(p,x,y,r,colour):
    flare(p,x,y,3.2*r,colour,.8)
    disk(p,(x,y),r*.94,r*1.12,QColor('#31233a'), '#ffe4a4')
    disk(p,(x,y),r*.74,r*.92,QColor(colour))
    facet(p,[(x,y-r*.8),(x+r*.62,y),(x,y+r*.76),(x-r*.61,y)],QColor(colour).lighter(134))
    disk(p,(x-.23*r,y-.45*r),.2*r,.22*r,QColor('#fffdf4'))


def vortex(p,pt,r,t,colour,alpha=1.):
    """Counter-rotating rings and sparks that spiral inward as a portal closes."""
    if r<1 or alpha<=0:return
    p.save()
    p.setOpacity(clamp(alpha)*p.opacity())
    p.translate(*pt)
    flare(p,0,0,r*1.25,colour,.4)
    disk(p,(0,0),r*.87,r*.87,ink('#122045',.56))
    for j in range(3):
        a = t*(174 if j%2 else -130)+j*91
        ring(p,0,0,r*(.78+.09*j),ink(colour,.24),r*.13)
        for i in range(3):
            ring(p,0,0,r*(.77+.09*j),colour if j!=1 else '#ecfaff',1.4,a+120*i,94-j*21)
    for j in range(17):
        a = j*2.4+t*2.7
        s = (j*.617+t*.92)%1
        d = r*(1.2-.56*s)
        line(p,cos(a)*d,sin(a)*d,cos(a+.1)*d*.96,sin(a+.1)*d*.96,ink(colour,sin(s*pi)),1.6)
    p.restore()


def platform(p,foot,angle,k,t,colour):
    """A broken slab of Titan, with orbiting chips anchored to the soles of the boots."""
    if k<.02:return
    p.save()
    p.translate(*foot)
    p.rotate(angle)
    p.scale(k,k)
    flare(p,0,11,38,colour,.42)
    ridge = [(-44,2),(-32,-1),(-15,2),(2,3),(18,1),(29,2),(43,0)]
    base = [(-38,10),(-27,14),(-12,17),(3,22),(16,16),(24,15),(38,8)]
    facet(p,[*ridge,(32,-5),(3,-8),(-28,-6)],'#877082')
    for j in range(6):
        a,b = ridge[j:j+2]
        c,d = base[j:j+2]
        facet(p,[a,b,c],('#49384e','#6b5065','#534354')[j%3])
        facet(p,[b,c,d],('#33243f','#29233c','#46314a')[j%3])
        line(p,*a,*b,ink('#ffc571',.68),.85)
        line(p,*b,*c,ink(colour,.4+.26*sin(4*t+j)),.85)
    for j in range(9):
        a = j*2.4+t*.82
        x,y = (45+6*sin(j))*cos(a),12+7*sin(a)+6*sin(1.9*t+j)
        r = 1.6+1.3*cos(j*7)**2
        facet(p,[(x-r,y-r),(x+1.7*r,y),(x,y+r*1.6)],'#85617a')
        line(p,x-r,y-r,x+1.7*r,y,ink(colour,.86),.9)
    p.translate(0,14)
    p.scale(1.,.21)
    for j in range(4):
        ring(p,0,0,52,ink(colour,.7),2.6,62*t+90*j,67)
    p.restore()


def stream(p,a,b,t,colour,power=1.,width=1.):
    """A hot core and two filaments bound at both ends."""
    if power<=0:return
    dx,dy = b[0]-a[0],b[1]-a[1]
    length = hypot(dx,dy) or 1.
    line(p,*a,*b,ink(colour,.19*power),11*width)
    line(p,*a,*b,ink(colour,.74*power),4*width)
    line(p,*a,*b,ink('#fffaf4',power),1.45*width)
    for sign in (-1,1):
        path = QPainterPath(QPointF(*a))
        for j in range(1,25):
            u = j/24
            wave = sign*width*5*sin(pi*u)*sin(5*pi*u-16*t)/length
            path.lineTo(a[0]+dx*u-dy*wave,a[1]+dy*u+dx*wave)
        p.setBrush(Qt.NoBrush)
        p.setPen(QPen(ink(colour,.93*power),1.3*width))
        p.drawPath(path)


def snap(p,at,age,scale):
    """The six colours travel away from the fingers in one expanding shock wave."""
    if not 0<=age<.65:return
    u = age/.65
    x,y = at
    r = (7+89*(1-(1-u)**3))*scale
    flare(p,x,y,48*scale,MIND,1-smooth(u*3))
    for j,c in enumerate(STONES):
        ring(p,x,y,r,ink(c,(1-u)**2),scale*(3-2*u),j*60+u*38,58)
        for i in range(4):
            a = (j+i/4)*pi/3+.18*u
            d = r*(.55+.58*cos(j*5+i)**2)
            end = x+d*cos(a),y+d*sin(a)
            line(p,*mix(at,end,.84+u*.16),*end,ink(c,1-u),scale*(2.4-1.7*u))
