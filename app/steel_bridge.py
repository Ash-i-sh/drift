"""One continuous, screen-space bridge shared by both display windows."""
from math import ceil, cos, pi, sin

from PySide6.QtCore import QRectF
from PySide6.QtGui import QColor

import supple
from motion import clamp, lerp
from sprite_adventures import arc, ramp
from sprite_crossing import edge_position as position, seam as _seam
from suit_fx import burst, flare, line, tile
from suit_views import disk, panel


_INK = '#20293a'
_BRASS = '#ffbb50'
_CYAN = '#8cf7ff'
_RISE = 33.
_RUN = 84.


def _target(s):
    return _seam(s)+106 if s.remote else 154.


def bounds(s):
    # Keep the dirty region to the deck plus the height of the flight path.
    extent = _target(s)+70
    left = -65 if s.side>0 else -extent
    return QRectF(s.x+left*s.k, s.y-191*s.k, (65+extent)*s.k, 195*s.k)


def step(s,t):
    depart = clamp((t-.8)/.46)
    back = clamp((t-2.75)/.50)
    walking = min(clamp(t/.8),clamp((4.05-t)/.8))
    flight = arc(depart,0,1)+arc(back,0,1)
    travel = ramp(depart,0,1)-ramp(back,0,1)
    x = _RUN*walking+(_target(s)-_RUN)*travel
    y = -_RISE*walking-min(62,s.roof*.72)*flight
    # The same frame straddles the bezel. Mask only when the entire body has
    # flown off the home display, leaving the guest to draw the other half.
    s.hero.hidden = s.original[2] or (s.remote and x > _seam(s)+52)
    s.hero.face = s.side * (-1 if 2.64<=t<4.26 else 1)
    tilt = 16*sin(2*pi*back)-16*sin(2*pi*depart)
    return x,y,tilt,1.


def _weld(p,s,t):
    tip = s.point()
    if not tip:return
    x,y = tip
    target = 18+21*ramp(t,-1.55,-.44)
    end = -target*_RISE/_RUN
    strength = ramp(t,-1.60,-1.46)*(1-ramp(t,-.50,-.32))
    p.save()
    p.setOpacity(p.opacity()*strength)
    for color,width in (('#009df5',3.),('#edfcff',1.1)):
        line(p,x,y,target,end,color,width)
    flare(p,target,end,13+4*sin(t*51),'#00aeff',.97)
    disk(p,(target,end),2,2,QColor('#fffbd7'))
    for i in range(11):
        a = (3.3*t+i*.618)%1
        vx,vy = 14+17*sin(i*2.4),-39-23*cos(i*2.4)
        x1,y1 = target+vx*a,end+vy*a+49*a*a
        line(p,x1,y1,x1-.09*vx,y1-.09*(vy+98*a),_BRASS if i%2 else '#ffefac',1.1)
    p.restore()


def _plank(p,x,y,w,fall,idx,t):
    p.save()
    p.translate(x+w/2,y*fall)
    p.rotate((-1)**idx*39*(1-fall))
    p.scale(fall,fall)
    p.translate(-w/2,0)
    # Fold out the diagonal struts, then seat the timber and brass fastener.
    beam='#315070'
    if y < -8:
        for col,width in ((_INK,4.1),('#6196a5',2.4)):
            line(p,0,1,0,-y-2,col,width)
            line(p,0,-y-2,w,1,col,width)
        line(p,0,-y-2,w,-y-2,_INK,3.8)
        line(p,0,-y-2,w,-y-2,beam,1.7)
    tile(p,0,-2,w,6,1.2,'#984728',_INK)
    tile(p,.4,-2,w-.8,2.6,.7,'#eca45a' if idx%2 else '#ffc474')
    line(p,2,-1,w-3,-1,'#ffe3a2',.6)
    disk(p,(1.2,1),1.5,1.5,QColor(_BRASS),_INK)
    if idx%3==1 and y<-10:
        a = (sin(7*t-idx*.7)+1)*.5
        flare(p,1.2,1,6,_CYAN,a)
        disk(p,(1.2,1),1,1,QColor(_CYAN))
    p.restore()


