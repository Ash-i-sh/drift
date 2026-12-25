"""Superman's cape as loose cloth, how he floats, and the way from one picture to the next. Every pose he is seen in has a
picture without the cape (`bare-...`) that says where the cape hangs from (`cape-x`, `cape-y`) and where its hem was in the
painting (`drape`). The cloth has pictures of its own, one sheet for each strength of the wind from hanging to streaming,
with sixteen moments of its flutter in it. What moves it is how he really moves, sideways and up and down, and a wind that
comes and goes. Without these pictures (an older download) everything is as it was before."""
from bisect import bisect_right
from math import ceil, cos, exp, hypot, pi, radians, sin, tanh, tau
from PySide6.QtCore import QRectF
from PySide6.QtGui import QColor, QImage, QPainter, QTransform
import supple
from motion import clamp, lerp, smooth
from screen_play import ink
from suit_fx import flare, line, ring

REST, BLINK = 'sky-rest', 'sky-rest-blink'
CAPE = 'cape'        # the row with the sheets, from hanging to streaming
CELLS = 4           # and so many moments beside and below each other in a sheet
STREAM = 13.8       # how far out the wind holds the hem, in body units, and how far it can swing
FAR = 15.8
SLICES = 8


class Flight:
    """What the cloth and the pictures still remember."""
    def __init__(self,b):
        now = b.s.clock
        self.since = self.seen = self.clock = self.came = now
        self.key = self.before = ''
        self.way = ()
        self.each = supple.STEP
        self.at = None
        self.hem = self.tip = self.lift = self.fall = self.flown = self.phase = 0.
        self.going = [0.,0.,0.]
        self.bob = 0.
        self.ahead = 0        # which way he looks on the display: 1 right, -1 left

    def step(self,b,drape=0.,walks=False,flies=0.):
        """The cloth goes on by as much time as has passed on the stage. `drape` is where the painter had the hem. `flies`
        says how much he lies on the air, and to which side: then it streams along his back to his feet."""
        now = b.s.clock
        dt = now-self.clock
        self.clock = now
        unit = b.u*max(.2,b.scale.v)
        at = b.x/unit,b.y/unit
        if not 0<dt<.2 or self.at is None:
            self.at = at
            return
        vx,vy = ((a-c)/dt for a,c in zip(at,self.at))
        self.at = at
        if hypot(vx,vy)>900:vx = vy = 0.      # he was put somewhere else
        gust = wind(now)
        story = getattr(b.s,'suit_scene',None)
        if getattr(story,'key','')=='cooling' and .7<getattr(story,'t',0.)<4.8:gust = -36-9*sin(now*7)      # his fan stands to the right of him
        if walks:gust = -self.ahead*(abs(gust)+9)      # on foot it trails behind him
        n = ceil(dt/.012)
        h = dt/n
        rise = clamp(vy/46,-1.,1.)
        self.fall += (smooth((vy-34)/70)-self.fall)*(1-exp(-dt*9))
        fall = self.fall
        blow = STREAM*tanh((gust-vx)/62+(.8 if self.hem>0 else -.8)*fall)     # in a fall it is blown out, and up behind his head
        blow = clamp(blow+drape*(1-.8*min(1.,abs(blow)/STREAM)),-lerp(STREAM,9.5,fall),lerp(STREAM,9.5,fall))
        self.flown += (abs(flies)-self.flown)*(1-exp(-dt*12))
        if flies:blow = lerp(blow,self.ahead*(4.8+2.*sin(now*4.6))*(1 if flies>0 else -1),self.flown)
        for _ in range(n):
            # A pendulum of cloth: it lags behind, swings through and folds over to the other side after a stop.
            for k,(value,goal,speed,calm) in enumerate(((self.hem,blow,4.9,.27+.4*abs(blow)/STREAM),(self.tip,self.hem,7.4,.30),(self.lift,rise,6.6,.42))):
                self.going[k] += ((goal-value)*speed*speed-2*calm*speed*self.going[k])*h
                value += self.going[k]*h
                if k==0:self.hem = clamp(value,-FAR,FAR)
                elif k==1:self.tip = clamp(value,-FAR-3,FAR+3)
                else:self.lift = clamp(value,-1.2,1.2)
        self.phase = (self.phase+dt*lerp(.40,1.15,clamp(abs(self.hem)/STREAM+abs(self.lift)*.4+self.flown)))%1

    def turn(self,b,key):
        """Another picture. The painted ways are shown however quickly the pictures follow each other."""
        if key==self.key:return
        now = b.s.clock
        held = now-self.came
        ways = b.c.parts.between
        self.way = () if b.running else ways.get((self.key,key)) or ways.get((key,self.key),())[::-1]
        self.each = clamp(held/(len(self.way)+1.7),.014,supple.STEP)     # and every picture is reached, also after a short hold
        self.before = self.key if held>supple.FADE*.8 and not self.way and not b.running and not b.sprite_action else ''     # two turns of a head are never mixed
        self.key,self.came = key,now

    def now(self,b):
        n = int((b.s.clock-self.came)/self.each)
        return self.way[n] if n<len(self.way) else self.key


