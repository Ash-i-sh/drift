"""A portal opens somewhere on one of the displays, someone steps out, and Iron Man deals with them.

The opponent attacks twice, each time in another way, and he blocks, dodges and strikes back before he ends it. The place,
the opponent, its attacks, the way it ends and how he celebrates are drawn anew for every fight, and nothing comes back
while there is something else to show (`choose`). After that a fight is fixed: every position is a track of (time, value)
rows, and `acts` lists what the opponent does when, so the scene stays a function of its clock like the others in
`suit_display`. What an attack looks like for each character is up to `suit_foes.Foe`.

Everything that is painted is an item with `rect(t)`, and `region` repaints exactly those."""
from math import atan2, ceil, cos, degrees, hypot, pi, radians, sin
import random
import report
from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QPainterPath, QPen, QRadialGradient
from armour import UNIT
from motion import clamp, lerp, smooth
from suit_flight import Route, Wings
from suit_foes import HIT, KINDS, ORIGINALS, Foe, rivals
from suit_fx import flare, line, ring
from suit_views import disk

ICE = '#88efff'
WHITE = '#f2feff'
REST = (15,22,26)
GUARD = (48,150,165)
UP = (172,177,179)
LEGS = (9,-4,0)
BLOCK = (74,166,172)
GATES = (('#ffb35c','#ff6a3d','#3a0d1f'), ('#b98cff','#6f4bff','#150b3a'), ('#7dffc4','#1fc7a0','#04251f'))
CHEERS = ('fist','hips','dust','salute')


def shade(colour, alpha):
    c = QColor(colour)
    c.setAlphaF(clamp(alpha))
    return c


def key(t, rows):
    """The value of a track. The optional third entry of a row says how it is reached: 'in' gains speed, 'out' loses it."""
    if t <= rows[0][0]:
        return rows[0][1]
    for a,b in zip(rows,rows[1:]):
        if t < b[0]:
            u = (t-a[0])/(b[0]-a[0])
            u = u*u if b[2:] == ('in',) else 1-(1-u)**2 if b[2:] == ('out',) else smooth(u)
            return tuple(lerp(x,y,u) for x,y in zip(a[1],b[1])) if isinstance(b[1],tuple) else lerp(a[1],b[1],u)
    return rows[-1][1]


def mirror(pose):
    return tuple(-a for a in pose)


def heading(a, b):
    """The roll with which he flies head first from a to b."""
    return degrees(atan2(b[0]-a[0],a[1]-b[1]))


def nearest(angle, last):
    return last+(angle-last+180)%360-180


# What appears and disappears by itself. Sizes are in units of the 240 high suit.
class Item:
    front = True
    life = .5

    def __init__(self, f, start, at, **more):
        self.f,self.start,self.at = f,start,at
        self.__dict__.update(more)

    def alive(self, t):
        return self.start < t < self.start+self.life

    def rect(self, t):
        r = self.size*self.f.U
        return QRectF(self.at[0]-r,self.at[1]-r,2*r,2*r)

    def draw(self, p, t):
        self.paint(p,(t-self.start)/self.life,self.f.U)


class Alarm(Item):
    """He has seen something: an exclamation mark over his head."""
    life = .72

    def spot(self):
        s = self.f.s
        x,y = s.world(s.head())
        return x,y-58*self.f.U

    def rect(self, t):
        x,y = self.spot()
        r = 52*self.f.U
        return QRectF(x-r,y-r,2*r,2*r)

    def draw(self, p, t):
        u,U = (t-self.start)/self.life,self.f.U
        x,y = self.spot()
        k = smooth(u/.12)*smooth((1-u)/.25)
        grow = k*(1+.35*sin(pi*clamp(u/.3)))
        flare(p,x,y,46*U*k,ICE,.55*k)
        for width,colour in ((15,'#0b2233'),(9,WHITE)):
            line(p,x,y-20*U*grow,x,y+5*U*grow,shade(colour,k),width*U)
            line(p,x,y+19*U*grow,x,y+19.5*U*grow,shade(colour,k),width*U)


class Hit(Item):
    """A blow: a star with ragged points, sparks and a ring."""
    life = .34
    size = 150
    turn = 0.

    def paint(self, p, u, U):
        U *= self.size/150
        x,y = self.at
        k = 1-u
        grow = 1-(1-u)**3
        flare(p,x,y,118*U*(1-u*.4),'#ffd98a',.9*k)
        for reach,colour in ((88,'#ffb347'),(58,'#fffbe6')):
            star = QPainterPath()
            for j in range(18):
                r = reach*(.45+.55*grow)*(1. if j%2 == 0 else .42)*(1+.22*sin(j*7.3+self.turn))*U
                a = j*pi/9+self.turn
                star.lineTo(x+r*cos(a),y+r*sin(a)) if j else star.moveTo(x+r*cos(a),y+r*sin(a))
            star.closeSubpath()
            p.setPen(Qt.NoPen)
            p.setBrush(shade(colour,k*1.5))
            p.drawPath(star)
        ring(p,x,y,(30+95*grow)*U,shade(WHITE,k),5*U*k+.6)
        for j in range(11):
            a = j*2.4+self.turn
            r = (40+92*grow)*U
            line(p,x+r*cos(a),y+r*sin(a),x+(r+16*U*k)*cos(a),y+(r+16*U*k)*sin(a),shade('#fff2c0',k*1.4),2.6*U+.6)


class Vanish(Item):
    """The opponent is gone: light, a puff and sparks in its colours."""
    life = 1.05
    size = 365

    def paint(self, p, u, U):
        x,y = self.at
        out = 1-(1-u)**3
        k = 1-u
        flare(p,x,y,(150+110*out)*U,self.colours[0],k**2)
        flare(p,x,y,100*U*k,'#ffffff',clamp(1-3*u))
        for n in (0,1):
            ring(p,x,y,(40+(215-60*n)*out)*U,shade((WHITE,self.colours[1])[n],k**1.5),(9-3*n)*U*k+.6)
        for j in range(13):
            # Round clouds that drift apart and thin out.
            a = j*2.4
            r = (28+(80+30*sin(j*5.1))*out)*U
            size = (34+13*sin(j*3.7))*(.55+.6*out)*U
            disk(p,(x+r*cos(a),y+r*sin(a)*.86-26*u*U),size,size,shade(('#ffffff',self.colours[0])[j%3 == 0],.5*k**1.6))
        for j in range(34):
            a = j*2.399
            v = .4+.6*abs(sin(j*12.99))
            qx = x+cos(a)*245*v*out*U
            qy = y+(sin(a)*245*v*out+95*u*u)*U
            r = (3+5*abs(sin(j*4.7)))*U*k**.6
            colour = self.colours[j%3]
            if j%4:
                disk(p,(qx,qy),r,r,shade(colour,k*1.6))
            else:
                for q in (0,pi/2):
                    c,s = cos(q+a+u*4)*r*2.3,sin(q+a+u*4)*r*2.3
                    line(p,qx-c,qy-s,qx+c,qy+s,shade(colour,k*1.6),1.6*U+.8)


