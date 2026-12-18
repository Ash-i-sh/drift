"""The little doctor's visitors. Cues and positions share the lead actor's clock."""
from math import cos, pi, sin

from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QColor, QPainter

from crew_fx import _jump, _pose, _ramp, _sweat, _tug
from motion import clamp, lerp, settle
from navigator_guests import _heart, _walk
from suit_fx import burst, flare, line, tile
from suit_views import disk, metal, panel
from treasure_fx import _gleam, _wash


_WINDOWS = {'ballthief':(-2.5, 4.1), 'praise':(-2., 4.),
            'candyfloss':(-2., 4.), 'tinyride':(-2.1, 4.2)}
# Local position of the Rumble Ball on the pose just before the release.
BALL = (19.7, -31.)


def _steal(p, t, behind, tip, captain):
    """An elastic reach, a fumble off the hat and a final catch."""
    a, b = tip if tip and -.75 <= t < 0 else BALL
    reach = _ramp(t, -.54, 0)*(1-_ramp(t, .07, .35))
    hand = lerp(66, a+4, reach), lerp(-40, b-1, reach)
    run = _ramp(t, 1.28, 2.44)
    if behind:
        if not captain:
            return
        if t < -1.47:
            _walk(p, captain, 183, 122, _ramp(t, -2.5, -1.47))
        elif t < -.54:
            _pose(p, captain, 69 if t < -.96 else 32, 122)
        elif t < .35 and captain.parts.can('frame-28') and captain.parts.point('frame-28','carry'):
            p.save()
            p.translate(122, 0)
            p.scale(-1, 1)
            _tug(p, captain, 0, 122-hand[0], hand[1])
            p.restore()
        elif t < 1.28:
            hop = _jump(t, .71, 1.04)
            _pose(p, captain, 32 if t < .65 else 9 if hop else 10, 122, -12*hop)
        elif t < 2.44:
            _walk(p, captain, 122, 179, run)
        elif t < 2.96:
            _pose(p, captain, 68, 179, -9*_jump(t, 2.44, 2.92))
        elif t < 3.41:
            _pose(p, captain, 13, 179)
            _sweat(p, 190, -53, t-2.98)
        else:
            _pose(p, captain, 53, 179, -2*sin(18*t)**2)
        return
    if t < 0:
        if -.82 < t < -.18:
            _gleam(p, a-2, b-3, 5*_jump(t, -.82, -.18))
        return
    if t >= 3.03:
        burst(p, 105+BALL[0], BALL[1], t-3.03, '#ffc745', 20, 10, .34)
        return
    if t < .35:
        x, y = hand[0]-4, hand[1]+1
    else:
        # Arc endpoints fall on the outstretched hand, hat brim, floor, then hoof.
        hops = ((.35, .86, 62, -39, 98, -62, 22),
                (.86, 1.26, 98, -62, 122, -66, 37),
                (1.26, 1.98, 122, -66, 183, -5, 56),
                (1.98, 2.58, 183, -5, 151, -5, 53),
                (2.58, 3.03, 151, -5, 105+BALL[0], BALL[1], 28))
        for t0, t1, x0, y0, x1, y1, lift in hops:
            if t < t1:
                u = (t-t0)/(t1-t0)
                x, y = lerp(x0, x1, u), lerp(y0, y1, u)-lift*_jump(t, t0, t1)
                break
    for cue, tx, ty in ((.86,98,-62), (1.26,122,-66), (1.98,183,-5), (2.58,151,-5)):
        burst(p, tx, ty, t-cue, '#ffdc6a', 14, 7, .28)
    flare(p, x, y, 12, '#ffc32a', .85)
    disk(p, (x,y), 4.5, 4.5, metal((x-1.2,y-2), 7,
         ('#fffdd4','#ffda35','#ec8304','#b95316')), '#682d1b')
    disk(p, (x-1.2,y-2), .94, .85, QColor('#fffef0'))


def _applause(p, t, guest, left):
    if not guest:
        return
    near, far = (-68, -102) if left else (76, 166)
    approach = -1.13 if left else -.91
    if t < approach:
        _walk(p, guest, far, near, _ramp(t, -2., approach))
    elif t < 3.28:
        beat = (t-approach)/.46
        pulse = beat % 1.
        # Gently offset the beats so the two guests take turns cheering.
        if t < -.32:
            f = 3 if left else 69
        elif t < 2.58:
            f = (93 if pulse < .55 else 44) if left else (32 if pulse < .55 else 31)
        else:
            f = 4 if left else 7
        lift = 5*_jump(pulse, .44, 1.) if -.32 <= t < 2.58 else 1.6*sin(10*t)**2
        _pose(p, guest, f, near, -lift, 1 if left else -1)
        if -.32 < t < 2.58 and pulse < .42:
            x = near+(18 if left else -14)
            for j in (-1,0,1):
                d = 1 if left else -1
                line(p, x+d*(2+8*pulse), -38+5*j, x+9*d,
                     -38+8*j, '#ffea88', 2.2-4*pulse)
    else:
        _walk(p, guest, near, far, _ramp(t, 3.28, 4.))


