"""Robin's little stage. Every hand and reaction shares the host clip's clock."""
from math import cos, pi, sin

from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QColor, QPainter

from crew_fx import _jump, _pose, _ramp, _sweat
from doctor_visits import _puff
from motion import clamp, lerp, settle
from navigator_guests import _heart, _walk
from suit_fx import burst, flare, line, tile
from suit_views import disk, metal, panel
from treasure_fx import _box, _gleam, _wash


_WINDOWS = {'headpats':(-2.25,4.25), 'cradle':(-2.2,4.6),
            'puppets':(-2.4,5.65), 'tickles':(-2.4,4.2)}
_INK = '#291733'
_GOLD = '#ffd478'


def _appear(t, a, b, d=.3):
    return _ramp(t,a,a+d)*(1-_ramp(t,b-d,b))


def _bunny(p, x, y, r, blink=False):
    """A velvet rabbit puppet doubles as a practice toy when guests are away."""
    p.save()
    p.translate(x,y)
    p.scale(r,r)
    for sign in (-1,1):
        disk(p,(sign*.48,-.89),.34,.91,QColor('#fff8e8'))
        disk(p,(sign*.48,-.92),.16,.66,QColor('#ff98b7'))
    disk(p,(0,0),1.,.83,metal((-.32,-.38),1.24,('#fffdf5','#ffeee1','#d69291')))
    for sign in (-1,1):
        disk(p,(sign*.42,-.04),.11,.025 if blink else .16,QColor(_INK))
        disk(p,(sign*.68,.18),.17,.095,QColor('#f88299'))
    disk(p,(0,.12),.105,.08,QColor(_INK))
    p.restore()


def _toy(p,x,y,blink=False):
    disk(p,(x,y-12),15,13,metal((x-4,y-18),22,('#fff3ae','#ed9956','#b76949')),_INK)
    _bunny(p,x,y-31,17,blink)


def _hands(p, arm, pose, x, y, length, angle, growth, flip=False):
    if growth<=0:
        return
    p.save()
    if flip:
        p.scale(-1,1)
        x=-x
    arm(p,pose,x,y,angle,length,growth)
    p.restore()


def _pat(p,t,behind,arm,guest):
    x=82.
    dance=clamp((t-1.55)/1.55)
    x-=8*sin(4*pi*dance)
    y=-12*sin(2*pi*dance)**2
    pose=1 if t<-.19 else 37
    if 1.55<t<3.1:
        pose=(38,39,40,37)[int(dance*12)%4]
    if behind:
        if guest:
            if t<-1.04:
                _walk(p,guest,177,x,_ramp(t,-2.25,-1.04))
            elif t>=3.43:
                _walk(p,guest,x,165,_ramp(t,3.43,4.25))
            else:
                _pose(p,guest,pose,x,y)
        else:
            _toy(p,x,y,t>.02)
        return
    if t< -1.03:return
    # Crown height changes as soon as the doctor blushes. Use that actual
    # frame's top edge to keep the fingertips just brushing the brim.
    key=f'frame-{pose:02d}'
    top=(guest.parts.box[key].top()-10)*guest.unit+2 if guest and guest.parts.can(key) else -60
    for i,side in enumerate((0,-1,1)):
        a=t-.18*i
        growth=_appear(a,-.89,1.43,.39)
        if not growth:continue
        beat=(a+.18)*2.5
        lift=8*(1-cos(2*pi*beat))*.5
        tx=x+side*13+2.4*sin(beat*pi)
        ty=top-lift+side*side*6
        _hands(p,arm,5,tx,ty,44-4*i,180 if not side else 139,growth,side>0)
        if lift<1.4 and growth>.94:
            _gleam(p,tx+4,ty-3,3*(1-lift/1.4))
    for j in range(8):
        u=(t+.03-.34*j)/1.03
        if 0<u<1:
            xx=x+(-1)**j*(23+12*sin(5*u+j))
            _heart(p,xx,-68-60*u,7.8*sin(pi*u))
    if 1.54<t<3.16:
        for sign in (-1,1):
            _gleam(p,x+sign*32,-18+7*sin(11*t),4*max(0,sin(16*t+sign)))


