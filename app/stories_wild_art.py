"""Small hand-painted objects shared by the ten original companions.

All object coordinates are local. One icon unit is one overlay pixel at the
default zoom. The same token can be passed between a character and a visitor.
"""
from contextlib import contextmanager
from math import sin, cos, tau, pi
from PySide6.QtCore import Qt, QPointF
from PySide6.QtGui import QColor, QPen, QPainterPath
from motion import clamp, smooth, lerp
from suit_views import disk, metal, panel
from suit_fx import line, ring, tile

INK = '#20243c'
AQUA = '#67e6ee'
CREAM = '#fff5cd'
GOLD = '#ffbf53'
ROSE = '#ff6c90'
MINT = '#76e696'
VIOLET = '#b291ff'
SNOW = '#effcff'
BLUE = '#4e96ef'
RUST = '#c16a43'


def ease(t, begin, end):
    return smooth((t-begin)/(end-begin))


def span(t, a, b, c, d):
    return ease(t,a,b)*ease(t,d,c)


def arc(t, begin, end):
    """Unit ballistic jump, at rest outside the interval."""
    k = clamp((t-begin)/(end-begin))
    return 4*k*(1-k)


def move(src, dst, k, height=0):
    return lerp(src[0],dst[0],k), lerp(src[1],dst[1],k)-4*height*k*(1-k)


@contextmanager
def at(p, x, y, scale=1, angle=0, alpha=1):
    p.save()
    try:
        p.translate(x,y)
        if angle:
            p.rotate(angle)
        if scale!=1:
            p.scale(scale,scale)
        if alpha!=1:
            p.setOpacity(p.opacity()*clamp(alpha))
        yield
    finally:
        p.restore()


def oval(p,x,y,a,b,col,edge=INK):
    disk(p,(x,y),a,b,QColor(col),edge)


def gem(p,x,y,a,col,b=None):
    shade = QColor(col)
    b = a if b is None else b
    disk(p,(x,y),a,b,metal((x-.32*a,y-.4*b),1.58*max(a,b),
         (shade.lighter(136),shade,shade.darker(168))),INK)
    if a>3:
        oval(p,x-.33*a,y-.43*b,.21*a,.14*b,'#cdfcffff',None)


def shape(p,c,*nodes,edge=INK):
    panel(p,QColor(c),*nodes,edge=edge,width=.95)


def thread(p,start,control,end,c=CREAM,w=1.45):
    path = QPainterPath(QPointF(*start))
    path.quadTo(QPointF(*control),QPointF(*end))
    p.setBrush(Qt.NoBrush)
    p.setPen(QPen(QColor(c),w,Qt.SolidLine,Qt.RoundCap))
    p.drawPath(path)


def eyes(p,x,y,separation=4,closed=False):
    for i in (-1,1):
        cx = x+i*separation/2
        if closed:
            thread(p,(cx-1,y),(cx,y+1.55),(cx+1,y),INK,1.15)
        else:
            oval(p,cx,y,1.15,1.57,INK,None)
            oval(p,cx-.28,y-.65,.39,.47,'white',None)


def glint(p,x,y,r,c=CREAM):
    if r<.18:
        return
    shape(p,c,(x,y-r),(x+r*.21,y-r*.21),(x+r*.7,y),(x+r*.21,y+r*.21),
          (x,y+r),(x-r*.21,y+r*.21),(x-r*.7,y),(x-r*.21,y-r*.21),edge=None)


def star(p,x,y,r,c):
    shape(p,c,*[(x+sin(i*pi/5)*r*(.5 if i%2 else 1),
                 y-cos(i*pi/5)*r*(.5 if i%2 else 1)) for i in range(10)])
    glint(p,x-1,y-1,.5*r)


def note(p,x,y,c,angle=0):
    with at(p,x,y,1,angle):
        gem(p,0,0,3.6,c,2.65)
        line(p,3,-1,3,-11,c,1.9)
        thread(p,(3,-10),(8,-10),(7,-6),c,2)


