"""Brook's little ghost stories and an icy challenge on the deck."""
from math import cos, pi, sin

from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QColor, QPainter

from blade_fx import _cut, _dust, _glint
from crew_fx import _jump, _pose, _ramp, _sweat
from motion import clamp, lerp, settle
from navigator_guests import _walk
from petal_fx import Bloom, scatter
from suit_fx import burst, flare, line
from suit_views import disk, metal, panel
from tempo_fx import _charge, _cloud, bolt
from treasure_fx import _box, _gleam, _wash


_INK='#24213b'
_LIGHT='#fffae9'
_ICE='#8df8ff'
_SOUL='#73ffac'
_GOLD=('#fff8b7','#ffe175','#d58128','#844128')
_GLASS=('#e9ffff','#63faff','#38aecf','#4951c7')


def _show(t,a,b,d=.27):
    return _ramp(t,a,a+d)*(1-_ramp(t,b-d,b))


def _spirit(p,s,t,x,y,face=1,scale=1.):
    """All three visitors see the same soul leave and return to the body."""
    if not -1.14<t<2.48:return
    out=_ramp(t,-1.14,-.16)
    back=_ramp(t,1.69,2.48)
    flight=out*(1-back)
    rise=53*_jump(t,-1.14,-.16)+54*_jump(t,1.69,2.48)
    hx,hy=s.point('carry') or (s.dx,s.dy-43)
    x=lerp(hx,x,flight)
    y=lerp(hy,y,flight)-rise
    amount=scale*_show(t,-1.14,2.48,.42)
    for i in range(6):
        u=(t*1.24+i*.37)%1
        n=6+i*2
        _glint(p,x+amount*sin(4*t+i*3)*n,y+amount*(31+u*9-i*1.1),
               amount*(1-u)*2.6,_SOUL)
    pose=69 if t<-.16 or t>1.69 else 71 if t<.46 else 72
    s.ghost(p,x,y,t,size=amount,face=1 if t<-.2 else face if t<1.69 else -1,angle=9*sin(5*t),pose=pose)
    if t>2.08:flare(p,s.dx,s.dy-48,25,_SOUL,_jump(t,2.08,2.48))


def _bell(t):
    return _ramp(t,.30,.66)*(1-_ramp(t,1.57,1.94))


def _lamp(p,t,behind):
    """The reader's flower hand turns a flying ghost into a reading light."""
    trap=_bell(t)
    if behind:
        flare(p,0,-54,46+12*trap,_SOUL if trap else '#ffc148',.35+.4*trap)
        line(p,0,-3,0,-37,_INK,6)
        line(p,0,-3,0,-37,'#e28235',3.6)
        disk(p,(0,-3.5),14,3.5,_wash(-7,7,_GOLD),_INK)
        disk(p,(0,-19),5,6,_wash(-25,12,_GOLD),_INK)
        _box(p,-16,-37,32,6,_wash(-37,6,_GOLD),2,_INK)
        if not trap:
            _box(p,-5,-40,10,5,_wash(-40,5,_GOLD),1,_INK)
            disk(p,(0,-48),7,11,metal((-1,-44),15,('#fffed5','#ffcf57','#d37320')),_INK)
        return
    # The glass bell drops over the ghost, then lifts away.
    lift=42*(1-trap)
    p.translate(0,-lift)
    if not trap:return
    p.setOpacity(p.opacity()*min(1,2*trap))
    panel(p,'#35a8fff8',(-15,-37),(-19,-49,-16,-68,-8,-75),
          (8,-75),(16,-68,19,-49,15,-37),edge='#fffbea')
    line(p,-13,-62,-14,-50,'#fffbe6',1.6)
    _box(p,-11,-78,22,6,_wash(-78,6,_GOLD),1,_INK)
    disk(p,(0,-78),5,4,_wash(-82,8,_GOLD),_INK)


