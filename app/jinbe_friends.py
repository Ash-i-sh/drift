"""Water duets. All particles and prop contacts are sampled from the action clock."""
from math import cos, pi, sin

from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QColor, QPainter, QPainterPath, QPen

from blade_fx import _cut
from crew_fx import _jump, _pose, _ramp, _sweat
from jambe_fx import fire
from jinbe_crew import _jet, _show
from navigator_guests import _walk
from suit_fx import flare, line, ring
from suit_views import disk, metal, panel
from tempo_fx import _cloud, _sun, bolt
from treasure_fx import _gleam, _wash


_WHITE='#f3ffff'
_AQUA='#62f4ff'
_SEA='#0b76c5'
_DEEP='#143473'


def _contact(actor,n,x,y,default):
    tip=actor.parts.point(f'frame-{n:02d}','carry') if actor else None
    if tip:
        return x-tip[0]*actor.unit, y+(tip[1]-10)*actor.unit
    return default


def _spray(p,origin,age,span=40,life=.72):
    """Stagger the splash crown. Points narrow and stretch as they fall."""
    if not 0<age<life:return
    x,y=origin
    for i in range(17):
        u=age/life-.045*(i%3)
        if not 0<u<1:continue
        dx=span*sin(i*14.2)
        up=span*(1.1+1.4*cos(i*4)**2)
        xx=x+u*dx
        yy=y+u*(u*(up-y)-up)
        if yy>0:continue
        r=(1.2+1.7*sin(12*i)**2)*_show(u,0,1,.16)
        length=2.3 if i%3 else 1.36
        for color,thick in ((_SEA,1.),(_AQUA if i%2 else _WHITE,.68)):
            line(p,xx,yy,xx+dx*.023,yy+length*(2*u*(up-y)-up)*.018,color,r*thick)


def _globe(p,x,y,r):
    if r<.15:return
    disk(p,(x,y),r,r,metal((x-.28*r,y-.43*r),1.54*r,
                           ('#b6faffff','#bf5deaff','#c40b79df','#ee0d459b')),_AQUA)
    ring(p,x,y,r*.8,_WHITE,max(.5,.087*r),105,41)
    ring(p,x,y,r*.91,_AQUA,max(.4,.043*r),272,50)


def _gulp(t):
    # Offsets in stage units to the mouth, per shape of the rubber belly.
    if t<.43:return 46,-15,-44
    if t<.66:return 47,-5,-47
    if t<.94:return 48,-2,-48
    if t<1.49:return 49,-2,-53
    if t<1.74:return 50,-2,-55
    return 51,-20,-36


def _bottomless(p,s,t,behind):
    guest=s.luffy
    n,mx,my=_gulp(t)
    x=119+12*_ramp(t,.4,1.21)+22*_ramp(t,1.74,2.37)
    y=-12*_jump(t,.94,1.49)-6*_jump(t,1.49,1.74)-8*_jump(t,1.74,2.23)
    if n==50:x+=sin(49*t)
    if behind:
        if not guest:return
        if t< -1.15:
            _walk(p,guest,176,119,_ramp(t,-2.4,-1.15))
        elif t< -.26:
            _pose(p,guest,32 if t<-.69 else 46,x)
        elif t<2.61:
            _pose(p,guest,n,x,y)
        elif t<4.06:
            _pose(p,guest,52 if t<3.36 else 53,x,-4*sin(12*t)**2 if t>3.36 else 0)
        else:
            _walk(p,guest,x,182,_ramp(t,4.06,4.90))
        return
    mouth=(x+mx-2,y+my+1) if guest else (119,-48)
    hand=s.point('carry') or (32,-42)
    if not guest:
        radius=34*_ramp(t,-.8,1.74)*(1-_ramp(t,1.76,2.45))
        _globe(p,119+radius,-48,radius)
    if 0<=t<1.73:
        _jet(p,hand,mouth,t,1.41,span=.32,arch=9,width=6.8)
    if guest and .48<t<1.72:
        _sweat(p,x+14,y-67,t-1.02)
        _gleam(p,x-13,y-29,5*_jump(t,1.07,1.49))
    if 1.74<t<2.95:
        target=(s.dx+4,s.dy-58)
        _jet(p,mouth,target,t-1.74,.54,span=.29,arch=17,width=10)
        _spray(p,target,t-2.02,55)
        _spray(p,target,t-2.26,37)
    _sweat(p,s.dx+24,s.dy-68,t-2.78)
    if guest and 2.61<t<3.36:
        for i in range(3):
            a=t*6+i*2*pi/3
            _gleam(p,x+21*cos(a),-72+6*sin(a),3.7)


