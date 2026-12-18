"""Floor, flight and crew blocking for the navigator's data-only sprite clips."""
from math import atan2, cos, degrees, pi, sin, tau

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QCursor, QLinearGradient, QPainter, QPainterPath, QPen
from motion import clamp, lerp
from sprite_adventures import Adventure, arc, ramp
from suit_fx import burst, flare, line, ring
from suit_views import disk, metal, panel
from treasure_fx import _chest, _coins, _gleam, _sand
import navigator_guests
import tempo_fx


WEATHER = ('thunder','rain','cyclone','gustsword')
CREW = ('smitten','stolen','wrongway','squall')
MODES = ('sun','rain','cloud','storm','wind','snow','night')


def forecast(hub):
    """The offline player supplies a sample. The desktop reads its city cache only."""
    preview = getattr(hub,'forecast_preview',None)
    if preview in MODES:
        return preview
    if not getattr(hub,'o',{}).get('city'):
        return None
    data = getattr(getattr(hub,'studio',None),'weather',None)
    now = data.get('now') if isinstance(data,dict) else None
    if not isinstance(now,dict):
        return None
    code = now.get('weather_code')
    if type(code) not in (int,float) or not 0<=code<=99:
        return None
    if code>=95:
        return 'storm'
    if 71<=code<=77 or code in (85,86):
        return 'snow'
    if 51<=code<=67 or 80<=code<=82:
        return 'rain'
    speed = now.get('wind_speed_10m')
    if isinstance(speed,(int,float)) and speed>=30:
        return 'wind'
    if code>=3:
        return 'cloud'
    return 'sun' if now.get('is_day',1) else 'night'


def position(stage,kind):
    b=stage.hero
    k=b.u/3.1
    back,front=(118,215)
    if kind in ('brush','siesta','berry','shopping','hoard','compass'):
        back,front=86,127
    if kind=='mirage':
        back,front=155,155
    side=1 if stage.right-b.x>=k*front or stage.right-b.x>=b.x-stage.left else -1
    a=stage.left+k*(back if side>0 else front)
    z=stage.right-k*(front if side>0 else back)
    return side,clamp(b.x,a,z) if z>=a else (a+z)/2


def _cast(stage):
    pool=getattr(getattr(stage.h,'packs',None),'cast',{})
    visitors=getattr(stage.c,'guest_actors',()) or pool.values()
    def member(first,second):
        for actor in visitors:
            clips=getattr(actor,'clips',{})
            if (actor is not stage.c and getattr(actor,'parts',None)
                    and first in clips and second in clips):
                return actor
    return (member('clip-dinner','clip-ifrit'),member('clip-pistol','clip-lunch'),
            member('clip-crosscut','clip-vortex'))


def _envelope(t,start,end,fade=.3):
    return ramp(t,start,start+fade)*(1-ramp(t,end-fade,end))


def _canopy(p,point,radius,t,open_amount,altitude=44):
    """A brass shaft and alternating cloth panels with a scalloped hem."""
    if open_amount<.01:
        return
    p.save()
    p.translate(*point)
    p.rotate(2.2*sin(t*4.2))
    rise=altitude*open_amount
    line(p,0,4,0,-rise-4,'#553234',2.1)
    line(p,-.3,2,-.3,-rise-3,'#ffdda2',.92)
    p.translate(0,-rise)
    p.scale(radius/51*open_amount,1.16 if radius>60 else 1.)
    disk(p,(0,-2),1.8,2.7,QColor('#ffba56'),'#734132')
    for i in range(6):
        a=-cos(i*pi/6)
        b=-cos((i+1)*pi/6)
        x0,x1=a*51,b*51
        h0,h1=26+5*a*a,26+5*b*b
        fabric=QLinearGradient(0,0,0,31)
        colors=(('#ffb860','#ff7132','#ca3730') if i%2 else
                ('#ffffee','#fff4cb','#f6be73'))
        for u,c in zip((0,.6,1),colors):
            fabric.setColorAt(u,QColor(c))
        shape=QPainterPath(QPointF(0,0))
        shape.cubicTo(x0*.56,0,x0,11,x0,h0)
        shape.quadTo((x0+x1)*.5,(h0+h1)*.5-7,x1,h1)
        shape.cubicTo(x1,11,x1*.56,0,0,0)
        p.fillPath(shape,fabric)
        p.setPen(QPen(QColor('#9e543a'),.47))
        p.setBrush(Qt.NoBrush)
        p.drawPath(shape)
        disk(p,(x0,h0),1.2,1.3,QColor('#ffd087'))
    p.restore()