class Quake(Item):
    """Light and dust along the lower edge of the display."""
    life = 1.
    front = False

    def rect(self, t):
        return QRectF(self.at[0]-560*self.f.U,self.at[1]-240*self.f.U,1120*self.f.U,244*self.f.U)

    def paint(self, p, u, U):
        x,y = self.at
        out = 1-(1-u)**3
        for n in (0,1,2):
            rx = (90+(420-90*n)*out)*U
            p.setPen(QPen(shade((WHITE,ICE,'#ffc76a')[n],(1-u)*(.95-.2*n)),(9-2*n)*U*(1-u)+.8))
            p.setBrush(Qt.NoBrush)
            p.drawArc(QRectF(x-rx,y-rx*.16,2*rx,rx*.32),0,180*16)
        for j in range(30):
            side = 1 if j%2 else -1
            v = .3+.7*abs(sin(j*12.99))
            qx = x+side*(40+440*v*out)*U
            qy = y-(4+190*abs(sin(j*78.2))*sin(pi*clamp(u*1.1)))*U
            r = (5+7*abs(sin(j*4.7)))*U*(1-u)
            disk(p,(qx,qy),r,r,shade(('#ffe2a8','#d9f8ff','#8b97aa')[j%3],(1-u)*1.3))


class Rocket(Item):
    """A small rocket on a curve, with its smoke."""
    fly = .6

    def __init__(self, f, start, at, goal, bend):
        super().__init__(f,start,at,goal=goal,bend=bend)
        self.life = self.fly+.55

    def place(self, u):
        a,b,c = self.at,self.bend,self.goal
        return tuple((1-u)**2*a[n]+2*u*(1-u)*b[n]+u*u*c[n] for n in (0,1))

    def smoke(self, t):
        for j in range(15):
            at = t-j*.035
            u = (at-self.start)/self.fly
            if 0 < u < 1:
                yield j,self.place(u**1.35)

    def rect(self, t):
        U = self.f.U
        area = QRectF()
        for _,(x,y) in self.smoke(t):
            area = area.united(QRectF(x-34*U,y-34*U,68*U,68*U))
        return area

    def draw(self, p, t):
        U = self.f.U
        for j,(x,y) in self.smoke(t):
            r = (5+1.25*j)*U
            disk(p,(x,y),r,r,shade('#ffe0b0' if j < 3 else '#dfe6f0',.62*(1-j/15)))
        u = (t-self.start)/self.fly
        if not 0 < u < 1:
            return
        (x,y),(a,b) = self.place(u**1.35),self.place(min(1.,u+.03)**1.35)
        flare(p,x,y,31*U,'#ffb347',.9)
        p.save()
        p.translate(x,y)
        p.rotate(degrees(atan2(b-y,a-x)))
        p.scale(U,U)
        p.setPen(QPen(QColor('#2b0c12'),1.2))
        p.setBrush(QColor('#d6a552'))
        p.drawRoundedRect(QRectF(-13,-5,22,10),3,3)
        p.setBrush(QColor('#c8242a'))
        nose = QPainterPath(QPointF(8,-5))
        nose.quadTo(20,-3,22,0)
        nose.quadTo(20,3,8,5)
        nose.closeSubpath()
        p.drawPath(nose)
        p.restore()


class Wave(Item):
    """The thunderclap: arcs of pressed air that run towards the opponent."""
    life = .95
    speed = 780

    def arcs(self, t):
        for n in range(6):
            age = t-self.start-n*.062
            if 0 < age < .62:
                yield n,(26+self.speed*age)*self.f.U,1-age/.62

    def rect(self, t):
        r = max((r for _,r,_ in self.arcs(t)),default=0)+8*self.f.U
        x = self.at[0]
        return QRectF(x if self.side > 0 else x-r,self.at[1]-r*.8,r,1.6*r)

    def draw(self, p, t):
        angle = degrees(atan2(self.at[1]-self.goal[1],self.goal[0]-self.at[0]))
        for n,r,k in self.arcs(t):
            for width,colour,a in ((15,'#5fc8ff',.22),(5.5,WHITE,.85)):
                ring(p,*self.at,r,shade(colour,a*k),width*self.f.U*k+.5,angle-34+3*n,68-6*n)


class Throw(Item):
    """What the opponent throws: the object of its own stories, or a ball of light. It misses, or he strikes it away."""
    size = 74
    drop = 0.

    def place(self, t):
        u = (t-self.start)/self.life
        return lerp(self.at[0],self.goal[0],u),lerp(self.at[1],self.goal[1],u)+(self.drop*u*u-self.arc*4*u*(1-u))*self.f.U

    def rect(self, t):
        r = self.size*self.f.U
        area = QRectF()
        for at in (t,max(self.start,t-.1)):
            x,y = self.place(at)
            area = area.united(QRectF(x-r,y-r,2*r,2*r))
        return area

    def draw(self, p, t):
        U,foe = self.f.U,self.f.foe
        k = smooth((self.start+self.life-t)/.14)
        for j in range(6 if not foe.icon else 4):
            x,y = self.place(max(self.start,t-j*.018))
            flare(p,x,y,(46-5*j)*U,self.colour,(.9-.14*j)*k*(1. if not foe.icon else .5))
        x,y = self.place(t)
        if not foe.icon:
            disk(p,(x,y),14*U,14*U,shade('#ffffff',k))
            return
        p.save()
        p.translate(x,y)
        p.rotate(self.f.o*(t-self.start)*540)
        p.setOpacity(p.opacity()*k)
        p.scale(2.1*U,2.1*U)
        foe.icon(p,foe.key,t)
        p.restore()


class Shield(Item):
    """His forearms catch a blow: a curved pane of light in front of him."""
    life = .42
    size = 130

    def paint(self, p, u, U):
        x,y = self.at
        k = (1-u)**1.5
        middle = 0 if self.side > 0 else 180
        for n,(w,c,a) in enumerate(((13,'#3fb9ff',.35),(5,ICE,.8),(2,WHITE,1.))):
            ring(p,x-self.side*52*U,y,(86+16*u)*U,shade(c,a*k),w*U+.4,middle-52,104)
        for j in range(7):
            a = radians(middle-45+15*j)
            r = (78+16*u)*U
            line(p,x-self.side*52*U+r*cos(a),y-r*sin(a),x-self.side*52*U+(r+22*U*u)*cos(a),y-(r+22*U*u)*sin(a),shade(ICE,k),2.4*U)