def skin(parts,key):
    """The picture of a pose without its cape, where there is one."""
    bare = f'bare-{key}'
    return bare if bare in parts.box else key


def flight(b):
    f = getattr(b,'flight',None)
    if f is None:f = b.flight = Flight(b)
    return f


def wind(t):
    """Air that comes and goes: half of the time there is next to none. In body units a second, mostly to one side."""
    big = max(0.,sin(t*.41+.4)+.45*sin(t*.173+2.))
    return (17*smooth(big)*(1+.22*sin(t*2.3))+7)*(1 if sin(t*.0973+.6)>-.72 else -1)+1.6*sin(t*.9)


def frame(b,old):
    """The picture of his rest. It starts at its first one whenever he comes back from something else."""
    row = b.c.parts.motion.get(REST)
    if not row:return old(b)
    f = flight(b)
    now = b.s.clock
    if not 0<=now-f.seen<.2:f.since = now
    f.seen = now
    turn,at = divmod(int((now-f.since)*b.c.parts.pace[REST]),len(row))
    blink = b.c.parts.motion.get(BLINK,())
    return blink[at] if turn%3<2 and len(blink)==len(row) else row[at]


def bob(b):
    """How far he has risen, in body units: up with the breath he takes and down with the one he lets go."""
    row = b.c.parts.motion.get(REST)
    now = b.s.clock
    if not row:return 1.24*sin(now*2.45)
    f = flight(b)
    long = len(row)/b.c.parts.pace[REST]
    goal = 1.5*sin((now-f.since)*tau/long-.5)+.35*sin(now*.77)
    dt = clamp(now-getattr(f,'rose',now-.02),0.,.2)
    f.rose = now
    f.bob += (goal-f.bob)*(1-exp(-dt*7))
    return f.bob


def shape(b,key,fresh):
    """The bend of a picture. In his rest and his own actions the breath is painted already: only what he does on the way is added."""
    parts = b.c.parts
    key = skin(parts,key)
    mouth,shield = parts.point(key,'mouth'),parts.point(key,'shield')
    if not mouth or not shield:return
    g = b.give
    box = parts.box[key]
    top,foot = box.top(),box.bottom()
    neck,belt = mouth[1]+2.2,shield[1]+6.6
    calm = 1-.75*clamp(g.steady.v)
    air = 0. if key.startswith(('rest','act-','ease')) else calm*(.5-.5*cos(g.t*tau/supple.BREATH))
    trail = g.lean.v*b.face*calm
    side,push = (g.side.v,g.down.v) if fresh else (0.,0.)
    span = max(6.,foot-neck)
    rows = []
    for j in range(supple.SLICES+1):
        y = top+(foot-top)*j/supple.SLICES
        k = clamp((y-neck)/span)
        rows.append((y,(trail*.36+side)*k*k,.42*air*smooth((y-neck)/(belt-neck))+push*k,1+.022*air*smooth(1-abs(y-shield[1])/5)))
    return rows


