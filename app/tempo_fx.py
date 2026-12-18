"""Weather and nautical props, sampled from the same clock as the navigator's staff."""
from functools import lru_cache
from math import atan2, cos, exp, hypot, pi, sin, tau

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QImage, QPainter, QPainterPath, QPen, QTransform

from blade_fx import _dust, _glint, _gradient, _leaf
from motion import clamp, lerp, smooth
from suit_fx import burst, flare, line, ring, tile
from suit_views import disk, metal, panel


_BRASS = ('#fffaaf','#f9c661','#b65c20','#6c371e')
_INK = '#281930'
_EDGE = '#15374b'
_BOUNDS = QRectF(-116,-195,327,197)


def _ramp(t,a,b):
    return smooth((t-a)/(b-a))


def _stroke(p,path,c,w):
    p.strokePath(path,QPen(QColor(c),w,Qt.SolidLine,Qt.RoundCap,Qt.RoundJoin))


@lru_cache(maxsize=2)
def _cloud_art(dark):
    """Build the two shaded cloud sprites once, independent of the device's DPI."""
    image = QImage(300,156,QImage.Format_ARGB32_Premultiplied)
    image.fill(Qt.transparent)
    with QPainter(image) as p:
        p.setRenderHint(QPainter.Antialiasing)
        p.scale(3,3)
        p.translate(50,30)
        edge,top,mid,base = (('#263053','#c6d6ef','#637499','#313752') if dark else
                            ('#879fc5','#fffef4','#e1eeff','#8badde'))
        shape = ((-41,8),(-50,6,-46,-10,-34,-9),(-33,-20,-20,-23,-14,-17),
                 (-9,-33,16,-30,18,-15),(29,-21,39,-11,36,-5),
                 (48,-7,51,10,37,10),(33,17,23,16,17,12),
                 (8,21,-5,19,-11,14),(-17,20,-32,19,-34,12),(-39,13,-42,10,-41,8))
        panel(p,_gradient((0,-24),(0,18),top,mid,base),*shape,edge=edge,width=.85)
        tones = (top,mid,base)
        for x,y,r in ((-35,1,9),(27,-6,10),(-23,-8,11),(2,-10,16),(-10,1,11)):
            disk(p,(x,y),r,r*.95,metal((x-r*.28,y-r*.73),r*1.78,tones))
        panel(p,_gradient((0,-7),(0,14),'#00'+base[1:],base),
              (-41,7),(-39,-8,2,-11,36,2),(32,11,24,13,18,10),
              (12,18,-8,17,-9,13),(-27,17,-37,8),edge=None)
        ring(p,2,-10,15.4,top,1.04,82,59)
    return image


def _cloud(p,x,y,size,dark=False):
    p.drawImage(QRectF(x-50*size,y-30*size,100*size,52*size),_cloud_art(dark))


def _sun(p,t,x,y):
    p.save()
    p.translate(x,y)
    flare(p,0,0,41,'#ffd743',.73)
    p.rotate(15*t)
    for j in range(12):
        line(p,18,0,22+2*sin(t*3+j),0,'#ffb62d',2.6)
        p.rotate(30)
    disk(p,(0,0),14,14,metal((-4,-7),22,('#fffdea','#ffe95e','#ff9a16')),'#ffe798')
    p.restore()


def _precipitation(p,t,snow,storm):
    # Sample ballistic paths in two depth layers. Batch the many raindrops into
    # just two paths per layer and replace each drop with a splash at ground level.
    for layer in (0,1):
        rain, splash = QPainterPath(), QPainterPath()
        for j in range(24 if snow else 39):
            seed = 43*layer+j
            age = (t*(.48 if snow else 2.49)*(.8+.25*layer+.13*sin(seed*9))
                   +seed*.618034)%1
            travel = min(1.,age/.91)
            drift = (-.47-.09*sin(3*t)) if storm else -.09
            y = -151+149*travel
            x = ((seed*127.13+drift*149*travel)%332)-118
            if snow:
                x += 9*cos(seed+travel*8)
                r = (.99+.5*layer)*(1-smooth((age-.89)/.11))
                rain.addEllipse(QPointF(x,y),r,r)
            elif age<.91:
                length = min(8+layer*4,y+151)
                rain.moveTo(x,y)
                rain.lineTo(x-length*drift,y-length)
            else:
                u = (age-.91)/.09
                splash.moveTo(x-3*u,y-8*u*(1-u))
                splash.lineTo(x,y)
                splash.lineTo(x+3*u,y-11*u*(1-u))
        if snow:
            _stroke(p,rain,'#6d709dc5',.92)
            p.fillPath(rain,QColor('#d4ecff' if layer==0 else '#fffef6'))
        else:
            _stroke(p,rain,'#66428eb9',1.61)
            _stroke(p,rain,'#8a62bbf9' if layer==0 else '#d9d2f8ff',.84+.27*layer)
            _stroke(p,splash,'#b4cdfeff',.97)


