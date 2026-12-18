"""A second imported actor and shared props, driven by the swordsman's cue."""
from math import atan2, cos, degrees, pi, sin

from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QColor, QPainter

from motion import clamp, lerp, settle, smooth
from suit_fx import burst, flare, line
from suit_views import disk, metal, panel
from treasure_fx import _gleam, _roast


def _ramp(t, start, end):
    return smooth((t-start)/(end-start))


def _jump(t, start, end):
    u = clamp((t-start)/(end-start))
    return 4*u*(1-u)


def _pose(p, guest, frame, x, y=0., side=-1, tilt=0.):
    parts = guest.parts
    key = f'frame-{frame:02d}'
    if not parts.can(key):
        return
    p.save()
    p.translate(x, y)
    p.rotate(tilt)
    p.scale(guest.unit*side, guest.unit)
    p.translate(0., -10.)
    parts.draw(p, key)
    p.restore()


def _steps(p, guest, a, b, u, quick=False):
    """Use the same walk order and sandal spacing as the main actor."""
    distance = abs(b-a)*u
    gait = (15, 2, 16, 17, 18, 3, 19, 20)
    cycle = distance/(24*guest.unit)
    hop = sin(2*pi*cycle)**2
    face = 1 if b > a else -1
    _pose(p, guest, gait[int(cycle*8) % 8], lerp(a, b, u),
          -hop*(4 if quick else 1.25), face, face*4 if quick else 0.)


def _sweat(p, x, y, age):
    if 0 < age < .38:
        u = age/.38
        p.save()
        p.translate(x+8*u, y+20*u*u-15*u)
        p.rotate(32)
        p.setOpacity(p.opacity()*smooth((1-u)*3))
        panel(p, QColor('#54d8ff'), (0, -6), (6, 2, 2, 4, 0, 4),
              (-2, 4, -6, 2, 0, -6), edge='#283d5b')
        disk(p, (-1, 1), .68, 1.4, QColor('#efffff'))
        p.restore()


def _nap(p, guest, t, x, y):
    if not -2.5 < t < 3.0:
        return
    p.setOpacity(p.opacity()*_ramp(t,-2.5,-2.28)*(1-_ramp(t,2.76,3.0)))
    if t < -1.58:
        _steps(p, guest, 180, 58, _ramp(t,-2.5,-1.58))
    elif t < -1.31:
        _pose(p, guest, 1, 58)
    elif t < -.64:
        # Two little calls go unanswered.
        _pose(p, guest, 32, 58, -1.6*sin((t+1.31)*pi/.32)**2)
        alpha = p.opacity()
        for start in (-1.29, -.97):
            v = (t-start)/.3
            if 0 < v < 1:
                p.setOpacity(alpha*sin(v*pi))
                for j in (-1, 0, 1):
                    line(p, 40-8*v, -48+5*j, 35-8*v, -48+8*j, '#ffe186', 2)
    elif t < -.28:
        _pose(p, guest, 13, 58-4*_ramp(t,-.55,-.28))
    elif t < .09:
        # Outstretched fingers on pose 24 are 30 px forward and 34 above
        # the floor. Rotate about the feet and bring them to the temple.
        touch = _ramp(t,-.28,0)
        _pose(p, guest, 24, lerp(54,x+30,touch), (y-6)*touch, -1, 20*touch)
    elif t < .54:
        _pose(p, guest, 9, 30+51*_ramp(t,.09,.54), -24*_jump(t,.09,.54),
              -1, 9*_jump(t,.09,.54))
    elif t < .73:
        _pose(p, guest, 10, 81)
    elif t < 1.32:
        _pose(p, guest, 7, 81, -2.5*sin(14*t)**2)
    elif t < 1.62:
        _pose(p, guest, 1, 81)
    elif t < 2.03:
        _pose(p, guest, 42, 81, -1, -1, -5)
        _sweat(p, 98, -60, t-1.62)
    elif t < 2.21:
        _pose(p, guest, 21 if t < 2.12 else 1, 81, side=1)
    else:
        _steps(p, guest, 81, 180, _ramp(t,2.21,3.12))
    if 0 <= t < .33:
        _gleam(p, x+16, y-47, 7*(1-t/.33))