class Skid(Item):
    """Sparks under the boots of someone who is pushed back."""
    life = .5
    size = 150

    def paint(self, p, u, U):
        x,y = self.at
        for j in range(16):
            v = .35+.65*abs(sin(j*12.99))
            qx = x-self.side*(20+120*v*u)*U
            qy = y-(70*v*sin(pi*min(1.,u*1.1))-8)*U
            r = (2+4*abs(sin(j*4.7)))*U*(1-u)
            disk(p,(qx,qy),r,r,shade(('#ffe2a8','#ffffff','#ffb347')[j%3],1.4*(1-u)))


class Whirl(Item):
    """The funnel he winds up around the opponent."""
    front = False

    def rect(self, t):
        U = self.f.U
        return QRectF(self.at[0]-190*U,self.at[1]-250*U,380*U,400*U)

    def draw(self, p, t):
        U = self.f.U
        k = smooth((t-self.start)/.4)*smooth((self.start+self.life-t)/.25)
        for j in range(9):
            y = self.at[1]+(100-36*j)*U
            rx = (38+15*j)*U*(.6+.4*k)
            p.setPen(QPen(shade((ICE,WHITE,'#5fb9ff')[j%3],.6*k),(5-.2*j)*U+.6,Qt.SolidLine,Qt.RoundCap))
            p.setBrush(Qt.NoBrush)
            for q in (0,180):
                p.drawArc(QRectF(self.at[0]-rx+9*U*sin(t*9+j),y-rx*.25,2*rx,rx*.5),round((t*-900+j*47+q)*16),105*16)


class Dust(Item):
    """The opponent blows away grain by grain, from the side of the clap."""
    def rect(self, t):
        U = self.f.U
        x = self.at[0]
        return QRectF(x-(110 if self.side > 0 else 440)*U,self.at[1]-215*U,550*U,370*U)

    def draw(self, p, t):
        U = self.f.U
        for j in range(120):
            along = (j*.618)%1
            age = (t-self.start-along*(self.life-.55))/.55
            if not 0 < age < 1:
                continue
            y = 95*sin(j*12.99)
            x = lerp(-90,110,along)
            if abs(x) > 80:
                continue
            x = self.side*(x+30*along+22*sin(j*7.9))
            qx = self.at[0]+(x+self.side*(230+70*sin(j*3.1))*age**1.3)*U
            qy = self.at[1]+(y-70*age*abs(sin(j*5.7))+16*sin(age*9+j))*U
            r = (3.5+4.5*abs(sin(j*4.7)))*U*(1-age)
            disk(p,(qx,qy),r,r,shade(self.colours[j%3],1.5*(1-age)))


