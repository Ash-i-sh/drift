"""Brook's solo routines. All paths are sampled relative to the clip cue."""
from math import cos, pi, sin

from PySide6.QtGui import QColor

from motion import lerp
from sprite_adventures import ramp, arc
from suit_fx import burst, flare, line, ring, tile
from suit_views import disk, metal, panel
from treasure_fx import _gleam, _wash


def _soul(p,s,t):
    if not 0<t<3.63:return
    origin=s.point() or (0,-36)
    def flight(t):
        u=ramp(t,0,.64)*(1-ramp(t,3,3.61))
        return (lerp(origin[0],44+84*sin(2.23*t-1.83),u),
                lerp(origin[1],-101+35*cos(4*t),u),u)
    x,y,a=flight(t)
    for i in range(12,0,-1):
        xx,yy,u=flight(t-i*.022)
        r=(13-i)*.9*u
        disk(p,(xx,yy),r,r,QColor('#3487ffd8'))
    s.ghost(p,x,y,t,a,1 if cos(2.23*t-1.83)>0 else -1,12*sin(6*t),
            65 if t<.74 else 69 if t<1.32 else 71 if t<2.32 else 70 if t<3 else 66)
    burst(p,*origin,t-.13,'#86ffca',25)


def _ice(p,x,y,r,tilt):
    p.save()
    p.translate(x,y)
    p.rotate(tilt)
    panel(p,_wash(-r,r,('#f5feff','#c094faff','#b6247bb7')),(0,-r),(.24*r,-.32*r),
          (.13*r,0),(-.15*r,0),(-.25*r,-.47*r),edge='#d9fcff')
    panel(p,QColor('#942585cc'),(0,-r),(.24*r,-.32*r),(.13*r,0),(0,-.38*r),edge=None)
    line(p,0,-.38*r,-.15*r,0,'#effdff',.65)
    p.restore()


def _freeze(p,s,t,behind):
    x=133-13*ramp(t,-1.6,.56)
    y=-39-6*sin(t*6)*(1-ramp(t,.3,.68))
    if behind and t<2.36:
        # A clockwork training target folds its wings as the ice sets.
        p.setOpacity(p.opacity()*ramp(t,-2.2,-1.54))
        for d in (-1,1):
            h=12+9*sin(18*t)*(1-ramp(t,.3,.64))
            panel(p,QColor('#fff1b3'),(x+11*d,y),(x+34*d,y-h),
                  (x+27*d,y+7,x+13*d,y+6),edge='#ad6639')
            for i in range(2):line(p,x+d*(28-3*i),y+1+3*i,x+17*d,y+3*i,'#b57639')
        disk(p,(x,y),16,16,metal((x-5,y-7),26,('#fffad5','#f6be4b','#9a402b')),'#813527')
        for r,c in ((12,'#d5444b'),(8,'#ffecda'),(4,'#c72a3d')):
            disk(p,(x,y),r,r,QColor(c))
    if behind:return
    if .1<t<1.33:
        a,b=s.point() or (80,-42)
        u=ramp(t,.1,.47)
        for i in range(4):
            line(p,a,b,lerp(a,x,u),lerp(b,y,u)+sin(17*t+i)*3,'#88acfaff',3)
        flare(p,a,b,12,'#91efff')
    if .31<t<2.36:
        for i in range(-2,3):
            r=(37-abs(i)*6)*ramp(t,.31+.06*abs(i),.77+.05*abs(i))
            if r>1:_ice(p,x+i*4,y+20,r,i*16)
    if 2.16<t<2.47:
        a,b=s.point() or (64,-8)
        line(p,a,b,x+44,y-21,'#cafaff',2)
    burst(p,x,y,t-2.32,'#aaedff',59,25)
    for i in range(11):
        a=t-2.36
        if 0<a<.84:
            _ice(p,x+sin(i*37)*59*a,y-28*arc(a,0,.66)+39*a*a+sin(i)*14*a,
                 10*(1-a/.84),i*75+t*320)


