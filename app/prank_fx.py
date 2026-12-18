"""Consequences of errant shots, kitchen tinkering and a shipyard repair."""
from math import cos, pi, sin

from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QColor, QPainter

from crew_fx import _jump, _pose, _ramp
from galley_fx import _fire, _foam, _steam, _stove
from motion import lerp, settle
from navigator_guests import _walk
from suit_fx import burst, flare, line, ring, tile
from suit_views import disk, metal, panel
from tempo_fx import _charge, _cloud, _ship, _wake, bolt
from treasure_fx import _chest, _coins, _gleam, _wash


def _anchor(guest,frame,x,fallback):
    point=guest.parts.point(f'frame-{frame:02d}','carry') if guest else None
    if not point:
        return fallback
    return x-guest.unit*point[0],guest.unit*(point[1]-10)


def _shot(p,t,origin,target):
    """Track the shot from the fixed muzzle, even while the sling recoils."""
    if .10<=t<.55:
        x,y=origin or (33,-54)
        tx,ty=target
        u=(t-.10)/.45
        for i in range(5,-1,-1):
            v=u-i*.039
            if v>=0:
                px=lerp(x,tx,v)
                py=lerp(y,ty,v)-11*sin(pi*v)
                if i:
                    disk(p,(px,py),2-i*.22,2-i*.22,QColor('#ffd676'))
                else:
                    flare(p,px,py,8,'#ffb12e',.77)
                    disk(p,(px,py),3.6,3.6,metal((px-1,py-2),5,
                         ('#fff2aa','#e4481a','#720e3e')),'#592338')
    burst(p,*target,t-.55,'#ffda55',22,12,.36)


def _stray(p,t,behind,origin,zoro):
    if not behind:
        _shot(p,t,origin,(109,-49))
        if .55<=t<1.28:
            u=(t-.55)/.73
            x=109+62*u
            y=-49+45*u-46*_jump(u,0,1)
            disk(p,(x,y),3.4,3.4,metal((x-2,y-2),5,('#ffe998','#bb372b','#4d223a')))
        return
    if not zoro:
        line(p,116,-2,116,-47,'#774832',3)
        for r,c in ((16,'#ee4738'),(11,'#fff4d7'),(7,'#dd292f'),(3,'#ffd549')):
            disk(p,(116,-49),r,r,QColor(c))
        return
    if t<.55:
        _pose(p,zoro,48,116,-.75*(1+sin(4*t)))
        for i in range(3):
            u=(t*.52+i/3)%1.
            x=119+14*u
            y=-64-29*u
            r=1.7+2.8*u
            p.save()
            p.setOpacity(p.opacity()*sin(pi*u))
            for c,w in (('#2e233d',3),('#fffadc',1.6)):
                line(p,x-r,y-r,x+r,y-r,c,w)
                line(p,x+r,y-r,x-r,y+r,c,w)
                line(p,x-r,y+r,x+r,y+r,c,w)
            p.restore()
    elif t<1.04:
        _pose(p,zoro,49,116,-18*_jump(t,.55,.93)-3*_jump(t,.93,1.04))
    elif t<1.83:
        _pose(p,zoro,50 if t<1.43 else 35,116)
        s=settle((t-1.04)/.32)
        for i in range(4):
            a=i*pi/2
            x,y=131+s*6*cos(a),-70+s*6*sin(a)
            line(p,x,y,x-4*s*sin(a),y+4*s*cos(a),'#fc4231',2)
            line(p,x,y,x-3*s*cos(a),y-3*s*sin(a),'#fc4231',2)
    elif t<3.14:
        u=_ramp(t,1.83,3.14)
        x=lerp(116,-27,u)
        _walk(p,zoro,116,-27,u)
        for i in range(3):
            v=(t*3.3+i/3)%1
            disk(p,(x+14+24*v,-3-9*v),4*(1-v),3*(1-v),QColor('#c9bba5'))
    else:
        _pose(p,zoro,34 if t<3.35 else 45,-27)


