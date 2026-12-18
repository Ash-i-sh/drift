"""A tiny ship's galley. Positions are logical pixels, times relative to each cue."""
from math import cos, pi, sin, sqrt

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QLinearGradient, QPainter, QPainterPath, QPen

from crew_fx import _jump, _pose, _ramp, _steps, _sweat, _tug
from motion import clamp, lerp, settle, smooth
from suit_fx import burst, flare, line
from suit_views import disk, metal, panel
from treasure_fx import _box, _gleam, _roast, _wash


_PORCELAIN = ('#fffef2','#abcfe9','#4973a0','#254571')
_COPPER = ('#ffdf87','#db8041','#77323b','#e29548')
_STEEL = ('#d6f6ff','#778cae','#333653','#808eb0')
_TEAL = ('#105169','#33c7bc','#90fbdf','#219e9a','#113756')


def _across(x, w, colours):
    g = QLinearGradient(x,0,x+w,0)
    for i,col in enumerate(colours):
        g.setColorAt(i/(len(colours)-1),QColor(col))
    return g


def _plate(p):
    disk(p,(0,-.75),11,1.7,QColor('#51658c'),'#262441')
    panel(p,_wash(-5,4,_PORCELAIN),(-16,-5),(-14,.3,14,.3,16,-5),
          edge='#203458')
    disk(p,(0,-5),16,2.7,QColor('#fffdec'),'#405778')
    disk(p,(0,-5),12.8,1.72,QColor('#8aabc6'))


def _rice(p, amount=1.):
    """A dome of fried rice with peas, egg and carrot."""
    if amount <= .03:
        return
    p.save()
    p.scale(.55+.45*amount,amount)
    panel(p,_wash(-11,12,('#ffffb5','#ffbf47','#cc6c27')),(-12,0),
          (-11,-14,10,-14,12,0),(6,2,-8,2,-12,0),edge='#9c481f')
    for i in range(24):
        a,r = i*2.39,sqrt((i+.6)/24)
        x,y = 10*r*cos(a),-9*abs(r*sin(a))
        col = ('#fff5ae','#ff7629','#fff9dd','#6eb52b','#ffc34a','#ffefa8')[i%6]
        disk(p,(x,y),1.25,.88,QColor(col))
    line(p, -3,-9,1,-12,'#48962b',1.7)
    line(p, -.5,-9,4,-10.8,'#8ed531',1.5)
    p.restore()


def _ham(p):
    p.save()
    p.rotate(5)
    p.translate(-40,54-2*sin(13))
    _roast(p,1.)
    p.restore()


def _ramen(p):
    panel(p,_wash(-10,10,('#ffab45','#ef4b35','#ab2546','#511d39')),
          (-13,-10),(-10,3,10,3,13,-10),edge='#471f38')
    line(p,-6,-1,6,-1,'#ef7745',2)
    line(p,-10,-6,10,-6,'#ffe09e',1.3)
    disk(p,(0,-10),13.5,3.8,QColor('#fff6d5'),'#6f2735')
    disk(p,(0,-10),12.4,2.9,QColor('#c7481c'))
    for x in (-9,-6,-3,0):
        line(p,x,-10,x+3,-11.6,'#ffd363',1.4)
        line(p,x+3,-11.6,x+1,-9,'#fff79c',.88)
    for dx in (0,3):
        line(p,-6+dx,-10,-15+dx*1.5,-22,'#753130',1.9)
        line(p,-6+dx,-10,-15+dx*1.5,-22,'#ffd28a',1.)
    disk(p,(5,-12),4.5,3.25,QColor('#fffbe0'),'#be721f')
    disk(p,(5,-12),2.2,1.95,QColor('#ffab12'))
    line(p,-3,-11,-1,-14,'#48aa32',2)
    line(p,-2,-10,2,-12.6,'#7ace39',1.5)


