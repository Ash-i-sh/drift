"""Water-powered crew acts, sampled in stage units at the helmsman's palm cue."""
from math import cos, pi, sin, tau

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QPainter, QPainterPath, QPen

from crew_fx import _jump, _pose, _ramp, _sweat
from motion import clamp, lerp
from navigator_guests import _heart, _walk
from sniper_stage import sling
from suit_fx import burst, line, ring, tile
from suit_views import disk, metal, panel
from treasure_fx import _box, _gleam, _wash


_INK='#152039'
_FOAM='#edffff'
_TIDE='#42e4ff'
_GOLD='#ffce6c'
_BRASS=('#fffac7','#ffc452','#bc5317','#ffdb72')
_STEEL=('#a6ecff','#4091be','#193355','#26669c')
_CORAL=('#ffe59d','#ff7546','#c03349','#762644')


def _show(t,a,b,r=.24):
    return _ramp(t,a,a+r)*(1-_ramp(t,b-r,b))


def _drop(p,x,y,r):
    if r<.15:return
    disk(p,(x,y),r,r,metal((x-.3*r,y-.5*r),1.66*r,('#e7ffff','#50ebff','#237bc4')),'#adffff')


def _jet(p,source,end,t,stop=1.65,*,span=.29,arch=12,width=7):
    """The leading front and the trailing drop take the same curved path."""
    start=clamp((t-stop)/span)
    finish=clamp(t/span)
    if finish<=start:return
    def at(u):
        return (lerp(source[0],end[0],u),
                lerp(source[1],end[1],u)-4*arch*u*(1-u)+2*sin(11*u-t*21)*sin(u*pi))
    q=QPainterPath(QPointF(*at(start)))
    for i in range(1,13):
        q.lineTo(*at(lerp(start,finish,i/12)))
    p.setBrush(Qt.NoBrush)
    for colour,w in (('#295499',1.18),('#2ab9f5',1.),('#7efeff',.63),(_FOAM,.2)):
        p.setPen(QPen(QColor(colour),width*w,Qt.SolidLine,Qt.RoundCap))
        p.drawPath(q)
    for i in range(9):
        u=(i/9+2.3*t)%1
        if start<u<finish:
            x,y=at(u)
            _drop(p,x,y+sin(i*12.31)*width*(.7+.45*sin(14*t+i)),.95+.8*sin(17*u)**2)
    _drop(p,*at(finish),width*.59)


def _bubble(p,x,y,r,t):
    if r<.25:return
    # A translucent centre keeps the book and the rider visible.
    disk(p,(x,y),r,r,metal((x,y),r,('#002ea6ef','#0cc8fffc','#2dbbffef','#a929adf7')),_TIDE)
    ring(p,x,y,r*.94,_FOAM,1.6,104+6*sin(3*t),47)
    ring(p,x,y,r*.93,'#ffb9fa',1.3,217+9*cos(t*3),66)
    ring(p,x,y,r*.97,'#fefebf',.94,308,56)
    disk(p,(x-.68*r,y-.39*r),.082*r,.11*r,QColor(_FOAM))
    _gleam(p,x+.57*r,y-.81*r,3+1.7*sin(7*t))


def _fish(p,x,y,t,side=1,size=1):
    p.save()
    p.translate(x,y)
    p.scale(side*size,size)
    p.rotate(9*sin(t*7))
    a=3*cos(t*17)
    panel(p,QColor('#ffa945'),(-6,0),(-16+a,-6),(-14+a,0),(-16+a,6),edge='#833546')
    disk(p,(0,0),9,6,metal((-3,-4),14,_CORAL),_INK)
    ring(p,-4,0,4.6,'#ffebc8',2.1,-74,149)
    disk(p,(4,-.8),2.5,2.5,QColor(_FOAM))
    disk(p,(4.7,-.7),1.45,1.45,QColor(_INK))
    p.restore()


def _target(p,x,y,t):
    p.save()
    p.translate(x,y)
    p.rotate(7*sin(4*t))
    line(p,0,18,0,26,_GOLD,1.3)
    panel(p,QColor('#ffb847'),(0,17),(-4,24),(4,24),edge=_INK)
    for r,c in ((18,_INK),(17,'#ff675b'),(13,_FOAM),(9,'#fa4c4d'),(5,_FOAM),(2.5,_GOLD)):
        disk(p,(0,0),r,r,QColor(c))
    ring(p,0,0,15,'#ffbf9f',1.8,67,51)
    p.restore()


