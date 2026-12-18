"""Doctor visits. The main actor and the patients share the same floor and clock."""
from math import cos, pi, sin

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QPainter, QPainterPath, QPen

from crew_fx import _jump, _pose, _ramp, _sweat
from motion import clamp, lerp, settle
from navigator_guests import _heart, _walk
from suit_fx import burst, flare, line, ring, tile
from suit_views import disk, metal, panel
from tempo_fx import _cloud, _sun
from treasure_fx import _gleam, _wash


_INK='#22304b'
_GOLD=('#fffbd5','#ffdc63','#e76b28','#6a3039')
_WINDOWS={'invention':(-2.55,4.85),'sleepyexam':(-2.,4.),
          'raincold':(-2.45,4.25),'triage':(-2.45,4.3)}


def _plush(p,x,y):
    """A stuffed practice patient for solo players."""
    p.save()
    p.translate(x,y)
    fur=metal((-8,-34),32,('#ffedbe','#df955a','#a05238'))
    for s in (-1,1):
        disk(p,(11*s,-40),6,6,QColor('#d78a52'),_INK)
    disk(p,(0,-14),13,13,fur,_INK)
    disk(p,(0,-30),16,14,fur,_INK)
    for s in (-1,1):
        disk(p,(10*s,-6),7,6,QColor('#edbb78'),_INK)
        disk(p,(7*s,-32),1.8,2.1,QColor(_INK))
    disk(p,(0,-26),7,5,QColor('#ffe3af'))
    disk(p,(0,-28),2.9,2,QColor(_INK))
    p.restore()


def _hearts(p,t,x,y):
    for i in range(3):
        u=(t-i*.29)/1.27
        if 0<u<1:
            a=x+15*sin(3*u+2*i)
            b=y-42*u
            _heart(p,a,b,7.5*sin(pi*u)**.6)
            _gleam(p,a+9,b-5,2.8*sin(pi*u))


def _tape(p,t,tip,point,progress,angle):
    """Unwind a loose ribbon from the doctor to the actual point of contact."""
    if 0<=progress<1 and tip:
        x,y=tip
        tx,ty=point
        u=_ramp(progress,0,.20)
        ex,ey=lerp(x,tx,u),lerp(y,ty,u)
        path=QPainterPath(QPointF(x,y))
        path.quadTo((x+ex)*.5+6*u*sin(13*t),(y+ey)*.5+u*(9+5*sin(16*t)),ex,ey)
        p.setBrush(Qt.NoBrush)
        for color,w in (('#6d4a46',4.9),('#ffedc3',3.6),('#fffaf4',1.5)):
            p.setPen(QPen(QColor(color),w,Qt.SolidLine,Qt.RoundCap))
            p.drawPath(path)
        if y>-32:
            disk(p,tip,3.6,3.6,QColor('#fff7db'),'#704f46')
            disk(p,tip,1.4,1.4,QColor('#b08365'))
    if progress<.15:
        return
    p.save()
    p.translate(*point)
    p.rotate(angle)
    for i in range(3):
        a=_ramp(progress,.15+i*.23,.30+i*.23)
        if a:
            p.save()
            p.translate((i-1)*2.8,0)
            p.rotate(14 if i!=1 else -8)
            p.scale(1,a)
            tile(p,-2.45,-4.15,4.9,8.3,1.5,'#fff7dc','#b08771')
            p.restore()
    if progress>.78:
        line(p,-1.75,0,1.75,0,'#e34b56',1.42)
        line(p,0,-1.75,0,1.75,'#e34b56',1.42)
    p.restore()