def _ghostreader(p,s,t,behind):
    robin=s.robin
    if behind:
        u=settle((t+2.34)/.67)
        p.save()
        p.translate(57,0)
        p.scale(u,u)
        _lamp(p,t,True)
        p.restore()
        if robin:
            if t< -1.36:
                _walk(p,robin,171,109,_ramp(t,-2.4,-1.36))
            elif t>4.01:
                _walk(p,robin,109,178,_ramp(t,4.01,4.9))
            else:
                frame=(37 if t<-.87 else 38 if t<-.51 else 39 if t<.39 else
                       40 if t<.76 else 39 if t<1.75 else 40 if t<2.03 else
                       39 if t<2.55 else 41 if t<2.81 else 42 if t<3.11 else
                       43 if t<3.78 else 44)
                _pose(p,robin,frame,109)
        else:
            # Without the reader, an open journal waits under the lamp.
            _box(p,82,-6,44,5,_wash(-6,5,_GOLD),1,_INK)
            for side in (-1,1):
                panel(p,_LIGHT,(104,-7),(104+8*side,-16,104+20*side,-10),
                      (104+20*side,-4),(104+10*side,-7,104,-5),edge=_INK)
        return
    trap=_bell(t)
    inside=_show(t,.30,1.98,.32)
    _spirit(p,s,t,57,-56-(1-inside)*(12+3*sin(7*t)),scale=.93-.49*inside)
    p.save()
    p.translate(57,0)
    _lamp(p,t,False)
    p.restore()
    if robin and .12<t<1.96:
        hand=getattr(s,'page_hand',None)
        if hand is None:
            s.page_hand=hand=Bloom(robin.parts)
        hand(p,6,57,-81-42*(1-trap),171,32,_show(t,.12,1.96,.22))
    scatter(p,t-.57,57,-78,30,8,.6)
    scatter(p,t-1.69,57,-93,27,9,.55)
    for start in (.72,1.02,1.33):_sweat(p,66,-66,t-start)
    if robin:
        _gleam(p,87,-47,3.8*_jump(t,2.62,3.67))
    for start in (2.63,3.17):_sweat(p,10,-61,t-start)


def _ghoststorm(p,s,t,behind):
    nami=s.nami
    startled=_jump(t,-.12,.52)
    x=108+29*_ramp(t,-.12,.52)
    y=-25*startled
    frame=(37 if t<-.12 else 9 if t<.52 else 10 if t<.8 else 47 if t<1.22 else
           25 if t<1.42 else 26 if t<1.57 else 27 if t<1.76 else 31 if t<2.39 else
           32 if t<2.55 else 33 if t<3.57 else 34 if t<3.88 else 46)
    cloud=(27+70*(1-_ramp(t,1.46,2.56))-37*_ramp(t,2.37,3.45),-129+3*sin(6*t))
    amount=_show(t,1.24,4.18,.69)
    if behind:
        if nami:
            if t< -1.32:_walk(p,nami,185,108,_ramp(t,-2.4,-1.32))
            elif t>4.04:_walk(p,nami,137,187,_ramp(t,4.04,4.9))
            else:_pose(p,nami,frame,x,y,tilt=14*startled)
        if amount:
            if nami:
                q=nami.parts.point(f'frame-{frame:02}','carry')
                if q:
                    tip=x-q[0]*nami.unit,y+(q[1]-10)*nami.unit
                    _charge(p,tip,t,cloud,_show(t,1.61,3.28,.32))
                    for a in (2.17,2.49):bolt(p,t-a,tip,cloud)
            p.save()
            p.translate(*cloud)
            p.scale(amount,amount)
            _cloud(p,0,0,1.02,True)
            for side in (-1,1):
                line(p,side*16,-6,side*6,-1,_INK,5)
                line(p,side*16,-6,side*6,-1,'#ffe75b',2.8)
            line(p,-5,8,0,5,_INK,1.9)
            line(p,0,5,5,8,_INK,1.9)
            p.restore()
        return
    _spirit(p,s,t,66+17*_ramp(t,-.1,.82)-36*_ramp(t,.82,1.64),
            -58-17*_jump(t,.04,1.12)+4*sin(6*t))
    if nami:
        for d in (-.09,.12,.41):_sweat(p,x+16,y-61,t-d)
        burst(p,103,-60,t+.1,'#ffe976',34,8,.42)
    # Bolts track Brook's bounce while the storm rolls overhead.
    if 2.56<=t<3.80:
        x,y=s.point('grip') or (s.dx,s.dy-68)
        for i,hit in enumerate((2.56,2.88,3.2)):
            tip=(x+i*6-6,y)
            bolt(p,t-hit,(cloud[0]+(i-1)*14,cloud[1]+9),tip)
            burst(p,*tip,t-hit,'#ffd955',31,11,.41)
    if 3.4<t<4.62:
        u=(t-3.4)/1.22
        for i in range(4):
            disk(p,(s.dx+12*sin(i+u*6),s.dy-68-36*u-i*5),4+5*u,5+4*u,
                 QColor(77,63,89,int(168*(1-u))))


