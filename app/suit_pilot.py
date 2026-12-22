"""Pip Arden, the pilot inside the armour: an original character with copper curls, goggles and a mustard flight suit.

Drawn in the suit's 240-high model space, so the plates close exactly over the figure."""
from math import atan2, degrees, hypot, sin
from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QLinearGradient, QPainterPath, QPen, QRadialGradient

SKIN = ('#f0bd96','#cf9069','#8f563c')
HAIR = ('#e2965a','#a9532a','#5c2715')
SUIT = ('#f2cb6b','#c98f2b','#754a14')
CUFF = ('#fbf1da','#d9c8a4','#8f7d5c')
BOOT = ('#a66f4b','#6d412a','#331b12')
STRAP = ('#6f8069','#41503f','#1f281f')
SEAM = '#7a5118'


def tone(colour, alpha):
    c = QColor(colour)
    c.setAlpha(alpha)
    return c


def shade(x, y, x2, y2, colours):
    g = QLinearGradient(x,y,x2,y2)
    for i,c in enumerate(colours):
        g.setColorAt(i/(len(colours)-1),QColor(c))
    return g


def outline(start, *nodes):
    path = QPainterPath(QPointF(*start))
    for n in nodes:
        if len(n) == 2:path.lineTo(*n)
        elif len(n) == 4:path.quadTo(*n)
        else:path.cubicTo(*n)
    return path


def shape(p, fill, edge, start, *nodes, width=.8):
    path = outline(start,*nodes)
    path.closeSubpath()
    p.setPen(QPen(QColor(edge),width,Qt.SolidLine,Qt.RoundCap,Qt.RoundJoin) if edge else Qt.NoPen)
    p.setBrush(fill)
    p.drawPath(path)
    return path


def stroke(p, colour, width, start, *nodes):
    p.setPen(QPen(QColor(colour),width,Qt.SolidLine,Qt.RoundCap,Qt.RoundJoin))
    p.setBrush(Qt.NoBrush)
    p.drawPath(outline(start,*nodes))


def dot(p, x, y, w, h, fill, edge=None, width=.8):
    p.setPen(QPen(QColor(edge),width) if edge else Qt.NoPen)
    p.setBrush(fill)
    p.drawEllipse(QPointF(x,y),w,h)


def soft(p, x, y, w, h, colour, alpha):
    """A patch of light or shadow without an edge."""
    p.save()
    p.translate(x,y)
    p.scale(1,h/w)
    g = QRadialGradient(0,0,w)
    g.setColorAt(0,tone(colour,alpha))
    g.setColorAt(1,tone(colour,0))
    dot(p,0,0,w,w,g)
    p.restore()


def limb(p, a, b, top, end, colours, folds=0):
    """A tapered round sleeve, lit from the upper left, with creases near its far end."""
    dx,dy = b[0]-a[0],b[1]-a[1]
    length = hypot(dx,dy) or 1.
    p.save()
    p.translate(*a)
    p.rotate(degrees(atan2(dy,dx))-90)
    r,q = top/2,end/2
    lit = 1 if dy >= 0 else -1
    fill = shade(-r*lit,0,r*lit,0,(colours[1],colours[0],colours[1],colours[2]))
    shape(p,fill,colours[2],(-r,0),(-r,-r*1.3,r,-r*1.3,r,0),(r*1.04,length*.45,q,length),(q,length+q*1.3,-q,length+q*1.3,-q,length),(-r*1.04,length*.45,-r,0))
    for i in range(folds):
        y = length*(.94-.15*i)
        w = q*(.92-.18*i)
        side = -1 if i%2 else 1
        stroke(p,tone(colours[2],150),.8,(-w*side,y),(0,y+2.6,w*.35*side,y-1))
    p.restore()


def curl(p, x, y, r, turn):
    dot(p,x,y,r,r,shade(x-r*.7,y-r,x+r*.7,y+r,HAIR),tone(HAIR[2],190),.7)
    for k,alpha in ((.62,150),(.3,120)):
        p.setPen(QPen(tone('#f6bd84',alpha),.9,Qt.SolidLine,Qt.RoundCap))
        p.setBrush(Qt.NoBrush)
        p.drawArc(QRectF(x-r*k,y-r*k,2*r*k,2*r*k),int((70+turn)*16),int(125*16))