def _dream(p,t):
    f=_appear(t,.43,3.37,.4)
    if not f:return
    p.save()
    p.setOpacity(p.opacity()*f)
    for j in range(3):
        disk(p,(115+j*10,-94-j*10+3*sin(4*t-j)),2+j,2+j,QColor('#fffaf3'),_INK)
    p.translate(155,-134+6*sin(t*3))
    p.scale(f,f)
    disk(p,(0,0),33,26,QColor('#fff9eb'),_INK)
    for i in (-1,1):
        _gleam(p,21*i,-5+12*i,3+sin(t*5*i))
    p.rotate(18+8*sin(t*5))
    line(p,0,0,0,19,'#9c5848',3.6)
    line(p,0,0,0,19,'#ffe3bf',1.7)
    _puff(p,0,-6,12)
    p.restore()


def _cradle(p,t,behind,arm,guest):
    # Keep both supporting palms attached to the same rocking cot.
    up=_ramp(t,-.13,.69)*(1-_ramp(t,2.96,3.74))
    phase=sin((t-.42)*4)*up
    x=78+8*phase
    y=-49*up+2*sin(t*8)*up
    pose=48 if t<-.39 or t>3.65 else 47
    if behind:
        if guest and t< -1.16:
            _walk(p,guest,166,78,_ramp(t,-2.2,-1.16))
            return
        p.save()
        p.translate(x,y)
        p.rotate(8*phase)
        if guest:
            _pose(p,guest,pose,0,0)
        else:
            _toy(p,0,0,True)
        p.restore()
        return
    rest=_appear(t,-.55,4.17,.42)
    if rest:
        p.save()
        p.translate(x,y)
        p.rotate(8*phase)
        p.setOpacity(p.opacity()*rest)
        for side in (-1,1):
            _hands(p,arm,5,side*18,5,35,12,1,side>0)
        panel(p,_wash(-12,19,('#ffd3d4','#e8678b','#923762')),
              (-33,-11),(0,1,33,-11),(29,12,-29,12,-33,-11),edge=_INK)
        for i in range(-3,4):
            disk(p,(i*8,2-.54*i*i),1.24,1.24,QColor(_GOLD))
        p.restore()
    if t>-.5:
        _dream(p,t)
        for j in range(3):
            u=(t-.86*j)/1.3
            if 0<u<1:
                _heart(p,x-30-12*sin(pi*u),y-44-u*61,5.8*sin(pi*u))


def _tickles(p,t,behind,arm,captain):
    start=_ramp(t,-.09,.32)
    fall=_ramp(t,1.33,1.95)
    x=99+10*start+15*fall
    y=-17*_jump(t,1.33,1.95)-2.5*sin(14*t)**2*_appear(t,-.08,3.05)
    if behind:
        if captain:
            if t< -1.23:
                _walk(p,captain,181,99,_ramp(t,-2.4,-1.23))
            elif t>3.36:
                _walk(p,captain,x,178,_ramp(t,3.36,4.2))
            else:
                frame=(1 if t<-.45 else 13 if t<.06 else 39 if t<1.33 else
                       62 if t<1.95 else 53 if t<2.95 else 11 if t<3.22 else 7)
                _pose(p,captain,frame,x,y,tilt=4*sin(13*t)*_appear(t,.06,1.34))
        else:
            _toy(p,x,y,t>0)
        return
    for sign in (-1,1):
        phase=sin(31*t+sign)
        grow=_appear(t,-.72 if sign<0 else -.24,2.77 if sign<0 else 2.92,.39)
        if not grow:continue
        # The captain's waist follows a parabola, then drops to seated height.
        waist=lerp(-30,-14,fall) if captain else -13
        tx=x+sign*(10+2*phase)
        ty=y+waist+2*cos(t*18)
        _hands(p,arm,10 if phase<0 and not 1.3<t<2 else 7,tx,ty,45,70+5*sin(13*t),grow,sign>0)
        if 0<t<2.62 and phase<0:
            for j in (-1,1):
                line(p,tx,ty-5,tx+j*3,ty-8,'#ffea83',1.4)
    for i in range(6):
        a=t-.42*i
        if 0<a<.82:
            _sweat(p,x+(-1)**i*15,y-49+fall*14,a*.47)
            _gleam(p,x-24+(-1)**i*8,y-52+fall*14-29*a,3.6*sin(pi*a/.82))
    burst(p,x,-7,t-1.95,'#ffeaab',26,13,.46)


