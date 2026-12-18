"""Clocked slingshot effects. The free-flight clock starts when the elastic releases."""
from math import atan2, cos, exp, hypot, pi, sin, tau

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QPainter, QPainterPath, QPen

from blade_fx import _dust, _glint, _gradient, _leaf
from motion import clamp, lerp, smooth
from suit_fx import burst, flare, line, ring, tile
from suit_views import disk, metal, panel


_GOLD = ('#fff7bc','#ecbc56','#b36622','#63301d')
_INK = '#392130'
_STEEL = ('#e1f7ff','#91abbf','#455570','#202337')
_AQUA = ('#cfffff','#1fced6','#276c80','#132c44')


def _ramp(t,a,b):
    return smooth((t-a)/(b-a))


def _stroke(p,path,color,width):
    p.strokePath(path,QPen(QColor(color),width,Qt.SolidLine,Qt.RoundCap,Qt.RoundJoin))


def _path(a,b,u,lift):
    return lerp(a[0],b[0],u), lerp(a[1],b[1],u)-lift*4*u*(1-u)


def _shot(p,origin,goal,u,lift,color,r=4):
    if not 0<=u<1:
        return
    x,y = _path(origin,goal,u,lift)
    tx,ty = _path(origin,goal,max(0,u-.29),lift)
    panel(p,QColor('#86'+color[1:]),(tx,ty),(x,y-r*.64),(x,y+r*.64),edge=None)
    line(p,tx,ty,x,y,color,1)
    flare(p,x,y,2.7*r,color,.67)
    disk(p,(x,y),r,r,metal((x-r*.35,y-r*.6),1.72*r,('#ffffe4',color,'#502039')),_INK)
    disk(p,(x-r*.33,y-r*.54),r*.3,r*.2,QColor('#ffffff'))


def _flight(t,origin):
    # Initial ballistic launch, a dip near the deck and an upward hook.
    u = clamp((t-.1)/2.05)
    x = lerp(origin[0],141,1-(1-u)**1.62)
    y = lerp(origin[1],-128,u)-27*sin(tau*u)
    return x,y


def _wing(p,t,far):
    """Shoulder drives the beat. The wrist and flight feathers trail its downstroke."""
    p.save()
    phase = 14*t+(.2 if far else 0)
    beat = sin(phase)
    p.translate(4 if far else 0,-2)
    p.scale(.81 if far else 1.,.91 if far else 1.)
    elbow = (5 if far else -6,-14*beat-1)
    wrist = (4 if far else -14,-24*sin(phase-.45)+1)
    red = '#b92a21' if far else '#ee3b13'
    panel(p,QColor(red),(4,2),elbow,wrist,(-12,2),edge='#c63213')
    for i in range(6):
        sweep = sin(phase-.71-.059*i)
        x,y = lerp(wrist[0],elbow[0],i*.16),lerp(wrist[1],elbow[1],i*.16)
        ex,ey = x-15+2*i,y-(15-3*i)*sweep
        paint = _gradient((x,y),(ex,ey),'#fff8a4','#ffad16',red)
        panel(p,paint,(x+3,y+1),(x-5,y-6,ex,ey),(ex+2,ey+4,x+1,y+3),edge=red,width=.56)
    path = QPainterPath(QPointF(4,1))
    path.lineTo(*elbow)
    path.lineTo(*wrist)
    _stroke(p,path,'#fe8115',5)
    _stroke(p,path,'#fff088',2.8)
    p.restore()