def _cake(p):
    _box(p,-11,-12,22,12,_wash(-12,12,('#ffe391','#ef8d38','#bf4337')),2)
    for y in (-8,-3):
        line(p,-9,y,9,y,'#fff5b9',2.4)
    _box(p,-11.8,-14,23.6,5,_wash(-14,5,('#fff8ee','#ff92a4','#d73464')),2)
    for x in (-8,0,8):
        disk(p,(x,-13),3,2.4,QColor('#fff5e2'))
    disk(p,(1,-16),3.4,3.2,metal((0,-17),5,('#ff9581','#ed293a','#97052b')))
    line(p,1,-18,4,-21,'#388043',1.65)
    line(p,0,-18,-2,-20,'#7fd638',1.4)


def _steam(p,t,x,y,amount=1.):
    p.save()
    for i in range(3):
        u = (t*1.24+i/3)%1
        a = QColor('#fff7dd')
        a.setAlphaF(.75*amount*sin(pi*u))
        px = x+6*(i-1)+2*sin(7*t+i)
        py = y-17*u
        puff=QPainterPath(QPointF(px,py))
        puff.cubicTo(px+6,py-4,px-5,py-7,px,py-11)
        p.setPen(QPen(a,1+u,Qt.SolidLine,Qt.RoundCap))
        p.setBrush(Qt.NoBrush)
        p.drawPath(puff)
    p.restore()


def _counter(p,x,w,scale):
    """Round-ended, brass-trimmed service cart with a striped towel."""
    if scale <= 0:
        return
    p.save()
    p.translate(x,0)
    p.scale(scale,scale)
    for end in (-w/2+7,w/2-7):
        disk(p,(end,-3.8),3.7,3.7,QColor('#24203a'))
        disk(p,(end,-3.8),1.65,1.65,QColor('#ecc76d'))
    _box(p,-w/2+3,-22,w-6,16,_wash(-22,16,('#511f26','#bc6333','#652131')),2)
    _box(p,-w/2+7,-20,w-14,11,_wash(-20,11,('#e07632','#995037')),1.2)
    _box(p,-w/2,-26,w,5,_wash(-26,5,_COPPER),1.5)
    line(p,-w/2+3,-25,w/2-3,-25,'#ffe5aa',1)
    _box(p,-w*.2,-25,12,14,_wash(-25,14,_PORCELAIN),.8)
    for i in (-1,0,1):
        line(p,-w*.2+6+3.5*i,-24,-w*.2+6+3.5*i,-13,'#cc3c43',1.3)
    p.restore()


def _stove(p,x,appear,lit,t):
    if appear <= 0:
        return
    p.save()
    p.translate(x,0)
    p.scale(appear,appear)
    _box(p,-14,-22,28,21,_across(-14,28,_TEAL),4)
    for y in (-21,-5):
        _box(p,-15,y,30,4,_wash(y,4,_STEEL),1)
    for dx in (-10,-7,7,10):
        line(p,dx,-14,dx,-9,'#194563',1.3)
    disk(p,(0,-11),4.5,4.5,QColor('#342139'))
    disk(p,(0,-11),3.6,3.6,_wash(-15,8,_COPPER))
    line(p,0,-11,1,-13,'#472239',1.2)
    _box(p,-11,-24,22,3,_wash(-24,3,_STEEL))
    if lit>0:
        flare(p,0,-25,16,'#34caff',.64*lit)
        for i in range(-3,4):
            h = (5.7+1.6*sin(24*t+3*i))*lit
            dx = i*3.8
            panel(p,QColor('#139bff'),(dx-2,-24),(dx,-24-h),(dx+2,-24),edge=None)
            line(p,dx,-24,dx,-24-.49*h,'#b9faff',1.6)
    p.restore()


def _service(t,tip,seat=74):
    """Pass from the actual palm to the counter, arriving at the cue."""
    x,y = tip or (27,-47)
    u = _ramp(t,-.35,0.)
    return lerp(x,seat,u), lerp(y,-26,u)-8*_jump(t,-.35,0.)


