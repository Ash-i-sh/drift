"""Four little stage acts for Brook and visitors, driven by the same clip clock."""
from math import cos, pi, sin

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QPainter, QPainterPath, QPen

from crew_fx import _jump, _pose, _ramp, _sweat, _tug
from motion import lerp, settle
from navigator_guests import _heart, _walk
from suit_fx import burst, flare, line, ring, tile
from suit_views import disk, metal
from treasure_fx import _box, _gleam, _wash


_INK='#1b1731'
_GOLD='#ffcf61'
_IVORY='#fff4d6'
_MINT='#77ffcc'
_PINK='#ff577c'
_BRASS=('#fff7b4','#ffc955','#bf6629','#ffe882')
_CASE=('#49485a','#17172f','#302541')


def _show(t,a,b,d=.26):
    return _ramp(t,a,a+d)*(1-_ramp(t,b-d,b))


def _mark(guest,n,x,default):
    """Position of the visitor's prop in deck coordinates, facing the lead."""
    if guest:
        tip=guest.parts.point(f'frame-{n:02d}','carry')
        if tip:return x-tip[0]*guest.unit,(tip[1]-10)*guest.unit
    return default


def _note(p,x,y,size,angle,c):
    if size<=.03:return
    p.save()
    p.translate(x,y)
    p.rotate(angle)
    p.scale(size,size)
    for col,w in ((_INK,3.5),(c,2.)):
        line(p,2,1,2,-11,col,w)
        line(p,2,-11,7,-8,col,w)
    disk(p,(-1,1),4,3,QColor(c),_INK)
    p.restore()


def _pulse(p,t):
    """A flat pulse trace suddenly bursts into a melody."""
    f=_show(t,-1.31,3.29)
    if not f:return
    p.save()
    p.translate(0,-106+3*sin(3*t))
    p.scale(f,f)
    tile(p,-41,-17,82,34,6,_INK,_MINT)
    _heart(p,-29,0,6+2*_jump((t*2)%1,0,1))
    if t<.25:
        line(p,-16,0,31,0,_MINT,1.8)
        x=-16+47*((t+1.42)%1)
        disk(p,(x,0),2,2,QColor(_IVORY))
        flare(p,x,0,9,_MINT,.75)
    else:
        for i in range(3):
            y=3+4*sin(10*t+i*2)
            _note(p,-9+16*i,y,.84,-7,(_MINT,_PINK,_GOLD)[i])
    p.restore()


def _stethoscope(p,x,y,a):
    """A dropped instrument keeps rocking after the doctor has bolted."""
    p.save()
    p.translate(x,y)
    p.rotate(a)
    for c,w in ((_INK,4.),('#68e2ef',2.2)):
        prev=(-13.,-8.)
        for i in range(1,14):
            f=i/13
            q=(-13+20*f,-8+9*sin(pi*f))
            line(p,*prev,*q,c,w)
            prev=q
        ring(p,7,-13,6,c,w,164,210)
    for sign in (-1,1):
        disk(p,(7+6*sign,-14),2,2,QColor(_GOLD),_INK)
    disk(p,(-13,-8),4.1,4.1,metal((-14,-9),6,('#fefffc','#89a2ba','#275369')),_INK)
    p.restore()


