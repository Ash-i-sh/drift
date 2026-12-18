"""Kick trails, sparring partners and breakable targets for the cook's stage."""
from math import atan2, cos, exp, pi, sin, tau

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QPainter, QPainterPath, QPen

from blade_fx import _dust, _glint, _gradient, _leaf, _rock
from motion import clamp, lerp, smooth
from suit_fx import flare, line, ring, tile
from suit_views import disk, metal, panel


def _electric(p,x,y,t,r):
    """Branching arcs drift continuously, without flashing the entire prop."""
    for i in range(3):
        a = t*3.7+i*tau/3
        k = sin(i*5+t*17)
        p.save()
        p.translate(x,y)
        p.rotate(a*180/pi)
        p.scale(r/30,r/30)
        path = QPainterPath(QPointF(4,0))
        for point in ((12,4*k),(10,-4+2*k),(18,-2),(18,3),(28,1+5*k)):
            path.lineTo(*point)
        path.moveTo(17,-2)
        path.lineTo(23,-6-k*4)
        for w,c in ((3,'#8e208cff'),(1.1,'#dafaff')):
            p.strokePath(path,QPen(QColor(c),w,Qt.SolidLine,Qt.RoundCap,Qt.RoundJoin))
        p.restore()


def fire(p,t,tip,blue=False,strength=1.0):
    """Draw the flame rooted at a shoe's toe. A caller can rotate the local x axis."""
    if not tip or strength<=.01:
        return
    p.save()
    p.setRenderHint(QPainter.Antialiasing)
    p.translate(*tip)
    p.setOpacity(p.opacity()*clamp(strength))
    size = .48+.7*strength
    p.scale(size,size)
    outer,mid,core = (('#2542fa','#00d6ff','#dbffff') if blue else
                      ('#f2250f','#ff9310','#fffca1'))
    flare(p,-6,-2,22,mid,.65)
    if blue:
        _electric(p,-2,-2,t,19)
    # Stagger the tongues so adjacent ones are at different points in their ascent.
    for i in range(5):
        u = (2.25*t+i*.218)%1
        k = sin(9*t+i*11)
        p.save()
        p.translate(-3.2*i,-.7*i)
        p.rotate(-26-9*k)
        height = (12+11*sin(u*pi))*(1-.08*i)
        p.scale(.83,height/16)
        p.setOpacity(p.opacity()*(.45+.55*sin(u*pi)))
        panel(p,_gradient((0,3),(0,-16),mid,outer,outer,'#00'+outer[1:]),
              (-6,1),(-9,-6,2,-10,-4+k*5,-17),
              (1,-16,3,-13,2,-7),(6,-10,5,-13),
              (10,-6,8,1,3,4),(-4,5,-6,1),edge=None)
        panel(p,QColor(mid),(-5,1),(-3,-6,3,-4,0,-13),
              (7,-4,1,-6,4,1),(0,6,-5,1),edge=None)
        p.restore()
    panel(p,QColor(core),(-16,-1),(-11,-1,-4,0,-4,-8),
          (0,-5,-2,-2,4,-3),(3,6,-9,3,-16,-1),edge=None)
    for i in range(6):
        u = (t*1.86+i*.169)%1
        cx,cy = -24*u+7*cos(i*5+u*6), -7-18*u
        r = 1.6*(1-u)
        disk(p,(cx,cy),r,1.5*r,QColor(mid if i%2 else core))
    p.restore()


def _strike(p, pos, age, blue=False, scale=1.):
    if not 0<=age<.39:
        return
    u = age/.39
    p.save()
    p.translate(*pos)
    p.scale(scale,scale)
    p.setOpacity(p.opacity()*(1-smooth(u)))
    tint = '#3cdfff' if blue else '#ff9a12'
    if blue:
        _electric(p,0,0,age,42)
    flare(p,0,0,30,tint,.8*(1-u))
    ring(p,0,0,4+23*(1-(1-u)**4),tint,1.6*(1-u))
    _glint(p,0,0,18*exp(-6*u),tint)
    for i in range(14):
        a = i*tau/14
        dx,dy = cos(a),sin(a)
        r = (22+17*sin(i*8)**2)*(1-exp(-8*u))
        tail = r*(.16+.83*smooth(u*1.4))
        panel(p,QColor('#ffffe1' if i%2 else tint),
              (dx*tail,dy*tail),(dx*r-dy,dy*r+dx),(dx*r+dy,dy*r-dx),edge=None)
    p.restore()


