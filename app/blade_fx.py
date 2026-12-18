"""Props, atmosphere and blade trails for the sword scenes. Time zero is first contact."""
from functools import lru_cache
from math import atan2, cos, exp, hypot, pi, sin

from PySide6.QtCore import Qt, QPointF, QRectF
from PySide6.QtGui import QColor, QImage, QLinearGradient, QPainter, QPainterPath, QPen

from motion import clamp, lerp, smooth
from suit_fx import flare, line, tile
from suit_views import disk, metal, panel


def _gradient(start, end, *colors):
    g = QLinearGradient(*start, *end)
    for i, value in enumerate(colors):
        g.setColorAt(i/(len(colors)-1), QColor(value))
    return g


def _glint(p, x, y, r, tint='#fffba7'):
    if r < .08:
        return
    flare(p, x,y,1.7*r,tint,.77)
    panel(p,QColor('#fffef4'),(x-r,y),(x-.13*r,y-.11*r),(x,y-1.3*r),
          (x+.13*r,y-.11*r),(x+r,y),(x+.13*r,y+.11*r),
          (x,y+1.3*r),(x-.13*r,y+.11*r),edge=None)


def _leaf(p, x, y, rotation, size):
    p.save()
    p.translate(x,y)
    p.rotate(rotation)
    p.scale(size,size)
    panel(p,QColor('#4aaf44'),(-5,0),(-2,-4,3,-2,6,-1),(3,2,-2,3,-5,0),
          edge='#18513c',width=.55)
    panel(p,QColor('#d6ee58'),(-5,0),(-3,-3,2,-2,6,-1),(0,-1),edge=None)
    p.restore()


def _dust(p, x, age, scale=1.):
    if not 0 < age < .62:
        return
    u = age/.62
    p.save()
    p.translate(x,0)
    p.scale(scale,scale)
    p.setOpacity(p.opacity()*smooth(u*8)*(1-smooth(u)))
    for i in range(10):
        dx = (i-4.5)*9*(1-exp(-4*u))
        y = -2-u*(8+9*cos(i*7)**2)
        r = (4+3*sin(i)**2)*(1-exp(-6*u))
        disk(p,(dx,y),r*1.35,r*.75,QColor('#85d8cabc'))
        disk(p,(dx-1,y-r*.27),r*.96,r*.54,QColor('#9bfff0de'))
        disk(p,(dx*1.17,y*1.7),.93,.87,QColor('#fff2ce'))
    p.restore()


def _cut(p, t, angle, span, tint):
    """Draw a traveling edge, then leave a fine line of light across the prop."""
    if not -.045 < t < .41:
        return
    p.save()
    p.rotate(angle)
    u = smooth((t+.045)/.14)
    left, right = -span*(1-smooth((t-.052)/.30)), span*(2*u-1)
    alpha = 1-smooth((t-.06)/.35)
    p.setOpacity(p.opacity()*alpha)
    if right>left:
        for w,c in ((8,'#35'+tint[1:]),(4,'#a6'+tint[1:]),(1.4,'#fffdf5')):
            panel(p,QColor(c),(left,0),(0,-w*alpha,right,0),(0,w*alpha,left,0),edge=None)
        _glint(p,right,0,10*sin(pi*u),tint)
    p.restore()


def _dash(p, t, x, tint):
    """Wind in the wake of the lunge, sampled from the actor's actual position."""
    if -.22 < t < .42:
        p.save()
        p.setOpacity(p.opacity()*smooth((t+.22)/.19)*(1-smooth(t/.42)))
        for i in range(8):
            y = -4-7*i
            start = x-(42+28*sin(i*5)**2)*(1-smooth((t-.04)/.37))
            panel(p,QColor(tint),(start,y-3),(x-16,y-.84),(x-8,y),
                  (x-16,y+.84),edge=None)
        p.restore()
    _dust(p,0,t+.13,.65)
    _dust(p,119,t-.12,.76)


