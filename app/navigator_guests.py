"""Visitors and shared props for the navigator's four crew encounters."""
from math import cos, pi, sin

from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QColor, QPainter

from crew_fx import _jump, _pose, _ramp, _sweat, _tug
from motion import lerp, settle, smooth
from suit_fx import burst, flare, line, ring
from suit_views import disk, metal, panel
from treasure_fx import _gleam, _wash


def _walk(p,actor,a,b,u):
    # Phase follows distance along the floor, including the eased first step.
    stride=abs(b-a)*u/(24*actor.unit)
    pose=actor.parts.motion.get('walk') or ('frame-01',)
    key=pose[int(stride*len(pose))%len(pose)]
    if actor.parts.can(key):
        p.save()
        p.translate(lerp(a,b,u),-2*sin(stride*2*pi)**2)
        p.scale(actor.unit if b>a else -actor.unit,actor.unit)
        p.translate(0,-10)
        actor.parts.draw(p,key)
        p.restore()


def _heart(p,x,y,size):
    if size<.05:
        return
    p.save()
    p.translate(x,y)
    p.scale(size,size)
    panel(p,metal((-.46,-.5),1.62,('#fff0cc','#ff6984','#f72757','#a30d52')),
          (0,1),(-2.18,-.38,-.56,-1.64,0,-.45),
          (.56,-1.64,2.18,-.38,0,1),edge='#912042',width=.1)
    p.restore()


def _swoon(p,t,x):
    for i in range(5):
        u=(t-i*.17)/1.14
        if 0<u<1:
            dx=(17+6*sin(7*u+i*5))*(1 if i%2 else -1)
            _heart(p,x+dx,-63-55*u,(4+2*i%3)*sin(pi*u)**.55)


def _bouquet(p):
    """Folded paper, ribbon and three roses, anchored at the stems."""
    panel(p,_wash(-25,28,('#fff7cc','#e49c75','#b45258')),(-13,-19),
          (-4,6),(4,6),(14,-19),(3,-22),edge='#804236')
    for side in (-1,1):
        panel(p,QColor('#469858'),(side,-13),(side*7,-25,side*16,-24),
              (side*10,-14,side,-13),edge='#20513b')
    for x,y,light,dark in ((-8,-19,'#ff9392','#bd1253'),(8,-19,'#fff79d','#ff761e'),
                           (0,-24,'#ffe4ce','#e7194e'),(0,-15,'#ffacc2','#bd1b57')):
        for j in range(5):
            a=j*2*pi/5
            dx,dy=x+3.3*cos(a),y+3.3*sin(a)
            disk(p,(dx,dy),3.4,3.4,metal((dx,dy-2),5,(light,dark)),dark)
        disk(p,(x,y),3.3,3.3,metal((x+1,y-2),5,(light,dark)))
    panel(p,QColor('#fff3ca'),(-12,-15),(2,0),(7,3),(11,-13),
          (2,-8,-12,-15),edge='#dc916b')
    for side in (-1,1):
        panel(p,QColor('#de164f'),(0,0),(9*side,-7,11*side,3,0,0),edge='#9b1c35')
        line(p,0,0,side*5,6,'#d6274a',1.5)


def _glass(p,t):
    """A citrus soda in a footed glass, aligned to the receiving palm."""
    sip=_ramp(t,1.91,1.99)*(1-_ramp(t,2.84,2.94))
    p.translate(1.7*sip,4*sip)
    p.scale(.67-.09*sip,.67-.09*sip)
    p.translate(0,-7)
    line(p,0,1,0,7,'#b1f7ff',1.6)
    disk(p,(0,7),5,1.2,QColor('#efffff'),'#407c93')
    panel(p,_wash(-11,16,('#fffdf2','#ffeeba','#ff7c1d','#e72c42')),
          (-7,-11),(-6,9,6,9,7,-11),edge='#bef7ff',width=1.4)
    disk(p,(0,-11),7,1.75,QColor('#ffbc2a'),'#fff8cc')
    line(p,-4,-7,-3,-3,'#fffae5',1.4)
    for i in range(4):
        u=(t*1.4+i*.25)%1
        disk(p,(2*cos(6*i+u),-1-8*u),.65,.65,QColor('#fffada'))
    for col,w in (('#883752',1.95),('#ffecbd',.85)):
        line(p,-2,-9,-3,-16+5*sip,col,w)
        line(p,-3,-16+5*sip,-7-3*sip,-16+5*sip,col,w)
    disk(p,(6,-13),4.9,4.9,QColor('#ffd456'),'#ef6714')
    for i in range(6):
        a=i*pi/3
        line(p,6,-13,6+4*cos(a),-13+4*sin(a),'#fff5a8',.8)
    panel(p,QColor('#73bf41'),(6,-16),(6,-20,13,-21),(10,-16,6,-16),edge='#286235')


