"""Spider-Man's four screen games. The show owns the targets and clock, the player owns the wrists and support web."""
from math import atan2, cos, degrees, dist, hypot, pi, sin
from PySide6.QtCore import QPointF, QRectF
from PySide6.QtGui import QColor, QPainterPath, QPen
from motion import clamp, lerp, smooth
from performer import Follow
from bubble_finale import Finale
from screen_play import Picture, Planes, Ribbon, Stars, fade, ink
from spider import DRAW, SWING, TUCK, Swing, available, mix
from spider_web import strand
from suit_fx import burst, flare, line

AIM = tuple(f'thwip-{n:02}' for n in range(12))
PITCH = tuple(f'sling-{n:02}' for n in range(12))


def ready(look):
    """Earlier downloads can still play all four games on the original line."""
    if not available(look) or not look.parts.can(*TUCK):
        return False
    parts = look.parts
    return (all(parts.point(k,'grip') and parts.point(k,'carry') for k in (*SWING,*DRAW,*AIM,*PITCH))
            and all(k.startswith('invert') and parts.point(k,'carry') and parts.point(k,'ankle')
                    for k in parts.motion.get('invert-release',())))


def frame(sequence, u):
    return sequence[round(clamp(u)*(len(sequence)-1))]


def sight(player, goal, lift=0):
    """Point the shooting wrist at a target in the moving shoulder's local coordinates."""
    x,y = player.place.now
    a = degrees(atan2(goal[1]-y+8,abs(goal[0]-x)+1))-player.side*player.bank.now[0]
    return clamp((a+66)/144+lift)


class WebBubbles(Finale):
    """Pin an orb web, pull its centre, then flip clear of the collapsing silk."""
    station = (.32,.66)
    accent = '#aadfff'

    def hub(self,screen,t):
        x,y,w,h = screen
        pull = smooth((t-1.94)/1.13)
        return x+w*(.55-.14*pull),y+h*(.43+.18*pull)

    def arrange(self):
        for b in self.last:
            _,_,w,h = b['screen']
            d = dist(b['spot'],self.hub(b['screen'],0))/hypot(w,h)
            b['hit'] = 2.16+1.03*clamp(1-1.7*d)

    def place(self,b,t=None):
        x,y,age = super().place(b,t)
        if 'hit' in b:
            u = (self.t if t is None else t)-self.sweep
            f = smooth((u-1.94)/1.13)
            x,y = mix((x,y),self.hub(b['screen'],u),.76*f)
        return x,y,age

    def finale(self,p,k):
        u = self.beat
        if u<.65:return
        for screen in self.screens:
            x,y,w,h = screen
            hub = self.hub(screen,u)
            f = smooth((u-.65)/.43)
            pull = smooth((u-1.94)/1.13)
            opacity = k*(1-smooth((u-2.96)/.55))
            p.save()
            p.setOpacity(opacity)
            strand(p,self.hand,hub,f,self.t)
            if f==1:
                flare(p,*hub,27,self.accent,k)
                reach = smooth((u-1.08)/.66)*(1-.87*pull)
                # Each strand ends at a fixed anchor. The inner rings bow
                # towards the centre, then tighten as he takes up the slack.
                ends = []
                for j in range(16):
                    a = j*pi/8
                    d = .5/max(abs(cos(a)),abs(sin(a)))
                    end = x+w*(.5+d*cos(a)),y+h*(.5+d*sin(a))
                    ends.append(end)
                    line(p,*hub,*mix(hub,end,reach),ink(self.accent,.81),1.35)
                for j in range(1,6):
                    r = j*.176*(1-.87*pull)
                    if reach<r:continue
                    path = QPainterPath(QPointF(*mix(hub,ends[0],r)))
                    for a,b in zip(ends,ends[1:]+ends[:1]):
                        control = mix(hub,mix(a,b,.5),r*(.84+.15*pull))
                        path.quadTo(*control,*mix(hub,b,r))
                    p.strokePath(path,QPen(ink('#e5faff',.76),1.25))
                if u>1.57:
                    for b in self.last:
                        if b['screen']!=screen or b['popped'] is not None:continue
                        end = self.place(b)[:2]
                        strand(p,hub,end,smooth((u-1.57)/.34),self.t)
            p.restore()

    def burst(self,p,b,x,y,r,gone,left):
        if 'hit' not in b:return super().burst(p,b,x,y,r,gone,left)
        burst(p,x,y,gone*.5,'#d8f6ff',r*1.41,10,.5)

    def flip(self):
        return -1. if self.over is None else (self.t-self.over-.54)/.8

    def action(self,pose):
        t = self.t
        if self.over is not None:
            # The tension drops out as the last bubble bursts.
            return frame(SWING[11:28],.5+.5*cos((t-self.over)*5)),0
        if self.beat>=0:
            u = self.beat
            pose.side = 1
            pull = smooth((u-1.87)/.66)
            pose.x += 43*sin(pi*clamp(u/1.7))-59*pull
            pose.y -= 52*sin(pi*clamp(u/1.84))
            if u<.74:
                return frame(AIM,sight(self.actor,self.hub(self.screens[0],u))),-13*sin(pi*u/.74)
            return frame(DRAW,.14+.8*pull),-18+42*pull
        shot = self.shot
        wind = self.charge()
        recoil = self.recoil/(15*self.k)
        pose.y += 14*sin(t*3.1)-11*recoil
        if shot and shot['hit'] is None:
            # Cock the arm, then snap through before the shot reaches the bubble.
            aim = sight(self.actor,self.aim,-.25*(1-wind))
            return frame(AIM,aim),pose.side*(wind-1)*16
        if self.power:
            return frame(AIM,sight(self.actor,self.aim,-.18*recoil)),-pose.side*16*recoil
        return frame(AIM,sight(self.actor,self.aim,.17*sin(t*5))),pose.side*6*sin(4*t)

    def front(self,p):
        if self.power:
            p.save()
            p.setOpacity(self.power)
            a,b = self.beam()
            strand(p,a,b,1.,self.t)
            flare(p,*b,15,'#bbf4ff',.85)
            p.restore()
        if self.charge():
            flare(p,*self.hand,10*self.k,'#e8fbff',self.charge())