def head(p, neck, angle, t):
    p.save()
    p.translate(*neck)
    p.rotate(angle)
    blink = (t%3.4) < .13
    look = 1.1*sin(t*1.1)
    # Curls behind the face. Everything stays inside the outline of the helmet.
    for i,(x,y,r) in enumerate(((-23,-39,6),(23,-39,6),(-24.5,-49,7),(24.5,-49,7),(-20,-60,8),(20,-60,8),(-10,-68,8.5),(10,-68,8.5),(0,-70,8.5))):
        curl(p,x,y,r,i*37)
    # Neck with the shadow of the jaw, then ears.
    shape(p,shade(-9,0,9,0,(SKIN[1],SKIN[0],SKIN[1],SKIN[2])),SKIN[2],(-8.5,-12),(-8,-2,-11,5),(11,5),(8,-2,8.5,-12))
    soft(p,0,-5,12,6,SKIN[2],190)
    for side in (-1,1):
        shape(p,shade(side*20,-38,side*26,-24,SKIN),SKIN[2],(side*21,-37),(side*27.5,-41,side*26.5,-31),(side*25.5,-23,side*20.5,-25))
        stroke(p,tone(SKIN[2],170),.8,(side*23,-35),(side*25.6,-34,side*23.4,-28))
    # A long adult face: cheekbones, a tapered jaw and a level chin.
    face = shape(p,shade(-20,-62,19,-2,SKIN[:2]+(SKIN[1],)),SKIN[2],(-22.5,-46),(-23,-31,-20.5,-24),(-18,-13,-9,-5.5),(-5,-2.5,0,-2.5),(5,-2.5,9,-5.5),(18,-13,20.5,-24),(23,-31,22.5,-46),(20,-64,0,-65),(-20,-64,-22.5,-46))
    p.save()
    p.setClipPath(face)
    soft(p,21,-26,12,24,SKIN[2],120)
    soft(p,0,-57,25,9,SKIN[2],130)
    soft(p,-11,-25,8,6,'#ffd9b8',130)
    for side in (-1,1):
        soft(p,side*12,-21,6.5,4.5,'#c9614a',62)
        soft(p,side*9.4,-36.5,7.5,4.2,SKIN[2],85)
    soft(p,0,-7.6,7,3,SKIN[2],80)
    p.restore()
    # Eyes: lids, a shaded white, a ringed iris and a small light.
    for side in (-1,1):
        x = side*9.4
        shape(p,QColor(HAIR[1]),None,(x-side*5.4,-41.4),(x+side*1,-45.4,x+side*6.4,-42),(x+side*1,-43.2,x-side*5.4,-39.6))
        if blink:
            stroke(p,'#4b2a1e',1.2,(x-4.8,-34),(x,-32,x+4.8,-34))
            continue
        eye = outline((x-side*4.8,-33.4),(x-side*.5,-38.8,x+side*5.2,-34.6),(x+side*.6,-30.2,x-side*4.8,-33.4))
        eye.closeSubpath()
        p.setPen(Qt.NoPen)
        p.setBrush(shade(x,-38,x,-31,('#cfc3ba','#fffaf4','#f3e8de')))
        p.drawPath(eye)
        p.save()
        p.setClipPath(eye)
        dot(p,x+look,-34.3,2.9,3.1,shade(x,-37.4,x,-31,('#1f5138','#5fb07e')),'#16382a',.6)
        dot(p,x+look,-34.3,1.35,1.5,QColor('#0c1712'))
        dot(p,x+look-1,-35.5,.75,.75,QColor('#ffffff'))
        p.restore()
        stroke(p,'#3d2018',1.25,(x-side*4.9,-33.3),(x-side*.5,-39,x+side*5.4,-34.8))
        stroke(p,tone(SKIN[2],150),.6,(x-side*3.4,-37.2),(x,-40.4,x+side*4.8,-37.4))
        stroke(p,tone(SKIN[2],130),.6,(x-side*3.4,-31.4),(x,-29.8,x+side*4,-31.8))
    # Nose: a bridge, a lit tip and its wings.
    stroke(p,tone(SKIN[2],110),.8,(2.4,-35),(3.4,-28,3.2,-24.4))
    soft(p,-.4,-24,3,3,'#ffe2c6',170)
    stroke(p,tone(SKIN[2],220),.95,(-3.3,-23),(-2.6,-21,-.9,-21.6),(.4,-20.6,1.4,-21.6),(3,-21,3.5,-23.2))
    for x,y in ((-15,-25),(-12,-23),(-9.6,-25.6),(9.8,-25.4),(12.4,-23),(15.2,-25.2)):
        dot(p,x,y,.55,.5,tone(SKIN[2],130))
    # A closed, confident smile.
    shape(p,QColor('#c26f5b'),None,(-7,-13.8),(-2.5,-15.6,0,-14.8),(2.5,-15.6,7.4,-14.6),(1,-9.2,-7,-13.8))
    stroke(p,'#6e3024',1,(-7.6,-14.2),(0,-11.6,8,-15.2))
    soft(p,0,-11.6,3.6,1.2,'#ffd2bd',130)
    stroke(p,tone(SKIN[2],120),.7,(8.6,-17.4),(10.2,-15,9,-13))
    # The strap, the goggles pushed up on it, and curls falling over both.
    shape(p,shade(0,-57,0,-49,STRAP),STRAP[2],(-23.6,-52),(0,-60,23.6,-52),(24,-46.8),(0,-54.4,-24,-46.8))
    for side in (-1,1):
        x = side*8.6
        dot(p,x,-54.6,8,6.3,shade(x-6,-61,x+6,-48,('#cbb489','#8a6c3d','#46331a')),'#2b1f10',.8)
        glass = QRadialGradient(x-2,-57,9)
        for at,c in ((0,'#e9fff1'),(.45,'#7fc3a0'),(1,'#1f4b3d')):glass.setColorAt(at,QColor(c))
        dot(p,x,-54.6,5.9,4.4,glass,'#2b1f10',.6)
        stroke(p,tone('#ffffff',190),1,(x-3.6,-55.4),(x-2.6,-57.8,x+.2,-58))
    stroke(p,'#2b1f10',1.8,(-1.2,-55.2),(0,-56.2,1.2,-55.2))
    for i,(x,y,r) in enumerate(((-15,-64.5,6),(15,-64.5,6),(-5.4,-67,6.4),(5.6,-66.6,6.2))):
        curl(p,x,y,r,80+i*53)
    p.restore()