def _phoenix(p,t,origin):
    x,y = _flight(t,origin)
    size = .18+.82*_ramp(t,.14,.57)
    for i in range(3):
        top,bottom = [],[]
        for j in range(14):
            u = j/13
            tx,ty = _flight(max(.1,t-u*.44),origin)
            ty += (i-1)*12*u+5*u*sin(t*15-u*7+i)
            spread = (1-u)*(7 if i==1 else 4)*size
            top.append((tx,ty-spread))
            bottom.append((tx,ty+spread))
        color = _gradient((x,y),top[-1],'#fff9ae','#ff8313','#e5e52c0a','#00ff3508')
        panel(p,color,*top,*reversed(bottom),edge=None)
    for i in range(13):
        u = (t*1.51+i*.236)%1
        tx,ty = _flight(max(.1,t-u*.65),origin)
        ty += u*(19*cos(i*7)-14)
        r = 1.8*(1-u)*size
        disk(p,(tx,ty),r,r,QColor('#ffe451' if i%2 else '#ff8230'))
    p.save()
    p.translate(x,y)
    dx,dy = _flight(t+.045,origin)
    angle = atan2(dy-y,dx-x)*180/pi if t<2.105 else -78.
    p.rotate(clamp(angle*.84,-78,32))
    p.scale(size,size)
    flare(p,0,0,33,'#ff690e',.65)
    _wing(p,t,True)
    panel(p,metal((2,-5),15,('#fffadc','#ffd035','#ff6210','#bb2011')),
          (-21,5),(-2,-6,3,-3,7,-8),(15,-6),(10,7,-2,7,-21,5),edge='#b1200e')
    panel(p,QColor('#ff7622'),(12,-5),(1,-7,-4,-17),(4,-12,9,-13),
          (7,-17,8,-20),(14,-15,16,-10),edge=None)
    disk(p,(11,-7),6.8,6.4,metal((10,-11),11,('#fffbaa','#ffb324','#e4400c')),'#c53910')
    panel(p,QColor('#ffdd60'),(16,-9),(25,-8,21,-3),(16,-5),edge='#903115')
    disk(p,(13,-8),1.95,1.83,QColor('#56141d'))
    disk(p,(13.6,-8.4),.64,.64,QColor('#ffffff'))
    _wing(p,t,False)
    p.restore()


def _firebird(p,t,origin):
    if .1<=t<2.15:
        _phoenix(p,t,origin)
    if t<2.15:
        return
    # Six pinwheels open around a longer-lived gold chrysanthemum.
    age = t-2.15
    burst(p,141,-128,age,'#ff9425',59,29,1.31)
    burst(p,141,-128,age-.16,'#ff5f30',31,17,.78)
    for i in range(6):
        a = tau*i/6+.25
        x,y = 141+41*cos(a),-128+39*sin(a)
        u = clamp(age/.37)
        if u<1:
            _glint(p,lerp(141,x,u),lerp(-128,y,u),5*sin(pi*u))
        else:
            burst(p,x,y,age-.37,'#ffe153' if i%2 else '#ff6457',21,9,.84)
    if age>.32:
        p.save()
        p.setOpacity(p.opacity()*(1-_ramp(age,.76,1.44)))
        for i in range(18):
            angle = i*2.4
            u = age-.32
            x = 139+(29+20*sin(i*5))*cos(angle)
            y = -119+39*sin(angle)+77*u*u
            _glint(p,x,y,1.9+1.2*sin(17*age+i))
        p.restore()


def _jaw(p,top,angle):
    p.save()
    if not top:
        p.scale(1,-1)
    p.rotate(angle)
    paint = metal((-13,-13),26,('#f7fb7a','#fa664b','#b11257','#591147'))
    panel(p,paint,(6,0),(6,-26,-23,-25,-29,-2),(-12,-5,-5,1),edge='#491538')
    for i in range(5):
        dx = -26+5*i
        panel(p,QColor('#fff7cf'),(dx,-2),(dx+3,3+2*sin(i)),(dx+5,-1),
              edge='#87362b',width=.59)
    lip = QPainterPath(QPointF(-30,-1))
    lip.quadTo(-15,-4,4,0)
    _stroke(p,lip,'#4d5425',4.6)
    _stroke(p,lip,'#c6ee60',3.12)
    for x,y,r in ((-18,-9,2.8),(-10,-15,1.9),(-2,-10,2.1)):
        disk(p,(x,y),r,r,QColor('#fff4bb'))
    p.restore()