def flower(p,x,y,r,col,angle=0):
    with at(p,x,y,r/10,angle):
        for i in range(7):
            gem(p,5.95*cos(tau*i/7),5.95*sin(tau*i/7),4,col)
        gem(p,0,0,4,GOLD if col!=GOLD else ROSE)


def leaf(p,x,y,angle,k=1,c=MINT):
    with at(p,x,y,k,angle):
        shape(p,c,(0,0),(-9,-6,-3,-12,0,-15),(5,-9,8,-6,0,0))
        line(p,0,0,0,-9,'#297f67',1)


def wake(p,x,y,r,colour=AQUA):
    with at(p,x,y):
        p.scale(1,.21)
        ring(p,0,0,r,colour,3)


def pad(p,x,y,t,k=1):
    with at(p,x,y,k,3*sin(3*t)):
        oval(p,0,2,22,5,'#257b78')
        oval(p,0,0,22,5,'#91d866')
        shape(p,'#3b9e6f',(0,-1),(12,5),(17,3),edge=None)
        line(p,0,-1,-14,2,'#68ad57')
        line(p,-13,-3,-5,-4,'#d8ffa4',1.4)
        gem(p,11,-2,2.25,AQUA,1.6)


def shell(p,x,y,k=1,angle=0):
    with at(p,x,y,k,angle):
        shape(p,'#f98a84',(-3,7),(-11,0),(-11,-6,-7,-6),(-5,-10,0,-8),
              (5,-10,7,-6),(11,-6,11,0),(3,7))
        for i in range(-2,3):
            a = 3.85*i
            line(p,1.1*i,5,a,-6+i*i*1.1,'#ffd4ae',1.7)
        tile(p,-4,5,8,3,1.5,GOLD,INK)


def letter(p,x,y,angle=0,k=1):
    with at(p,x,y,k,angle):
        tile(p,-9,-6,18,12,1.2,'#fff1d9',INK)
        for i in (-1,1):
            line(p,0,0,i*8,5,'#dbac9d')
        shape(p,'#fffcf6',(-9,-5),(0,2),(9,-5),edge='#835674')
        gem(p,0,1,2.7,ROSE)


def button(p,x,y,c,angle=0,k=1):
    with at(p,x,y,k,angle):
        gem(p,0,0,8.6,c)
        ring(p,0,0,6.5,QColor(c).darker(139),1.4)
        for a in (-2,2):
            for b in (-2,2):
                oval(p,a,b,1.1,1.1,INK,None)


def potion(p,x,y,k=1,angle=0):
    with at(p,x,y,k,angle):
        shape(p,'#dfeeff',(-3,-8),(3,-8),(3,-4),(14,9,6,9,0,9),
              (-7,9,-14,9,-3,-4))
        shape(p,'#4edabb',(-5,0),(-2,2,3,-2,5,0),(10,9,4,8,0,8),
              (-4,8,-10,9,-5,0),edge=None)
        tile(p,-4,-9,8,3,1,'#d68a44',INK)
        oval(p,1,4,1.7,1.7,SNOW,None)
        line(p,-4,-1,-5,2,'white',1.4)


def bunting(p,x,y,c=ROSE,angle=0,k=1):
    with at(p,x,y,k,angle):
        shape(p,c,(-9,-8),(9,-8),(9,6),(6,9),(3,6),(0,9),(-3,6),(-6,9),(-9,6))
        line(p,-10,-8,10,-8,CREAM,1.4)
        for i in (-1,1):
            for j in (-1,1):
                oval(p,5*i,3*j,.85,.85,CREAM,None)
        glint(p,0,0,6,CREAM)


def flake(p,x,y,r,angle=0):
    with at(p,x,y,r/10,angle):
        for i in range(6):
            p.rotate(60)
            line(p,0,0,0,-9,AQUA,2)
            line(p,0,-5,-3,-7,SNOW,1.5)
            line(p,0,-5,3,-7,SNOW,1.5)
        gem(p,0,0,2.85,SNOW)