def _lunch(p, t):
    """The captain's own roast, sampled at rest and tossed off the plate."""
    arrive = settle((t+2.4)/.39)
    p.save()
    p.translate(73, -1.6)
    p.scale(arrive, arrive)
    disk(p, (0, 0), 17, 2.05, QColor('#546085'), '#262337')
    disk(p, (0, -1.3), 17, 2.2, QColor('#e1e9f5'), '#627b96')
    disk(p, (0, -1.45), 13, 1.2, QColor('#94b6cf'))
    p.restore()
    if t >= .47:
        return
    u = _ramp(t,.05,.47)
    p.save()
    p.setClipRect(QRectF(30, -94, 115, 95), Qt.IntersectClip)
    p.translate(73+28*u, -12-31*u-18*_jump(t,.05,.47))
    p.scale(.87*arrive, .87*arrive)
    p.rotate(21+316*u)
    # At t=1 the existing treasure vignette has finished popping up.
    p.translate(-40, 54-2*sin(13))
    _roast(p, 1.)
    p.restore()
    if -1.8 < t < -.9:
        _gleam(p, 68, -18, 4*sin(pi*(t+1.8)/.9))


def _practice(p, guest, t):
    if not -2.4 < t < 3.0:
        return
    p.setOpacity(p.opacity()*(1-_ramp(t,2.56,2.98)))
    p.save()
    p.setOpacity(p.opacity()*_ramp(t,-2.13,-1.89)*(1-_ramp(t,2.18,2.47)))
    if t < -1.1:
        _steps(p, guest, 180, 102, _ramp(t,-2.13,-1.1))
    elif t < -.84:
        _pose(p, guest, 13, 102)
    elif t < -.43:
        _pose(p, guest, 32, 102)
    elif t < -.09:
        _pose(p, guest, 21, 102-23*_ramp(t,-.43,-.09))
    elif t < .24:
        _pose(p, guest, 10, 79, side=1)
    elif t < .47:
        _pose(p, guest, 32, 79+8*_ramp(t,.24,.47), side=1)
    elif t < 1.52:
        _pose(p, guest, 34 if .85<t<1.23 else 33, 87, side=1)
        _sweat(p, 105, -58, t-1.32)
    else:
        # The roast is baked into pose 33, so bound away still holding it.
        u = clamp((t-1.52)/.95)
        hop = _jump(t,1.52,1.83)+1.22*_jump(t,1.83,2.47)
        _pose(p, guest, 33, 87+88*u*u, -34*hop, 1, 8*hop)
    p.restore()
    _lunch(p, t)
    if .46 <= t < .78:
        _gleam(p, 108, -42, 5*sin((t-.46)*pi/.32))


def _meteor(p):
    rock = metal((-5,-6), 19, ('#fbaa45','#a7442a','#512233','#251830'))
    disk(p, (0,0), 13.7, 13.7, rock, '#ff9950')
    for a,b,r in ((3,5,4), (-6,-3,3), (7,-5,2), (-7,6,1.8)):
        disk(p, (a,b), r, .88*r, QColor('#f37c27'))
        disk(p, (a,b-.81), r, .85*r, QColor('#582539'))
    for a,b,c,d in ((-11,8,-3,2),(-3,2,-5,-9),(-3,2,5,-3),(5,-3,4,-11)):
        line(p, a,b,c,d,'#ff7626',1.65)
        line(p, a,b,c,d,'#ffdf78',.66)