def _smitten(p,t,behind,tip,chef):
    if not -3<t<4.6:
        return
    p.setOpacity(p.opacity()*_ramp(t,-3,-2.8)*(1-_ramp(t,4.25,4.57)))
    if behind:
        if not chef:
            return
        if t< -2.39:
            _walk(p,chef,182,144,_ramp(t,-3,-2.39))
        elif t< -1.52:
            pose=1 if t< -2.2 else 95 if t< -1.85 else 96
            _pose(p,chef,pose,144,-10*_jump(t,-2.13,-1.65))
        elif t< -.78:
            _walk(p,chef,144,78,_ramp(t,-1.52,-.78))
        elif t<.19:
            _pose(p,chef,42,78)
        elif t<1.25:
            _pose(p,chef,39 if t<.63 else 41,78)
        elif t<2.88:
            _pose(p,chef,95 if t<2.08 else 96,78,-3*sin(8*t)**2)
        elif t<3.57:
            _pose(p,chef,43,78)
        else:
            _pose(p,chef,95,78,-12*_jump(t,3.58,4.09))
        _swoon(p,t+2.24,144)
        _swoon(p,t-1.27,78)
        _swoon(p,t-3.59,78)
        return
    if t>-.76 and chef:
        u=_ramp(t,-.17,.37)
        s=settle((t+.76)/.44)
        p.save()
        p.translate(lerp(53,41,u),lerp(-37,-7,u)-4*_jump(t,-.17,.37))
        p.rotate(-23+31*u)
        p.scale(s,s)
        _bouquet(p)
        p.restore()
    if .20<t<3.36:
        x,y=tip if tip and t>=1 else (25,-40)
        u=_ramp(t,.60,1) if chef else 1.
        s=settle((t-.2)/.39)*(1-_ramp(t,3.14,3.36))
        p.save()
        p.translate(lerp(49,x,u),lerp(-48.5,y,u)-4*_jump(t,.60,1))
        p.scale(s,s)
        _glass(p,t)
        p.restore()
        if .21<t<.61 and chef:
            _gleam(p,54,-63,5*sin((t-.21)*pi/.40))


def _orange(p,x,y,angle=0):
    p.save()
    p.translate(x,y)
    p.rotate(angle)
    disk(p,(0,0),6.4,6,metal((-2,-3),10,('#ffef96','#ffa20f','#f46212','#af320f')),'#963623')
    disk(p,(-2.8,-2),1.22,.74,QColor('#ffedb2'))
    panel(p,QColor('#509c37'),(0,-5),(0,-10,6,-10),(4,-5,0,-5),edge='#216044')
    p.restore()