def _stars(p,t,x,y):
    p.save()
    p.translate(x,y)
    disk(p,(0,0),16,16,QColor('#ffe1a4'))
    path=QPainterPath()
    path.addEllipse(QPointF(),16,16)
    path2=QPainterPath()
    path2.addEllipse(QPointF(6,-5),15,15)
    p.fillPath(path.intersected(path2),QColor('#283763'))
    for i in range(11):
        _gleam(p,61*sin(i*13+1),26*cos(i*2.65),1.9+1.35*sin(i*5+4*t))
    p.restore()


class NavigatorScene(Adventure):
    def __init__(self,stage,clip):
        super().__init__(stage,clip)
        self.sanji,self.luffy,self.zoro=_cast(stage)
        self.condition=forecast(stage.h)
        self.bearing=0.

    def step(self):
        t=self.stage.clock-self.time
        b=self.hero
        k=self.kind
        x=y=angle=0.
        if k in ('thunder','stolen','gustsword'):
            x=8*arc(t,-.21,.26)-3*arc(t,.26,.72)
            y=-4*arc(t,-.21,.29)
        elif k=='smitten':
            y=-6*arc(t,-1.54,-1.13)-4*arc(t,3.85,4.27)
            angle=-3*arc(t,1.98,2.86)
        elif k=='mirage':
            x=42*sin(t*tau*.63)*arc(t,0,2.68)
            y=-22*arc(t,-.22,.72)-9*arc(t,1.34,1.75)
        elif k=='cyclone':
            y=-27*arc(t,.1,1.66)
            x=12*sin(5*t)*arc(t,.13,1.63)
        elif k=='wrongway':
            x=-5*arc(t,1.16,1.81)
            y=-11*arc(t,1.21,1.56)
        elif k=='hoard':
            y=-16*arc(t,.93,1.44)-8*arc(t,2.16,2.62)
        elif k=='shopping':
            x=25*ramp(t,-.89,0)+9*arc(t,0,.92)
            y=-5*arc(t,-.88,-.55)-6*arc(t,-.55,-.26)-4*arc(t,-.26,0)
            angle=9*sin(t*9)*arc(t,0,1.2)
        elif k=='parasail':
            height=min(256,max(21,self.roof-42))
            x=-15*arc(t,0,.69)+116*ramp(t,.64,2.26)
            y=-21*arc(t,0,.42)-height*ramp(t,.685,1.55)*(1-clamp((t-1.89)/.756)**2)
            angle=7*sin(6*t)*arc(t,.69,2.65)
        elif k=='compass':
            # Reading the pointer is local to this action. Never move or capture it.
            at=self.stage.mapFromGlobal(QCursor.pos())
            self.bearing=atan2((at.y()-self.y)/self.k+59,
                               (at.x()-self.x)*self.side/self.k-68)
            angle=6*sin(self.bearing)*_envelope(t,-.42,2.41)
        elif k=='forecast':
            if .82<t<2.46:
                pose={'rain':76,'storm':75,'wind':77,'cloud':73,'snow':37,
                      'sun':72,'night':81}.get(self.condition,68)
                key=f'frame-{pose:02}'
                if self.parts.can(key):
                    b.clip_frame=key
            if self.condition=='wind':
                angle=-6*arc(t,.83,2.45)
        self.dx,self.dy=x,y
        b.x=self.x+self.side*x*self.k
        b.y=self.y+y*self.k-b.foot*b.u
        b.tilt.snap(angle*self.side)

    def bounds(self):
        height=min(256,max(21,self.roof-42))+139 if self.kind=='parasail' else 202
        return QRectF(self.x-219*self.k,self.y-height*self.k,438*self.k,(height+8)*self.k)

    def draw(self,p,behind=False):
        k=self.kind
        t=self.stage.clock-self.time
        p.save()
        try:
            p.translate(self.x,self.y)
            p.scale(self.k*self.side,self.k)
            p.setRenderHint(QPainter.SmoothPixmapTransform)
            p.setRenderHint(QPainter.Antialiasing)
            tip=self._point() if self.hero.art_point('carry') else None
            if k in WEATHER:
                tempo_fx.draw(p,k,t,behind,self.dx,self.dy,tip)
                if k=='rain' and behind and tip:
                    _canopy(p,tip,50,t,_envelope(t,-.01,1.61,.21),66)
            elif k in CREW:
                self.encounter(p,t,tip,behind)
            elif k=='mirage':
                self.mirage(p,t,tip,behind)
            elif k=='parasail' and behind:
                tempo_fx.draw_weather(p,t,'wind',_envelope(t,-1.8,2.77))
                if tip and -1.18<t<2.03:
                    height=lerp(65,80,ramp(t,-.45,-.15))-36*arc(t,1.245,1.706)
                    _canopy(p,tip,52,t,ramp(t,-1.18,-.95),height)
                elif 2.03<=t<2.94:
                    # The canopy spins downwind after the wind pulls it free.
                    u=clamp((t-2.03)/.91)
                    p.save()
                    p.setOpacity(p.opacity()*(1-ramp(u,.67,1)))
                    p.translate(122-178*u,-min(256,max(21,self.roof-42))*(.97-.55*u)-78)
                    p.rotate(-281*u)
                    p.scale(1-.55*u,1-.55*u)
                    _canopy(p,(0,40),52,t,1.,80)
                    p.restore()
            elif k=='climatact':
                self.orbs(p,t,tip,behind)
            elif k in ('forecast','compass','chart'):
                self.navigation(p,k,t,tip,behind)
            else:
                self.leisure(p,k,t,tip,behind)
        finally:
            p.restore()

    def encounter(self,p,t,tip,behind):
        k=self.kind
        if k=='squall' and behind:
            p.save()
            # The canopies shelter the crew. The chef loses his at the gust.
            sky=QPainterPath()
            sky.addRect(QRectF(-116,-195,327,197))
            r=75*_envelope(t,-.15,3.71,.23)
            if r:
                sky.addRect(QRectF(-12-r,-92,r*2,95))
            r=35*_envelope(t,-.47,1.91,.28)
            if self.sanji and r:
                sky.addRect(QRectF(123-r,-89,r*2,92))
            p.setClipPath(sky,Qt.IntersectClip)
            tempo_fx.draw_weather(p,t,'storm',_envelope(t,-2.49,3.89,.7))
            p.restore()
            if -1.3<t<-.66:
                tempo_fx.bolt(p,t+1.3,(152,-135),(189,-47))
        if k=='stolen' and behind:
            target=(128,-64) if self.luffy else (70,-5)
            p.save()
            p.setOpacity(p.opacity()*_envelope(t,-1.24,.79,.38))
            tempo_fx._cloud(p,target[0],-128+3*sin(9*t),1.04,True)
            p.restore()
            tempo_fx._charge(p,tip,t,(target[0],-128),_envelope(t,-.63,.04,.12))
            tempo_fx.bolt(p,t,(target[0],-124),target)
        navigator_guests.draw(p,k,t,behind,self.dx,self.dy,tip,self.sanji,self.luffy,self.zoro)
        if k=='squall' and behind and tip:
            _canopy(p,tip,79,t,_envelope(t,-.15,3.71,.23),73)


    def mirage(self,p,t,tip,behind):
        if behind:
            # Stagger the duplicates on opposite orbital paths, then collapse them
            # into the real sprite. Use the pack's own stance if echo is absent.
            for i in range(4):
                age=t-.058*i
                amount=_envelope(age,-.33,2.77,.53)
                if amount<=0:
                    continue
                angle=age*2.12+i*pi/2
                x=109*amount*cos(angle)+self.dx*(1-amount)
                y=-33*amount*(1+sin(angle))+self.dy*(1-amount)
                poses=self.parts.motion.get('echo')
                key=poses[i%len(poses)] if poses else self.hero.clip_frame
                if not key or not self.parts.can(key):
                    continue
                p.save()
                p.translate(x,y)
                p.setOpacity(p.opacity()*.69*amount)
                flare(p,0,-34,47,'#34e7ff',.47)
                p.scale(3.1,3.1)
                p.translate(0,-self.hero.foot)
                self.parts.draw(p,key)
                p.restore()
                burst(p,x,y-42,age-2.25,'#88f4ff',25,9,.42)
        if tip and -.68<t<2.98:
            flare(p,*tip,9,'#8cefff',.79)
        if not behind:
            burst(p,self.dx,-44,t-2.67,'#ffe598',42,16,.51)

    @staticmethod
    def orbs(p,t,tip,behind):
        # Three independent paths, one for each hot, cool and electrical bubble.
        for i,color in enumerate(('#ff8d47','#47d9fa','#ffe53b')):
            angle=4.91*t+i*tau/3
            if (sin(angle)<0)!=behind:
                continue
            u=_envelope(t,-2.05+.29*i,2.09,.5)
            if not u:
                continue
            x,y=tip or (21,-45)
            blend=ramp(t,-2.05+.29*i,-1.54+.29*i)
            x=lerp(x,54*cos(angle),blend)
            y=lerp(y,-59+15*sin(angle),blend)
            release=ramp(t,1.04,2.07)
            x,y=lerp(x,115,release),lerp(y,-89,release)
            flare(p,x,y,20*u,color,.86)
            disk(p,(x,y),7*u,7*u,metal((x-2,y-3),9,('#ffffff',color,'#203663')),'#f2ffed')
        if not behind:
            burst(p,115,-89,t-1.96,'#77ebff',47,23,.76)
            burst(p,115,-89,t-2.05,'#ffd457',30,11,.6)
            tempo_fx.bolt(p,t-1.91,(115,-89),(151,-36))

    def navigation(self,p,k,t,tip,behind):
        if k=='forecast':
            if not behind:
                if tip and -.97<t<.3:
                    _gleam(p,*tip,4*arc(t,-.97,.3))
                return
            amount=_envelope(t,-.32,3.03,.57)
            if self.condition in ('rain','storm','snow','sun','cloud','wind'):
                tempo_fx.draw_weather(p,t,self.condition,amount)
                if self.condition=='storm':
                    tempo_fx.bolt(p,t-.85,(94,-144),(148,-45))
                if self.condition in ('rain','storm') and tip and .82<t<2.46:
                    _canopy(p,tip,51,t,_envelope(t,.82,2.46,.2),65)
            elif self.condition=='night':
                p.save()
                p.setOpacity(p.opacity()*amount)
                _stars(p,t,101,-127)
                p.restore()
            elif amount:
                self.dial(p,91,-82,t*.74,amount)
        elif k=='chart' and behind:
            p.save()
            p.setOpacity(p.opacity()*_envelope(t,-1.62,3.03,.46))
            _stars(p,t,31,-139)
            points=((60,-48),(93,-64),(112,-46),(131,-69),(115,-94),(159,-110))
            for i,(x,y) in enumerate(points):
                u=ramp(t,.27*i-.54,.27*i-.27)
                if not u:
                    continue
                if i:
                    a,b=points[i-1]
                    line(p,a,b,lerp(a,x,u),lerp(b,y,u),'#97dcea',1.14)
                _gleam(p,x,y,u*(5+sin(5*t+i)))
            if t>1.58:
                ring(p,159,-110,11+sin(5*t),'#ffd257',1.2)
            p.restore()
        elif k=='compass' and behind:
            self.dial(p,68,-59,self.bearing,_envelope(t,-1.27,2.94,.47))
        elif k=='compass' and tip and -.1<t<.68:
            flare(p,*tip,10,'#c8f6ff',arc(t,-.1,.68))

    @staticmethod
    def dial(p,x,y,bearing,u):
        if u<=.01:
            return
        p.save()
        p.translate(x,y)
        p.scale(u,u)
        disk(p,(0,0),26,26,metal((-15,-14),48,('#fffebe','#ffcb6a','#9d4a23')),'#693b2b')
        disk(p,(0,0),22,22,QColor('#143249'),'#ffe193')
        for n in range(16):
            line(p,0,20,0,15 if n%4==0 else 18,'#ffd885',1.1)
            p.rotate(22.5)
        p.rotate(degrees(bearing))
        panel(p,QColor('#f75742'),(0,-4),(18,0),(0,4),edge='#ffe0c7')
        panel(p,QColor('#fffad5'),(0,-4),(-18,0),(0,4),edge='#ffe0c7')
        disk(p,(0,0),3.1,3.1,QColor('#ffcc58'),'#bd7244')
        p.restore()

    def leisure(self,p,k,t,tip,behind):
        if k=='hoard' and not behind:
            p.save()
            p.translate(53,0)
            progress=_envelope(t,-1.22,3.45,.49)
            p.setOpacity(p.opacity()*progress)
            p.translate(0,20*(1-progress))
            _chest(p,t)
            _coins(p,t)
            _sand(p,t+1.22)
            p.restore()
            for beat in (.94,2.16):
                burst(p,-1,-61,t-beat,'#ffd73b',37,12,.5)
        elif k=='siesta' and behind:
            p.save()
            p.setOpacity(p.opacity()*_envelope(t,-2.37,3.62,.4))
            _stars(p,t,101,-121)
            line(p,-28,0,-28,-53,'#ecc684',2)
            _canopy(p,(-28,-53),67,t,_envelope(t,-2.32,3.37,.38),63)
            p.restore()
        elif k=='siesta' and not behind:
            for i in range(6):
                age=(t+1.64-.51*i)/1.34
                if 0<age<1:
                    p.save()
                    p.setOpacity(p.opacity()*sin(age*pi))
                    p.translate(19+18*age,-58-39*age)
                    p.rotate(-12+5*cos(age*tau))
                    line(p,0,0,6,0,'#e7f7ff',1.6)
                    line(p,6,0,0,6,'#e7f7ff',1.6)
                    line(p,0,6,6,6,'#e7f7ff',1.6)
                    p.restore()
        elif k=='berry' and not behind:
            for i,beat in enumerate((0,.62,1.26)):
                u=ramp(t,beat-.23,beat+.08)
                if 0<u<1:
                    point=(lerp(-40,1,u),-17-27*sin(pi*u))
                    disk(p,point,3.3,4.1,QColor('#ffe06b'),'#bc702a')
                burst(p,0,-22,t-beat,'#ffc634',13,6,.35)
            if tip and t>1.83:
                _gleam(p,*tip,6*arc(t,1.83,2.58))
        elif k=='shopping' and behind:
            u=_envelope(t,.55,1.35,.18)
            if u:
                # The hat boxes fly apart then land back in her arms.
                p.save()
                p.setOpacity(p.opacity()*u)
                for i,c in enumerate(('#e16598','#6fbbef','#ffbc51')):
                    x=49+19*u*sin(i*3.86)
                    y=-39-16*i-arc(t,.55,1.35)*(33+8*i)
                    p.save()
                    p.translate(x,y)
                    p.rotate((i-1)*u*33)
                    p.setPen(QPen(QColor('#934650'),.8))
                    p.setBrush(QColor(c))
                    p.drawRoundedRect(QRectF(-12,-7,24,14),2,2)
                    line(p,0,-7,0,7,'#ffe4a6',3)
                    line(p,-12,-5,12,-5,'#fff2bd',1.35)
                    p.restore()
                p.restore()
        elif k=='brush' and not behind:
            if tip:
                _gleam(p,*tip,3+sin(9*t))
            for i in range(6):
                a=(t-.81-i*.078)/.62
                if 0<a<1:
                    _gleam(p,-12-37*a,-55+14*sin(i),4*sin(a*pi))