def _wind(p,t):
    for i in range(8):
        u = (t*(.52+.17*cos(i))+i*.281)%1
        px,py = -130+376*u,-25-16*i-15*sin(t*4+i)
        _leaf(p,px,py,i*67+367*u,.68+.27*cos(i*3))
        path = QPainterPath(QPointF(px-6,py))
        path.cubicTo(px-28,py-5,px-26,py+14,px-52,py+8)
        _stroke(p,path,'#7784adba',2.3)
        _stroke(p,path,'#b5ebffff',1.12)


def draw_weather(p,t,mode,strength):
    """Reusable ambient pass in ground coordinates. Time can run indefinitely."""
    if strength<=.001:
        return
    p.save()
    p.setClipRect(_BOUNDS,Qt.IntersectClip)
    p.setRenderHint(QPainter.Antialiasing)
    p.setRenderHint(QPainter.SmoothPixmapTransform)
    p.setOpacity(p.opacity()*clamp(strength))
    if mode=='sun':
        _sun(p,t,124,-131)
        _cloud(p,151+6*cos(t),-112,.59)
    elif mode=='wind':
        _wind(p,t)
    elif mode in ('rain','snow','storm','cloud'):
        if mode!='cloud':
            _precipitation(p,t,mode=='snow',mode=='storm')
        for i in range(4):
            _cloud(p,-73+79*i+7*sin(.92*t+i*3),-153+4*cos(1.8*t+i),
                   .96+.12*cos(i),mode in ('rain','storm'))
    p.restore()


def bolt(p,t,start,end):
    """Short branching discharge between two fixed endpoints. No screen flash."""
    if not 0<=t<.6:
        return
    dx,dy = end[0]-start[0],end[1]-start[1]
    distance = hypot(dx,dy)
    if distance<1:
        return
    p.save()
    p.setRenderHint(QPainter.Antialiasing)
    p.translate(*start)
    p.rotate(atan2(dy,dx)*180/pi)
    power = 1-smooth(t/.60)
    p.setOpacity(p.opacity()*power)
    reach = min(15.,.125*distance)
    arc,branches = QPainterPath(QPointF(0,0)),QPainterPath()
    for i in range(1,12):
        u = i/12
        x = distance*(u+.05*sin(i*3.8))
        y = reach*(.83*sin(5*i)+.27*cos(i*7+27*t))*sin(pi*u)
        arc.lineTo(x,y)
        if i in (2,5,8):
            k = -1 if i==5 else 1
            branches.moveTo(x,y)
            for a,b in ((.73,.84),(.42,1.08),(1.19,1.45),(1.43,2.36)):
                branches.lineTo(x+reach*a,y+reach*b*k)
    arc.lineTo(distance,0)
    for path,size in ((branches,.43),(arc,1.)):
        for w,c in ((12,'#493737ff'),(6,'#8f4d7cff'),(3.7,'#8ae9ff'),(1.82,'#fffef3')):
            _stroke(p,path,c,w*size*(.4+.6*power))
    _glint(p,0,0,8*power,'#78afff')
    _glint(p,distance,0,13*power,'#7ecbff')
    p.restore()


def _charge(p,tip,t,end,strength):
    if not tip or strength<=.01:
        return
    p.save()
    p.setOpacity(p.opacity()*clamp(strength))
    _glint(p,*tip,6+sin(t*7),'#fff052')
    for i in range(8):
        u = (t*1.3+i*.127)%1
        x = lerp(tip[0],end[0],u)+9*sin(u*pi)*sin(t*5+i)
        y = lerp(tip[1],end[1],u)-19*sin(pi*u)
        r = .7+1.44*sin(pi*u)
        disk(p,(x,y),r,r,QColor('#ffe956' if i%2 else '#bcfaff'),'#498bcc')
    p.restore()