def _watersling(p,s,t,behind):
    # Measure the fork and the drawn pouch separately. Usopp is facing left.
    g=s.usopp
    fire=1.48
    hit=2.06
    x=142+12*_ramp(t,fire,fire+.43)
    n=(27 if t<-.65 else 28 if t<-.27 else 29 if t<.43 else 30 if t<.67
       else 31 if t<.89 else 32 if t<1.14 else 33 if t<fire else 34)
    if behind:
        if g:
            if t< -1.10:_walk(p,g,178,x,_ramp(t,-2.4,-1.10))
            elif t<fire+.36:_pose(p,g,n,x)
            elif t<2.93:_pose(p,g,43 if t<2.5 else 38,x)
            elif t<3.68:_pose(p,g,54 if t<3.37 else 57,x,-21*_jump(t,2.93,3.37))
            elif t<4.21:_pose(p,g,4,x)
            else:_walk(p,g,x,178,_ramp(t,4.21,4.90))
        return
    tx,ty=-58,-106+4*sin(3*t)
    if t<hit:_target(p,tx,ty,t)
    def mark(frame,name,default):
        pt=g.parts.point(f'frame-{frame:02d}',name) if g else None
        return (pt[0]*g.unit,(pt[1]-10)*g.unit) if pt else default
    hand=mark(n,'grip',(27,-50))
    pouch=mark(min(n,33),'carry',(-16*_ramp(t,.1,1.),-50))
    mx,my=mark(34,'grip',(27,-50))
    origin=mx+6,my-4
    d=t-fire
    if -1.85<d<.49:
        p.save()
        p.translate(x,0)
        p.scale(-1,1)
        sling(p,d,hand,pouch,origin,_TIDE)
        p.restore()
    if 0<t<1.38:
        _jet(p,s.point('carry') or (34,-39),(x-pouch[0],pouch[1]),t,.98,span=.31,arch=7,width=5)
    if .2<t<hit:
        if d<.1:
            u=1-cos(5*pi*max(0.,d))
            cx,cy=x-lerp(pouch[0],origin[0],u),lerp(pouch[1],origin[1],u)
        else:
            u=(d-.1)/(hit-fire-.1)
            cx=lerp(142+12*_ramp(.1,0,.43)-origin[0],tx,u)
            cy=lerp(origin[1],ty,u)-30*_jump(u,0,1)
            for i in range(6):
                _drop(p,cx+4*i,cy+2*sin(19*t+i),2-.31*i)
        _drop(p,cx,cy,8*_ramp(t,.24,1.08))
    ty=-106+4*sin(3*hit)
    burst(p,tx,ty,t-hit,_GOLD,42,25)
    # The arcing return spray lands just as Usopp begins to celebrate.
    _jet(p,(tx,ty),(154,-58),t-hit,.16,span=.87,arch=53,width=8)
    burst(p,154,-58,t-2.93,_TIDE,39,19)
    if g:_sweat(p,166,-40,t-3.48)


def _ride(t):
    u=_ramp(t,.75,1.89)
    v=_ramp(t,2.03,3.30)
    x=119-175*u+189*v
    y=-21-82*_ramp(t,.34,1.43)+72*_ramp(t,2.59,3.27)+3*sin(t*7)
    return x,y


