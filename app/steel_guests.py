"""Small inventions built on the shipwright's clock. Coordinates follow his feet."""
from math import cos, pi, sin

from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QColor, QPainter

from crew_fx import _jump, _pose, _ramp, _sweat
from galley_fx import _cake, _plate, _steam
from motion import clamp, lerp, settle
from navigator_guests import _walk
from suit_fx import burst, flare, line, ring
from suit_views import disk, metal, panel
from treasure_fx import _box, _gleam, _wash


_INK = '#292036'
_HONEY = '#ffce53'
_GOLD = ('#fffaca','#ffcf50','#de6a26','#ffe07d')
_TIN = ('#e6fdff','#96c2da','#607396','#2d3456')
_LAGOON = ('#faffff','#5be1ec','#038aae','#182e54')
_RED = ('#ff9a69','#ea4039','#9d2940')
_CREAM = '#fff9e2'


def _show(t,a,b,d=.28):
    return _ramp(t,a,a+d)*(1-_ramp(t,b-d,b))


def _rivet(p,x,y,r,colours=_GOLD):
    disk(p,(x,y),r,r,metal((x-.3*r,y-.5*r),1.5*r,colours),_INK)


def _weld(p,s,t,at):
    if at<=t<at+.36:
        tip=s.point('carry')
        if tip and tip[1]>-18:
            burst(p,*tip,t-at,'#ffda66',19,9,.36)
            flare(p,*tip,12,'#78f6ff',1-_ramp(t,at,at+.18))


def _lion(p,t):
    """Cast brass figurehead with a fluted copper mane."""
    for n in range(10):
        p.rotate(36)
        panel(p,_wash(-20,10,('#fff269','#fb7a23','#b83e35')),
              (-6,-11),(0,-20),(6,-11),(0,-8),edge='#723127')
    for x in (-9,9):
        _rivet(p,x,-9,4)
    _rivet(p,0,0,13.5)
    for x in (-1,1):
        disk(p,(x*5,-2),1.65,2.5,QColor(_INK))
        disk(p,(x*5-.6,-3),.65,.65,QColor(_CREAM))
        disk(p,(x*2.7,4),4,3.5,QColor('#fff4c3'),'#b05a28')
    disk(p,(0,1),2.8,2,QColor(_INK))
    _gleam(p,10,-10,6*_jump(t,.92,1.54))


def _hull(p):
    # Clear bands of wood grain, brass trim and glass at notch scale.
    panel(p,_wash(-25,25,('#f98a39','#b34629','#692138')),
          (-43,-27),(-13,-21,20,-25,45,-28),(40,-7,20,0),(1,2,-24,0,-31,-6),
          edge=_INK,width=1.3)
    for y in (-18,-13,-8):
        line(p,y*.6-22,y,25-y*.4,y,'#883131',1.1)
    for x in range(-25,26,13):
        _rivet(p,x,-13,5)
        _rivet(p,x,-13,3.3,_LAGOON)
    panel(p,_wash(-28,8,_GOLD),(-44,-30),(-16,-24,19,-26,47,-32),(46,-25),
          (16,-19,-14,-18,-43,-24),edge=_INK)


def _rig(p,t):
    # The foresail catches the wind a beat after the mizzen.
    for x,y,w,start in ((-26,-64,12,-.56),(9,-89,23,-.02)):
        v=settle((t-start+.19)/.48)
        if not v:continue
        p.save()
        p.translate(x,-25)
        p.scale(1,v)
        top=y+25
        for col,d in ((_INK,4.),('#f8a24a',2.)):
            line(p,0,1,0,top,col,d)
            line(p,-w-2,top+9,w+2,top+9,col,d-.5)
        line(p,-w-1,1,0,top,_INK,1.1)
        line(p,0,top,w+6,1,_INK,1.1)
        sail=settle((t-start-.04)/.63)
        p.translate(0,top+10)
        p.scale(1,.06+.94*sail)
        d=-top-18
        bow=5+1.4*sin(6*t)
        panel(p,_wash(0,d,('#ffde98','#fffef0','#fff0cd','#e4a451')),
              (-w,0),(w,0),(w+bow,d*.55,w-1,d),(.5,d-7,-w+1,d),
              (-w+bow,d*.65,-w,0),edge='#783c2e',width=1.)
        if x>0:
            # A navigator's eight-point star on the mainsail.
            p.translate(3,d*.46)
            disk(p,(0,0),12,12,QColor('#114263'),'#c88634')
            for n in range(8):
                p.rotate(45)
                panel(p,_HONEY,(-2.5,0),(0,-8 if n%2 else -14),(2.5,0),edge=None)
            _rivet(p,0,0,3.5)
        else:
            for a in (-5,4):
                panel(p,'#f45331',(a-2,0),(a+2,0),(a+2+bow,d*.44,a+2,d-2),
                      (a-2,d-2),(a-2+bow,d*.44,a-2,0),edge=None)
        p.restore()