def _breaker(p,x,y,size,t):
    """Curling wave in a 100 by 80 box, with its lip pointing to the right."""
    if size<.01:return
    p.save()
    p.translate(x,y)
    p.scale(size,size)
    tip=3*sin(7*t)
    panel(p,_wash(-77,79,('#a8fdff','#23d8f6','#1882ce','#0a447e')),
          (-56,0),(-15,-11,-29,-69,9,-76),(33,-82,53,-70,48,-49+tip),
          (38,-62+tip,17,-58,17,-41),(17,-16,35,-7,48,0),edge=_DEEP)
    panel(p,_wash(-73,70,('#83ffff','#1cbde0','#154c9f')),
          (-47,-2),(-10,-24,-21,-76,27,-71),(-6,-66,9,-19,30,-2),edge=None)
    panel(p,QColor('#9ad5ffff'),(-35,-8),(-12,-24,-16,-57,8,-65),
          (-12,-47,0,-29,-35,-8),edge=None)
    panel(p,QColor('#daeeffff'),(-16,-54),(3,-91,57,-85,48,-48+tip),
          (45,-60+tip,35,-54,30,-63),(16,-57,10,-66,3,-62),
          (-6,-60,-5,-56,-16,-54),edge=None)
    for i in range(10):
        a=i*.3-.22
        dx=17+29*cos(a)
        dy=-57-17*sin(a)+2*sin(16*t+i)
        r=2+3*cos(9*t+i*3)**2
        disk(p,(dx,dy),r,r,QColor('#edffff'))
        disk(p,(dx+2,dy-10+4*cos(18*t+i)),1.2,1.3,QColor(_WHITE))
    for i in range(7):
        f=(i*.143+t*.93)%1
        dx=-35+32*f+6*cos(i*3)
        dy=-7-48*f
        r=.9+sin(i*4)**2
        disk(p,(dx,dy),r,r,QColor(_AQUA))
    p.restore()


def _sever(p,t):
    """Keep both halves on the cutter's diagonal until the blade passes."""
    if t<0 or t>2.53:return
    x=40+47*_ramp(t,0,.75)
    size=.98*_ramp(t,0,.58)
    if t<.79:
        _breaker(p,x,0,size,t)
        return
    for top in (True,False):
        p.save()
        if top:
            u=_ramp(t,.79,1.82)
            fall=59*_ramp(t,1.66,1.95)
            p.translate(42*u,-60*_jump(t,.79,1.83)+fall)
            p.translate(87,-42)
            p.rotate(25*u)
            p.translate(-87,42)
            p.setOpacity(p.opacity()*(1-_ramp(t,1.71,1.96)))
        else:
            p.translate(32*_ramp(t,.79,1.57),0)
            p.scale(1,1-.84*_ramp(t,.79,1.58))
            p.setOpacity(p.opacity()*(1-_ramp(t,1.67,2.53)))
        clip=QPainterPath()
        clip.moveTo(-50,-14)
        clip.lineTo(234,-62)
        clip.lineTo(234,-190 if top else 10)
        clip.lineTo(-50,-190 if top else 10)
        clip.closeSubpath()
        p.setClipPath(clip,Qt.IntersectClip)
        _breaker(p,x,0,size,t)
        p.restore()