def _fox(p,t):
    for sign in (-1,1):
        panel(p,'#cb6634',(sign*6,-5),(sign*13,-13),(sign*12,2),edge=_INK)
    panel(p,_wash(-9,18,('#ffd066','#f06b29')),(-14,0),(-10,-13,10,-13,14,0),
          (0,18,-14,0),edge=_INK)
    panel(p,'#fff3d9',(-13,.5),(-7,-1,0,4),(7,-1,13,.5),(0,17,-13,.5),edge=None)
    for sign in (-1,1):
        disk(p,(sign*5,-2.2),1.5,.41 if .2<t<.41 else 1.65,QColor(_INK))
    disk(p,(0,3.2),1.9,1.2,QColor(_INK))
    panel(p,_GOLD,(-6,-9),(-8,-17),(-3,-14),(0,-20),(3,-14),(8,-17),(6,-9),edge=_INK)
    disk(p,(0,-13),1.5,1.5,QColor('#f84c72'))


def _monster(p,t):
    scale=settle((t-2.11)/.65)*(1-_ramp(t,4.18,4.7))
    if scale<.01:return
    p.save()
    p.translate(74-12*sin(4*t),-124-3*cos(9*t))
    p.scale(scale,scale)
    flare(p,0,0,54,'#ff91a4',.64)
    for sign in (-1,1):
        curl=7*sin(9*t+sign)
        p.save()
        p.scale(sign,1)
        panel(p,_INK,(11,2),(45,33,44,-30+curl,64,-4),
              (43,-12+curl,49,39,12,18),edge=None)
        panel(p,_INK,(9,-12),(28,-2,23,-20,32,-27+curl),
              (33,-14+curl,40,11,9,8),edge=None)
        p.restore()
    disk(p,(0,-1),24,23,metal((-5,-13),29,('#632b69','#301b47','#160e2b')),_INK)
    for sign in (-1,1):
        p.save()
        p.scale(sign,1)
        panel(p,'#fff792',(4,-3),(12,-4,17,-10),(16,4,7,6,4,-3),edge=None)
        disk(p,(10,-2),1.23,2.7,QColor('#6b1237'))
        p.restore()
    gape=4+3*sin(16*t)
    disk(p,(0,10),10,gape,QColor('#130d27'))
    for i in (-5,0,5):
        panel(p,'#fff6c7',(i-2,10-gape*.8),(i+2,10-gape*.8),(i,13-gape*.8),edge=None)
    p.restore()


