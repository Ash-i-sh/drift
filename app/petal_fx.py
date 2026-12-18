"""Registered blossom props. Body, hand and petal cues use the same clock."""
from math import cos, hypot, pi, radians, sin, tau
from PySide6.QtGui import QColor, QPainterPath
from motion import clamp
from sprite_adventures import ramp
from suit_fx import flare
from suit_views import disk


def _sakura():
    path=QPainterPath()
    path.moveTo(0.,.92)
    path.cubicTo(-1.28,.03,-.61,-1.43,0.,-.72)
    path.cubicTo(.65,-1.44,1.24,.04,0.,.92)
    return path


PETAL=_sakura()
PINK=tuple(QColor(c) for c in ('#ffe0ee','#ff82a5','#f7aec6','#fff4ec','#f67399'))


def petal(p,x,y,i,a,r):
    p.save()
    p.translate(x,y)
    p.rotate(a*57.296)
    p.scale(r*(.25+.75*abs(sin(1.5*a+i))),r)
    p.fillPath(PETAL,PINK[i%len(PINK)])
    p.restore()


def scatter(p,t,x,y,r=54,n=18,duration=.97):
    """Spin, drift and settle, with a fixed seed for smooth skipped frames."""
    if not 0<=t<duration:return
    u=t/duration
    p.save()
    p.setOpacity(p.opacity()*(1-ramp(u,.54,1)))
    for i in range(n):
        a=i*2.39996
        radius=r*(.43+.57*((i*19)%29)/29)*(1-(1-u)**3)
        px=x+cos(a)*radius+10*sin(a*3)*u*u
        py=y+sin(a)*radius+12*u*u-9*sin(pi*u)
        petal(p,px,py,i,a+u*(4+i%5),2.5+i%4*.75)
    p.restore()


def whirl(p,x,t,behind,reverse=False):
    if not 0<t<.92:return
    u=t/.92
    if reverse:u=1-u
    p.save()
    p.setOpacity(p.opacity()*ramp(u,0,.22)*(1-ramp(u,.53,1.)))
    if behind:
        flare(p,x,-42,69,'#f481ff',.63)
    for i in range(30):
        a=2.4*i+u*8
        if (cos(a)<0)!=behind:continue
        y=-7-(i%13)*6-43*u*u
        radius=14+27*u+11*sin(i*5+u*4)
        petal(p,x+radius*sin(a),y,i,i+u*5,3+2*cos(a)+i%4)
    p.restore()


class Bloom:
    """Locate a sculpted accessory by its flower and contact, at any stage scale."""
    def __init__(self,parts):
        self.parts=parts
        self.pivots={}
        for pose in range(1,13):
            key=f'frame-{72+pose:02d}'
            base=parts.point(key,'grip')
            tip=parts.point(key,'carry')
            if base and tip and parts.can(key):
                dx,dy=tip[0]-base[0],tip[1]-base[1]
                if hypot(dx,dy)>.8:
                    self.pivots[pose]=(key,base,dx,dy)

    def __call__(self,p,pose,x,y,angle,size,progress=1.):
        if progress<=0 or size<=0:return
        u=clamp(progress)
        pivot=self.pivots.get(pose)
        if not pivot:
            # An unrelated pack may declare an effect without its accessories.
            disk(p,(x,y),2.6*u,2.6*u,PINK[0])
            return
        key,base,dx,dy=pivot
        a=radians(angle)
        unit=size/hypot(dx,dy)
        bx=x-unit*(cos(a)*dx-sin(a)*dy)
        by=y-unit*(sin(a)*dx+cos(a)*dy)
        p.save()
        p.translate(bx,by)
        p.rotate(angle)
        if u<1:
            flare(p,0,0,9,'#ff9bb7',sin(pi*u))
            p.setOpacity(p.opacity()*min(1,u*4))
        p.scale(unit*u,unit*u)
        p.translate(-base[0],-base[1])
        self.parts.draw(p,key)
        p.restore()

