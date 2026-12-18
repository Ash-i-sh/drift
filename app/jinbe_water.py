"""Water drawn in the same local coordinates and time as the imported helmsman."""
from math import cos, sin, pi, tau
from PySide6.QtGui import QColor
from jinbe_crossing import _pool, _spray
from jinbe_friends import _breaker
from jinbe_crew import _bubble, _drop, _fish, _show, _target
from motion import clamp, lerp
from sprite_adventures import arc, ramp
from suit_fx import burst, flare, line, ring, tile
from suit_views import disk, panel
from treasure_fx import _gleam, _wash


FOAM='#dcffff'
SEA='#10d5ff'


def gather(p,s,t):
    """Cup a globe between the hands. Let the pose drive the water's origin."""
    if not -1.39<t<0:return
    x,y=s.point() or (18,-37)
    v=ramp(t,-1.39,-.22)
    y-=10*v
    _pool(p,12,t,1-ramp(t,-1.14,-.24),False)
    for j in range(11):
        a=(j/11-t*1.5)%1
        w=sin((j*7+t)*6.2)
        _drop(p,x+37*w*a,y+(-y)*a*a,(.7+sin(a*pi))*2*(1-v))
    _drop(p,x,y,10*v)
    _bubble(p,x,y,11*v,t)
    flare(p,x,y,17*v,SEA,.62)
    _gleam(p,x-5,y-5,3*v)


def _pulse(p,x,y,age,radius):
    """Foreshortened rings expand perpendicular to the strike."""
    if not 0<=age<.67:return
    p.save()
    p.translate(x+103*age,y)
    p.scale(.46,1)
    u=age/.67
    for i in range(3):
        a=clamp((u-.09*i)*1.23)
        if not 0<a<1:continue
        p.setOpacity(1-a*a)
        r=radius*(1-(1-a)**2)
        ring(p,0,0,r,SEA,6*(1-a))
        ring(p,0,0,r+1,FOAM,1.5,400*a+i*76,255)
        for j in range(9):
            b=j*tau/9+.36*i
            _drop(p,cos(b)*r*1.12,sin(b)*r*1.12,2*(1-a))
    p.restore()


def _karate(p,s,t,behind):
    if behind:
        _pool(p,s.dx,t,_show(t,-1.34,3.75),True)
        for at in (0,.69,1.65):
            _pulse(p,34+12*at,-46,t-at,45+9*at)
        return
    for at in (0,.69,1.65,2.18):
        if -.26<t-at<.29:
            x,y=s.point() or (s.dx+32,-44)
            flare(p,x,y,20,SEA,.85*arc(t,at-.26,at+.29))
            _gleam(p,x,y,9*arc(t,at,at+.19))
    _spray(p,55,t-2.18,1.35)
    _pool(p,51,t,_show(t,2.17,3.58),False)


def _breakwall(p,s,t,behind):
    if behind:
        # Three courses of tile. The first strike cracks them, the second
        # sends the top course up. Each fragment falls on its own parabola.
        if t>3.65:return
        p.setOpacity(p.opacity()*_show(t,-1.96,3.64))
        for j in range(5):
            for i in range(2):
                a=t-1.52-.09*(4-j)-.055*i
                u=clamp(a/(.92+.1*i))
                shake=arc(t,.11,.42)
                xx=103+i*16+shake*4+u*(24+11*j+19*i)
                yy=-8-j*14+(8+j*14)*u*u-arc(u,0,1)*(28+10*i)
                p.save()
                p.translate(xx,yy)
                p.rotate((j+1)*75*u*(-1 if i else 1))
                tile(p,-8,-7,16,14,1.7,'#b65c3e','#582f37')
                tile(p,-7,-6,14,9,1.2,'#ef9661')
                line(p,-6,-5,5,-5,'#ffdb86',1.4)
                if t>.13 and (j+i)%3:
                    line(p,0,-7,-3,0,'#552c32',1.8)
                    line(p,-3,0,4,6,'#552c32',1.2)
                p.restore()
        return
    for at in (0,1.43):
        _pulse(p,55+at*10,-44,t-at,39)
        burst(p,101,-46,t-at-.12,'#ffe283',41,18,.56)
        if -.38<t-at<.31:
            x,y=s.point() or (s.dx+35,-42)
            _bubble(p,x,y,15*arc(t,at-.38,at+.31),t)
    _spray(p,47,t-2.06)