def _greens(p,t,behind,origin):
    if not behind:
        for hit in (2.05,2.64):
            burst(p,42,-51,t-hit,'#fff285',16,7,.29)
        return
    _shot(p,origin,(146,-4),(t-.1)/.53,23,'#bdf136',4.6)
    if t<.63:
        return
    _dust(p,146,t-.63,.63)
    grow = _ramp(t,.64,1.57)*(1-_ramp(t,3.28,3.94))
    if grow<=0:
        return
    snap = opening = 0.
    for hit in (2.05,2.64):
        snap += _ramp(t,hit-.32,hit-.02)*(1-_ramp(t,hit+.07,hit+.29))
        opening += _ramp(t,hit-.41,hit-.15)*(1-_ramp(t,hit-.07,hit))
    x = 146-grow*16-grow*snap*59+3*sin(t*8)*(1-snap)
    y = -grow*(92-41*snap+6*cos(7*t)*(1-snap))
    stem = QPainterPath(QPointF(146,-2))
    stem.cubicTo(92,-24*grow,189,-98*grow,x,y)
    for color,w in (('#1b4026',9),('#3f8a34',7),('#afda4d',2)):
        _stroke(p,stem,color,w*grow)
    for i in range(6):
        q = stem.pointAtPercent(.10+i*.112)
        side = 1 if i%2 else -1
        _leaf(p,q.x()+side*10*grow,q.y()-6*grow,side*(-32+8*sin(6*t+i)),grow*2.63)
    p.save()
    p.translate(x,y)
    p.scale(grow,grow)
    p.rotate(-18+18*snap)
    for i in (-1,0,1):
        _leaf(p,8,i*8,i*34,1.96)
    _jaw(p,False,10*(1-snap)+23*opening)
    _jaw(p,True,9*(1-snap)+26*opening)
    p.restore()
    if 1.32<t<3.85:
        for i in range(11):
            u = ((t-1.32)*.78+i*.83)%1
            _leaf(p,123+sin(i*9+u*6)*49,-107*u,270*u+73*i,grow*.67*sin(pi*u))


def _gear(p,cx,cy,r,angle):
    p.save()
    p.translate(cx,cy)
    p.rotate(angle)
    for i in range(5):
        line(p,0,-r,0,r,'#99511d',r*.37)
        p.rotate(36)
    disk(p,(0,0),.82*r,.82*r,metal((-2,-4),r*1.6,_GOLD),_INK)
    disk(p,(0,0),.38*r,.38*r,QColor('#452b24'))
    p.restore()


def _leg(p,hip,foot,bend,far):
    """Two-link leg, with elbows and knees bending in opposite directions."""
    dx,dy = foot[0]-hip[0],foot[1]-hip[1]
    d = max(.01,hypot(dx,dy))
    h = max(0.,14**2-d*d*.25)**.5*bend
    knee = (hip[0]+dx*.5-dy*h/d, hip[1]+dy*.5+dx*h/d)
    for a,b in ((hip,knee),(knee,foot)):
        line(p,*a,*b,_INK,5.1)
        line(p,*a,*b,'#37516a' if far else '#8ca9bc',3.6)
    disk(p,knee,3.1,3.1,metal((knee[0]-1,knee[1]-2),4,_GOLD),_INK)
    tile(p,foot[0]-1.3,foot[1]-1,7.7,3.6,1.4,'#204755' if far else '#75c7c7',_INK)