def _toss(p,t,pan):
    x,y = pan
    u = clamp((t+2.10)/.78)
    lift = 4*u*(1-u)
    if 0<u<1:
        # Stay on a continuous flight path as the chef lowers his wrist.
        x,y = lerp(31,30,u),lerp(-64,-40,u)
    p.save()
    p.translate(x+10*sin(pi*u), y-50*lift)
    p.rotate(360*smooth(u))
    _rice(p,1-.36*lift)
    p.restore()
    if lift>0:
        # Different launch velocities separate the grains over the apex.
        for i in range(20):
            dx = 16*sin(5*i)
            height = 34+42*cos(i*17)**2
            disk(p,(x+dx*(.46+lift),y-4-height*lift),1.45,1.06,
                 QColor(('#fff7bb','#ff9234','#84c530','#ffdc6e')[i%4]))


def _dinner(p,t,behind,tip,guest):
    if not -3.0<t<3.55:
        return
    p.setOpacity(p.opacity()*_ramp(t,-3.,-2.78)*(1-_ramp(t,3.20,3.52)))
    if behind:
        _stove(p,30,settle((t+3)/.42)*(1-_ramp(t,-.92,-.55)),1-_ramp(t,-1.14,-.92),t)
        if guest:
            if t < -1.56:
                _steps(p,guest,179,98,_ramp(t,-2.82,-1.56))
            elif t < -.94:
                _pose(p,guest,69 if guest.parts.can('frame-69') else 31,98,-5*_jump(t,-1.52,-1.06))
            elif t < 1.72:
                bite = (t-.19)%.50
                chewing = t>=.19 and .29<bite<.45
                _pose(p,guest,37 if chewing else 32,98,-2.8 if chewing else 0)
            elif t < 2.42:
                _pose(p,guest,39,98,-2*sin(15*t)**2)
            else:
                _pose(p,guest,69 if t<3.12 and guest.parts.can('frame-69') else 32,
                      98,-9*_jump(t,2.47,2.92))
        return
    if t < -.96:
        if t> -2.8:
            _toss(p,t,tip or (39,-35))
        return
    _counter(p,78,49,settle((t+.95)/.50))
    x,y = _service(t,tip)
    p.save()
    p.translate(x,y)
    s = _ramp(t,-.96,-.69)
    p.scale(s,s)
    _plate(p)
    p.restore()
    transfer = _ramp(t,-.96,-.59)
    p.save()
    p.translate(lerp(27,x,transfer),lerp(-36,y-5,transfer)-10*_jump(t,-.96,-.59))
    amount = 1
    if guest:
        amount -= sum(_ramp(t,a,a+.15)/3 for a in (.19,.69,1.19))
    _rice(p,amount)
    if amount>.05:
        _steam(p,t,0,-10,amount)
    p.restore()
    if not guest:
        return
    for a in (.19,.69,1.19):
        u = (t-a)/.42
        if 0<u<1:
            x = 74+17*smooth(u)
            y = -36-12*u-7*_jump(u,0,1)
            line(p,x,y,x+9,y+4,'#62342a',2.6)
            line(p,x,y,x+9,y+4,'#ffe3a6',1.1)
            disk(p,(x,y),3.8,1.85,QColor('#c5dced'),'#524960')
            if u<.86:
                disk(p,(x,y-1.5),3.4,1.6,QColor('#ffe582'))
        burst(p,89,-46,t-a-.34,'#ffc955',10,4,.21)
    if t>2.42:
        _gleam(p,75,-65,5*sin((t-2.42)*pi/.75))
        _gleam(p,120,-55,4*sin((t-2.48)*pi/.85))


def _courses(p,t,tip,index,diner):
    """One course moves from hand to cart, food to mouth, plate to pile."""
    if t<=-.52 or (diner and t>=.87):
        return
    u = _ramp(t,.04,.43) if diner else 0.
    x,y = _service(t,tip,74 if diner else 131-index*34)
    p.save()
    toss = _ramp(t,.41,.87) if diner else 0.
    # Clear the brim of the hat as the plate tumbles over to the pile.
    p.translate(lerp(x,125,toss),lerp(y,-26-(5+index)*4.2,toss)-65*4*toss*(1-toss))
    p.rotate(20*sin(toss*2*pi))
    s = _ramp(t,-.52,-.35)
    p.scale(s,s)
    _plate(p)
    p.restore()
    if t < .43 or not diner:
        p.save()
        h = (14,5,5)[index]
        p.translate(lerp(x,88,u),lerp(y-h,-45,u)-7*_jump(t,.04,.43))
        p.rotate(-18*u)
        if diner:
            s *= 1-_ramp(t,.24,.43)
        p.scale(s,s)
        (_ham,_ramen,_cake)[index](p)
        p.restore()
    if diner:
        burst(p,88,-45,t-.36,'#ffcc59',12,5,.22)


