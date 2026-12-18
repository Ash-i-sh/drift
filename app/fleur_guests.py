"""Blooming props and four crew encounters for the archaeologist."""
from math import cos, pi, sin

from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QColor, QPainter

from crew_fx import _jump, _pose, _ramp, _sweat, _tug
from galley_fx import _ham, _plate
from motion import lerp, settle
from navigator_guests import _bouquet, _heart, _swoon, _walk
from suit_fx import burst, line, ring
from suit_views import disk, metal, panel
from treasure_fx import _chest, _gleam, _wash


_TIMES = {'lunchtrap':(-2.55,4.50), 'wrongturn':(-2.20,4.50),
          'heartcatch':(-2.20,4.45), 'chartroom':(-2.30,4.50)}
_INK = '#34223c'
_GOLD = '#ffe48c'


def _show(t,a,b,d=.33):
    return _ramp(t,a,a+d)*(1-_ramp(t,b-d,b))


def _serve(p,arm,t,luffy):
    """Keep the tray on the palm as the bone flies towards the waiting mouth."""
    offer = _show(t,-2.49,3.52,.53)
    if offer:
        arm(p,5,46,-21,0,20,offer)
        p.save()
        p.translate(46,-21*offer)
        p.scale(offer,offer)
        _plate(p)
        p.restore()
    if not luffy:
        # A solo juggling act, ending with the roast back on its plate.
        fly = _jump(t,.07,2.39)
        x,y = 46+84*fly,-35-83*fly
        angle = 720*_ramp(t,.07,2.39)
        size = offer
        if fly:
            arm(p,11,130,-107,0,60,_show(t,.63,1.84,.55))
    else:
        fly = _ramp(t,2.21,2.90)
        x = lerp(46,159,fly)
        y = -35-4*fly-65*_jump(t,2.21,2.90)*(1-.92*fly**3)
        angle = 360*fly
        # The next frame has the roast sculpted into his hands.
        size = offer if t<2.90 else 0.
    if size>0:
        p.save()
        p.translate(x,y+21*(1-offer)-4*_jump(t,.11,.73))
        p.rotate(angle)
        p.scale(size,size)
        _ham(p)
        p.restore()
        if -.8<t<0:
            _gleam(p,x-7,y-8,5*_jump(t,-.8,0))


def _lunch(p,t,behind,arm,luffy):
    # One hand holds the vest, another catches the wrist, then both let go.
    pull = _ramp(t,-.79,0)*(1-_ramp(t,.46,.81))
    wobble = _show(t,0,.48,.09)*sin(34*t)
    wrist = 95-34*pull+1.7*wobble
    y = -40+6*pull+1.3*wobble
    x = 143+9*_ramp(t,.48,.79)+17*_ramp(t,.79,1.49)
    if behind:
        if not luffy:
            return
        if t< -1.55:
            _walk(p,luffy,184,143,_ramp(t,-2.55,-1.55))
        elif t<-.79:
            _pose(p,luffy,69 if t < -1.17 else 26,x)
        elif t<.79:
            if luffy.parts.can('frame-28') and luffy.parts.point('frame-28','carry'):
                p.save()
                p.translate(x,0)
                p.scale(-1,1)
                _tug(p,luffy,0,x-wrist,y)
                p.restore()
            else:
                _pose(p,luffy,26,x)
        elif t<1.49:
            lift = _jump(t,.79,1.49)
            _pose(p,luffy,9 if t<1.17 else 62,x,-41*lift,tilt=17*lift)
        elif t<2.90:
            _pose(p,luffy,62 if t<1.84 else 52 if t<2.21 else 32,x,-6*_jump(t,1.49,1.75))
            _sweat(p,185,-49,t-1.61)
        else:
            frame = 33 if t<3.06 else 34 if t<3.21 else 35 if t<3.36 else 36 if t<3.62 else 39
            _pose(p,luffy,frame,x,-2*sin(t*12)**2)
        return
    _serve(p,arm,t,luffy)
    if not luffy:
        return
    hold = _show(t,-.57,.89,.29)
    if hold:
        arm(p,3,x+8,-33,-29,35,hold)
    stop = _show(t,-.36,.84,.28)
    if stop:
        arm(p,3,wrist+9,y,8,34,stop)
    burst(p,63,-34,t,_GOLD,17,9,.27)
    burst(p,131,-40,t-.77,'#fda7c6',33,16,.49)
    burst(p,169,-6,t-1.49,'#fff5b8',19,9,.32)
    burst(p,158,-44,t-2.91,'#fff5b8',21,11,.31)
    _swoon(p,t-3.09,169)


def _arrow(p,x,y,side,amount,tilt=0):
    if amount<=0:
        return
    p.save()
    p.translate(x,y)
    p.rotate(tilt)
    p.scale(side*amount,amount)
    wood = _wash(-8,16,('#ffdc78','#f99933','#ab4b34'))
    panel(p,wood,(-23,-8),(11,-8),(11,-14),(26,0),(11,14),(11,8),(-23,8),edge=_INK,width=1.3)
    for i in range(3):
        for s in (-1,1):
            line(p,i*9-9,s*4,i*9-5,0,'#ffffec',2.7)
    for i in (-4,4):
        disk(p,(-19,i),1.3,1.3,QColor('#59383a'))
    p.restore()


