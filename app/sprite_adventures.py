"""Physics and prop cues for authored sprite scenes. No code is read from a pack."""
from math import pi, sin
from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QPainter, QPainterPath, QPen
from motion import clamp, smooth
from suit_fx import burst, flare, line, ring
from suit_views import disk
from sea_effects import balloon, barrage
from treasure_fx import treasure
from resolve_fx import resolve


# Space behind and in front of the performer, in logical pixels at the default scale.
MARGINS={'balloon':(64,188), 'barrage':(45,183), 'resolve':(162,162),
         'treasure':(36,110), 'angler':(68,146), 'gust':(46,203), 'rocket':(78,180)}


# Match imports by two action IDs, even if a user renamed the ZIP.
# When both are installed, the verified catalogue character gets the role.
ROLE_CLIPS = {
    'luffy': ('clip-pistol', 'clip-lunch'),
    'zoro': ('clip-crosscut', 'clip-vortex'),
    'sanji': ('clip-dinner', 'clip-ifrit'),
    'nami': ('clip-smitten', 'clip-thunder'),
    'usopp': ('clip-kabuto', 'clip-rubberlaunch'),
    'chopper': ('clip-monster', 'clip-guardpoint'),
    'robin': ('clip-seis', 'clip-demonio'),
    'franky': ('clip-superpose', 'clip-strongright'),
    'brook': ('clip-soulking', 'clip-ghostvisit'),
}


def crew_member(stage, role, *, rope_ready=None, exclude=()):
    """Resolve from the current cast, so a removal never leaves a cached visitor."""
    first, second = ROLE_CLIPS[role]
    guests = getattr(stage.c, 'guest_actors', ())
    installed = getattr(getattr(stage.h, 'packs', None), 'cast', {})

    def matches(actor):
        if actor is stage.c or actor in exclude or not getattr(actor, 'parts', None):
            return False
        clips = getattr(actor, 'clips', {})
        if first not in clips:
            return False
        if rope_ready is not None:
            return rope_ready(actor)
        return second in clips

    if not guests:
        actor = installed.get(role)
        if matches(actor):
            return actor
        guests = installed.values()
    return next((actor for actor in guests if matches(actor)), None)


def crew_members(stage, *roles):
    return tuple(crew_member(stage, role) for role in roles)


def ramp(t,a,b):
    return smooth(clamp((t-a)/(b-a)))


def arc(t,a,b):
    s=clamp((t-a)/(b-a))
    return 4*s*(1-s)


def layout(stage, kind):
    b=stage.hero
    k=b.u/3.1
    back,front=MARGINS[kind]
    side=1 if stage.right-b.x >= b.x-stage.left else -1
    lo=stage.left+k*(back if side==1 else front)
    hi=stage.right-k*(front if side==1 else back)
    return side, (lo+hi)/2 if lo>hi else clamp(b.x,lo,hi)