def _wolf_body(p,t,spread,height):
    phase = (t-.75)*tau/.4
    for far in (True,False):
        for sign in (-1,1):
            a = phase+(1 if far else 0)+1.85*sign
            hip = 11*sign,-2.1*sign+sin(a)
            # A paw travels back along the deck on contact and folds under the belly.
            foot = (sign*11+8*sin(a),height-3-7*max(0,cos(a)))
            _leg(p,hip,(lerp(hip[0],foot[0],spread),lerp(3,foot[1],spread)),sign,far)
        if not far:
            break
        p.save()
        p.translate(-12,0)
        p.rotate(11*sin(phase)-58*(1-spread))
        panel(p,metal((-9,-5),18,_AQUA),(1,5),(-9,4,-16,0,-24,-11),
              (-17,-7,-12,-13,-5,-7),(3,-4),edge=_INK)
        panel(p,QColor('#daf5fc'),(-24,-11),(-17,-7,-14,-9),(-16,-5),(-10,-4),
              (-14,-2),edge=None)
        p.restore()
        panel(p,metal((-7,-7),18,_STEEL),(-16,2),(-14,-14,3,-3,12,-10),
              (18,-5,18,8,6,8),(-2,3,-11,11,-16,2),edge=_INK)
        for j in range(3):
            line(p,j*3-5,-3,j*3-3,2,'#60fff4',1.15)
    _gear(p,-11,0,6,t*260)
    _gear(p,11,-2,7,t*260)
    p.save()
    p.translate(16,-7-6*spread)
    p.rotate(-12+4*sin(phase)+30*(1-spread))
    enamel = metal((0,-9),19,_AQUA)
    panel(p,enamel,(-11,-3),(-13,-17),(-3,-10),(3,-14),(4,-7),(9,-3),
          (17,-3),(16,3),(8,3),(0,8),(-8,11),(-6,5),(-14,7),(-10,1),(-15,0),
          edge=_INK)
    panel(p,QColor('#ffe3a1'),(-11,-14),(-5,-9),(-9,-7),edge=None)
    panel(p,QColor('#143442'),(0,-5),(8,-3),(4,1),(0,-2),edge=None)
    line(p,2,-3,6,-2,'#ffe45f',1.3)
    disk(p,(16,-2),2,2,QColor('#1a2332'))
    panel(p,QColor('#e3f9ff'),(7,2),(16,2),(14,5),(8,6),(2,9),edge=_INK)
    line(p,7,2.7,15,3.4,'#244662',.9)
    p.restore()


def _wall(p,t):
    p.save()
    p.setOpacity(p.opacity()*_ramp(t,-2.47,-2.)*(1-_ramp(t,2.96,3.49)))
    for j in range(7):
        for col in range(2):
            i = j*2+col
            x = 153+18*col+3*(j%2)
            y = -5-9*j
            age = t-1.61-.02*abs(3-j)-col*.03
            turn = 0.
            if age>0:
                u = clamp(age/(.84+.27*sin(i*7)))
                x += (-17+39*sin(i*2.39))*(1-(1-u)**2)
                y = lerp(y,-9,u*u)-4*u*(1-u)*(35+28*cos(11*i))
                y -= 5*sin(pi*clamp((age-.84-.27*sin(i*7))/.19))
                turn = (180+97*sin(i*8))*u
            p.save()
            p.translate(x,y)
            p.rotate(turn)
            tile(p,-9,-4.4,18,8.8,1,'#9f452b' if i%3 else '#ba5835','#532827')
            line(p,-7,-3,7,-3,'#ffb775',1.12)
            line(p,-6,2.8,6,2.8,'#783027',1.28)
            p.restore()
    p.restore()


def _wolf(p,t,behind,origin):
    if behind:
        _wall(p,t)
        return
    _shot(p,origin,(63,-40),(t-.10)/.36,12,'#78fff8',5.5)
    if .46<=t<2.61:
        spread = _ramp(t,.46,.79)
        fade = 1-_ramp(t,2.07,2.61)
        height = 21+2*sin((t-.76)*5*pi)
        x = 63+49*(t-.46)/1.15+18*_ramp(t,1.61,2.52)
        y = -lerp(40,height,spread)-28*sin(pi*_ramp(t,1.63,2.51))
        p.save()
        p.translate(x,y)
        p.setOpacity(p.opacity()*fade)
        size = .28+.72*spread
        p.scale(size,size)
        flare(p,0,-4,31,'#3edfff',1-spread+.15)
        _wolf_body(p,t,spread,height)
        p.restore()
    burst(p,146,-29,t-1.61,'#59eaff',35,13,.57)
    _dust(p,143,t-1.58,1.35)
    _dust(p,126,t-2.44,.86)
    burst(p,153,-42,t-2.27,'#6efafd',23,12,.68)


