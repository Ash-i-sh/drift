"""A temporary, click-through second stage for companion visits."""
from math import ceil, cos, exp, pi, sin

from PySide6.QtCore import QPointF, QRect, QRectF, Qt
from PySide6.QtGui import QColor, QPainter, QPainterPath, QPen, QRadialGradient
from PySide6.QtWidgets import QApplication, QWidget

import native
from motion import clamp, lerp, smooth
from suit_fx import flare, line


_WINDOWS = {'lost':(-.32,2.88), 'grapple':(.60,3.16), 'petaljump':(.05,3.17), 'skybridge':(-.65,4.56),
            'ghostvisit':(.22,3.9), 'deepdive':(-.18,3.97)}
_GRIPS = ('frame-05','frame-06','frame-07','frame-08')


def edge_position(stage):
    """Aim toward the destination and keep room for a single-screen fallback."""
    actor = stage.hero
    crossing = stage.crossing or getattr(stage.i, 'crossing', None)
    other = crossing.destination() if crossing else None
    if other:
        side = 1 if other.availableGeometry().center().x() >= stage.i.scr.availableGeometry().center().x() else -1
    else:
        side = 1 if stage.right-actor.x >= actor.x-stage.left else -1
    unit = actor.u/3.1
    lo = stage.left + (62 if side>0 else 217)*unit
    hi = stage.right - (217 if side>0 else 62)*unit
    return side, clamp(actor.x,lo,hi) if lo <= hi else (lo+hi)/2


def seam(s):
    return (s.stage.right-s.x if s.side>0 else s.x-s.stage.left)/s.k


class Crossing:
    """Leave the main stage in charge of the clock and single-screen fallback."""
    def __init__(self, window, *, stage=None):
        self.window = window
        self.desktop = stage is not None
        self.stage = stage if self.desktop else window.stage
        self.actor = self.stage.c if self.desktop else window.actor
        self.guest = None

    def destination(self):
        """The desktop honors the same enabled and visible islands as Cast."""
        home = self.window.scr
        screens = QApplication.screens()
        if self.desktop:
            islands = self.stage.h.windows.values()
            visible = [i.scr for i in islands if i.isVisible()]
            if not self.stage.isVisible() or home not in visible:
                return None
            screens = [s for s in screens if s in visible]
        if home not in screens:
            return None
        # A mirrored pair can expose two screen objects at the same origin.
        origin = home.geometry().topLeft()
        center = home.availableGeometry().center()
        preferred = getattr(getattr(self.stage,'sprite_cues',None), 'dive_target', None)
        if preferred in screens and preferred != home and preferred.geometry().topLeft() != origin:
            return preferred
        return min((s for s in screens if s != home and s.geometry().topLeft() != origin),
                   key=lambda s: (s.availableGeometry().center()-center).manhattanLength(),
                   default=None)

    def sync(self):
        s = self.stage
        effect = s.clip_effect
        kind = getattr(effect, 'kind', None)
        if kind not in _WINDOWS:
            self.close()
            return
        other = self.destination()
        effect.remote = other is not None
        if other is None:
            self.close()
            return
        origin = self.window.scr.availableGeometry().center()
        if kind == 'grapple':
            parts = self.actor.parts
            effect.remote = any(parts.can(key) and parts.point(key,'grip') is not None
                                for key in _GRIPS)
            effect.remote_side = 1 if other.availableGeometry().center().x() >= origin.x() else -1
        start, end = _WINDOWS[kind]
        if not effect.remote or not start <= s.clock-effect.time < end:
            self.close()
            return
        if self.guest is not None and (self.guest.effect is not effect or self.guest.scr != other):
            self.close()
        if self.guest is None:
            self.guest = _Guest(self, other, effect)
        self.guest.position(other.availableGeometry(), origin)
        if not self.guest.isVisible():
            self.guest.show()

    def close(self):
        if self.guest is not None:
            self.guest.close()
            self.guest.deleteLater()
            self.guest = None


