"""The ball of `screen_play.fetch`: a glossy beach ball that rolls, stretches in the air and flattens when it lands.

The panels turn with the ball while the light stays where it is. Everything follows the clock of the stage."""
from collections import deque
from math import atan2, cos, degrees, exp, hypot, pi, radians, sin
from types import SimpleNamespace
from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import (QBrush, QColor, QImage, QLinearGradient, QPainter, QPainterPath, QPen,
                           QRadialGradient, QTransform)
from cast import Thing
from motion import clamp, lerp, smooth

PANELS = ('#ff6257', '#fff6e6', '#ffb52e', '#fff6e6', '#24b5a4', '#fff6e6')
TRAIL = .17     # seconds
SHADE = 150     # so close to the floor it has a shadow
SIZE = 144
_skin = {}


def skin(size):
    """The panels without light, `size` pixels wide: a sphere seen from beside its cap."""
    if 0 not in _skin:
        raw = QImage(SIZE,SIZE,QImage.Format_ARGB32_Premultiplied)
        raw.fill(0)
        tones = [QColor(c) for c in PANELS]
        seam = [QColor(c).darker(122).rgb() for c in PANELS]
        plain = [c.rgb() for c in tones]
        cap,rim = QColor('#fff6e6').rgb(),QColor('#d9cdb8').rgb()
        tilt = radians(52)
        a,b = cos(tilt),sin(tilt)
        for j in range(SIZE):
            y = (j+.5)/SIZE*2-1
            for i in range(SIZE):
                x = (i+.5)/SIZE*2-1
                q = x*x+y*y
                # A little over the edge, which is cut off smoothly later.
                z = (1-q)**.5 if q < 1 else 0.
                if q > 1.09:
                    continue
                pole,side = z*a-y*b,z*b+y*a
                if pole > .955:
                    raw.setPixel(i,j,cap if pole > .967 else rim)
                    continue
                turn = (atan2(side,x)/(2*pi)+.04)%1*6
                n = int(turn)%6
                near = min(turn%1,1-turn%1)*max(.05,(1-min(1.,pole*pole))**.5)
                raw.setPixel(i,j,(seam if near < .028 else plain)[n])
        _skin[0] = raw
    if size not in _skin:
        if len(_skin) > 6:
            for k in [k for k in _skin if k]:
                del _skin[k]
        _skin[size] = _skin[0].scaled(size,size,Qt.IgnoreAspectRatio,Qt.SmoothTransformation)
    return _skin[size]