_TARGETS = ((118,-134,'#eb4771'), (167,-86,'#27d7fa'), (123,-36,'#ffbf27'))


def _medal(p,t,index,tint):
    """The shooting gallery's wind-up fireflies carry faceted gems."""
    tilt = 29*sin(24*t+index)
    for side in (-1,1):
        p.save()
        p.scale(side,1)
        p.rotate(tilt)
        panel(p,_gradient((8,0),(26,0),'#78abbf','#e6faff'),
              (9,-5),(22,-15,30,-8,25,-4),(18,4,9,1),edge='#233652')
        line(p,10,0,22,-5,'#4696ae',.67)
        p.restore()
    disk(p,(0,0),14,14,metal((-4,-11),24,_GOLD),_INK)
    ring(p,0,0,11.6,'#683628',1.25)
    disk(p,(0,0),10,10,QColor('#182b44'))
    panel(p,_gradient((0,-8),(0,8),'#ffffff',tint,tint),
          (0,-9),(8,-2),(5,6),(-5,6),(-8,-2),edge=tint)
    panel(p,QColor('#74fff9de'),(0,-9),(-2,4),(-8,-2),edge=None)
    _glint(p,-3,-4,2+sin(6*t+index),tint)
    ring(p,0,0,17,'#fff2af',1.2,320*t,83)
    ring(p,0,0,17,'#fff2af',1.2,320*t+180,83)


def _reward(p,t,color):
    if not 0<t<1.94:
        return
    burst(p,0,0,t,color,34,12,.57)
    u = t/1.94
    p.save()
    p.translate(0,-32*(1-exp(-6*u))+6*sin(11*u))
    scale = _ramp(t,0,.31)*(1-_ramp(t,1.16,1.92))
    p.scale(scale*max(.18,abs(cos(t*6))),scale)
    flare(p,0,0,21,color,.88)
    points = []
    for i in range(10):
        angle = (i-2.5)*pi/5
        r = 11 if i%2==0 else 5.5
        points.append((r*cos(angle),r*sin(angle)))
    panel(p,metal((-3,-7),16,('#ffffdf','#ffe235','#e7831b')),*points,edge='#fff6b2')
    _glint(p,-6,-4,2.7,color)
    p.restore()


def _triple(p,t,behind,origin):
    split = (73,-71)
    if not behind:
        _shot(p,origin,split,(t-.1)/.27,4,'#ffd94b')
        burst(p,*split,t-.37,'#fffcd8',13,7,.23)
    for i,(x,y,color) in enumerate(_TARGETS):
        if not behind:
            _shot(p,split,(x,y),(t-.37)/.64,(21,0,-18)[i],color,3.6)
        elif t<1.01:
            k = _ramp(t,-2.43+i*.27,-1.88+i*.27)
            hover = 1-_ramp(t,.25,1.01)
            p.save()
            p.setOpacity(p.opacity()*k)
            p.translate(x+11*hover*sin(4*t+i),y+6*hover*cos(t*4+i))
            p.scale(k,k)
            _medal(p,t,i,color)
            p.restore()
        else:
            p.save()
            p.translate(x,y)
            _reward(p,t-1.01,color)
            p.restore()


def _cart_position(t):
    # The spring dodges both launches, but the banked shot catches it on the rebound.
    duck = _ramp(t,.35,.72)*(1-_ramp(t,.89,1.32))
    duck += .76*_ramp(t,1.39,1.64)*(1-_ramp(t,1.81,2.25))
    return 118+26*sin(3*t),-85+47*duck+6*sin(t*8)