class _Guest(QWidget):
    """Paint only the small strip of desktop used by the visitor."""
    def __init__(self, crossing, screen, effect):
        super().__init__(None, Qt.Tool | Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint
                         | Qt.WindowTransparentForInput | Qt.WindowDoesNotAcceptFocus
                         | Qt.NoDropShadowWindowHint)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_TransparentForMouseEvents)
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        host = crossing.stage if crossing.desktop else crossing.window
        self.setAttribute(Qt.WA_DontShowOnScreen, host.testAttribute(Qt.WA_DontShowOnScreen))
        # PySide can parent the shared QScreen wrapper to a transient widget
        # when QWidget.screen() is queried. Retain the application-owned one.
        self.scr = screen
        self.setScreen(screen)
        native.overlay(self)
        self.effect = effect
        self.stage = crossing.stage
        self.parts = crossing.actor.parts
        # Only active during the crossing. Reuse the existing precise animation tick.
        self.stage.timer.timeout.connect(self.update)

    def position(self, area, origin):
        unit = self.stage.hero.u
        self.side = 1 if area.center().x() >= origin.x() else -1
        if self.effect.kind in ('grapple','skybridge','ghostvisit','deepdive'):
            w, h = min(area.width(), ceil(112*unit)), min(area.height(), ceil(76*unit)+2)
            x = area.left() if self.side > 0 else area.right()+1-w
        else:
            w, h = min(area.width(), ceil(78*unit)), min(area.height(), ceil(46*unit)+2)
            x = area.left() + (area.width()-w)*(3 if self.side > 0 else 7)//10
        rect = QRect(x, area.bottom()+1-h, w, h)
        if self.geometry() != rect:
            self.setGeometry(rect)

    def paintEvent(self, event):
        try:
            if not self.stage.failed:
                self.paint_effect()
        except Exception as ex:
            self.stage.fail(ex)

    def paint_effect(self):
        if self.stage.clip_effect is not self.effect:
            return
        t = self.stage.clock-self.effect.time
        unit = self.stage.hero.u
        with QPainter(self) as p:
            p.setRenderHints(QPainter.Antialiasing | QPainter.SmoothPixmapTransform)
            p.translate(0 if self.side > 0 else self.width(), self.height()-2)
            p.scale(self.side*unit, unit)
            if self.effect.kind == 'grapple':
                self.grapple(p,t)
                return
            if self.effect.kind in ('skybridge','ghostvisit','deepdive'):
                if self.effect.kind == 'ghostvisit':
                    from brook_crossing import guest
                elif self.effect.kind == 'deepdive':
                    from jinbe_crossing import guest
                else:
                    from steel_bridge import guest
                p.scale(1/3.1,1/3.1)
                guest(p,self.effect,t)
                return
            if self.effect.kind == 'petaljump':
                p.translate(self.width()/(2*unit),0)
                self.flowers(p,t)
                return
            p.translate(15, 0)
            _portal(p, t)
            if 0 <= t < 2.6:
                self.visitor(p, t)

    def grapple(self, p, t):
        # Reel in after the rider has travelled back across the display seam.
        if not .68 <= t < 3.14:
            return
        unit = self.stage.hero.u
        end = self.width()/unit-14
        high = min(61.,(self.height()-2)/unit-11)
        low = min(42.,high-6)
        flight = min(clamp((t-.68)/.19),clamp((3.14-t)/.18))
        hx = lerp(-7,end,flight)
        hy = -lerp(low,high,flight)-6*sin(pi*flight)
        # Accelerate down the cable on the return. Ease into the first stop.
        arrival = clamp((t-.89)/.50)
        depart = clamp((t-2.46)/.50)
        brake = max(0.,t-1.39)
        jiggle = exp(-4*brake)*sin(14*brake)
        slip = smooth((t-2.25)/.14)
        # The trolley reaches the near edge first. On the way back his feet
        # trail the pulley, so run it past the edge before ending the visit.
        stop = end-20
        x = stop*(1-(1-arrival)**1.7)-(stop+24)*depart**1.8+4*jiggle
        at = clamp(x/end) if end>0 else 0.
        y = -lerp(low,high,at)+(6+3*slip)*sin(pi*at)
        riding = .89 <= t < 2.96
        cord = QPainterPath(QPointF(-6,-low))
        if riding and x > 0:
            cord.lineTo(x,y)
        cord.lineTo(hx,hy)
        p.setBrush(Qt.NoBrush)
        for color, width in (('#442b1e',1.18),('#f9c36c',.65),('#fff2bf',.24)):
            p.setPen(QPen(QColor(color),width))
            p.drawPath(cord)
        _hook(p,hx,hy,t)
        if not riding:
            return
        if t<1.39 or t>=2.46:
            frame = 'frame-06'
        elif t<1.57:
            frame = 'frame-07'
        elif t<2.26:
            frame = 'frame-08'
        else:
            frame = 'frame-05'
        # Use the registered hand on every pose. Swing about the pulley while
        # braking, then give the visitor two beats to salute before slipping.
        if not self.parts.can(frame) or not self.parts.point(frame,'grip'):
            frame = next(k for k in _GRIPS if self.parts.can(k) and self.parts.point(k,'grip'))
        grip = self.parts.point(frame,'grip')
        p.translate(x,y)
        p.setBrush(QColor('#db8735'))
        p.setPen(QPen(QColor('#442b1e'),.55))
        p.drawEllipse(QPointF(),1.55,1.55)
        line(p,-.48,-.45,.47,-.45,'#fff5c7',.59)
        angle = 26*(1-arrival)-32*jiggle-23*depart+4*sin(t*12)
        p.save()
        p.rotate(angle)
        line(p,0,1,0,4.3,'#472d1d',1.2)
        line(p,0,1,0,4.3,'#ffd57e',.6)
        p.translate(-grip[0],4.3-grip[1])
        self.parts.draw(p,frame)
        p.restore()
        if 1.61<t<2.14:
            k = sin(pi*(t-1.61)/.53)
            _shine(p,10,7,k)
        if 2.24<t<2.66:
            k = sin(pi*(t-2.24)/.42)
            p.translate(11,7-2*k)
            p.rotate(14)
            p.scale(k,k)
            for color, width in (('#4e1d27',3.),('#ffcf51',1.8)):
                line(p,0,-4,0,-.5,color,width)
                line(p,0,2.6,0,2.65,color,width)

    def flowers(self,p,t):
        # Keep depth order through the bloom. The visitor owns no separate timer.
        enter = smooth((t-.40)/.48)
        leave = smooth((t-2.37)/.48)
        visible = enter*(1-leave)
        gust = min(smooth((t-.05)/.37),smooth((3.17-t)/.34))
        flare(p,0,-13,21,'#ff6497',gust*(.6-.48*visible))
        _spiral(p,t,visible,gust,True)
        if visible:
            if t<.89 or t>=2.31:
                # Unfold and recross the arms as the petals open and close.
                n = 27+min(3,int(4*visible))
            elif t<1.09:
                n = 30
            elif t<1.73:
                n = 3
            elif t<1.89:
                n = 4
            else:
                n = 65 if t<1.96 else 66 if t<2.04 else 67 if t<2.24 else 68
            key=f'frame-{n:02d}'
            if not self.parts.can(key):
                key=(self.parts.motion.get('idle') or ('frame-01',))[0]
            p.save()
            p.setOpacity(visible)
            p.translate(0,-self.stage.hero.foot-3.3*(1-visible))
            self.parts.draw(p,key)
            p.restore()
            if 1.11<t<1.52:
                _shine(p,9,-22,sin((t-1.11)*pi/.41))
            if 2.045<t<2.24:
                _shine(p,3.4,-20.4,.39*sin((t-2.045)*pi/.195))
        _spiral(p,t,visible,gust,False)

    def visitor(self, p, t):
        # Two strides either way. Change frames by travel distance, including
        # deceleration at the stop and acceleration on the way back.
        face = 1 if t < 1.67 else -1
        travel = min(t, 2.6-t)
        if t < .82 or t >= 1.78:
            u = travel/.82
            distance = 48*(u if u < .8 else .9-(1-u)**2/.4)/.9
            pose, progress = 'walk', (distance/24) % 1
        else:
            distance = 48
            for start, end, pose in ((.82,.94,'idle'), (.94,1.30,'map'),
                                     (1.30,1.55,'puzzled'), (1.55,1.67,'front'),
                                     (1.67,1.78,'idle')):
                if t < end:
                    progress = clamp((t-start)/(end-start))
                    break
        motion = self.parts.motion
        frames = motion.get(pose) or motion.get('idle') or ('frame-01',)
        frame = frames[min(int(progress*len(frames)),len(frames)-1)]
        # The glowing rim occludes the trailing foot on exit and leads the
        # character back in along the same curve on the return.
        radius = _radius(t)
        threshold = QPainterPath(QPointF(0,-46))
        threshold.lineTo(0,-27)
        threshold.arcTo(QRectF(-radius,-27,2*radius,26),90,-180)
        threshold.lineTo(0,0)
        threshold.lineTo(63,0)
        threshold.lineTo(63,-46)
        threshold.closeSubpath()
        p.setClipPath(threshold)
        p.translate(distance-9, 0)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(3,16,20,70))
        p.drawEllipse(QPointF(0,-.4), 6.1, .65)
        if 1.13 < t < 1.67:
            _question(p, t-1.13, self.side)
        p.scale(face, 1)
        p.translate(0, -self.stage.hero.foot)
        self.parts.draw(p, frame)