def _bubbleride(p,s,t,behind):
    g=s.chopper
    x,y=_ride(t)
    r=17*_show(t,.17,3.42,.24)
    if behind:
        if not g:return
        if t<-.85:
            _walk(p,g,170,119,_ramp(t,-2.4,-.85))
        elif t<.03:_pose(p,g,37 if t<-.32 else 10,119)
        elif t<3.31:
            n=39 if t<.67 else 12 if t<1.51 else 40 if t<2.28 else 12 if t<3.1 else 42
            p.save()
            p.translate(x,(y-r+3)*_ramp(t,.03,.42)-19*_jump(t,.03,.42))
            scale=1-.265*_show(t,.03,3.31,.56)
            p.scale(scale,scale)
            _pose(p,g,n,0,side=-1 if t<1.90 else 1,tilt=6*sin(t*6))
            p.restore()
        elif t<4.21:
            u=_ramp(t,3.31,3.81)
            _pose(p,g,42 if t<3.81 else 10 if t<4.03 else 39,x,
                  -37*(1-u)-14*_jump(t,3.31,3.81)-6*_jump(t,3.81,4.11))
        else:_walk(p,g,133,167,_ramp(t,4.21,4.90))
        return
    if 0<t<.86:
        _jet(p,s.point('carry') or (34,-39),(x,y),t,.56,span=.24)
    for i in range(7):
        age=t-.064*(i+1)
        if .5<age<3.22:
            a,b=_ride(age)
            _drop(p,a+5*sin(i+t*7),b+2*i,3.5-i*.42)
    _bubble(p,x,y,r,t)
    if not g and r>5:_fish(p,x,y,t,-1 if t<1.90 else 1,r/20)
    _heart(p,135,-93,8*_jump(t,3.79,4.61))
    burst(p,133,-31,t-3.31,_TIDE,35,15)


def _readingpool(p,s,t,behind):
    g=s.robin
    x,y=121,-45
    size=_show(t,.14,3.92,.47)
    r=45*size
    if behind:
        if g:
            if t< -1.53:_walk(p,g,171,x,_ramp(t,-2.4,-1.53))
            elif t<4.09:
                n=(37 if t< -1.14 else 38 if t<-.78 else 39 if t<.54 else 40 if t<1.03
                   else 41 if t<1.45 else 42 if t<1.83 else 43 if t<2.60 else 44 if t<3.09
                   else 40 if t<3.47 else 39)
                _pose(p,g,n,x)
            else:_walk(p,g,x,171,_ramp(t,4.09,4.9))
        else:
            for a in (-1,1):
                panel(p,QColor('#fff3d3'),(x,y),(x+12*a,y-9,x+24*a,y-5),
                      (x+24*a,y+17),(x+12*a,y+15,x,y+21),edge='#452533')
                for j in range(4):
                    line(p,x+4*a,y+4*j+3,x+20*a,y+4*j,'#936549',1.2)
        return
    if 0<t<.80:
        _jet(p,s.point('carry') or (34,-39),(x-r,y),t,.52,span=.26)
    # Rain and tiny fish bounce on the dome, leaving the pages and tea dry.
    if .45<t<3.58:
        for j in range(17):
            u=(t-.46-.133*j)/.79
            if not 0<u<1:continue
            a=34*cos(17*j)
            dx=1 if a>0 else -1
            b=y-(45**2-a*a)**.5
            toss=clamp((u-.5)*2)
            cx=x+a+37*dx*toss
            cy=lerp(-157,b,clamp(2*u)**2)+23*toss-35*_jump(toss,0,1)
            if abs(u-.5)<.16:
                _gleam(p,x+a,b,4*_jump(u,.34,.66))
            if j%4==1:_fish(p,cx,cy,t,dx,.82)
            else:
                _drop(p,cx,cy,3.1)
                if u<.5:line(p,cx,cy-8,cx,cy-3,_TIDE,1.9)
    _bubble(p,x,y,r,t)
    if g and 1.39<t<2.65:
        for i in range(3):
            u=(t*1.6+i/3)%1
            disk(p,(x-7+2*sin(7*u),-66-15*u),1.6*u,3*u,QColor(240,255,255,int(176*(1-u))))
    burst(p,x,-51,t-3.64,_TIDE,47,17)


