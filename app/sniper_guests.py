"""Crew comedy, sampled on the sharpshooter's animation clock."""
from math import atan2, cos, degrees, hypot, pi, radians, sin

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QPainter, QPainterPath, QPen

from crew_fx import _jump, _pose, _ramp, _steps, _sweat, _tug
from motion import clamp, lerp, settle, smooth
from suit_fx import burst, flare, line
from suit_views import disk, metal, panel
from treasure_fx import _gleam, _wash


def _insect(p,t,x,y,flight):
    """A horned jewel beetle. Fold the wings before planting all six feet."""
    p.save()
    p.translate(x,y)
    p.rotate(17*flight*sin(7*t))
    for side in (-1,1):
        for j in range(-1,2):
            dx=side*3.4
            dy=j*2
            line(p,dx,dy,side*(5.8+j),dy+2+flight*sin(31*t+j),'#112331',.83)
        angle=side*(27+16*cos(t*59))
        if flight>.04:
            p.save()
            p.rotate(angle)
            p.scale(flight,flight)
            disk(p,(0,-7),2.8,6.3,QColor('#a6caffff'),'#bdf6ed')
            line(p,0,-2,0,-12,'#ecffdc',.51)
            p.restore()
    line(p,-4,-1,-7,-1,'#142241',1.7)
    for dx in (-1,1):
        line(p,-7,-1,-8+dx*1.8,-4,'#182a3e',1.2)
    disk(p,(-3,-1),3,3,QColor('#103b52'),'#b1e54c')
    disk(p,(-4.3,-1.5),.67,.67,QColor('#fff6bd'))
    disk(p,(1.5,0),5.2,4.2,metal((0,-2),7,('#fff8b6','#3ef3c3','#008b85','#19336c')),'#102043')
    line(p,-.6,-3.3,.4,3.5,'#08777c',.75)
    _gleam(p,3,-2,2.7*max(0,sin(9*t))**5)
    p.restore()


def _beetle(p,t,behind,tip,guest):
    if behind:
        if not guest:
            return
        if t< -1.66:
            _steps(p,guest,176,87,_ramp(t,-2.6,-1.66),True)
        elif t< -1.40:
            _pose(p,guest,9,87,-18*_jump(t,-1.66,-1.40))
        elif t< -.93:
            _steps(p,guest,87,122,_ramp(t,-1.40,-.93))
        elif t<1.56:
            _pose(p,guest,32 if t<1.22 else 13,122)
        elif t<2.78:
            _pose(p,guest,1,122)
            _sweat(p,139,-61,t-2.17)
        elif t<3.42:
            _pose(p,guest,9,122+12*_ramp(t,2.78,3.42),-28*_jump(t,2.78,3.42))
        else:
            _steps(p,guest,134,180,_ramp(t,3.42,4.10),True)
        return
    nx,ny=tip or (24,-52)
    if t<0:
        u=_ramp(t,-2.60,0.)
        x=lerp(176,nx,u)+38*sin(4*pi*u)
        y=lerp(-114,ny-4,u)-27*sin(5*pi*u)
        flying=1-_ramp(t,-.19,0)
    elif t<1.2:
        x,y,flying=nx,ny-4,0.
    elif t<1.83:
        u=_ramp(t,1.2,1.83)
        x=lerp(nx,122,u)
        y=lerp(ny-4,-80,u)-58*_jump(t,1.2,1.83)
        flying=sin(pi*u)**.4
    elif t<2.75:
        x,y,flying=122,-80,0. if guest else 1.
    else:
        u=clamp((t-2.75)/1.35)
        x=122+65*u+16*sin(2*pi*u)
        y=-80-63*u-26*sin(3*pi*u)
        flying=smooth(8*u)
    _insect(p,t,x,y,flying)


def _pellet(p,x,y,colour):
    disk(p,(x,y),4.15,4.15,metal((x-1.3,y-2),7,('#fff9dd',colour,'#512449')),'#301941')
    disk(p,(x-1.6,y-1.9),.8,.8,QColor('#fffde3'))