def _flight(p, t):
    if not -1.48 < t < 0:
        return
    p.save()
    p.setOpacity(p.opacity()*_ramp(t,-1.48,-1.23))
    # The right edge meets the stretched fist at (88,-40) then travels
    # back to the sword at (52,-36) in a quarter second.
    incoming = t < -.25
    if incoming:
        u = (t+1.48)/1.23
        x, y = -39+114*u, -131+91*u*u
        direction = degrees(atan2(182*u,114))
    else:
        u = (t+.25)/.25
        x, y = 75-23*u, -40+4*u-4*_jump(u,0,1)
        direction = degrees(atan2(32*u-12,-23))
    p.translate(x,y)
    flare(p, 0,0,30, '#ff7624', .75)
    p.save()
    p.rotate(direction)
    for i in range(-2,3):
        end = 25+19*cos(i*.63)**2+4*sin(t*38+i)
        y = i*4.7
        for w, c, a in ((3.2,'#ff5e27',1), (1.28,'#ffdf68',.77)):
            line(p, -6,y, -end*a, y-2*cos(t*26+i), c, w)
    p.restore()
    p.rotate(t*(175 if incoming else -185))
    _meteor(p)
    p.restore()


def _split(p, t):
    if not 0 <= t < .96:
        return
    # Two complementary silhouettes split along the sword's diagonal.
    p.save()
    p.translate(52,-36)
    p.rotate(-46)
    for side in (-1,1):
        p.save()
        p.rotate(46)
        p.translate((19+56*t)*t*side, -113*t+135*t*t+side*18*t)
        p.rotate(-46+side*t*235)
        s = 1-_ramp(t,.41,.87)
        if s > .01:
            p.scale(s,s)
            p.setClipRect(QRectF(-16, -16 if side<0 else 0, 32, 16), Qt.IntersectClip)
            p.save()
            p.rotate(46)
            _meteor(p)
            p.restore()
            line(p, -13,0,13,0, '#ffb52e', 6)
            line(p, -13,0,13,0, '#ffffae', 3)
        p.restore()
    p.restore()


def _relay(p, guest, t, behind, tip):
    if not -2.4 < t < 3.1:
        return
    if not behind:
        _flight(p,t)
        burst(p, 88,-40, t+.25, '#ffb327', 29, 13, .36)
        burst(p, 52,-36, t, '#ffbc33', 31, 14, .6)
        if -.06 < t < .31:
            flash = _ramp(t,-.06,0)*(1-_ramp(t,.06,.31))
            p.setOpacity(p.opacity()*flash)
            for width, colour in ((5,'#1adfca'),(2,'#ebffff')):
                line(p, 24,-7,87,-72,colour,width)
            _gleam(p, 52,-36,12*flash)
            if tip:
                flare(p, *tip, 9, '#64ffdb', .8)
        return
    _split(p,t)
    p.setOpacity(p.opacity()*_ramp(t,-2.4,-2.1)*(1-_ramp(t,2.77,3.1)))
    if t < -1.91:
        _steps(p, guest, 179, 143, _ramp(t,-2.4,-1.91))
    elif t < -1.21:
        _pose(p, guest, 1 if t < -1.61 else 13, 143)
    elif t < -.71:
        _pose(p, guest, 23 if t < -.93 else 24, 143)
    elif t < -.43:
        _pose(p, guest, 25, 143)
    elif t < -.25:
        _pose(p, guest, 26 if t < -.34 else 27, 143+11.7*_ramp(t,-.43,-.25))
    elif t < -.13:
        _pose(p, guest, 28, 154.7)
    elif t < 0:
        _pose(p, guest, 27 if t < -.07 else 26, 154.7-16*_ramp(t,-.13,0))
    elif t < .53:
        _pose(p, guest, 29 if t < .19 else 13, 139)
    elif t < 1.36:
        _pose(p, guest, 31, 139, -18*_jump(t,.58,1.03)-6*_jump(t,1.03,1.32))
    elif t < 1.87:
        _pose(p, guest, 7, 139, -1.6*sin(14*t)**2)
    elif t < 2.39:
        _pose(p, guest, 21 if t < 2.02 else 8, 139, side=1)
    else:
        _steps(p, guest, 139, 180, _ramp(t,2.39,3.17))