def _wake(p,t,span):
    for i in range(3):
        x = -span*.5+i*span*.41+3*sin(t*5+i)
        panel(p,_gradient((0,-7),(0,0),'#46e7f7','#2277bd','#164376'),
              (x-span*.18,-1),(x,-2,x+span*.14,-10),
              (x+span*.05,-3,x+span*.35,-1),edge=None)
        line(p,x,-2,x+span*.125,-8,'#c5ffff',1.1)


def _ship(p,t):
    broken = t>=0
    # Planked hull, copper strakes and a clockwork paddle.
    panel(p,_gradient((0,-27),(0,0),'#df8b37','#99451f','#432334'),
          (-41,-25),(-22,-19,9,-19,20,-23),(36,-30),(35,-12),(25,-4),
          (-17,-3),(-33,-8,-41,-25),edge=_INK,width=1.3)
    for y in (-14,-9):
        line(p,-23,y,29,y-1,'#592927',.9)
    for x in (-23,-11,1):
        disk(p,(x,-14),4.1,4.1,metal((x-2,-17),7,_BRASS),_INK)
        disk(p,(x,-14),2.5,2.5,QColor('#1d314b'))
        line(p,x-1,-15,x,-15,'#72eeff',.9)
    line(p,-41,-25,-24,-20,'#ffcd5e',2)
    line(p,-24,-20,12,-20,'#f5a74d',2)
    for side in (25,31):
        tile(p,side,-39,4.8,14,1,'#854633',_INK)
        tile(p,side-1,-39,7,4.4,1,'#e2aa4e',_INK)
    p.save()
    p.translate(19,-14)
    p.rotate(t*(-104 if broken else 182))
    for j in range(10):
        tile(p,-1.65,-12,3.3,5,.5,'#cc7b2c',_INK)
        p.rotate(36)
    disk(p,(0,0),9,9,QColor('#433443'),_INK)
    ring(p,0,0,8.4,'#ffb541',1.5)
    for i in range(4):
        line(p,-7.5,0,7.5,0,'#e09138',1.5)
        p.rotate(45)
    disk(p,(0,0),3,3,metal((-1,-2),5,_BRASS),_INK)
    p.restore()
    p.save()
    p.translate(0,-21)
    p.rotate(30*_ramp(t,.04,.59))
    line(p,0,0,0,-62,'#502131',4.3)
    line(p,-.6,0,-.6,-62,'#ce8238',1.7)
    line(p,-24,-5,0,-51,'#593236',.97)
    line(p,0,-51,24,-3,'#593236',.97)
    # The trailing edge stays attached as the scorched sail tears.
    wave = sin(t*7)*1.7
    hem = ((-21,-9),(-16,-19),(-12,-12),(-6,-24),(3,-15),(12,-25),(18,-14)) if broken else ((-21,-9),(-1,-14,18,-9))
    sail = _gradient((-26,0),(18,0),*(('#54485a','#948275','#483648') if broken else
                    ('#d5965b','#fff6ca','#fff6e2','#dd9e61')))
    panel(p,sail,(-15,-46),(-25+wave,-35,-29,-21,-21,-9),*hem,
          (12,-26,14+wave,-36,20,-46),edge='#623034',width=1.1)
    line(p,-19,-46,22,-46,'#573128',2.3)
    # A tiny Jolly Roger, legible at the native companion scale.
    for d in (-1,1):
        line(p,-11,-25+4*d,4,-25-4*d,_INK,1.65)
    disk(p,(-3.5,-31),6.7,6,QColor(_INK))
    for x in (-6,-1):
        disk(p,(x,-31),1.55,1.65,QColor('#fff2d0'))
    panel(p,QColor('#d52730'),(0,-60),(10,-65+wave,22,-58),(11,-58+wave,0,-53),
          edge='#75212e')
    disk(p,(0,-62),2.6,2.6,QColor('#ffd369'),_INK)
    if broken:
        for i in range(6):
            u = (t*1.35+i/6)%1
            r = 1+5*u
            disk(p,(-7-12*u+3*sin(t*7+i),-24-49*u),r,r,QColor(65,61,82,int(181*(1-u))))
    p.restore()