def leg(p, joints, side):
    hip,_,knee,_,ankle,toe = joints
    limb(p,hip,knee,22,17,SUIT,1)
    limb(p,knee,ankle,17,14,SUIT,2)
    p.save()
    p.translate(*ankle)
    p.rotate(-toe)
    out = side*2.6
    shape(p,shade(-9,0,10,20,BOOT),BOOT[2],(-7.6,-4),(7.6,-4),(7.4,7,10+max(0,out),13),(11.4+max(0,out),17,11+max(0,out),19.4),
          (-11+min(0,out),19.4),(-11.4+min(0,out),17,-10+min(0,out),13),(-7.4,7,-7.6,-4))
    shape(p,QColor('#22150f'),None,(-11.4+min(0,out),18.6),(11.4+max(0,out),18.6),(11+max(0,out),22),(-11+min(0,out),22))
    shape(p,shade(-8,0,8,0,(CUFF[1],CUFF[0],CUFF[2])),CUFF[2],(-8.4,-6),(0,-4,8.4,-6),(8.2,-1),(0,1,-8.2,-1))
    for y in (4.5,8.5,12.5):
        stroke(p,tone(CUFF[1],220),1,(-3.4,y),(0,y+1.6,3.4,y))
    soft(p,-4,14,5,3,'#e0a47c',110)
    p.restore()