def _tug(p, guest, base, tx, ty):
    """Hold the knuckles on the belt. Only the clear forearm span stretches."""
    key = 'frame-28'
    parts = guest.parts
    point = parts.point(key,'carry')
    if not point or not parts.can(key):
        return
    unit = guest.unit
    dx = tx-base-point[0]*unit
    dy = ty-(point[1]-10)*unit
    # The two seams are in sections that contain only arm. Reuse the
    # original highlight and shaded underside right up to the wrist.
    a, b = 26., 56.
    span = max(5., b-a+dx)
    p.save()
    p.translate(base,0)
    p.save()
    p.translate(a,0)
    p.shear(0,dy/span)
    p.scale(span/(b-a),1)
    p.translate(-a,0)
    p.setClipRect(QRectF(a-.4,-46,b-a+.8,12), Qt.IntersectClip)
    _pose(p,guest,28,0,side=1)
    p.restore()
    p.save()
    p.setClipRect(QRectF(-42,-96,a+42,100), Qt.IntersectClip)
    _pose(p,guest,28,0,side=1)
    p.restore()
    p.translate(dx,dy)
    p.setClipRect(QRectF(b,-49,32,18), Qt.IntersectClip)
    _pose(p,guest,28,0,side=1)
    p.restore()


def rescue(p, t, x, y, guest):
    """Pull the lost visitor back from his home portal, behind the hero."""
    if not 2.22 < t < 4.52 or guest is None or not guest.parts:
        return
    p.save()
    try:
        p.setRenderHint(QPainter.Antialiasing)
        p.setRenderHint(QPainter.SmoothPixmapTransform)
        p.setOpacity(p.opacity()*_ramp(t,2.22,2.33)*(1-_ramp(t,4.29,4.52)))
        if t < 2.34:
            _steps(p,guest,-85,-76,_ramp(t,2.22,2.34))
        elif t < 2.48:
            _pose(p,guest,24 if t<2.38 else 26 if t<2.43 else 27,-76,side=1)
        elif t < 3.51:
            pull = _jump(t,2.60,3.32)
            base = -76-7*pull
            if t < 2.60:
                # During the remote visit the actor's own x is still on
                # the other side. Aim for this screen's portal instead.
                u = _ramp(t,2.48,2.60)
                tx,ty = lerp(-31,47,u), lerp(-40,-32,u)
            else:
                let_go = _ramp(t,3.32,3.51)
                tx,ty = lerp(x-12,-31,let_go), lerp(y-32,-40,let_go)
            _tug(p,guest,base,tx,ty)
        elif t < 3.75:
            _pose(p,guest,27 if t<3.57 else 13,-76,side=1)
        elif t < 4.05:
            _pose(p,guest,7,-76,-2*sin((t-3.75)*pi/.15)**2,side=1)
        elif t < 4.30:
            _pose(p,guest,8 if t<4.22 else 21,-76,side=1)
        else:
            _steps(p,guest,-76,-89,_ramp(t,4.30,4.52))
    finally:
        p.restore()


def draw(p, kind, t, behind, x, y, tip, guest):
    """Draw in floor coordinates. A missing guest leaves solo actions untouched."""
    if guest is None or not guest.parts or (behind and kind != 'relay'):
        return
    p.save()
    try:
        p.setRenderHint(QPainter.Antialiasing)
        p.setRenderHint(QPainter.SmoothPixmapTransform)
        p.setClipRect(QRectF(-100,-182,307,186), Qt.IntersectClip)
        if kind == 'nap':
            _nap(p, guest, t, x, y)
        elif kind == 'practice':
            _practice(p, guest, t)
        elif kind == 'relay':
            _relay(p, guest, t, behind, tip)
    finally:
        p.restore()
