"""Blocking, pose changes and contact points for the little ship's doctor."""
from math import atan2, cos, degrees, pi, sin

from PySide6.QtCore import QPointF, QRectF
from PySide6.QtGui import QCursor, QPainter

import clinic_fx
import doctor_visits
import rumble_fx
from motion import clamp, lerp
from sprite_adventures import Adventure, arc, ramp


CLINIC = ('invention','sleepyexam','raincold','triage')
PARTY = ('ballthief','praise','candyfloss','tinyride')
FORMS = ('monster','guardpoint','heavylift','gallop','horncharge','kungfu','rumble')


def position(stage,kind):
    b=stage.hero
    k=b.u/3.1
    room=stage.right-b.x
    side=1 if room>=216*k or room>=b.x-stage.left else -1
    a=stage.left+k*(118 if side>0 else 216)
    z=stage.right-k*(216 if side>0 else 118)
    return side,clamp(b.x,a,z) if a<=z else (a+z)/2


def _crew(stage):
    pool=getattr(stage.c,'guest_actors',()) or getattr(getattr(stage.h,'packs',None),'cast',{}).values()
    def find(a,b):
        for guest in pool:
            clips=getattr(guest,'clips',{})
            if guest is not stage.c and getattr(guest,'parts',None) and a in clips and b in clips:
                return guest
    return (find('clip-pistol','clip-lunch'),find('clip-kabuto','clip-rubberlaunch'),
            find('clip-crosscut','clip-vortex'),find('clip-dinner','clip-ifrit'),
            find('clip-smitten','clip-thunder'))


class DoctorScene(Adventure):
    def __init__(self,stage,clip):
        super().__init__(stage,clip)
        self.luffy,self.usopp,self.zoro,self.sanji,self.nami=_crew(stage)
        self.original=(self.hero.face,self.hero.scale.v)
        self.closed=False
        self.cursor=(119.,-78.)
        self.angle=0.
        self.height=0.
        self.room=min(184.,self.roof+67.)
        self.impact=None

    def reset(self):
        if self.closed:
            return
        self.closed=True
        b=self.hero
        b.face=self.original[0]
        b.scale.snap(self.original[1])
        super().reset()

    def point(self):
        b=self.hero
        tip=b.art_point('carry')
        if tip:
            pos=b.picture_transform().map(QPointF(*tip))
            return ((pos.x()-self.x)*self.side/self.k,(pos.y()-self.y)/self.k)

    def step(self):
        t=self.stage.clock-self.time
        b=self.hero
        k=self.kind
        x=y=angle=0.
        scale=1.
        b.face=self.side
        if k in FORMS:
            x,y,angle,scale=rumble_fx.move(k,t,self.room)
        elif k=='ballthief':
            x=-8*arc(t,.08,.53)+105*ramp(t,1.35,3.03)
            y=-13*arc(t,.12,.54)-4*abs(sin(4*pi*clamp((t-1.35)/1.68)))
            angle=-6*arc(t,.1,.53)+7*arc(t,1.35,3.03)
        elif k=='tinyride':
            x,y=doctor_visits.ride(t)
            scale=.46
        elif k=='praise':
            if 0<t<2.76:
                phase=t/.69
                x=-11*sin(phase*pi*2)
                y=-12*max(0.,-cos(phase*pi*2))**2
                angle=-9*sin(phase*pi*2)
        elif k=='candyfloss':
            y=-10*arc(t,2.31,2.68)
            angle=-8*arc(t,2.25,2.66)
        elif k in CLINIC:
            if k=='invention':
                y=-13*arc(t,-1.5,-1.08)
                x=-10*arc(t,-1.5,-.78)
                angle=-9*arc(t,-1.5,-1.07)
            else:
                run=clamp((t+1.82)/1.58)
                x=-73*(1-ramp(run,0,1))
                y=-3*sin(5*pi*run)**2
                if k=='sleepyexam':
                    x-=35*ramp(t,1.60,2.13)
                    y-=28*arc(t,1.60,2.13)
                    angle=-25*arc(t,1.6,2.13)
        elif k=='brainpoint':
            q=self.stage.mapFromGlobal(QCursor.pos())
            dx=(q.x()-self.x)*self.side/self.k
            dy=(q.y()-self.y)/self.k
            self.cursor=clamp(dx,63,164),clamp(dy,-139,-31)
            angle=clamp(degrees(atan2(dy+36,max(56,dx)))*.16,-8,6)*arc(t,-.94,3.)
        elif k=='hatdrop':
            y=-min(self.room-73,95)*arc(t,-.82,0)-11*arc(t,0,.29)-5*arc(t,.29,.49)
            angle=-12*arc(t,-.82,0)+7*sin(t*19)*arc(t,.48,1.98)
        elif k=='hiding':
            # Hide behind a ship's mast, accidentally leaving the whole body exposed.
            x=69*ramp(t,-1.11,-.09)+13*arc(t,.71,1.66)-30*ramp(t,2.04,2.61)
            y=-5*arc(t,-.35,0)-10*arc(t,2.02,2.37)
            angle=-13*arc(t,.71,1.66)
        elif k=='fever':
            y=-9*arc(t,.23,.59)
        elif k=='backpack':
            angle=4*arc(t,-.76,.01)
        # Re-anchor to the ground while growing. Scale never changes the stage's
        # underlying unit, so throwing, zoom and rope lengths stay independent.
        if k not in FORMS and k!='tinyride':
            scale=lerp(1.,.86,ramp(t,-1.98,-1.49)*(1-ramp(t,3.,3.51)))
        scale=max(.22,scale)
        b.scale.snap(scale)
        self.dx,self.dy,self.angle=x,y,angle
        self.height=self.parts.box[b.clip_frame].height()*3.1*scale
        b.x=self.x+self.side*x*self.k
        b.y=self.y+y*self.k-b.foot*b.u*scale
        b.tilt.snap(angle*self.side)
        if k in ('monster','rumble') and b.clip_frame=='frame-57' and self.impact is None:
            tip=self.point()
            if tip:
                self.impact=tip[0]

    def bounds(self):
        return QRectF(self.x-228*self.k,self.y-210*self.k,456*self.k,225*self.k)

    def draw(self,p,behind=False):
        t=self.stage.clock-self.time
        k=self.kind
        p.save()
        try:
            p.translate(self.x,self.y)
            p.scale(self.side*self.k,self.k)
            p.setRenderHints(QPainter.Antialiasing|QPainter.SmoothPixmapTransform)
            tip=self.point()
            if k in PARTY:
                if k=='ballthief' and 0<=t<3.03:
                    tip=None
                doctor_visits.draw(p,k,t,behind,self.dx,self.dy,tip,self.luffy,self.usopp,self.sanji)
            elif k in CLINIC:
                clinic_fx.draw(p,k,t,behind,self.dx,self.dy,tip,self.luffy,self.usopp,self.zoro,self.sanji,self.nami)
            else:
                rumble_fx.draw(p,k,t,behind,self.dx,self.dy,self.height,tip,self.cursor,self.impact)
        finally:
            p.restore()

