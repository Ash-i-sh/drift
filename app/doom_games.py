"""Doom directs the four display games with his gauntlets."""
from math import cos, sin, pi, hypot
from PySide6.QtCore import QRectF, Qt
from airborne import around, mix, span
from doom_fx import JADE, GOLD, ICE, seal, lightning
from motion import clamp, smooth
from bubble_finale import Finale
from screen_play import Stars, Picture, Planes, Ribbon, fade, ink
from suit_fx import disk, flare, line, ring


class Storm(Finale):
    """Doom brings two walls of his force field together on each display."""
    accent = JADE
    station = (.5,.79)

    def action(self,pose):
        u = self.beat
        if u>=0:
            if u<.4:return self.actor.lower(u/.4),0.
            close = smooth((u-1.4)/1.88)
            self.actor.shield = self.power_level()*.83
            pose.y -= 35*sin(pi*close)
            return self.actor.frame('ward',9*smooth((u-.4)/.84)+9*close),0.
        if self.t<1.26:return self.actor.frame('channel',4*smooth((self.t-.86)/.4)),0.
        kick = self.recoil/(15*self.k)
        return self.actor.aim_at(self.aim,self.side*(self.charge()-kick*2)),self.side*(6*kick-2*self.charge())

    def closing(self):
        return smooth((self.beat-1.4)/1.88)

    def reached(self,b):
        left,_,w,_ = b['screen']
        gap = abs(self.place(b)[0]-left-w/2)+b['size']
        return self.beat>=1.4 and gap>=w*.5*(1-self.closing())

    def finale(self,p,k):
        for left,top,w,h in self.screens:
            p.save()
            p.setClipRect(QRectF(left,top,w,h),Qt.IntersectClip)
            radius = max(23.,h/19)
            for side in (-1,1):
                edge = left+w*.5*(1+side*(1-self.closing()))
                y = top+h*.48
                glow = k*smooth((self.beat-.56)/.62)
                for dx,width,alpha in ((0,31,.1),(0,7,.36),(0,2.2,1.),(9*side,1.,.67)):
                    line(p,edge+dx,top,edge+dx,top+h,ink(ICE if width<3 else JADE,glow*alpha),width)
                for j in range(4):
                    x = edge+side*(.61+1.5*j)*radius
                    for i in range(-1,14):
                        cy = top+(i+.5*(j%2))*1.732*radius
                        points = [(x+radius*cos(n*pi/3),cy+radius*sin(n*pi/3)) for n in range(6)]
                        colour = ink(JADE,glow*(.42-.086*j)*(.8+.2*sin(self.t*5+i)))
                        for a,b in zip(points,points[1:]+points[:1]):line(p,*a,*b,colour,1.4)
                seal(p,(edge,y),radius*1.35,self.t*side,glow)
                if left==top==0:
                    hand = self.hand if side>0 else self.actor.point(*self.actor.body.art_point('other'))
                    lightning(p,hand,(edge,y),self.t+side,glow*.71)
            p.restore()

    def burst(self,p,b,x,y,r,gone,left):
        seal(p,(x,y),r*(1+gone*.45),self.t+gone,left*(1-gone))
        for j in range(10):
            a = j*pi/5+b['phase']
            d = r*(1+.84*gone)
            line(p,x+.8*d*cos(a),y+.8*d*sin(a),x+d*cos(a),y+d*sin(a),ink(GOLD,left*(1-gone)),1.6)

    def rects(self):
        yield from super().rects()
        if self.power:yield span(*self.beam(),23)

    def front(self,p):
        if self.power:lightning(p,*self.beam(),self.t,self.power)
        if self.charge():seal(p,self.hand,22*self.k,self.t,self.charge())


# Trace a peaked hood, both angled eye slots, the nose bridge and the grille.
MASK = [(0.5,.01),(.78,.13),(.91,.45),(.86,.78),(.66,.94),(.34,.94),(.14,.78),(.09,.45),(.22,.13),
        (.21,.32),(.43,.42),(.4,.5),(.22,.45),(.79,.32),(.57,.42),(.6,.5),(.78,.45),
        (.46,.61),(.54,.61),(.36,.72),(.64,.72),(.68,.8),(.32,.8)]
LINES = [(j,(j+1)%9) for j in range(9)]+[(8,9),(9,10),(10,11),(11,12),(12,9),
         (10,17),(17,18),(18,14),(14,15),(15,16),(16,13),(13,14),(13,1),
         (19,20),(20,21),(21,22),(22,19)]


