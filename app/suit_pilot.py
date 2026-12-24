"""Tony Stark, fitted to the existing pilot joints by build/tony/bake.py."""
import json
from functools import lru_cache
from math import cos, hypot, radians, sin
from pathlib import Path

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QImage, QLinearGradient, QPainterPath, QPen, QRadialGradient


# Also used by the portal opponents in suit_foes.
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


@lru_cache(maxsize=1)
def fitting():
    path = Path(__file__).with_name('tony-pilot.png')
    sheet = QImage(str(path))
    if sheet.isNull():
        raise OSError(path)
    data = json.loads(path.with_suffix('.json').read_text('utf8'))
    scale = data['scale']
    return {name: (QRectF(-px,-py,w,h),sheet.copy(x*scale,y*scale,w*scale,h*scale))
            for name,(x,y,w,h,px,py) in data['parts'].items()}


@lru_cache(maxsize=80)
def at_scale(name,density):
    # Prefilter fine hair and pinstripes once at each display scale.
    rect,image = fitting()[name]
    width = round(rect.width()*density)
    if width < image.width():
        image = image.scaledToWidth(width,Qt.SmoothTransformation)
    return rect,image


def place(p,name,at,angle,mirror=False):
    tr = p.deviceTransform()
    size = hypot(tr.m11(),tr.m12())
    density = .5 if size<=.5 else 1 if size<=1 else 2 if size<=2 else 4
    rect,image = at_scale(name,density)
    p.save()
    p.translate(*at)
    p.rotate(angle)
    if mirror:
        p.scale(-1,1)
    p.drawImage(rect,image)
    p.restore()


def neck(p,rig):
    # The shirt or the breastplate covers the base of the neck.
    p.save()
    p.translate(84,144)
    p.rotate(rig.lean)
    place(p,'neck',(0,-60),0)
    p.restore()


def head(p,rig):
    # Seat the chin at the collar. The face stays upright when he nods,
    # and follows a little of the torso's roll when he leans.
    p.save()
    p.translate(84,144)
    p.rotate(rig.lean)
    p.translate(0,-60)
    p.rotate(-.7*rig.lean)
    dip = 6.0 + .05*rig.scene.nod
    soft(p,0,dip-5,14,6,'#200e0a',196)
    place(p,'head',(0,dip),0)
    p.restore()


def forearm(p,joints,side):
    _,_,elbow,lower,wrist,hand,_ = joints
    opening = max(0.,min(1.,(abs(lower)-20)/38))
    place(p,'hand'+str(round(5*opening)),wrist,-hand,side>0)
    place(p,'cuff',elbow,-lower,side>0)


def sleeve(p,rig,side):
    # The fabric under the arm spans the moving sleeve and the coat.
    # Mirror about the shoulder so positive x always points at the chest.
    root,upper = rig.arms[side][:2]
    a = radians(side*(upper+rig.lean))
    x,y = 7*cos(a)-17*sin(a),7*sin(a)+17*cos(a)
    p.save()
    p.translate(*root)
    p.rotate(rig.lean)
    p.scale(-side,1)
    # Keep the inner end of the curve sewn to the coat as he spreads
    # his shoulders to meet the incoming plates.
    edge = rig.shoulder_offset-30
    seam = outline((-6,-3),(-5,-8.3,1,-7.6,12,-8.2),(17,24),(edge+5,24),
                   (edge,10,edge,7,x,y))
    lining = QRadialGradient(5,13,24)
    for at,colour in ((0,'#070914'),(.48,'#151a2b'),(.86,'#202637'),(1,'#353d51')):
        lining.setColorAt(at,QColor(colour))
    p.fillPath(seam,lining)
    p.restore()
    place(p,'sleeve',root,-upper,side>0)


def body(p,rig,covered=lambda index:False):
    """Drop each civilian part as its corresponding armour plate locks."""
    for side,(hip,thigh,knee,shin,ankle,toe) in rig.legs.items():
        n = int(side>0)
        tag = 'R' if n else 'L'
        if not covered(n):
            place(p,'shoe'+tag,ankle,-toe)
        if not covered(2+n):
            place(p,'shin'+tag,knee,-shin)
        if not covered(4+n):
            place(p,'thigh'+tag,hip,-thigh)
    for side,joints in rig.arms.items():
        n = int(side>0)
        if not covered(9+n):
            forearm(p,joints,side)
        if not covered(7+n):
            sleeve(p,rig,side)
    if not covered(6):
        place(p,'coat',(84,144),rig.lean)