def _deck(p,s,t,remote=False):
    # Both windows draw from the same array of distances. The local and
    # remote portions grow together, even with different display resolutions.
    end = _target(s)+43
    spans = 6+min(44,ceil((end-_RUN)/16))
    seam = _seam(s)
    for i in range(spans):
        u = i/(spans-1)
        f = ramp(t,-1.54+1.39*u,-1.21+1.39*u)*(1-ramp(t,4.25-.67*u,4.66-.67*u))
        if not f:continue
        w = _RUN/6 if i<6 else (end-_RUN)/(spans-6)
        x = i*w if i<6 else _RUN+(i-6)*w
        if (remote and x+w+15<seam) or (not remote and x-15>seam):continue
        y = -min(1,(x+w*.5)/_RUN)*_RISE
        _plank(p,x,y,w,f,i,t)
    # Little red pennant on the landing platform.
    f = ramp(t,.24,.56)*(1-ramp(t,3.26,3.67))
    if f:
        x = end-3
        y = -_RISE-59*f
        line(p,x,-_RISE,x,y,_INK,2.4)
        line(p,x,-_RISE,x,y,'#fff7ba',1.15)
        disk(p,(x,y-1),2,2,QColor(_BRASS),_INK)
        lift = sin(13*t)*2
        panel(p,'#e43e47',(x,y+2),(x+13,y+3+lift),(x+11,y+8+lift),
              (x+13,y+14+lift),(x,y+13),edge=_INK)
        line(p,x+3,y+5,x+7,y+6+lift*.3,'#fffeea',1.7)


def _exhaust(p,s,t):
    pulse = arc(t,.8,1.26)+arc(t,2.75,3.25)
    if not pulse:return
    point = s.point('carry')
    if not point:return
    x,y = point
    p.save()
    p.translate(x,y)
    p.rotate(s.hero.tilt.v*s.side)
    p.scale(s.hero.face*s.side,1)
    length = (31+6*sin(66*t))*pulse**.55
    flare(p,0,0,14,'#1adfff',pulse)
    panel(p,'#09a6e4',(1,-4),(-length*.3,-4,-length,0),(-length*.3,4,1,4),edge=None)
    panel(p,'#fcffff',(2,-2),(-length*.83,0),(2,2),edge=None)
    for i in range(6):
        a = (6*t+.618*i)%1
        line(p,-length*a,6*cos(i)*a,-length*(a+.11),6*cos(i)*(a+.11),_CYAN,.85)
    p.restore()


def draw(p,s,t,behind,remote=False):
    if behind:
        _deck(p,s,t,remote)
        _exhaust(p,s,t)
    else:
        if -1.60<t<-.32:
            _weld(p,s,t)
        burst(p,_RUN,-_RISE,t-.8,_BRASS,25,12,.32)
        burst(p,_target(s),-_RISE,t-1.26,_CYAN,27,12,.34)
        burst(p,_target(s),-_RISE,t-2.75,_BRASS,25,12,.32)
        burst(p,_RUN,-_RISE,t-3.25,_CYAN,27,12,.34)


def guest(p,s,t):
    """Continue the same deck, pilot, and exhaust immediately over the seam."""
    p.translate(-_seam(s),0)
    draw(p,s,t,True,True)
    b = s.hero
    if b.clip_frame and s.dx+60 >= _seam(s):
        p.save()
        p.translate(s.dx,s.dy-b.foot*3.1)
        p.rotate(b.tilt.v*s.side)
        p.scale(3.1*b.face*s.side,3.1)
        supple.draw(b,p,b.clip_frame) if supple.on(b) else s.parts.draw(p,b.clip_frame)
        p.restore()
    draw(p,s,t,False,True)
