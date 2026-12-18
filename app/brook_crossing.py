"""One soul visits a second display while Brook's skeleton stays home."""
from math import cos, pi, sin

from PySide6.QtCore import QRectF
from PySide6.QtGui import QColor

from sprite_adventures import arc, ramp
from sprite_crossing import edge_position as position, seam
from suit_fx import burst, flare, line, ring
from suit_views import disk


_MINT = '#71ffb6'
_GLOW = '#1ae7a2'


def step(s,t):
    # No horizontal motion of the body, even when the soul is off screen.
    tilt = -5*arc(t,-.51,.1) + 3*arc(t,3.66,4.11)
    return 0.,0.,tilt,1.


def bounds(s):
    # Restrict invalidation to the flight path and the hero.
    t = s.stage.clock-s.time
    reach = 76.
    if 0 < t < 3.84:
        reach += max(_flight(s,t)[0],_flight(s,t-.26)[0])
    return QRectF(s.x-(74 if s.side>0 else reach)*s.k, s.y-214*s.k,
                  (reach+74)*s.k, 218*s.k)


def _flight(s,t):
    """Follow the same arc on each side of the seam, including the wake."""
    rise = ramp(t,0,.39)*(1-ramp(t,3.43,3.82))
    travel = ramp(t,.35,1.49)-ramp(t,2.35,3.49)
    hover = ramp(t,1.28,1.57)*(1-ramp(t,2.26,2.56))
    angle = 2*pi*(t-1.49)/.86
    reach = seam(s)+127 if s.remote else 122.
    x = reach*travel + 16*rise*(1-travel) + 24*hover*sin(angle)
    y = -43 - rise*(58+6*sin(6*t)+36*arc(travel,0,1)) + 21*hover*cos(angle)
    return x,y


def _spirit(p,s,t,away=False):
    if not 0<t<3.82:
        return
    x,y = _flight(s,t)
    # When the ghost is fully across the seam, skip that display entirely.
    old = _flight(s,t-.26)
    if s.remote:
        edge = seam(s)
        if away and max(x,old[0])+65 < edge:
            return
        if not away and min(x,old[0])-65 > edge:
            return
    pop = arc(t,1.64,1.99)
    k = ramp(t,0,.27)*(1-ramp(t,3.57,3.82))
    p.save()
    p.setOpacity(k)
    for j in range(1,21):
        u = j/20
        at = max(0,t-.26*(1-u))
        tx,ty = _flight(s,at)
        # Curl into the plume under the ribcage and trail behind the flight.
        pt = tx, ty + k*(12*u + 6*sin(pi*u)*sin(12*u+10*t))
        line(p,*old,*pt,'#263deca6',15*u)
        line(p,*old,*pt,'#6dd3fff1',3.3*u)
        if j%3 == 2:
            disk(p,(pt[0]+7*cos(27*at),pt[1]+12*sin(38*at)),1.7*u,1.7*u,QColor(_MINT))
        old = pt
    flare(p,x,y,56,_GLOW,.76)
    p.restore()
    # He attempts a scare, startles himself, then beats a retreat.
    face = 1 if t<2.03 else -1
    pose = None
    if t < .38 or t > 3.49:
        pose = 65 if t < .18 or t > 3.66 else 66
    elif t < 1.46 or t > 2.34:
        pose = 69 if (t*2.8)%1 < .56 else 70
    elif 1.61 < t < 1.99:
        pose = 71
    elif 2.03 < t < 2.34:
        pose = 72
    s.ghost(p,x,y,t,size=k*(1+.21*pop),face=face,angle=8*sin(7*t),pose=pose)
    if 1.65<t<1.99:
        for j in range(3):
            a = -.85+.46*j
            r = 30+9*pop
            line(p,x+r*cos(a),y+r*sin(a),x+(r+10*pop)*cos(a),y+(r+10*pop)*sin(a),'#ffefaa',2.3*pop)
    burst(p,x,y,t-2.03,'#e3ffef',47,9,.25)


def guest(p,s,t):
    # The visiting window starts at the other end of the home display. Its
    # natural clip removes the left part of the wake as it crosses the edge.
    p.translate(-seam(s),0)
    _spirit(p,s,t,away=True)


def draw(p,s,t,behind):
    if behind:
        strength = ramp(t,-.62,-.02)*(1-ramp(t,3.79,4.2))
        if strength:
            p.save()
            p.setOpacity(.75*strength)
            flare(p,0,-36,54,_GLOW,.8)
            p.translate(0,-7.5)
            p.scale(1,.2)
            for radius,sign in ((29,1),(35,-1)):
                for a in (0,120,240):
                    ring(p,0,0,radius,_MINT,1.55,a+sign*115*t,91)
            p.restore()
        return
    glow = arc(t,-.22,.26) + arc(t,3.57,4.06)
    flare(p,0,-43,39*glow,_MINT,glow)
    burst(p,0,-43,t,'#dcfff4',42,13,.45)
    burst(p,0,-43,t-3.76,_MINT,44,13,.48)
    _spirit(p,s,t)