def _thunder(p,t,behind,tip):
    arrival = _ramp(t,-2.6,-1.16)
    depart = _ramp(t,.76,3.)
    x = lerp(179,123,arrival)+88*depart
    bob = -abs(2.6*sin(4*t))
    roll = 3*sin(4*t)+17*exp(-3.5*max(0,t))*sin(19*max(0,t))
    if behind:
        p.save()
        p.setOpacity(p.opacity()*_ramp(t,-2.6,-2.05)*(1-depart**2))
        p.translate(x,bob)
        p.scale(1-.42*depart,1-.42*depart)
        p.save()
        p.rotate(roll)
        _ship(p,t)
        p.restore()
        _wake(p,t,75)
        p.restore()
        charge = _ramp(t,-2.19,-.4)*(1-_ramp(t,.56,2.))
        _charge(p,tip,t,(102,-143),charge*(1-_ramp(t,-.13,.08)))
        p.save()
        p.setOpacity(p.opacity()*charge)
        _cloud(p,85-18*(1-charge),-134+2*sin(4*t),.72,True)
        _cloud(p,152+19*(1-charge),-131,.95,True)
        _cloud(p,115,-151,1.15,True)
        flare(p,120,-139,28,'#94caff',.69*charge)
        p.restore()
    else:
        mast = QTransform().translate(x,bob).rotate(roll).translate(0,-21)
        mast.rotate(30*_ramp(t,.04,.59))
        top = mast.map(QPointF(0,-62))
        bolt(p,t,(115,-138),(top.x(),top.y()))
        burst(p,123,-83,t,'#ffe283',38,17,.72)
        burst(p,127,-47,t-.16,'#eaa24d',26,12,.58)


def _flower(p,t,x,height,color):
    grow = _ramp(t,0,.77)
    bloom = _ramp(t,.43,1.02)
    if not grow:
        return
    y = height*grow
    dx = 4*sin(4*t+x)
    stem = QPainterPath(QPointF(x,0))
    stem.cubicTo(x-4,-y*.43,x+6,-y*.6,x+dx,-y)
    _stroke(p,stem,'#25512b',2.2)
    _stroke(p,stem,'#84c23e',1.1)
    for side in (-1,1):
        _leaf(p,x+side*6*grow,-y*(.53+.12*side),-26*side,1.37*grow)
    if bloom<=0:
        return
    p.save()
    p.translate(x+dx,-y)
    p.scale(bloom,bloom)
    p.rotate(80*bloom+dx)
    petal = metal((-2,-8),8,('#fff8ed',color,'#b73449'))
    for i in range(6):
        disk(p,(0,-5),3.39,5.12,petal)
        p.rotate(60)
    disk(p,(0,0),3.99,3.99,metal((-1,-2),6,_BRASS),'#923528')
    p.restore()


def _rain(p,t,tip):
    # The rain band opens from the staff, clears from the west, then reveals the sun.
    amount = _ramp(t,-1.53,-.08)*(1-_ramp(t,.75,1.73))
    _charge(p,tip,t,(114,-138),_ramp(t,-2,-1.33)*(1-_ramp(t,-.34,.08)))
    warmth = _ramp(t,.77,1.71)*(1-_ramp(t,3.,3.6))
    if warmth>0:
        p.save()
        p.setOpacity(p.opacity()*warmth)
        _sun(p,t,141,-133)
        colors = ('#ff4a40','#ff9933','#ffef5b','#50e779','#58daff','#4872ff','#bf86ff')
        u = _ramp(t,1.04,2.04)
        for i,c in enumerate(colors):
            ring(p,57,-17,104-i*3.5,c,3.97,12,156*u)
        for j in range(5):
            a = (.14+j*.18)*pi
            r = 5*sin(max(0.,t-1.6-j*.18)*pi)
            _glint(p,57+99*cos(a),-17-99*sin(a),max(0,r),'#fffcdd')
        _cloud(p,146,-41,.59)
        _cloud(p,-38,-39,.45)
        p.restore()
    if amount>0:
        p.save()
        p.setOpacity(p.opacity()*amount)
        _precipitation(p,t,False,False)
        p.restore()
    for i in range(4):
        k = _ramp(t,-1.86+.17*i,-1.19+.17*i)*(1-_ramp(t,.65+.17*i,1.41+.17*i))
        if k:
            p.save()
            p.setOpacity(p.opacity()*k)
            _cloud(p,-72+i*78+(1-k)*(-47 if t<0 else 47),-151+4*sin(t*2+i),1.,True)
            p.restore()
    if t>0:
        p.save()
        p.setOpacity(p.opacity()*(1-_ramp(t,3.,3.6)))
        for j,(x,height) in enumerate(((52,28),(79,45),(148,38),(125,27),(107,51),(173,23))):
            _flower(p,t-.36-j*.126,x,height,('#f86a87','#fb8533','#fce547','#b789ff')[j%4])
        p.restore()