def cupcake(p,x,y,k=1):
    with at(p,x,y,k):
        shape(p,ROSE,(-8,1),(-6,9),(6,9),(8,1))
        for i in (-1,0,1):
            line(p,4*i,1,3*i,8,'#ffd5bb',1)
        shape(p,CREAM,(-9,2),(-9,-2,-5,-1),(-8,-5,-3,-4),
              (0,-5,1,-10,4,-5),(8,-3,5,-2),(10,0,9,2))
        gem(p,0,-6,3.15,'#f83f67')
        line(p,1,-8,3,-11,'#268c64',1.3)
        for i,c in enumerate((BLUE,ROSE,MINT)):
            x = -5+4*i
            line(p,x,0,x+1,-1.8,c,1.2)


def token(p,actor,t):
    if actor=='moko':
        pad(p,0,5,t,.49)
        flower(p,0,-2,7,'#ffb2dd',8*sin(3*t))
    elif actor=='pinch':
        shell(p,0,1,1,-8)
        glint(p,6,-5,2.5+1.3*sin(t*5))
    elif actor=='wisp':
        letter(p,0,0,-10)
        glint(p,6,-6,3)
    elif actor=='thimble':
        button(p,0,0,VIOLET,15*t)
    elif actor=='echo':
        note(p,-4,6,VIOLET,-5)
        ring(p,2,-2,6,AQUA,1.4,-45,90)
        ring(p,2,-2,9,AQUA,1.2,-45,90)
    elif actor=='gloop':
        potion(p,0,0,1,-12)
    elif actor=='fern':
        flower(p,0,0,10,'#ff995e',12*t)
    elif actor=='lupe':
        bunting(p,0,0,ROSE,6*sin(2*t))
    elif actor=='snowman':
        flake(p,0,0,11,16*t)
    elif actor=='sundae':
        cupcake(p,0,1)