def _splitwave(p,s,t,behind):
    guest=s.zoro
    x=149-12*_ramp(t,.51,.79)+9*_ramp(t,1.63,1.98)
    if behind:
        if not guest:return
        if t< -1.26:
            _walk(p,guest,175,149,_ramp(t,-2.4,-1.26))
        elif t<1.68:
            n=(25 if t<-.52 else 26 if t<-.15 else 27 if t<.29 else
               28 if t<.54 else 29 if t<.74 else 30 if t<1.09 else 31 if t<1.37 else 32)
            _pose(p,guest,n,x)
        elif t<4.08:
            n=46 if t<1.96 else 49 if t<2.65 else 50 if t<3.62 else 4
            _pose(p,guest,n,x,-12*_jump(t,1.68,1.96))
        else:
            _walk(p,guest,x,179,_ramp(t,4.08,4.90))
        return
    if 0<t<.48:
        _jet(p,s.point('carry') or (33,-37),(58,-8),t,.29,span=.19,arch=0)
    _sever(p,t)
    p.save()
    # Match the plane in _sever, from (-50,-14) to (234,-62).
    p.translate(88,-37)
    _cut(p,t-.77,-9.59,54,'#bbff98')
    p.restore()
    _spray(p,(90,-46),t-.79,39)
    _spray(p,(144,-53),t-1.67,45)
    _spray(p,(143,-23),t-1.91,49)
    if guest and 1.92<t<3.38:
        for i in range(10):
            f=(t*1.66+i*.13)%1
            xx=x+19*cos(i*2)
            yy=-51+48*f*f
            line(p,xx,yy,xx,yy+5*f,_AQUA,1.6*_show(t,1.92,3.38))
        _sweat(p,163,-56,t-3.08)


def _kick(t):
    n=(49 if t<-.4 else 50 if t<-.1 else 51 if t<.16 else
       52 if t<.41 else 53 if t<.86 else 54 if t<1.18 else
       55 if t<1.55 else 56)
    x=152-23*_ramp(t,.09,.51)+22*_ramp(t,1.21,1.81)
    y=-12*_jump(t,.89,1.77)
    return n,x,y


def _toe(guest,t):
    # If the guest pack is absent a falling ember is the practice target.
    n,x,y=_kick(t)
    u=_ramp(t,-.92,.44)
    return _contact(guest,n,x,y,(171-80*u,-124+81*u*u+4*sin(7*t)))


def _steam(p,t,guest):
    """Puffs follow the rising air and drift back over the cook."""
    for i in range(16):
        emitted=.47+.076*i
        q=(t-emitted)/1.32
        if not 0<q<1:continue
        ox,oy=_toe(guest,emitted)
        x=ox+(27+25*cos(7*i))*q+10*sin(11*q+i)
        y=oy-(67+15*cos(i*5))*q
        p.save()
        p.setOpacity(p.opacity()*.8*sin(pi*q))
        _cloud(p,x,y,.13+.53*q)
        p.restore()


def _steamkick(p,s,t,behind):
    guest=s.sanji
    if behind:
        if guest:
            n,x,y=_kick(t)
            if t<-.93:_walk(p,guest,181,152,_ramp(t,-2.4,-.93))
            elif t<1.81:_pose(p,guest,n,x,y)
            elif t<4.16:
                frame=57 if t<2.12 else 45 if t<2.72 else 37 if t<3.24 else 38 if t<3.79 else 40
                _pose(p,guest,frame,151)
            else:_walk(p,guest,151,181,_ramp(t,4.16,4.9))
        return
    toe=_toe(guest,t)
    if -.92<t<1.79:
        p.save()
        p.scale(-1,1)
        fire(p,t,(-toe[0],toe[1]),strength=_show(t,-.92,1.79,.37))
        p.restore()
        if not guest:
            r=6*_show(t,-.92,1.79,.37)
            disk(p,toe,r,r,metal(toe,1.2*r,('#fffcd1','#ffb106','#ae3422')))
    if 0<t<1.77:
        _jet(p,s.point('carry') or (35,-45),toe,t,1.33,span=.44,arch=5,width=10)
        flare(p,*toe,18,'#ffdb9d',_show(t,.3,1.7,.18))
    _spray(p,(90,-48),t-.44,31)
    _steam(p,t,guest)
    if guest:
        _sweat(p,166,-70,t-2.18)
        # The cook catches the leftover mist in a cloche and lifts the lid.
        if 3.24<t<3.79:
            hand=_contact(guest,38,151,0,(136,-39))
            for i in range(4):
                f=(t*2+i*.25)%1
                _cloud(p,hand[0]-10+4*sin(6*f+i),hand[1]-13*f,.15*(1-f))
        _gleam(p,126,-45,7*_jump(t,3.3,3.69))