def _sloop(p,t):
    # Each part locks in with a separate hammer stroke.
    v=settle((t+1.43)/.58)
    if not v:return
    _rig(p,t)
    p.save()
    p.scale(v,v)
    _hull(p)
    p.restore()
    n=settle(t/.55)
    if n:
        p.save()
        p.translate(43+33*(1-n),-27)
        p.scale(n,n)
        _lion(p,t)
        p.restore()
    f=settle((t-.39)/.62)
    if f:
        p.save()
        p.translate(9,-90)
        p.scale(f,f)
        q=3*sin(8.5*t)
        panel(p,_wash(-10,13,_RED),(1,2),(-24,3+q),(-18,-4+q),(-24,-10+q),
              (1,-10),edge='#622439')
        _rivet(p,0,-10,2.2)
        p.restore()


def _shipyard(p,s,t,behind):
    launch=_ramp(t,1.25,4.56)
    bob=_jump(t,1.18,1.96)
    x=85+61*launch
    lift=3+19*bob+_ramp(t,1.65,2.)*(4+3*sin(7*t))
    if behind:
        # A brass launching rail puts the rear pin under the hammer head.
        rail=_show(t,-1.68,1.84,.32)
        if rail:
            p.save()
            p.translate(36,-2.8)
            p.scale(rail,rail)
            _box(p,-6,-2.5,93,5,_wash(-2.5,5,_GOLD),2,_INK)
            for offset in (0,27,54,81):
                _rivet(p,offset,0,2.5,_TIN)
            p.restore()
        p.save()
        p.translate(x,-lift)
        p.rotate(-11*bob+4*sin(t*6)*launch)
        _sloop(p,t)
        p.restore()
        return
    for cue in (-1.12,-.56,0,.54):
        _weld(p,s,t,cue)
    burst(p,84,-14,t-1.14,_HONEY,34,16,.49)
    if t<1.45:return
    # Each foam crest detaches from the bow and slows as the boat accelerates.
    swell=_ramp(t,1.45,1.98)
    for i in range(15):
        u=(1.57*t+i/15)%1
        dy=sin(7*u+i)*2
        px=x+39-116*u
        disk(p,(px,-3.4+dy),10*swell*sin(pi*u),2.2*swell,
             QColor('#e1ffff' if i%3 else '#4ddbf8'))
        if i%3==0:
            disk(p,(x+38+18*u,-5-13*sin(pi*u)),1.65*swell,1.65*swell,QColor('#b9fcff'))
    burst(p,x+20,-5,t-1.95,'#9adfff',24,15,.48)