def picture(parts,key,px):
    """The cloth at the size it is drawn at. Once made, it is not read from the disk again."""
    wide = parts.cache.get((key,'wide'))
    if wide is None:wide = parts.cache[key,'wide'] = parts.raw[key].width()
    w = max(24,min(wide,ceil(px/24)*24))
    return parts.cache.get((key,w,False)) or parts.image(key,px,False)


def outline(parts,key,n):
    """Where the cloth is in one picture of a sheet: on the way down, the height, the middle and the half width."""
    known = parts.cache.get((key,n,'outline'))
    if known is None:
        e = parts.extra[key]
        known = parts.cache[key,n,'outline'] = [tuple(e[f'{q}{n}-{j}'] for q in 'ymd') for j in range(SLICES+1)]
    return known


def cloth(p,b,at,f,walks=False):
    """The cape as it is now: between two strengths of the wind, and between two moments of its flutter."""
    parts = b.c.parts
    row = parts.motion.get(CAPE,())
    if len(row)<2 or not at:return
    hems = [parts.extra[k].get('hem',0.) for k in row]
    t = p.transform()
    ahead = f.ahead
    d = p.device()
    fine = clamp(hypot(t.m11(),t.m12())*(d.devicePixelRatioF() if d else 1.)*1.35,2.,6.5)     # the cloth is painted at 6 pixels a unit: more than this shows nothing more
    a = f.phase*CELLS*CELLS
    moment,part = int(a)%(CELLS*CELLS),smooth(clamp((a%1-.12)/.76))
    def blown(side):
        """The cloth seen from the side it is blown to: up to four pictures, all brought to one outline."""
        hem,tip = f.hem*ahead*side,(f.tip-f.hem)*ahead*side
        j = min(len(row)-2,max(0,bisect_right(hems,hem)-1))
        k = smooth(clamp(((hem-hems[j])/(hems[j+1]-hems[j])-.3)/.4))
        some = [(q,n%(CELLS*CELLS),u*v) for q,u in ((j,1-k),(j+1,k)) for n,v in ((moment,1-part),(moment+1,part)) if u*v>.02]
        whole = sum(m for _,_,m in some)
        lines = [(outline(parts,row[q],n),m/whole) for q,n,m in some]
        goal = [tuple(sum(l[j][v]*m for l,m in lines) for v in range(3)) for j in range(SLICES+1)]
        rest = hem-sum(hems[q]*m for q,_,m in some)/whole
        return [(row[q],n,m/whole) for q,n,m in some],goal,rest,tip
    side = 1 if f.hem*ahead>=0 else -1
    lean = (b.turn.v+b.tilt.v+180)%360-180
    p.save()
    p.translate(*at)
    # It hangs down. When he bends it lies on his back, and when he is upside down it falls past his head.
    if not walks:p.rotate(-lean*b.face*lerp(lerp(.8,.2,smooth((abs(lean)-10)/22)),1.,smooth((abs(lean)-65)/75))*(1-f.flown))
    if abs(f.hem)<.9:       # it hangs, or goes over to the other side
        k = smooth(.5+f.hem*ahead/1.8)
        sides = [(share,mirror,*blown(way)) for share,mirror,way in ((k,False,1),(1-k,True,-1)) if share>.02]
    else:
        sides = [(1.,False,*blown(side))]
        if side<0:p.scale(-1,1)
        p.rotate(-74*f.fall*(1-f.flown))
    # No more paper than the cloth needs.
    far = [abs(rest)+abs(tip)+3.+1.27*max((d-m,m+d)[v] for _,m,d in goal) for _,mirror,_,goal,rest,tip in sides for v in ((1,0) if mirror else (0,1))]
    left,right = max(far[::2]),max(far[1::2])
    room = QRectF(-left,-1.5,left+right,1.5+1.06*max(q[3][-1][0] for q in sides)+4.)
    p.setRenderHint(QPainter.SmoothPixmapTransform)
    image = blend([(sheet(parts,key,n,goal,rest,tip,f.lift,fine,room,mirror),m*share) for share,mirror,some,goal,rest,tip in sides for key,n,m in some])
    p.drawImage(QRectF(room.x(),room.y(),image.width()/fine,image.height()/fine),image)
    p.restore()


