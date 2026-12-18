"""Franky's workshop and guests. All positions share the clip's cue and deck coordinates."""
from math import cos, pi, sin, tau

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QPainter, QPainterPath, QPen

from crew_fx import _jump, _pose, _ramp, _sweat, _tug
from motion import clamp, lerp, settle
from navigator_guests import _walk
from star_fx import _gear
from suit_fx import burst, flare, line, ring, tile
from suit_views import disk, metal, panel
from treasure_fx import _box, _gleam, _wash


_INK='#211d35'
_AQUA='#76faff'
_GOLD='#ffd468'
_PEARL='#fff7d8'
_BRASS=('#fff9b3','#ffba44','#aa4e23','#ffd965')
_STEEL=('#fffaff','#76a6cb','#293859','#4672a0')


def _show(t,a,b,d=.28):
    return _ramp(t,a,a+d)*(1-_ramp(t,b-d,b))


def _star(p,x,y,r,angle,fill=_GOLD,edge=_INK):
    if r<.1:return
    a=angle-pi/2
    nodes=[]
    for i in range(10):
        length=r*(.48 if i%2 else 1.)
        nodes.append((x+length*cos(a),y+length*sin(a)))
        a+=pi/5
    panel(p,fill,*nodes,edge=edge,width=min(1,r*.16))


def _bot(p,x,y,t):
    """A pocket-sized helper can play an absent visitor's part."""
    p.save()
    p.translate(x,y-22+2.7*sin(8*t))
    flare(p,0,11,14,_AQUA,.8)
    for i in (-1,1):
        line(p,4*i,-7,8*i,-15,_INK,1.8)
        disk(p,(8*i,-15),2,2,QColor(_GOLD))
        disk(p,(13*i,0),3,6,QColor('#ab2c37'),_INK)
    _box(p,-12,-10,24,20,_wash(-10,20,_STEEL),6,_INK)
    tile(p,-10,-6,20,11,4,_INK)
    for i in (-1,1):
        disk(p,(4*i,-.5),1.5,2.9 if sin(5*t)<.98 else .6,QColor(_AQUA))
    p.restore()


def _soot(p,x,y,t):
    """Two charcoal streaks and a wisp that lifts away before the next pose."""
    a=_show(t,1.49,3.,.28)
    if not a:return
    p.save()
    p.setOpacity(a*p.opacity())
    for j in (-1,1):
        for i in range(3):
            disk(p,(x+j*(6.5+i),y+i),3+i,2,QColor(30,16,23,102-i*9))
    for i in range(6):
        u=(t*.83+i/6)%1
        disk(p,(x+9+3*cos(6*u),y-17-28*u),2+2*u,3+2*u,QColor(54,41,55,int(115*(1-u))))
    p.restore()


def _cannon(p,t):
    # Roll in two wheels, drop the brass barrel onto its axle, burn through the fuse.
    f=_ramp(t,-1.79,-1.04)
    if not f:return
    blast=t-.96
    p.save()
    p.translate(54+2*sin(60*t)*_show(t,.49,1.03,.05)+7*_jump(blast,0,.57),0)
    p.setOpacity(p.opacity()*f)
    tile(p,-19,-19,38,12*f,3,'#9b3646',_INK)
    line(p,-17,-16,17,-16,'#ff806d',2)
    ready=_ramp(t,-1.24,-.72)
    if ready:
        p.save()
        p.translate(0,-24-59*(1-ready*ready)-2*_jump(t,-.72,-.52))
        p.rotate(26*(1-ready)+26*_ramp(blast,0,.44))
        disk(p,(-13,0),10,10,metal((-15,-6),16,_STEEL),_INK)
        _box(p,-13,-10,35,20,_wash(-10,20,_STEEL),3,_INK)
        for x in (-13,13,20):
            _box(p,x-2,-11,5,22,_wash(-11,22,_BRASS),1.5,_INK)
        disk(p,(23,0),3.4,11,QColor('#ab542a'),_INK)
        disk(p,(23,0),2.5,8.3,QColor(_INK))
        _star(p,0,0,8,0,'#ec3941',_GOLD)
        p.restore()
    for sign in (-1,1):
        x=sign*(13+33*(1-f))
        disk(p,(x,-9),9,9,metal((x-3,-14),17,('#693c39','#211925')),_INK)
        _gear(p,x,-9,7,sign*(340*f+100*_jump(blast,0,.57)))
    if -.49<t<.96:
        # The burning end runs from the welder by the axle around the breech.
        burn=_ramp(t,.55,.96)
        path=QPainterPath(QPointF(-19,-30))
        path.cubicTo(-33,-44,-35,-4,-17,-4)
        a=path.pointAtPercent(0.)
        for i in range(1,13):
            b=path.pointAtPercent((1-burn)*i/12)
            line(p,a.x(),a.y(),b.x(),b.y(),'#834321',2.7)
            line(p,a.x(),a.y(),b.x(),b.y(),'#fbc977',1.4)
            a=b
        if burn:
            flare(p,a.x(),a.y(),13,_GOLD,.99)
            _gleam(p,a.x(),a.y(),4+sin(t*57))
    # A tiny surrender flag instead of a projectile.
    w=settle((blast-.61)/.53)
    if w:
        x,y=75-54,-14-37*w
        line(p,x,-14,x,y,_INK,2.4)
        line(p,x,-14,x,y,_GOLD,1.)
        tip=4*sin(t*11)
        panel(p,'#fffdf2',(x,y),(x+9,y-5,x+18,y+tip),(x+18,y+tip+12),
              (x+9,y+7,x,y+12),edge=_INK)
    p.restore()