def _spiral(p,t,visible,gust,behind):
    from petal_fx import petal, whirl
    # Match the bloom on the home display. Flower effects use a 3.1 px unit.
    p.save()
    p.scale(1/3.1,1/3.1)
    whirl(p,0,t-.05,behind,reverse=True)
    whirl(p,0,t-2.25,behind)
    p.restore()
    # A few petals circle the visitor between the two whirlwinds.
    p.save()
    for i in range(14):
        u=(i*.618034+t*.57)%1
        a=2*pi*(i*.279+t*.69+.39*u)
        z=sin(a)
        if (z<0)!=behind:
            continue
        x=(9+11*sin(pi*u))*cos(a)+1.65*sin(2*i+t*3)
        y=-1-u*37+z*1.3
        alpha=gust*sin(u*pi)**.6*(1-visible*(.4 if behind else .64))
        p.setOpacity(alpha)
        petal(p,x,y,i,1.3*i+4*t+.7*cos(a),(1+.18*z)*(1.3+.2*(i%4)))
    p.restore()


def _shine(p,x,y,k):
    flare(p,x,y,6*k,'#ffce66')
    for dx,dy in ((3*k,0),(0,4*k)):
        line(p,x-dx,y-dy,x+dx,y+dy,'#ffffdd',1.15*k)