def _pump(p,t):
    """Two outriggers unfold, the tube clicks on, then the pressure dial redlines."""
    base=_ramp(t,-1.61,-1.1)
    arm=_ramp(t,-1.19,-.63)
    fill=_ramp(t,.24,1.59)
    blast=_jump(t,1.64,2.06)
    if not base:return
    p.save()
    p.setOpacity(p.opacity()*base*(1-_ramp(t,3.96,4.62)))
    p.translate(80+1.12*sin(58*t)*_show(t,1.11,1.85)-6*blast,-4)
    for side in (-1,1):
        x=side*20*base
        for w,c in ((6,_INK),(4,_GOLD)):
            line(p,0,-15,x,0,c,w)
        tile(p,x-6,-3,12,6,2,_INK,_GOLD)
    _box(p,-14,-34,28,27,_wash(-34,27,_STEEL),4,_INK)
    _box(p,-10,-31,20,18,QColor(_INK),3,_TIDE)
    level=14*fill*(1-_ramp(t,1.64,1.81))
    if level>.2:tile(p,-8,-15-level,16,level,1,_TIDE)
    for i in range(3):line(p,-8,-16-i*5,-3,-16-i*5,_FOAM,.8)
    if arm:
        p.translate(0,-39-54*(1-arm*arm)-2*_jump(t,-.63,-.43))
        p.rotate(-10-23*blast)
        _box(p,-17,-8,39,16,_wash(-8,16,_CORAL),2,_INK)
        for x in (-18,14,20):
            _box(p,x-2,-10,5,20,_wash(-10,20,_BRASS),1.4,_INK)
        disk(p,(23,0),3.2,9.7,QColor('#5c3542'),_INK)
        disk(p,(23,0),2.4,7.3,QColor(_INK))
        disk(p,(-1,0),10.8,10.8,metal((-6,-7),20,_BRASS),_INK)
        disk(p,(-1,0),8.4,8.4,QColor('#f8f6df'),_INK)
        ring(p,-1,0,6.1,'#fd4342',2,9,38)
        ring(p,-1,0,6.1,'#17b89c',1.8,57,118)
        a=2.96-2.78*fill+2.47*_ramp(t,1.66,2.03)
        line(p,-1,0,-1+6*cos(a),-6*sin(a),_INK,1.3)
        disk(p,(-1,0),1.7,1.7,QColor(_INK))
    p.restore()


def _backfire(p,s,t,behind):
    g=s.franky
    a=t-1.63
    x=122+44*_ramp(a,0,1.22)
    y=-80*_jump(a,0,1.22)-9*_jump(a,1.22,1.49)
    if behind:
        if not g:return
        if t< -1.83:_walk(p,g,169,x,_ramp(t,-2.40,-1.83))
        elif a<0:
            n=(49 if t< -1.51 else 51 if t< -1.25 else 52 if t<-.95 else 53
               if t<-.54 else 54 if t<-.32 else 51 if t<-.15 else 55 if t<.38
               else 2 if t<1.17 else 57)
            _pose(p,g,n,x)
        elif a<1.22:
            p.save()
            p.translate(x,y-34)
            p.rotate(360*_ramp(a,.09,1.17))
            _pose(p,g,44 if a<.46 else 9,0,34)
            p.restore()
        elif t<4.10:_pose(p,g,10 if a<1.41 else 59 if a<2.06 else 60,x,y)
        else:_walk(p,g,x,177,_ramp(t,4.1,4.9))
        return
    _pump(p,t)
    warning=_show(t,1.08,1.71,.16)
    if warning:
        p.save()
        p.translate(78,-72+3*sin(28*t))
        p.scale(warning,warning)
        panel(p,QColor('#ff734c'),(-12,10),(0,-12),(12,10),edge=_INK,width=1.3)
        line(p,0,-4,0,2,_INK,2.6)
        disk(p,(0,6),1.45,1.45,QColor(_INK))
        p.restore()
    if .65<a<2.74:
        # The pressure drops to zero, then the cannon springs a leak.
        for i in range(4):
            phase=(a*2.2+i/4)%1
            _drop(p,103+7*phase,-46+45*phase*phase,1.65*_show(a,.65,2.74))
    for impact in (-1.12,-.52,-.02):burst(p,95,-14,t-impact,_GOLD,15,7,.26)
    if 0<t<1.63:
        _jet(p,s.point('carry') or (34,-39),(64,-40),t,1.35,span=.22,arch=-4)
    if 0<a<.64:
        u=_jump(a,.01,.43)
        _jet(p,(102-10*u,-47-10*u),(x,y-35),a,.44,span=.15,arch=3,width=14)
    if not g and 0<a<1.56:
        _fish(p,x,y-35,t,1,2.3)
    burst(p,108,-49,a,_FOAM,37,19)
    burst(p,166,-9,a-1.22,_TIDE,30,18)
    if g:_sweat(p,171,-78,t-3.43)