def _stoneface(p,s,t,behind):
    actress=s.robin
    if behind:
        if not actress:return
        if t< -1.45:
            _walk(p,actress,157,95,_ramp(t,-2.4,-1.45))
            return
        laugh=sum(_jump(t,u,u+.31) for u in (2.71,3.03,3.35))
        frame=37 if t<-.99 else 38 if t<-.58 else 39 if t<.57 else 40 if t<.86 else (
            65 if t<1.05 else 66 if t<1.22 else 67 if t<1.47 else
            68 if t<2.44 else 64 if t<2.71 else 4 if t<3.73 else 72 if t<4.26 else 3)
        _pose(p,actress,frame,95,-4*laugh,tilt=3.6*laugh)
        return
    for i in range(3):
        age=t-i*.83
        burst(p,s.dx,-65+s.dy,age,(_HONEY,'#52dfff','#ff8fb4')[i],34,11,.4)
        _gleam(p,s.dx+18,-87+s.dy,7*_jump(age,.08,.52))
    if not actress:
        # The same three looks, judged by an unamused dressing-room mirror.
        line(p,94,-3,94,-61,_INK,6)
        line(p,94,-3,94,-61,_HONEY,3)
        _box(p,76,-6,36,6,_wash(-6,6,_GOLD),3)
        disk(p,(94,-47),28,36,_wash(-82,72,_GOLD),_INK)
        disk(p,(94,-47),24,32,_wash(-79,64,('#659ad7','#c3fbff','#418dae')),_INK)
        line(p,78,-55,93,-71,_CREAM,2.2)
        line(p,79,-48,87,-56,_CREAM,1.6)
        for x in (86,102):
            disk(p,(x,-47),2.1,3.2,QColor(_INK))
        line(p,89,-39,99,-39,_INK,1.6)
    # Reveal one deadpan dot for each hair change before the laugh breaks.
    v=_show(t,-.62,2.71)
    if v:
        p.save()
        p.translate(95,-97)
        p.scale(v,v)
        panel(p,_CREAM,(-4,8),(-9,19),(5,8),edge=_INK)
        _box(p,-23,-12,46,24,QColor(_CREAM),11,_INK)
        for i in range(3):
            u=settle((t+.16-i*.83)/.42)
            if u:disk(p,(10*i-10,0),2.8*u,2.8*u,QColor(_INK))
        p.restore()
    if 2.65<t<3.93:
        if actress:
            for a in (2.71,3.03,3.35):
                _sweat(p,107,-66,t-a)
        for side in (-1,1):
            for i in (-1,0,1):
                v=_show(t,2.65,3.93,.18)*(7+3*sin(20*t))
                x=95+side*22
                line(p,x,-65+i*6,x+side*v,-65+i*(6+.4*v),_HONEY,2.)
    burst(p,95,-97,t-2.66,'#ffce72',24,12,.37)


def _spinner(p,t):
    """A coin-operated delivery drone with counter-rotating propellers."""
    for side in (-1,1):
        x=21*side
        line(p,side*9,0,x,-6,_INK,4.5)
        line(p,x,-7,x,-13,_INK,2.4)
        _rivet(p,x,-7,4,_RED)
        for blade in (0,pi):
            a=side*t*24+blade
            line(p,x,-13,x+13*cos(a),-13+2*sin(a),_CREAM,2.3)
        _rivet(p,x,-13,2)
    disk(p,(0,-4),13,13,_wash(-17,23,_LAGOON),_INK)
    for x in (-3,3):
        disk(p,(x,-8),1.5,2.5,QColor('#f2ffff'))
    _box(p,-17,-4,34,13,_wash(-4,13,_RED),5,_INK)
    for x in (-11,11):
        _rivet(p,x,2,2.3,_LAGOON)
    _rivet(p,0,3,7)
    line(p,-2,3,2,3,'#713b30',2)
    for x in (-7,7):
        line(p,0,10,x,18,_INK,2.6)
        _rivet(p,x,18,2.5,_TIN)


def _bill(p,t):
    # The status dots switch to scarlet as the total rolls off the paper.
    v=settle((t-.66)/.61)
    if not v:return
    p.save()
    p.translate(88,-36)
    p.scale(v,v)
    length=108*_ramp(t,.94,2.35)
    y=-length
    if length>2:
        panel(p,_wash(y,length,('#fff2c5','#fffef3','#dfba83')),
              (-19,0),(-19,y),(19,y),(19,0),edge=_INK)
        for i in range(10):
            top=y+7+8.5*i
            if top>-5:break
            line(p,-13,top,-6+i%4*3,top,'#804745',1.7)
            for j in range(2+i%3):
                line(p,12-j*3,top-1.35,12-j*3,top+1.35,'#743649',1.5)
        if length>97:
            line(p,-15,y+90,15,y+90,'#a92b3c',1.2)
            # A printed bill with a growing row of gold coins.
            for i in range(5):
                _rivet(p,-12+i*6,y+97,3.)
        if length>105:
            u=settle((t-2.26)/.44)
            p.save()
            p.translate(19,y+6)
            p.rotate(14)
            p.scale(u,u)
            disk(p,(0,0),15,15,_wash(-15,30,_RED),_INK)
            line(p,0,-8,0,1,_CREAM,4)
            disk(p,(0,8),2.4,2.4,QColor(_CREAM))
            p.restore()
    _box(p,-24,-3,48,17,_wash(-3,17,_TIN),4,_INK)
    line(p,-18,0,18,0,_INK,2.3)
    for i in range(3):
        disk(p,(11+4*i,7),1.5,1.5,QColor('#98ff50' if t<2.2 else '#ff2e47'))
    p.restore()