def _cannonwork(p,s,t,behind):
    a=s.usopp
    age=t-.96
    x=106+30*_ramp(age,0,.68)
    if behind:
        if not a:
            _bot(p,x,-28*_jump(age,0,.68),t)
        elif t< -1.55:
            _walk(p,a,184,x,_ramp(t,-2.40,-1.55))
        elif age<0:
            if t< -1.04:f=61
            elif t<-.06:f=62 if (t+1.04)%.49<.27 else 63
            else:f=67 if t<.43 else 39
            _pose(p,a,f,x)
        elif age<.68:
            _pose(p,a,56,x,-29*_jump(age,0,.68))
        elif t<4.06:
            _pose(p,a,57 if t<2.97 else 58 if t<3.47 else 4,x,-4*_jump(age,.68,.91))
        else:
            _walk(p,a,x,183,_ramp(t,4.06,4.88))
        return
    _cannon(p,t)
    for strike in (-1.12,-.56,0.):
        burst(p,36,-5,t-strike,_GOLD,14,7,.23)
    if .51<t<.79:
        pt=s.point('carry') or (37,-4)
        _gleam(p,*pt,3+sin(38*t))
        flare(p,*pt,17,_AQUA,.74+.2*cos(51*t))
    if a:
        for strike in (-.77,-.28):
            burst(p,69,-33,t-strike,_GOLD,14,7,.26)
    if 0<age<1.16:
        flare(p,43,-27,66,_PEARL,1-_ramp(age,0,.23))
        burst(p,52,-26,age,'#ffad38',78,21,.66)
        for i in range(13):
            u=clamp((age-.011*i)/.91)
            if not 0<u<1:continue
            dx=53+(-1)**i*(23+9*(i%7))*u
            dy=-22-(33+i%4*8)*sin(u*pi/2)-i
            disk(p,(dx,dy),9+14*u,8+13*u,QColor(55,42,55,int(192*(1-u))))
        for i in range(4):
            u=clamp((age-.04*i)/(.73+i*.09))
            if 0<u<1:
                _gear(p,50+(i-1.5)*u*39,-27+17*u-(79+i%2*19)*4*u*(1-u),4.7,570*u)
    if a:
        _soot(p,x-6,-41,t)
        _sweat(p,x+16,-47,t-2.32)


def _button(p,t):
    depth=6*_show(t,-.06,.22,.06)
    tile(p,23,-46,10,22,3,_INK)
    _box(p,26,-46,8,22,_wash(-46,22,_STEEL),2,_INK)
    _box(p,32,-43,10-depth,16,_wash(-43,16,('#ff9855','#fa293b','#930831')),3,_INK)
    line(p,33,-40,40-depth,-40,_PEARL,1.)
    glow=sin(10*t)**2
    flare(p,40,-35,22,'#ff4427',glow)
    if -.92<t<-.23:
        for i in range(3):
            a=(i-1)*.68
            line(p,43+6*cos(a),-35+8*sin(a),43+(10+6*glow)*cos(a),-35+(13+3*glow)*sin(a),_GOLD,1.6)