def _lost(p,t,behind,arm,zoro):
    """The first turn fails. The sign finally gives up and points where he went."""
    if behind:
        for x in (57,156):
            u=settle((t+2.11-(x-57)*.003)/.48)
            line(p,x,-1,x,-100*u,_INK,4.5)
            line(p,x-.6,-1,x-.6,-101*u,'#f6b95b',2.1)
            right = x==57
            # Spin the right sign to match the left one after the second turn.
            spin=180*_ramp(t,2.52,3.03) if not right else 0.
            _arrow(p,x,-94*u,1 if right else -1,u,spin+4*sin(3*t+x))
        if not zoro:
            return
        if t < -.44:
            _walk(p,zoro,185,75,_ramp(t,-2.2,-.44))
        elif t < .41:
            lift=_jump(t,0,.41)
            _pose(p,zoro,44 if t<0 else 21 if t<.21 else 4,75+11*_ramp(t,0,.41),
                  -18*lift,1 if t>.21 else -1,9*lift)
        elif t < 1.18:
            _walk(p,zoro,86,138,_ramp(t,.41,1.18))
        elif t < 1.99:
            lift=_jump(t,1.52,1.99)
            _pose(p,zoro,43 if t<1.52 else 21 if t<1.76 else 46,
                  138-15*_ramp(t,1.52,1.99),-25*lift,1 if t<1.76 else -1,-9*lift)
        elif t<3.23:
            _pose(p,zoro,44 if t<2.45 else 4 if t<3.03 else 45,123,side=-1 if t<2.79 else 1)
            _sweat(p,140,-53,t-2.21)
        else:
            _walk(p,zoro,123,186,_ramp(t,3.23,4.46))
        return
    for a,x,side in ((0,75,1),(1.52,138,-1)):
        push = _show(t,a-.47,a+.56,.32)
        if push:
            nudge=_jump(t,a-.08,a+.38)
            arm(p,2,x-side*(14-7*nudge),-37-8*nudge,side*54,35,push)
        burst(p,x-side*13,-39,t-a,_GOLD,18,9,.32)
    if 1.98<t<3.03:
        # Draw the question mark as paths, independent of system fonts.
        x,y=100,-72-9*_jump(t,1.98,3.03)
        for col,w in ((_INK,5),(_GOLD,2.8)):
            ring(p,x,y,5,col,w,-80,248)
            line(p,x+1,y+5,x,y+9,col,w)
            disk(p,(x,y+14),w*.57,w*.57,QColor(col))
    burst(p,156,-94,t-3.03,_GOLD,26,13,.46)
    if t > 3.01:
        arm(p,7,99,-40,59,44,_show(t,3.01,4.36))


def _romance(p,t,behind,arm,sanji):
    """Catch the hearts in three separate cups before politely sending him back."""
    lift = _jump(t,2.29,2.98)
    if behind:
        if not sanji:
            return
        if t < -1.26:
            _walk(p,sanji,185,110,_ramp(t,-2.2,-1.26))
        elif t < 2.29:
            frame = 41 if -.79<t<.23 else 95+int(6*t)%2
            _pose(p,sanji,frame,110,-2*sin(7*t)**2)
        else:
            x=110+54*_ramp(t,2.29,2.98)
            frame=45 if t<2.49 else 91 if t<2.78 else 93 if t<3.16 else 48
            _pose(p,sanji,frame,x,-34*lift-6*_jump(t,2.98,3.22),tilt=24*lift)
            _sweat(p,184,-54,t-3.15)
        return
    give=_ramp(t,-.20,.34) if sanji else 1.
    palm=_show(t,-.32,3.91,.42)
    size=_show(t,-.82 if sanji else -.32,3.91,.42)
    if palm:
        arm(p,5,38,-24,0,23,palm)
    if size:
        p.save()
        p.translate(82-44*give,-42+give*(42-27*palm)-12*_jump(t,-.2,.34))
        p.rotate(-33+34*give+5*sin(5*t))
        p.scale(size,size)
        _bouquet(p)
        p.restore()
    for i,(x,y) in enumerate(((38,-108),(82,-134),(143,-110))):
        cue=.45+i*.57
        release=1.79+i*.11
        u=_ramp(t,cue-.68,cue)
        catch=_show(t,cue-.46,release+.41,.41)
        if catch:
            arm(p,11,x,y,0,38,catch)
        if 0<u and t<release+.73:
            arc=_jump(t,cue-.68,cue)
            dx=lerp(103 if sanji else 38,x,u)+10*arc
            dy=lerp(-57,y-10,u)-17*arc-34*_ramp(t,release,release+.73)
            radius=(9+3*_jump(t,cue,cue+.34))*_show(t,cue-.68,release+.73,.29)
            _heart(p,dx,dy,radius)
            _gleam(p,dx-4,dy-3,.4*radius)
        burst(p,x,y-6,t-cue,'#ffb5c3',18,10,.45)
    if sanji:
        push=_show(t,1.77,2.83,.42)
        if push:
            nudge=_ramp(t,2.08,2.46)
            arm(p,2,89+19*nudge,-36-9*nudge,63,40+19*nudge,push)
        burst(p,94,-36,t-2.29,'#ffd398',24,10,.39)
        _swoon(p,t-3.27,164)