def _invention(p,t,behind,tip,usopp):
    blast=t+1.5
    if behind:
        if usopp:
            if blast<0:
                tool_pose=61 if t<-2.26 else 62 if t<-2 else 63 if t<-1.77 else 64
            elif t<-.45:
                hop=_jump(t,-1.50,-.94)
                x=92+21*hop-25*_ramp(t,-1.28,-.94)
                _pose(p,usopp,56 if t<-.94 else 57,x,-32*hop-6*_jump(t,-.94,-.73))
            elif t<2.47:
                _pose(p,usopp,11 if t<-.24 else 45,67)
            else:
                _pose(p,usopp,2 if t<2.85 else 44 if t<3.68 else 3,67,
                      -18*_jump(t,2.85,3.32)-6*_jump(t,3.32,3.68))
        else:
            _plush(p,58,-24*_jump(t,-1.50,-.94))
        if blast<0:
            p.save()
            p.translate(56+sin(t*72)*_ramp(t,-2.15,-1.5),0)
            tile(p,-14,-16,28,15,3,'#2e8c90',_INK)
            line(p,-13,-14,13,-14,'#83efdf',1.8)
            for i in range(3):
                line(p,-8+4*i,-10,-8+4*i,-5,_INK,1.8)
            line(p,6,-16,6,-30,_INK,2)
            flare(p,6,-30,16,'#ff3748',sin(19*t)**2)
            disk(p,(6,-30),4,4,metal((4,-32),6,_GOLD),_INK)
            disk(p,(7,-8),4.8,4.8,QColor('#fff1ba'),_INK)
            a=3*_ramp(t,-2.4,-1.5)
            line(p,7,-8,7-3.7*cos(a),-8-3.7*sin(a),'#bd3a45',1.4)
            p.restore()
            if usopp:
                _pose(p,usopp,tool_pose,92)
        return
    if 0<=blast<1.4:
        flare(p,56,-12,48,'#fffeb0',1-_ramp(blast,.02,.31))
        burst(p,56,-15,blast,'#ffbf55',55,24,.60)
        # Three loose cogs launch in different directions.
        for i in range(3):
            u=clamp((blast-.04*i)/(.78+.16*i))
            if 0<u<1:
                p.save()
                p.translate(56+u*(48*i+22),-11+6*u-(76+i*18)*_jump(u,0,1))
                p.rotate(460*u)
                p.setOpacity(p.opacity()*(1-_ramp(u,.79,1)))
                for j in range(7):
                    line(p,0,-5,0,-7,'#e79938',2.1)
                    p.rotate(360/7)
                disk(p,(0,0),6,6,metal((-2,-3),10,_GOLD),_INK)
                disk(p,(0,0),2.6,2.6,QColor(_INK))
                p.restore()
    if 0<=t<2.47:
        _tape(p,t,tip,(47,-51) if usopp else (58,-26),t/1.85,0)
    if t>=1.85:
        burst(p,47,-50,t-1.85,'#fff594',14,9,.54)
        _hearts(p,t-2.39,74,-94)


def _listen(p,t,tip,end,point):
    """Read the pulse directly beneath the disc sculpted into the doctor's hoof."""
    if not 0<=t<end:
        return
    a=_ramp(t,0,.18)*(1-_ramp(t,end-.10,end))
    tx,ty=tip or point
    beat=(t*2)%1
    flare(p,tx,ty,13,'#92ffea',sin(pi*beat)**4)
    ring(p,tx,ty,4+8*beat,'#7cf6cd',1.2*(1-beat))
    p.save()
    p.translate(38,-104)
    p.scale(a,a)
    tile(p,-33,-14,66,28,5,'#102d45','#86ebd2')
    _heart(p,-22,0,4+2*sin(pi*beat)**4)
    p.setClipRect(QRectF(-14,-12,42,24),Qt.IntersectClip)
    for i in range(3):
        x=-14+22*(i-beat)
        q=[(x,1),(x+6,1),(x+8,-2),(x+10,2),(x+12,-9),(x+15,7),(x+18,1),(x+22,1)]
        for start,stop in zip(q,q[1:]):
            line(p,*start,*stop,'#67ffce',1.6)
    p.restore()