def _skulltest(p,s,t,behind):
    guest=s.chopper
    # The disc in pose 30 touches his ribs. Stop the walk at that same x.
    tx,ty=_mark(guest,30,0,(-32,-31))
    seat=6-tx
    if behind:
        if not guest:return
        if t< -1.10:
            _walk(p,guest,168,seat,_ramp(t,-2.4,-1.10))
        elif t<0:
            if t< -.75:_pose(p,guest,29,seat)
        elif t<.92:
            j=_jump(t,0,.92)
            _pose(p,guest,42,lerp(seat,113,_ramp(t,0,.92)),-53*j,tilt=17*j)
        elif t<1.78:
            run=_ramp(t,.92,1.78)
            _pose(p,guest,43 if int(t*9)%2 else 44,113+51*run,-5*sin(13*t)**2,1)
        elif t<2.78:
            _pose(p,guest,45 if t<2.28 else 46,164)
        elif t<3.39:
            _walk(p,guest,164,88,_ramp(t,2.78,3.39))
        elif t<4.22:
            _pose(p,guest,37 if t<3.69 else 39,88,-12*_jump(t,3.69,4.22))
        else:
            _walk(p,guest,88,166,_ramp(t,4.22,4.90))
        return
    _pulse(p,t)
    if not guest:
        u=_show(t,-1.8,3.73)
        p.save()
        p.setOpacity(p.opacity()*u)
        _stethoscope(p,52+13*u,-18+5*sin(t*6),28*sin(6*t))
        p.restore()
    elif -.75<=t<0:
        _pose(p,guest,30,seat)
        ring(p,seat+tx,ty,5+1.9*sin(12*t),_MINT,1.1)
    elif 0<=t<3.72:
        v=_ramp(t,0,1.08)
        h=22*_jump(t,0,1.08)+6*_jump(t,1.08,1.38)
        p.save()
        p.setOpacity(p.opacity()*(1-_ramp(t,3.39,3.72)))
        _stethoscope(p,lerp(seat-18,57,v),lerp(ty+7,-2.5,v)-h,
                     360*v+7*sin(t*24)*_jump(t,1.08,1.51))
        p.restore()
    if 0<=t<.64:
        x,y=s.point('carry') or (11,-31)
        burst(p,x,y,t,_GOLD,35,12,.46)
    u=_show(t,.11,.96,.18)
    if u:
        x=53+54*_ramp(t,0,.92)
        y=-89-53*_jump(t,0,.92)
        tile(p,x-2.4,y-19*u,4.8,16*u,2,_PINK,_INK)
        disk(p,(x,y+1),2.5*u,2.5*u,QColor(_GOLD),_INK)
    if guest:
        _sweat(p,160,-50,t-1.81)
        _heart(p,95,-98,8*_jump(t,3.42,4.3))


def _cord(p,src,dst,f):
    path=QPainterPath(QPointF(*src))
    path.cubicTo(src[0]+7,3.,dst[0]-10,2.,*dst)
    p.setBrush(Qt.NoBrush)
    for c,w in ((_INK,3.1),('#d49d5b',1.45)):
        p.setPen(QPen(QColor(c),w,Qt.SolidLine,Qt.RoundCap))
        p.drawPath(path)
    q=path.pointAtPercent(f)
    disk(p,(q.x(),q.y()),1.9,1.9,QColor(_IVORY))


def _cabinet(p,t):
    """Drop the cabinet, seat the cone, turn the volume past its stop."""
    f=_ramp(t,-1.82,-1.19)
    if not f:return
    boom=t-1.05
    amp=_show(t,-.25,1.96,.25)
    pulse=.5+.5*cos(19*boom)
    sizzle=amp*pulse
    p.save()
    p.setOpacity(p.opacity()*_ramp(t,-1.82,-1.67))
    p.translate(75+2.3*sizzle*sin(64*t),-4-89*(1-f*f)-4*_jump(t,-1.19,-.93))
    p.rotate((1-f)*17)
    for side in (-1,1):tile(p,side*19-6,0,12,4,1.5,_INK)
    tile(p,-12,-71,24,7,2,_INK,_GOLD)
    _box(p,-28,-66,56,68,_wash(-66,68,_CASE),5,_INK)
    tile(p,-25,-63,50,61,4,'#17132e','#ffa449')
    tile(p,-22,-61,44,10,3,'#ce7332',_INK)
    for i in range(4):
        x=-17+11*i
        a=(.50 if i<3 else .34+3.1*_ramp(t,-.14,.57))
        disk(p,(x,-56),3.6,3.6,QColor(_INK),_GOLD)
        line(p,x,-56,x-2*sin(a),-56+2*cos(a),_IVORY,.95)
    disk(p,(21,-56),1.46,1.46,QColor('#fe6154' if t>.22 else '#702f47'))
    for i in range(-3,4):
        for j in (-1,1):
            line(p,j*23,-27+6*i,j*19,-27+6*i,'#554059',1.4)
    scale=settle((t+1.39)/.54)
    if scale>0:
        p.save()
        p.translate(0,-26)
        p.scale(scale,scale)
        disk(p,(0,0),22,22,metal((-5,-8),29,_BRASS),_INK)
        disk(p,(0,0),19,19,metal((-7,-6),25,('#47365a','#100f22','#403b52')),_INK)
        for r in (10,14,16):
            ring(p,0,0,r+.5*sizzle,'#867c95',.64)
        disk(p,(0,0),8+2*sizzle,8+2*sizzle,metal((-3,-4),14,('#f8ede9','#897381','#201f3d')),_INK)
        flare(p,0,0,34,_PINK,sizzle*.63)
        p.restore()
    p.restore()