def _stack(p,t):
    p.save()
    p.translate(125,-26)
    # A little more momentum with each landing. The final stack leans
    # toward the swordsman before springing back into balance.
    wobble = 0.
    count = 5
    for n in range(1,4):
        age = t-n*.87
        if age>=0:
            count+=1
            wobble += n*4.7*sin(17*age)*(1-_ramp(age,0,.76))
    for i in range(count):
        p.rotate(2*wobble*i/(count*(count-1)))
        _plate(p)
        p.translate(0,-4.2)
    p.restore()


def _buffet(p,t,behind,tip,guest,zoro):
    if not -2.5<t<4:
        return
    p.setOpacity(p.opacity()*_ramp(t,-2.5,-2.24)*(1-_ramp(t,3.62,3.98)))
    if behind:
        if zoro:
            frame = 51
            for at,pose in ((-1.88,52),(-1.34,51),(-.95,53),(-.23,51),(.43,52),
                            (.89,51),(1.47,53),(2.41,51),(2.76,54),(3.42,51)):
                if t>=at:
                    frame=pose
            _pose(p,zoro,frame,173)
            if t>2.64:
                _gleam(p,153,-57,5*sin((t-2.64)*pi/.58))
        if not guest:
            return
        if t<-.65:
            frame=69 if t>-1.5 and guest.parts.can('frame-69') else 32
        elif t<2.40:
            frame=37 if .31<t%.87<.51 and t>0 else 32
        else:
            frame=39 if t<3.34 else 7
        _pose(p,guest,frame,96,-3.4*sin(9*t)**2)
        return
    appear = settle((t+2.5)/.52)
    _counter(p,99,91 if guest else 108,appear)
    if guest:
        p.save()
        p.translate(125,0)
        p.scale(appear,appear)
        p.translate(-125,0)
        _stack(p,t)
        p.restore()
        if t<-.55:
            _gleam(p,135,-47,3.4*sin((t+1.7)*pi/.93))
    for i in range(3):
        _courses(p,t-i*.87,tip,i,guest)


def _night(p,t):
    p.save()
    p.translate(64,-105+1.2*sin(t*2))
    flare(p,0,0,23,'#90caff',.48)
    panel(p,_wash(-11,21,('#fffdd1','#ffbe60')), (1,-10),
          (-13,-10,-13,10,1,10),(6,10,9,6,10,2),
          (2,6,-4,-3,1,-10),edge='#9e683d',width=.51)
    for i,(x,y) in enumerate(((-32,12),(-19,-10),(24,-3),(42,16),(-52,1))):
        _gleam(p,x,y,2.3+sin(t*4+i*7))
    p.restore()