def spider_pattern():
    """Eight bent legs radiating from the head and abdomen of a single constellation."""
    points = [(.5,.22),(.59,.39),(.56,.51),(.62,.66),(.5,.84),(.38,.66),(.44,.51),(.41,.39)]
    lines = [(n,(n+1)%8) for n in range(8)]
    for side in (-1,1):
        for joint,x,y,u,v in ((1,.23,.24,.31,.04),(1,.33,.32,.47,.17),
                              (2,.34,.56,.46,.74),(3,.24,.79,.27,.97)):
            i = len(points)
            points.extend([(.5+side*x,y),(.5+side*u,v)])
            root = joint if side>0 else 8-joint
            lines.extend([(root,i),(i,i+1)])
    return points,lines


class WebStars(Stars):
    def prepare(self):
        self.picture = Picture(self,1.5,spider_pattern())
        self.done = self.picture.done
        self.life = self.done+3.4

    def flip(self):
        return (self.t-self.done-1.2)/.88

    def action(self,pose):
        z,t = self.picture,self.t
        if t<z.thrown+.3:
            # The wrist flicks at each release. The larger weight shift spans several stars.
            at = min(z.throws,key=lambda a:abs(a-t))
            reach = 1-smooth(abs(t-at)/.115)
            pose.y += 18*sin(3*t)
            wind = 4+1.6*sin(3*t)
            return frame(PITCH,lerp(wind,8,reach)/11),-12*cos(4*t)+6*reach
        if t<self.done+.1:
            pen = z.pen(t)
            # Leave space for the silk between the wrist and pen, even on short strokes.
            pose.x -= 33*self.k
            pose.y += 20*sin(3.1*t)
            return frame(AIM,sight(self.actor,pen,.1*sin(t*7))),pose.tilt
        return frame(SWING[12:29],.5+.5*cos((t-self.done)*3.5)),14*sin(t*4)

    def paint(self,p):
        self.sky(p,self.picture,fade(self.t,self.life,.8,1.2))

    def front(self,p):
        if self.beam():
            p.save()
            p.setOpacity(self.beam())
            strand(p,self.hand,self.picture.pen(self.t),1.,self.t)
            p.restore()


class WebPlanes(Planes):
    def action(self,pose):
        # The next plane is in the palm for .3 s. Reach full extension at release.
        t = self.t
        plane = next((b for b in self.rows if t<b['born']+.24),None)
        if plane:
            beat = t-plane['born']
            if beat>.11:
                # Recover through the bent elbow before the next wind-up or hand change.
                u = smooth((beat-.11)/.13)
                return frame(DRAW,.78*(1-u)),pose.side*15*(1-u)
            if -.48<beat:
                u = .30*smooth((beat+.48)/.23)+.43*smooth((beat+.21)/.21)+.27*smooth(beat/.11)
                pose.x += pose.side*18*sin(pi*u)
                pose.y -= 22*sin(pi*u)
                return frame(PITCH,u),pose.side*lerp(-15,15,u)
        return frame(SWING[11:29],.5+.5*cos((t-1.52)*5)),16*sin(t*3)

    def flip(self):
        return (self.t-self.rows[-1]['born']-.74)/.86

    def tethers(self):
        for b,x,y,_,_ in self.flying():
            age = self.t-b['born']
            if age<.22:
                yield (x,y),1-smooth(age/.22)

    def rects(self):
        yield from super().rects()
        for end,_ in self.tethers():
            yield QRectF(QPointF(*self.hand),QPointF(*end)).normalized().adjusted(-12,-12,12,12)

    def front(self,p):
        super().front(p)
        for end,k in self.tethers():
            p.save()
            p.setOpacity(k)
            strand(p,self.hand,end,1.,self.t)
            p.restore()


