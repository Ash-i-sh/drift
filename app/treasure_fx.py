"""The dotted map, buried chest and its edible prize, sampled at the lid cue."""
from math import cos, pi, sin

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QLinearGradient, QPainter, QPainterPath, QPen

from motion import clamp, settle, smooth
from suit_fx import flare, line
from suit_views import disk, metal, panel


_EDGE = '#482233'
_BRASS = ('#fff6ab', '#ffc34a', '#b55418', '#ffe988')


def _wash(y, height, colours):
    g = QLinearGradient(0, y, 0, y + height)
    for i, col in enumerate(colours):
        g.setColorAt(i/(len(colours)-1), QColor(col))
    return g


def _box(p, x, y, w, h, fill, radius=1., edge=_EDGE):
    p.setBrush(fill)
    p.setPen(QPen(QColor(edge), .8) if edge else Qt.NoPen)
    p.drawRoundedRect(QRectF(x, y, w, h), radius, radius)


def _gleam(p, x, y, r):
    if r < .05:
        return
    flare(p, x, y, 1.9*r, '#ffad24', .72)
    panel(p, QColor('#fffddb'), (x, y-r), (x+.14*r, y-.19*r), (x+.77*r, y),
          (x+.14*r, y+.19*r), (x, y+r), (x-.14*r, y+.19*r), (x-.77*r, y),
          (x-.14*r, y-.19*r), edge=None)


def _route_points():
    # Lay out the trail by arc length so dots stay evenly spaced around the loop.
    route = QPainterPath(QPointF(15, -12))
    route.cubicTo(34, -10, 49, -80, 65, -50)
    route.cubicTo(77, -28, 44, -33, 61, -56)
    route.cubicTo(75, -73, 103, -35, 46, -9)
    length = route.length()
    return tuple(route.pointAtPercent(route.percentAtLength(min(length, d)))
                 for d in range(0, int(length)+7, 6))


_ROUTE = _route_points()


def _map(p, t):
    u = smooth((t+2.40)/1.17)
    end = u*(len(_ROUTE)-1)
    p.save()
    p.setOpacity(p.opacity()*smooth((-t-.94)/.22))
    for pt in _ROUTE[:int(end)]:
        disk(p, (pt.x(), pt.y()), 1.45, 1.45, QColor('#ffeb98'), _EDGE)
    i = min(int(end), len(_ROUTE)-2)
    pt = _ROUTE[i]+(_ROUTE[i+1]-_ROUTE[i])*(end-i)
    _gleam(p, pt.x(), pt.y(), 4*sin(pi*u))
    for i in (0, 1):
        a = smooth((t+1.32-i*.08)/.10)
        if a:
            x = 6 if i else -6
            for col, width in ((_EDGE, 4), ('#ff4937', 2.6)):
                line(p, 40+x, -9, 40+x*(1-2*a), -9+8*a, col, width)
    p.restore()


def _sand(p, age):
    if not 0 <= age < .76:
        return
    for i in range(18):
        u = (age-.016*(i % 7))/(.43+.18*sin(i*72)**2)
        if 0 < u < 1:
            x = (14+(7+12*cos(i*13)**2)*u)*(1 if i % 2 else -1)
            y = -1-(19+41*sin(i*37)**2)*u*(1-u)
            r = (.88+.55*sin(i*9))*(1-u*u)
            disk(p, (x, y), r, r*.81, QColor(('#e59742', '#ffe09d', '#bd6234')[i % 3]))


def _lid(p, a):
    # Front lip pivots about the back hinge. Its underside becomes visible
    # as the curved wooden top rolls out of view.
    lip = -17+4*cos(a)-14*sin(a)
    if lip < -17:
        h = -17-lip
        _box(p, -16.2, lip, 32.4, h, _wash(lip, h, _BRASS))
        if h > 3:
            _box(p, -14.3, lip+1.5, 28.6, h-2.2,
                 _wash(lip+1.5, h, ('#772334', '#361b2b', '#9c3837')))
    height = max(0, 10*cos(a)+1.8*sin(a))
    if height > .3:
        p.save()
        p.translate(0, lip)
        p.scale(1, height/10)
        panel(p, _wash(-10, 10, ('#ffca65', '#c85320', '#702632', '#401526')),
              (-16.7, 0), (-16.7, -7, -15.4, -10, -11, -10), (11, -10),
              (15.4, -10, 16.7, -7, 16.7, 0), edge=_EDGE)
        line(p, -15, -5.8, 15, -5.8, '#823022', .74)
        line(p, -15, -5.2, 15, -5.2, '#f58238', .48)
        for x in (-13, 13):
            _box(p, x-1.8, -10, 3.6, 10, _wash(-10, 10, _BRASS))
        p.restore()
    _box(p, -17, lip-1.3, 34, 2.1, _wash(lip-1.3, 2.1, _BRASS), .65)