def _ampoverload(p,s,t,behind):
    guest=s.franky
    if behind:
        if guest:
            if t< -1.66:
                _walk(p,guest,180,138,_ramp(t,-2.4,-1.66))
            elif t<1.05:
                n=51 if t< -1.19 else 52 if t<-.9 else 53 if t<-.61 else 54 if t<-.29 else (
                    55 if t<-.04 else 56 if t<.48 else 2)
                _pose(p,guest,n,138)
            elif t<1.81:
                _pose(p,guest,58 if t<1.27 else 9,138+25*_ramp(t,1.05,1.81),-22*_jump(t,1.05,1.81))
            elif t<4.09:
                _pose(p,guest,59 if t<3.36 else 60,163)
            else:
                _walk(p,guest,163,179,_ramp(t,4.09,4.9))
        _cabinet(p,t)
        if -.72<t<1.05:
            _cord(p,s.point('carry') or (0,-31),(49,-14),(t*2.4)%1)
        return
    if guest:
        for at,n in ((-1.19,52),(-.58,54),(-.06,56)):
            burst(p,*_mark(guest,n,138,(99,-4)),t-at,_GOLD,21,9,.33)
    if -.56<t<1.05:
        for i in range(6):
            u=(2*t+.37*i)%1
            _note(p,61+21*sin(7*i)+11*u,-79-36*u,.71*sin(pi*u),14*sin(6*t+i),_MINT)
    if 1.05<=t<2.8:
        for i in range(5):
            v=(t-1.05-.14*i)/.66
            if not 0<v<1:continue
            p.save()
            p.setOpacity(p.opacity()*(1-v*v))
            ring(p,48-87*v,-34-17*v,8+56*v,(_MINT,_GOLD)[i%2],3.,120,121)
            p.restore()
        for i in range(20):
            u=(t-1.05-.03*i)/1.13
            if 0<u<1:
                dx=58+(-125+11*(i%6))*u
                dy=-35-77*sin(pi*u)*(1+.29*cos(i*5))+22*u*u
                _note(p,dx,dy,sin(pi*u),72*u+38*sin(6*i),(_MINT,_GOLD,_PINK)[i%3])
    burst(p,64,-27,t-1.05,_GOLD,67,21,.42)
    burst(p,-75,-3,t-2.21,_IVORY,28,11,.48)
    if 1.67<t<4.11:
        for i in range(8):
            u=(t*.9+i/8)%1
            v=_show(t,1.67,4.11)
            disk(p,(85+6*sin(6*u),-68-51*u),4+6*u,4+6*u,QColor(101,98,130,int(171*(1-u)*v)))
        if guest:_sweat(p,178,-55,t-2.46)



def _snatch(t):
    """Luffy stretches, tugs twice and snaps his fist back to his shoulder."""
    reach=_ramp(t,-.82,-.53)*(1-_ramp(t,0,.35))
    pull=2.5*(_jump(t,-.53,-.29)+_jump(t,-.29,0))
    return 51-43*reach+pull,-40-16*reach