def _treasure(p,t,behind,origin,nami):
    age=t-.55
    if not behind:
        _shot(p,t,origin,(103,-20))
        if age>0:
            p.save()
            p.translate(119,0)
            _coins(p,age)
            p.restore()
        return
    p.save()
    p.translate(119+2*sin(age*41)*_jump(age,0,.52),-10*_jump(age,0,.38))
    _chest(p,age)
    p.restore()
    x=155-151*_ramp(t,1.37,2.65)
    if nami:
        if t<.55:
            _pose(p,nami,86 if t<-1.68 else 87 if t<-.68 else 88,x)
        elif t<1.37:
            _pose(p,nami,45 if t<1.01 else 46,x,-14*_jump(t,.55,.96))
        elif t<2.65:
            # Vault over the lid as the last coins fall.
            p.save()
            p.translate(0,-43*_jump(t,1.43,2.18))
            _walk(p,nami,155,4,_ramp(t,1.37,2.65))
            p.restore()
        else:
            frame=31 if t<2.89 else 32 if t<3.39 else 47 if t<3.78 else 46
            _pose(p,nami,frame,x)
    if t>2.16:
        p.save()
        p.setOpacity(p.opacity()*_ramp(t,2.16,2.66)*(1-_ramp(t,3.37,3.98)))
        _cloud(p,-78,-131+2*sin(12*t),1.1,True)
        p.restore()
        if 2.65<=t<2.99:
            staff=_anchor(nami,31 if t<2.89 else 32,x,(119,-31))
            _charge(p,staff,t,(-78,-129),_jump(t,2.65,2.99))
        bolt(p,t-2.89,(-78,-126),(-80,-64))


def _pressure(p,t):
    heat=_ramp(t,-1.92,0)
    p.save()
    p.translate(57,-21)
    line(p,-7,10,-2,3,'#5f4050',4)
    disk(p,(0,0),8.6,8.6,QColor('#fff3bc'),'#1a2942')
    ring(p,0,0,6.5,'#259591',1.7,90,90)
    ring(p,0,0,6.5,'#f02d2c',1.7,0,87)
    p.rotate(-81+155*heat+14*heat*sin(56*t))
    line(p,0,1,0,-6,'#771930',1.42)
    disk(p,(0,0),1.62,1.62,QColor('#35203c'))
    p.restore()
    if t>-.82:
        flare(p,57,-21,15,'#ff440e',heat*(.5+.45*sin(31*t)))


def _kitchen(p,t,behind,tip,chef):
    if behind:
        if chef:
            if t<0:
                _pose(p,chef,25 if t<-1 else 31,70)
            elif t<.94:
                _pose(p,chef,93 if t<.46 else 45,70+22*_ramp(t,0,.52),-17*_jump(t,0,.52))
            elif t<2.1:
                _pose(p,chef,32,92)
            else:
                _pose(p,chef,46 if t<2.88 else 44,92)
        if t<0:
            _pressure(p,t)
        _stove(p,40,1.,_ramp(t,-2.31,-1.25)*(1-_ramp(t,0,.22)),t)
        return
    if t<0:
        for start in (-1.38,-1.04,-.71,-.36):
            burst(p,*(tip or (25,-10)),t-start,'#ffc241',9,5,.19)
        _steam(p,t,43,-39,_ramp(t,-2.12,-.61))
        return
    # Blast sends the pan spinning, a separate jump from the chef's recoil.
    if t<2.46:
        u=min(1.,t/.89)
        bounce=_jump(t,.89,1.11)+.36*_jump(t,1.11,1.25)
        p.save()
        p.setOpacity(p.opacity()*(1-_ramp(t,2.08,2.46)))
        p.translate(41+107*u+7*_ramp(t,.89,1.25),
                    -35+28*u-116*_jump(u,0,1)-9*bounce)
        p.rotate(720*u+16*bounce)
        line(p,8,-2,25,-6,'#222333',4)
        panel(p,_wash(-3,6,('#abc3cf','#1b1e2b')),(-14,-3),(-10,7,10,7,14,-3),edge='#152234')
        disk(p,(0,-3),14,2.6,QColor('#262332'),'#c1dbf2')
        p.restore()
    burst(p,41,-32,t,'#ff861c',51,15,.56)
    burst(p,148,-6,t-.89,'#ffce67',9,6,.26)
    p.save()
    p.translate(40,-25)
    p.scale(.69,.69)
    _fire(p,t,0,0)
    p.restore()
    if chef:
        sx,sy=_anchor(chef,32,92,(60,-25))
        p.save()
        p.translate(98,0)
        p.scale(-1,1)
        _foam(p,t,(98-sx,sy))
        p.restore()
    if t>1.62:
        _steam(p,t,40,-36)