def _hook(p,x,y,t):
    p.save()
    p.translate(x,y)
    p.rotate(-14 if t<2.96 else -14+230*(t-2.96))
    # Twin steel barbs and a brass ferrule.
    for col,w in (('#25314b',2.3),('#d7f1ff',1.12)):
        line(p,-4,0,4,0,col,w)
        for sign in (-1,1):
            line(p,4,0,.3,sign*3.1,col,w)
            line(p,.3,sign*3.1,-1,sign*2.5,col,w)
    line(p,-2,-1,-2,1,'#eca339',1.55)
    if .87<t<1.25:
        r = (t-.87)/.38
        for i in range(5):
            a = 2*pi*i/5
            d = 5+4*r
            _shine(p,d*cos(a),d*sin(a),.65*sin(pi*r))
    p.restore()


def _radius(t):
    return 6.5*(1+.045*sin(8*t))


def _portal(p, t):
    opening = smooth(min((t+.32)/.32, (2.88-t)/.28, 1.))
    if opening <= 0:
        return
    p.save()
    p.translate(0, -14)
    p.scale(opening*_radius(t)/6.5, .46+.54*opening)
    p.setOpacity(opening)
    halo = QRadialGradient(0,0,1.65)
    for stop, rgba in ((0,'#f0081b21'), (.45,'#fa043e39'), (.57,'#ff00ac81'),
                       (.62,'#ffbbffeb'), (.70,'#8726fac4'), (1,'#0000e59f')):
        halo.setColorAt(stop,QColor(rgba))
    p.setPen(Qt.NoPen)
    p.setBrush(halo)
    p.save()
    p.scale(6.5,13)
    p.drawEllipse(QPointF(),1.65,1.65)
    p.restore()
    for i in range(18):
        phase = (i*.618+t*.87)%1
        angle = i*2*pi/18 + 1.95*t
        glow = sin(pi*phase)
        p.setBrush(QColor('#ffdf7b' if i%3 else '#fff6ce'))
        p.setOpacity(glow*opening)
        x, y = (6.5+4*phase)*cos(angle), (13+4*phase)*sin(angle)-3*phase
        p.drawEllipse(QPointF(x,y), .43*glow, .62*glow)
    p.restore()


def _question(p, age, side):
    p.save()
    p.translate(6,-29-2*smooth(age/.14))
    p.setOpacity(min(smooth(age/.1),smooth((.54-age)/.10)))
    p.scale(side,1)
    p.rotate(11+7*sin(15*age))
    mark = QPainterPath(QPointF(-1.7,-1))
    mark.cubicTo(-1.6,-4, 2.5,-3.4, 1.5,-1)
    mark.cubicTo(1.2,-.3,0,-.2,0,1)
    mark.moveTo(0,2.9)
    mark.lineTo(0,3)
    p.setBrush(Qt.NoBrush)
    for width, color in ((2.15,'#083329'),(1.13,'#ffe788')):
        p.setPen(QPen(QColor(color),width,Qt.SolidLine,Qt.RoundCap))
        p.drawPath(mark)
    p.restore()
