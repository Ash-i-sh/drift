"""Web strands and Spider-Sense. Positions are in stage coordinates, even on another display."""
from math import cos, sin, pi
from PySide6.QtCore import QRectF, QPointF, Qt
from PySide6.QtGui import QColor, QPainterPath, QPen
from motion import clamp,lerp,smooth
from stories_screen_art import dot, oval, sparkle, cobweb, place, ICE, WHITE, NIGHT
from suit_fx import line, tile


def strand(p, start, end, progress, clock):
    """A rippling shot straightens as the far end sticks."""
    x,y = start
    dx,dy = ((b-a)*progress for a,b in zip(start,end))
    if progress <= 0:
        return
    wire = QPainterPath(QPointF(x,y))
    if progress < 1:
        for i in range(1,17):
            k = i/16
            whip = min(10,(abs(dx)+abs(dy))*.09)*(1-progress)*sin(k*4*pi-clock*32)*sin(k*pi)
            wire.lineTo(x+k*dx+whip*.5,y+k*dy+whip)
    else:
        wire.lineTo(*end)
    p.setBrush(Qt.NoBrush)
    for colour,width in (('#99112642',3.2),('#e5faff',1.55)):
        p.setPen(QPen(QColor(colour),width,Qt.SolidLine,Qt.RoundCap,Qt.RoundJoin))
        p.drawPath(wire)
    if progress < 1:
        dot(p,x+dx,y+dy,2.7,WHITE)
    else:
        place(p,*end,0,.72)
        cobweb(p,2.2)
        p.restore()


def sense(p, x, y, t):
    """The broken halo follows the mask, including during a dodge."""
    for i in range(11):
        a = i*2*pi/11
        ux,uy = cos(a),sin(a)
        r = 22+2*sin(t*21+i*3)
        for colour,width in ((NIGHT,3.7),(WHITE,1.8)):
            tip = x+r*ux,y+r*uy
            for along,across in ((5,3),(6,-1),(12,1)):
                q = x+(r+along)*ux-across*uy,y+(r+along)*uy+across*ux
                line(p,*tip,*q,colour,width)
                tip = q


def drone(p, x, y, t, wrapped):
    place(p,x,y,9*sin(t*9)*(1-wrapped)-28*wrapped)
    for side in (-1,1):
        line(p,0,2,19*side,-4,NIGHT,5)
        tile(p,side*18-3,-9,6,10,2,'#6888b2',NIGHT)
        oval(p,18*side,-10,7+3*sin(t*50),1.6,ICE,NIGHT)
        dot(p,side*18,1,2,'#ff574e')
    oval(p,0,0,13,10,'#436489',NIGHT,2)
    oval(p,0,-3,10,6,'#769ac3')
    dot(p,0,1,7,NIGHT)
    dot(p,0,1,4,'#ff425a')
    dot(p,-1,0,1.8,WHITE)
    if wrapped:
        p.scale(2.8,2.)
        cobweb(p,2.3*wrapped)
    p.restore()


class Webs:
    """One scenery layer. Each frame supplies its own endpoints and optional props."""
    def __init__(self, stage):
        self.stage = stage
        self.tail = None
        self.clear()
        stage.strings.append(self)

    def clear(self):
        self.lines = []
        self.alert = self.drone = self.net = None

    def release(self):
        """A cut web recoils towards its old anchor as the new one takes the load."""
        if self.lines:
            start,end,_ = self.lines[0]
            self.tail = start,end,self.stage.clock

    def step(self, dt):
        if self.tail and self.stage.clock-self.tail[2]>=.18:
            self.tail = None

    def rect(self):
        box = QRectF()
        for a,b,k in self.lines:
            x,y = (lerp(m,n,k) for m,n in zip(a,b))
            r = QRectF(QPointF(*a),QPointF(x,y)).normalized()
            box = box.united(r.adjusted(-14,-14,14,14))
        for pt in (self.alert,self.drone,self.net):
            if pt:
                box = box.united(QRectF(pt[0]-42,pt[1]-42,84,84))
        if self.tail:
            a,b,_ = self.tail
            box = box.united(QRectF(QPointF(*a),QPointF(*b)).normalized().adjusted(-12,-12,12,12))
        return box

    def draw(self,p):
        p.save()
        t = self.stage.clock
        if self.tail:
            start,end,at = self.tail
            u = clamp((t-at)/.18)
            p.save()
            p.setOpacity(p.opacity()*(1-u))
            strand(p,end,start,1-smooth(u),t)
            p.restore()
        for a,b,k in self.lines:
            strand(p,a,b,k,t)
        if self.alert:
            sense(p,*self.alert,t)
        if self.drone:
            x,y,k = self.drone
            drone(p,x,y,t,k)
        if self.net:
            x,y,k = self.net
            place(p,x,y,8*sin(12*t),2.7*k)
            cobweb(p,2.3)
            p.restore()
            sparkle(p,x+14*k,y-11*k,3.6*k)
        p.restore()
