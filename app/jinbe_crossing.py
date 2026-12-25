"""A pair of connected tide pools. The visitor shares the home stage's clock."""
from math import cos, pi, sin

from PySide6.QtCore import QRectF
from PySide6.QtGui import QColor, QPainter

import supple
from sprite_adventures import arc, ramp
from sprite_crossing import edge_position as position, seam
from suit_fx import flare, line, ring
from suit_views import disk, metal, panel
from treasure_fx import _wash


_FOAM = '#ddfeff'
_TIDE = '#5ee7fb'


def _shore(s):
    return seam(s)+119 if s.remote else 136.


def _swim(t):
    return ramp(t,.03,1.27)-ramp(t,2.42,3.60)


def step(s,t):
    # Submerge the actual sprite below the desktop edge. The fin covers the
    # distance while the same pose clock keeps running on both screens.
    x = _shore(s)*_swim(t)
    depth = (ramp(t,-.26,0)-ramp(t,1.32,1.53)
             +ramp(t,2.21,2.42)-ramp(t,3.60,3.87))
    up = arc(t,1.48,2.26)
    back = arc(t,3.84,4.27)
    launch = arc(t,-.52,-.18)
    y = 109*depth - 20*launch - min(66,s.roof*.8)*up - 26*back
    tilt = 21*launch - 19*sin(2*pi*(t-1.48)/.78)*up - 9*back
    s.hero.face = -s.side if 1.98<=t<4.26 else s.side
    s.hero.hidden = s.original[2] or (s.remote and x>seam(s)+55)
    return x,y,tilt,1.


def bounds(s):
    # Repaint just the moving wake on a wide desktop once the pools close.
    # Include the submerged body anchor, which can sit below the waterline.
    t = s.stage.clock-s.time
    a = 0. if t<.81 or t>2.95 else s.dx
    b = _shore(s) if .61<t<3.26 else s.dx
    left = a-79 if s.side>0 else -b-79
    return QRectF(s.x+left*s.k,s.y-183*s.k,(b-a+158)*s.k,299*s.k)


def _pool(p,x,t,k,behind):
    if k<.01:return
    p.save()
    p.translate(x,-4)
    p.scale(k,.16*k)
    p.setOpacity(p.opacity()*k)
    if behind:
        disk(p,(0,0),41,35,metal((-5,-2),47,('#051d50','#096497','#28becf','#d2ffff')),_TIDE)
        for j in range(5):
            ring(p,0,0,35-4*j,'#9093ffff',1.95,148*t+j*75,103)
    else:
        ring(p,0,0,41,_FOAM,2.75,181,178)
        for i in range(3):
            u=(i/3+t*1.45)%1
            ring(p,0,0,40+21*u,QColor(178,251,255,int(166*(1-u))),1.85,205,115)
    p.restore()


def _spray(p,x,age,power=1.):
    if not 0<=age<.67:return
    p.save()
    p.translate(x,-3)
    p.scale(power,power)
    for sign in (-1,1):
        p.save()
        p.scale(sign,1)
        # A curling crown peels outward; then each free bead follows its own arc.
        rise = arc(age,0,.42)
        if rise>.01:
            p.save()
            p.scale(.74+age,rise)
            panel(p,_wash(-44,46,('#eeffff','#76f6fd','#148bda','#2341aa')),
                  (5,1),(27,-8,15,-17,33,-27),(32,-18,34,-16,36,-16),
                  (41,-35,48,-39,55,-41),(42,-20,47,-9,54,1),
                  (42,-4,22,5,5,1),edge='#a6faff')
            panel(p,QColor('#d4fdff'),(24,-4),(40,-10,39,-23,49,-32),
                  (45,-25,46,-7,24,-4),edge=None)
            p.restore()
        for i in range(10):
            u=age/(.37+.29*((i*.39)%1))
            if u>=1:continue
            dx=10+i%3*9+(28+21*cos(i*15+sign))*u
            dy=-(14+35*(.5+.5*sin(i*31+sign)))*4*u*(1-u)
            r=(2.2+.85*sin(8*i))*(1-u*u)
            disk(p,(dx,dy),r,r*1.32,QColor(_TIDE),_FOAM)
            if i%2==0:disk(p,(dx-.4*r,dy-.45*r),.51*r,.51*r,QColor('white'))
        p.restore()
    p.restore()


def landing(p,x,y,k,strength,age):
    """A normal rope drop or throw has a short, speed-scaled wake."""
    p.save()
    p.translate(x,y)
    p.scale(k,k)
    p.setRenderHint(QPainter.Antialiasing)
    _pool(p,0,age,(1-ramp(age,.16,.66))*strength,False)
    _spray(p,0,age,.31+.62*strength)
    p.restore()


def _fin(p,x,t,power,sign):
    if power<=.01:return
    p.save()
    p.translate(x,-3)
    p.scale(sign*power,power)
    flare(p,0,-10,24,'#40ffff',.4)
    panel(p,_wash(-30,31,('#68caed','#286496','#102c55')),
          (-21,1),(-11,-8,-15,-23,-20,-30),(-2,-27,7,-14,10,0),
          edge='#b3f7ff')
    for i in range(5):
        disk(p,(-9+4*cos(i*2.45),-6-3*i),.93,.93,QColor('#a4d5e7'))
    for i in range(3):
        x1=-64+i*4
        y=-4+3*sin(10*t+i)
        line(p,x1,y,-4,y-1,'#9365eafe',2.)
    panel(p,_wash(-13,14,('#affbff','#168ce3')),
          (-32,1),(-11,-6,-8,3,7,-12),(7,-7,17,-9),(14,-5,22,0),
          edge=_FOAM)
    for i in range(12):
        u=(3.3*t+i*.29)%1
        r=1.95*(1-u)
        disk(p,(-5-48*u,-6-(10+8*sin(i))*4*u*(1-u)),r,r,QColor(_FOAM))
    p.restore()


def draw(p,s,t,behind):
    # The ripple disappears at the closed edge as a different one opens across it.
    start = ramp(t,-1.35,-.56)-ramp(t,.21,.81)+ramp(t,2.95,3.58)-ramp(t,4.29,4.84)
    end = ramp(t,.61,1.27)-ramp(t,2.60,3.26)
    target = _shore(s)
    _pool(p,0,t,start,behind)
    _pool(p,target,t,end,behind)
    if behind:return
    for at,x in ((-.18,0),(1.32,target),(2.25,target),(3.61,0)):
        _spray(p,x,t-at)
    strength = ramp(t,-.05,.17)-ramp(t,1.19,1.44)+ramp(t,2.34,2.54)-ramp(t,3.47,3.70)
    _fin(p,s.dx,t,strength,1 if t<2 else -1)


def guest(p,s,t):
    """Translate by the exact distance to the edge, even with mixed screen sizes."""
    edge = seam(s)
    p.translate(-edge,0)
    draw(p,s,t,True)
    b = s.hero
    if b.clip_frame and s.dx+65>=edge:
        p.save()
        p.translate(s.dx,s.dy-b.foot*3.1)
        p.rotate(b.tilt.v*s.side)
        p.scale(3.1*b.face*s.side,3.1)
        supple.draw(b,p,b.clip_frame) if supple.on(b) else s.parts.draw(p,b.clip_frame)
        p.restore()
    draw(p,s,t,False)