def _receipt(p,s,t,behind):
    if behind:
        if s.nami:
            if t< -1.24:
                _walk(p,s.nami,184,135,_ramp(t,-2.4,-1.24))
            else:
                pose=39 if t<-.65 else 74 if t<.39 else 67 if t<.88 else (
                    40 if t<2.29 else 47 if t<3.45 else 87 if t<3.84 else 88)
                _pose(p,s.nami,pose,135,-8*_jump(t,3.42,3.91))
        return
    f=_show(t,-1.83,4.27,.47)
    if f:
        h=settle((t+1.44)/1.21)
        panic=_ramp(t,.86,1.89)
        p.save()
        p.translate(70-46*panic+4*sin(4*t),-22-h*71-panic*22+3*cos(6*t))
        p.rotate(7*sin(7*t)-20*panic)
        p.scale(f,f)
        _spinner(p,t)
        p.restore()
    _bill(p,t)
    for i in range(3):
        _sweat(p,-22,-66,t-2.33-.34*i)
    burst(p,107,-138,t-2.4,_HONEY,21,9,.4)
    if s.nami:
        for i in range(5):
            u=clamp((t-2.72-.16*i)/.62)
            if not 0<u<1:continue
            x=80+35*u
            y=-87+45*u-36*sin(pi*u)
            _rivet(p,x,y,4.4)
            _gleam(p,x-2,y-2,3*sin(pi*u))
        _gleam(p,129,-63,7*_jump(t,3.73,4.39))



def _oven(p,t):
    hot=_show(t,.53,3.84,.59)
    v=settle((t+1.85)/.89)
    if not v:return
    p.save()
    p.translate(65+1.6*sin(34*t)*hot,0)
    p.scale(v,v)
    for sign in (-1,1):
        _rivet(p,sign*14,-4,4,_TIN)
    _box(p,-21,-34,42,29,_wash(-34,29,_RED),7,_INK)
    _box(p,-23,-39,46,9,_wash(-39,9,_TIN),4,_INK)
    line(p,-13,-36,13,-36,_INK,3.3)
    _rivet(p,-5,-19,10,_TIN)
    disk(p,(-5,-19),8,8,QColor('#471f46' if t>1.19 else '#103454'))
    ring(p,-5,-19,6,'#75e7ff',1.9,82,91)
    ring(p,-5,-19,6,'#ff5a2b',1.9,7,65)
    a=2.84-1.4*_ramp(t,-1,.15)-1.21*hot+.15*hot*sin(21*t)
    line(p,-5,-19,-5+5*cos(a),-19-5*sin(a),_CREAM,1.5)
    _rivet(p,-5,-19,1.5)
    for n in range(2):
        _rivet(p,12,-24+n*10,3.4,_GOLD if n else _LAGOON)
    flare(p,0,-38,29,'#ff5d1f',hot*(.51+.32*sin(24*t)))
    _steam(p,t,0,-37,hot)
    p.restore()


def _platter(cook):
    if cook:
        mark=cook.parts.point('frame-39','carry')
        if mark:
            return 141-mark[0]*cook.unit,(mark[1]-10)*cook.unit
    return 114.,-41.


def _delivery(p,t,from_t,to_t,target,peak,until):
    if not from_t<t<until:return
    u=clamp((t-from_t)/(to_t-from_t))
    x,y=target
    p.save()
    p.translate(lerp(65,x,u),lerp(-35,y,u)-peak*4*u*(1-u))
    p.rotate(360*u if x>65 else -360*u)
    f=_show(t,from_t,until,.12)
    p.scale(f,f)
    _cake(p)
    p.restore()