def _shoe(p,t,tip,x,y,blue,power):
    if not tip or power<=0:
        return
    # Face the hot edge away from the shin, including the rear leg on a turn.
    p.save()
    p.translate(*tip)
    dx,dy = tip[0]-x,tip[1]-(y-28)
    if dx<0:
        p.scale(-1,1)
    p.rotate(clamp(atan2(dy,abs(dx)+.2)*180/pi*.55,-22,64))
    fire(p,t,(0.,0.),blue,power)
    p.restore()


def _sweep(p,age,tip,blue):
    """A hot arc curls up from the ground into the shoe as the leg extends."""
    if not tip or not -.16<age<.23:
        return
    u = (age+.16)/.39
    px,py = tip
    tint = '#63dcff' if blue else '#ff9c1c'
    p.save()
    p.setOpacity(p.opacity()*sin(pi*u)**2*.82)
    p.translate(px,py)
    h = min(44,-py)
    r = 39*(1-smooth(u))
    panel(p,QColor(tint),(-r,h),(2,h*.91,4,11,0,0),
          (-4,11,-6,h*.81,-r,h),edge=None)
    panel(p,QColor('#ffffdd'),(-.8*r,.97*h),(-2,.85*h,1,13,0,0),
          (-3,16,-7,h*.91,-.8*r,.97*h),edge=None)
    _glint(p,0,-1,4,tint)
    p.restore()


def _wake(p,t,x,y,radius,tint,behind):
    """Curved streaks pass alternately behind and in front of the turning body."""
    for i in range(4):
        a = t*13+i*1.57
        p.save()
        p.translate(x,y)
        p.rotate(6*cos(a*.5))
        p.scale(1,.23)
        if (sin(a)>0)==behind:
            ring(p,0,0,radius-i*2,tint,3.3-i*.48,a*180/pi-37,74)
        p.restore()


def _ball(p,t):
    """The iron ball meets the toe with the point of its leftmost spike."""
    if not -1.35<t<.72:
        return
    u = max(0,t)/.72
    x = 52-102*min(0,t)+103*u
    y = -53-22*min(0,t)**2-61*u-17*u*(1-u)
    p.save()
    p.setOpacity(p.opacity()*smooth((t+1.35)/.22))
    p.translate(x,y)
    for i in range(3):
        dy = 6*(i-1)
        dx = (25+10*(i%2))*(1 if t<0 else -1)
        line(p,0,dy,dx,dy+(-6 if t<0 else -dx*.55),
             '#a9d2e3f5' if t<0 else '#ecffad38',1.4)
    if t>0:
        flare(p,0,0,21,'#ff7a0a')
    p.rotate(t*268 if t<0 else -t*485)
    for i in range(8):
        panel(p,metal((8,-3),6,('#fffae3','#8c9baa','#273553')),
              (8,-3),(14,0),(8,3),edge='#142032')
        p.rotate(45)
    disk(p,(0,0),10,10,metal((-4,-6),17,('#bdcbdb','#495370','#191729','#40303a')),'#1b1c2c')
    ring(p,0,0,8,'#c9e4ed',.8,78,61)
    disk(p,(1,0),4,4,metal((0,-3),6,('#ffe69f','#b16a31','#563323')),'#292330')
    disk(p,(1,0),2,2,QColor('#38333c'))
    p.restore()