def _shot(p,s,t,behind):
    if behind:
        for j,(x,y) in enumerate(((147,-52),(110,-125),(174,-91))):
            age=t-(0,.99,1.93)[j]
            if age<.38:
                p.save()
                p.setOpacity(p.opacity()*ramp(t,-1.84+j*.23,-1.46+j*.23))
                _target(p,x+7*sin(4*age-1.52),y,t)
                p.restore()
            if 0<=age<.38:
                # Do not attach the projectile to a moving hand after release.
                cx,cy=s.contact('frame-42') if s.parts.can('frame-42') else (34,-48)
                for i in range(6,-1,-1):
                    u=clamp((age-i*.017)/.38)
                    _drop(p,lerp(cx,x,u),lerp(cy,y,u)-17*arc(u,0,1),6-.78*i)
            burst(p,x,y,age-.38,'#ffce65',38,16)
    else:
        gather(p,s,t)
        for at in (.99,1.93):
            if at-.49<t<at:
                x,y=s.point() or (23,-47)
                _drop(p,x,y-5,ramp(t,at-.49,at)*7)
        for i in range(3):
            _gleam(p,18+(i-1)*19,-98+abs(i-1)*6,9*arc(t,2.62+i*.17,4.43))


def _throw(p,s,t,behind):
    if behind:
        _breaker(p,144,-3,1.16*_show(t,1.11,2.98,.52),t)
        return
    if -1.31<t<1.85:
        # Only the front of the current moves at full speed. The tail follows.
        route=((-1.35,10,-3),(-.88,-28,-24),(-.47,-22,-59),
               (0,4,-78),(.28,64,-127),(.6,124,-110),(1.06,136,-3))
        for i in range(35,-1,-1):
            age=t-.019*i
            u=clamp((age+1.35)/2.41)
            if not 0<u<1:continue
            for (a,x0,y0),(b,x1,y1) in zip(route,route[1:]):
                if a<=age<=b:
                    v=(age-a)/(b-a)
                    x=lerp(x0,x1,v)
                    y=lerp(y0,y1,v)-arc(v,0,1)*(8 if a>=0 else 1)
                    break
            r=(15-i*.38)*sin(u*pi)**.45
            _drop(p,x,y,r)
            if i%3==0:_drop(p,x+13*cos(i*5+t),y+16*sin(24*t+i),r*.36)
    _spray(p,136,t-1.06,1.45)
    _spray(p,150,t-2.45,.91)


def _guard(p,s,t,behind):
    v=_show(t,-.34,3.65,.49)
    if behind:
        _bubble(p,0,-44,54*v,t)
        for j,at in enumerate((.71,1.42,2.19)):
            if not at-.64<t<at+.73:continue
            u=(t-at)
            x=52+185*abs(u)
            y=-51+j*7-53*u*u-44*arc(u,0,.73)
            _fish(p,x,y,t,-1 if u<0 else 1,1.48)
            burst(p,53,-51+j*7,u,FOAM,23,10,.39)
    else:
        gather(p,s,t)
        if not v:return
        for j in range(2):
            ring(p,0,-44,(55+j*5)*v,FOAM if j else SEA,1.35,220*t+j*180,86)
        for i in range(12):
            a=t*3+i*2.4
            _drop(p,58*v*sin(a),-44+54*v*cos(a),1.75*v)