def _basket(p):
    p.save()
    p.translate(53,-1)
    for color,width in (('#6e3726',3.4),('#ffd57d',1.88)):
        ring(p,0,-11,15.5,color,width,0,180)
    for i,x in enumerate((-12,0,12,-6,6)):
        _orange(p,x,-13-i//3*8,(-1)**i*14)
    panel(p,_wash(-14,14,('#ffdf9e','#d98a44','#84422a')),
          (-19,-13),(-14,-.2),(-5,1.3,10,1.3,14,-.2),(19,-13),edge='#662b25')
    for i in range(-3,4):
        line(p,5*i,-11,4*i,-1,'#8a4425',1.1)
    for row in range(3):
        for j in range(-3,3):
            a=4.4*j
            y=-10+3.4*row
            line(p,a,y,a+4.2,y,('#ffe29d' if (row+j)%2 else '#ba6f37'),1.6)
    line(p,-18,-13,18,-13,'#8c4725',4.)
    line(p,-18,-14,18,-14,'#ffd680',1.8)
    p.restore()


def _stolen(p,t,behind,guest):
    if not -2.6<t<3.6:
        return
    p.setOpacity(p.opacity()*_ramp(t,-2.6,-2.34)*(1-_ramp(t,3.24,3.56)))
    grab=_ramp(t,-1.16,-.91)
    pull=_ramp(t,-.84,-.59)
    tx=lerp(87,59,grab)+28*pull
    ty=lerp(-40,-27,grab)-14*pull
    if behind:
        _basket(p)
        if not guest:
            _orange(p,53,-27)
            return
        if t< -1.72:
            _walk(p,guest,180,128,_ramp(t,-2.6,-1.72))
        elif t< -1.16:
            _pose(p,guest,32 if t< -1.34 else 26,128)
        elif t< -.59:
            p.save()
            p.translate(128,0)
            p.scale(-1,1)
            _tug(p,guest,0,128-tx,ty)
            p.restore()
        elif t<.14:
            _pose(p,guest,32 if t<-.04 or not guest.parts.can('frame-46') else 46,128)
        elif t<.69:
            u=_ramp(t,.14,.69)
            frame=9 if t<.52 or not guest.parts.can('frame-62') else 62
            _pose(p,guest,frame,128+22*u,-30*_jump(t,.14,.69),-1,19*sin(pi*u))
        elif t<1.04:
            _pose(p,guest,62 if guest.parts.can('frame-62') else 11,150,-5*_jump(t,.69,.96))
        elif t<2.44:
            _pose(p,guest,52 if guest.parts.can('frame-52') else 41,150,-5*_jump(t,1.09,1.34))
            _sweat(p,164,-58,t-1.45)
        elif t<2.78:
            _pose(p,guest,13,150)
        else:
            _walk(p,guest,150,181,_ramp(t,2.78,3.65))
        return
    if not guest:
        return
    # The near bite is interrupted. One bounce off the hat and it lands
    # back on the exact same spot in the basket.
    if t<-.88:
        _orange(p,53,-27)
    elif t<-.59:
        _orange(p,tx-6,ty,100*pull)
    elif t<0:
        u=_ramp(t,-.59,-.32)
        _orange(p,lerp(81,116,u),lerp(-41,-45,u)-13*_jump(t,-.59,-.32),100+260*u)
    elif t<1.1:
        _orange(p,lerp(116,146,smooth(t/1.1)),lerp(-45,-74,t/1.1)-91*_jump(t,0,1.1),550*t)
    elif t<2.23:
        u=(t-1.1)/1.13
        _orange(p,lerp(146,53,u),lerp(-74,-27,u)-56*_jump(u,0,1),605+475*u)
        burst(p,146,-71,t-1.10,'#ffdc57',15,6,.27)
    else:
        _orange(p,53,-27-6*_jump(t,2.23,2.55))
        burst(p,53,-25,t-2.23,'#ffc745',17,8,.36)
    if .73<t<2.38:
        for i in range(3):
            a=8*t+i*2*pi/3
            _gleam(p,150+17*cos(a),-77+4*sin(a),3.2+sin(14*t+i))


def _compass(p,x,t):
    if not 0<t<.95:
        return
    p.save()
    p.translate(x,-37)
    u=settle(t/.38)*(1-_ramp(t,.54,.95))
    p.scale(u,u)
    flare(p,0,0,30,'#1ccfd3',.75)
    disk(p,(0,0),18,18,metal((-5,-5),26,('#2496a3','#0a495e','#142143')),'#764424')
    ring(p,0,0,18,'#ffd579',1.85)
    for j in range(16):
        line(p,0,-16,0,-12 if j%4==0 else -14,'#fff3bc',1.1)
        p.rotate(22.5)
    p.rotate(630*smooth(t/.74))
    panel(p,QColor('#ff4938'),(-4,0),(0,-16),(4,0),edge='#461632')
    panel(p,QColor('#fffcd2'),(-4,0),(0,16),(4,0),edge='#224056')
    disk(p,(0,0),2.45,2.45,QColor('#ffc957'),'#4c3425')
    p.restore()


def _wrongway(p,t,behind,guest):
    if not behind or not guest or not -3<t<4:
        return
    p.setOpacity(p.opacity()*_ramp(t,-3,-2.8)*(1-_ramp(t,3.64,3.98)))
    if t< -1.97:
        _walk(p,guest,170,87,_ramp(t,-3,-1.97))
    elif t<.18:
        frame=43 if t< -1.32 else 44 if t< -.58 else 4 if t< -.16 else 45
        _pose(p,guest,frame,87)
    elif t<1.57:
        _walk(p,guest,87,-82,_ramp(t,.18,1.57))
    elif t<1.94:
        _pose(p,guest,46,-82,-8*_jump(t,1.57,1.94))
    elif t>2.43:
        u=_jump(t,2.43,2.90)
        _pose(p,guest,46 if t<2.95 else 4 if t<3.6 else 3,148,-13*u)
        _sweat(p,165,-56,t-3.08)
    _compass(p,-82,t-1.63)
    _compass(p,148,t-1.99)
    # A dashed route traces his trip around the back of the world.
    if 1.82<t<2.82:
        p.setOpacity(p.opacity()*(1-_ramp(t,2.42,2.82)))
        end=_ramp(t,1.82,2.49)
        for i in range(28):
            u=i/28
            if u>end:
                break
            disk(p,(-82+230*u,-54-69*sin(pi*u)),1.6,1.6,QColor('#ffed99'),'#944733')
        _gleam(p,-82+230*end,-54-69*sin(pi*end),5.)


def _parasol(p,t,x,y):
    """A striped parasol pops open, inverts in a gust and cartwheels away."""
    opened=settle((t+.47)/.48)
    if not opened or t>2.99:
        return
    gust=_ramp(t,1.50,1.89)
    wind=_ramp(t,1.89,2.99)
    p.save()
    p.setOpacity(p.opacity()*(1-_ramp(t,2.55,2.96)))
    p.translate(x+22*wind,y-93*wind-14*_jump(t,1.89,2.99))
    p.rotate(-3+3*sin(9*t)+12*gust+163*wind)
    size=opened*(1-.36*wind)
    p.scale(size,size)
    line(p,0,2,0,-70,'#16223b',3)
    line(p,0,2,0,-71,'#efd395',1.2)
    ring(p,3,2,3,'#ffbb45',2.6,180,184)
    p.translate(0,-65+19*gust)
    p.scale(1,1-1.65*gust)
    for i in range(4):
        # Adjacent sections share the same ribs.
        a,b=-44+22*i,-22+22*i
        shades=('#fff7c5','#f6ca7b') if i%2 else ('#45cee0','#13749e')
        panel(p,_wash(0,22,shades),(0,0),
              (b*.9,3,b,22),(b-11,15,a,22),(a*.9,3,0,0),edge='#26324a')
    disk(p,(0,0),2.4,2.4,QColor('#ffd46f'),'#704637')
    p.restore()


def _squall(p,t,behind,chef,captain,swordsman):
    if not -2.5<t<4.6:
        return
    p.setOpacity(p.opacity()*_ramp(t,-2.5,-2.17)*(1-_ramp(t,4.18,4.57)))
    if behind:
        if swordsman:
            if t<-.68:
                _walk(p,swordsman,-88,-54,_ramp(t,-2.17,-.68))
            else:
                frame=4 if t<.12 else 2 if t<1.63 else 46 if t<2.38 else 4 if t<3.7 else 3
                _pose(p,swordsman,frame,-54,-5*_jump(t,1.75,2.07),1)
        if captain:
            if t<-.75:
                _walk(p,captain,178,40,_ramp(t,-2.5,-.75))
            else:
                frame=65 if t<.86 else 52 if t<1.95 else 53 if t<3.10 else 7
                if not captain.parts.can(f'frame-{frame:02}'):
                    frame=11
                _pose(p,captain,frame,40,-1.7*sin(16*t)**2 if frame==53 else 0,1)
        if chef:
            p.save()
            p.setOpacity(p.opacity()*_ramp(t,-1.5,-1.25))
            if t<-.47:
                _walk(p,chef,177,96,_ramp(t,-1.5,-.47))
            elif t<1.87:
                _pose(p,chef,41,96,side=1)
            elif t<2.46:
                _pose(p,chef,45,96,-8*_jump(t,1.87,2.26),1)
            elif t<3.04:
                _walk(p,chef,96,76,_ramp(t,2.46,3.04))
            else:
                _pose(p,chef,44 if t<3.75 else 48,76)
            p.restore()
    elif chef:
        _parasol(p,t,123,-47)
        _sweat(p,82,-58,t-2.06)


def draw(p,kind,t,behind,x,y,tip,sanji,luffy,zoro):
    """Draw the current cast around the stationary scene origin, facing +X."""
    p.save()
    try:
        p.setRenderHint(QPainter.Antialiasing)
        p.setRenderHint(QPainter.SmoothPixmapTransform)
        p.setClipRect(QRectF(-116,-195,327,197),Qt.IntersectClip)
        if kind=='smitten':
            _smitten(p,t,behind,tip,sanji)
        elif kind=='stolen':
            _stolen(p,t,behind,luffy)
        elif kind=='wrongway':
            _wrongway(p,t,behind,zoro)
        elif kind=='squall':
            _squall(p,t,behind,sanji,luffy,zoro)
    finally:
        p.restore()


def visit_chef(p,t,visitor):
    # Sanji's own heart-eyes routine runs from -1.50 through +2.443.
    p.save()
    try:
        p.setOpacity(p.opacity()*_ramp(t,-1.5,-1.23)*(1-_ramp(t,2.05,2.42)))
        if t<-.33:
            _walk(p,visitor,175,76,_ramp(t,-1.5,-.33))
        elif t<1.62:
            _pose(p,visitor,3 if t<.18 else 38 if t<.79 else 44,76,-4*_jump(t,.8,1.12))
        else:
            _walk(p,visitor,76,136,_ramp(t,1.62,2.43))
    finally:
        p.restore()