def _show(p,t,arm):
    # The little proscenium rises as one object. Only the curtains close over
    # the cast, so the bulbs and apron remain visible until the final bow.
    arrive=_appear(t,-2.39,5.58,.57)
    if not arrive:return
    p.save()
    p.setOpacity(p.opacity()*arrive)
    p.translate(0,29*(1-arrive))
    tile(p,-27,-182,200,100,7,'#361e41',_INK)
    _box(p,-23,-178,192,92,_wash(-178,92,('#171f49','#58355f','#c45a71')),5,None)
    for i in range(16):
        x=-18+((37*i)%186)
        y=-170+((23*i)%65)
        _gleam(p,x,y,.8+1.6*max(0,sin(3*t+i)))
    for x in (28,118):
        panel(p,_wash(-175,91,('#b8ffd28b','#44ffc66a')),(x-3,-175),(x+3,-175),
              (x+48,-87),(x-48,-87),edge=None)
        disk(p,(x,-92),38,4.5,QColor('#53fff69d'))
    # The rabbit and fox masks ride the fingers even as the arms sprout.
    for side in (-1,1):
        growth=_appear(t,-1.33 if side<0 else -.89,3.69,.46)
        if growth<.01:continue
        close=_ramp(t,-.2,.84)*(1-_ramp(t,1.33,2.03))
        jump=_jump(t,.22,.86) if side<0 else _jump(t,.87,1.41)
        flee=_ramp(t,2.15,3.13)
        x=74+side*(38-24*close+31*flee+2*sin(6*t))
        y=-126-17*jump+3*sin(8*t+side)+9*flee
        p.save()
        p.setClipRect(QRectF(-22,-178,191,88),Qt.IntersectClip)
        _hands(p,arm,9 if side<0 else 3,x,y,42,3*sin(t*4+side),growth)
        p.translate(x,y+42*(1-growth))
        p.scale(growth,growth)
        p.rotate(side*12*sin(6*t))
        if side<0:
            _bunny(p,0,-3,12,.91<t<1.24)
        else:
            _fox(p,t)
        p.restore()
    _heart(p,74,-147-14*_ramp(t,.82,1.59),6*_jump(t,.72,1.79))
    _monster(p,t)
    opening=_appear(t,-1.9,5.34,.73)
    for sign in (-1,1):
        p.save()
        p.translate(73,0)
        p.scale(sign,1)
        # The brass-edged folds bunch up on each side.
        width=97-79*opening
        tile(p,96-width,-176,width+1,88,1,'#750e36')
        for j in range(6):
            r=width/6
            a=96-width+j*r
            panel(p,_wash(-176,91,('#fb6065','#ab1440','#de3456')),
                  (a,-172),(a+r,-172),(a+r,-91),(a+.6*r,-87,a,-91),edge='#851339')
        line(p,96-width,-177,96-width,-90,_GOLD,1.6)
        p.restore()
    tile(p,-27,-184,200,11,4,'#982944',_INK)
    tile(p,-27,-92,200,10,4,'#7c233f',_INK)
    for row in (-179,-87):
        for n in range(15):
            disk(p,(-18+n*13,row),1.88,1.88,
                 QColor('#fffbd8' if (n+int(4*t))%3 else '#ffa04c'))
    p.restore()


def _audience(p,t,guest,n):
    if not guest:return
    x=(57,105,158)[n]
    size=(.88,.76,.89)[n]
    p.save()
    p.scale(size,size)
    x/=size
    approach=(-1.34,-1.21,-1.01)[n]
    if t<approach:
        _walk(p,guest,x+(80-22*n)/size,x,_ramp(t,-2.39,approach))
    elif n==2 and t>2.68:
        # The sniper bolts across the footlights and hides behind Robin.
        run=clamp((t-2.68)/1.22)
        if run<1:
            _pose(p,guest,49+int(run*16)%4,lerp(x,-32,run),
                  -4*sin(8*pi*run)**2,tilt=-5)
        else:
            _pose(p,guest,48 if t<4.78 else 39,-32+5*_ramp(t,4.78,5.4),side=1)
    elif t>4.79:
        _walk(p,guest,x,x+(86-24*n)/size,_ramp(t,4.79,5.65))
    else:
        if t<-.3:
            pose=(11,12,2)[n]
        elif t<2.16:
            pose=((32,7),(37,40),(41,46))[n][int((t+.3)*4)%2]
        elif t<2.68:
            pose=(9,42,56)[n]
        else:
            pose=(53,4,4)[n]
        jump=_jump(t,2.12+.03*n,2.68)
        y=-2.6*sin(9*t)**2*_appear(t,-.32,4.5)-11*jump
        _pose(p,guest,pose,x,y)
        if t>2.68:
            _heart(p,x,-67-12*_ramp(t,2.8,3.65),6*_jump(t,2.8,4.1))
    p.restore()


def draw(p,kind,t,behind,arm,chopper,luffy,usopp):
    window=_WINDOWS.get(kind)
    if not window or not window[0]<t<window[1]:
        return
    p.save()
    try:
        p.setRenderHints(QPainter.Antialiasing|QPainter.SmoothPixmapTransform)
        p.setClipRect(QRectF(-116,-192,332,194),Qt.IntersectClip)
        p.setOpacity(p.opacity()*_appear(t,*window,.24))
        if kind=='headpats':
            _pat(p,t,behind,arm,chopper)
        elif kind=='cradle':
            _cradle(p,t,behind,arm,chopper)
        elif kind=='tickles':
            _tickles(p,t,behind,arm,luffy)
        elif behind:
            _show(p,t,arm)
            for i,guest in enumerate((luffy,chopper,usopp)):
                _audience(p,t,guest,i)
    finally:
        p.restore()