def _chest(p, t):
    angle = 2.02*settle(t/.49)
    brass = _wash(-13, 13, _BRASS)
    _box(p, -16.6, -17, 33.2, 17, brass, 2)
    if angle > 1.15:
        _lid(p, angle)
    _box(p, -15.5, -17, 31, 5, QColor('#4b1630'))
    for i in range(10):
        x = 2.85*i-12.9
        y = -14.6-1.25*sin(i*14)**2
        disk(p, (x, y), 2.45, 1.6, _wash(y-1.6, 3.2, _BRASS), '#b85c17')
    for x, col in ((-8, '#24dfed'), (5, '#ff567c')):
        panel(p, QColor(col), (x-2, -15), (x-1, -17), (x+1, -17), (x+2, -15),
              (x, -13), edge='#852537')
    _box(p, -16, -13, 32, 12, _wash(-13, 12, ('#e68a30', '#a74226', '#6c2430')))
    for y in (-8.9, -5):
        line(p, -15.5, y, 15.5, y, '#642127', .85)
        line(p, -14, y+.66, 14, y+.66, '#e98142', .47)
    for x in (-13, 13):
        _box(p, x-1.8, -13, 3.6, 12.6, brass)
        for y in (-9.3, -3.8):
            disk(p, (x, y), .72, .72, QColor('#683020'))
    _box(p, -16.7, -2.25, 33.4, 2, brass, .7)
    if angle <= 1.15:
        _lid(p, angle)
    _box(p, -4, -13.9, 8, 7.7, _wash(-14, 8, _BRASS), 2)
    disk(p, (0, -11.1), 1.36, 1.36, QColor('#42202b'))
    line(p, 0, -11, 0, -8.5, '#42202b', 1.4)
    if t > 0:
        r = 21*smooth(t/.11)
        flare(p, 0, -18, r, '#ffbe27', .4+.6*smooth(1-t/.58))
        for i in range(3):
            _gleam(p, (i-1)*12, -16.4-i % 2*3, 3.8*max(0, sin(7*t-i*2.1))**5)


def _coins(p, t):
    for i in range(10):
        a = t-i*.05
        u = a/(.83+.18*sin(i*8)**2)
        if 0 < u < 1:
            x = (1 if i % 2 else -1)*(6+(13+14*cos(i*18)**2)*u)
            y = -16+14*u-(132+76*sin(i*41)**2)*u*(1-u)
            r = 3.1*smooth(u/.12)*smooth((1-u)/.17)
            p.save()
            p.translate(x, y)
            p.rotate(37*sin(7*a+i))
            p.scale(r*(.18+.82*abs(cos(a*13+i))), r)
            disk(p, (0, 0), 1, 1, QColor('#a84b23'))
            disk(p, (-.03, -.1), .91, .91, _wash(-1, 2, _BRASS))
            disk(p, (-.03, -.1), .56, .56, QColor('#e99423'))
            p.restore()


def _roast(p, t):
    # Pop up, hover, then arc to the waiting mouth. Keep the bone ends
    # readable against both dark and light wallpaper at the native size.
    if not .07 < t < 1.55:
        return
    launch = settle((t-.07)/.66)
    fly = smooth((t-1.02)/.34)
    size = launch*smooth((1.55-t)/.21)
    p.save()
    p.translate(40-35*fly, -18-36*launch+2*sin(13*t)*(1-fly)+9*fly-42*fly*(1-fly))
    p.rotate(-25+9*sin(9*t)+38*fly)
    p.scale(size, size)
    flare(p, 0, 0, 23, '#ffcf44', .57)
    bone = _wash(-2, 4, ('#fffdf0', '#fff1b4', '#c78a58'))
    _box(p, -14.4, -1.9, 28.8, 3.8, bone)
    for x in (-14, 14):
        for y in (-1.43, 1.43):
            disk(p, (x, y), 2.3, 2.28, QColor('#fff3c2'), _EDGE)
        disk(p, (x, 0), 2.15, 2., QColor('#fff3c2'))
    glaze = metal((-3.5, -4.6), 13, ('#ffd264', '#e47120', '#ac3820', '#661829', '#301326'))
    _box(p, -9.5, -8.25, 19, 16.5, glaze, 6)
    for x in (-5, -.5, 4):
        line(p, x, -5.9, x+2.25, -.2, '#8d3020', 1.35)
        line(p, x-.8, -5.3, x+.52, -2, '#ffc44f', .75)
    line(p, -6.9, -3.5, -6.1, -5, '#ffe9a6', 1.1)
    _gleam(p, 8.4, -6, 4.4*max(0, sin(8*t+.4)))
    p.restore()


def treasure(p, t):
    """Draw at the hero's feet, in logical pixels with positive X forward."""
    if not -2.4 < t < 3.55:
        return
    p.save()
    try:
        p.setRenderHint(QPainter.Antialiasing)
        if t < -.94:
            _map(p, t)
        if t < -1.02:
            return
        p.save()
        p.translate(40, 0)
        p.setClipRect(QRectF(-40, -119, 92, 120), Qt.IntersectClip)
        p.setOpacity(p.opacity()*smooth((3.55-t)/.43))
        lift = settle((t+1.02)/.49)
        sink = smooth((t-2.60)/.81)
        shake = sin(t*58)*smooth((t+.46)/.12)*smooth(-t/.08)
        p.save()
        p.translate(shake, 25*(1-lift)+36*sink)
        p.rotate(shake*3)
        _chest(p, t)
        p.restore()
        _sand(p, t+1.02)
        _sand(p, t-2.68)
        _coins(p, t)
        p.restore()
        _roast(p, t)
    finally:
        p.restore()