def _fridge(p,t,thief):
    """The cold interior appears as the door swings past its hinge."""
    p.save()
    p.translate(64,0)
    for i in (-1,1):
        _box(p,13*i-3,-6,6,6,_wash(-6,6,_STEEL),1)
    _box(p,-19,-72,38,69,_across(-19,38,_TEAL),6)
    _box(p,-17,-70,34,21,_across(-17,34,_TEAL),5)
    line(p,-12,-65,-6,-65,'#e4fff0',1.7)
    line(p,-12,-61,-8,-61,'#c1e3d9',1.1)
    line(p,8,-55,14,-55,'#223856',3.2)
    line(p,8,-56,14,-56,'#fff8cc',1.65)
    opened=_ramp(t,-2.07,-1.6)*(1-_ramp(t,.36,.86))
    _box(p,-17,-48,34,43,_wash(-48,43,('#fffea2','#8fdcfa','#315e9c')),3)
    for y in (-29,-15):
        line(p,-15,y,14.5,y,'#174968',2.7)
        line(p,-15,y-.72,14.5,y-.72,'#ebfffc',1.3)
    for i,c in enumerate(('#fa9743','#ffefbf','#fb6775')):
        x = i*9-9
        _box(p,x-2.75,-24,5.5,8,_across(x-2,5,(c,'#fffde5',c)),1.1)
        _box(p,x-2,-26,4,2.5,QColor('#24477a'),.5)
    if t<-.45 or not thief:
        p.save()
        p.translate(-1,-38)
        p.scale(.77,.77)
        _ham(p)
        p.restore()
    if opened:
        flare(p,0,-40,30,'#b7edff',.34*opened)
    angle = opened*pi*.73
    p.translate(-17,-48)
    p.shear(0,.142*sin(angle))
    # A two-pixel edge keeps the almost edge-on door visible.
    _box(p,min(0,34*cos(angle))-1,0,abs(34*cos(angle))+2,43,
         QColor('#365171'),2)
    if abs(cos(angle))>.04:
        p.scale(cos(angle),1.)
        if angle < pi*.5:
            _box(p,0,0,34,43,_across(0,34,_TEAL),3)
            line(p,28,7,28,17,'#143959',3.5)
            line(p,27.4,6,27.4,16,'#fff6da',2.1)
            line(p,3,5,3,30,'#b8ffe9',.68)
            disk(p,(9,12),3.,3.,QColor('#fa623c'),'#853e31')
            line(p,9,10,11,8,'#246824',1.3)
        else:
            _box(p,0,0,34,43,_across(0,34,_PORCELAIN),2)
            for y in (13,30):
                _box(p,5,y,24,6,_wash(y,6,_STEEL),1)
                line(p,7,y,26,y,'#fffde3',.9)
    p.restore()


def _raid(p,t,behind,guest):
    if not -2.75<t<3.4:
        return
    p.setOpacity(p.opacity()*_ramp(t,-2.75,-2.48)*(1-_ramp(t,3.08,3.37)))
    if behind:
        _night(p,t)
        _fridge(p,t,guest)
        if t<-.27:
            for a in (-2.56,-2.02,-1.48,-.94):
                u=(t-a)/.67
                if 0<u<1:
                    x,y=6+10*u,-58-21*u
                    p.save()
                    p.setOpacity(p.opacity()*sin(pi*u))
                    for width,c in ((3,'#20335b'),(1.5,'#e7faff')):
                        line(p,x,y,x+5,y,c,width)
                        line(p,x+5,y,x,y+6,c,width)
                        line(p,x,y+6,x+5,y+6,c,width)
                    p.restore()
        return
    if not guest:
        return
    if t < -1.5:
        _steps(p,guest,180,153,_ramp(t,-2.75,-1.5))
    elif t < -.88:
        _pose(p,guest,32 if t< -1.16 else 13,153)
    elif t < -.16:
        left = _ramp(t,-.88,-.51)
        right = _ramp(t,-.45,-.16)
        tx = lerp(111,63,left)+49*right
        ty = -40+2*left-4*right
        p.save()
        p.translate(153,0)
        p.scale(-1,1)
        _tug(p,guest,0,153-tx,ty)
        p.restore()
    elif t < .06:
        _pose(p,guest,32,153)
    elif t < 1.54:
        frame = 33 if t<.54 else 35 if t<.79 else 37 if t<1.07 else 38
        _pose(p,guest,frame,153,-9*_jump(t,.09,.43))
        _sweat(p,167,-63,t-.12)
        for a in (.59,.86):
            burst(p,147,-45,t-a,'#ffc459',14,6,.3)
    elif t < 1.85:
        _pose(p,guest,21,153)
    elif t < 2.64:
        p.setOpacity(p.opacity()*(1-_ramp(t,2.38,2.64)))
        _pose(p,guest,9,153+20*_ramp(t,1.85,2.64),-39*_jump(t,1.85,2.64),1,8)
    if -.45<=t<.06:
        u=_ramp(t,-.45,-.16)
        v=_ramp(t,-.16,.06)
        p.save()
        p.translate(63+49*u+27*v,-38-4*u-14*_jump(t,-.16,.06))
        p.scale(.77,.77)
        _ham(p)
        p.restore()
    if .03<t<.35:
        _gleam(p,135,-47,6*sin((t-.03)*pi/.32))