def _bonfire(p,t):
    # Crossed logs and offset flame lobes. The green hue reaches them
    # when the spirit comes back across the deck.
    p.save()
    p.translate(51,0)
    f=_show(t,-2.4,4.9,.52)
    p.scale(f,f)
    gust=_show(t,1.74,2.41,.22)
    blaze='#4fe885' if gust else '#ff631b'
    flare(p,0,-19,56,blaze,.73+.07*sin(t*21))
    for sign in (1,-1):
        line(p,sign*14,-4,-sign*16,-13,_INK,9)
        line(p,sign*14,-4,-sign*16,-13,'#863832',7.3)
        disk(p,(sign*14,-4),4,4,QColor('#ffc06b'),_INK)
        disk(p,(sign*14,-4),1.9,1.9,QColor('#924225'))
    for i in range(3):
        x=(i-1)*8
        h=18+10*(i==1)+5*sin(12*t+i*4)
        end=x+sin(10*t+i)*4-9*gust
        panel(p,_wash(-h-9,h,(_LIGHT,'#a7ffd3' if gust else '#ffcc32',blaze)),
              (x,-7),(x-15,-15,end+4,-h,end,-h-10),(end+1,-h+4,x+15,-14,x,-7),
              edge=blaze)
    for i in range(10):
        a=(i*.31+1.31*t)%1
        dx=10*sin(9*i+4*a)-19*a*gust
        disk(p,(dx,-26-33*a),1-a,1.5*(1-a),QColor('#ffe587' if i%2 else _LIGHT))
    p.restore()


def _story(p,t):
    # A moonlit cemetery appears in Usopp's speech bubble.
    u=settle((t+1.58)/.5)*(1-_ramp(t,-.21,.17))
    if not u:return
    p.save()
    p.translate(106,-91)
    p.scale(u,u)
    panel(p,_INK,(-10,-8),(-21,10),(5,-8),edge=_LIGHT)
    _box(p,-45,-70,90,67,_wash(-70,67,('#161537','#334189','#996aec')),23,_LIGHT)
    disk(p,(16,-48),15,15,QColor('#ffeac0'))
    for i in range(5):
        _glint(p,-34+10*i,-42-16*sin(5*i)**2,1.1+.64*cos(t*6+i),_LIGHT)
    for i in range(5):
        x=-31+15*i
        h=-34-8*cos(i)
        panel(p,'#3e3274',(x-10,-17),(x+3,h),(x+14,-17),edge=None)
    panel(p,_INK,(-42,-19),(-7,-30,17,-16,42,-23),(40,-7,20,-4,0,-4),
          (-29,-4,-39,-10,-42,-19),edge=None)
    for x,y in ((-26,-19),(-6,-29),(21,-21)):
        _box(p,x-5,y-8,11,13,_wash(y-8,13,('#7483b9','#323054')),3,_INK)
        line(p,x-1,y-5,x-1,y,_INK,1.4)
        line(p,x-3,y-3,x+1,y-3,_INK,1.4)
    for i in range(3):
        x=-17+i*17+5*sin(5*t+i)
        y=-50+i*4
        d=5*sin(19*t+i)
        for sign in (-1,1):
            panel(p,_INK,(x,y),(x+sign*4,y-5,x+sign*9,y+d-2),
                  (x+sign*5,y+d-2,x+sign*3,y+2),(x,y+1),edge=None)
    p.restore()