def _bamboo(p,s,t,behind):
    u=ramp(t,1.81,2.84)
    if behind:
        p.setOpacity(p.opacity()*ramp(t,-2,-1.4)*(1-ramp(t,3.16,4.23)))
        for i in range(4):
            p.save()
            p.translate(76+u*i*16,-1-i*21*(1-u))
            p.rotate(u*i*29)
            tile(p,-6,-21,12,21,1,'#78ac56','#344432')
            line(p,-3,-20,-3,-2,'#c7e580',1.3)
            tile(p,-7,-19,14,3,1,'#bfe373','#445634')
            if i==3:
                for d in (-1,1):
                    panel(p,QColor('#b6d954'),(0,-18),(13*d,-36,23*d,-31),
                          (13*d,-20,0,-18),edge='#435631')
            p.restore()
        disk(p,(76,-22),6,1.6,QColor('#ffe49b'))
    else:
        if 0<t<.65:
            for j in range(11):
                x=s.dx-15
                line(p,x,-21-j*3,x-50*arc(t,0,.65),-18-j*3,'#85c6ffff',1.1)
        if 1.68<t<2.02:
            line(p,32,-14,123,-62,'#ffffff',1.6)
            _gleam(p,74,-38,13*arc(t,1.68,2.02))
        for y in (-21,-42,-63):
            burst(p,76,y,t-1.78,'#c6ee7a',22,9,.46)