def _float(p,s,t,behind):
    if behind:
        _pool(p,0,t,_show(t,-1.83,4.32,.53),True)
        return
    v=_show(t,-1.1,4,.51)
    if not v:return
    _pool(p,0,t,v,False)
    for i in range(9):
        a=i*tau/9+1.29*t
        x=66*sin(a)
        y=-51+23*cos(a)+10*sin(a*3)
        if abs(x)<37 and cos(a)<0:continue
        _drop(p,x,y,(3.6+1.75*sin(a))*v)
    for i in range(3):
        u=(t*.46+i*.34)%1
        _bubble(p,-24-18*u,-75-u*51,7*u*v,t)


def _charge(p,s,t,behind):
    if behind:
        _breaker(p,-33,-2,.78*arc(t,0,3.6),t)
        _breaker(p,72,-2,.72*arc(t,.08,3.61),t)
        return
    gather(p,s,t)
    v=_show(t,-.28,4.31,.48)
    if not v:return
    p.setOpacity(p.opacity()*v)
    x,y=66,-128
    tile(p,x+27,y-6,6,12,2,FOAM)
    tile(p,x-26,y-13,54,26,5,'#183251',FOAM)
    for i in range(6):
        m=ramp(t,.43*i,.43*i+.42)
        if m:tile(p,x-23+i*8,y+10-20*m,7,20*m,1,'#49edbf')
    if 0<t<2.72:
        a,b=s.point() or (29,-48)
        for j in range(12):
            u=(j/12+t*1.4)%1
            _drop(p,lerp(a,x,u)+7*sin(6*u),lerp(b,y+14,u),2+sin(7*u))
    burst(p,x,y,t-2.69,'#83ffe7',42,21)


def _poolfish(p,s,t,behind):
    if behind:
        _pool(p,20,t,_show(t,-1.5,4.35),True)
        return
    gather(p,s,t)
    if 0<=t<3.58:
        x,y=s.point() or (20,-42)
        u=arc(t,0,3.58)
        x+=12+14*u
        y-=13+11*u
        _bubble(p,x,y,14+8*u,t)
        _fish(p,x,y,t,1 if t<1.8 else -1,.94)
    elif 3.58<=t<4.74:
        u=(t-3.58)/1.16
        _fish(p,18+114*u,-11-47*arc(u,0,1),t,1,.94*(1-u**5))
        _spray(p,11,t-3.59,.48)


def draw(p,s,t,behind):
    k=s.kind
    if k=='karate':_karate(p,s,t,behind)
    elif k=='brickfist':_breakwall(p,s,t,behind)
    elif k=='waterbullet':_shot(p,s,t,behind)
    elif k=='whirlthrow':_throw(p,s,t,behind)
    elif k=='waterguard':_guard(p,s,t,behind)
    elif k=='stillwater':_float(p,s,t,behind)
    elif k=='hightide':_charge(p,s,t,behind)
    elif k=='tidepool':_poolfish(p,s,t,behind)
    elif k=='surfbreak':
        if behind:
            for x in (0,139):
                _pool(p,x,t,_show(t,-1.42,4.52),True)
        else:
            for x,at in ((0,-.18),(139,1.13),(139,2.07),(0,3.45),(0,3.98)):
                _spray(p,x,t-at)
            for i in range(4):
                a=(i/4+2*t)%1
                _drop(p,s.dx+32*cos(i+t),-17*a,3*sin(pi*a)*_show(t,-.1,3.62))
    elif k=='currentride':
        if behind:
            _breaker(p,s.dx-7,0,.73*_show(t,-.77,4.39,.61),t)
        else:
            for at in (1.53,2.11,4.):
                _spray(p,s.dx,t-at,.76)
    elif k=='splashdown':
        if behind:
            _pool(p,94,t,_show(t,-1.4,3.81),True)
        else:
            _spray(p,0,t+.1,.74)
            _spray(p,94,t-1.25,2.)
            _spray(p,94,t-1.66,1.21)
            _pool(p,94,t,_show(t,1.25,4),False)