def _cargo(p,index):
    if index==1:
        panel(p,_gradient((-12,0),(12,0),'#7e361d','#ffb656','#6e2e1e'),
              (-10,-13),(-14,0,-10,13),(0,16,10,13),(14,0,10,-13),edge=_INK)
        for x in (-7,-2,3,8):
            line(p,x,-12,x,12,'#853c1e',.7)
        for y in (-10,8):
            tile(p,-11,y,22,3.65,.9,'#506982',_EDGE)
            for x in (-8,7):
                disk(p,(x,y+1.7),.85,.85,QColor('#ffe6a1'))
        disk(p,(0,-13),10,2,QColor('#e99542'),_INK)
        disk(p,(0,-13),8,1,QColor('#8b421b'))
    else:
        tile(p,-12,-12,24,24,1,'#d6924a','#492820')
        tile(p,-9,-9,18,18,1,'#854222','#63321c')
        for j in (-6,0,6):
            line(p,j,-8,j,8,'#b76b30',4)
        for side in (-1,1):
            line(p,side*10,-10,-side*10,10,'#69341b',4.9)
            line(p,side*10,-10,-side*10,10,'#efae5e',3.66)
            for y in (-10,10):
                disk(p,(side*10,y),1.1,1.1,QColor('#543328'))


def _twister(p,t,behind):
    power = _ramp(t,-1.21,.22)*(1-_ramp(t,1.66,2.62))
    if power<=0:
        return
    p.save()
    p.setOpacity(p.opacity()*power)
    p.translate(115+9*sin(t*4),0)
    p.scale(.44+.56*power,.18+.82*power)
    if behind:
        core = _gradient((-54,0),(54,0),'#0da3edff','#ab7bc9ec','#5c386bc1','#7b7be6ff')
        panel(p,core,(-8,0),(-19,-78,-31,-96,-75,-152),
              (-9,-179,74,-148),(32,-96,28,-84,7,0),edge=None)
    for j in range(10):
        v = (j*.1+t*.47)%1
        r = 22+51*v*v
        cx = 11*sin(v*5-t*3)
        cy = -11-v*143
        a = 17*t+j*2.3
        if (sin(a)>0)==behind:
            continue
        p.save()
        p.translate(cx,cy)
        p.rotate(10*cos(3*t+j)-9)
        p.scale(r/60,.58+v*.58)
        p.setOpacity(p.opacity()*min(1.,9*v,9*(1-v)))
        color = _gradient((-60,0),(60,0),'#5593cdff','#bbf1feff','#63ddffff','#aad5efff')
        panel(p,color,(-60,-3),(-38,13,63,3,54,-6),(81,15,-53,23,-60,-3),edge=None)
        path = QPainterPath(QPointF(-60,-3))
        path.cubicTo(-38,13,63,3,54,-6)
        _stroke(p,path,'#e4fbff',1.8)
        p.restore()
    p.restore()


def _flight(i,t):
    u = t-.16*i
    a = t*8.4+i*tau/3
    rise = _ramp(u,0,1.34)
    r = 25+22*rise
    x = lerp((64,111,163)[i],115+9*sin(t*4)+r*cos(a),_ramp(u,0,.5))
    y = -15-119*rise-7*sin(a)*rise
    return x,y,a