def _skate(p,s,t,behind):
    if behind:
        span=154*ramp(t,-.55,1.54)
        p.setOpacity(p.opacity()*ramp(t,-1,-.4)*(1-ramp(t,4,4.88)))
        tile(p,-19,-3,38+span,5,2,'#c683dbfb','#e7feff')
        for j in range(int(span//8)):
            line(p,8*j,-1,8*j+3,-3,'#e7fffd',1)
    elif -.5<t<4.28:
        d=1 if t>2 else -1
        for j in range(9):
            a=(t*1.8+j/9)%1
            _gleam(p,s.dx+d*(11+j*4)*a,s.dy-2-arc(a,0,1)*(3+j),2.3*(1-a))
        burst(p,150,-4,t-2.53,'#8dfaff',32,19)


def _bones(p,s,t,behind):
    charging=s.kind=='rebuild'
    if behind:
        flare(p,0,-20,53,'#55f6c8',.62*arc(t,0,4.2))
        return
    if 0<t<3.69:
        for i,n in enumerate((57,59,58,57,59)):
            delay=.055*i
            a=t-delay
            lift=arc(a,0,.89)+.41*arc(a,.89,1.42)+.15*arc(a,1.42,1.8)
            x=(-1)**i*(44+13*i)*ramp(a,0,1.5)*(1-ramp(t,2.39+delay,3.45))
            y=-9-lift*(45+12*i)-42*arc(t,2.53+delay,3.48)
            z=ramp(a,0,.13)*(1-ramp(t,3.15,3.46))
            s.piece(p,n,x,y,23*z,720*ramp(a,0,1.42)+i*18+480*ramp(t,2.5,3.41),width=True)
        if charging:
            tile(p,-19,-100,38,18,4,'#263145','#dcfffb')
            tile(p,19,-95,3,8,1,'#ecfffa')
            for i in range(5):
                if t>.48*(i+1):
                    tile(p,-16+i*6.7,-97,5.3,12,1,'#77ffdc')
            if .4<t<3.5:
                for i in range(7):
                    def pos(j):
                        return (sin(j*173+int(t*18))*9*sin(j*pi/7),-81+7*j)
                    line(p,*pos(i),*pos(i+1),'#5aaaff',2.85)
                    line(p,*pos(i),*pos(i+1),'#edffff',1)
    burst(p,0,-13,t,'#ffe4ae',39,20)
    burst(p,0,-36,t-3.43,'#79ffec',56,24)


def _juggle(p,s,t):
    solo=s.kind=='yohoho'
    end=2.70 if solo else 3.56
    if not 0<=t<end:return
    ax,ay=s.point('grip') or (-19,-50)
    bx,by=s.point() or (19,-50)
    for i,pose in enumerate((52,) if solo else (52,57,58)):
        v=t/end
        n=v*(3 if solo else 5)+2*i/3
        u=n%1
        peak=(76-24*int(n)) if solo else (61-9*i)
        r=arc(u,0,1)
        x=lerp(ax,bx,u if int(n)%2==0 else 1-u)
        y=lerp(ay,by,u if int(n)%2==0 else 1-u)-peak*r
        if solo:
            x=lerp(0,x,ramp(v,0,.14))
        size=1 if not i else ramp(v,0,.17)*(1-ramp(v,.84,1))
        x=lerp(x,bx,ramp(v,.87,1))
        s.piece(p,pose,x,y,size*(31 if not i else 18),n*360)
        if i==0:_gleam(p,x-11,y-7,3*r)


def _hair(p,s,t):
    if -.6<t<.81:
        for i in range(-3,4):
            _gleam(p,i*13,-85-14*cos(i),5*arc(t,-.6,.81))
    if .19<t<1.68:
        u=ramp(t,.19,.83)
        x=41*(1-u)
        y=-152+54*u
        for i in range(7):
            disk(p,(x+6*i-18,y+6*cos(7*i)),10,9,QColor('#8498bf'))
        for i in range(12):
            a=(t*2.7+i*.24)%1
            line(p,x-19+3*i,y+13+19*a,x-21+3*i,y+19+19*a,'#99edff',1.6)
        if 1.52<t<1.68:
            panel(p,QColor('#ffe47b'),(x-4,y),(x+8,y),(x,y+12),(x+6,y+12),
                  (x-8,y+31),(x-3,y+16),(x-9,y+16),edge='#fffabe')
    burst(p,0,-68,t-1.67,'#ffe467',54,24)
    if 1.67<t<2.8:
        for i in range(12):
            a=(t-1.67+i*.23)%1
            disk(p,(19*sin(i+3*a),-69-37*a),4*a,6*a,QColor('#88dedde9'))
    burst(p,0,-67,t-2.58,'#fffaba',35,17)


def _hook(p,s,t):
    if not -1.15<t<3.12:return
    x,y=s.target
    _,top=s.hook
    p.setOpacity(p.opacity()*ramp(t,-1.15,-.2)*(1-ramp(t,2.37,3.12)))
    panel(p,_wash(top,36,('#10131c','#323a48')),(x-25,top-3),
          (x-12,top,x-11,y+3,x,y+3),(x+11,y+3,x+12,top,x+25,top-3),edge=None)
    a,b=s.point() or (x,y)
    if .05<t<2.37:_gleam(p,a,b,3+2*sin(9*t))
    burst(p,x,y,t-2.37,'#ffe290',20)


def draw(p,s,t,behind):
    k=s.kind
    if k=='soulsolid':_freeze(p,s,t,behind)
    elif k=='humming':_bamboo(p,s,t,behind)
    elif k=='iceglide':_skate(p,s,t,behind)
    elif k in ('scatterbones','rebuild'):_bones(p,s,t,behind)
    elif k=='hookedcane' and behind:_hook(p,s,t)
    elif not behind:
        if k=='soulflight':_soul(p,s,t)
        elif k in ('yohoho','skulljuggle'):_juggle(p,s,t)
        elif k=='afropanic':_hair(p,s,t)
        elif k=='milkheal':
            if 0<=t<3.7:_gleam(p,*(s.point() or (19,-42)),4+2*cos(10*t))
            burst(p,0,-45,t-1.95,'#adffda',46,20)
            if 1.99<t<3.66:
                for i in range(5):
                    u=(t-1.99+i*.2)%1
                    x,y=37*cos(i*9),-12-u*66
                    line(p,x-3,y,x+3,y,'#80ffd6',2)
                    line(p,x,y-3,x,y+3,'#80ffd6',2)