def _cart(p,t):
    x,y = _cart_position(min(t,2.35))
    hit = max(0.,t-2.35)
    s = _ramp(hit,0,.47)
    x -= 24*s
    y = lerp(y,-36,s)-8*sin(pi*_ramp(hit,.47,.78))
    p.save()
    p.translate(x,0)
    tile(p,-22,-13,44,8,2,'#c37735',_INK)
    line(p,-21,-11,21,-11,'#ffc66e',1.32)
    for side in (-1,1):
        disk(p,(14*side,-6),6,6,QColor('#263143'),_INK)
        _gear(p,14*side,-6,4.6,x*7)
    # One continuous coil compressed between the wheels and the target.
    coil = QPainterPath(QPointF(0,-13))
    for j in range(1,17):
        coil.lineTo(4*(1 if j%2 else -1),lerp(-13,y+16,j/16))
    _stroke(p,coil,_INK,4.2)
    _stroke(p,coil,'#b7dbe1',1.86)
    p.translate(0,y)
    p.rotate(-360*s)
    for r,c in ((20,'#69321e'),(18.3,'#f6af58'),(16,'#c62331'),(12.5,'#fff5d5'),
                (8.7,'#d6262d'),(5,'#ffe9c0'),(3,'#c11c32')):
        disk(p,(0,0),r,r,QColor(c))
    ring(p,0,0,18.8,'#ffdf8e',1.07,71,83)
    if hit>0:
        # Leave the golden star embedded in the bullseye as the cart comes to rest.
        disk(p,(0,0),4,4,metal((-1,-2),6,_GOLD),_INK)
        _glint(p,-1,0,3.8+sin(12*t))
    p.restore()
    if hit>0:
        burst(p,x,y,hit,'#ffca37',43,19,.61)
        for i in range(3):
            a = 7*hit+i*tau/3
            _glint(p,x+22*cos(a),y-28+6*sin(a),4.7,'#ffca2d')


def _kabuto(p,t,behind,origin):
    mirror = (175,-151)
    end = _cart_position(2.35)
    if behind:
        p.save()
        p.setOpacity(p.opacity()*_ramp(t,-2.46,-1.91)*(1-_ramp(t,3.55,4.09)))
        _cart(p,t)
        p.restore()
        # A tilting mirror catches the second shot and banks it back into the cart.
        p.save()
        k = _ramp(t,.84,1.42)*(1-_ramp(t,2.38,2.94))
        p.setOpacity(p.opacity()*k)
        p.translate(mirror[0],mirror[1]-24*(1-k))
        p.rotate(46+92*(1-k)+9*sin(pi*_ramp(t,1.94,2.16)))
        tile(p,-26,-7,52,11,3,'#66517d',_INK)
        tile(p,-24,-3,48,6,2,'#b8f5fc',_INK)
        line(p,-17,1,-8,1,'#ffffff',1.8)
        for side in (-1,1):
            _gear(p,side*23,-3,5.1,65*t)
        p.restore()
    else:
        _shot(p,origin,(210,-97),(t-.10)/1.01,17,'#ff8d31')
        _shot(p,origin,mirror,(t-1.50)/.44,7,'#ffda2c')
        _shot(p,mirror,end,(t-1.94)/.41,4,'#ffda2c')
        burst(p,*mirror,t-1.94,'#96edff',25,11,.37)


def draw(p,kind,t,behind,origin):
    """Draw a free projectile only after the elastic has released it."""
    p.save()
    try:
        p.setClipRect(QRectF(-116,-195,327,197),Qt.IntersectClip)
        p.setRenderHint(QPainter.Antialiasing)
        if kind=='firebird' and not behind:
            _firebird(p,t,origin)
        elif kind=='greens':
            _greens(p,t,behind,origin)
        elif kind=='wolf':
            _wolf(p,t,behind,origin)
        elif kind=='triple':
            _triple(p,t,behind,origin)
        elif kind=='kabuto':
            _kabuto(p,t,behind,origin)
    finally:
        p.restore()
