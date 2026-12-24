"""Paired portals for hovering companions. Both windows sample the source stage clock."""
from math import cos, dist, pi, sin
from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QPainterPath
from shiboken6 import isValid
from airborne import around, mix, span
from motion import clamp, smooth
from suit_fx import disk, flare, ring
from suit_show import attach


def landing(stage):
    x,y = stage.anchor()
    return x,y+stage.want-stage.hero.u*(stage.grip()[1]+6)


class Gate:
    """The facing half of the rim masks both the actor and whatever is carrying them."""
    aspect = .55

    def __init__(self,g,origin,side):
        self.actor = g
        x,y = origin
        areas = [area for _,area in g.stage.displays()]
        def distance(row):
            l,t,w,h = row
            return dist(origin,(clamp(x,l,l+w),clamp(y,t,t+h)))
        left,top,w,h = min(areas,key=distance)
        r = self.radius = min(22.5*g.body.u*g.full,w*.23,h*.41)
        if (left+w-x if side>0 else x-left)<1.93*r:side *= -1
        self.side = side
        cx = clamp(x+side*1.36*r,left+.7*r,left+w-.7*r)
        cy = clamp(y+9,top+1.12*r,top+h-1.12*r)
        self.center = cx,cy
        self.beyond = cx+side*1.32*r,cy
        self.open = self.beam = 0.
        # Only the near side of the ellipse is opaque to the traveller.
        self.mask = QPainterPath()
        self.mask.setFillRule(Qt.WindingFill)
        self.mask.addRect(QRectF(cx,cy-3*r,-side*5*r,6*r).normalized())
        self.mask.addEllipse(QPointF(cx,cy),r*self.aspect*.93,r*.93)
        g.stage.strings.insert(0,self)

    def remove(self):
        layers = self.actor.stage.strings
        if self in layers:layers.remove(self)

    def step(self,dt):
        pass  # The source advances both gates, even on an unticked peer.

    def rect(self):
        box = around(self.center,self.radius*self.open*getattr(self.actor,'gate_extent',1.3)+5)
        if self.beam:box = box.united(span(self.actor.hand(),self.center,23))
        return box

    def draw(self,p):
        g = self.actor
        t = g.stage.clock
        r = self.radius*self.open
        if r>=1:
            p.save()
            p.translate(*self.center)
            p.scale(self.aspect,1.)
            c = g.portal_colour
            flare(p,0,0,1.26*r,c,.92)
            disk(p,(0,0),r*.96,r*.96,QColor('#080d22'))
            for i in range(36):
                d = ((i*.618+t*.48)%1)**.55*r*.9
                a = i*2.4+t*.8
                disk(p,(d*cos(a),d*sin(a)),1.35,.8,QColor('#eafcff' if i%3 else c))
            g.rings(p,r,t*self.side)
            ring(p,0,0,r*.96,c,4.4)
            ring(p,0,0,r*.94,'#efffff',1.55,90 if self.side<0 else -90,180)
            p.restore()
        if self.beam:g.arc(p,self.center,t,self.beam)


def journey(g,h=None,side=None):
    """Open on the cast, pass the rim, switch under cover, then brake at the live notch."""
    h = h or g
    start,bank = g.center,g.angle
    end = landing(h.stage)
    if side is None:side = 1 if start[0]>=end[0] else -1
    g.travelling = h.travelling = True
    entry = Gate(g,start,side)
    exit = Gate(h,end,-side)
    try:
        initial = clamp((g.body.scale.v-1)/(g.full-1))
        fired = False
        for u in g.frames(.92):
            rise = 9*sin(pi*u)**2
            g.pose(g.charge(u),(start[0],start[1]-rise),bank*(1-smooth(u)),initial+(1-initial)*u)
            if u>=.56 and not fired:
                g.ignite()
                fired = True
            entry.beam = smooth((u-.56)/.08)*smooth((1-u)/.18)
            entry.open = smooth((u-.6)/.4)
            yield 0
        g.body.aperture = entry.mask
        for u in g.frames(.8):
            exit.open = smooth((u-.33)/.6)
            x,y = mix(start,entry.beyond,smooth(u))
            g.transit(u,entry.side,(x,y-9*sin(pi*u)),1.)
            yield 0
        # A local return keeps the physics coordinates continuous while completely occluded.
        g.body.aperture = h.body.aperture = QPainterPath()
        if g is not h:
            g.body.hidden,h.body.hidden = True,False
        duration = .14 if g is not h else .14+dist(entry.beyond,exit.beyond)/1300
        for u in g.frames(duration):
            if g is h:g.pose(g.body.clip_frame,mix(entry.beyond,exit.beyond,smooth(u)))
            yield 0
        h.body.aperture = exit.mask
        for u in h.frames(.93):
            entry.open = 1-smooth(u/.48)
            x,y = mix(exit.beyond,landing(h.stage),smooth(u))
            h.transit(1-u,-exit.side,(x,y+12*sin(pi*u)),1-u)
            yield 0
        h.body.aperture = None
        for u in h.frames(.44):
            exit.open = 1-smooth(u)
            h.pose(h.rest_frame(h.body),landing(h.stage),0,0)
            yield 0
    finally:
        entry.remove()
        exit.remove()
        g.body.aperture = h.body.aperture = None
        g.travelling = h.travelling = False


def cross(scene,second,peer,demo,sign,vertical=False):
    """Drive the peer from the source until the director promotes its window."""
    s = scene.stage
    director = s.director
    g = s.hoverer(s)
    h = peer.hoverer(peer) if peer else g
    trip = g.transfer(h,sign,vertical,scene.key=='portal') if hasattr(g,'transfer') else journey(g,h,sign)
    completed = False
    try:
        for unit in (scene,second) if peer else (scene,):
            unit.t = -1.
            attach(unit.stage,unit)
        if peer:peer.hero.hidden = True
        while True:
            if peer:
                if not demo and (director._peer is not peer or not isValid(peer) or not peer.isVisible()):
                    return False
                peer.clock = s.clock
            if next(trip,None) is None:break
            if peer:peer.redraw()
            yield 0
        completed = True
    finally:
        trip.close()
        for actor in (g,h) if peer else (g,):
            attach(actor.stage,None)
            actor.body.hidden = False
            actor.done()
        if demo:
            s.suit_peer = None
            if isValid(peer):peer.deleteLater()
        elif peer and not completed and director._peer is peer:
            director.close()
    if peer and not demo:return director.finish_handoff(peer)
    return True