def _praise(p, t, behind, x, y, captain, sniper):
    if behind:
        _applause(p, t, sniper, True)
        _applause(p, t, captain, False)
        return
    # Each admirer gives half the praise. Their hearts meet above the doctor.
    for j in range(3):
        delay = -.83+j*.98
        for side in (-1,1):
            u = (t-delay)/.79
            if 0 < u < 1:
                tx = lerp(-60 if side < 0 else 69, x, u)
                ty = lerp(-78, y-84, u)-31*_jump(u, 0, 1)
                _heart(p, tx, ty, 6.8*settle(u*3.2))
        a = t-delay-.79
        if 0 < a < 1.06:
            _heart(p, x, y-84-49*a, 12*settle(a/.34)*(1-_ramp(a,.48,1.06)))
            burst(p, x, y-84, a, '#ffd98a', 22, 9, .39)
    if -.22 < t < 2.89:
        for i in range(6):
            _gleam(p, x+(-1)**i*(28+7*cos(5*t+i)),y-12-10*i,3.7*max(0,sin(7*t+i)))


def _puff(p, x, y, radius):
    """A single tuft of spun sugar with a scalloped edge."""
    if radius <= .05:
        return
    p.save()
    p.translate(x, y)
    p.scale(radius, radius)
    for j in range(7):
        a = j*2*pi/7
        c = .67*cos(a), .77*sin(a)
        disk(p, c, .5, .52, QColor('#b23c6b'))
    for j in range(7):
        a = j*2*pi/7
        c = .67*cos(a), .77*sin(a)
        disk(p, c, .43, .45, metal((c[0]-.1,c[1]-.13),.71,
                                      ('#fff9f6','#ffbdde','#f469a5')))
    disk(p, (0,0), .85, .95, metal((-.33,-.45),1.54,
                                   ('#fffaf6','#ffbddc','#f488b0')))
    p.restore()


def _sugar(p, t, behind, tip, chef):
    take = _ramp(t, -.79, 0.)
    back = _ramp(t, .48, 1.09)
    base = 96-29*take+29*back
    if behind:
        if chef:
            if t < -1.24:
                _walk(p, chef, 172, 96, _ramp(t, -2., -1.24))
            elif t < 1.23:
                _pose(p, chef, 41 if t < -.79 else 42, base, 0, tilt=-5*take*(1-back))
            else:
                laugh = _jump(t, 2.18, 2.56)
                _pose(p, chef, 43 if t < 2.18 else 45 if laugh else 48,
                      base, -10*laugh-1.3*sin(16*t)**2)
        return
    # Sugar holds on to the muzzle, spins into a thread, then snaps back.
    mx,my = tip if tip and -.83<=t<2.25 else (8.,-31.)
    if -1.24 < t < 1.2:
        appear = settle((t+1.24)/.44)
        hold = take*(1-back)
        ax = base-29-8*hold
        ay = -43+3*hold
        cx = lerp(ax-5, mx+10, hold)
        cy = lerp(ay-21, my-2, hold)
        p.save()
        p.setOpacity(p.opacity()*(1-_ramp(t,.87,1.2)))
        if not chef:
            # A counter-top sugar spinner feeds the stick in the solo clip.
            tile(p,ax-13,-17,26,17,4,'#ef5c80','#3c3348')
            for offset in (-9,-1,7):
                line(p,ax+offset,-3,ax+offset+2,-14,'#ffece8',2.8)
            for c,w in (('#34324d',4),('#9fe6ed',2)):
                line(p,ax,-18,ax,ay,c,w)
            disk(p,(ax,-18),17,5,QColor('#f8eeef'),'#352c40')
            disk(p,(ax,-18),14,3,QColor('#e44687'))
            _puff(p, ax+9*cos(13*t),-19,3.3)
        line(p, ax, ay, cx, cy, '#703441', 2.9)
        line(p, ax, ay, cx, cy, '#fff1bf', 1.72)
        for i in range(2,8,2):
            line(p,lerp(ax,cx,i/10),lerp(ay,cy,i/10),
                 lerp(ax,cx,(i+1)/10),lerp(ay,cy,(i+1)/10),'#f95d81',1.74)
        _puff(p, cx, cy, appear*(12-5*_ramp(t,.06,.58)))
        if .47 < t < .94:
            for j in range(3):
                line(p, mx+3, my+3-j*2, cx, cy+4-3*j, '#ffccdf', .95)
        p.restore()
    if 0 < t < 2.26:
        s = settle(t/.52)*(1-_ramp(t,2.15,2.26))
        for j in (-1,1):
            _puff(p,mx+j*4.8*s,my+1+.65*sin(16*t+j),5.1*s)
        _heart(p, mx+19, my-36-22*t, 7*_jump(t,.31,1.71))
    burst(p, mx, my+2, t-2.2, '#ffbddd', 37, 15, .52)
    for i in range(8):
        a = (t-2.18-i*.024)/1.19
        if 0. < a < 1.:
            _puff(p, 8+(-1)**i*(19+11*(i%3))*a, -31+29*a-(23+5*i)*_jump(a,0,1),
                  (1.6+i%3)*(1-a*a))