def _campfire(p,s,t,behind):
    sniper=s.usopp
    progress=_ramp(t,-1.14,-.16)
    if behind==(t<-.16):
        _spirit(p,s,t,160,-55-36*(1-progress)-10*_jump(t,.11,1.28),-1,1.08)
    if behind:
        p.save()
        if not sniper:p.translate(0,31)
        _story(p,t)
        p.restore()
        if not sniper:
            p.save()
            p.translate(106,0)
            p.rotate(-7*_jump(t,.16,.67))
            panel(p,'#b94a38',(-32,-1),(-4,-54),(39,-1),edge=_INK)
            panel(p,_wash(-54,54,('#ffbf48','#e26832')),(-32,-1),(-4,-54),(24,-1),edge=_INK)
            panel(p,_INK,(-20,-1),(-4,-43),(10,-1),edge=_GOLD[1])
            for sign in (-1,1):
                disk(p,(-5+sign*5,-16),3,5,QColor(_LIGHT),_INK)
                disk(p,(-4+sign*5,-15),1.5,2.4,QColor(_INK))
            p.restore()
        elif t< -1.65:
            _walk(p,sniper,172,105,_ramp(t,-2.4,-1.65))
        elif t<.16:
            f=40 if t<-1.32 else 43 if t<-.88 else 44 if t<-.51 else 45
            _pose(p,sniper,f,105,-4*_jump(t,-1.32,-.89),1 if t>-.18 else -1)
        elif t<.78:
            u=_jump(t,.16,.78)
            _pose(p,sniper,54,105-20*_ramp(t,.16,.78),-33*u,1,12*u)
        elif t>=1.88:
            if t<2.33:
                _pose(p,sniper,48,-52)
            elif t<3.31:
                _pose(p,sniper,60,-52)
            else:
                _pose(p,sniper,49+int(9*t)%4,lerp(-52,-152,_ramp(t,3.31,4.82)),
                      -4*sin((t-3.31)*14)**2)
            _sweat(p,-43,-19,t-2.64)
        return
    _bonfire(p,t)
    # Leap over the fire and Brook, then land on the far side.
    if sniper and .78<=t<1.88:
        u=(t-.78)/1.10
        _pose(p,sniper,49+int(u*10)%4,lerp(85,-52,u),-83*_jump(u,0,.99)-4*sin(u*pi*5)**2,-1)
        _sweat(p,85-115*u,-56-83*_jump(u,0,.99),t-.97)
    burst(p,128,-61,t-.15,'#ffe27d',20,9,.44)
    if sniper:
        for when,x in ((.77,86),(1.85,-54),(3.34,-57)):_dust(p,x,t-when,.67)
    else:
        _glint(p,98,-14,5*_jump(t,.18,.59),_SOUL)


def _ice(p,t,x):
    # The wave first catches the far boot, then splinters from inside.
    f=_show(t,2.19,3.71,.27)
    if f:
        p.save()
        p.setOpacity(p.opacity()*f)
        panel(p,_wash(-8,8,_GLASS),(40,0),(42,-7,139,-12,x+28,-6),(x+34,0),edge=_ICE)
        p.restore()
    for i in range(8):
        a=2.19+i*.056
        c=x+(i-5)*15+3*sin(i*13)
        h=15+22*sin(4*i+3)**2+9*(i in (4,6))
        size=settle((t-a)/.42)*(1-_ramp(t,3.37,3.66))
        if size<=0:continue
        lean=i*2-8+5*sin(i*14)
        p.save()
        p.translate(c,0)
        p.scale(size,size)
        panel(p,_wash(-h,h,_GLASS),(-7,0),(-8,-h*.5),(lean,-h),(9,-h*.63),(8,-1),edge='#b8fbff')
        panel(p,'#85ffffff',(-8,-h*.5),(lean,-h),(-2,-h*.43),(7,0),edge=None)
        panel(p,'#73ddffff',(-2,-h*.43),(lean,-h),(9,-h*.63),edge=None)
        line(p,-2,-h*.43,6,-1,'#9cffffff',.85)
        _glint(p,lean,-h,3*_jump(t,a+.21,a+.82),_ICE)
        p.restore()
    u=clamp((t-3.42)/.77)
    if 0<u<1:
        for i in range(16):
            px=x+(68*sin(i*19)-9)*u
            py=-18-67*(.53+cos(i*4)**2*.45)*_jump(u,0,1)+18*u
            p.save()
            p.translate(px,py)
            p.rotate(i*59+420*u)
            p.scale(1-u,1-u)
            panel(p,_ICE,(-4,-3),(2,-6),(4,6),edge=_LIGHT)
            p.restore()