class Ball(Thing):
    def __init__(self, stage, x, y):
        super().__init__(stage,SimpleNamespace(w=8,h=8,x=-4.,y=-4.),x,y,stage.hero.u*1.15,grab=True,bounce=.66)
        self.past = deque()
        self.dent = self.hit = 0.   # how hard and when it landed last
        self.freed = 0.             # since when it has been on its way
        self.hops = 0               # how often it has bounced on this way

    @property
    def loose(self):
        return not (self.held or self.fixed)

    @property
    def flying(self):
        """Seconds since it was thrown."""
        return self.s.clock-self.freed if self.loose else 0.

    def step(self, dt):
        fall = self.vy
        super().step(dt)
        now = self.s.clock
        if self.loose:
            if fall > 90 and self.vy <= 0:
                self.hops += 1
                self.dent,self.hit = clamp(fall/1500,.12,1.),now
            if self.landed and self.y >= self.s.ground(self.x)-self.r-1:
                # On the floor it rolls instead of sliding.
                self.spin = degrees(self.vx/self.r)
            self.past.append((now,self.x,self.y))
        else:
            self.freed,self.hops = now,0
            self.spin *= exp(-dt*5)
        while self.past and now-self.past[0][0] > TRAIL:
            self.past.popleft()

    def shape(self):
        """How it is deformed: direction in degrees, length and width."""
        if not self.loose:
            return 0.,1.,1.
        t = self.s.clock-self.hit
        flat = self.dent*.3*exp(-t*13)*cos(t*34) if self.dent and t < .5 else 0.
        speed = hypot(self.vx,self.vy)
        long = .13*smooth((speed-350)/1200)*(1-smooth(abs(flat)*9))
        if long > .002:
            return degrees(atan2(self.vy,self.vx)),1+long,1-long*.7
        return 0.,1+flat*.7,1-flat

    def height(self):
        return self.s.ground(self.x)-self.y-self.r

    def rect(self):
        r = self.r*1.3+5
        out = QRectF(self.x-r,self.y-r,2*r,2*r)
        for _,x,y in self.past:
            out = out.united(QRectF(x-r,y-r,2*r,2*r))
        if self.height() < SHADE:
            out = out.united(QRectF(self.x-r*1.4,self.s.ground(self.x)-8,r*2.8,14))
        return out

    def draw(self, p):
        z = max(0.,self.scale.v)
        r = self.r*z
        if r < 1:
            return
        p.save()
        p.setRenderHint(QPainter.Antialiasing)
        p.setRenderHint(QPainter.SmoothPixmapTransform)
        p.setPen(Qt.NoPen)
        self.shadow(p,r)
        self.trace(p,r)
        turn,long,wide = self.shape()
        p.translate(self.x,self.y+(r*(1-wide) if not turn else 0.))
        p.rotate(turn)
        p.scale(long,wide)
        p.rotate(-turn)
        edge = QPainterPath()
        edge.addEllipse(QPointF(0,0),r,r)
        ratio = max(1.,p.device().devicePixelRatioF())
        picture = skin(min(SIZE,2*round(r*ratio)))
        p.save()
        p.rotate(self.turn)
        paint = QBrush(picture)
        k = 2*r/picture.width()
        paint.setTransform(QTransform().translate(-r,-r).scale(k,k))
        p.setBrush(paint)
        p.drawPath(edge)
        p.restore()
        # The light comes from the top left and does not turn with it.
        dark = QRadialGradient(QPointF(-.34*r,-.42*r),r*1.5)
        dark.setColorAt(0,QColor(70,25,60,0))
        dark.setColorAt(.5,QColor(70,25,60,12))
        dark.setColorAt(.82,QColor(58,20,62,86))
        dark.setColorAt(1,QColor(40,14,56,150))
        p.setBrush(dark)
        p.drawPath(edge)
        glow = QRadialGradient(QPointF(.38*r,.62*r),r*.62)
        glow.setColorAt(0,QColor(255,214,190,64))
        glow.setColorAt(1,QColor(255,214,190,0))
        p.setBrush(glow)
        p.drawPath(edge)
        p.save()
        p.translate(-.38*r,-.46*r)
        p.rotate(-38)
        shine = QRadialGradient(QPointF(0,0),r*.44)
        shine.setColorAt(0,QColor(255,255,255,235))
        shine.setColorAt(.45,QColor(255,255,255,120))
        shine.setColorAt(1,QColor(255,255,255,0))
        p.scale(1.,.6)
        p.setBrush(shine)
        p.drawEllipse(QPointF(0,0),r*.44,r*.44)
        p.restore()
        p.setBrush(Qt.NoBrush)
        p.setPen(QPen(QColor(46,18,52,70),max(.8,r*.05)))
        p.drawEllipse(QPointF(0,0),r-.4,r-.4)
        p.restore()

    def shadow(self, p, r):
        high = max(0.,self.height())
        if self.held or high > SHADE:
            return
        k = 1-high/SHADE
        wide = r*lerp(.7,1.15,k)
        soft = QRadialGradient(QPointF(0,0),wide)
        soft.setColorAt(0,QColor(0,0,0,int(120*k*k)))
        soft.setColorAt(1,QColor(0,0,0,0))
        p.save()
        p.translate(self.x,self.s.ground(self.x)-1)
        p.scale(1.,.2)
        p.setBrush(soft)
        p.drawEllipse(QPointF(0,0),wide,wide)
        p.restore()

    def trace(self, p, r):
        """A streak of air behind a fast ball."""
        if len(self.past) < 3:
            return
        rows = [(x,y) for _,x,y in self.past]
        a,b = rows[0],rows[-1]
        long = sum(hypot(v[0]-u[0],v[1]-u[1]) for u,v in zip(rows,rows[1:]))
        k = smooth((long/TRAIL-330)/900)
        if k < .02 or hypot(b[0]-a[0],b[1]-a[1]) < 4:
            return
        one,two = [],[]
        for n,(x,y) in enumerate(rows):
            u,v = rows[max(0,n-1)],rows[min(len(rows)-1,n+1)]
            dx,dy = v[0]-u[0],v[1]-u[1]
            far = hypot(dx,dy) or 1.
            w = r*.82*(n/(len(rows)-1))**.8
            one.append(QPointF(x-dy/far*w,y+dx/far*w))
            two.append(QPointF(x+dy/far*w,y-dx/far*w))
        path = QPainterPath(one[0])
        for q in (*one[1:],*reversed(two)):
            path.lineTo(q)
        path.closeSubpath()
        path.setFillRule(Qt.WindingFill)
        air = QLinearGradient(QPointF(*a),QPointF(*b))
        air.setColorAt(0,QColor(255,246,230,0))
        air.setColorAt(1,QColor(255,246,230,int(120*k)))
        p.setBrush(air)
        p.drawPath(path)