def _stone(p):
    """Basalt garden lantern. Geometry is shared by all six pieces after the cut."""
    dark = '#1e2539'
    grey = _gradient((-20,0),(22,0),'#627084','#c3c8ca','#78859a','#435066','#25304c')
    roof = _gradient((0,-71),(0,-49),'#abb7c2','#657589','#424f60')
    # Squared foot, post and the ledge beneath the light.
    panel(p,grey,(-22,-1),(-21,-8),(-15,-12),(14,-12),(21,-8),(22,-1),edge=dark)
    panel(p,QColor('#bac0c4'),(-21,-8),(-14,-12),(14,-12),(20,-8),edge=dark)
    panel(p,grey,(-12,-11),(-9,-17),(-11,-28),(11,-28),(9,-17),(12,-11),edge=dark)
    panel(p,grey,(-21,-31),(-18,-26),(-13,-24),(12,-24),(19,-27),(21,-31),edge=dark)
    panel(p,grey,(-16,-31),(-17,-53),(17,-53),(16,-31),edge=dark)
    # A recessed paper window and iron tracery.
    lamp = metal((-4,-40),13,('#fffeda','#ffdc7e','#ef8a38','#72301c'))
    panel(p,lamp,(-12,-33),(-12,-49),(10,-49),(10,-33),edge=dark,width=2)
    for x in (-5,3):
        line(p,x,-49,x,-33,'#53331f',1.35)
    line(p,-12,-41,10,-41,'#65402c',1.14)
    flare(p,-1,-40,18,'#ffb633',.43)
    # Concave cap and an acorn-shaped finial.
    panel(p,roof,(-26,-53),(-14,-55,-7,-61,-6,-65),(6,-65),
          (7,-61,14,-55,26,-53),(22,-50),(-22,-50),edge=dark,width=1.1)
    panel(p,QColor('#afbdc8'),(-24,-53),(-9,-58,-7,-62,-6,-65),(-2,-65),
          (-6,-56,-13,-53),edge=None)
    line(p,-23,-52,21,-52,'#bcc5c4',1.2)
    disk(p,(0,-68),5.8,5.2,metal((-2,-71),8,('#d5dedd','#626f81','#222739')),dark)
    panel(p,QColor('#758292'),(-3,-72),(0,-77),(3,-72),edge=dark)
    for x,y,r in ((-18,-54,4),(-12,-56,3),(13,-53,3),(-12,-27,2),(15,-7,4),(11,-9,2)):
        disk(p,(x,y),r,r*.52,metal((x-1,y-1),r+1,('#bec465','#728139','#344427')))
    for x,y in ((-14,-35),(12,-44),(4,-20),(-6,-16),(-14,-5),(8,-6),(7,-56)):
        disk(p,(x,y),.87,.58,QColor('#66332c37'))
        line(p,x+2,y-1,x+3,y-1,'#68e4eef3',.76)


def _prop(render):
    """Supersample a small prop once, so moving pieces can reuse their painted material."""
    image = QImage(256,384,QImage.Format_ARGB32_Premultiplied)
    image.fill(Qt.transparent)
    with QPainter(image) as p:
        p.setRenderHint(QPainter.Antialiasing)
        p.scale(4,4)
        p.translate(32,96)
        render(p)
    return image


_PROP_BOX = QRectF(-32,-96,64,96)
_CUTS = ((-48,60,'#66ffac'),(-6,79,'#b6f8ff'),(49,48,'#ffce4c'))