def _diable(p,t,behind,x,y,tip):
    power = smooth((t+2.1)/1.28)*(1-smooth((t-.24)/.99))
    if behind:
        _ball(p,t)
        _shoe(p,t,tip,x,y,False,power)
    else:
        _sweep(p,t,tip,False)
        _strike(p,(38,-53),t)
        _strike(p,(155,-114),t-.72,False,1.35)
        if .72<t<2.22:
            u = (t-.72)/1.5
            p.save()
            p.setOpacity(p.opacity()*(1-smooth(u)))
            for i in range(27):
                a = i*2.4
                r = (24+28*sin(i*19.82)**2)*(1-exp(-5*u))
                dx,dy = r*cos(a),r*sin(a)
                px,py = 155+dx,-114+dy+135*u*u
                if py>0:
                    continue
                if i%4==0:
                    _rock(p,px,py,3*(1-u),a+420*u)
                else:
                    line(p,px-dx*.11,py-dy*.11-11*u,px,py,'#ff9831',1.6)
                    disk(p,(px,py),1.1,1.1,QColor('#fff589'))
            p.restore()
    if -2.12<t<-.29:
        p.save()
        p.setOpacity(p.opacity()*power*smooth((-t-.29)/.33))
        _wake(p,t,x,y-11,32,'#ffaf3d',behind)
        p.restore()


_INK = '#2f2230'
_BRASS = ('#fff6a6','#fcd060','#c18130','#703412','#3c2523')
_STEEL = ('#e7f4ff','#7e99a4','#394762','#1a1e35')


def _glove(p):
    tile(p,-4,2,8,7,2,'#9a292b',_INK)
    line(p,-3,6,3,6,'#ffce47',1.9)
    disk(p,(0,-2),7.3,7.2,metal((-3,-6),12,('#ff9971','#ed3130','#a21721','#4e0d24')),_INK)
    disk(p,(4,.6),3.6,3.3,metal((2,-1),5,('#ff6945','#d62d28','#791420')),_INK)
    line(p,-4.6,-5.2,-2.3,-6.7,'#ffce9b',1)


def _propeller(p,t):
    line(p,0,0,0,-7,_INK,2)
    disk(p,(0,-7),14,2,QColor('#7bffd379'))
    span = 12*cos(27*t)
    line(p,-span,-7.3,span,-6.7,'#8f522c',2.1)
    disk(p,(0,-7),2.25,2.25,metal((-1,-8),4,_BRASS),_INK)


def _gear(p,r):
    for i in range(6):
        line(p,0,-r,0,r,'#be7528',r*.34)
        p.rotate(30)
    disk(p,(0,0),.82*r,.82*r,QColor('#ecbd60'),'#552c19')
    disk(p,(0,0),.41*r,.41*r,QColor('#4d3027'))


def _boxer(p,t,hits,kick):
    """Riveted brass hull, steam nozzle and a pair of spring-loaded gloves."""
    p.save()
    p.translate(1,-13+1.1*sin(t*9))
    _propeller(p,t)
    p.restore()
    for i in range(4):
        u = (t*2.6+.25*i)%1
        r = 1+3*u
        disk(p,(2*sin(u*6),16+13*u),r,r,QColor(231,251,255,int(140*(1-u))))
    panel(p,_gradient((-6,0),(6,0),*_STEEL),(-6,10),(6,10),(7,16),(-7,16),edge=_INK)
    line(p,-5,15.5,5,15.5,'#9aefff',1.4)
    flare(p,0,16,9,'#66e4ff',.69)
    disk(p,(0,0),15.5,15.5,metal((-5,-11),27,_BRASS),_INK)
    ring(p,0,0,13.6,'#fff4b5',1.3,87,56)
    tile(p,-14,-6,25,12,5,'#10192f','#77431b')
    for side in (-1,1):
        x = -2+6*side
        if hits and kick>.22:
            for d in (-1,1):
                line(p,x-2,2*d,x+2,-2*d,'#a6faff',1.58)
        else:
            line(p,x-3*side,-2,x+2*side,-3,'#fac753',1)
            line(p,x-2*side,1,x+2*side,-.5,'#f54833',2.3)
        disk(p,(side*13,-7.4),1.1,1.1,QColor('#fff6b0'),_INK)
    for x in (-6,-3,0,3):
        line(p,x,8,x,10.8,_INK,1.3)
    disk(p,(14,0),4.3,6,metal((12,-3),8,_STEEL),_INK)
    for side in (1,-1):
        p.save()
        p.translate(side*11,6)
        p.rotate(-side*(62+5*sin(t*9+side)+22*kick))
        length = 7+1.1*sin(t*12+side)+5*kick
        line(p,0,0,0,length,'#292538',5)
        for j in range(3):
            line(p,-2,j*length/3,2,1+j*length/3,'#bac8c7',1)
        p.translate(0,length)
        p.rotate(side*58)
        _glove(p)
        p.restore()