def _jets(p,s,t):
    fire=_show(t,.43,2.52,.19)
    if not fire:return
    for i in (-1,1):
        # Exhaust starts at the actual palm vents, even on the tilted ascent.
        tip=s.point('carry' if i<0 else 'grip') or (s.dx+24*i,s.dy-27)
        p.save()
        p.translate(*tip)
        p.rotate(s.side*s.hero.tilt.v-4*i)
        x=y=0
        h=fire*(39+7*sin(45*t+i))
        flare(p,x,y,23,'#56efff',fire)
        for w,k,c in ((6.2,1.,'#278ee9'),(4.4,.78,'#4cf7ff'),(2.7,.54,'#fffad2')):
            panel(p,c,(x-w,y),(x+w,y),(x+w*1.24,y+h*.35,x,y+h*k),
                  (x-w*1.24,y+h*.35,x-w,y),edge=None)
        for j in range(6):
            u=(t*3.6+j/6)%1
            disk(p,(x+sin(14*j+3*t)*(4+5*u),y+h*u*1.55),1.3*(1-u),2*(1-u),QColor(_PEARL))
        p.restore()


def _misbutton(p,s,t,behind):
    a=s.luffy
    if behind:
        _jets(p,s,t)
        if not a:
            _bot(p,78-21*_show(t,-.7,.62,.4),-13*_show(t,-.78,.69,.33),t)
        elif t< -1.29:
            _walk(p,a,183,120,_ramp(t,-2.40,-1.29))
        elif -.36<=t<.38 and a.parts.can('frame-28') and a.parts.point('frame-28','carry'):
            # Animate the stretch to the switch and compress its spring.
            reach=_show(t,-.36,.38,.27)
            tx=70-reach*27-6*_show(t,-.06,.22,.06)
            p.save()
            p.translate(120,0)
            p.scale(-1,1)
            _tug(p,a,0,120-tx,-35)
            p.restore()
        elif t<.49:
            _pose(p,a,47 if t<-.97 else 32 if t<-.67 else 26,120)
        elif t<1.17:
            _pose(p,a,62,120+18*_ramp(t,.49,1.17),-19*_jump(t,.49,1.17))
        elif t<3.93:
            _pose(p,a,52 if t<1.87 else 53 if t<2.82 else 39,138,-3*sin(14*t)**2)
        else:
            _walk(p,a,138,184,_ramp(t,3.93,4.84))
        return
    u=_show(t,-1.45,.41,.19)
    if u:
        p.save()
        p.setOpacity(p.opacity()*u)
        _button(p,t)
        p.restore()
    burst(p,38,-35,t,_GOLD,20,9,.31)
    for start in (.43,2.52):
        burst(p,s.dx,-4,t-start,_AQUA,47,18,.56)
        if start<t<start+.57:
            v=(t-start)/.57
            for j in range(12):
                disk(p,((1+v*66)*cos(tau*j/12),-13*v-3+3*sin(j)),4+6*v,4+8*v,
                     QColor(236,247,255,int(186*(1-v))))
    if a:_sweat(p,153,-52,t-1.31)


# Eye centers on the rendered Doctor artwork, relative to the soles at 1x.
_EYES={1:((-11,-46.2),(1.5,-46)),3:((-12,-48.6),(-.25,-46.9)),
       90:((-14.25,-41),(-2.25,-39.8))}


def _doctor(p,guest,frame,x,y,t,shine,scale=.88):
    p.save()
    p.translate(x,y)
    p.scale(scale,scale)
    if guest:
        _pose(p,guest,frame,0)
        eyes=_EYES.get(frame,()) if guest.parts.can(f'frame-{frame:02d}') else ()
    else:
        _bot(p,0,0,t)
        eyes=tuple((i*4,-22.5+2.7*sin(t*8)) for i in (-1,1))
    for a,b in eyes:
        if shine:
            r=(5.5 if guest else 4.)*shine*(1+.13*sin(18*t))
            flare(p,a,b,2.3*r,_GOLD,shine)
            _star(p,a,b,r,.26*sin(7*t),'#ffe846','#ac5205')
            _gleam(p,a-.2*r,b-.23*r,.49*r)
    p.restore()