def _superchef(p,s,t,behind):
    chef=s.sanji
    if behind:
        if not chef:return
        if t< -1.14:
            _walk(p,chef,182,141,_ramp(t,-2.4,-1.14))
        elif t<1.32:
            _pose(p,chef,41 if t<-.58 else 39,141)
        else:
            hop=_jump(t,1.32,1.87)
            frame=45 if t<1.67 else 93 if t<2.64 else 46 if t<3.64 else 48
            _pose(p,chef,frame,141+18*_ramp(t,1.32,1.87),-20*hop,tilt=11*hop)
            _sweat(p,178,-63,t-2.64)
        return
    _oven(p,t)
    for at in (-.98,-.78,-.59):
        _weld(p,s,t,at)
    target=_platter(chef)
    if not chef:
        f=_show(t,-.78,1.48,.25)
        if f:
            p.save()
            p.translate(target[0],0)
            p.scale(f,f)
            line(p,0,-2,0,-38,_INK,5)
            line(p,-.7,-2,-.7,-38,_HONEY,2)
            _box(p,-11,-5,22,5,_wash(-5,5,_TIN),2)
            p.translate(0,target[1]+5)
            _plate(p)
            p.restore()
    _delivery(p,t,-.53,.25,target,47,1.32)
    _gleam(p,target[0]+8,target[1]-10,5*_jump(t,.28,.86))
    for i in range(3):
        a=1.11+i*.19
        burst(p,65,-39,t-a,'#ff915b',23,13,.45)
        _delivery(p,t,a,a+.93,(113+i*30,-2),82+i*6,3.97+i*.18)
    # The hardest launch lands the last cake precisely on the hair tuft.
    top=s.point('grip') if 2.3<=t<3.8 else None
    if top:
        u=_ramp(t,2.3,2.57)
        top=(lerp(s.dx,top[0],u),lerp(s.dy-74,top[1],u))
    _delivery(p,t,1.77,2.6,top or (s.dx,s.dy-74),82,3.79)
    if top:
        burst(p,*top,t-2.60,_HONEY,27,14,.39)
        _sweat(p,22,-63,t-2.98)


def _compass(p,angle):
    _rivet(p,0,-24,5,_TIN)
    _rivet(p,0,0,23)
    disk(p,(0,0),19,19,_wash(-19,38,('#4c6588','#1f2547')),_INK)
    for i in range(12):
        a=i*pi/6
        r=14 if i%3==0 else 16
        line(p,r*cos(a),r*sin(a),17*cos(a),17*sin(a),_CREAM,1.2)
    p.save()
    p.rotate(angle)
    panel(p,'#ff5244',(0,-6),(-16,0),(0,6),edge='#ffeda9')
    panel(p,_CREAM,(0,-6),(14,0),(0,6),edge='#ffeda9')
    _rivet(p,0,0,3)
    p.restore()


def _gps(p,s,t,behind):
    zoro=s.zoro
    if behind:
        if not zoro:return
        if t< -1.25:
            _walk(p,zoro,175,97,_ramp(t,-2.4,-1.25))
        elif t<1.28:
            frame=1 if t<-.67 else 43 if t<.33 else 44 if t<.97 else 45
            _pose(p,zoro,frame,97)
        elif t<2.53:
            _walk(p,zoro,97,179,_ramp(t,1.28,2.53))
        else:
            v=_jump(t,2.65,3.22)
            _pose(p,zoro,46 if t<2.82 else 21 if t<3.2 else 44,179,-22*v,
                  1 if t<3.04 else -1,9*v)
            _sweat(p,187,-58,t-3.51)
        return
    # The dial floats up from the hand, then keeps trying to direct him left.
    v=settle((t+.92)/.64)
    if not v:return
    h=_ramp(t,-.9,.11)
    tip=s.point('carry') if t<-.6 else None
    x,y=tip or (34,-38)
    release=_ramp(t,-.84,-.60)
    x=lerp(lerp(x,34,release)+13,96,h)
    y=lerp(lerp(y,-38,release)-18,-114,h)+2*cos(t*6)-12*_jump(t,-.88,.09)
    p.save()
    p.translate(x,y)
    p.scale(v,v)
    spin=720*_ramp(t,2.64,3.67)
    _compass(p,spin+120*(1-h)+5*sin(t*7))
    p.restore()
    a=_show(t,.12,3.31,.45)
    if a:
        p.save()
        p.setOpacity(p.opacity()*a)
        for i in range(3):
            x=55-i*17
            bright=(i==int(t*7)%3)
            for sign in (-1,1):
                line(p,x+4,-110+sign*7,x-4,-110,_INK,6)
                line(p,x+4,-110+sign*7,x-4,-110,_CREAM if bright else _HONEY,3.9)
        p.restore()
    # Dust tracks his actual path in the opposite direction.
    for i in range(6 if zoro else 0):
        u=(t-1.38-i*.17)/.69
        if 0<u<1:
            disk(p,(93+13*i-15*u,-3-u*6),2+u*5,2+u*4,QColor(245,212,162,int(211*(1-u))))
    burst(p,96,-113,t-2.65,'#ffe781',40,14,.5)
    for i in range(3):
        _sweat(p,118,-131,t-3.02-.29*i)


_SCENES={'shipyard':_shipyard,'stoneface':_stoneface,'receipt':_receipt,
         'superchef':_superchef,'gps':_gps}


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

