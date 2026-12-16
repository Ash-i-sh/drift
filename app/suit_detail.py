"""Moving suit fittings, articulated glove inserts and the dark service chassis."""
from math import sin, cos, pi
from PySide6.QtCore import Qt, QPointF, QRectF
from PySide6.QtGui import QColor, QPen, QLinearGradient, QPainter
from armour import joint, glow, interval, pin
from suit_views import views, disk, metal, panel, RUBY
from motion import clamp, lerp

STEEL = ('#e6fcff','#526780','#20283b','#0a101c')


def liner(p,neck,angle,t):
    p.save()
    p.translate(*neck)
    p.rotate(angle)
    disk(p,(0,-34),27,31,metal((-16,-56),54,STEEL),'#131728')
    for i in range(3):
        panel(p,QColor('#283548'),(-19,-34+i*8),(20,-34+i*8),(13,-28+i*8),(-15,-28+i*8),
              edge='#0b1220',width=1.6)
    for x in (-11,11):
        disk(p,(x,-34),7,7,QColor('#091628'))
        disk(p,(x+sin(t*3)*1.2,-34),3.4,3.4,QColor('#82edff'))
    p.restore()


def fingers(p,pivot,angle,side,amount,t,explicit):
    """Three little red links curl around an object in sequence, thumb opposing."""
    p.save()
    p.translate(*pivot)
    p.rotate(27*side-angle)
    if side>0:p.scale(-1,1)
    disk(p,(-4,8),12,12,metal((-8,1),21,RUBY),'#471016')
    for j in range(5):
        p.save()
        p.translate(*[(-10,3),(-13,11),(-9,16),(-4,17),(2,15)][j])
        p.rotate((110,41,25,9,-5)[j])
        curl = explicit[j] if explicit else clamp(amount*1.3-.075*j+.035*sin(8*t+j))
        for i in range(3):
            p.rotate(-curl*(26+18*i))
            length = (4.1,4.4,5.,4.8,3.6)[j]-i*.65
            p.setPen(QPen(QColor('#4e0f19'),.7))
            p.setBrush(metal((-1,1),6,RUBY))
            p.drawRoundedRect(QRectF(-2.6,-1.6,5.2,length+2),1.8,1.8)
            p.translate(0,length)
        p.restore()
    disk(p,(-4,8),5.2,5.2,metal((-4,7),6,('#ffffff','#acebff','#437192')))
    p.restore()


def chassis(p,rig):
    p.save()
    p.setPen(QPen(QColor('#101928'),15,Qt.SolidLine,Qt.RoundCap))
    for arm in rig.arms.values():
        for i in (0,2):p.drawLine(QPointF(*arm[i]),QPointF(*arm[i+2]))
    for leg in rig.legs.values():
        for i in (0,2):p.drawLine(QPointF(*leg[i]),QPointF(*leg[i+2]))
    p.setPen(Qt.NoPen)
    p.setBrush(metal((67,110),65,STEEL))
    p.drawRoundedRect(QRectF(60,85,48,71),18,13)
    for y in (122,132,142):
        p.fillRect(QRectF(68,y,32,2),QColor('#77899c'))
    disk(p,(84,108),7,7,QColor('#93ebff'))
    p.restore()


def render(p,rig,s):
    p.setOpacity(p.opacity()*clamp(s.alpha))
    t=s.t
    building = s.assembly is not None
    if building:
        chassis(p,rig)
    def plate(name,at,angle,flip=False,index=0):
        if building:
            delay = index*.057
            u = 1-interval(s.assembly,delay,delay+.255)
            sign = -1 if at[0]<84 else 1
            at = at[0]+sign*(141+index%3*44)*u,at[1]+(-1 if index%2 else 1)*106*u
            angle += sign*u*90
            p.save()
            p.setOpacity(p.opacity()*clamp(1.4-1.4*u))
            if .035<u<.14:glow(p,at,31,.76)
        rig.plates.place(p,name,at,angle,flip)
        if building:p.restore()

    if s.helmet<1 or building:liner(p,rig.neck,rig.head,t)
    for side,(hip,thigh,knee,shin,ankle,toe) in rig.legs.items():
        suffix = '-r' if side==1 else ''
        n = int(side==1)
        joint(p,hip,13)
        plate('thigh'+suffix,hip,(-2 if n else -4)-thigh,index=4+n)
        joint(p,knee,11)
        plate('shin'+suffix,knee,(-2 if n else 9)-shin,index=2+n)
        joint(p,ankle,9)
        plate('boot'+suffix,ankle,-toe,index=n)
        jet = s.jets[side] if s.jets else s.thrust
        if jet>.02:glow(p,(ankle[0],ankle[1]+14),20,jet*.66)
    plate('chest',(84,144),rig.lean,index=6)
    for side,(root,upper,elbow,lower,wrist,hand,palm) in rig.arms.items():
        right = side>0
        n = int(right)
        joint(p,root,12)
        plate('bicep',root,side*15-upper,right,7+n)
        plate('cap',root,rig.lean*.6-upper*.21,right,7+n)
        joint(p,elbow,10)
        p.save()
        if right:
            if s.glove < 1:
                p.setPen(QPen(QColor('#344756'),10,Qt.SolidLine,Qt.RoundCap))
                p.drawLine(QPointF(*elbow),QPointF(*wrist))
                p.setPen(Qt.NoPen)
                disk(p,wrist,8,8,metal(wrist,8,STEEL))
            p.setOpacity(p.opacity()*clamp(s.glove))
        plate('gauntlet',elbow,side*31-lower,right,9+n)
        if not building:joint(p,wrist,8)
        if rig.seal and not right:
            plate('fist',wrist,-165-hand)
        elif right and (s.fold or s.fingers is not None):
            fingers(p,wrist,hand,side,s.fold,t,s.fingers)
        else:
            plate('palm',wrist,side*27-hand,right,9+n)
        p.restore()
    p.save()
    p.setOpacity(p.opacity()*clamp(s.helmet))
    if building:
        plate('helmet',rig.neck,rig.head,index=13)
    else:
        p.translate(*rig.neck)
        p.rotate(rig.head)
        views(rig.parts).face(p,rig.visor,s.eyes_closed)
    p.restore()
    if s.dim>0:
        p.save()
        p.setOpacity(p.opacity()*clamp(s.dim))
        disk(p,pin((84,107),rig.lean),9,9,metal((83,104),11,STEEL))
        p.translate(*rig.neck)
        p.rotate(rig.head)
        for side in (-1,1):
            disk(p,(side*16,-36),10,4,QColor('#201c26'))
        p.restore()
    if rig.charge:
        glow(p,rig.arms[1][-1],26,clamp(rig.charge))