class WebRibbon(Ribbon):
    def action(self,pose):
        vx,vy = self.speed
        speed = clamp(hypot(vx,vy)/460)
        # Tuck at a turn, stretch out on the fast part of the arc.
        pose.y += 24*sin(self.t*3.4)
        key = frame(AIM,sight(self.actor,self.goal,.15*sin(self.t*5)*speed))
        return key,clamp(vx*.05,-23,23)

    def flip(self):
        return ((self.t-2.75)%5.2-.5)/.84

    def end(self):
        # The web pays out from the palm as the pointer moves away.
        return mix(self.hand,self.goal,.88)

    def paint(self,p):
        # Cross the silk at intervals fixed to the trail clock so the knots stay put.
        k = fade(self.t,self.life,.5,.85)
        last = cross = None
        for n,(at,x,y) in enumerate(self.path):
            age = clamp(1-(self.t-at)/self.LAG)
            if n:
                _,a,b = self.path[n-1]
                length = hypot(y-b,x-a) or 1.
                radius = age*(6+3*sin(7*at))
                dx,dy = (y-b)*radius/length,(a-x)*radius/length
                left,right = (x+dx,y+dy),(x-dx,y-dy)
                colour = QColor.fromHsvF((at*.16)%1,.65,1.)
                line(p,a,b,x,y,ink(colour,.23*k*age),max(.5,age*16))
                line(p,a,b,x,y,ink(colour,.95*k*age),max(.5,age*3))
                if last:
                    for start,finish in zip(last,(left,right)):
                        line(p,*start,*finish,ink('#cceeff',.8*k*age),1.)
                if cross is None or int(at*22)!=cross[0]:
                    if cross:
                        line(p,*cross[1],*right,ink('#e4f6ff',.85*k*age),.85)
                        line(p,*cross[2],*left,ink('#e4f6ff',.85*k*age),.85)
                    cross = int(at*22),left,right
                last = left,right
        if self.tip:
            line(p,*self.tip,*self.end(),ink('#ddf6ff',k),1.8)

    def front(self,p):
        if self.tip:
            p.save()
            # Let go of the tail briefly while trading hands.
            grip = 1.
            if self.actor.switch:
                grip = 1-smooth((self.t-self.actor.switch[0])/.15)
            p.setOpacity(self.on()*grip*smooth((self.t-self.actor.last)/.12))
            strand(p,self.hand,self.end(),1.,self.t)
            p.restore()