def _cyclone(p,t,behind,tip):
    if behind:
        _charge(p,tip,t,(116,-70),_ramp(t,-2,-1.43)*(1-_ramp(t,-.28,.48)))
        _dust(p,116,t+.24,1.57)
    _twister(p,t,behind)
    for i in range(3):
        release = 1.35+.17*i
        x,y,a = _flight(i,min(t,release))
        rotation = (min(t,release)-.16*i)*8.4*_ramp(t-.16*i,0,.56)
        if t>=release:
            age = t-release
            u = clamp(age/.89)
            x = lerp(x,(46,181,102)[i],1-(1-u)**1.59)
            y = lerp(y,-14,u*u)-31*u*(1-u)-10*sin(pi*clamp((age-.89)/.24))
            rotation = lerp(rotation,3*tau,1-(1-u)**1.22)
        elif (sin(a)>0)==behind:
            continue
        if t>=release and behind:
            continue
        p.save()
        p.setOpacity(p.opacity()*_ramp(t,-1.99,-1.51)*(1-_ramp(t,2.92,3.3)))
        p.translate(x,y)
        p.rotate(rotation*180/pi)
        _cargo(p,i)
        p.restore()
        _dust(p,x,t-release-.89,.45)
    for i in range(16):
        u = (t*.65+i*.447)%1
        a = 10*t+i*2.9
        if (sin(a)>0)==behind:
            continue
        size = sin(u*pi)*_ramp(t,-1.38,-.45)*(1-_ramp(t,1.85,2.72))
        if size>0:
            _leaf(p,115+(43+42*u)*cos(a),-11-162*u,a*57,size)


def _dragon_head(p,t):
    """A clockwork sea monster with a hinged jaw and brass fins."""
    enamel = metal((-6,-9),28,('#a5fff3','#0eaaad','#105372','#263351'))
    for j in range(3):
        y = -14+8*j
        panel(p,metal((18,y),14,_BRASS),(10,y-4),(30-j*2,y-12+j*6),
              (18,y+3,8,y+8),edge='#674236')
    p.save()
    p.translate(2,5)
    p.rotate(-13-11*sin(7*t) if t<.43 else -26)
    for j in range(3):
        x = -10-j*6
        panel(p,QColor('#fff2ca'),(x,1),(x-1,-5),(x-4,1),edge='#76452e',width=.5)
    panel(p,enamel,(-27,-1),(4,0),(4,6),(-25,8),edge=_EDGE)
    line(p,-25,5,-8,4,'#ffce70',1.31)
    p.restore()
    panel(p,enamel,(-27,1),(-28,-8,-22,-9,-15,-8),
          (-10,-23,12,-19,16,-5),(19,12,6,17,-3,8),(-5,0),edge=_EDGE,width=1.47)
    for j in range(3):
        x = -9-j*6
        panel(p,QColor('#fff3d8'),(x,1),(x-3,6-j*.79),(x-4,1),edge='#76452e',width=.5)
    disk(p,(6,5),6,6,metal((3,2),9,_BRASS),_INK)
    line(p,4,7,8,3,_INK,1.35)
    disk(p,(-22,-4),2.1,1.6,QColor('#15384d'))
    disk(p,(-5,-8),5.7,5.7,QColor('#1e2231'),'#e9ae49')
    if t<.43:
        flare(p,-5,-8,8,'#ff5c0d',.87)
        line(p,-7,-7,-3,-9,'#ffec7c',2.5)
        line(p,-12,-10,0,-15,'#ffe888',2.3)
    else:
        for d in (-1,1):
            line(p,-8,-8+3*d,-2,-8-3*d,'#ffdf8c',1.66)
    panel(p,metal((6,-21),9,_BRASS),(1,-15),(12,-28),(11,-12),edge='#62362d')


def _dragon_link(p):
    panel(p,QColor('#f09a33'),(5,-8),(18,-12),(10,5),edge='#62413a')
    disk(p,(0,0),12,12,metal((-5,-9),21,('#d2ffef','#29bcae','#155879','#133051')),_EDGE)
    disk(p,(0,0),7.7,7.7,metal((-4,-5),11,_BRASS),_EDGE)
    disk(p,(0,0),4.2,4.2,QColor('#145177'),_INK)
    for j in range(4):
        p.rotate(90)
        disk(p,(0,6),.81,.81,QColor('#ffe597'))