def _breath(p,t,x,y):
    """The red pellet is hotter than it looks."""
    strength=settle((t-1.22)/.37)*(1-_ramp(t,1.67,2.03))
    if strength<=0:
        return
    p.save()
    p.translate(x,y)
    p.scale(-strength,strength)
    p.rotate(-13+3*sin(13*t))
    flare(p,70,0,46,'#ff6b1b',.46)
    panel(p,QColor('#ff7129'),(0,0),(50,-18,77,-21,91,0),
          (77,21,50,18,0,0),edge=None)
    for j in (-1,1,0):
        h=15*j+6*sin(19*t+j)
        d=111-17*abs(j)+4*sin(23*t+j)
        for width,col in ((11,'#fa4b21'),(7,'#ffb325'),(3,'#fff8a4')):
            panel(p,QColor(col),(0,0),(34,h-width,69,h-width*1.6,d,h),
                  (70,h+width*1.42,35,h+width,0,0),edge=None)
        for i in range(5):
            u=(t*2+i*.2)%1
            q=30+104*u
            v=h+16*cos(13*i+j)*u
            line(p,q,v,q-3.5,v-1,'#ffe3a4',1.6*(1-u))
    p.restore()


def _candy(p,t,behind,tip,guest):
    ax,ay=tip or (25,-43)
    arrive=_ramp(t,-.49,0)
    return_arm=_ramp(t,.08,.32)
    hx=lerp(87,ax+5,arrive*(1-return_arm))
    hy=lerp(-40,ay-6,arrive*(1-return_arm))
    if behind:
        if not guest:
            return
        if t< -1.78:
            _steps(p,guest,181,128,_ramp(t,-2.78,-1.78))
        elif t<-.49:
            frame=69 if t<-.97 and guest.parts.can('frame-69') else 32 if t<-.66 else 26
            _pose(p,guest,frame,128)
        elif t<.32:
            p.save()
            p.translate(128,0)
            p.scale(-1,1)
            _tug(p,guest,0,128-hx,hy)
            p.restore()
        elif t<1.22:
            frame=32 if t<.56 else 37 if t<.93 else 47
            _pose(p,guest,frame if guest.parts.can(f'frame-{frame:02}') else 32,128)
        elif t<2.04:
            recoil=8*_jump(t,1.22,2.04)
            _pose(p,guest,46 if guest.parts.can('frame-46') else 32,128+recoil)
        elif t<2.61:
            _pose(p,guest,62 if guest.parts.can('frame-62') else 11,128,-5*_jump(t,2.04,2.43))
        else:
            _pose(p,guest,52 if guest.parts.can('frame-52') else 11,128)
            _sweat(p,140,-55,t-2.73)
        return
    if t<.24:
        p.save()
        p.setOpacity(p.opacity()*_ramp(t,-2.39,-1.89)*(1-_ramp(t,.09,.24)))
        _pellet(p,ax-4,ay-2,'#22d3b7')
        _pellet(p,ax+4,ay-2,'#ffba25')
        p.restore()
    if not guest:
        if t<.43:
            _pellet(p,ax,ay-8-36*_ramp(t,0,.43),'#ff392b')
        burst(p,25,-87,t-.43,'#ff983d',22,10,.55)
    elif t<.62:
        u=_ramp(t,.32,.62)
        x,y=(ax,ay-8) if t<0 else (hx-5,hy-2)
        _pellet(p,lerp(x,121,u),lerp(y,-46,u)-17*_jump(t,.32,.62),'#ff392b')
    elif t<2.04:
        burst(p,120,-46,t-.62,'#ffd450',9,5,.21)
        _breath(p,t,118+8*_jump(t,1.22,2.04),-47)
    elif t<3.42:
        for i in range(5):
            u=(t-2.04-.11*i)/.85
            if 0<u<1:
                c=QColor('#8791a5')
                c.setAlphaF(.69*(1-u))
                disk(p,(126+6*sin(8*u+i),-42-56*u),2+6*u,3+7*u,c)


def _wave(p,t,y,colour):
    path=QPainterPath(QPointF(-82,48))
    for i in range(-82,83,6):
        path.lineTo(i,y+2.3*sin(i*.22+t*5))
    path.lineTo(82,48)
    p.fillPath(path,QColor(colour))