def _roboeyes(p,s,t,behind):
    a=s.chopper
    shine=_show(t,.4,3.22,.28)
    if behind:
        # A revolving assembly gantry closes around the changing silhouette.
        rise=_show(t,-.76,3.98,.63)
        if rise:
            p.save()
            p.translate(0,-41*s.hero.scale.v)
            p.scale(1.,.72)
            p.setOpacity(p.opacity()*rise)
            r=46*s.hero.scale.v
            flare(p,0,0,r*1.36,'#2184ff',.8)
            for i in range(12):
                angle=30*i-46*t
                ring(p,0,0,r,_AQUA,1.3,angle,21)
                ring(p,0,0,r+3,_GOLD,2.8,-angle,4)
            for i in range(7):
                phi=tau*i/7+.4*t
                _gear(p,(r+8)*cos(phi),(r+8)*sin(phi),4.1,64*t)
            p.restore()
        return
    burst(p,0,-84,t-.34,_AQUA,87,22,.79)
    if a and t< -1.08:
        _walk(p,a,176,106,_ramp(t,-2.4,-1.08))
        return
    if a and t>4.04:
        _walk(p,a,106,174,_ramp(t,4.04,4.90))
        return
    # The hero's first transformation catches him mid-hop. After three hops
    # he tries a little Heavy Point flex of his own.
    hop=abs(sin(pi*clamp((t-.51)/2.31)*3))
    y=-22*hop
    frame=(1 if t<.27 else 3 if t<.63 or 2.76<=t<3.18 else 90 if t<2.76 else
           50 if t<3.39 else 51 if t<3.68 else 52)
    _doctor(p,a,frame,106,y,t,shine)
    if shine:
        for i in range(7):
            u=t*1.4+i*1.53
            _gleam(p,106+39*cos(u),-49+y+35*sin(u),shine*(4+2*cos(5*u)))
    burst(p,106,-25,t-3.29,_GOLD,42,11,.54)


def _rider(p,s,t,sign):
    left=sign<0
    guest=s.luffy if left else s.chopper
    # After takeoff, keep the jump anchored to the crouching frame even if
    # the next body pose supplies different hand contacts.
    seat=s.point('carry' if left else 'grip') if t<3.54 else (sign*18,-53)
    if not seat:seat=(s.dx+sign*22,s.dy-51)
    x0,y0=seat[0]+sign*8,seat[1]+9
    u=_ramp(t,-.66,.03)*(1-_ramp(t,3.18,3.89))
    lift=_jump(t,-.66,.03)+_jump(t,3.18,3.89)
    launch=sign*71
    far=-107 if left else 177
    if guest and t< -1.31:
        _walk(p,guest,far,launch,_ramp(t,-2.4,-1.31))
        return
    if guest and t>=4.13:
        _walk(p,guest,launch,far,_ramp(t,4.13,4.90))
        return
    x=lerp(launch,x0,u)
    y=y0*u-50*lift
    p.save()
    p.translate(x,y)
    p.rotate(sign*(6*lift+4*u*sin(8*t)))
    k=.84-.19*u
    p.scale(k,k)
    if lift>0:
        pose=9 if left else 90
    elif u==1:
        if left:
            pose=41 if t<.68 or t>=2.74 else 53
        else:
            pose=12 if t<.52 or t>=3.05 else 90
    else:
        pose=10 if -.95<t<0 or 3.89<t<4.08 else 1
    if not left and pose==90:
        _doctor(p,guest,pose,0,0,t,_show(t,.65,2.93),1.)
    elif guest:
        _pose(p,guest,pose,0,side=-sign)
    else:
        _bot(p,0,0,t)
    p.restore()
    burst(p,launch,-2,t-3.89,_GOLD,26,7,.31)


def _shoulders(p,s,t,behind):
    if behind:
        salute=_show(t,.59,3.06,.36)
        if not salute:return
        flare(p,0,-58,96,'#ffba3f',.58*salute)
        for i in range(13):
            a=i*pi/12
            r=78+8*sin(8*t+2*i)
            _star(p,r*cos(a),-43-r*sin(a),salute*(6+i%3),t+i,_GOLD,'#fc9630')
        return
    for sign in (-1,1):
        _rider(p,s,t,sign)
        burst(p,sign*33,-59,t-.16,_AQUA,30,8,.47)
    for i in range(27):
        u=(t-.71-(i%9)*.092)/2.1
        if 0<u<1:
            a=sin(9.2*u+i)
            x=(-1)**i*(16+65*_jump(u,0,1)+16*a)
            y=-98*(1-u*u)-29*sin(pi*u)+i%7
            line(p,x,y,x+1.3*a,y+4*cos(13*u+i),(_GOLD,_AQUA,'#ff6e81')[i%3],1.8)


def _wire(p,base,end,col,t,power):
    x,y=base
    a,b=end
    path=QPainterPath(QPointF(x,y))
    path.cubicTo(x+(a-x)*.35,y+11,a-(a-x)*.25,b-8,a,b)
    p.setBrush(Qt.NoBrush)
    for w,c in ((4,_INK),(2.2,col)):
        p.setPen(QPen(QColor(c),w,Qt.SolidLine,Qt.RoundCap))
        p.drawPath(path)
    disk(p,(a,b),2.65,2.65,QColor(col),_INK)
    if power:
        for j in range(3):
            q=path.pointAtPercent((t*1.83+j/3)%1)
            disk(p,(q.x(),q.y()),1.4,1.4,QColor(_PEARL))