def blend(images):
    """Pictures of the same size, each with its share, added up: nothing pops and nothing shows twice."""
    first = images[0][0]
    if len(images)==1:return first
    left = 255
    for n,(i,share) in enumerate(images):
        # Its share of the picture first, then the sum: adding with an opacity would lose some of the cover.
        much = left if n==len(images)-1 else min(left,round(share*255))
        left -= much
        p = QPainter(i)
        p.setCompositionMode(QPainter.CompositionMode_DestinationIn)
        p.fillRect(i.rect(),QColor(0,0,0,much))
        p.end()
    p = QPainter(first)
    p.setCompositionMode(QPainter.CompositionMode_Plus)
    for i,_ in images[1:]:p.drawImage(0,0,i)
    p.end()
    return first


def sheet(parts,key,n,goal,rest,tip,lift,fine,room,mirror=False):
    """One moment of the cloth, brought to the outline `goal` and to where the hem really is: the further down, the more it gives."""
    out = QImage(ceil(room.width()*fine),ceil(room.height()*fine),QImage.Format_ARGB32_Premultiplied)
    out.fill(0)
    box = parts.box[key]
    i = picture(parts,key,box.width()*fine)
    W,H = i.width()/CELLS,i.height()/CELLS
    left,top = n%CELLS*W,n//CELLS*H
    s = box.width()/CELLS/W
    own = outline(parts,key,n)
    p = QPainter(out)
    p.setRenderHint(QPainter.SmoothPixmapTransform)
    t = QTransform(fine,0,0,fine,-room.x()*fine,-room.y()*fine)
    if mirror:t = QTransform.fromScale(-1,1)*t
    tall = max(1.,goal[-1][0])
    def bend(y):
        k = clamp(y/tall,0.,1.15)
        return y*(1-.16*max(0.,lift)*k+.05*max(0.,-lift)*k),rest*k**1.25+tip*.8*k*k*k,1+(.26*max(0.,lift)-.12*max(0.,-lift))*k
    for j in range(SLICES):
        (y0,m0,d0),(y1,m1,d1),(v0,a0,b0),(v1,a1,b1) = own[j],own[j+1],goal[j],goal[j+1]
        wide = clamp((b0+b1)/(d0+d1),.7,1.4)
        (v0,x0,w0),(v1,x1,w1) = bend(v0),bend(v1)
        w = (w0+w1)/2
        c0,c1 = (a0-wide*(m0-box.x()))*w+x0,(a1-wide*(m1-box.x()))*w+x1      # the middle of the cloth goes to the middle of the outline
        h = max(.5,(y1-y0)/s)
        at = (y0-box.y())/s
        p.setTransform(QTransform(s*wide*w,0,(c1-c0)/h,(v1-v0)/h,c0-(c1-c0)/h*at,v0-(v1-v0)/h*at)*t)
        low = H if j==SLICES-1 else at+h      # what hangs below the last line goes on in the same way
        r = QRectF(0,max(0.,at-1.2) if j else 0.,W,0)
        r.setBottom(low)
        p.drawImage(r,i,r.translated(left,top))
    p.end()
    return out