_BLOWS = (-.56,0,.52)


def _shipyard(p,t,behind,tip,luffy,zoro):
    # Rewind the navigator's shipwreck. A rope through a stern pulley
    # lets the helper haul the broken mast upright from the right.
    haul=_ramp(t,1.26,1.81)
    launch=_ramp(t,2.06,2.46)
    sail=_ramp(t,2.22,4.16)
    shake=sum(_jump(t,b,b+.14) for b in _BLOWS)
    cx=65+119*sail
    cy=-8-2*shake+launch*(6.5+1.3*sin(9*t))
    k=.8-.28*sail
    hand=112+15*haul
    if behind:
        # The toy skims under the helpers' feet, one leap after the other.
        if zoro:
            hop=_jump(t,3.19,4.18)
            frame=45 if t<-.7 else 1 if t<1.85 else 3 if t<3.19 else 49
            _pose(p,zoro,frame,176,-5*_jump(t,1.85,2.25)-65*hop,tilt=8*hop)
        if luffy:
            if t<1.85:
                _pose(p,luffy,60,hand+9,0,tilt=5*haul+shake)
            else:
                hop=_jump(t,2.75,3.81)
                frame=31 if t<2.63 or hop else 7
                _pose(p,luffy,frame,136,-17*_jump(t,1.85,2.37)-74*hop,tilt=-8*hop)
        return
    if launch<1:
        p.save()
        p.setOpacity(p.opacity()*(1-launch))
        tile(p,21,-13,80,10,2,'#6e3e2a','#331d29')
        line(p,22,-12,100,-12,'#dc985a',1.5)
        for x in (25,37,54,71,88,97):
            disk(p,(x,-5),3.3,3.3,QColor('#d38a3b'),'#432439')
            disk(p,(x,-5),1.4,1.4,QColor('#fff6c4'))
        disk(p,(25,-10),3.3,3.3,QColor('#d2e3ea'),'#392231')
        a=20*max(0,min(1.14,t-.72))
        line(p,25-2*cos(a),-10-2*sin(a),25+2*cos(a),-10+2*sin(a),'#342a48',1.1)
        p.restore()
    p.save()
    p.translate(cx,cy)
    p.scale(k,k)
    _ship(p,1.85-t)
    if launch:
        p.setOpacity(p.opacity()*launch)
        _wake(p,t,71)
    p.restore()
    if luffy and t<1.85:
        a=(1-haul)*pi/6
        tx,ty=cx+62*k*sin(a),cy-k*(21+62*cos(a))
        for c,w in (('#542335',2.5),('#ffda7b',1.1)):
            line(p,tx,ty,36,-26,c,w)
            line(p,36,-26,hand,-28,c,w)
        disk(p,(36,-26),2.8,2.8,QColor('#f1ad44'),'#442338')
    for start in _BLOWS:
        burst(p,37,-3,t-start,'#ffb937',16,8,.23)
    if .72<t<1.85:
        _gleam(p,*(tip or (25,-10)),2.5+2*sin(t*22))
    burst(p,65,-73,t-1.85,'#ffdf65',32,14,.56)
    burst(p,64,-7,t-2.27,'#71eafa',27,14,.51)


_WINDOWS = {'stray':(-2.5,3.8),'treasurehit':(-2.5,4.2),
            'kitchen':(-2.5,3.5),'shipwright':(-2.4,4.2)}


def draw(p,kind,t,behind,origin,tip,luffy,zoro,sanji,nami):
    """Draw in Usopp's fixed stage space, including after he runs away."""
    start,end=_WINDOWS.get(kind,(0,0))
    if not start<t<end:
        return
    p.save()
    try:
        p.setRenderHint(QPainter.Antialiasing)
        p.setRenderHint(QPainter.SmoothPixmapTransform)
        p.setClipRect(QRectF(-116,-195,327,197),Qt.IntersectClip)
        p.setOpacity(p.opacity()*_ramp(t,start,start+.24)*(1-_ramp(t,end-.26,end)))
        if kind=='stray':
            _stray(p,t,behind,origin,zoro)
        elif kind=='treasurehit':
            _treasure(p,t,behind,origin,nami)
        elif kind=='kitchen':
            _kitchen(p,t,behind,tip,sanji)
        elif kind=='shipwright':
            _shipyard(p,t,behind,tip,luffy,zoro)
    finally:
        p.restore()