def _sleepyexam(p,t,behind,zoro):
    if behind:
        # Low sleeping cushion puts the seated chest level with the disc.
        tile(p,17,-12,55,11,5,'#48285f',_INK)
        line(p,19,-6,70,-6,'#dc9f4b',1.2)
        tile(p,18,-13,53,6,3,'#9a5489',_INK)
        if zoro:
            bounce=-4*_jump(t,1.60,2.01)
            _pose(p,zoro,47 if 1.6<t<2.5 else 48,45,
                  bounce-.7*(1+cos(4*t))-10,tilt=6*_jump(t,1.6,2.25))
        else:
            _plush(p,46,-11)
        for i in range(3):
            u=(t*.53+i/3)%1
            x,y=67+28*u, -68-43*u
            r=(2+2.7*u)*sin(pi*u)
            for c,w in ((_INK,3),('#fff2af',1.3)):
                line(p,x-r,y-r,x+r,y-r,c,w)
                line(p,x+r,y-r,x-r,y+r,c,w)
                line(p,x-r,y+r,x+r,y+r,c,w)
        return
    if 1.60<=t<2.31:
        for j in range(3):
            u=(t-1.60-.1*j)/.51
            if 0<=u<1:
                r=8+72*u
                ring(p,40,-47,r,'#8eecfc',4*(1-u),154,49)
                ring(p,40,-47,r+1,'#fff9cd',1.5*(1-u),154,49)
    _sweat(p,-52,-60,t-2.25)


def _raincold(p,t,behind,tip,nami):
    shiver=sin(45*t)*(1-_ramp(t,-.34,.18))
    x=60+shiver
    if behind:
        if t<0:
            p.save()
            p.setOpacity(p.opacity()*(1-_ramp(t,-.91,-.09)))
            for i in range(21):
                u=(t*2.1+i*.271)%1
                a,b=x-20+(i*17)%48-9*u,-88+78*u
                line(p,a,b,a-1,b+4,'#86edfe',1.3)
            _cloud(p,57,-103+1.6*sin(5*t),.86,True)
            p.restore()
        if t>1.5:
            u=_ramp(t,1.5,2.58)
            for i,c in enumerate(('#ff6573','#ffae50','#ffea83','#8ee096','#42c1fa','#a78cfd')):
                ring(p,49,-87,74-4*i,c,4.5,0,180*u)
            _sun(p,t,118,-89+24*(1-u))
            _cloud(p,-11,-85,.55*u)
        if nami:
            frame=45 if t<-1.78 else 83 if t<-.43 else 39 if t<1.65 else 84
            _pose(p,nami,frame,x,-5*_jump(t,-1.9,-1.62))
        else:
            _plush(p,x,0)
        if t>=1.65:
            # Fold a tartan blanket around the seated navigator.
            p.save()
            p.translate(x+1,-2)
            p.scale(1,settle((t-1.65)/.32)*(.59 if not nami else 1))
            blanket=QPainterPath(QPointF(-17,-3))
            blanket.cubicTo(-25,-27,-14,-39,-10,-37)
            blanket.quadTo(0,-29,12,-37)
            blanket.cubicTo(24,-33,26,-4,18,-2)
            blanket.quadTo(3,1,-17,-3)
            p.setPen(QPen(QColor('#663452'),1.25))
            p.setBrush(_wash(-37,37,('#ffe0b5','#f16071','#b33a51')))
            p.drawPath(blanket)
            p.setClipPath(blanket,Qt.IntersectClip)
            for i in range(-5,5):
                for sign in (-1,1):
                    line(p,11*i,0,11*i+sign*32,-40,'#68fff6be',2.25)
            line(p,-12,-36,13,-6,'#ffd9a8',3)
            p.restore()
            _hearts(p,t-1.9,56,-71)
        return
    if 0<=t<1.65:
        tx,ty=tip or (20,-31)
        # The bottle is part of the doctor’s drawing. Move a single drop to the palm.
        u=_ramp(t,.22,.86)
        ex,ey=(35,-40) if nami else (60,-24)
        px,py=lerp(tx,ex,u),lerp(ty,ey-2,u)-14*_jump(u,0,1)
        if u>0:
            disk(p,(px,py),3.2,3.2,metal((px-2,py-2),6,
                 ('#fff7fa','#e3a2ff','#6634b8')),_INK)
        _gleam(p,px-2,py-2,2+sin(11*t))
        if u==1.:
            flare(p,ex,ey,15,'#fff8ac',.64)
            _gleam(p,ex,ey,4.8)