class Adventure:
    """One simulation clock drives both the pictures and the interactions."""
    def __init__(self,stage,clip):
        self.stage=stage
        self.kind=clip['effect']
        self.time=stage.clock+sum(clip['ms'][:clip['cue']])/1000
        self.hero=b=stage.hero
        self.x,self.y,self.side,self.k=b.x,stage.floor,b.face,b.u/3.1
        self.parts=b.c.parts
        self.cue=clip['frames'][clip['cue']]
        self.dx=self.dy=0.
        self.tip=self.contact(self.cue)
        if self.kind=='balloon':
            # Use the last fully inflated silhouette just before first contact.
            self.tip=self.contact(clip['frames'][max(0,clip['cue']-1)])
        ax,ay=stage.anchor()
        self.hook=((ax-self.x)*self.side/self.k,(ay-self.y)/self.k)
        self.roof=max(10,-self.hook[1]-82)
        ahead=(stage.right-b.x if b.face>0 else b.x-stage.left)/self.k
        self.travel=min(149,max(32,ahead-48))
        self.land=min(118,max(31,ahead-55))
        b.mode='show'
        b.vx=b.vy=0

    def contact(self,key):
        x,y=self.parts.point(key,'carry') or (self.parts.box[key].right(),self.parts.box[key].center().y())
        return x*3.1,(y-self.hero.foot)*3.1

    def reset(self):
        b=self.hero
        if b.mode=='show':
            b.mode='floor'
            b.tilt.snap(0.)
            b.turn.snap(0.)
            b.squash.snap(0.)

    def step(self):
        b=self.hero
        t=self.stage.clock-self.time
        x=y=tilt=0.
        if self.kind=='balloon':
            x=-14*arc(t,.055,.74)
            y=-6*arc(t,-.38,.25)-9*arc(t,.25,.72)
            tilt=-10*arc(t,.04,.65)
        elif self.kind=='barrage':
            # Pin each of the two fists, including the much larger final strike.
            if self.parts.point(b.clip_frame,'carry'):
                dx,dy=self.contact(b.clip_frame)
                x=clamp(self.tip[0]-dx,-12,12)
                y=min(0,max(-3,self.tip[1]-dy))
            elif 0<t<1.16:
                x=-2.6*sin(t*pi/.18)**2
        elif self.kind=='angler':
            x= -11*ramp(t,-.78,.15)+11*ramp(t,.97,1.3)
            y= -10*arc(t,0,.41)-4*arc(t,.43,.64)
            tilt= -12*arc(t,-.18,.42)
        elif self.kind=='gust':
            x,y,tilt=self.chase(t)
        elif self.kind=='rocket':
            x,y,tilt=self.launch(t)
        self.dx,self.dy=x,y
        b.x=self.x+self.side*x*self.k
        b.y=self.y+y*self.k-b.foot*b.u
        b.tilt.snap(tilt*self.side)

    def chase(self,t):
        # The cue is the moment his hat leaves his head. Contact on the jump at 2.05.
        lead=clamp((t-.49)/1.34)
        stride=lead*4
        x=self.travel*(.72*lead + .28*ramp(t,1.83,2.37))
        y=-2.2*sin(2*pi*stride)**2-38*arc(t,1.83,2.37)-5*arc(t,2.37,2.57)
        if .49<=t<1.83:
            # A fully airborne stride has a shorter silhouette than a planted one.
            height=self.parts.box[self.hero.clip_frame].height()*3.1
            y-=clamp(76-height,0,14)
        return x,y,6*arc(t,1.85,2.32)

    def launch(self,t):
        # The spring line ends at the actual notch, regardless of display height.
        hx,hy=self.hook
        top=self.roof
        wind=ramp(t,-.94,-.22)
        lift=clamp(t/.71)
        pull=1-(1-lift*lift)**2
        release=clamp((t-.71)/.87)
        x=-20*wind*(1-pull)+(hx+21)*pull+(self.land-hx-21)*ramp(t,.71,1.58)
        y=-top*pull+top*release**2-5*arc(t,1.58,1.78)
        return x,y, -14*arc(t,-.71,-.03)+12*arc(t,.14,.69)+10*arc(t,.74,1.27)

    def bounds(self):
        rect=QRectF(self.x-225*self.k,self.y-201*self.k,450*self.k,209*self.k)
        if self.kind=='rocket':
            ax,ay=self.stage.anchor()
            rect=rect.united(QRectF(ax-90*self.k,ay-15*self.k,180*self.k,105*self.k))
        return rect

    def draw(self,p,behind=False):
        t=self.stage.clock-self.time
        p.save()
        try:
            p.translate(self.x,self.y)
            p.scale(self.side*self.k,self.k)
            p.setRenderHint(QPainter.SmoothPixmapTransform)
            if self.kind=='resolve':
                resolve(p,t,behind)
            elif self.kind=='angler':
                self.fish(p,t,behind)
            elif self.kind=='gust':
                self.wind(p,t,behind)
            elif self.kind=='rocket':
                self.spring(p,t,behind)
            elif behind:
                if self.kind=='barrage':self.steam(p,t)
            elif self.kind=='treasure':
                treasure(p,t)
            elif self.kind in ('balloon','barrage'):
                p.translate(*self.tip)
                (balloon if self.kind=='balloon' else barrage)(p,t)
        finally:
            p.restore()

    def prop(self,p,key,x,y,w,rotation=0):
        frames=self.parts.motion.get(key)
        if not frames:return
        part=frames[0]
        r=self.parts.box[part]
        p.save()
        p.translate(x,y)
        p.rotate(rotation)
        s=w/r.width()
        p.scale(s,s)
        p.translate(-r.center())
        self.parts.draw(p,part)
        p.restore()

    def steam(self,p,t):
        if not -1.52<t<2.16:return
        for i in range(10):
            a=(t+1.52+i*.081)%1
            sign=1 if i%2 else -1
            c=QColor('#fff7ef')
            c.setAlphaF(clamp(1-abs(a-.5)*2)*.48*ramp(t,-1.52,-1.21)*(1-ramp(t,1.57,2.16)))
            disk(p,(sign*(15+9*sin(a*8+i)), -4-74*a),2+5*a,4+6*a,c)
        if 0<t<1.18:
            for i in range(4):
                a=(t*5.56+i*.27)%1
                line(p,5+28*a,-28-i*5,21+28*a,-30-i*5,'#b2ffce78',1.3)


    def _point(self):
        h=self.hero
        art=h.art_point('carry')
        if not art:return self.dx+13,self.dy-32
        pt=h.picture_transform().map(QPointF(*art))
        return (pt.x()-self.x)*self.side/self.k,(pt.y()-self.y)/self.k

    def fish(self,p,t,behind):
        x=84+3*sin(t*7)
        if behind:
            a=ramp(t,-2.8,-2.35)*(1-ramp(t,.68,1.44))
            if a>0:
                p.setOpacity(a)
                disk(p,(85,-4),44,4,QColor('#ad176ead'))
                for i in range(4):
                    r=5+8*i+2*sin(i+t*6)
                    p.save()
                    p.translate(85,-4)
                    p.scale(1,.11)
                    ring(p,0,0,r,'#b397f8ff',1.5,8+i*95,140)
                    p.restore()
            return
        if -2.569<t<0:
            hx,hy=self._point()
            strength=ramp(t,-1.08,-.27)
            jerking=sin(20*t)*ramp(t,-1.6,-1.1)
            tipx=hx+36-25*strength+jerking*2
            tipy=hy-38-9*strength+4*jerking
            p.setBrush(Qt.NoBrush)
            path=QPainterPath(QPointF(hx-2,hy+3))
            path.quadTo(hx+4-strength*15,hy-44,tipx,tipy)
            for col,w in (('#643923',2.9),('#efb45b',1.65)):
                p.setPen(QPen(QColor(col),w))
                p.drawPath(path)
            for u in (.08,.4,.72,.98):
                pt=path.pointAtPercent(u)
                disk(p,(pt.x(),pt.y()),1.22,1.22,QColor('#fff3b1'))
            fy=-6+2*sin(t*8)+jerking*3
            path=QPainterPath(QPointF(tipx,tipy))
            path.quadTo((tipx+x)*.5+3,(tipy+fy)*.5+9*(1-strength),x,fy)
            p.setPen(QPen(QColor('#f5eece'),.95))
            p.drawPath(path)
            disk(p,(x,fy),3.1,3.1,QColor('#ea4b31'))
            line(p,x-2.5,fy,x+2.5,fy,'#fff4c2',1.45)
            if -1.52<t<-1.12:
                for i in (-1,0,1):
                    line(p,x+i*6,fy-12+abs(i)*2,x+i*9,fy-18+abs(i)*4,'#fff19d',2.)
        if 0<=t<1.22:
            f=clamp(t/.63)
            # An over-enthusiastic yank. The catch arcs back and splashes the angler.
            if f<1:
                self.prop(p,'fish',85-99*f,-8-96*arc(f,0,1)-30*f,36+12*f,-45+400*f)
            for age,ox,oy in ((t,85,-6),(t-.6,-8,-34)):
                if 0<=age<.59:
                    p.save()
                    r=age/.59
                    p.setOpacity(1-r**3)
                    for i in range(14):
                        dx=sin(i*2.4)*45*r
                        dy=-(41+i%5*13)*r+96*r*r
                        if oy+dy>0:continue
                        disk(p,(ox+dx,oy+dy),1.6-r,2.1-r,QColor('#88e2ff'))
                        disk(p,(ox+dx-.4,oy+dy-.6),.55,.55,QColor('#f6ffff'))
                    p.restore()
        burst(p,0,-74,t-1.64,'#fff390',44,9,.6)

    def wind(self,p,t,behind):
        if behind:
            if -.84<t<2.38:
                p.setOpacity(.76*ramp(t,-.84,-.51)*(1-ramp(t,1.89,2.38)))
                for i in range(7):
                    u=(t*1.2+.147*i)%1
                    x=-62+242*u
                    y=-28-13*i+5*sin(i+u*7)
                    p.setPen(QPen(QColor('#aee9fcff'),1.24))
                    p.setBrush(Qt.NoBrush)
                    path=QPainterPath(QPointF(x,y))
                    path.quadTo(x+13,y-5,x+29,y-2)
                    p.drawPath(path)
                    if i%2:
                        p.save()
                        p.translate(x,y-7)
                        p.rotate(u*450)
                        disk(p,(0,0),4.2,1.34,QColor('#d8e87f'))
                        p.restore()
            return
        if 0<=t<2.05:
            # Separate prop with a lift, two gusts, and a drift down into the grasp.
            u=clamp(t/2.05)
            v=ramp(t,1.83,2.05)
            x=(self.travel*.72+27)*u**.78+13*sin(u*pi)+8*v
            y=-65-42*sin(pi*u*.88)-14*sin(4*pi*u)-22*v
            self.prop(p,'hat',x,y,46-10*v,11+21*sin(u*pi*4.6)-10*v)
        burst(p,self.travel*.83+22,-95,t-2.05,'#ffdc63',28,7,.43)
        if t>2.48:
            burst(p,self.travel+8,-69,t-2.83,'#ff879e',31,10,.83,'heart')

    def spring(self,p,t,behind):
        ax,ay=self.hook
        if behind:
            if -.68<t<.56:
                a=ramp(t,-.68,-.44)
                fx,fy=self._point()
                for i in (-1,1):
                    x0,y0=fx+i*3,fy+2
                    x1=x0+(ax+7*i-x0)*a
                    y1=y0+(ay-y0)*a
                    path=QPainterPath(QPointF(x0,y0))
                    path.quadTo((x0+x1)/2+i*(3+8*(1-a)),(y0+y1)/2,x1,y1)
                    p.setBrush(Qt.NoBrush)
                    for c,w in (('#692c22',4.5),('#ee9b61',3.5),('#ffcc91',1.8)):
                        p.setPen(QPen(QColor(c),w))
                        p.drawPath(path)
                    for r,c in ((4.4,'#913e25'),(3.7,'#ed9c65'),(2.7,'#ffca8d')):
                        disk(p,(x1,y1),r,r,QColor(c))
                    for d in (-2,0,2):
                        line(p,x1+d,y1-1.5,x1+d,y1+.4,'#d37b4e',.65)
            if .07<t<1.57:
                for i in range(10):
                    lag=.0045*(i+1)
                    x,y,_=self.launch(t-lag)
                    dx=sin(25*i)*14
                    line(p,x+dx,y-33,self.dx+dx,self.dy-33,'#72ffe7a5',1.35)
            return
        burst(p,ax,ay+3,t+.43,'#f6e5b4',26,8,.44)
        burst(p,ax+13,ay+24,t-.67,'#ffe974',43,14,.58)
        if 1.58<t<2.:
            u=(t-1.58)/.42
            p.translate(self.land,-2)
            p.scale(1,.19)
            p.setOpacity(1-u)
            ring(p,0,0,9+52*u,'#ffedad',2.4)