@lru_cache(maxsize=1)
def _lantern():
    image = _prop(_stone)
    shards = []
    for i in range(6):
        # Intersect three lines through the illuminated opening, not a pre-cracked sprite.
        a = (_CUTS[i%3][0]+180*(i//3))*pi/180
        b = (_CUTS[(i+1)%3][0]+180*((i+1)//3))*pi/180
        mask = QPainterPath(QPointF(0,-37))
        mask.lineTo(64*cos(a),-37+64*sin(a))
        mask.lineTo(64*cos(b),-37+64*sin(b))
        mask.closeSubpath()
        fragment = QImage(image.size(),image.format())
        fragment.fill(Qt.transparent)
        with QPainter(fragment) as p:
            p.scale(4,4)
            p.translate(32,96)
            p.setClipPath(mask)
            p.drawImage(_PROP_BOX,image)
        # Find the floor contact from the actual occupied pixels in the resting pose.
        turns = (62,-34,-11,64,-32,-100)
        rotation = turns[i]*pi/180
        center = mask.boundingRect().intersected(QRectF(-24,-76,48,76)).center()
        alpha = bytes(fragment.constBits())[3::4]
        contact = -96
        for row in range(384):
            strip = alpha[row*256:row*256+256]
            if not strip.strip(b'\0'):
                continue
            column = len(strip.rstrip(b'\0')) if rotation>0 else 256-len(strip.lstrip(b'\0'))
            x,y = column/4-32-center.x(),row/4-96-center.y()
            contact = max(contact,center.y()+x*sin(rotation)+y*cos(rotation))
        shards.append((fragment,center,turns[i],-contact))
    return image,shards


def _break(p,age,shards):
    # Each shard tips away from the opening, then falls and settles at a different angle.
    for i,(fragment,center,angle,distance) in enumerate(shards):
        u = clamp(age/(.58+.11*sin(i*4)))
        turn = angle*smooth(u)
        dx = (19,8,-4,-21,-46,-25)[i]*(1-(1-u)**2)
        fall = distance*u*u - 34*u*(1-u)
        bounce = clamp((age-(.58+.11*sin(i*4)))/.21)
        p.save()
        p.translate(dx,fall-3.7*sin(pi*bounce))
        p.translate(center)
        p.rotate(turn)
        p.translate(-center)
        p.drawImage(_PROP_BOX,fragment)
        p.restore()


def _crosscut(p,t,behind,x):
    if behind:
        p.save()
        p.translate(74,0)
        p.setOpacity(p.opacity()*smooth((t+1.7)/.34)*(1-smooth((t-1.28)/.70)))
        disk(p,(0,-1),26,2.1,QColor('#5220222d'))
        image,shards = _lantern()
        if t<.27:
            p.drawImage(_PROP_BOX,image)
            flare(p,0,-40,14,'#ffd454',.17+.07*sin(t*9))
            if t>=0:
                p.translate(0,-37)
                for a,_,color in _CUTS:
                    p.save()
                    p.rotate(a)
                    line(p,-19,0,19,0,color,1.1)
                    p.restore()
        else:
            _break(p,t-.27,shards)
        p.restore()
        _dash(p,t,x,'#93a7ffee')
    else:
        p.save()
        p.translate(74,-37)
        for i,(angle,span,tint) in enumerate(_CUTS):
            _cut(p,t-i*.044,angle,span,tint)
        p.restore()
        _dust(p,59,t-.78,1.07)
        _dust(p,87,t-.88,.67)


def _cane(p,h):
    bark = _gradient((-5,0),(5,0),'#265d41','#9aba46','#c8dc69','#509744','#205632')
    tile(p,-4.9,-h,9.8,h-6,1,'#315236')
    p.fillRect(QRectF(-4.5,-h,9,h-6),bark)
    for y in range(-16,-h+3,-17):
        tile(p,-5.35,y,10.7,2.35,.91,'#518442','#1a482d')
        line(p,-4.1,y,-.2,y,'#daf487',.88)
    disk(p,(0,-h),4.7,1.58,QColor('#ecf3a8'),'#164637')
    disk(p,(0,-h),3,.8,QColor('#6d883e'))


def _bamboo(p,t):
    # The three ends share one continuous diagonal while standing.
    for i,(offset,h) in enumerate(((-10,63),(0,83),(10,71))):
        joint = -43-.53*offset
        age = t-1.04-i*.077
        u = clamp(age/.65)
        p.save()
        p.translate(offset,0)
        for top in (False,True):
            p.save()
            if top and u>0:
                dx = -(29+14*(2-i))*(1-(1-u)**2)
                dy = (-joint-5-i*2)*u*u-52*u*(1-u)
                dy -= 4*sin(pi*clamp((age-.65)/.17))
                p.translate(dx,dy+joint)
                p.rotate(-90*smooth(u))
                p.translate(0,-joint)
            edge = -h-7 if top else 0
            cut = QPainterPath(QPointF(-7,joint+3.71))
            cut.lineTo(7,joint-3.71)
            cut.lineTo(20,edge)
            cut.lineTo(-20,edge)
            cut.closeSubpath()
            p.setClipPath(cut,Qt.IntersectClip)
            _cane(p,h)
            if top:
                for side in (-1,1):
                    _leaf(p,side*8,-h+6,side*(21+1.8*sin(7*t+i)),.95)
            p.restore()
        if t>0:
            p.translate(0,joint)
            p.rotate(-27.92)
            if u:
                disk(p,(0,0),5.7,1.57,QColor('#ffeda0'),'#4a772c')
                disk(p,(0,0),3.6,.86,QColor('#6e8232'))
            else:
                line(p,-5,0,5,0,'#18593e',1)
        p.restore()
    for j in range(3):
        tile(p,-16,-15+j*2.8,32,2.6,1.2,'#eeaf5e','#754423')
    tile(p,-22,-6,44,5,1,'#93502e','#40271c')
    line(p,-20,-5,20,-5,'#ffbe76',1.3)
    for x in (-17,17):
        disk(p,(x,-3.5),1.25,1.25,QColor('#e9b468'),'#473122')


def _drawcut(p,t,behind,x,tip):
    if behind:
        p.save()
        p.translate(78,0)
        p.setOpacity(p.opacity()*smooth((t+1.8)/.37)*(1-smooth((t-1.91)/.46)))
        _bamboo(p,t)
        p.restore()
        _dash(p,t,x,'#a5d2eaff')
        return
    if -.045 < t < .41:
        p.save()
        p.translate(78,-43)
        _cut(p,t,-27.92,84,'#83f6ff')
        p.restore()
    if .68<t<1.09:
        r = (t-.68)/.41
        _glint(p,64+28*r,-43+7.42-14.84*r,5*sin(r*pi))
    if tip and .95<t<1.18:
        _glint(p,*tip,7*sin(pi*(t-.95)/.23))
    for i in range(11):
        u = (t-1.07-i*.024)/(1.01+.075*cos(i))
        if 0<u<1:
            _leaf(p,78-lerp(-15,85,u)*(.62+.57*sin(17*i))+8*sin(i+u*12),
                  -69-19*sin(i*9)-21*sin(pi*u)+62*u*u, i*54+u*341,
                  (.65+.27*cos(i))*sin(pi*u)**.5)
    _dust(p,35,t-1.68,.94)


def _rock(p, x, y, r, angle):
    p.save()
    p.translate(x,y)
    p.rotate(angle)
    p.scale(r,r)
    panel(p,QColor('#39455e'),(-1,-.35),(.38,-1),(1,.3),(.23,.9),(-.86,.58),
          edge='#162c40',width=.22)
    panel(p,QColor('#b7d1c6'),(-1,-.35),(.38,-1),(.55,-.45),(-.35,.17),edge=None)
    p.restore()


def _wind(p,t,phase,behind):
    """Sample a climbing helix, splitting its wind ribbons at depth crossings."""
    sweep = 6.8*pi
    start = phase+10*t
    a = 0.
    while a < sweep:
        # The ends of each half-turn meet edge-on. Only the back half passes behind.
        b = min(sweep,a+pi-(a+start)%pi)
        if b<=a+.001:
            a+=.001
            continue
        if (sin(start+(a+b)*.5)<0)==behind:
            inner,outer = [],[]
            gloss = []
            for j in range(17):
                q = lerp(a,b,j/16)
                h = q/sweep
                depth = sin(start+q)
                r = (19+64*h**2.1)*(1+.049*sin(q+phase))
                x = r*cos(start+q)+12*h*sin(4*t+5*h)+7*sin(q*.36)
                y = -8-149*h+.18*r*depth+x*.085
                w = (1.4+9*h)*sin(h*pi)**.48*(abs(depth)**.45)
                if phase:
                    w *= .21
                inner.append((x,y+w))
                outer.append((x,y-w))
                gloss.append((x,y-w*.59))
            g = _gradient((-r,0),(r,0),'#cae2ffdb','#863ae8c4',
                          '#4c8dfcdd' if not behind else '#9239b5b1','#abafffe9')
            panel(p,g,*inner,*reversed(outer),edge=None)
            panel(p,QColor('#d3defff3'),*gloss,*reversed(outer),edge='#77dcfff3',width=.58)
        a=b


def _vortex(p,t,behind,x,y,tip):
    rise = smooth((t+.33)/.65)
    power = rise*(1-smooth((t-1.08)/.85))
    if behind and power:
        flare(p,x,-77,72,'#40ffb8',.44*power)
    if power>.002:
        p.save()
        p.setOpacity(p.opacity()*power)
        p.translate(x,-13*smooth((t-1.23)/.6))
        p.scale(.5+.5*rise,.13+.87*rise)
        if behind:
            panel(p,_gradient((0,-4),(0,-162),'#202affcc','#8041ebc4','#3429a799','#0057f8e0'),
                  (-4,-4),(-34,-67,-11,-110,-74,-159),(6,-154,78,-156),
                  (7,-97,38,-35,4,-4),edge=None)
        _wind(p,t,0,behind)
        _wind(p,t,2.45,behind)
        p.restore()
    if behind:
        _dust(p,x,t+.1,1.32)
        _dust(p,x,t-1.25,1.15)
    # Leaves are light enough to swirl before the stones begin to lift.
    for i in range(28):
        leaf = i%3!=0
        start = -.47-.97*sin(i*17)**2 if leaf else -.08
        u = (t-start)/((2.08+.21*cos(i*17))-start)
        if not 0<u<1:
            continue
        h = sin(pi*u)**2
        angle = i*2.4+u*4+14*smooth((t+.51)/2.75)
        if (sin(angle)<0)!=behind:
            continue
        r = 26+49*sin(i*75)**2+13*h
        px = x+cos(angle)*r
        py = -7-h*(39+106*sin(i*12)**2)+sin(angle)*r*h*.17
        size = smooth(u*7)*(1-smooth((u-.78)/.22))*(.86+.26*cos(i))
        if leaf:
            _leaf(p,px,py,angle*61,size)
        else:
            _rock(p,px,py,3.8*size,angle*42)
    if not behind and tip and power:
        _glint(p,*tip,power*4.4,'#81ffdf')


def _lightning(p, x, y, ex, ey, curl):
    """A black core inside a bright green corona, with a taper to the fork."""
    p.save()
    p.translate(x,y)
    p.rotate(atan2(ey-y,ex-x)*180/pi)
    p.scale(hypot(ex-x,ey-y)/60,1)
    path = QPainterPath(QPointF(0,-1.3))
    for point in ((18,6+curl),(13,-3+curl),(35,3),(34,-4),(60,0),(37,-2),
                  (39,6),(19,1+curl),(26,11+curl),(0,1.3)):
        path.lineTo(*point)
    path.closeSubpath()
    for width,c in ((4.5,'#7731fa78'),(2.,'#65ffb0')):
        p.strokePath(path,QPen(QColor(c),width,Qt.SolidLine,Qt.RoundCap,Qt.RoundJoin))
    p.fillPath(path,QColor('#090b20'))
    p.restore()


def _blade(p,t,base,tip,power,behind):
    """Flames have an inner hot edge and a turbulent outer edge swept toward the point."""
    dx,dy = tip[0]-base[0],tip[1]-base[1]
    length = hypot(dx,dy)
    if length<12 or power<=.01:
        return
    p.save()
    p.translate(*base)
    p.rotate(atan2(dy,dx)*180/pi)
    if dx<0:
        p.scale(1,-1)
    p.setOpacity(p.opacity()*power)
    if behind:
        line(p,length*.38,0,length,0,'#6220ff61',10)
        flare(p,length,0,17,'#2bff62',.72)
        for i in range(6):
            u = (t*1.83+i*.169)%1
            tx = length*(.29+.69*u)
            size = (6+10*sin(u*pi))*(.8+.2*sin(11*t+i))*power
            p.save()
            p.translate(tx,0)
            p.scale(size/10,size/10)
            bend = 2.5*cos(16*t+i)
            panel(p,_gradient((0,1),(0,-13),'#47ffbf','#1eff5a','#0ec970','#0017ff56'),
                  (-6,1),(-5,-9,2,-4,2+bend,-11),(3,-9,4,-8),
                  (7+bend,-13,6+bend,-13,10+bend,-15),
                  (6,-6,10,-6,5,1),edge=None)
            panel(p,QColor('#caff92'),(-4,1),(1,-6,3,-3,4,-8),
                  (5,-3,5,-1,3,1),edge=None)
            p.restore()
    else:
        panel(p,QColor('#c0edffd7'),(length*.17,0),(length*.9,-1.1),
              (length+4,0),(length*.93,.7),edge=None)
        _glint(p,length,0,3.8+1.4*sin(t*14),'#aaff60')
    p.restore()


def _projectile(p,t):
    """A vertical crescent peels off the three blades and breaks into cinders."""
    if not 0<t<2.58:
        return
    u = clamp(t/1.57)
    growth = .32+.68*smooth(u*2.9)
    head = 87+112*(1-(1-u)**1.52)
    center = min(-39-37*smooth(u*1.8),-74*growth-2)
    if u<1:
        p.save()
        p.translate(head,center)
        p.scale(growth,growth)
        p.setOpacity(p.opacity()*smooth(t/.081)*(1-smooth((u-.69)/.31)))
        flare(p,-24,0,72,'#15f59e',.68)
        # These veils are deliberately asymmetric. The leading edge stays white-hot.
        for i in range(3):
            p.save()
            s = 1-i*.16
            p.translate(-i*16,0)
            p.scale(s,s)
            p.setOpacity(p.opacity()*(1-.32*i))
            k = 7*sin(8*t+i*2)
            color = _gradient((-85,0),(0,0),'#0024db95','#791ffe55','#e010af71','#82ffbf')
            panel(p,color,(-83,-91),(15,-64,37,36,-64,73),
                  (-15,43,-14,36,-11,23),(-32,33,-40,28+k),(-15,14,-16,1),
                  (-60,6+k),(-14,-8,-24,-26),(-48,-21+k,-57,-38),
                  (-35,-31,-34,-64,-83,-91),edge=None)
            panel(p,QColor('#b4ffce'),(-83,-91),(15,-64,37,36,-64,73),
                  (24,34,11,-59,-83,-91),edge=None)
            p.restore()
        _lightning(p,-15,-10,-65,-49,6*sin(t*9))
        _lightning(p,-11,9,-70,20,-6*cos(t*11))
        p.restore()
    # Embers lag behind, lifting away as the wave dissipates.
    for i in range(23):
        age = (t-i*.052)/1.33
        if not 0<age<1:
            continue
        spark = 1-(1-age)**2
        x = head-6-63*sin(i*7.6)**2*(1-.62*spark)+12*cos(i)
        y = center+growth*(54*sin(i*10.67)-39*age)
        p.save()
        p.translate(x,y)
        p.rotate(i*13+130*age)
        p.setOpacity(p.opacity()*sin(pi*age))
        panel(p,QColor('#66ff93'),(-7,0),(2,-2),(5,0),(0,2),edge=None)
        line(p,-3,0,2,0,'#fbffd3',1.1)
        p.restore()


# Per-pose blade registrations in foot-relative space. The primary point comes from
# the pack, the two secondary swords and the three guards follow that same pose.
# Each row: primary tip, primary guard, off hand, mouth blade.
_BLADES = (
    ((44,-4), (21,-25), ((-21,-25),(-45,-4)), ((0,-53),(-30,-53))),
    ((46,-76),(27,-43), ((-27,-43),(-46,-76)), ((0,-52),(-29,-52))),
    ((29,-53),(7,-35), ((-8,-35),(-38,-63)), ((0,-45),(-31,-48))),
    ((-56,-35),(-18,-47), ((-10,-34),(-42,-24)), ((21,-40),(-1,-40))),
    ((74,-39),(34,-38), ((-21,-55),(4,-80)), ((3,-40),(-35,-40))),
)


def _inferno(p,t,behind,x,y,tip):
    power = smooth((t+2.08)/1.55)*(1-smooth((t-.11)/.75))
    if behind and power:
        flare(p,x,y-52,51,'#13ee72',.63*power)
        for i in range(14):
            a = i*pi/13
            u = (i*.24+t*.73)%1
            r = 32+63*(1-u)
            px,py = x+r*cos(a),y-33-r*sin(a)
            disk(p,(px,py),1.24*power,1.74*power,QColor('#aa97ff80'))
        if -.93<t<.58:
            p.save()
            p.setOpacity(p.opacity()*smooth((t+.93)/.68)*(1-smooth(t/.58)))
            _lightning(p,x-13,-46,x-89,-99,7*cos(t*12))
            _lightning(p,x-4,-63,x-10,-141,6*sin(t*11))
            _lightning(p,x+6,-32,x+94,-76,4*sin(t*15))
            p.restore()
    if 1.6<t<2.25:
        power = .37*sin((t-1.6)*pi/.65)
    if power and tip:
        tx,ty = tip[0]-x,tip[1]-y
        for (px,py),guard,left,mouth in _BLADES:
            if hypot(tx-px,ty-py)>8:
                continue
            p.save()
            p.translate(x,y)
            for i,(base,point) in enumerate((left,mouth,(guard,(tx,ty)))):
                _blade(p,t+i*.24,base,point,power,behind)
            p.restore()
            break
    if behind:
        _projectile(p,t)
        _dust(p,28,t,.95)


def draw(p, kind, t, behind, x, y, tip):
    """All positions are logical pixels in the same coordinate space as the moving actor."""
    p.save()
    try:
        p.setClipRect(QRectF(-105,-190,321,194),Qt.IntersectClip)
        p.setRenderHint(QPainter.Antialiasing)
        p.setRenderHint(QPainter.SmoothPixmapTransform)
        if kind=='crosscut' and -1.7<t<2.:
            _crosscut(p,t,behind,x)
        elif kind=='drawcut' and -1.8<t<2.4:
            _drawcut(p,t,behind,x,tip)
        elif kind=='vortex' and -1.7<t<2.5:
            _vortex(p,t,behind,x,y,tip)
        elif kind=='inferno' and -2.2<t<2.7:
            _inferno(p,t,behind,x,y,tip)
    finally:
        p.restore()
