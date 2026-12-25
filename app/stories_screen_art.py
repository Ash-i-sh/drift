"""Small vector props for the screen stories, drawn in logical pixels."""
from math import sin, cos, pi, exp
from PySide6.QtCore import Qt, QPointF, QRectF
from PySide6.QtGui import QColor, QPainterPath, QPen, QLinearGradient, QRadialGradient
from art import col
from motion import clamp, smooth, lerp
from suit_fx import line, ring, tile, flare, burst

INK='#182239'
NIGHT='#101831'
ICE='#b9f5ff'
BLUE='#57bbff'
PINK='#ff689d'
MINT='#56f1c2'
GOLD='#ffbe4b'
CREAM='#fff4cd'
WHITE='#fffeff'
PURPLE='#b78bff'
RED='#f35557'


def ease(t,a,b):
    return smooth((t-a)/(b-a))


def gate(t,a,b,edge=.22):
    return ease(t,a,a+edge)*ease(t,b,b-edge)


def recoil(t,speed=17):
    return sin(t*speed)*exp(-5.8*t) if 0<t<1.35 else 0.


def arc(a,b,u,height):
    return lerp(a[0],b[0],u),lerp(a[1],b[1],u)-4*height*u*(1-u)


def gradient(y1,y2,*inks):
    g=QLinearGradient(0,y1,0,y2)
    for i,c in enumerate(inks):
        g.setColorAt(i/(len(inks)-1),QColor(c))
    return g


def brush(p,c,edge=None,w=.95):
    p.setBrush(QColor(c) if isinstance(c,str) else c if c is not None else Qt.NoBrush)
    p.setPen(QPen(QColor(edge),w,Qt.SolidLine,Qt.RoundCap,Qt.RoundJoin) if edge else Qt.NoPen)


def oval(p,x,y,rx,ry,c,edge=None,w=.95):
    if rx<=0 or ry<=0:return
    brush(p,c,edge,w)
    p.drawEllipse(QRectF(x-rx,y-ry,rx*2,ry*2))


def dot(p,x,y,r,c,edge=None,w=.95):
    oval(p,x,y,r,r,c,edge,w)


def ball(p,x,y,r,c):
    if r<=0:return
    g=QRadialGradient(x-r*.25,y-r*.42,r*1.6)
    g.setColorAt(0,QColor(c).lighter(150))
    g.setColorAt(.45,QColor(c))
    g.setColorAt(1,QColor(c).darker(220))
    dot(p,x,y,r,g)
    oval(p,x-r*.32,y-r*.46,r*.24,r*.13,col(WHITE,.8))


def path(p,points,c=None,edge=None,w=1):
    """Chain line segments, quadratic and cubic curves without polygon seams."""
    curve=QPainterPath(QPointF(*points[0]))
    for point in points[1:]:
        if len(point)==2:curve.lineTo(*point)
        elif len(point)==4:curve.quadTo(*point)
        else:curve.cubicTo(*point)
    if c is not None:curve.closeSubpath()
    brush(p,c,edge,w)
    p.drawPath(curve)


def place(p,x,y,a=0,z=1,opacity=1):
    p.save()
    p.translate(x,y)
    if a:p.rotate(a)
    if z!=1:p.scale(z,z)
    if opacity!=1:p.setOpacity(p.opacity()*clamp(opacity))


def sparkle(p,x,y,r,c=CREAM):
    if r<.25:return
    path(p,[(x,y-r),(x+r*.19,y-r*.17),(x+r*.78,y),(x+r*.19,y+r*.17),
            (x,y+r),(x-r*.19,y+r*.17),(x-r*.78,y),(x-r*.19,y-r*.17)],c)


def stars(p,t,x,y,span,height,ink=CREAM,n=15):
    for i in range(n):
        a=sin(3*t+1.7*i)
        sparkle(p,x+span*sin(2.4*i),y+height*sin(i*7.6),.5+3.2*a*a,ink)


def eyes(p,t,x,y,d=4,r=1.5,c=INK):
    b=1-.87*max(0,cos(2.7*t))**94
    for k in (-1,1):
        oval(p,x+k*d,y,r,r*b*1.25,c)
        if b>.5:dot(p,x+k*d+r*.22,y-r*.38,r*.35,WHITE)


def lens(p,t):
    line(p,-2.8,3.5,-8.5,9.5,INK,5.7)
    line(p,-2.8,3.5,-8.5,9.5,GOLD,3.25)
    dot(p,2,-2,8.1,INK)
    dot(p,2,-2,6.7,gradient(-9,6,col(ICE,.82),col(BLUE,.32)),GOLD,1.5)
    ring(p,2,-2,4.6,WHITE,1.5,80+18*sin(2*t),62)
    sparkle(p,7,-6,2.3+sin(t*4))


def compass(p,t):
    dot(p,0,0,9.6,NIGHT,ICE)
    ring(p,0,0,7,BLUE,1,20,138)
    ring(p,0,0,7,BLUE,1,200,138)
    place(p,0,0,22+18*sin(1.8*t))
    path(p,[(0,-11),(3,0),(0,11),(-3,0)],PINK)
    path(p,[(0,-11),(3,0),(-3,0)],CREAM)
    p.restore()
    dot(p,0,0,1.7,WHITE,INK)