def _season(p,t,pan):
    """A squeeze of very hot sauce. Droplets leave from the bottle nozzle."""
    if not -1.59<t<-.29:
        return
    pour = _ramp(t,-1.45,-1.17)*(1-_ramp(t,-.65,-.38))
    p.save()
    p.translate(71,-35)
    p.rotate(-82*pour)
    scale = _ramp(t,-1.59,-1.42)*(1-_ramp(t,-.48,-.29))
    p.scale(scale,scale)
    _box(p,-4.8,-7,9.6,17,_across(-4,9,('#8f1231','#ff6636','#b21034')),2.8)
    _box(p,-3.1,-10,6.2,4,QColor('#64ad32'))
    panel(p,QColor('#ffc33c'),(-2.5,-10),(0,-15),(2.5,-10),edge='#963321')
    disk(p,(0,1),4,4.5,QColor('#fff8be'))
    panel(p,QColor('#ef222f'),(-2,-2),(-3,2,0,4,2,3),(0,2,0,-3,-2,-2),edge=None)
    p.restore()
    for j in range(9):
        u=(t+1.21-j*.052)/.36
        if 0<=u<1:
            x=lerp(56,pan[0]+4*sin(j*7),u)
            y=lerp(-38,pan[1]-3,u)-14*_jump(u,0,1)
            disk(p,(x,y),1.62,1.35,QColor('#ff3a2a'),'#ae1a22')
            disk(p,(x-.48,y-.5),.54,.38,QColor('#fff9a6'))
    burst(p,pan[0],pan[1]-3,t+.74,'#ff7621',14,9,.35)


def _fire(p,t,x,y):
    grow = settle(t/.41)
    heat = grow*(1-_ramp(t,1.02,1.83))
    if heat < .01:
        return
    p.save()
    p.translate(x,y)
    p.scale(.5+.5*heat,heat)
    flare(p,0,-27,60,'#ff7213',.68*heat)
    for i in (-2,2,-1,1,0):
        a=18*t+2*i
        h=(71-15*abs(i))*(1+.10*sin(a)+.05*sin(2.34*a))
        r=11-1.4*abs(i)
        dx=5*sin(10*t+i)+3*i
        p.save()
        p.translate(i*6,0)
        for fraction,colours in ((1,('#f72e28','#ff7e13','#fe3309')),
                                 (.74,('#ff9338','#ffe53a','#ff8122')),
                                 (.45,('#ffe36c','#fff9d4','#ffe273'))):
            w=r*fraction
            z=h*fraction
            bend=dx*fraction
            panel(p,_wash(-z,z,colours),(-w,0),
                  (-w*1.55,-z*.47,bend+5,-z*.57,bend,-z),
                  (bend+3,-z*.54,1.4*w,-z*.46,w,0),
                  (.3*w,2,-.4*w,2,-w,0),edge=None)
        p.restore()
    for i in range(15):
        u=(t*1.52+.69*i)%1.
        xx=16*sin(13*i)+10*u*sin(9*t+i)
        yy=-13-(48+35*cos(5*i)**2)*u
        line(p,xx,yy,xx+.64,yy+3.3,'#ffdf67',1.5*(1-u))
    p.restore()


