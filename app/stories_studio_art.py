"""Small, resolution-independent props for the city and desk acts.

Objects are drawn in logical pixels around their own pivots. No loaded fonts,
cached desktop images, timers or random calls in the painter.
"""
from contextlib import contextmanager
from math import sin, cos, pi
from PySide6.QtCore import Qt, QPointF, QRectF
from PySide6.QtGui import QColor, QLinearGradient, QPainterPath, QPen

from motion import clamp, lerp, smooth
from suit_fx import burst, flare, line, ring, tile
from suit_views import disk, panel, metal

INK = '#252337'
WHITE = '#fff5dd'
GOLD = '#ffbd49'
RED = '#ff5367'
BLUE = '#62c9ff'
PINK = '#fc86ae'
MINT = '#69edb6'
GREEN = '#46bc83'
PLUM = '#a88bff'
SILVER = '#cadcef'
WOOD = '#af663e'
PALETTE = (RED, GOLD, MINT, BLUE, PLUM, PINK)


def ease(t,a,b):
    return smooth((t-a)/(b-a))


def pop(t,a=0.,duration=.52):
    v=clamp((t-a)/duration)
    return 1-(1-v)**3+sin(2*pi*(v-.16))*v*(1-v)*.71


def bell(t,centre,radius):
    return max(0,1-abs(t-centre)/radius)**2


def arc(t,start,end,height):
    u=clamp((t-start)/(end-start))
    return -4*height*u*(1-u)


@contextmanager
def at(p,x,y,scale=1,turn=0):
    p.save()
    try:
        p.translate(x,y)
        if turn:p.rotate(turn)
        p.scale(scale,scale)
        yield
    finally:
        p.restore()


def oval(p,x,y,w,h,c,edge=None):
    disk(p,(x,y),w,h,QColor(c),edge)


def dot(p,x,y,r,c,edge=None):
    oval(p,x,y,r,r,c,edge)


def orb(p,x,y,r,c):
    colour=QColor(c)
    disk(p,(x,y),r,r,metal((x-.36*r,y-.49*r),r*1.6,
         (colour.lighter(164),colour,colour.darker(215))),INK)
    dot(p,x-.34*r,y-.48*r,r*.18,'#dcffffff')


def path(p,c,*points,edge=INK,width=.9):
    panel(p,QColor(c),*points,edge=edge,width=width)


def thread(p,c,w,*points):
    shape=QPainterPath(QPointF(*points[0]))
    for pt in points[1:]:
        if len(pt)==2:shape.lineTo(*pt)
        elif len(pt)==4:shape.quadTo(*pt)
        else:shape.cubicTo(*pt)
    p.setBrush(Qt.NoBrush)
    p.setPen(QPen(QColor(c),w,Qt.SolidLine,Qt.RoundCap,Qt.RoundJoin))
    p.drawPath(shape)


def enamel(p,x,y,w,h,c,r=3):
    """A rim, soft overhead key light and a shaded bottom bevel."""
    shade=QLinearGradient(x,y,x,y+h)
    base=QColor(c)
    shade.setColorAt(0,base.lighter(149))
    shade.setColorAt(.21,base)
    shade.setColorAt(.93,base.darker(128))
    shade.setColorAt(1,base.darker(181))
    p.setBrush(shade)
    p.setPen(QPen(QColor(INK),.94))
    p.drawRoundedRect(QRectF(x,y,w,h),r,r)


def star(p,x,y,r,c=GOLD,n=5,turn=0):
    verts=[]
    for i in range(2*n):
        a=turn+i*pi/n
        d=r if i%2==0 else r*(.32 if n==4 else .49)
        verts.append((x+d*sin(a),y-d*cos(a)))
    path(p,c,*verts,edge=None)


def gleams(p,x,y,w,h,t,n=10):
    for j in range(n):
        a=j*2.3999
        k=sin(t*5+j*1.2)
        if k>.1:
            d=.62+.35*cos(j*13)**2
            star(p,x+w*d*sin(a),y+h*d*cos(a),3.8*k,WHITE if j%2 else GOLD,4)


def smile(p,x,y,u=1.,blink=False):
    for side in (-1,1):
        if blink:line(p,x+(side*3-1)*u,y,x+(side*3+1)*u,y,INK,u)
        else:oval(p,x+side*3*u,y,1.05*u,1.57*u,INK)
    thread(p,INK,u,(x-1.7*u,y+2.5*u),(x,y+4.35*u,x+1.7*u,y+2.5*u))


def table(p,x,y,w,h=19,c=WOOD):
    for a in (x-w*.38,x+w*.38):
        line(p,a,y+3,a,y+h,INK,5)
        line(p,a,y+3,a,y+h-1,c,3)
    enamel(p,x-w/2,y-2,w,6,c,2)


def shadow(p,x,r=20,y=-1):
    oval(p,x,y,r,2.7,'#61211d32')
    oval(p,x,y,r*.65,1.5,'#64211d32')


def leaf(p,x,y,angle,c=GREEN):
    with at(p,x,y,1,angle):
        path(p,c,(0,0),(-7,-3,-4,-8,0,-12),(4,-9,7,-4,0,0),edge='#245349')
        line(p,0,-2,0,-8,'#a6efa2',.8)