def _splash(p,x,age):
    if not 0<age<.56:
        return
    u = age/.56
    p.save()
    p.setOpacity(p.opacity()*(1-smooth(u)))
    for i in range(10):
        dx = (i-4.5)*7*u
        y = -4*u*(1-u)*(34-5*abs(i-4.5))
        disk(p,(x+dx,y-2),1.62,2.37,QColor('#8defff'),'#309dd5')
        line(p,x+dx*.92,y*.87,x+dx*.72,y*.46,'#bcffff',1.6)
    p.restore()


def _gustsword(p,t,behind,tip):
    if behind:
        p.save()
        p.setOpacity(p.opacity()*_ramp(t,-2.,-1.29)*(1-_ramp(t,1.97,2.54)))
        rising = _ramp(t,-1.84,-.66)
        for i in range(7):
            dy = -8-i*17
            x = 124+8*sin(min(t,.43)*4+.87*i)
            y = dy+141*(1-rising)
            turn = 9*cos(min(t,.43)*4+.87*i)
            if t>.43:
                u = clamp((t-.43)/(.59+.092*i))
                # Shear the links at the cut, letting the jaws topple last.
                x += (38 if i==6 else 46*cos(i*1.74))*(1-(1-u)**2)
                y = lerp(dy,34,u*u)-48*u*(1-u)
                turn += u*(104 if i==6 else 228*cos(i*2.2))
                if i in (1,4,6):
                    _splash(p,x,t-.57-.117*i)
            if y>33:
                continue
            p.save()
            p.translate(x,y)
            p.rotate(turn)
            if i==6:
                _dragon_head(p,t)
            else:
                _dragon_link(p)
            p.restore()
        p.translate(123,0)
        _wake(p,t,117)
        p.restore()
        _splash(p,124,t+1.76)
    elif t<0:
        if tip:
            power = _ramp(t,-1.44,-.13)
            _glint(p,*tip,9*power,'#9affee')
            for i in range(3):
                ring(p,*tip,21-i*4,'#b6fffd',1.45*power+.01,t*430+i*120,77*power)
    else:
        if t<.95:
            p.save()
            u = clamp(t/.85)
            px,py = tip or (34,-64)
            # Let go of the live tip quickly so subsequent staff poses cannot
            # pull the moving blade back. The crest crosses the links at .43 s.
            free = _ramp(t,0,.15)
            edge = lerp(lerp(px,34,free),204,u)
            center = lerp(lerp(py,-64,free),-81,u)
            radius = .16+.84*_ramp(t,0,.41)
            p.translate(edge,center)
            p.scale(radius,radius)
            p.setOpacity(p.opacity()*(1-_ramp(t,.58,.94)))
            for i in range(3):
                p.translate(-i*7,0)
                p.scale(.9,.97)
                tint = _gradient((-44,0),(4,0),'#0090dbfd','#4289defe','#79ebffff')
                panel(p,tint,(-54,-82),(16,-42,22,32,-52,65),(4,26,-6,-38,-54,-82),
                      edge='#b0fffc',width=1.36)
            p.restore()
        if .43<t<.83:
            p.save()
            p.translate(123,-61)
            p.rotate(-34)
            r = 55*sin((t-.43)*pi/.4)
            panel(p,QColor('#fffada'),(-r,0),(0,-1.9),(r,0),(0,1.9),edge=None)
            p.restore()
        burst(p,123,-61,t-.43,'#ffb132',38,17,.63)


def draw(p,kind,t,behind,x,y,tip):
    p.save()
    try:
        p.setClipRect(_BOUNDS,Qt.IntersectClip)
        p.setRenderHint(QPainter.Antialiasing)
        p.setRenderHint(QPainter.SmoothPixmapTransform)
        if kind=='thunder' and -2.6<t<3.:
            _thunder(p,t,behind,tip)
        elif kind=='rain' and behind and -2<t<3.6:
            _rain(p,t,tip)
        elif kind=='cyclone' and -2<t<3.3:
            _cyclone(p,t,behind,tip)
        elif kind=='gustsword' and -2<t<2.6:
            _gustsword(p,t,behind,tip)
    finally:
        p.restore()
