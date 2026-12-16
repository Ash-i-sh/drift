"""Meteor watch. A passing rock breaks into sparks and one recoverable star."""
from math import sin, cos, pi, atan2, degrees
from PySide6.QtCore import Qt, QRectF, QPointF
from PySide6.QtGui import QColor, QLinearGradient, QPen
from armour import interval, glow, pulse
from motion import lerp, smooth
from suit_views import disk, metal, panel


def streak(p,x,y,angle,r,t):
    p.save()
    p.translate(x,y)
    p.rotate(angle)
    for j in (-1,0,1):
        trail = QLinearGradient(-r*4,0,0,0)
        trail.setColorAt(0,QColor(255,82,25,0))
        trail.setColorAt(.7,QColor('#ff6932'))
        trail.setColorAt(1,QColor('#ffea8c'))
        extent = r*(4.4-abs(j)+.34*sin(31*t+j))
        panel(p,trail,(0,r*.8),(-extent*.37,r*(.8+j*.3)),(-extent,r*j),
              (-r*1.8,r*(-.55+j*.2)),(0,-r*.87),edge=None)
    p.restore()


def stone(p,x,y,r,t):
    p.save()
    p.translate(x,y)
    p.rotate(t*155)
    p.scale(r/16,r/16)
    ember = ('#ef9873','#985349','#462333','#251927')
    disk(p,(0,0),26,26,metal((0,0),26,('#fff391','#ffab3291','#00f8731d')))
    panel(p,metal((-8,-9),26,ember),(-14,-6),(-8,-14),(4,-16),(13,-9),(16,-1),
          (12,10),(4,16),(-7,13),(-16,5),edge='#ffbf68',width=1.2)
    for cx,cy,radius in ((-6,-6,4),(6,-3,3),(-3,7,3),(8,7,1.7),(-11,1,1.5)):
        disk(p,(cx,cy),radius,radius*.8,QColor('#ff9262'))
        disk(p,(cx,cy-.75),radius,radius*.84,metal((cx-1,cy+2),radius*1.5,
             ('#68302b','#2c1c24','#160f20')))
    panel(p,QColor('#f4874d'),(4,-15),(2,-6),(-1,-4),(1,0),(-3,-4),(0,-7),edge=None)
    p.restore()


def star(p,x,y,r,t):
    p.save()
    p.translate(x,y)
    p.rotate(9*sin(t*5))
    disk(p,(0,0),2.2*r,2.2*r,metal((0,0),2.2*r,('#ffffed','#acffb538','#00ffc539')))
    panel(p,metal((-r*.25,-r*.45),1.5*r,('#ffffd7','#ffdc58','#ff802b')),
          *((sin(i*pi/5)*r*(.54 if i%2 else 1),-cos(i*pi/5)*r*(.54 if i%2 else 1))
             for i in range(10)),edge='#fff2b1',width=.65)
    for side in (-1,1):
        disk(p,(r*side*.22,-r*.04),r*.073,r*.13,QColor('#56201c'))
    p.restore()


def draw_event(p,layer):
    hero = layer.s.hero
    if not hero.sprite_action or hero.sprite_action[0]!='meteor':
        return
    t = hero.sprite_action[1]
    hx,hy = hero.hand()
    x,y = layer.impact
    side = hero.face
    hit = 1.79
    if t < hit:
        # Accelerate along a curved entry. The tail follows the trajectory tangent.
        u = (t/hit)**1.55
        dx,dy = x-layer.start[0], y-layer.start[1]
        px,py = layer.start[0]+dx*u,layer.start[1]+dy*u*u
        r = 8+9*u
        streak(p,px,py,degrees(atan2(2*dy*u,dx)),r,t)
        stone(p,px,py,r,t)
        if t>.78:
            p.save()
            p.translate(px,py)
            p.rotate(-t*62)
            p.setOpacity(interval(t,.78,1.2))
            p.setBrush(Qt.NoBrush)
            p.setPen(QPen(QColor('#8ceeff'),1.1))
            for i in range(4):
                p.drawArc(QRectF(-24,-24,48,48),i*90*16,29*16)
            p.restore()
    if 1.52<t<1.99:
        p.save()
        p.setOpacity(interval(t,1.99,1.8))
        q = interval(t,1.52,hit)
        end = lerp(hx,x,q),lerp(hy,y,q)
        p.setPen(QPen(QColor(77,199,255,96),6,Qt.SolidLine,Qt.RoundCap))
        p.drawLine(QPointF(hx,hy),QPointF(*end))
        p.setPen(QPen(QColor('#ebffff'),1.6))
        p.drawLine(QPointF(hx,hy),QPointF(*end))
        pulse(p,(hx,hy),end)
        p.restore()
    dt = t-hit
    if 0 <= dt < 1.22:
        p.save()
        if dt<.53:
            r = 9+53*(1-(1-dt/.53)**2)
            p.setOpacity(1-dt/.53)
            glow(p,(x,y),r,1-dt/.53)
            p.setPen(QPen(QColor('#e4fbff'),2.2*(1-dt/.53)))
            p.setBrush(Qt.NoBrush)
            p.drawEllipse(QPointF(x,y),r,r)
        p.setOpacity(interval(dt,1.22,.56))
        for i in range(17):
            a = i*2.4
            v = 35+77*((i*.618)%1)
            px,py = x+dt*cos(a)*v,y+dt*sin(a)*v+62*dt*dt
            if i%4==0:
                stone(p,px,py,2.8+i*.12,t+i)
            else:
                disk(p,(px,py),1.4,.95,QColor('#ffd376' if i%2 else '#e6fbff'))
        p.restore()
    if 0 < dt and t<4.84:
        # Recover one ember. It arcs into the open hand, unfolds, then floats away.
        k = interval(t,hit,3.17)
        lift = interval(t,4.03,4.84)
        px = lerp(x,hx,k)+side*lift*32
        py = lerp(y,hy-22,k)-29*sin(k*pi)-67*lift+2*sin(7*t)
        p.save()
        p.setOpacity(interval(dt,0,.25)*(1-lift))
        if 2.54<t<4.25:
            p.setPen(QPen(QColor(137,234,255,150),1,Qt.DotLine))
            p.drawLine(QPointF(px,py),QPointF(hx,hy))
        star(p,px,py,5+6*smooth(k),t)
        p.restore()


def encounter(stage):
    from plays import Scenery
    b = stage.hero
    if (stage.right-b.x if b.face>0 else b.x-stage.left)<128:
        b.face *= -1
        stage.hang()
    side = b.face
    edge = stage.right-20 if side>0 else stage.left+20
    distance = min(116,abs(edge-b.x)*.67)
    impact = b.x+side*distance,max(44,b.y-66)
    start = b.x+side*min(268,abs(edge-b.x)),0
    x = min(impact[0],start[0],b.x)
    w = max(impact[0],start[0],b.x)-x
    layer = Scenery(stage,QRectF(x-165,-32,w+330,b.y+206),draw_event,
                    impact=impact,start=start)
    then = stage.clock
    hit = False
    while (t:=stage.clock-then)<5.23:
        b.sprite_action = ('meteor',t)
        if t>=1.79 and not hit:
            stage.gvx -= side*89
            hit = True
        yield 0
    layer.k.to = 0
    stage.idle()
    yield .25