def _crown(p,x,y,angle):
    p.save()
    p.translate(x,y)
    p.rotate(angle)
    panel(p,_wash(-8,9,('#fff079','#ffac19','#ffeb72')),(-6,0),(-8,-7),(-3,-4),
          (0,-9),(3,-4),(8,-7),(6,0),edge='#74301e')
    disk(p,(0,-3),1.4,1.4,QColor('#de2651'))
    p.restore()


def _story(p,t):
    """The little ship knocks a sea monster's crown straight onto its mast."""
    cloud=QPainterPath(QPointF(-67,-21))
    cloud.cubicTo(-66,-36,-42,-39,-32,-31)
    cloud.cubicTo(-22,-45,4,-45,15,-34)
    cloud.cubicTo(31,-42,55,-40,60,-24)
    cloud.cubicTo(82,-25,88,6,68,13)
    cloud.cubicTo(68,30,45,35,32,30)
    cloud.cubicTo(22,44,-8,46,-22,33)
    cloud.cubicTo(-45,40,-61,31,-61,20)
    cloud.cubicTo(-82,20,-89,-9,-67,-21)
    p.setPen(QPen(QColor('#4b3555'),6))
    p.setBrush(_wash(-40,79,('#46397e','#e2798c','#ffd093','#ec8643')))
    p.drawPath(cloud)
    p.setPen(QPen(QColor('#fff9d1'),3.5))
    p.drawPath(cloud)
    p.setClipPath(cloud,Qt.IntersectClip)
    flare(p,5,-6,28,'#ffe68b',.93)
    disk(p,(5,-6),12,12,QColor('#ffe98e'))
    for i in range(4):
        x=(i*51-9*t)%170-85
        line(p,x,-21+i*4,x+15,-21+i*4,'#ffb29e',2)
    _wave(p,t,5,'#468fae')
    _wave(p,t+.37,11,'#1b658b')
    # Long neck and a snapping jaw. The silhouette stays readable at 1x.
    rise=settle((t+.21)/.78)*(1-_ramp(t,1.68,2.29))
    mx=44-20*rise+27*_ramp(t,1.61,2.2)
    my=31-39*rise
    p.save()
    p.translate(mx,my)
    neck=QPainterPath(QPointF(17,38))
    neck.cubicTo(45,17,24,-4,4,0)
    p.setBrush(Qt.NoBrush)
    for col,width in (('#132852',14),('#1c8887',11),('#61da9f',5)):
        p.setPen(QPen(QColor(col),width,Qt.SolidLine,Qt.RoundCap))
        p.drawPath(neck)
    for i in range(3):
        dx=10+7*i
        panel(p,QColor('#ff6553'),(dx-3,-5+2*i),(dx+4,-11+3*i),(dx+2,3+2*i),edge='#761a39')
    p.save()
    p.rotate(-15-10*sin(12*t))
    line(p,0,1,-11,1,'#0a435e',5)
    line(p,0,1,-11,1,'#eb6349',2)
    p.restore()
    disk(p,(-2,-3),13,6.7,metal((-7,-8),15,('#b2ff73','#06afa1','#16405d')),'#172647')
    for i in (-10,-4):
        panel(p,QColor('#fff9bf'),(i,1),(i+2,6),(i+4,1),edge=None)
    disk(p,(-2,-4),3.5,3.4,QColor('#ffed72'),'#153039')
    disk(p,(-3,-4),1.3,2.1,QColor('#3f1937'))
    line(p,-6,-9,1,-6,'#163343',1.5)
    p.restore()
    # Frigate and striped sail.
    sx=-51+28*_ramp(t,-2,.85)-4*_jump(t,1.29,1.57)+21*_ramp(t,2.31,3.6)
    sy=13+1.8*sin(t*5)
    p.save()
    p.translate(sx,sy)
    p.rotate(4*cos(5*t))
    line(p,0,-32,0,1,'#542237',2.)
    panel(p,QColor('#ff4447'),(-1,-31),(11,-28),(0,-25),edge='#6a2636')
    panel(p,QColor('#fffbe6'),(-1,-26),(-21,-9),(-2,-9),edge='#623345')
    panel(p,QColor('#e23143'),(-2,-23),(-13,-14),(-2,-14),edge=None)
    panel(p,QColor('#faf5c4'),(2,-24),(14,-9),(2,-9),edge='#663452')
    line(p,9,-6,16,-9,'#372135',3.4)
    panel(p,_wash(-6,14,('#ffca58','#c64d32','#592344')),
          (-20,-6),(-14,9,11,10,18,-6),edge='#442135',width=1.5)
    for i in (-9,-2,5):
        disk(p,(i,-1),1.45,1.45,QColor('#412039'))
    p.restore()
    u=_ramp(t,1.61,2.22)
    _crown(p,lerp(mx,sx,u),lerp(my-9,sy-29,u)-12*_jump(t,1.61,2.22),360*u)
    if t>2.22:
        _gleam(p,sx+5,sy-36,5*max(0,sin((t-2.22)*8)))
    burst(p,-7,4,t-1.29,'#fff294',12,7,.25)
    if 1.29<t<1.61:
        u=(t-1.29)/.32
        disk(p,(-7+31*u,4-12*u-8*_jump(u,0,1)),3,3,QColor('#251839'),'#fff9a0')
    burst(p,24,-8,t-1.61,'#ffb92b',24,13,.52)
    _wave(p,t+.9,17,'#0fa6b5')
    _wave(p,t+1.25,22,'#12557e')
    for i in range(9):
        x=(i*18-14*t)%165-82
        line(p,x,23+3*sin(i),x+6,22+3*sin(i),'#59d7d4',1.27)