def _service_tool(s,t,sign):
    """Keep the end of each test lead on the visitor's registered tool tip."""
    if sign<0:
        guest,base=s.usopp,-69
        key=61 if t<-.91 else 65 if t<-.5 else 66 if t<.22 else 65
    else:
        guest,base=s.chopper,79
        key=31 if t<-.54 else 30 if t<.22 else 35
    if guest:
        point=guest.parts.point(f'frame-{key:02d}','carry')
        if point:
            return key,(base-sign*point[0]*guest.unit,(point[1]-10.)*guest.unit)
    return key,(base-11*sign,-22+2.7*sin(8*t))


def _controls(p,s,t):
    # Two colored leads cross as each socket lights up. Both ends stay on
    # the moving panel while Franky is plugged in.
    on=_show(t,-1.04,1.04,.13)
    if not on:return
    p.save()
    p.setOpacity(p.opacity()*on)
    x,y=s.point('carry') or (0,-31)
    tile(p,x-14,y-5,28,10,2,_INK,_PEARL)
    swap=_ramp(t,-.53,.22)
    pull=_ramp(t,-1.04,-.65)
    for sign,col in ((-1,'#46e7ff'),(1,'#ff5049')):
        disk(p,(x+sign*8,y),3.5,3.5,QColor(col))
        _,base=_service_tool(s,t,sign)
        tx=x+sign*8*(1-2*swap)
        ty=y+sign*6*sin(pi*swap)
        _wire(p,base,(lerp(base[0],tx,pull),lerp(base[1],ty,pull)),col,t,t>.22)
    p.restore()


def _reverse(p,s,t):
    f=_show(t,1.16,3.67,.23)
    if not f:return
    p.save()
    p.translate(s.dx,-95)
    p.scale(f,f)
    tile(p,-29,-16,58,32,5,_INK,_AQUA)
    for sign,col in ((-1,'#ff595f'),(1,_AQUA)):
        x=sign*3*sin(11*t)
        y=sign*6
        line(p,-sign*20+x,y,sign*17+x,y,col,3.)
        panel(p,col,(sign*13+x,y-5),(sign*23+x,y),(sign*13+x,y+5),edge=None)
    p.restore()


def _crossedwires(p,s,t,behind):
    if behind:
        for left,a in ((True,s.usopp),(False,s.chopper)):
            far=-106 if left else 180
            start=-69 if left else 79
            end=-76 if left else 142
            if not a:
                _bot(p,lerp(start,end,_ramp(t,.95,1.51)),-24*_jump(t,.95,1.51),t)
            elif t< -1.4:
                _walk(p,a,far,start,_ramp(t,-2.40,-1.4))
            elif t<.95:
                pose,_=_service_tool(s,t,-1 if left else 1)
                _pose(p,a,pose,start,side=1 if left else -1)
            elif t<1.54:
                u=_ramp(t,.95,1.54)
                _pose(p,a,56 if left else 42,lerp(start,end,u),-30*_jump(t,.95,1.54),1 if left else -1)
            elif t<4.04:
                pose=(57 if t<2.31 else 39 if t<3.3 else 4) if left else (42 if t<2.68 else 45 if t<3.54 else 36)
                _pose(p,a,pose,end,side=1 if left else -1)
            else:
                _walk(p,a,end,far,_ramp(t,4.04,4.88))
        return
    _controls(p,s,t)
    burst(p,s.dx,-32,t-.95,_GOLD,61,24,.47)
    _reverse(p,s,t)
    if s.chopper:_sweat(p,163,-51,t-1.84)
    if s.usopp:_sweat(p,-67,-47,t-2.54)


_SCENES={'cannonwork':_cannonwork,'misbutton':_misbutton,'roboeyes':_roboeyes,
         'shoulders':_shoulders,'crossedwires':_crossedwires}


def draw(p,s,t,behind):
    if not -2.4<t<4.90:return
    p.save()
    try:
        p.setClipRect(QRectF(-115,-190,330,192),Qt.IntersectClip)
        p.setRenderHints(QPainter.Antialiasing|QPainter.SmoothPixmapTransform)
        p.setOpacity(p.opacity()*_show(t,-2.4,4.90))
        _SCENES[s.kind](p,s,t,behind)
    finally:
        p.restore()