def _triage(p,t,behind,tip,luffy,sanji):
    a=_ramp(t,-2.45,-.48)
    x=109-65*a
    if behind:
        if sanji:
            if t<-.48:
                _walk(p,sanji,168,103,a)
            elif t<2.10:
                _pose(p,sanji,42 if t<-.21 else 2,103)
            else:
                hop=_jump(t,2.31,3.03)
                _pose(p,sanji,9 if hop else 45 if t<3.21 else 48,103,-39*hop)
        # The bed rolls back to the right. Both crew members jump to clear it.
        out=_ramp(t,2.19,3.22)
        p.save()
        p.translate(x+129*out,0)
        p.setOpacity(p.opacity()*(1-_ramp(out,.55,.94)))
        for side in (-1,1):
            cx=side*18
            disk(p,(cx,-4),4,4,QColor(_INK))
            disk(p,(cx,-4),2.7,2.7,QColor('#e1e6f8'))
            line(p,cx,-4,cx+2.6*cos(17*a-39*out),-4+2.6*sin(17*a-39*out),_INK,1.2)
        # Slide the grip away when the chef folds his arms.
        reach=1-_ramp(t,-.25,.14)
        y=-9-25*reach
        if reach:
            for c,w in ((_INK,3.2),('#bad6e4',1.6)):
                line(p,19,-9,32,y,c,w)
                line(p,32,y,56,y,c,w)
            line(p,34,y,54,y,'#329787',2.3)
        tile(p,-28,-13,56,6,2,'#69cfc5',_INK)
        tile(p,-26,-15,52,4,2,'#fff7ed',_INK)
        tile(p,-6,-13,12,11,2,'#ff5664',_INK)
        line(p,-3,-8,3,-8,'#fff',2)
        line(p,0,-11,0,-5,'#fff',2)
        p.restore()
        if luffy:
            if t<2.15:
                _pose(p,luffy,52,x,-15)
            else:
                hop=_jump(t,2.15,3.02)
                _pose(p,luffy,31 if hop else 10 if t<3.22 else 7,x,
                      -15*(1-_ramp(t,2.15,3.02))-52*hop-9*_jump(t,3.22,3.68))
        else:
            _plush(p,x,-15*(1-_ramp(t,2.15,3.02))-52*_jump(t,2.15,3.02))
        return
    _listen(p,t,tip,1.25,(38,-40))
    if 1.25<=t<2.15:
        _tape(p,t,tip,(40,-42 if luffy else -30),(t-1.25)/.90,24)
    burst(p,43,-48,t-2.15,'#50ffbf',38,14,.63)
    _hearts(p,t-2.24,61,-122)


def draw(p,kind,t,behind,dx,dy,tip,luffy,usopp,zoro,sanji,nami):
    """Paint the fixed clinic around the moving doctor's live tool attachment."""
    start,end=_WINDOWS.get(kind,(0,0))
    if not start<t<end:
        return
    p.save()
    try:
        p.setRenderHints(QPainter.Antialiasing | QPainter.SmoothPixmapTransform)
        p.setClipRect(QRectF(-115,-193,330,197),Qt.IntersectClip)
        p.setOpacity(p.opacity()*_ramp(t,start,start+.22)*(1-_ramp(t,end-.29,end)))
        if kind=='invention':
            _invention(p,t,behind,tip,usopp)
        elif kind=='sleepyexam':
            _sleepyexam(p,t,behind,zoro)
            if not behind:
                _listen(p,t,tip,1.60,(38,-40))
        elif kind=='raincold':
            _raincold(p,t,behind,tip,nami)
        elif kind=='triage':
            _triage(p,t,behind,tip,luffy,sanji)
    finally:
        p.restore()