def _runner(t):
    """Anchor each landing and the wig to the matching bare-headed pose."""
    if t<1.08:
        return 84,116,-4*_jump(t,.90,1.08),-1,-3,-69
    if t<2.39:
        f=_ramp(t,1.08,1.82)
        g=_ramp(t,1.82,2.55)
        side=1 if t<1.82 else -1
        n=int(9*(f+g))%5
        cx,cy=((6,-65),(8,-64),(9,-63),(7,-54),(2,-67))[n]
        return 85+n,116+57*f-66*g,-3*sin(4*pi*(f+g))**2,side,side*cx,cy
    if t<2.65:
        return 91,115-12*_ramp(t,2.39,2.65),-9*_jump(t,2.39,2.65),-1,-5,-59
    return 92,103,0,-1,0,-62


def _hat(p,guest,t):
    # The straw hat flips away. Let him chase it and catch it before it lands.
    if not .35<=t<2.39:return
    u=_ramp(t,.35,1.09)
    v=_ramp(t,1.09,2.39)
    x=116+58*u-83*v
    y=-66-44*_jump(t,.35,1.09)-37*_jump(t,1.09,2.39)-39*(u-v)
    p.save()
    p.translate(x,y)
    p.rotate(350*u+23*sin(v*8))
    p.scale(.63,.63)
    _pose(p,guest,83,0,21,side=1)
    p.restore()


def _wigtheft(p,s,t,behind):
    guest=s.luffy
    if guest and (not guest.parts.can('frame-93') or not guest.parts.point('frame-28','carry')):
        guest=None
    if behind:
        if not guest:return
        if t<-.82:
            _walk(p,guest,183,116,_ramp(t,-2.4,-1.13))
        elif t<.35:
            x,y=_snatch(t)
            p.save()
            p.translate(116,0)
            p.scale(-1,1)
            _tug(p,guest,0,116-x,y)
            p.restore()
        elif t<3.72:
            n,x,y,side,dx,dy=_runner(t)
            _hat(p,guest,t)
            if .90<=t<2.83:
                # Dark inner lining under the curls, behind Luffy's own hair.
                disk(p,(x+dx,y+dy-4),11,10,QColor('#151417'))
            _pose(p,guest,n,x,y,side)
        elif t<4.10:
            _pose(p,guest,93,103,-8*_jump(t,3.72,4.10))
        else:
            _walk(p,guest,103,178,_ramp(t,4.1,4.9))
        return
    if 0<=t<3.56:
        cx,cy=s.point('carry') or (0,-56)
        if not guest:
            # Without Luffy the wig springs free and waltzes on the beat.
            x=cx+97*_jump(t,0,3.56)
            y=cy-35*_jump(t,0,3.56)+14*sin(8*pi*t/3.56)
            s.wig(p,x,y,1.,720*t/3.56)
            _note(p,x-24,y-4,.8*sin(t*pi/3.56),-16,_PINK)
        elif t<.35:
            x,y=_snatch(t)
            s.wig(p,x-11,y,.6+.4*_ramp(t,0,.28),-15*_jump(t,0,.35))
        elif t<.90:
            v=_ramp(t,.35,.90)
            s.wig(p,lerp(40,113,v),lerp(-40,-69,v)-63*_jump(t,.35,.90),1+.05*v,360*v)
        elif t<2.83:
            n,x,y,side,dx,dy=_runner(t)
            lean=-10*side if 85<=n<=91 else 0
            s.wig(p,x+dx,y+dy,1.05,lean+4*sin(22*t))
        else:
            v=_ramp(t,2.83,3.56)
            s.wig(p,lerp(103,cx,v),lerp(-62,cy,v)-65*_jump(t,2.83,3.56),1.05-.45*v,-360*v)
    if guest:
        burst(p,116,-84,t-.90,_GOLD,27,12,.4)
        burst(p,90,-61,t-2.39,_MINT,23,9,.41)
        _heart(p,132,-99,7*_jump(t,2.69,3.53))
    burst(p,1,-55,t,_GOLD,28,10,.43)
    _sweat(p,16,-58,t-.47)
    _sweat(p,16,-58,t-1.21)
    burst(p,1,-56,t-3.56,_IVORY,32,14,.53)