def _dismantle(p,age):
    p.save()
    p.translate(71,-48)
    alpha = p.opacity()
    for i in range(17):
        u = age/(1.06+.33*sin(i*8))
        if u>=1:
            continue
        # The propeller escapes upward. Heavy parts fall with a single bounce.
        dx = (54+61*cos(i*11.13))*(1-(1-u)**2)
        v = min(1,u/.79)
        dy = 38*v-4*v*(1-v)*(33+48*sin(i*5)**2)
        if u>.79:
            dy -= 10*sin(pi*(u-.79)/.21)
        if i==0:
            dx,dy = 20*sin(u*6),-16-110*u
        p.save()
        p.setOpacity(alpha*(1-smooth((u-.68)/.32)))
        p.translate(dx,dy)
        if not i:
            _propeller(p,age)
        else:
            p.rotate(i*137+u*535*cos(i*19))
            if i<3:
                _glove(p)
            elif i<6:
                _gear(p,5+i*.31)
            elif i%2:
                panel(p,metal((-2,-4),8,_BRASS),(-6,1),(-2,-6,5,-3),(4,3),(-2,4),edge=_INK)
            else:
                tile(p,-1.6,-4,3.2,8,1,'#899dab',_INK)
                tile(p,-3.5,-4,7,3,.7,'#c2d2df',_INK)
        p.restore()
    p.restore()


def _ifrit(p,t,behind,x,y,tip):
    if behind:
        power = smooth((t+2.18)/1.56)*(1-smooth((t-1.36)/.81))
        _shoe(p,t,tip,x,y,True,power)
        if t<1.13:
            u = smooth((t+2.18)/1.75)
            hits = 0 if t<0 else min(3,1+int(t/.32))
            age = t-.32*(hits-1)
            wait = .32 if hits<3 else .49
            k = clamp(age/wait) if hits else 0.
            kick = sin(pi*k)*(1.55-k)
            p.save()
            p.setOpacity(p.opacity()*smooth(u*6))
            px = lerp(176,67,u)+kick*(9+5*hits)+4*smooth((t-.78)/.35)
            py = -47-8*sin(t*5)*(1-u)-kick*(6+hits)-smooth((t-.78)/.35)
            p.translate(px,py)
            p.rotate(4*sin(t*5)*(1-u)+kick*(15+7*hits))
            _boxer(p,t,hits,kick)
            p.restore()
        else:
            _dismantle(p,t-1.13)
        if .81<t<1.58:
            _wake(p,t,x,y-10,33,'#6ceeff',behind)
    else:
        for j,at in enumerate((0.,.32,.64,1.13)):
            _sweep(p,t-at,tip,True)
            _strike(p,(56,-48) if j==3 else (52,-47),t-at,True,(.74,.86,1.,1.53)[j])
        _dust(p,129,t-1.86,1.2)


def _slab(p,x,y,index):
    face = _gradient((x,y-5),(x,y+5),'#b5c6ce','#6b7891','#303a52')
    tile(p,x-25,y-5,50,10,1,'#465169','#242943')
    p.fillRect(QRectF(x-24.3,y-4.7,48.6,8.8),face)
    panel(p,QColor('#cbd8dc'),(x-25,y-5),(x-20,y-8),(x+20,y-8),
          (x+25,y-5),edge='#5c7183',width=.67)
    for side in (-1,1):
        sx = x+side*19
        tile(p,sx-1.6,y-4.8,3.2,9.2,.4,'#bc8b4d','#654124')
        line(p,sx-1,y-4,sx+1,y-4,'#ffec9b',.8)
        disk(p,(sx,y),.9,.9,QColor('#ffe6af'),'#583118')
        line(p,x+side*(8+index),y+3,x+side*(10+index),y+.5,'#55627a',.92)