def _foam(p,t,tip):
    """A short jet breaks up on the burner, then spatters the visitor."""
    if not .94<t<2.91:
        return
    sx,sy=tip or (32,-25)
    if t<2.1:
        reach = _ramp(t,.94,1.07)
        p.save()
        p.translate(sx,sy)
        p.scale(reach,reach)
        for i in range(12):
            u=(i*.31+t*5)%1
            dx=(58-sx)*u
            dy=(-35-sy)*u+5*u*cos(i*9+t*19)
            line(p,0,0,dx,dy,'#ecffff' if i%2 else '#b6e6ff',1+3*u)
        p.restore()
    for i in range(32):
        age=t-1.02-.029*i
        u=age/(.59+.15*cos(i*2)**2)
        if 0<=u<1:
            dx=58+(20+68*cos(5*i)**2)*u
            dy=-34-(37+126*sin(4*i)**2)*u*(1-u)+24*u*u
            r=(2.3+3*sin(i*4)**2)*(1-.6*u)
            disk(p,(dx,dy),r,r,QColor('#d2f2ff'),'#a6d3fa')
            disk(p,(dx-.29*r,dy-.4*r),.38*r,.32*r,QColor('#ffffff'))
    u = _ramp(t,1.01,1.88)*(1-_ramp(t,2.34,2.89))
    if u:
        for i in range(13):
            x=57+16*sin(i*9)
            y=-30-(5+6*cos(i*8)**2)*u
            r=(4+3.5*cos(i*.71)**2)*u
            disk(p,(x,y),r,r,metal((x-1,y-2),r*1.4,('#ffffff','#e7f9ff','#b6d3ff')))


def _flambe(p,t,behind,tip,guest):
    if not -2.5<t<3.4:
        return
    p.setOpacity(p.opacity()*_ramp(t,-2.5,-2.25)*(1-_ramp(t,3.08,3.39)))
    pan=tip or (26,-40)
    if behind:
        rise=settle((t+2.5)/.44)
        lit=1-_ramp(t,1.01,1.33)
        _stove(p,30,rise,lit,t)
        _stove(p,58,rise,lit*_ramp(t,.1,.35),t)
        if guest:
            if t< -1.59:
                _steps(p,guest,180,101,_ramp(t,-2.5,-1.59))
            elif t< -.29:
                _pose(p,guest,24,101)
            elif t<.07:
                _pose(p,guest,1,101)
            elif t<.63:
                _pose(p,guest,9,101+33*_ramp(t,.07,.63),-27*_jump(t,.07,.63),-1,6)
            elif t<1.51:
                _pose(p,guest,52 if guest.parts.can('frame-52') else 11,134)
            else:
                _pose(p,guest,65 if guest.parts.can('frame-65') else 41,134)
        return
    if guest:
        _season(p,t,pan)
    if t<-.01:
        _rice_in_pan(p,pan)
        return
    u=_ramp(t,.48,.71)
    if t>=.48:
        # The cook sets the pan down to reach the extinguisher.
        p.save()
        p.translate(lerp(26,58,u),lerp(-37,-31,u))
        line(p,9,-2,26,-7,'#242542',4)
        line(p,9,-3,26,-8,'#647494',1)
        panel(p,_wash(-4,7,_STEEL),(-16,-3),(-13,7,13,7,16,-3),edge='#262133')
        disk(p,(0,-3),16,3.9,QColor('#271f2a'),'#c5c6d0')
        p.restore()
    _fire(p,t,lerp(26,58,u),lerp(-40,-34,u))
    _foam(p,t,tip)
    if t>1.63:
        _steam(p,t,57,-37,_ramp(t,1.63,2.15))


def _rice_in_pan(p,pan):
    p.save()
    p.translate(*pan)
    _rice(p,.62)
    p.restore()


def draw(p,kind,t,behind,x,y,tip,luffy,zoro):
    """Draw in the chef's floor coordinates, with optional guest performers."""
    if not getattr(luffy,'parts',None):
        luffy=None
    if not getattr(zoro,'parts',None):
        zoro=None
    p.save()
    try:
        p.setRenderHint(QPainter.Antialiasing)
        p.setRenderHint(QPainter.SmoothPixmapTransform)
        p.setClipRect(QRectF(-96,-184,300,186),Qt.IntersectClip)
        if kind=='dinner':
            _dinner(p,t,behind,tip,luffy)
        elif kind=='buffet':
            _buffet(p,t,behind,tip,luffy,zoro)
        elif kind=='snackraid':
            _raid(p,t,behind,luffy)
        elif kind=='flambe':
            _flambe(p,t,behind,tip,luffy)
    finally:
        p.restore()
