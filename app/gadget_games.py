"""Iron Man's targeting system and Batman's returning throws for Bubble pop."""
from math import dist, pi, sin
from PySide6.QtCore import QPointF
from PySide6.QtGui import QPainterPath, QPen
from airborne import mix
from bubble_finale import Finale
from motion import clamp, smooth
from performer import Pose
from screen_play import ink
from suit_fx import burst, flare, line, ring


def flight(a,b,f,bend):
    x,y = mix(a,b,f)
    d = max(1,dist(a,b))
    offset = 4*f*(1-f)*min(abs(bend),d*.44)/d*(1 if bend>0 else -1)
    return x-(b[1]-a[1])*offset,y+(b[0]-a[0])*offset


class Salvo(Finale):
    """Lock targets on the HUD, then fan out guided charges from both palms."""
    station = (.5,.78)
    accent = '#39dfff'

    def arrange(self):
        # Use the nearer gauntlet and clear the highest targets first.
        self.last.sort(key=lambda b:self.place(b)[1])
        for i,b in enumerate(self.last):
            f = i/len(self.last)
            b['palm'] = 1 if self.place(b)[0]>self.w*.5 else -1
            b['lock'] = .28+f*.58
            b['fire'] = 1.27+1.48*f
            b['hit'] = b['fire']+.59+.24*(1-f)

    def palm(self,side):
        scene = self.actor.scene
        return scene.world(scene.hand(side))

    def advance(self):
        for b in self.last:
            if b['popped'] is None and self.beat>=b['fire'] and 'launch' not in b:
                b['launch'] = self.palm(b['palm'])

    def pose(self):
        if self.beat<0:return super().pose()
        k = self.power_level()
        recoil = sum(sin(pi*clamp((self.beat-b['fire'])/.16)) for b in self.last or ())
        x,y = self.body
        lift = 88*k-6*recoil
        return Pose(x,y+3*recoil,1,front=(24+lift,39+lift,49+lift),
                    back=(-24-lift,-39-lift,-49-lift),nod=7*k,light=k,on=self.on())

    def finale(self,p,k):
        for b in self.last:
            if b['popped'] is not None:continue
            x,y,_ = self.place(b)
            u = smooth((self.beat-b['lock'])/.35)
            if not u:continue
            r = b['size']+7+19*(1-u)
            for i in range(4):
                ring(p,x,y,r,ink(self.accent,u*.83),1.45,90*i-21+62*(1-u),42)
            if 'launch' not in b:continue
            f = clamp((self.beat-b['fire'])/(b['hit']-b['fire']))
            a = b['launch']
            bend = b['palm']*self.h*.22
            for j in range(9,0,-1):
                v = max(0.,f-.032*(j-1))
                pt = flight(a,(x,y),v,bend)
                tail = flight(a,(x,y),max(0,v-.032),bend)
                line(p,*tail,*pt,ink(self.accent,1-j*.1),4-j*.32)
            flare(p,*pt,22,self.accent)
            line(p,*tail,*pt,'#fffadf',3.)
        for side in (-1,1):
            flare(p,*self.palm(side),31,self.accent,k)

    def burst(self,p,b,x,y,r,gone,left):
        if 'launch' not in b:return super().burst(p,b,x,y,r,gone,left)
        flare(p,x,y,r*2.1,'#ff7425',left*(1-gone)**2)
        burst(p,x,y,gone*.5,'#ffcb6a',r*1.6,14,.5)


def batarang(p,point,angle,k):
    p.save()
    p.translate(*point)
    p.rotate(angle)
    p.setOpacity(p.opacity()*k)
    path = QPainterPath(QPointF(-25,-8))
    path.quadTo(-9,-7,0,4)
    path.quadTo(9,-7,25,-8)
    path.quadTo(14,-1,10,7)
    path.quadTo(5,4,0,12)
    path.quadTo(-5,4,-10,7)
    path.quadTo(-14,-1,-25,-8)
    p.fillPath(path,ink('#101628',1))
    p.strokePath(path,QPen(ink('#ffda7c',1),1.65))
    p.restore()


class Ricochet(Finale):
    """Three spinning Batarangs rebound through separate groups and return."""
    accent = '#ffc560'
    station = (.46,.61)
    flights = ()

    def arrange(self):
        self.flights = []
        # Divide the field into lanes so throws fan out instead of retracing one another.
        ordered = sorted(self.last,key=lambda b:self.place(b)[0])
        n = min(3,len(ordered))
        for i in range(n):
            lane = ordered[i*len(ordered)//n:(i+1)*len(ordered)//n]
            lane.sort(key=lambda b:self.place(b)[1],reverse=i%2==0)
            start = 1.02+i*.2
            for j,b in enumerate(lane):
                b['hit'] = start+.44+j*min(.27,1.9/len(lane))
            self.flights.append((start,lane))

    def advance(self):
        for start,lane in self.flights:
            if self.beat>=start and 'launch' not in lane[0]:
                lane[0]['launch'] = self.hand

    def pose(self):
        if self.beat<0:return super().pose()
        x,y = self.body
        swing = sin(2.36*self.beat)*self.power_level()
        # Draw back, flick once per throw, and fold the elbow on the return.
        cast = smooth((self.beat-.36)/.63)*(1-smooth((self.beat-2.93)/.84))
        flick = sum(sin(pi*clamp((self.beat-start+.1)/.2)) for start,_ in self.flights)
        return Pose(x+self.w*.13*swing,y+34*swing*swing,self.side,
                    front=(38+66*cast+12*flick,56+53*cast+36*flick,115),on=self.on())

    def finale(self,p,k):
        for i,(start,lane) in enumerate(self.flights):
            if 'launch' not in lane[0]:continue
            a = lane[0]['launch']
            for j,b in enumerate([*lane,None]):
                end = b['hit'] if b else start+.59
                goal = self.place(b,b['popped'])[:2] if b else self.hand
                if self.beat<end:
                    f = (self.beat-start)/(end-start)
                    bend = (-1)**(i+j)*min(88,self.h*.14)
                    tip = flight(a,goal,f,bend)
                    for n in range(1,10):
                        tail = flight(a,goal,max(0,f-.048*n),bend)
                        line(p,*tip,*tail,ink(self.accent,k*(1-n*.1)),3-n*.26)
                        tip = tail
                    batarang(p,flight(a,goal,f,bend),self.beat*890+i*65,k)
                    break
                a,start = goal,end

    def burst(self,p,b,x,y,r,gone,left):
        if 'hit' not in b:return super().burst(p,b,x,y,r,gone,left)
        burst(p,x,y,gone*.5,self.accent,r*1.7,11,.5)