def power_cell(p,t):
    for x in (-6,0,6):line(p,x,4,x,10,ICE,2.2)
    tile(p,-10,-9,20,17,4,'#405da1',ICE)
    tile(p,-7,-6,14,11,3,INK)
    for i,c in enumerate((MINT,ICE,BLUE)):
        k=.55+.41*sin(t*4-i)
        line(p,-4+4*i,2,-4+4*i,1-6*k,c,2.25)
    dot(p,6.5,-8,1.3,RED)


def tape(p,t):
    tile(p,-11,-7.3,22,14.6,2.2,INK,CREAM)
    tile(p,-9.4,-5.7,18.8,9,1.6,PINK)
    tile(p,-7,-2.7,14,5.1,2.4,NIGHT)
    for x in (-4.5,4.5):
        dot(p,x,0,2.2,CREAM)
        line(p,x,0,x+1.5*sin(5*t),1.5*cos(5*t),NIGHT,1.5)
    path(p,[(-7,7),(-5.2,4.5),(5.2,4.5),(7,7)],ICE)


def atom(p,t):
    for i in range(3):
        place(p,0,0,60*i+8*t)
        oval(p,0,0,11,4,None,(MINT,ICE,BLUE)[i],1.15)
        a=t*2.75+i*2.1
        dot(p,11*cos(a),4*sin(a),1.75,CREAM)
        p.restore()
    ball(p,0,0,3.8,PINK)


def spray(p,t):
    tile(p,-3,-10,6,3,1,ICE,INK)
    tile(p,-5,-7,10,17,2.5,INK,WHITE)
    tile(p,-5,-4,10,10,1,PURPLE)
    path(p,[(2,-5),(-3,1),(-.5,1),(-2,6),(3,-1),(.5,-1)],CREAM)
    for i in range(3):
        dot(p,5+i*2,-8+1.7*sin(t*6+i*2),1.45-i*.2,(PINK,BLUE,MINT)[i])


def balance(p,t,tilt=None):
    if tilt is None:tilt=9*sin(2*t)
    line(p,0,-6,0,8,INK,3.6)
    line(p,0,-6,0,8,GOLD,2)
    tile(p,-6,7,12,2.6,1.2,GOLD,INK)
    a=tilt*pi/180
    for k in (-1,1):
        x,y=7*k*cos(a),-5+7*k*sin(a)
        line(p,0,-5,x,y,GOLD,1.6)
        path(p,[(x-4,y+7),(x,y),(x+4,y+7)],None,CREAM,1.1)
        path(p,[(x-4.5,y+6),(x,y+13),(x+4.5,y+6)],GOLD,INK,.5)
    ball(p,0,-6.2,2.5,CREAM)


STONES=(PURPLE,BLUE,RED,'#ff8c39',GOLD,MINT)


def stones(p,t):
    dot(p,0,0,8.5,NIGHT,GOLD)
    for i,colour in enumerate(STONES):
        a=i*pi/3+t
        ball(p,7*cos(a),7*sin(a),2.6,colour)
    sparkle(p,0,0,3.5)


def cobweb(p,t):
    """Stitch the spokes first, then fill the scalloped rings from the centre."""
    for i in range(8):
        a=i*pi/4
        s=9*ease(t,.05*i,.05*i+.48)
        line(p,0,0,s*cos(a),s*sin(a),WHITE,.48)
        for j in range(3):
            u=ease(t,.81+j*.4+.05*i,.88+j*.4+.05*i)
            if u<=0:continue
            r=2.5+2.65*j
            b=a+u*pi/4
            mid=(a+b)/2
            path(p,[(r*cos(a),r*sin(a)),(r*.68*cos(mid),r*.68*sin(mid),r*cos(b),r*sin(b))],None,ICE,.32)


def web_badge(p,t):
    dot(p,0,0,9.7,'#b51232',NIGHT)
    cobweb(p,2.2)
    sparkle(p,5,-5,1.8+.6*sin(t*5))


def signet(p,t):
    from doom_fx import seal
    seal(p,(0,0),11,t)


def butterfly(p,t):
    from scarlet_fx import wings
    wings(p,(0,0),11,t)


def mandala(p,t):
    from portal_fx import compass
    compass(p,(0,0),11,t)


def shield(p,t):
    path(p,[(-14,-4),(-8,-10),(8,-10),(14,-4),(0,12),(-14,-4)],RED,GOLD,1.5)
    path(p,[(7,-5),(-4,-6),(-6,-3),(5,0),(0,5),(-3,3)],None,CREAM,2)
    sparkle(p,7,-9,2+sin(t*4))


def thunderbolt(p,t):
    path(p,[(-1,-12),(8,-12),(2,-2),(9,-2),(-6,13),(-2,2),(-10,2),(-1,-12)],'#63dcff',CREAM,1.3)
    sparkle(p,7,-9,2+sin(t*4))


ICONS={'thor':thunderbolt,'superman':shield,'doctor-strange':mandala,'scarlet-witch':butterfly,'doctor-doom':signet,'batman':lens,'spider-man-stark':web_badge,'thanos':stones,'princess-leia':compass,'r2-d2':power_cell,
       'marty-mcfly':tape,'walter-white':atom,'jesse-pinkman':spray,'saul-goodman':balance}


def icon(p,actor_id,t):
    p.save()
    ICONS[actor_id](p,t)
    p.restore()