def guest(p, actor, x, y, t, k=1, angle=0, happy=False):
    """A visitor faces its host to the left, with a foot baseline at y+10."""
    with at(p,x,y,k,angle):
        flap = sin(t*14)
        shut = happy or t%2.4 < .115
        if actor=='moko':
            for i in (-1,1):
                gem(p,8*i,7,5,'#52b77d',3)
            gem(p,0,1,10,'#9cdb6b',8)
            oval(p,-1,5,6,3,CREAM,None)
            for i in (-1,1):
                gem(p,6*i,-5,5,'#a9eb72')
                oval(p,6*i-1,-5,3,3,CREAM,None)
            eyes(p,-1,-5,12,shut)
            thread(p,(-5,1),(-2,4),(2,1),INK,1.2)
        elif actor=='pinch':
            for i in range(3):
                x = 8*i-8
                line(p,x,4,x+2*flap,9,'#ffab61',2.7)
            gem(p,3,-1,10,'#c980f4')
            ring(p,4,-1,6,'#7f4caa',2,10,302)
            ring(p,4,-1,3,CREAM,1.4,180,255)
            gem(p,-7,3,7,'#ff854f',4)
            for i in (-1,1):
                line(p,-7,4,-8+3*i,-3,GOLD,2)
                gem(p,-8+3*i,-3,2.7,SNOW)
            eyes(p,-8,-3,6,shut)
        elif actor=='wisp':
            thread(p,(4,5),(25,13+4*flap),(18,-3),ROSE,1.6)
            gem(p,2,4,9,'#ac9cb2',6)
            for i in (-1,1):
                gem(p,6*i,-5,5,'#c5b9d5')
                oval(p,6*i,-5,3.2,3.2,'#ffb7ba',None)
            gem(p,-3,0,8,'#d5cee4',7)
            eyes(p,-5,-1,7,shut)
            gem(p,-10,2,2,ROSE)
            for j in (-1,1):
                line(p,-5,3,2,3+2*j,INK,.65)
        elif actor=='thimble':
            thread(p,(6,5),(19,1+5*flap),(14,-6+3*flap),'#ff9962',3.8)
            gem(p,1,3,8,'#ff9652',7)
            for i in (-1,1):
                shape(p,GOLD,(9*i,-3),(8*i,-13),(1*i,-6))
                gem(p,4*i,8,3,CREAM,2)
            gem(p,-1,-2,10,'#ffb95c',8)
            for i in (-1,0,1):
                line(p,-1+3*i,-9,-1+2*i,-6,RUST,1.3)
            eyes(p,-2,-2,8,shut)
            oval(p,-2,1,2.4,1.75,CREAM,None)
            oval(p,-2,.3,.95,.85,INK,None)
        elif actor=='echo':
            gem(p,0,0,10,'#ad795e',10)
            for i in (-1,1):
                shape(p,'#845e64',(7*i,-5),(10*i,-12),(1*i,-9))
                gem(p,5*i,-2,5.5,CREAM)
                with at(p,9*i,0,1,-i*(23+35*flap)):
                    gem(p,0,3,3,'#825469',7)
            eyes(p,-1,-2,9,shut)
            shape(p,GOLD,(-3,1),(1,1),(-1,5))
        elif actor=='gloop':
            gem(p,0,4,11,'#f8b92a',6)
            gem(p,-4,-3,7,'#ffe458')
            gem(p,-10,-2,5,'#ff8644',2)
            gem(p,4,3,6,'#ffe675',3)
            eyes(p,-5,-4,5,shut)
        elif actor=='fern':
            for i in (-1,1):
                with at(p,i*2,-3,1,i*(40+44*flap)):
                    gem(p,0,-5,4,SNOW,8)
            gem(p,1,1,10,GOLD,7)
            for i in (1,6):
                thread(p,(i,-5),(i+3,0),(i,7),INK,2.8)
            gem(p,-6,1,6,GOLD)
            eyes(p,-7,0,5,shut)
            for i in (-1,1):
                line(p,-7,-4,-7+i*4,-8,INK)
                oval(p,-7+i*4,-8,1.4,1.4,INK,None)
        elif actor=='lupe':
            thread(p,(5,5),(13,6),(16,-5+flap*5),CREAM,3.2)
            gem(p,2,5,8,SNOW,4)
            for i in (-1,1):
                line(p,4*i,4,4*i,9,CREAM,3)
                gem(p,8*i,-5,3.4,'#935241',6)
            gem(p,-2,-2,8,CREAM)
            oval(p,1,-3,4.2,4.6,'#eda05c',None)
            eyes(p,-3,-3,7,shut)
            gem(p,-6,0,2.5,INK,1.6)
            line(p,-3,2,-3,4+flap,ROSE,2.6)
            flower(p,5,-8,4,GOLD,t*25)
        elif actor=='snowman':
            for i in (-1,1):
                gem(p,i*4,8,4,GOLD,2)
                line(p,i*6,-2,i*11,3+3*flap,'#284567',3.4)
            gem(p,0,-1,8,'#32486a',10)
            oval(p,-1,3,6,5.5,SNOW,None)
            eyes(p,-1,-4,8,shut)
            shape(p,GOLD,(-6,-2),(1,-2),(-3,1))
            line(p,-7,0,7,0,'#fc5773',2)
            line(p,6,0,12,-3-2*flap,'#fc5773',2.4)
        else:
            for i in (-1,1):
                gem(p,6*i,-6,4,GOLD)
            gem(p,0,1,10,'#f3ac6b',9)
            for i in (-1,1):
                oval(p,5*i,4,5,4,CREAM,None)
                gem(p,4*i,7,2.3,'#ffd6a2',2)
            eyes(p,-1,-1,9,shut)
            oval(p,-1,1,1.3,1,ROSE,None)