def _parry(p,t,opponent,impact):
    # A crossed block, then a blind parry in the middle of a turn.
    # Slide the guard into the thrust and let the impact push it back.
    if not opponent:return
    age=t-impact
    advance=_show(age,-.35,.5,.32)
    if impact<1:
        frame=25 if age<-.21 else 26 if age<-.12 else 27 if age<.29 else 28
        x=118-22*advance
    else:
        frame=(30 if age<-.26 else 68 if age<-.15 else 69 if age<.16
               else 70 if age<.27 else 71 if age<.47 else 27)
        x=118+6*advance
    _pose(p,opponent,frame,x+7*_jump(age,0,.36),-2*_jump(age,-.33,-.1))


def _iceduel(p,s,t,behind):
    zoro=s.zoro
    hit=.19 if t<.82 else 1.38
    if behind:
        if -.38<t<1.91:
            x=118
            _parry(p,t,zoro,hit)
        else:
            x=118+26*_ramp(t,2.27,2.63)
            if zoro:
                if t<-1.33:
                    _walk(p,zoro,187,118,_ramp(t,-2.40,-1.33))
                elif t>4.25:
                    _walk(p,zoro,144,187,_ramp(t,4.25,4.9))
                else:
                    frame=(34 if t<-.96 else 25 if t<-.64 else 26 if t<-.38 else
                           29 if t<2.17 else 30 if t<2.51 else 32 if t<3.17 else
                           27 if t<3.42 else 72 if t<3.98 else 10)
                    _pose(p,zoro,frame,x,-13*_jump(t,2.27,2.63)-25*_jump(t,3.42,3.98))
        if not zoro:
            # A rope-bound training post replaces an absent sparring partner.
            p.save()
            p.translate(x,-13*_jump(t,2.27,2.63))
            p.rotate(11*(_jump(t,.19,.59)+_jump(t,1.38,1.79)+_jump(t,2.27,2.63)))
            _box(p,-19,-5,38,5,_wash(-5,5,_GOLD),1,_INK)
            _box(p,-8,-70,16,66,_wash(-70,66,('#efbf81','#995435')),3,_INK)
            for i in range(6):line(p,-8,-56+i*4,8,-53+i*4,_GOLD[0],2)
            line(p,-5,-35,-41,-39,_INK,5)
            line(p,-5,-35,-41,-39,_LIGHT,2.5)
            p.restore()
        for when in (.19,1.38,2.29):
            _dust(p,89,t-when,.87)
        return
    tip=s.point('carry')
    grip=s.point('grip')
    if tip and -.32<t<2.81:
        _glint(p,*tip,3+.7*sin(t*14),_ICE)
        if grip:
            line(p,*grip,*tip,'#9cb8f9ff',2.4)
            line(p,*grip,*tip,_LIGHT,.8)
    for when,angle in ((.19,29),(1.38,-36),(2.3,-12)):
        age=t-when
        if -.06<age<.56:
            # Sparks stay at the point of contact as both blades recoil.
            x,y=(86,-38) if when<2 else (100,-16)
            p.save()
            p.translate(x,y)
            _cut(p,age+.05,angle,42,_ICE)
            _cut(p,age+.01,-angle,30,'#64ff9b')
            burst(p,0,0,age,'#fff297',39,12,.48)
            p.restore()
    _ice(p,t,144)
    _dust(p,144,t-3.98,.65)


_SCENES={'ghostreader':_ghostreader,'ghoststorm':_ghoststorm,'campfire':_campfire,'iceduel':_iceduel}


def draw(p,s,t,behind):
    if not -2.4<t<4.9:return
    p.save()
    try:
        p.setClipRect(QRectF(-115,-190,330,192),Qt.IntersectClip)
        p.setRenderHints(QPainter.Antialiasing|QPainter.SmoothPixmapTransform)
        p.setOpacity(p.opacity()*_show(t,-2.4,4.9,.24))
        _SCENES[s.kind](p,s,t,behind)
    finally:
        p.restore()