def _concasse(p,t,behind,x,y,tip):
    if behind:
        p.save()
        p.setOpacity(p.opacity()*smooth((t+1.9)/.3)*(1-smooth((t-1.45)/.67)))
        for i in range(5):
            age = t+.021*i
            height = -6-11*i
            if age<=0:
                _slab(p,76,height,i)
                continue
            for side in (-1,1):
                u = clamp(age/(.43+.087*i+.04*side))
                dx = side*(18+9*i+13*cos(i*5+side))*(1-(1-u)**2)
                lift = (11*i-4)*u*u-4*u*(1-u)*(7+6*i)
                lift -= 3.2*sin(pi*clamp((age-.43-.087*i-.04*side)/.16))
                p.save()
                p.translate(76+dx+12*side,height+lift)
                p.rotate(side*(175+8*cos(i*16))*u)
                p.translate(-12*side,0)
                split = QPainterPath(QPointF(26*side,-9))
                for cx,cy in ((2,-9),(-2,-3),(2,0),(-1,6),(26*side,6)):
                    split.lineTo(cx,cy)
                split.closeSubpath()
                p.setClipPath(split,Qt.IntersectClip)
                _slab(p,0,0,i)
                p.restore()
        p.restore()
        if tip and -.42<t<0:
            p.save()
            p.translate(*tip)
            p.setOpacity(p.opacity()*smooth((t+.42)/.28))
            for i in (-1,0,1):
                panel(p,QColor('#b8fff1b3'),(i*7,-1),(i*9-2,-17),(i*13,-67+17*abs(i)),
                      (i*9+2,-17),edge=None)
            p.restore()
        return
    if 0<t<1.14:
        u = t/1.14
        p.save()
        p.translate(76,-4)
        p.setOpacity(p.opacity()*(1-smooth(u)))
        if t<.24:
            for i in range(7):
                a = (i+.5)*pi/7
                r = (31+7*sin(i*12))*(1-exp(-16*t))
                s = smooth(t/.24)
                line(p,r*s*cos(a),-r*s*sin(a),r*cos(a),-r*sin(a),'#ffdf87',2*(1-s))
        for j in range(21):
            r = (64+34*sin(j*29))*(1-exp(-4*u))
            _rock(p,r*cos(j*2.4),-4*u*(1-u)*(26+56*sin(j*27)**2),1.8+1.1*cos(j),441*u+j*21)
        p.scale(1.,.17)
        for offset in (0.,.23):
            if t>offset:
                r = 125*(1-exp(-5*(t-offset)))
                ring(p,0,-r*.5,r,'#ffe29f' if not offset else '#ffeade',2.8*(1-u),0,180)
        p.restore()
    _dust(p,76,t,1.9)
    _dust(p,17,t-.65,.71)
    _dust(p,136,t-.72,.77)


_FRUIT = (
    ('#b8ff72','#0a814d','#14372e','#fe3949','#fff4ab'),
    ('#ffe862','#ff8c14','#c53909','#ffad16','#fff2ac'),
    ('#f8ff72','#91d143','#116839','#c2ee56','#fffbc5'),
    ('#ffb55d','#f22a35','#891326','#ffdaaa','#ffefcc'),
)


