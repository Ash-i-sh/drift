"""Web travel between notches. The source stage drives both windows until promotion."""
from math import cos, dist, pi, sin
from PySide6.QtCore import QRectF
from shiboken6 import isValid
from motion import clamp, lerp, smooth
from spider import Swing, mix
from suit_show import attach


class Spill:
    """Paint the portion of the same strand and sprite that crosses the display seam."""
    def __init__(self,other,offset):
        self.other,self.offset = other,offset

    def step(self,dt):
        pass

    def rect(self):
        g = self.other
        if g.b.hidden:
            return QRectF()
        return g.b.rect().united(g.web.rect()).translated(*self.offset)

    def draw(self,p):
        g = self.other
        if not g.b.hidden:
            p.save()
            p.translate(*self.offset)
            g.web.draw(p)
            g.b.draw(p)
            p.restore()


def seam(s,d,sign,vertical,demo):
    """Match shared pixels on offset displays. Preview windows sit side by side."""
    dx = 0 if demo else d.area.x()-s.area.x()
    dy = 0 if demo else d.area.y()-s.area.y()
    if vertical:
        lo,hi = max(0,dx),min(s.right,dx+d.right)
        if hi-lo<128:
            dx = (s.right-d.right)/2
            lo,hi = max(0,dx),min(s.right,dx+d.right)
        x = lerp(lo,hi,.68 if sign>0 else .32)
        return (x,s.floor+2 if sign>0 else 0),(x-dx,0 if sign>0 else d.floor+2)
    lo,hi = max(0,dy),min(s.floor,dy+d.floor)
    if hi-lo<144:
        dy = (s.floor-d.floor)/2
        lo,hi = max(0,dy),min(s.floor,dy+d.floor)
    y = lerp(lo,hi,.57)
    return (s.right if sign>0 else 0,y),(0 if sign>0 else d.right,y-dy)


def door(scene,where,age,enter):
    scene.t = age
    scene.extra.update(gate=where,age=age,enter=enter)
    scene.alpha = smooth(age/.14 if enter else (1-age)/.14)


def route(g,h,scene,second,exit,entry,sign,vertical,portal):
    """Dive under the first hook and fire the next line before releasing the first."""
    start = g.center
    offset = exit[0]-entry[0],exit[1]-entry[1]
    hook = (lerp(start[0],exit[0],.57),22.)
    if vertical:
        hook = (exit[0],22.)
    yield from g.shoot(hook)
    start = g.center
    duration = clamp(.84+dist(start,exit)/1150,1.08,2.05)
    dip = 0 if vertical else clamp(g.s.floor-max(start[1],exit[1])-64,0,110)
    for u in g.frames(duration):
        f = 1-cos(u*pi/2)
        x,y = mix(start,exit,f)
        if not vertical:
            y = lerp(start[1],exit[1],smooth(u))+dip*sin(pi*u)**2
        angle = sign*lerp(180,38*cos(pi*u),smooth(u/.46))
        # Reach out with the free arm just before the seam.
        n = 23*clamp(u/.74)+5*smooth((u-.74)/.24)
        g.ride((x,y),sign,angle,n)
        if portal:
            door(scene,exit,u,False)
        elif u>.74:
            target = h.s.anchor()
            far = target[0]+offset[0],target[1]+offset[1]
            g.web.lines.append((g.joint('carry'),far,smooth((u-.74)/.25)))
        yield 0

    if g is not h:
        g.b.hidden = True
        g.web.release()
        g.web.clear()
        h.b.hidden = False
    scene.t = -1.
    ax,ay = h.s.c.parts.point('invert','ankle')
    def landing(target):
        return target[0]-sign*ax*h.b.u,target[1]+h.s.want+(ay+7)*h.b.u
    end = landing(h.s.anchor())
    duration = clamp(.95+dist(entry,end)/1150,1.2,2.2)
    dip = 0 if vertical else clamp(h.s.floor-max(entry[1],end[1])-64,0,88)
    for u in g.frames(duration):
        # An opening notch can move the contact point while the web is attached.
        target = h.s.anchor()
        h.pin = None if portal and u<.18 else target
        end = landing(target)
        f = sin(u*pi/2)
        x,y = mix(entry,end,f)
        if not vertical:
            y = lerp(entry[1],end[1],smooth(u))+dip*sin(pi*u)**2
        angle = -sign*lerp(38*cos(pi*u),180,smooth((u-.42)/.4))
        if u<.18:
            h.ride((x,y),sign,angle,28+7*u/.18,changing=True)
            if portal:
                h.web.lines.append((h.joint('carry'),target,smooth(u/.18)))
        elif u<.82:
            h.ride((x,y),-sign,angle,28*(.82-u)/.64)
        else:
            close = (u-.82)/.18
            h.catch_line((x,y+4*sin(pi*close)),sign,close)
        if portal:
            door(second,entry,u,True)
        yield 0


def cross(scene,second,peer,demo,sign,vertical):
    s = scene.stage
    d = peer or s
    portal = scene.key=='portal'
    director = s.director
    g = Swing(s)
    h = Swing(peer) if peer else g
    guest = []
    completed = False
    try:
        for unit in (scene,second) if peer else (scene,):
            unit.t = -1.
            attach(unit.stage,unit)
        if peer:
            peer.hero.hidden = True
            h.web.clear()
        if portal:
            vertical = False
            sign = 1 if g.center[0]<s.right*.5 else -1
            x,y = d.anchor()
            exit = g.inside(g.center[0]+sign*min(245,s.right*.34),s.floor*.56)
            entry = h.inside(x-sign*min(245,d.right*.34),d.floor*.56)
        else:
            exit,entry = seam(s,d,sign,vertical,demo)
            if peer:
                offset = exit[0]-entry[0],exit[1]-entry[1]
                guest = [(s,Spill(h,offset)),(peer,Spill(g,(-offset[0],-offset[1])))]
                for stage,layer in guest:
                    stage.strings.append(layer)
        flight = route(g,h,scene,second,exit,entry,sign,vertical,portal)
        while True:
            if peer:
                if not demo and (director._peer is not peer or not isValid(peer) or not peer.isVisible()):
                    return False
                peer.clock = s.clock
            if next(flight,None) is None:
                break
            if peer:
                peer.redraw()
            yield 0
        completed = True
    finally:
        for stage,layer in guest:
            if layer in stage.strings:
                stage.strings.remove(layer)
        for swing in (g,h) if peer else (g,):
            attach(swing.s,None)
            swing.b.hidden = False
            if isValid(swing.s):
                swing.close()
        if demo:
            s.suit_peer = None
            if isValid(peer):
                peer.deleteLater()
        elif peer and not completed and director._peer is peer:
            director.close()
    if peer and not demo:
        return director.finish_handoff(peer)
    return True