def bloom(p,x,y,r,c,t=0):
    with at(p,x,y,r/10,t):
        for j in range(7):
            with at(p,0,0,1,j*360/7):
                oval(p,0,-5.3,3.25,5.7,c,'#803d2948')
        orb(p,0,0,4,GOLD)


def note(p,x,y,u,c,turn=0):
    with at(p,x,y,u,turn):
        thread(p,c,2.1,(-2,5),(-2,-6),(5,-8),(5,2))
        oval(p,-4,5,3,2.4,c)
        oval(p,3,2,3,2.4,c)


def berry(p,x,y,r=5):
    thread(p,GREEN,1.3,(x,y-2),(x-1,y-r-5,x+4,y-r-6))
    orb(p,x,y,r,RED)


def cake(p,x,y,u,t):
    with at(p,x,y,u):
        enamel(p,-10,-5,20,12,'#e89e68',2)
        tile(p,-9,.5,18,2,.6,WHITE)
        path(p,PINK,(-10,-4),(-9,-8,9,-8,10,-4),(11,2,5,1,4,-2),
             (1,4,-2,3,-4,-2),(-8,1,-11,0,-10,-4),edge='#8f3b56')
        berry(p,0,-8,3)


def parcel(p,x,y,u=1,c='#ebb15e',turn=0):
    with at(p,x,y,u,turn):
        enamel(p,-10,-8,20,17,c,1)
        tile(p,-2,-7.5,4,16,.2,WHITE)
        line(p,-8,-5,8,-5,'#9d522e',.9)
        tile(p,3,0,5,5,.5,'#fff8ea')
        line(p,4,1,7,1,INK,.6)
        line(p,4,3,6,3,INK,.6)


def bag(p,x,y,u,c,turn=0):
    with at(p,x,y,u,turn):
        thread(p,GOLD,2,(-5,-4),(-4,-14,4,-14,5,-4))
        path(p,c,(-8,-4),(8,-4),(10,7),(8,9),(-8,9),(-10,7))
        path(p,QColor(c).lighter(129),(-8,-4),(8,-4),(6,1),(0,3),(-6,1))
        enamel(p,-2,0,4,4,GOLD,1)


def clap(p,x,y,u,t):
    with at(p,x,y,u):
        enamel(p,-10,-4,20,12,'#47556c',1.2)
        for row in (2,5):
            line(p,-7,row,6,row,SILVER,.8)
        for up in (0,1):
            with at(p,-10,-4,1,-17*up*abs(sin(t*4))):
                tile(p,0,-3*up,20,3,.2,WHITE,INK)
                for i in range(4):
                    line(p,1+5*i,2-3*up,3+5*i,1-3*up,INK,1.6)


def ball(p,x,y,r=8,turn=0):
    with at(p,x,y,r/10,turn):
        orb(p,0,0,10,'#fa8534')
        line(p,-10,0,10,0,INK,1.1)
        line(p,0,-10,0,10,INK,1.1)
        for sign in (-1,1):
            thread(p,INK,1,(sign*6,-8),(sign*2,0,sign*6,8))


def rosette(p,x,y,u=1,c=GOLD):
    with at(p,x,y,u):
        for sign in (-1,1):
            path(p,RED,(sign*2,-1),(sign*7,10),(sign*2,8),(0,11),(-sign*1,0))
        orb(p,0,-2,8,c)
        ring(p,0,-2,6,'#fff6bf',1.1)
        star(p,0,-2,5,'#9b491a')


def palette(p,x,y,u,t):
    with at(p,x,y,u):
        path(p,'#ffcf86',(-10,0),(-10,-11,10,-13,10,-1),(10,3,7,4,4,4),
             (0,4,2,9,-3,8),(-7,7,-10,4,-10,0))
        for j,c in enumerate(PALETTE[:5]):
            a=j*.77
            dot(p,-6.4*cos(a),-.5-5.5*sin(a),1.85,c,INK)
        dot(p,-1.5,2,1.8,INK)
        with at(p,5,3,1,34+12*sin(t*4)):
            line(p,0,-9,0,4,WOOD,2)
            oval(p,0,5,1.9,3.4,PLUM,INK)


_WHORL=tuple((.045*i*sin(i*.094),.045*i*cos(i*.094)) for i in range(0,146,2))


def shell(p,x,y,r,t):
    with at(p,x,y,r/10,12*sin(t*2)):
        orb(p,0,0,10,'#d4a374')
        for j in range(14):
            a=.45*j
            line(p,9*sin(a),9*cos(a),6*sin(a-.1),6*cos(a-.1),WOOD,1.1)
        thread(p,WHITE,1.4,*_WHORL)


def sprout(p,x,y,u,t):
    with at(p,x,y,u):
        line(p,0,6,0,-5,GREEN,2)
        leaf(p,0,0,-52+7*sin(t*3))
        leaf(p,0,-3,50+5*cos(t*3))
        enamel(p,-7,1,14,8,'#ea8358',1)
        enamel(p,-9,0,18,3,'#ffb97d',.9)


def case(p,x,y,u,t):
    with at(p,x,y,u):
        thread(p,GOLD,2,(-4,-5),(-3,-9),(3,-9),(4,-5))
        enamel(p,-10,-5,20,14,'#6451a3',2)
        enamel(p,-10,-6,20,8,'#a786ff',2)
        for a in (-6,6):
            tile(p,a,-1,2,4,.5,GOLD,INK)