class WebPlayer:
    """Drive a Swing from the game's moving waypoints, using one wrist for support and one for play."""
    games = dict(bubbles=WebBubbles,stars=WebStars,planes=WebPlanes,ribbon=WebRibbon)
    glow = '#c6f1ff'

    def __init__(self,stage):
        self.stage,self.body = stage,stage.hero
        self.rider = Swing(stage)
        self.start = self.rider.center
        self.full = clamp(stage.floor*.225/(30*self.body.u),1.,1.6)
        self.scale = 8.8*self.body.u*self.full/58
        self.place = Follow(self.start,21.)
        self.bank = Follow((0.,),20.)
        self.side = 1
        self.switch = None
        self.last = self.cast = 0.
        self.reach = self.takeoff = 0.
        self.hook = None

    def anchor(self,show,side):
        """Pick a fixed point ahead of the current swing, on the rider's display."""
        x,y = self.place.now
        vx,_ = self.place.speed
        def gap(screen):
            a,b,w,h = screen
            return hypot(x-clamp(x,a,a+w),y-clamp(y,b,b+h))
        left,top,w,h = min(show.screens,key=gap)
        reach = clamp(.28*vx,-.2*w,.2*w)-side*min(105,.14*w)
        return clamp(x+reach,left+26,left+w-26),top+15

    def launch(self,show,pose,t,dt):
        g = self.rider
        if self.hook is None:
            self.side = 1 if pose.x>self.start[0] else -1
            self.hook = self.anchor(show,-self.side)
        if t<.38:
            sequence = ('invert',*self.stage.c.parts.motion.get('invert-release',()),'invert-cast')
            g.pose(frame(sequence,t/.21),self.start,180,-self.side)
            if t>.21:
                g.web.lines.append((g.joint('carry'),self.hook,smooth((t-.21)/.17)))
            return
        if g.inverted:
            g.web.release()
            g.pin = self.hook
            self.last = t
        u = clamp((t-.38)/.98)
        x,y = self.place.step((pose.x,pose.y),dt)
        y += 38*sin(pi*u)**2
        angle = self.side*lerp(180,-8*sin(pi*u),smooth(u/.62))
        g.ride((x,y),self.side,angle,28*u)

    def take(self,pose,t,dt):
        g = self.rider
        show = self.stage.spectacle
        self.body.scale.snap(lerp(1.,self.full,smooth((t-.3)/1.1)))
        if t<1.36:
            self.launch(show,pose,t,dt)
            return

        key,tilt = show.action(pose)
        x,y = self.place.step((pose.x,pose.y),dt)
        vx,vy = self.place.speed
        # A deeper swing at speed. The hips trail the planted hand when braking.
        dip = min(36,hypot(vx,vy)*.066)
        pad = min(76,18*self.body.u*self.full)
        center = clamp(x,show.left+pad,show.right-pad),clamp(y+dip,show.top+pad,show.bottom-pad)
        roll = show.flip()
        if 0<=roll<=1:
            if g.pin:
                g.web.release()
                g.pin = self.switch = None
                self.takeoff = self.bank.now[0]
            spin = roll-.65*sin(2*pi*roll)/(2*pi)
            angle = self.takeoff*(1-roll)+self.side*360*spin
            rise = clamp(center[1]-show.top-pad,0,58)
            g.pose(frame(TUCK,sin(pi*roll)**2),(center[0],center[1]-rise*4*roll*(1-roll)),angle,self.side)
            return

        # Pass the load between fists before changing direction. A fresh strand
        # leaves the far wrist while the first one is still bearing his weight.
        if g.pin is None:
            self.side = pose.side
            self.bank = Follow((0.,),20.)
        elif not self.switch and pose.side!=self.side and t-self.last>.23:
            self.switch = t+.006*self.reach,self.anchor(show,pose.side)
        # The shooting arm must sweep through the intervening angles, even if
        # a bubble bursts under the pointer and the target changes in one tick.
        if key in AIM:
            goal = 0 if self.switch or -.16<roll<0 else AIM.index(key)
            self.reach += clamp(goal-self.reach,-115*dt,115*dt)
            key = AIM[round(self.reach)]
        else:
            self.reach = 0
        if self.switch:
            when,target = self.switch
            u = (t-when)/.15
            if 0<=u<1:
                angle, = self.bank.step((0.,),dt)
                g.ride(center,self.side,angle,28+7*u)
                g.web.lines.append((g.joint('carry'),target,smooth(u/.7)))
                return
            if u>=1:
                g.web.release()
                g.pin = target
                self.side *= -1
                self.last = t
                self.switch = None

        if not g.pin or (not self.switch and t-self.last>1. and
                         (abs(x-g.pin[0])>290 or y<g.pin[1]+35 or y-g.pin[1]>show.h)):
            if g.pin:g.web.release()
            g.pin = self.anchor(show,self.side)
            self.cast = self.last = t
        lean = degrees(atan2(g.pin[0]-x,max(62,center[1]-g.pin[1])))
        angle, = self.bank.step((clamp(tilt+.45*lean,-43,43),),dt)
        g.pose(key,center,angle,self.side)
        if t-self.cast<.16:
            g.web.lines[0] = g.joint('grip'),g.pin,smooth((t-self.cast)/.16)
        if -.34<roll<0:
            g.web.alert = g.point(0,-19)

    def hand(self):
        return self.body.hand()

    def home(self):
        """Catch the notch web in the free hand, reel up and lock it between the boots."""
        g = self.rider
        side = self.side
        start = g.center
        angle = g.angle%360
        if angle>180:angle -= 360
        for u in g.frames(.28):
            g.pose(frame(DRAW,.62*(1-smooth(u/.6))),start,angle*(1-smooth(u)),side)
            g.web.lines.append((g.joint('carry'),self.stage.anchor(),smooth((u-.35)/.65)))
            yield 0
        if g.pin:g.web.release()
        length = .94+dist(start,self.stage.anchor())/1200
        ax,ay = self.stage.c.parts.point('invert','ankle')
        for u in g.frames(length):
            self.body.scale.snap(lerp(self.full,1.,smooth(u/.8)))
            g.pin = x,y = self.stage.anchor()
            end = (x-side*ax*self.body.u,y+self.stage.want+(ay+7)*self.body.u)
            center = mix(start,end,smooth(u))
            if u<.18:
                g.ride(center,side,0,28+7*u/.18,changing=True)
            elif u<.82:
                g.ride(center,-side,-side*180*smooth((u-.4)/.42),28*(.82-u)/.64)
            else:
                g.catch_line(center,side,(u-.82)/.18)
            yield 0

    def done(self):
        self.body.scale.snap(1.)
        self.rider.close()