class Visage(Stars):
    def prepare(self):
        self.picture = Picture(self,1.5,(MASK,LINES))
        self.done = self.picture.done
        self.life = self.done+3.4

    def action(self,pose):
        t,z = self.t,self.picture
        if t<z.thrown+.42:
            flick = cos((t-z.thrown)*10*pi)
            return self.actor.frame('channel',smooth((t-.86)/.66)*(5+.85*flick+sin(t*4)-3*smooth((t-z.thrown)/.42))),-3*sin(t*4)
        if t<self.done:return self.actor.aim_at(z.pen(t)),pose.tilt*.48
        age = t-self.done
        if age<.52:return self.actor.lower(age/.52),0.
        return self.actor.frame('ward',18*smooth((age-.52)/2.55)),0.

    def paint(self,p):
        z = self.picture
        k = fade(self.t,self.life,.8,1.2)
        self.sky(p,z,k)
        for i in (9,13):
            a,b = z.points[i:i+2]
            f = k*smooth((self.t-self.done+.12)/.64)
            if f:
                line(p,*a,*b,ink(JADE,f),4)
                flare(p,*mix(a,b,.58),23,JADE,f)

    def rects(self):
        yield from super().rects()
        yield around(self.hand,24)
        if self.beam():yield span(self.hand,self.picture.pen(self.t),20)
        if self.t>self.done-.12:
            for i in (9,13):yield around(mix(*self.picture.points[i:i+2],.58),26)

    def front(self,p):
        if self.beam():lightning(p,self.hand,self.picture.pen(self.t),self.t,self.beam(),.65)
        seal(p,self.hand,14+2*sin(5*self.t),self.t,self.on())


class Squadron(Planes):
    """Forge planes in a rotating seal and send them out with a punch or a backhand."""
    def prepare(self):
        super().prepare()
        for i,b in enumerate(self.rows):b['hue'] = (JADE,GOLD,'#37ad96')[i%3]

    def action(self,pose):
        for b in self.rows:
            age = self.t-b['born']
            if age>.24:continue
            k = smooth((age+.48)/.48)
            pose.y -= 8*sin(k*pi)
            # Cross the gauntlet in front of the chest for launches to the left.
            if b['side']<0:
                return self.actor.frame('channel',10*k+8*clamp(age/.24)),5*k
            return self.actor.frame('bolt',10*k+6*clamp(age/.24)),-7*sin(pi*k)
        age = self.t-self.rows[-1]['born']-.24
        if age<.48:return self.actor.frame('channel',3*smooth(age/.48)),0.
        return self.actor.aim_at(self.gaze(),1.5*cos(age*4)),3*sin(age*3)

    def gaze(self):
        last = self.rows[-1]
        if last['sent']:return self.course(last,min(self.t,last['born']+last['long']))
        return super().gaze()

    def rects(self):
        yield from super().rects()
        yield around(self.hand,80)
        for b in self.rows:
            if b['sent'] and self.t-b['born']<.46:yield around(b['sent'],54)

    def front(self,p):
        for b in self.rows:
            age = self.t-b['born']
            if -.38<age<.46:
                at = b['sent'] or self.hand
                k = sin(pi*(age+.38)/.84)
                seal(p,at,14+24*k,self.t*2,k)
        super().front(p)


class Runes(Ribbon):
    """Twin strands of light with tiny gold diamonds fixed to their time of creation."""
    def end(self):
        return mix(self.hand,self.goal,.95)

    def action(self,pose):
        if self.t<1.24:return self.actor.frame('channel',4*smooth((self.t-.86)/.38)),0.
        if self.t>self.life-.5:return self.actor.lower(1-(self.life-self.t)*2),0.
        return self.actor.aim_at(self.goal,1.3*sin(self.t*4)),clamp(self.speed[0]*.016,-9,9)

    def rects(self):
        yield from super().rects()
        if self.tip:
            yield span(self.hand,self.tip,28)
            yield around(self.tip,35)

    def paint(self,p):
        k = fade(self.t,self.life)
        last = None
        beat = None
        for n,(at,x,y) in enumerate(self.path):
            u = clamp(1-(self.t-at)/self.LAG)
            _,a,b = self.path[max(0,n-2)]
            _,c,d = self.path[min(len(self.path)-1,n+2)]
            h = 11*u*sin(at*13)/(hypot(c-a,d-b) or 1)
            points = [(x+(d-b)*h*j,y-(c-a)*h*j) for j in (-1,0,1)]
            if last:
                for i,tint in enumerate((JADE,ICE,GOLD)):
                    line(p,*last[i],*points[i],ink(tint,u*k),(.5+2*u) if i!=1 else .85)
                line(p,*last[1],x,y,ink(JADE,.17*u*k),10)
            if int(at*5)!=beat:
                beat = int(at*5)
                ring(p,x,y,4*u,ink(GOLD,k*u),1.2)
                disk(p,(x,y),1.4,1.4,ink(ICE,k*u))
            last = points

    def front(self,p):
        if self.tip:
            lightning(p,self.hand,self.tip,self.t,self.on(),.56)
            seal(p,self.tip,21,self.t*2,self.on())


GAMES = dict(bubbles=Storm,stars=Visage,planes=Squadron,ribbon=Runes)