class Fight:
    def __init__(self, s, move, foe, attack, cheer, rng, area=None):
        stage = s.stage
        self.s,self.rng = s,rng
        self.move,self.cheer = move,cheer
        U = self.U = UNIT*s.body.u*s.full
        # The display it happens on, in the coordinates of the stage. `high` is its lower edge.
        x,y,w,h = area or (stage.left,0.,s.wide,s.high)
        self.left,self.top,self.right,self.high = x,y,x+w,y+h
        self.foe = Foe(stage,foe)
        self.gate_colours = rng.choice(GATES)
        # A place with room for the portal, away from the notch.
        side = min(120*U,.3*w)
        for _ in range(40):
            x,y = rng.uniform(self.left+side,self.right-side),rng.uniform(self.top+190*U,max(self.top+191*U,self.high-150*U))
            if hypot(x-s.start[0],y-s.start[1]) > min(420*U,.33*w):
                break
        self.gate = x,y
        # The opponent steps out towards the middle of the display, and he takes his place beyond.
        self.o = o = 1 if x < self.left+w/2 else -1
        self.d = -o
        self.F = F = x+o*100*U,y+6*U
        room = (self.right-F[0] if o > 0 else F[0]-self.left)-80*U
        self.D = D = clamp(330*U,110*U,max(110*U,room))
        self.S = S = F[0]+o*D,clamp(y+rng.uniform(-50,30)*U,self.top+170*U,self.high-90*U)
        # The portal opens while he is still at the notch. He notices, is startled, and flies over to find out who came.
        self.start = s.start
        self.seen = .95
        self.leave = 1.6
        self.route = self.way(s.start,S,F)
        self.met = self.leave+self.route.seconds(1150,.85,2.)
        A = self.met
        self.at = [(0,s.start),(A,S)]
        self.roll = [(0,0.),(A,0.)]
        shock = (52,84,112)
        self.arm = [(0,REST),(self.seen,REST),(self.seen+.13,shock),(self.seen+.34,shock),(self.leave,REST),(A-.3,REST),(A+.1,GUARD)]
        self.rear = [(0,mirror(REST)),(self.seen,mirror(REST)),(self.seen+.13,mirror(shock)),(self.seen+.34,mirror(shock)),(self.leave,mirror(REST)),(A-.3,mirror(REST)),(A+.15,mirror(GUARD))]
        self.legs = [(0,LEGS)]
        self.lean = [(0,0.),(A,0.)]
        self.jets = [(0,1.)]
        self.fat = [(.72,self.gate),(1.3,F,'out')]
        self.fsize = [(.72,.06),(1.2,1.,'out')]
        self.frot = [(0,0.)]
        self.fx = [(0,1.)]
        self.fy = [(0,1.)]
        self.acts = [(1.38,A-.05,'look',None),(.72,1.38,'walk',None)]
        # Meanwhile the opponent looks around: a few steps, a look the other way, and back, until he is nearly there.
        t = 1.7
        while t < A-.75:
            aside = F[0]+o*rng.uniform(26,46)*U,F[1]
            self.fat += [(t,F),(t+.3,aside)]
            self.acts.append((t,t+.3,'walk',None))
            self.fx += [(t+.34,1.),(t+.42,-1.),(t+.7,-1.)]
            back = min(t+1.05,A-.1)
            self.fat += [(t+.72,aside),(back,F)]
            self.acts.append((t+.72,back,'walk',None))
            self.fx += [(min(t+.98,A-.02),-1.),(min(t+1.06,A+.06),1.)]
            t += 1.5
        self.acts.append((A-.05,A+.48,'taunt',self.foe.taunt()))
        self.shakes = []
        self.items = []
        self.orbit = None
        self.fall = 99.       # when the opponent notices that it is losing
        self.dissolve = None
        self.close = 2.2
        self.lean += [(A+.05,0.),(A+.2,-6.),(A+.5,0.)]
        self.items.append(Alarm(self,self.seen,s.start))
        kinds = [k for k in KINDS if self.foe.moves.get(k)]
        first = attack if attack in kinds else rng.choice(kinds)
        second = rng.choice([k for k in kinds if k != first] or kinds)
        self.attacks = first,second
        used = []
        self.T = A+.5
        for kind in self.attacks:
            clips = self.foe.moves[kind]
            clip = rng.choice([c for c in clips if c not in used] or clips)
            used.append(clip)
            getattr(self,'attack_'+kind)(clip)
            if kind == first and len(used) == 1:
                self.counter()
        getattr(self,'move_'+move)()
        self.celebrate()
        # Everything he does ends before he flies home.
        self.duration = self.gone+1.9

    def way(self, a, b, F):
        """A curve to his place that keeps clear of the opponent, and never comes from behind it."""
        dx,dy = b[0]-a[0],b[1]-a[1]
        far = hypot(dx,dy)
        best = None
        for bend in (0,.16,-.16,.3,-.3,.45,-.45):
            # Sideways out of the straight line, to either side.
            u,v = -dy*bend,dx*bend
            route = Route(a,b,(dx*.3+u,dy*.3+v+.06*far),(-dx*.3+u,-dy*.3+v))
            points = [route.at(n/24) for n in range(25)]
            free = min(hypot(x-F[0],y-F[1]) for x,y in points)
            out = sum(max(0.,self.top+60*self.U-y,y-self.high+60*self.U) for x,y in points if self.left < x < self.right)
            score = min(free,190*self.U)-out-abs(bend)*40*self.U
            if best is None or score > best[0]:
                best = score,route
        return best[1]

    def inside(self, x, y):
        U = self.U
        return clamp(x,self.left+70*U,self.right-70*U),clamp(y,self.top+150*U,self.high-90*U)

    # What the opponent tries, and what he does about it. Each one moves `T` to the moment when it is over.
    def close_up(self, gap):
        """A place in front of him, `gap` units away."""
        return self.S[0]-self.o*min(gap*self.U,self.D*.92),self.S[1]+8*self.U

    def blow(self, t, at, size=.6):
        """A hit that does not decide anything."""
        self.items.append(Hit(self,t,at,turn=t*7,size=150*size))

    def attack_strike(self, clip):
        """It comes close and strikes. He takes it on his forearms, or it sends him reeling."""
        T,F,S,U,o = self.T,self.F,self.S,self.U,self.o
        long = 1.15 if clip else .9
        H = T+HIT*long
        n = self.foe.blows(clip)
        last = H+.085*(n-1)
        near = self.close_up(self.foe.stretch(clip)+44)
        self.acts.append((T,T+long,'strike',clip))
        self.fat += [(T,F),(H-.16,near),(last+.2,near),(T+long+.2,F)]
        contact = S[0]-o*46*U,S[1]-22*U
        for k in range(n):
            self.blow(H+.085*k,(contact[0]+self.rng.uniform(-10,10)*U,contact[1]+(self.rng.uniform(-44,40) if n > 1 else 0)*U),.55)
        if n > 1 or self.rng.random() < .55:
            # Behind his forearms.
            back = S[0]+o*(40+12*n)*U,S[1]
            self.items.append(Shield(self,H,contact,side=-o))
            self.items.append(Skid(self,last,(S[0],S[1]+105*U),side=-o))
            self.arm += [(T,GUARD),(H-.14,BLOCK),(last+.12,BLOCK),(last+.38,GUARD)]
            self.rear += [(T,mirror(GUARD)),(H-.14,mirror((58,176,178))),(last+.12,mirror((58,176,178))),(last+.38,mirror(GUARD))]
            self.lean += [(H-.05,0.),(last+.1,-13.),(last+.4,0.)]
        else:
            back = S[0]+o*92*U,S[1]-26*U
            self.arm += [(H,GUARD),(H+.12,(118,150,160)),(H+.3,(118,150,160)),(H+.55,GUARD)]
            self.rear += [(H,mirror(GUARD)),(H+.12,(-112,-140,-150)),(H+.3,(-112,-140,-150)),(H+.55,mirror(GUARD))]
            self.roll += [(H,0.),(H+.16,30.*o),(H+.5,0.)]
        self.at += [(H,S),(last+.16,back,'out'),(last+.6,S)]
        self.T = max(T+long+.2,last+.6)

    def attack_throw(self, clip):
        """Two throws: he lets the first one pass and strikes the second one away."""
        T,F,S,U,o = self.T,self.F,self.S,self.U,self.o
        long = .72
        hand = F[0]+o*62*U,F[1]-40*U
        colour = self.foe.tint(clip)
        dip = 128*U*(-1 if S[1] > (self.top+self.high)/2 else 1)
        for k in (0,1):
            start = T+k*(long+.06)
            H = start+HIT*long
            self.acts.append((start,start+long,'throw',clip))
            if k == 0:
                goal = S[0]+o*max(120*U,self.D*.7),S[1]-20*U
                life = .56
                self.items.append(Throw(self,H,hand,goal=goal,life=life,arc=16,colour=colour))
                self.at += [(H-.04,S),(H+.2,(S[0],S[1]+dip)),(H+.36,(S[0],S[1]+dip)),(H+.62,S)]
                self.lean += [(H,0.),(H+.2,9.),(H+.5,0.)]
            else:
                meet = S[0]-o*74*U,S[1]-34*U
                self.items.append(Throw(self,H,hand,goal=meet,life=.34,arc=16,colour=colour))
                X = H+.33
                away = clamp(S[0]-o*200*U,self.left,self.right),S[1]-330*U
                self.items.append(Throw(self,X,meet,goal=away,life=.62,arc=0,drop=170,colour=colour))
                self.blow(X,meet,.5)
                self.arm += [(X-.24,GUARD),(X-.1,(20,120,150)),(X+.04,(128,112,104),'in'),(X+.2,(128,112,104)),(X+.42,GUARD)]
                self.lean += [(X-.24,0.),(X-.1,-9.),(X+.05,13.),(X+.4,0.)]
        self.fat += [(T,F),(T+2*long+.06,F)]
        self.T = X+.45

    def attack_charge(self, clip):
        """It takes a run at him. He stops it with both hands and throws it back."""
        T,F,S,U,o = self.T,self.F,self.S,self.U,self.o
        long = 1.
        H = T+.52
        gap = 132
        near = self.close_up(gap)
        push = min(84*U,max(0.,(self.right-S[0] if o > 0 else S[0]-self.left)-72*U))
        self.acts += [(T,H+.36,'charge',clip),(H+.4,H+.85,'hurt',None)]
        self.fat += [(T,F),(T+.24,(F[0]-o*30*U,F[1])),(H,near,'in'),(H+.3,(near[0]+o*push,near[1]),'out'),(H+.38,(near[0]+o*push,near[1])),(H+.78,(F[0]-o*16*U,F[1]),'out'),(H+.95,F)]
        self.at += [(H,S),(H+.3,(S[0]+o*push,S[1]),'out'),(H+.38,(S[0]+o*push,S[1])),(H+.5,(S[0]+o*push*.7,S[1])),(H+.95,S)]
        hold,shove = (84,88,96),(92,91,90)
        self.arm += [(H-.2,GUARD),(H-.04,hold),(H+.36,(70,100,104)),(H+.44,shove,'in'),(H+.62,shove),(H+.9,GUARD)]
        cross = (34,-58,-66)
        self.rear += [(H-.2,mirror(GUARD)),(H-.04,mirror(cross)),(H+.62,mirror(cross)),(H+.9,mirror(GUARD))]
        self.lean += [(H-.1,0.),(H+.02,-9.),(H+.34,-13.),(H+.46,17.),(H+.9,0.)]
        self.blow(H,(S[0]-o*66*U,S[1]-16*U),.7)
        self.blow(H+.42,(S[0]+o*(push-104*U),S[1]-24*U),.55)
        self.items.append(Skid(self,H+.04,(S[0]+o*push*.5,S[1]+105*U),side=-o))
        self.shakes.append((H+.42,.25,9))
        self.T = H+.98

    def counter(self):
        """A quick answer between the two attacks: straight, or from below."""
        T,F,S,U,o,d = self.T,self.F,self.S,self.U,self.o,self.d
        low = self.rng.random() < .5
        H = T+.24
        reach = F[0]+o*min(142*U,self.D*.85),F[1]+(58 if low else 4)*U
        if low:
            self.at += [(T,S),(H,reach,'in'),(H+.14,(reach[0],reach[1]-88*U),'out'),(H+.5,S)]
            self.roll += [(T,0.),(H,12.*d),(H+.14,-10.*d),(H+.45,0.)]
            self.arm += [(T,GUARD),(H-.08,(28,70,90)),(H+.05,(132,164,172),'in'),(H+.2,(140,170,174)),(H+.5,GUARD)]
        else:
            self.at += [(T,S),(H,reach,'in'),(H+.12,reach),(H+.5,S)]
            self.roll += [(T,0.),(H-.06,24.*d),(H+.12,24.*d),(H+.45,0.)]
            self.arm += [(T,GUARD),(H-.12,(-34,80,90)),(H,(112,114,116),'out'),(H+.14,(112,114,116)),(H+.48,GUARD)]
        self.rear += [(T,mirror(GUARD)),(H,(-34,-118,-128)),(H+.14,(-34,-118,-128)),(H+.48,mirror(GUARD))]
        self.blow(H,(F[0]+o*46*U,F[1]-(46 if low else 24)*U),.75)
        self.shakes.append((H,.24,10))
        self.acts.append((H,H+.6,'hurt',None))
        self.fat += [(T,F),(H,F),(H+.16,(F[0]-o*44*U,F[1]-(34 if low else 6)*U),'out'),(H+.6,F)]
        self.T = H+.66

    def spun(self):
        """The opponent's turn so far, which the next one starts from."""
        return self.frot[-1][1]

    def hit(self, t, at, size=1.):
        self.items.append(Hit(self,t,at,turn=t*7,size=150*size))
        self.shakes.append((t,.28,15))
        self.fall = min(self.fall,t)

    def end(self, t, at):
        self.gone = t
        self.items.append(Vanish(self,t-.02,at,colours=self.foe.colours))

    # How it ends.
    def move_punch(self):
        """A run-up, one fist, and a long way for the opponent."""
        T = self.T
        F,S,U,d,o = self.F,self.S,self.U,self.d,self.o
        reach = F[0]+o*min(150*U,self.D*.8),F[1]+4*U
        back = S[0]+o*46*U,S[1]
        # Upright enough that the fist arrives before the helmet does.
        go,fist = 34.*d,(121,124,126)
        self.at += [(T,S),(T+.32,back),(T+.6,reach,'in'),(T+.74,reach),(T+1.3,(F[0]+o*150*U,F[1]),'out')]
        self.roll += [(T,0.),(T+.32,-14.*d),(T+.52,go),(T+.74,go),(T+1.15,0.)]
        self.arm += [(T,GUARD),(T+.32,(-38,74,86)),(T+.5,(-38,74,86)),(T+.6,fist,'out'),(T+.8,fist),(T+1.2,GUARD)]
        self.rear += [(T,mirror(GUARD)),(T+.32,(-42,-120,-130)),(T+.6,(-34,-118,-128)),(T+.8,(-34,-118,-128)),(T+1.2,mirror(GUARD))]
        self.hit(T+.6,(F[0]+o*42*U,F[1]-8*U),1.25)
        far = self.inside(F[0]+d*470*U,F[1]-210*U)
        self.fat += [(max(T,self.fat[-1][0]),F),(T+.61,F),(T+1.3,far,'out')]
        self.frot += [(T+.61,self.spun()),(T+1.3,self.spun()+620.*d)]
        self.fx += [(T+.58,1.),(T+.65,.62),(T+.8,1.)]
        self.end(T+1.3,far)

    def move_slam(self):
        """A somersault high above, then both boots, all the way down to the edge of the display."""
        T = self.T
        F,S,U,d = self.F,self.S,self.U,self.d
        top = F[0],max(self.top+130*U,F[1]-400*U)
        stand = self.high-self.s.body.foot*self.s.body.u*self.s.full
        low = F[0],self.high-36*U
        self.at += [(T,S),(T+.58,top),(T+.78,(top[0],top[1]-14*U)),(T+.96,(F[0],F[1]-205*U),'in'),(T+1.24,(F[0],stand-62*U),'in'),(T+1.4,(F[0],stand)),(T+2.05,(F[0],stand)),(T+2.6,(F[0],stand-70*U))]
        self.roll += [(T,0.),(T+.65,360.*d)]
        self.arm += [(T,GUARD),(T+.4,(70,120,130)),(T+.78,(150,166,172)),(T+1.24,(150,166,172)),(T+1.42,(62,40,30)),(T+1.9,GUARD)]
        self.rear += [(T,mirror(GUARD)),(T+.4,(-70,-120,-130)),(T+.78,(-150,-166,-172)),(T+1.24,(-150,-166,-172)),(T+1.42,(-62,-40,-30)),(T+1.9,mirror(GUARD))]
        self.legs += [(T,LEGS),(T+.35,(58,-50,-20)),(T+.65,(58,-50,-20)),(T+.85,(3,-1,0)),(T+1.24,(3,-1,0)),(T+1.4,LEGS)]
        self.jets += [(T+1.1,1.),(T+1.3,0.),(T+2.05,0.),(T+2.25,1.)]
        self.hit(T+.96,(F[0],F[1]-96*U),1.1)
        self.fat += [(max(T,self.fat[-1][0]),F),(T+.96,F),(T+1.24,low,'in')]
        self.fx += [(T+.93,1.),(T+1.02,1.35),(T+1.24,1.6)]
        self.fy += [(T+.93,1.),(T+1.02,.62),(T+1.24,.34)]
        self.items.append(Quake(self,T+1.23,(F[0],self.high)))
        self.end(T+1.26,(low[0],low[1]-20*U))

    def move_rockets(self):
        """Both arms out, eight small rockets, one after the other."""
        T = self.T
        F,S,U,d = self.F,self.S,self.U,self.d
        out = (76,86,92)
        self.at += [(T,S),(T+.3,(S[0],S[1]-24*U)),(T+1.1,(S[0]-d*30*U,S[1]-24*U)),(T+1.7,S)]
        self.arm += [(T,GUARD),(T+.28,out),(T+1.2,out),(T+1.6,GUARD)]
        self.rear += [(T,mirror(GUARD)),(T+.28,mirror(out)),(T+1.2,mirror(out)),(T+1.6,mirror(GUARD))]
        self.lean += [(T,0.),(T+.3,-8.),(T+1.1,-8.),(T+1.5,0.)]
        for n in range(8):
            start = T+.3+.075*n
            a = S[0]+(1 if n%2 else -1)*84*U,S[1]-(24+44)*U
            goal = F[0]+self.rng.uniform(-42,42)*U,F[1]+self.rng.uniform(-62,56)*U
            bend = lerp(a[0],goal[0],.35),clamp(a[1]+self.rng.choice((-1,1))*self.rng.uniform(150,330)*U,self.top+30*U,self.high-30*U)
            self.items.append(Rocket(self,start,a,goal,bend))
            self.hit(start+Rocket.fly,goal,.62)
        self.fat += [(max(T,self.fat[-1][0]),F),(T+.88,F),(T+1.48,(F[0]+d*46*U,F[1]-14*U))]
        self.frot += [(T+.88,self.spun()),(T+1.48,self.spun()+24.*d)]
        self.end(T+1.5,self.fat[-1][1])

    def move_cyclone(self):
        """Round and round, faster and faster, until the wind takes the opponent along."""
        T = self.T
        F,S,U,o = self.F,self.S,self.U,self.o
        wide = min(168*U,F[0]-self.left-10*U,self.right-F[0]-10*U)
        side = F[0]+o*wide,F[1]
        self.at += [(T,S),(T+.25,side),(T+1.85,side),(T+2.3,S,'out')]
        self.orbit = T+.25,T+1.85,wide,54*U,0. if o > 0 else pi,5
        self.arm += [(T,GUARD),(T+.3,UP),(T+1.75,UP),(T+2.15,GUARD)]
        self.rear += [(T,mirror(GUARD)),(T+.3,(-14,-9,-5)),(T+1.75,(-14,-9,-5)),(T+2.15,mirror(GUARD))]
        top = F[0],max(self.top+120*U,F[1]-165*U)
        self.fall = T+.4
        self.fat += [(max(T,self.fat[-1][0]),F),(T+.5,F),(T+1.85,top,'in')]
        self.fsize += [(T+.7,1.),(T+1.85,.3,'in')]
        self.items.append(Whirl(self,T+.4,F,life=1.6))
        self.end(T+1.85,top)

    def move_throw(self):
        """Taken by the arm, two turns, and back through the portal, which shuts behind."""
        T = self.T
        F,U,d,o = self.F,self.U,self.d,self.o
        self.grip = d*150*U,-70*U
        hold = F[0]-self.grip[0],F[1]-self.grip[1]
        arm = (88,90,92)
        self.at += [(T,self.S),(T+.35,hold),(T+1.55,hold),(T+1.75,(hold[0]+d*26*U,hold[1])),(T+2.2,self.inside(*hold))]
        self.roll += [(T+.45,0.),(T+1.52,720.*d,'in')]
        self.arm += [(T,GUARD),(T+.3,arm),(T+1.58,arm),(T+1.7,(100,104,108)),(T+2.1,GUARD)]
        self.rear += [(T,mirror(GUARD)),(T+.4,(-70,-96,-104)),(T+1.52,(-70,-96,-104)),(T+2,mirror(GUARD))]
        self.fall = T+.35
        self.items.append(Hit(self,T+.32,(F[0]+o*46*U,F[1]),turn=1.,size=80))
        self.held = T+.45,T+1.52
        start = self.spun()
        self.fat += [(max(T,self.fat[-1][0]),F),(T+1.52,F),(T+1.8,self.gate,'in')]
        self.frot += [(T+.45,start),(T+1.52,start+720.*d),(T+1.8,start+(720.+260)*d)]
        self.fsize += [(T+1.52,1.),(T+1.8,.1,'in')]
        self.close = T+1.8
        self.end(T+1.8,self.gate)

    def move_combo(self):
        """Through the opponent from every side, and one last blow upwards."""
        T = self.T
        F,S,U,d = self.F,self.S,self.U,self.d
        spots = [S]+[self.inside(F[0]+x*U,F[1]+y*U) for x,y in ((d*235,-85),(-d*210,120),(-d*60,-250),(d*20,230),(d*10,-300))]
        t = T+.05
        self.at.append((t,S))
        self.roll.append((t,0.))
        fists = [(t+.07,UP)]
        turn = 0.
        for n,(a,b) in enumerate(zip(spots,spots[1:])):
            turn = nearest(heading(a,b),turn)
            self.roll += [(t+.09,turn),(t+.27,turn)]
            self.at += [(t+.09,a),(t+.27,b)]
            k = clamp(((F[0]-a[0])*(b[0]-a[0])+(F[1]-a[1])*(b[1]-a[1]))/max(1.,(b[0]-a[0])**2+(b[1]-a[1])**2))
            self.hit(t+.18,(lerp(a[0],b[0],k)*.35+F[0]*.65,lerp(a[1],b[1],k)*.35+F[1]*.65),.8 if n < 4 else 1.25)
            self.frot.append((t+.18,self.spun()))
            self.frot.append((t+.3,self.spun()+(38 if n%2 else -46)*d))
            t += .27
        self.arm += [(T,GUARD),*fists,(t,UP),(t+.35,GUARD)]
        self.rear += [(T,mirror(GUARD)),(T+.12,(-14,-9,-5)),(t,(-14,-9,-5)),(t+.35,mirror(GUARD))]
        self.roll.append((t+.4,360.*round(turn/360)))
        top = F[0],max(self.top+120*U,F[1]-215*U)
        self.at.append((t+.6,self.inside(S[0],S[1])))
        self.fat += [(max(T,self.fat[-1][0]),F),(t-.09,F),(t+.22,top,'out')]
        self.end(t+.22,top)

    def move_clap(self):
        """One clap. The pressed air does the rest."""
        T = self.T
        F,S,U,d = self.F,self.S,self.U,self.d
        wide,shut = (98,94,92),(34,-62,-70)
        self.at += [(T,S),(T+.46,(S[0]-d*16*U,S[1]-12*U)),(T+.6,(S[0]+d*22*U,S[1])),(T+1.4,S)]
        self.arm += [(T,GUARD),(T+.42,wide),(T+.56,shut,'in'),(T+1.05,shut),(T+1.5,GUARD)]
        self.rear += [(T,mirror(GUARD)),(T+.42,mirror(wide)),(T+.56,mirror(shut),'in'),(T+1.05,mirror(shut)),(T+1.5,mirror(GUARD))]
        self.lean += [(T,0.),(T+.42,-10.),(T+.58,12.),(T+1,8.),(T+1.4,0.)]
        chest = S[0]+d*30*U,S[1]-52*U
        self.items += [Hit(self,T+.56,chest,turn=2.,size=110),Wave(self,T+.57,chest,goal=F,side=d)]
        reach = T+.57+clamp((self.D-60*U)/(Wave.speed*U),.05,.5)
        self.fall = reach
        self.shakes.append((reach,1.,17))
        self.fat += [(max(T,self.fat[-1][0]),F),(reach,F),(reach+.95,(F[0]+d*36*U,F[1]))]
        self.dissolve = reach+.12,reach+.92
        self.items.append(Dust(self,reach+.12,F,life=1.35,side=d,colours=self.foe.colours))
        self.gone = reach+.92

    def celebrate(self):
        a,b = self.gone+.45,self.gone+1.3
        hips = (54,-30,-44)
        front,rear = dict(fist=(UP,mirror(hips)),hips=(hips,mirror(hips)),dust=((46,-66,-60),(-46,66,60)),salute=((78,206,214),mirror(REST)))[self.cheer]
        self.arm += [(max(a,self.arm[-1][0]+.2),front),(max(b,self.arm[-1][0]+.4),front),(self.gone+1.75,REST)]
        self.rear += [(max(a,self.rear[-1][0]+.2),rear),(max(b,self.rear[-1][0]+.4),rear),(self.gone+1.75,mirror(REST))]
        self.party = a,b

    # Where everything is.
    def hero(self, t):
        if self.leave < t < self.met:
            return self.route.at((t-self.leave)/(self.met-self.leave))
        x,y = key(t,self.at) if t > self.leave else self.start
        if self.seen < t < self.leave:
            # He starts.
            y -= 13*self.U*sin(pi*clamp((t-self.seen)/.34))
        if self.orbit:
            start,end,rx,ry,first,turns = self.orbit
            if start < t < end:
                u = (t-start)/(end-start)
                a = first+2*pi*turns*(.45*u+.55*u*u*(1.6-.6*u))
                x,y = self.F[0]+rx*cos(a),self.F[1]+ry*sin(a)
        return x,y

    def depth(self, t):
        """Whether he is behind the opponent on his way around it."""
        if not self.orbit or not self.orbit[0] < t < self.orbit[1]:
            return 1.
        return self.hero(t)[1]-self.F[1]

    def enemy(self, t):
        """Place, turn and size of the opponent, or None."""
        if not .72 < t < self.gone:
            return None
        x,y = key(t,self.fat)
        turn = key(t,self.frot)
        if self.move == 'throw' and self.held[0] < t < self.held[1]:
            a = radians(key(t,self.roll))
            hx,hy = self.hero(t)
            gx,gy = self.grip
            x,y,turn = hx+gx*cos(a)-gy*sin(a),hy+gx*sin(a)+gy*cos(a),self.frot[-3][1]+degrees(a)
        for start,life,size in self.shakes:
            u = (t-start)/life
            if 0 < u < 1:
                x += size*self.U*sin(u*life*70)*(1-u)
        size = key(t,self.fsize)
        sx,sy = key(t,self.fx),key(t,self.fy)
        if abs(sx) < .1:
            sx = .1  # turning round
        if self.orbit and t > self.fall:
            spin = cos(9*(t-self.fall)**2)
            sx = spin if abs(spin) > .1 else .1
        calm = 5*self.U*sin(t*3.4)*(t < self.fall)
        return x,y+calm,turn,size,sx,sy

    def doing(self, t):
        """What the opponent is up to, how far it is with that, and the authored move that shows it."""
        if t > self.fall:
            return 'lost',clamp(t-self.fall),None
        now = 'guard',0.,None
        for start,end,act,clip in self.acts:
            if start <= t < end:
                now = act,(t-start)/(end-start),clip
        return now

    def trail(self, t):
        """The light behind him while he is fast: pairs of places, strength and depth."""
        old = self.hero(t)
        for n in range(1,18):
            at = t-n*.012
            if at < 0:
                return
            q = self.hero(at)
            fast = clamp((hypot(q[0]-old[0],q[1]-old[1])/.012/self.U-900)/1500)
            if fast > .02:
                yield old,q,fast*(1-n/18),self.depth(at) > 0
            old = q

    def gate_size(self, t):
        return smooth((t-.3)/.5)*smooth((self.close+.28-t)/.26)

    # Painting.
    def rects(self, t):
        U = self.U
        if self.gate_size(t) > 0:
            yield QRectF(self.gate[0]-190*U,self.gate[1]-215*U,380*U,430*U)
        if e := self.enemy(t):
            r = self.foe.radius*U*e[3]*max(abs(e[4]),e[5],1.)
            yield QRectF(e[0]-r,e[1]-r,2*r,2*r)
        for item in self.items:
            if item.alive(t):
                yield item.rect(t)
        for a,b,_,_ in self.trail(t):
            yield QRectF(QPointF(*a),QPointF(*b)).normalized().adjusted(-26*U,-26*U,26*U,26*U)

    def paint(self, p, t, front):
        ahead = self.depth(t) <= 0  # the opponent hides him
        if not front:
            self.draw_gate(p,t)
        else:
            if ahead:
                self.draw_foe(p,t)
        for a,b,k,near in self.trail(t):
            if self.orbit is None and not front or self.orbit is not None and (near == front):
                for width,colour,alpha in ((44,'#2f9dff',.28),(20,ICE,.55),(7,WHITE,.85)):
                    line(p,*a,*b,shade(colour,alpha*k),max(.8,width*self.U*k))
        if not front and not ahead:
            self.draw_foe(p,t)
        for item in self.items:
            if item.front == front and item.alive(t):
                item.draw(p,t)

    def draw_gate(self, p, t):
        k = self.gate_size(t)
        if k <= 0:
            return
        U = self.U
        rim,deep,dark = self.gate_colours
        x,y = self.gate
        flare(p,x,y,185*U*k,deep,.6*k)
        p.save()
        p.translate(x,y)
        p.scale(.62*U*k,U*(.2+.8*k)*min(1,k*1.4))
        hole = QRadialGradient(0,0,120)
        for at,c in ((0,'#000000'),(.45,dark),(.86,deep),(1,rim)):
            hole.setColorAt(at,QColor(c))
        disk(p,(0,0),120,120,hole)
        for j in range(7):
            ring(p,0,0,18+j*14.5,shade(rim if j%2 else '#ffffff',.2+.07*j),3.4,-t*(330-26*j)+j*70,120+9*j)
        for j,(w,c,a) in enumerate(((15,deep,.5),(8,rim,.95),(3,'#ffffff',.95))):
            ring(p,0,0,121+2*sin(t*17+j),shade(c,a),w)
        for j in range(30):
            # Sparks leave the rim along its turn.
            u = (t*1.9+j*.377)%1
            a = j*2.4-t*3.2
            r = 121+46*u
            line(p,r*cos(a),r*sin(a),(r+7)*cos(a+.11),(r+7)*sin(a+.11),shade('#ffffff' if j%3 == 0 else rim,1-u),3.4*(1-u)+.6)
        p.restore()
        if t > self.close:
            flare(p,x,y,170*U,rim,.9*sin(pi*clamp((t-self.close)/.28)))

    def draw_foe(self, p, t):
        e = self.enemy(t)
        if not e:
            return
        x,y,turn,size,sx,sy = e
        z = self.U*size
        p.save()
        p.translate(x,y)
        p.rotate(turn)
        p.setOpacity(p.opacity()*clamp((t-.72)/.2))
        p.scale(z*sx*self.o,z*sy)
        if self.dissolve:
            u = clamp((t-self.dissolve[0])/(self.dissolve[1]-self.dissolve[0]))
            if u:
                # It looks towards him, so its front goes first.
                p.setClipRect(QRectF(-300,-300,lerp(390,190,u),600),Qt.IntersectClip)
        self.foe.draw(p,t,*self.doing(t))
        p.restore()