def _fruit(p,index,open_face):
    pale,rind,edge,flesh,pith = _FRUIT[index]
    skin = metal((-4,-6),18,(pale,rind,edge))
    disk(p,(0,0),11,11,skin,edge)
    if not open_face:
        if index==0:
            for k in (-1,0,1):
                path = QPainterPath(QPointF(2*k,-10))
                path.quadTo(12*k,0,2*k,10)
                p.strokePath(path,QPen(QColor('#25573a'),1.48))
        else:
            _leaf(p,2,-11,-13,.89)
        disk(p,(-4,-6),1.9,1.21,QColor('#dcfffac8'))
        return
    # The two halves rotate apart to reveal the fruit's interior.
    disk(p,(0,-1),10.2,9.51,QColor(pith))
    disk(p,(0,-1),8.6,8.31,QColor(flesh))
    if index in (0,3):
        for i in range(5):
            a = i*tau/5
            r = 6 if index==0 else 3
            disk(p,(r*cos(a),-1+r*sin(a)),.64,1.24,QColor('#502331'))
    else:
        for i in range(8):
            a = i*pi/4
            line(p,0,-1,8.5*cos(a),-1+8.5*sin(a),pith,.77)
        disk(p,(0,-1),1.34,1.34,QColor(pith))


def _toss(p,index,t,side,point,height):
    if not -.44<t<.69:
        return
    p.save()
    p.scale(side,1)
    if t<0:
        u = -t/.44
        p.setOpacity(p.opacity()*(1-smooth((u-.66)/.34)))
        p.translate(point+10+31*u,height+(-height-12)*u*u)
        p.rotate(-116*u)
        p.scale(.88,.88)
        _fruit(p,index,False)
    else:
        u = t/.69
        p.setOpacity(p.opacity()*(1-smooth((u-.55)/.45)))
        if t<.21:
            p.save()
            p.translate(point,height)
            p.rotate(-31*side)
            extent = 21*sin(pi*t/.21)
            panel(p,QColor('#fff5bd'),(-extent,0),(0,-1.6),(extent,0),(0,1.6),edge=None)
            _glint(p,1,0,6*sin(pi*t/.21))
            p.restore()
        for half in (-1,1):
            p.save()
            dx = (48+11*half)*(1-(1-u)**3)
            dy = (-height-11)*u*u-(27+10*half)*sin(pi*u)
            p.translate(point+10+dx,height+dy)
            p.rotate(half*284*u)
            p.scale(.51+.27*smooth(u*7),.81)
            _fruit(p,index,True)
            p.restore()
        for i in range(7):
            a = i*2.39
            radius = (16+13*cos(i*16)**2)*(1-exp(-6*u))
            x = point+13+cos(a)*radius+36*u
            y = height+sin(a)*radius+24*u*u
            if y<-1:
                disk(p,(x,y),1.3*(1-u),1.9*(1-u),QColor(_FRUIT[index][3]))
    p.restore()


def _tablekick(p,t,behind,x,y,tip):
    if behind:
        for i in range(12):
            side,point,height = (1,32,-61) if i%2==0 else (-1,27,-62)
            _toss(p,(i+i//4)%4,t-(-.84+i*.21),side,point,height)
    if -.84<t<1.7:
        p.save()
        power = smooth((t+.84)/.1)*(1-smooth((t-1.47)/.23))
        p.setOpacity(p.opacity()*power)
        _wake(p,t*tau/(13*.42),x,y-61,35,'#b0ffffe0',behind)
        if tip and not behind and abs(tip[1]-y+61)<12:
            _glint(p,*tip,3.1,'#ffffce')
        p.restore()


def draw(p,kind,t,behind,x,y,tip,luffy,zoro):
    """Stationary scene coordinates, with the moving feet and toe in the same space."""
    p.save()
    try:
        p.setClipRect(QRectF(-114,-198,325,201),Qt.IntersectClip)
        p.setRenderHint(QPainter.Antialiasing)
        if kind=='diable' and -2.25<t<2.25:
            _diable(p,t,behind,x,y,tip)
        elif kind=='ifrit' and -2.3<t<2.6:
            _ifrit(p,t,behind,x,y,tip)
        elif kind=='concasse' and -1.9<t<2.3:
            _concasse(p,t,behind,x,y,tip)
        elif kind=='tablekick' and -1.65<t<2.3:
            _tablekick(p,t,behind,x,y,tip)
    finally:
        p.restore()