def _milk(p,x,y,angle,scale):
    p.save()
    p.translate(x,y)
    p.rotate(angle)
    p.scale(scale,scale)
    tile(p,-3.5,-9,7,9,1,'#dbf5ff',_INK)
    _box(p,-6,-5,12,15,_wash(-5,15,('#c4effa','#fbfcff','#b5d1fc')),3,_INK)
    tile(p,-4.8,-11,9.6,3.7,1,'#3b87e6',_INK)
    tile(p,-5.8,-1,11.6,7,1,'#85acda')
    tile(p,-5.8,0,11.6,5,1,'#5073b2')
    disk(p,(0,2.5),2.8,2.8,QColor(_IVORY))
    disk(p,(0,2.5),1.4,1.4,QColor(_GOLD))
    p.restore()


def _repair(p,t):
    """Two halves of a cracked bone click together on the last gulp."""
    u=_show(t,1.34,3.58,.27)
    if not u:return
    join=settle((t-1.86)/.5)
    p.save()
    p.translate(0,-109-3*sin(t*4))
    p.scale(u,u)
    p.rotate(-13)
    for side in (-1,1):
        p.save()
        p.scale(side,1)
        p.translate(10*(1-join),0)
        p.rotate(14*(1-join))
        tile(p,-.35,-3.5,15,7,1,_IVORY,_INK)
        for y in (-3.4,3.4):
            disk(p,(15,y),4.7,4.7,QColor(_IVORY),_INK)
        tile(p,8,-2.9,9,5.8,1,_IVORY)
        p.restore()
    if join>.92:tile(p,-3,-3,6,6,0,_IVORY)
    _gleam(p,0,0,17*_jump(t,1.97,2.45))
    p.restore()
    for i in range(10):
        v=(t-1.82-i*.081)/1.1
        if not 0<v<1:continue
        p.save()
        p.translate((1 if i%2 else -1)*(19+18*sin(i+v*3)**2),-8-114*v)
        k=sin(pi*v)
        p.scale(k,k)
        if i%3==0:
            _gleam(p,0,0,8)
        else:
            for c,w in ((_INK,5.),(_MINT,3.5)):
                line(p,0,-4,0,4,c,w)
                line(p,-4,0,4,0,c,w)
        p.restore()


def _milkservice(p,s,t,behind):
    guest=s.sanji
    seat=85
    if behind:
        if not guest:return
        if t< -1.44:
            _walk(p,guest,169,seat,_ramp(t,-2.4,-1.44))
        elif t<.65:
            _pose(p,guest,37 if t< -1.03 else 39 if t<0 else 40,seat)
        elif t<3.93:
            _pose(p,guest,1 if t<2.13 else 41 if t<2.78 else 42 if t<3.3 else 40,seat)
        else:
            _walk(p,guest,seat,172,_ramp(t,3.93,4.9))
        return
    if -1.03<=t<0:
        x,y=_mark(guest,39,seat,(47,-48))
        u=_ramp(t,-.55,0)
        v=_jump(t,-.55,0)
        tx,ty=s.contact('frame-81') if s.parts.can('frame-81') else (19,-40)
        _milk(p,lerp(x,tx,u),lerp(y-10,ty,u)-28*v,-14*v,1-.41*u)
        _gleam(p,x+6,y-22,6*_jump(t,-1.03,-.55))
    if guest:_heart(p,93,-91,8*_jump(t,2.1,3.41))
    _repair(p,t)


_SCENES={'skulltest':_skulltest,'ampoverload':_ampoverload,
         'wigtheft':_wigtheft,'milkservice':_milkservice}


def draw(p,s,t,behind):
    if not -2.4<t<4.90:return
    p.save()
    try:
        p.setClipRect(QRectF(-115,-190,330,192),Qt.IntersectClip)
        p.setRenderHints(QPainter.Antialiasing|QPainter.SmoothPixmapTransform)
        p.setOpacity(p.opacity()*_show(t,-2.4,4.90))
        _SCENES[s.kind](p,s,t,behind)
    finally:
        p.restore()