def frost(p,b,at,u):
    """The breath he lets go: a cold stream from the mouth that widens, slows down and is gone, with a glitter of ice in it."""
    x,y = at
    for j in range(40):
        k = (u-.49-.0081*j)/.25
        if not 0<k<1:continue
        far = 1-(1-k)**1.8
        a = radians(33+13*sin(j*2.4)*far)
        px,py = x+.4+19*far*cos(a),y+.35+19*far*sin(a)-2.2*k*k
        much = min(1.,.4+k*7)*(1-k)**1.2
        r = 1.05+3.05*far
        flare(p,px,py,r*1.15,'#5fb4e6',.34*much)      # its cold edge, so that it can be seen on a light desktop too
        flare(p,px,py,r,('#ffffff','#eaf8ff','#d3eefc')[j%3],.80*much)
        if j%2:
            z = (.12+.17*far)*(1+.6*sin(k*21+j))      # it glitters while it turns
            q = px+.55*r*cos(j*1.7),py+.55*r*sin(j*1.7)
            for c,s in ((1,0),(0,1)):
                line(p,q[0]-c*z,q[1]-s*z,q[0]+c*z,q[1]+s*z,ink('#2f8fcc',min(1.,2.*much)),.24)
                line(p,q[0]-c*z,q[1]-s*z,q[0]+c*z,q[1]+s*z,ink('#ffffff',min(1.,2.6*much)),.12)


def call(p,at,u):
    """A sound from far away: thin arcs that run in towards his ear."""
    x,y = at
    for j in range(4):
        k = (u-.10-.085*j)/.26
        if 0<k<1:
            r = lerp(13.5,3.2,smooth(k))
            for color,wide,much in (('#0d3b63',.62,.55),('#79dfff',.34,1.)):
                ring(p,x,y,r,ink(color,much*sin(pi*k)),wide,-32,64)


def fade(b,p,key,much,fresh=True):
    """A picture that is only partly there. It is put together first: its slices overlap by a hair, and that would show as lines."""
    if much>.98:return supple.bent(b,p,key,fresh)
    if much<.02:return
    t = p.transform()
    d = p.device()
    ratio = d.devicePixelRatioF() if d else 1.
    r = t.mapRect(b.c.parts.box[key].adjusted(-6,-4,6,4)).toAlignedRect()
    out = QImage(ceil(r.width()*ratio),ceil(r.height()*ratio),QImage.Format_ARGB32_Premultiplied)
    out.setDevicePixelRatio(ratio)
    out.fill(0)
    q = QPainter(out)
    q.setRenderHints(p.renderHints())
    q.setTransform(t*QTransform.fromTranslate(-r.x(),-r.y()))
    supple.bent(b,q,key,fresh)
    q.end()
    p.save()
    p.resetTransform()
    p.setOpacity(p.opacity()*much)
    p.drawImage(r.topLeft(),out)
    p.restore()


def draw(b,p,key):
    """Him, with the cloth behind him."""
    parts = b.c.parts
    f = flight(b)
    b.give.turn(b,key)
    ahead = 1 if p.transform().determinant()>0 else -1      # a story can turn him round as well
    f.turn(b,key)
    if ahead!=f.ahead:f.ahead,f.before,f.way = ahead,'',()      # never his left and his right side at once
    now = skin(parts,f.now(b))
    walks = key in parts.motion.get('walk',())
    lean = (b.turn.v+b.tilt.v+180)%360-180
    flies = smooth((abs(lean)-10)/25)*next((side for row,side in (('sky-rise',1),('sky-flight',-1)) if key in parts.motion.get(row,())[2:]),0)
    f.step(b,parts.extra.get(skin(parts,key),{}).get('drape',0.)*ahead,walks,flies)
    if at:=parts.point(now,'cape'):cloth(p,b,supple.moved(b,now,at),f,walks)
    gone = (b.s.clock-f.came)/supple.FADE if f.before in parts.box and f.now(b)==f.key else 1.
    if gone<1:
        fade(b,p,skin(parts,f.before),min(1.,2-2*gone),False)
        fade(b,p,now,min(1.,2*gone))
    else:supple.bent(b,p,now)
    if b.sprite_action and now.startswith('act-'):
        act,u = b.sprite_action
        if act=='act-breath' and (at:=supple.moved(b,now,parts.point(now,'mouth'))):frost(p,b,at,u)
        elif act=='act-listen' and (at:=supple.moved(b,now,parts.point(now,'eye2'))):call(p,(at[0]+4.6,at[1]+1.2),u)