def _surf(p,t):
    """A crest accelerates through Brook. Foam trails the receding current."""
    size=_show(t,.16,3.21,.48)
    if not size:return
    u=_ramp(t,.16,1.49)
    x=53+120*u-27*_ramp(t,1.57,3.03)
    y=-size*(16+45*_jump(t,.22,1.67))
    p.save()
    p.setOpacity(p.opacity()*size)
    panel(p,_wash(y,abs(y)+1,('#abfffb','#35c5f9','#2162bf')),
          (30,0),(x-18,-10,x-52,y+11,x-9,y),
          (x+11,y-6,x+24,y+6,x+23,y+21),
          (x+13,y+10,x+2,y+11,x+1,y+19),
          (x-1,-6,x+26,0),edge='#ccffff')
    for j in range(12):
        a=j/12
        dx=x-15+37*a
        dy=y+18*a*a-2+2*sin(17*t+j)
        disk(p,(dx,dy),3+1.8*cos(6*j+t),3.3,QColor(_FOAM))
    for j in range(17):
        a=(j/17-t*.9)%1
        _drop(p,x-24+51*a,y-23*sin(pi*a)-7*cos(j*7),1.3+.9*sin(9*t+j))
    for j in range(4):
        line(p,x-28-j*6,-3-j*4,x-15-j*5,-3-j*4,_TIDE,1.3)
    p.restore()


def _washaway(p,s,t,behind):
    g=s.brook
    j=_jump(t,.54,1.66)
    x=95+82*_ramp(t,.54,1.66)-83*_ramp(t,1.86,2.87)
    if behind:
        if not g:return
        if t< -1.21:_walk(p,g,165,x,_ramp(t,-2.4,-1.21))
        elif t<.54:_pose(p,g,1 if t<0 else 73,x)
        elif t<1.86:_pose(p,g,74,x,-49*j,tilt=14*j)
        elif t<2.87:_pose(p,g,75,x,-3*sin(16*t)**2)
        elif t<4.02:_pose(p,g,74 if t<3.45 else 73 if t<3.77 else 4,x)
        else:_walk(p,g,x,171,_ramp(t,4.02,4.9))
        return
    _jet(p,s.point('carry') or (34,-39),(58,-7),t,.76,span=.19,arch=5,width=9)
    _surf(p,t)
    if .54<=t<3.45:
        u=_ramp(t,.54,1.56)
        v=_ramp(t,1.56,2.89)
        lift=_ramp(t,2.89,3.45)
        cx=95+42*u-61*v+18*lift
        cy=-62+43*u-37*_jump(t,.54,1.56)-43*lift-47*_jump(t,2.89,3.45)
        cy+=2*sin(10*t)*_show(t,1.55,2.86)
        if g and g.parts.can('frame-76'):
            p.save()
            p.translate(cx,cy)
            p.rotate(360*(u-lift)+9*sin(8*t))
            p.scale(.46,.46)
            _pose(p,g,76,0,34)
            p.restore()
        else:_fish(p,cx,cy,t,1 if t<1.56 else -1,1.39)
        if 1.48<t<2.99:
            ring(p,cx,cy+8,19,'#86fbff',1.2,223,96)
    burst(p,96,-60,t-.54,_TIDE,31,17)
    burst(p,94,-69,t-3.44,_GOLD,28,14)
    if g:_sweat(p,185,-63,t-1.66)


_SCENES={'watersling':_watersling,'bubbleride':_bubbleride,'readingpool':_readingpool,
         'backfire':_backfire,'washaway':_washaway}


def draw(p,s,t,behind):
    if not -2.4<t<4.90:return
    p.save()
    try:
        p.setClipRect(QRectF(-100,-183,308,185),Qt.IntersectClip)
        p.setRenderHints(QPainter.Antialiasing|QPainter.SmoothPixmapTransform)
        p.setOpacity(p.opacity()*_show(t,-2.4,4.90))
        _SCENES[s.kind](p,s,t,behind)
    finally:
        p.restore()