MOVES = tuple(name[5:] for name in vars(Fight) if name.startswith('move_'))


def fresh(rng, options, old, span):
    """One of the options that was not among the last ones."""
    left = [k for k in options if k not in old[-min(span,len(options)-1):]] if len(options) > 1 else list(options)
    return rng.choice(left)


def choose(hub, hero, rng):
    """Nothing repeats while there is something else: not the ending, not the opponent, not how it attacks."""
    past = getattr(hub,'fights',[])
    drawn,installed = rivals(hub,hero)
    last = [f[1] for f in past]
    # The characters somebody chose are the stars. The villains of this scene fill in, and never the same one twice running.
    both = drawn or installed or [*ORIGINALS]
    group = installed if installed and (not drawn or rng.random() < .8) else both
    if [*group] == last[-1:]:
        group = [k for k in (*drawn,*installed) if k not in last[-1:]] or group
    fight = (fresh(rng,MOVES,[f[0] for f in past],4),fresh(rng,group,[k for k in last if k in group],ceil(len(group)*.6)),
             fresh(rng,KINDS,[f[2] for f in past],1),fresh(rng,CHEERS,[f[3] for f in past],2))
    hub.fights = [*past,fight][-40:]
    return fight


def arena(stage, rng):
    """The display for a fight. They take turns, so every display with a notch gets its fights."""
    rows = stage.displays()
    if len(rows) == 1:
        return rows[0][1]
    used = getattr(stage.h,'arenas',[])
    age = {island.name:next((n for n,name in enumerate(reversed(used)) if name == island.name),99) for island,_ in rows}
    oldest = max(age.values())
    island,area = rng.choice([row for row in rows if age[row[0].name] == oldest])
    stage.h.arenas = [*used,island.name][-12:]
    return area