def _tale(p,t,behind,guest):
    if behind:
        if guest:
            if t < -1.79:
                _steps(p,guest,176,123,_ramp(t,-2.6,-1.79))
            elif t<1.69:
                frame=11 if t<.4 else 59
                _pose(p,guest,frame if guest.parts.can('frame-59') else 11,123)
            else:
                frame=31 if t<2.51 else 69 if guest.parts.can('frame-69') else 32
                _pose(p,guest,frame if t<3.51 else 7,123,-11*_jump(t,1.84,2.34))
        return
    for i in range(3):
        r=(2.4+1.9*i)*_ramp(t,-2.57+.12*i,-2.37+.12*i)*(1-_ramp(t,3.51,3.90))
        if r:
            disk(p,(22+7*i,-74-10*i),r,r,QColor('#fff8d5'),'#482346')
    if -2.2<t<3.77:
        s=settle((t+2.2)/.72)*(1-_ramp(t,3.31,3.77))
        p.translate(64,-137+1.4*sin(t*3))
        p.scale(s,s)
        _story(p,t)


def _arm(p,guest,start,end):
    """Stretch only a clear section of forearm. The original fist stays rigid."""
    parts=guest.parts
    key='frame-28'
    raw=parts.raw[key]
    rect=parts.box[key]
    # Convert the two source rectangles from the actor's logical coordinates.
    sx=raw.width()/rect.width()
    sy=raw.height()/rect.height()
    def strip(left,top,width,height):
        return QRectF((left/guest.unit-rect.x())*sx,(top/guest.unit+10-rect.y())*sy,
                      width*sx/guest.unit,height*sy/guest.unit)
    dx,dy=end[0]-start[0],end[1]-start[1]
    span=hypot(dx,dy)
    p.save()
    p.translate(*start)
    p.rotate(degrees(atan2(-dy,-dx)))
    p.scale(-1,1)
    p.drawImage(QRectF(0,-4,max(2,span-7),8),raw,strip(28,-43.5,26,8))
    p.drawImage(QRectF(span-8,-6.6,14,13.2),raw,strip(58.7,-46.6,14,13.2))
    p.restore()