def _scroll(p,t):
    """Unroll a parchment between the two readers."""
    u=_show(t,-1.95,4.38,.52)
    if not u:
        return
    p.save()
    p.translate(55,-29)
    p.scale(u,u)
    panel(p,_wash(-15,30,('#efb66e','#fff1bd','#eab973')),(-29,-15),
          (0,-10,29,-15),(29,15),(0,20,-29,15),edge='#71402a')
    for x in (-29,29):
        for col,w,dx in (('#774338',7,0),('#f0b36f',5,0),('#fff5bd',1.7,-1)):
            line(p,x+dx,-15,x+dx,15,col,w)
    for i in range(11):
        disk(p,(3.4*i-21,6*sin(i*.54)),1.15,1.15,QColor('#854031'))
    for s in (-1,1):
        line(p,13,-5-4*s,21,-5+4*s,'#db3439',2.6)
    _gleam(p,17,-5,8*_jump(t,-.29,.48))
    p.restore()


def _island(p,t):
    """An island, a windblown palm and a miniature chest over the map."""
    p.save()
    p.translate(111,-117)
    u=settle((t-.84)/.94)
    if u>0:
        p.scale(u,u)
        disk(p,(0,0),32,7,_wash(-7,14,('#84f7ff','#298ac3')),'#8bf2ff')
        disk(p,(1,-3),26,6,_wash(-9,12,('#ffedb1','#de9049')),'#8a4a33')
        panel(p,_wash(-33,31,('#815133','#e89147')),(-18,-4),(-25,-20,-16,-33),
              (-13,-33),(-19,-22,-12,-4),edge='#543326')
        p.save()
        p.translate(-15,-33)
        p.rotate(5*sin(5*t))
        for angle in (-22,8,43,144,174,206):
            p.save()
            p.rotate(angle)
            panel(p,_wash(-7,12,('#bcf863','#4fb656','#136949')),(0,0),
                  (6,-10,18,-6,21,5),(13,1,10,1,0,0),edge='#1e6043')
            p.restore()
        for x in (-3,2):
            disk(p,(x,1),3,3,metal((x-1,0),4,('#fac45c','#714328')),'#714328')
        p.restore()
        p.translate(7,-6)
        p.scale(.79,.79)
        _chest(p,t-2.45)
    p.restore()


def _chart(p,t,behind,arm,nami):
    if behind:
        if not nami:
            return
        if t< -1.18:
            _walk(p,nami,181,108,_ramp(t,-2.3,-1.18))
        else:
            pose=39 if t<-.65 else 40 if t<.35 else 67 if t<1.46 else 73 if t<2.67 else 88 if t<3.2 else 87
            _pose(p,nami,pose,108,-9*_jump(t,2.68,3.11))
        return
    scroll=_show(t,-1.95,4.38,.52)
    if scroll:
        for x in (36,74):
            arm(p,5,x,-13,0,12,scroll)
        _scroll(p,t)
    present=_show(t,.37,4.23,.58)
    if present:
        arm(p,5,95,-111,-6,29,present)
        arm(p,5,128,-111,-17,29,present)
        p.save()
        p.setOpacity(p.opacity()*present)
        _island(p,t)
        p.restore()
    # The red X turns into a dotted route, floating up out of the parchment.
    trail=_show(t,-.01,3.86,.35)
    if trail:
        p.save()
        p.setOpacity(p.opacity()*trail)
        u=_ramp(t,-.01,2.43)
        for i in range(25):
            q=min(i/24,u)
            x=72+39*q-35*sin(pi*q)
            y=-34-88*q-20*sin(pi*q)
            if q==u:
                _gleam(p,x,y,7)
                break
            disk(p,(x,y),1.58,1.58,QColor(_GOLD),_INK)
        p.restore()
    burst(p,118,-141,t-2.61,_GOLD,29,16,.69)


def draw(p,kind,t,behind,arm,luffy,zoro,sanji,nami):
    if kind not in _TIMES:
        return
    start,end=_TIMES[kind]
    if not start<t<end:
        return
    p.save()
    try:
        p.setClipRect(QRectF(-115,-192,330,194),Qt.IntersectClip)
        p.setRenderHints(QPainter.Antialiasing | QPainter.SmoothPixmapTransform)
        p.setOpacity(p.opacity()*_show(t,start,end,.22))
        if kind=='lunchtrap':
            _lunch(p,t,behind,arm,luffy)
        elif kind=='wrongturn':
            _lost(p,t,behind,arm,zoro)
        elif kind=='heartcatch':
            _romance(p,t,behind,arm,sanji)
        else:
            _chart(p,t,behind,arm,nami)
    finally:
        p.restore()