def _rainbow(p,t):
    u=_show(t,2.69,4.73,.56)
    if not u:return
    p.save()
    p.setOpacity(p.opacity()*u)
    for j,col in enumerate(('#ff6b69','#ffb341','#ffec84','#64f6b1','#4bd6ff','#ad90fc')):
        ring(p,64,-52,86-j*3.2,col,3.4,12,156*_ramp(t,2.69,3.58))
    _cloud(p,144,-66,.44)
    _cloud(p,-15,-66,.45)
    _sun(p,t,37,-130)
    for i in range(6):
        a=.48+i*.41
        _gleam(p,64+74*cos(a),-52-74*sin(a),3.2+2.5*sin(7*t+i))
    p.restore()


def _stormtide(p,s,t,behind):
    guest=s.nami
    x=158-9*_ramp(t,-.84,-.25)
    n=(25 if t< -1.21 else 26 if t<-.95 else 27 if t<-.71 else
       30 if t<-.47 else 31 if t<-.23 else 32 if t<1.36 else
       33 if t<1.77 else 34 if t<2.19 else 35 if t<2.68 else 36 if t<3.08 else 3)
    staff=_contact(guest,n,x,0,(115,-80))
    phase=_show(t,-1.54,2.94,.41)
    centre=(65+8*cos(3*t),-132+4*sin(4*t))
    if behind:
        _rainbow(p,t)
        if phase:
            p.save()
            p.setOpacity(p.opacity()*phase)
            rain=QPainterPath()
            for i in range(34):
                f=(t*(1.56+.12*sin(i))+i*.617)%1
                xx=centre[0]+(.5-(i*.372)%1)*128-32*f
                yy=-121+117*f
                rain.moveTo(xx+1.44,yy-6)
                rain.lineTo(xx,yy)
            p.strokePath(rain,QPen(QColor('#ba84e5fa'),.94))
            for j in (-1,1,0):
                _cloud(p,centre[0]+j*44,centre[1]+9*abs(j),.73 if j else 1.11,True)
            p.restore()
        if guest:
            if t< -1.48:_walk(p,guest,182,158,_ramp(t,-2.4,-1.48))
            elif t<4.07:_pose(p,guest,n,x)
            else:_walk(p,guest,x,185,_ramp(t,4.07,4.9))
        return
    if guest and -1.2<t<2.68:
        flare(p,*staff,11,'#ffdc58',.87)
        for start in (-.77,-.18,.6,1.35):
            bolt(p,t-start,staff,centre)
    first=_show(t,-.02,2.47,.59)
    second=_show(t,.31,2.89,.67)
    if first or second:
        lead=55+23*_ramp(t,0,1.25)
        h=first*(.83+.19*sin(6*t))
        _breaker(p,lead,0,h,t)
        _breaker(p,lead+26,0,.65*second,t+.3)
        if t<1.74:
            _jet(p,s.point('carry') or (34,-43),(lead,-44*h),t,1.54,span=.2,arch=7)
        for start in (.28,.82,1.57,2.06):
            bolt(p,t-start,centre,(lead+8,-72*h))
            _spray(p,(lead+8,-63*h),t-start,31)
    _spray(p,(103,-29),t-2.49,46)


_SCENES={'bottomless':_bottomless,'splitwave':_splitwave,
         'steamkick':_steamkick,'stormtide':_stormtide}


def draw(p,s,t,behind):
    if not -2.4<t<4.9:return
    p.save()
    try:
        p.setClipRect(QRectF(-100,-183,308,185),Qt.IntersectClip)
        p.setRenderHints(QPainter.Antialiasing|QPainter.SmoothPixmapTransform)
        p.setOpacity(p.opacity()*_show(t,-2.4,4.9))
        _SCENES[s.kind](p,s,t,behind)
    finally:
        p.restore()