def ride(t):
    """Feet follow the exact same footfalls as the two stretcher handles."""
    x = 108*_ramp(t, .68, 2.64)
    stride = x/27
    up = _ramp(t, 0, .58)*(1-_ramp(t, 2.7, 3.25))
    return x, -(27+3*sin(pi*stride)**2)*up-3*_jump(t,.24,.56)


def _porter(p, t, actor, x, left):
    if not actor:
        return
    dx = -45 if left else 45
    if t < -.41:
        _walk(p, actor, -99 if left else 148, dx, _ramp(t,-2.1,-.41))
    elif t < .66 or t >= 2.64:
        knee = _ramp(t,.02,.44)*(1-_ramp(t,2.85,3.18))
        stand = knee > .65
        if t > 3.33:
            f = 2 if left else 7
        elif stand:
            f = 1
        else:
            f = 10
        _pose(p, actor, f, x+dx, -1.7*sin(12*t)**2, side=1 if left else -1)
    else:
        # Both walkers face the same direction as the departing stretcher.
        _walk(p, actor, dx, dx+108, x/108)


def _ride(p, t, behind, x, y, captain, sniper):
    if behind:
        _porter(p, t, sniper, x, True)
        _porter(p, t, captain, x, False)
    appear = _ramp(t,-.86,-.19)*(1-_ramp(t,3.26,3.82))
    if not appear:
        return
    p.save()
    p.translate(x, y)
    p.scale(appear, appear)
    if behind:
        # Auto-deploying wheels keep the cot grounded with one or both porters absent.
        if y < -7:
            for end in (-1,1):
                line(p,-end*14,1,end*14,-y-4,'#2b2440',3.5)
                line(p,-end*14,1,end*14,-y-4,'#87ccd2',1.65)
                disk(p,(end*14,-y-4),4,4,QColor('#182232'),'#8bb3c3')
                disk(p,(end*14,-y-4),1.6,1.6,QColor('#f1d68a'))
        hold = _ramp(t,-.35,-.11)*(1-_ramp(t,3.21,3.42))
        for end, guest in ((-1,sniper),(1,captain)):
            if guest and hold:
                span = end*(26+16*hold)
                line(p, end*19, 1, span, 0, '#1a2343', 4)
                line(p, end*19, .4, span, -.6, '#fcad59', 2.3)
                line(p, span-end*6, .4, span, -.6, '#814137', 2.3)
        tile(p, -26, -4, 52, 7, 3, '#8ef4ea', '#204765')
        line(p, -22, -3, 22, -3, '#fafffa', 1.4)
    else:
        # The blanket folds over the near side of the gurney.
        width = clamp(-y/12)
        tile(p, -26, -1, 52, 4, 1.9, '#157685', '#12334d')
        if width > .01:
            p.scale(1, width)
            panel(p, _wash(0,11,('#fffcf7','#c0eaf4')),(-18,-1),
                  (-12,0,11,0,18,-1),(15,8),(6,12,-6,12,-15,8),edge='#184661')
            line(p,0,2,0,8,'#f3405b',2.85)
            line(p,-3,5,3,5,'#f3405b',2.85)
    p.restore()
    if not behind:
        for i in range(4):
            a = (t-.68-.42*i)/.54
            if 0<a<1:
                _heart(p,x-17,y-25-a*19,4*sin(pi*a))


def draw(p, kind, t, behind, dx, dy, tip, luffy, usopp, sanji):
    window = _WINDOWS.get(kind)
    if not window or not window[0] < t < window[1]:
        return
    start, end = window
    p.save()
    try:
        p.setRenderHint(QPainter.Antialiasing)
        p.setRenderHint(QPainter.SmoothPixmapTransform)
        p.setClipRect(QRectF(-115,-192,330,196), Qt.IntersectClip)
        p.setOpacity(p.opacity()*_ramp(t,start,start+.23)*(1-_ramp(t,end-.26,end)))
        if kind == 'ballthief':
            _steal(p,t,behind,tip,luffy)
        elif kind == 'praise':
            _praise(p,t,behind,dx,dy,luffy,usopp)
        elif kind == 'candyfloss':
            _sugar(p,t,behind,tip,sanji)
        else:
            _ride(p,t,behind,dx,dy,luffy,usopp)
    finally:
        p.restore()