def arm(p, joints, side):
    root,_,elbow,_,wrist,hand,palm = joints
    limb(p,elbow,wrist,11.4,8.4,SKIN)
    p.save()
    p.translate(*palm)
    p.rotate(-hand)
    if side > 0:p.scale(-1,1)
    shape(p,shade(-6,-6,6,8,SKIN),SKIN[2],(-4,-8),(-7,-2,-5.8,4),(0,6.4,5.8,4),(7,-2,4,-8))
    for i,(x,length) in enumerate(((-4.4,8),(-1.5,9.6),(1.5,9.2),(4.3,7.4))):
        limb(p,(x,3.4),(x*1.22,3.4+length*.62),3,2.4,SKIN)
    limb(p,(5.2,-2),(9.2,3.4),3.3,2.6,SKIN)
    stroke(p,tone(SKIN[2],130),.7,(-3.4,-1),(0,1.8,3.6,-1.2))
    p.restore()
    limb(p,root,elbow,18,14.4,SUIT,2)
    dx,dy = wrist[0]-elbow[0],wrist[1]-elbow[1]
    limb(p,(elbow[0]+dx*.02,elbow[1]+dy*.02),(elbow[0]+dx*.13,elbow[1]+dy*.13),15.6,15,CUFF)


def body(p, rig, covered=lambda index:False):
    """A flight suit with a collar, a zip and pockets. A part that is covered by its plates is left out."""
    p.save()
    for side,joints in rig.legs.items():
        n = int(side==1)
        if not (covered(4+n) and covered(2+n) and covered(n)):
            leg(p,joints,side)
    chest = covered(6)
    if not chest:
        p.save()
        p.translate(84,144)
        p.rotate(rig.lean)
        p.translate(-84,-144)
        trunk = shape(p,shade(56,96,114,150,SUIT),SUIT[2],(73,83),(62,86,51,91),(47,97,52,104),(59,112,60,122),(59,134,59,148),(60,160,84,162),(108,160,109,148),(109,134,108,122),(109,112,116,104),(121,97,117,91),(106,86,95,83))
        p.setClipPath(trunk)
        soft(p,72,104,17,14,'#ffe6a0',120)
        soft(p,106,126,13,34,SUIT[2],120)
        soft(p,84,133,30,5,SUIT[2],110)
        for a,c,b in (((61,121),(70,125),(74,121)),((107,120),(99,126),(94,122)),((62,150),(72,146),(78,151)),((106,151),(97,146),(90,152))):
            stroke(p,tone(SUIT[2],120),.9,a,(*c,*b))
        stroke(p,tone(SEAM,210),1.8,(84,96),(84.6,128,84,160))
        stroke(p,tone('#f4e3b4',190),.6,(84,96),(84.6,128,84,160))
        for x in (66,90):
            shape(p,shade(x,106,x+13,120,SUIT),tone(SEAM,220),(x,107),(x+12.5,107),(x+12.5,118),(x+6.2,120.6,x,118),width=.7)
            shape(p,shade(x,105,x,112,SUIT),tone(SEAM,220),(x-.6,105.6),(x+13,105.6),(x+13,109.6),(x+6.2,113,x-.6,109.6),width=.7)
            dot(p,x+6.2,109.6,.9,.9,QColor(CUFF[1]))
        shape(p,shade(0,135,0,143,STRAP),STRAP[2],(57,135.4),(84,138.6,111,135.4),(111,142),(84,145.2,57,142))
        shape(p,shade(79,135,89,146,('#f3e2b2','#b18d48','#5d431b')),'#3b2a10',(79.4,136),(88.6,136),(88.6,145.4),(79.4,145.4))
        p.setClipping(False)
        # The open collar.
        shape(p,QColor(SKIN[1]),SKIN[2],(76,83),(84,97),(92,83))
        for side in (-1,1):
            shape(p,shade(84-9,80,84+9,98,CUFF),CUFF[2],(84+side*10,81),(84+side*17,86,84+side*13,95),(84+side*6,93,84,99),(84+side*5,90,84+side*10,81))
        p.restore()
    for side,joints in rig.arms.items():
        n = int(side>0)
        if not (covered(7+n) and covered(9+n)):
            arm(p,joints,side)
    p.restore()