def prepare(s):
    rng = random.Random(random.randrange(1<<30))
    move,foe,*rest = choose(s.stage.h,s.stage.c.id,rng)
    area = arena(s.stage,rng)
    try:
        f = Fight(s,move,foe,*rest,rng,area)
    except Exception as error:
        # Someone else's artwork must not set Iron Man aside.
        report.caught(error,'portal fight')
        f = Fight(s,move,rng.choice([*ORIGINALS]),*rest,rng,area)
    f.bob = s.body.armour.bob()
    s.wings = Wings(rng.choice(('cruise','fist')),max(1.,s.full*.9))
    s.extra['fight'] = f
    s.duration = f.duration


def animate(s, t):
    f = s.extra['fight']
    x,y = f.hero(t)
    ready = smooth((t-f.met+.2)/.4)*smooth((f.gone+1.75-t)/.4)
    s.size = lerp(1.,s.full,smooth((t-f.leave)/(f.met-f.leave)))
    # Until he leaves he hovers beside the notch as before.
    still = 1-smooth((t-f.leave)/.3)
    s.base = x,y+4*f.U*sin(t*3.1)*ready*key(t,f.jets)+(s.body.armour.bob()-f.bob)*still
    s.roll = key(t,f.roll)
    if f.orbit and f.orbit[0] < t < f.orbit[1]:
        ahead = f.hero(t+.01)
        s.roll = 58*clamp((ahead[0]-x)/(14*f.U),-1,1)*smooth((t-f.orbit[0])/.12)*smooth((f.orbit[1]-t)/.12)
    arm,rear = key(t,f.arm),key(t,f.rear)
    if f.party[0] < t < f.party[1]:
        k = smooth((t-f.party[0])/.15)*smooth((f.party[1]-t)/.15)
        beat = sin((t-f.party[0])*2*pi*2.6)*k
        if f.cheer == 'fist':
            s.base = s.base[0],s.base[1]-11*f.U*abs(beat)
        elif f.cheer == 'dust':
            arm,rear = (arm[0]+9*beat,arm[1]-13*beat,arm[2]),(rear[0]+9*beat,rear[1]-13*beat,rear[2])
        elif f.cheer == 'hips':
            s.nod = 6*beat
    # The arm on the side of the opponent leads. His own left and right depend on how he is turned.
    side = f.d*s.body.face
    s.work = side
    if f.move == 'rockets':
        s.push = smooth((t-f.T)/.28)*smooth((f.T+1.6-t)/.4)
    s.fold = ready*(1-s.push)
    if f.cheer == 'salute':
        s.fold *= 1-smooth((t-f.party[0])/.15)
    s.right,s.left = (arm,rear) if side > 0 else (mirror(rear),mirror(arm))
    thigh,shin,toe = key(t,f.legs)
    s.legs = {1:(thigh,shin,toe),-1:(-thigh,-shin,-toe)}
    s.lean = key(t,f.lean)*side
    s.yaw = .34*ready*side*(t < f.party[0])
    # Towards the portal, first the eyes and then the head.
    look = smooth((t-f.seen+.12)/.2)*(1-smooth((t-f.leave)/.3))
    if look:
        dx,dy = f.gate[0]-f.start[0],f.gate[1]-f.start[1]
        s.yaw += clamp(dx/(260*f.U),-.62,.62)*look*s.body.face
        s.nod += clamp(dy/(60*f.U),-6,10)*look*(1 if dx > 0 else -1)*s.body.face
    q = f.hero(max(0.,t-.02))
    fast = hypot(x-q[0],y-q[1])/.02
    s.thrust = lerp(.34*s.body.armour.float.v,clamp(.4+fast/(1500*f.U),.4,1),1-still)*key(t,f.jets)
    if t < f.met+.35:
        s.fly(1-smooth((t-f.met)/.35))


def behind(p, s, t):
    f = s.extra['fight']
    f.paint(p,t,False)


def paint(p, s, t):
    f = s.extra['fight']
    f.paint(p,t,True)


def region(s, t):
    f = s.extra['fight']
    yield from f.rects(t)