def _catapult(p,t,behind,x,y,guest):
    # A cord remains as a solo version if the optional visitor is absent.
    if behind and guest and not -1.85<=t<.55:
        if t < -1.85:
            _steps(p,guest,181,116,_ramp(t,-2.7,-1.85),True)
        elif t<1.15:
            _pose(p,guest,62 if guest.parts.can('frame-62') else 11,
                  107+8*_ramp(t,.55,.94),-8*_jump(t,.55,.88))
        elif t<1.50:
            _pose(p,guest,21,115)
        elif t<2.26:
            _pose(p,guest,32,115,side=1)
            _sweat(p,98,-58,t-1.48)
        else:
            _pose(p,guest,53 if guest.parts.can('frame-53') else 7,115,-1.6*sin(16*t)**2,1)
    if -1.85<=t<.55:
        grab=_ramp(t,-1.85,-1.35)*(1-_ramp(t,.34,.55))
        flex=_ramp(t,-1.24,0)
        base=116+6*flex-15*_ramp(t,0,.55)
        # Follow the rising projectile with the shoulders. The sleeve and
        # wrist attachments must stay separate around the release angle.
        tilt=32*_ramp(t,0,.36)*(1-_ramp(t,.42,.55)) if guest else 0.
        angle=radians(tilt)
        lift=-25*sin(angle)
        if behind and guest:
            # Pose 68 has both hands in front of the sleeves. Clip only the
            # hands so the moving arm sections can start at those cuffs.
            p.save()
            p.translate(base,lift)
            p.rotate(tilt)
            if guest.parts.can('frame-68'):
                clip=QPainterPath(QPointF(-52,-90))
                for pt in ((50,-90),(50,2),(-52,2),(-52,-8),(-10,-8),(-8.6,-14),
                           (-8.6,-19.5),(-21,-20),(-21,-32),(-52,-32)):
                    clip.lineTo(*pt)
                p.setClipPath(clip,Qt.IntersectClip)
                _pose(p,guest,68,0)
            else:
                _pose(p,guest,13,0)
            p.restore()
        if behind:
            sx,sy=-19,-24
            end=(lerp(base-32,x-6,grab),lerp(-24,y-36,grab))
        else:
            sx,sy=-6,-19
            end=(lerp(base-17,x+5,grab),lerp(-14,y-22,grab))
        start=(base+sx*cos(angle)-sy*sin(angle),lift+sx*sin(angle)+sy*cos(angle))
        if guest and guest.parts.can('frame-28'):
            _arm(p,guest,start,end)
        else:
            line(p,*start,*end,'#442037',4)
            line(p,*start,*end,'#ffd55e',2)
            line(p,base-12,-3,base-20,-27,'#95511f',4)
            line(p,base-12,-3,base-5,-21,'#c88d33',4)
        if not behind and -.82<t<.05:
            for j in (-1,1):
                k=sin(26*t)
                line(p,base-40,-27+j*12,base-31,-27+j*(13+2*k),'#ffd28b',1.7)
    if not behind:
        burst(p,-23,-33,t-.04,'#ffbc55',28,12,.36)
        if .13<t<.76:
            p.setOpacity(p.opacity()*sin(pi*(t-.13)/.63))
            for i in range(4):
                line(p,x-29,y-12-11*i,x-51-10*cos(i*8),y+3-11*i,'#fbf3c6',1.5)
        burst(p,155,-8,t-1.28,'#ffdc73',16,7,.34)


_WINDOWS={'beetle':(-2.6,4.1),'candy':(-2.8,3.8),'talltale':(-2.6,4.3),
          'rubberlaunch':(-2.7,3.8)}


def draw(p,kind,t,behind,x,y,tip,luffy):
    """Draw the prop and guest layers without changing the active actor."""
    if kind not in _WINDOWS:
        return
    start,end=_WINDOWS[kind]
    if t<=start or t>=end:
        return
    if not getattr(luffy,'parts',None):
        luffy=None
    p.save()
    try:
        p.setRenderHint(QPainter.Antialiasing)
        p.setRenderHint(QPainter.SmoothPixmapTransform)
        p.setClipRect(QRectF(-116,-195,327,197),Qt.IntersectClip)
        p.setOpacity(p.opacity()*_ramp(t,start,start+.24)*(1-_ramp(t,end-.34,end)))
        if kind=='beetle':
            _beetle(p,t,behind,tip,luffy)
        elif kind=='candy':
            _candy(p,t,behind,tip,luffy)
        elif kind=='talltale':
            _tale(p,t,behind,luffy)
        else:
            _catapult(p,t,behind,x,y,luffy)
    finally:
        p.restore()
