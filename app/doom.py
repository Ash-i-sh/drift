"""Doctor Doom. The cape, gaze and joints move together in each rendered pose."""
from heapq import heappop, heappush
from functools import partial
from math import cos, dist, pi, sin
import supple
from PySide6.QtCore import QPointF, Qt
from PySide6.QtGui import QColor, QImage, QPainter, QTransform
from airborne import LENGTHS, Conjurer, spell_frame, spell_tracks, around, inside, mix, span
from doom_fx import JADE, jets, lightning, seal, shield
from motion import clamp, smooth
from suit_fx import flare

ID = 'doctor-doom'
MOVES = dict(mirror_gate='Open the Mirror Gate', iron_ward='Cast a force field', gauntlet_charge='Charge the gauntlets')
EVENTS = dict(timer_done='gauntlet_charge',needs_you='iron_ward',meeting='iron_ward',returned='mirror_gate',hour='gauntlet_charge')
PREFIX = 'doom-'


def ready(look):
    return spell_tracks(look,ID,PREFIX)


def sample(parts,name,index):
    """A place in a row, counted in the poses it was first painted with. The "-fine" row has the pictures in between."""
    row = parts.motion.get(PREFIX+name+'-fine')
    if not row:return spell_frame(parts,PREFIX,name,index)
    last = LENGTHS[name]-1
    return row[round(clamp(index,0,last)*(len(row)-1)/last)]


REST = PREFIX+'rest'
BOB = 2.45        # he bobs at this pace (Stage.grip): two times up and down are one round of the row at rest
CATCH = 2.5       # seconds until the breath and the bob are together again after a move


def resting(b):
    """The breath, the cape and the bob share one clock. After a move he starts out looking ahead and catches up."""
    parts,t = b.c.parts,b.s.clock
    row = parts.motion.get(REST)
    if not row:return spell_frame(parts,PREFIX,'drift',int(t*9)%16)
    n = len(row)
    beat = t*BOB/(4*pi)*n
    since,off,seen = getattr(b,'breath',(0.,0.,-9.))
    if not 0<=t-seen<=.12:since,off = t,(-beat+n*.7)%n-n*.7
    b.breath = since,off,t
    return row[int(beat+off*(1-smooth((t-since)/CATCH)))%n]


POINTS = 'carry','other','left','right','gaze'
QUICK = 150.      # units a second: as fast as his hands go from one pose to another
CALM = 45.        # and back to the rest, to standing and to walking, where nothing hurries him
SETTLE = .07      # and a long way takes about three times this


def apart(parts,a,b):
    """How far the hands, boots and eyes of two pictures are from each other."""
    pairs = [(parts.point(a,name),parts.point(b,name)) for name in POINTS]
    return max((dist(p,q) for p,q in pairs if p and q),default=0.)


def paths(parts):
    """Which picture leads to which: neighbours in a row, and poses of two rows that are as good as the same."""
    if hasattr(parts,'paths'):return parts.paths
    ways = parts.paths = {}
    def join(a,b):
        if a!=b:
            d = apart(parts,a,b)+.05
            ways.setdefault(a,{})[b] = ways.setdefault(b,{})[a] = d
    for name,row in parts.motion.items():
        if name in SCENES or name.endswith('-fine') or name.startswith(LINKED):
            for a,b in zip(row,row[1:]):join(a,b)
    cells = {}
    for key in ways:
        x,y = parts.point(key,'carry')
        cells.setdefault((int(x//1),int(y//1)),[]).append(key)
    for (x,y),keys in cells.items():
        near = [k for i in (-1,0,1) for j in (-1,0,1) for k in cells.get((x+i,y+j),())]
        for a in keys:
            for b in near:
                if a<b and b not in ways[a] and apart(parts,a,b)<.8:join(a,b)
    return ways


SCENES = REST,'idle','walk'
LINKED = PREFIX+'link-','act-'      # the ways to the standing poses, and his own actions, which may be broken off anywhere


def owned(parts):
    """Which of his own actions a picture belongs to. Its first and last are nearly the rest, and belong to nobody."""
    if not hasattr(parts,'owned'):parts.owned = {k:name for name,row in parts.motion.items() if name.startswith('act-') for k in row[1:-1]}
    return parts.owned


def route(parts,a,b):
    """The shortest way over the pictures there are, without the first one."""
    ways = paths(parts)
    if a not in ways or b not in ways:return []
    own = owned(parts)
    mine = own.get(a)
    best,line,found = {a:0.},[(0.,a)],{}
    while line:
        far,key = heappop(line)
        if key==b:
            way = [b]
            while found[way[-1]]!=a:way.append(found[way[-1]])
            return way[::-1]
        if far>best[key]:continue
        for other,d in ways[key].items():
            if own.get(other,mine)!=mine and other!=b:continue      # his own actions are no way to somewhere else, and out of one never leads through another
            if far+d<best.get(other,1e9):
                best[other],found[other] = far+d,key
                heappush(line,(far+d,other))
    return []


def glide(b,key,story=False):
    """No cut from one pose to the next: he goes there over the pictures in between, as fast as a hand can."""
    parts,t = b.c.parts,b.s.clock
    if REST not in parts.motion:return key
    scene = getattr(b.s,'suit_scene',None)
    if not story and scene and scene.body is b and scene.rig:return scene.rig.key    # a story chooses for him
    if not story and b.sprite_action and not b.clip_frame and (row := parts.motion.get(b.sprite_action[0]+'-fine')):
        key = row[min(len(row)-1,int(b.sprite_action[1]*len(row)))]
    elif key=='idle':
        if story and scene and scene.key not in ('patrol','ledge'):key = resting(b)      # he floats through these: no standing up for a moment between two poses in the air
        else:
            row = parts.motion['idle']          # standing begins with the painting itself, and the breath comes after it
            since,seen = getattr(b,'standing',(t,t))
            if not 0<=t-seen<=.12:since = t
            b.standing = since,t
            key = row[int((t-since)*12.5)%len(row)]
    then,was,now,shown,goal = getattr(b,'gliding',(-9.,None,-9.,None,None))
    calm = REST if key==parts.motion[PREFIX+'drift'][0] else next((name for name in SCENES if key in parts.motion[name]),'')
    act = not story and b.sprite_action and b.sprite_action[0].startswith('act-') and parts.motion.get(b.sprite_action[0])
    if act and b.sprite_action[1]*len(act)<4:calm = REST        # an action of his own begins slowly, from wherever the breath has him
    if not story and b.mode=='floor':
        # A step that is wanted for a moment only is no step: he would flicker between walking and standing.
        gait,wanted,since = getattr(b,'gait',(calm,calm,t))
        if wanted!=calm:wanted,since = calm,t
        if gait!=wanted and gait and wanted and 0<=t-since<.07 and goal in parts.motion[gait]:key = goal
        else:gait = wanted
        b.gait = gait,wanted,since
    if now!=t:then,was,goal = now,shown,None
    if goal!=key:
        shown = key
        if was and was!=key and 0<t-then<.25 and not b.hidden:
            left = apart(parts,was,key)
            reach = max(CALM*(t-then),.7) if calm else max(QUICK*(t-then),1.4)
            if left>reach and (way:=route(parts,was,key)):
                steps = [paths(parts)[p][q] for p,q in zip([was,*way],way)]
                reach = max(reach,sum(steps)*(t-then)/SETTLE*(.25 if calm else .5))
                shown = way[0]
                for k,d in zip(way,steps):
                    reach -= d
                    if reach<0:break
                    shown = k
    b.gliding = then,was,t,shown,key
    return shown


MELT = .08        # seconds in which a picture turns into the next, at most


def paint(b,p,key):
    """The picture he is in, and the one before it on its way out. Both are put together first and then truly mixed, so
    no edge of the cape shows twice, and a slow row runs as smooth as the screen."""
    g,parts,t = b.give,b.c.parts,b.s.clock
    g.turn(b,key)
    now,since,old,wait,seen = getattr(b,'melting',(key,t,None,0.,t))
    if key!=now:
        own = owned(parts)       # there the cape swings far while the hands are still
        slow = apart(parts,now,key)<.6 and not b.running and now not in own and key not in own
        now,since,old,wait = key,t,now if slow and 0<=t-seen<.25 else None,min(MELT,t-since)      # in a quick move his fingers would be there twice
    b.melting = now,since,old,wait,t
    k = (t-since+.017)/(wait+.017)
    if old not in parts.box or wait<.03 or k>=1:
        supple.bent(b,p,key)
        return
    at,ratio = p.transform(),p.device().devicePixelRatioF()
    area = at.mapRect(parts.box[key].united(parts.box[old]).adjusted(-6,-3,6,4)).toAlignedRect()
    sheets = []
    for picture,much in ((old,255-round(255*k)),(key,round(255*k))):
        sheet = QImage(area.size()*ratio,QImage.Format_ARGB32_Premultiplied)
        if sheet.isNull():
            supple.bent(b,p,key)
            return
        sheet.setDevicePixelRatio(ratio)
        sheet.fill(0)
        q = QPainter(sheet)
        q.setTransform(at*QTransform.fromTranslate(-area.x(),-area.y()))
        supple.bent(b,q,picture)
        q.setTransform(QTransform())
        q.setCompositionMode(QPainter.CompositionMode_DestinationIn)
        q.fillRect(0,0,area.width(),area.height(),QColor(0,0,0,much))
        q.end()
        sheets.append(sheet)
    q = QPainter(sheets[0])
    q.setCompositionMode(QPainter.CompositionMode_Plus)
    q.drawImage(QPointF(0,0),sheets[1])
    q.end()
    p.setTransform(QTransform())
    p.drawImage(QPointF(area.topLeft()),sheets[0])
    p.setTransform(at)


class Monarch(Conjurer):
    prefix = PREFIX
    glow = JADE
    portal_colour = JADE

    @staticmethod
    def rings(p,r,t):
        seal(p,(0,0),r,t)

    def arc(self,p,target,t,power):
        lightning(p,self.hand(),target,t,power)

    def __init__(self,stage):
        from doom_games import GAMES
        self.games = GAMES
        super().__init__(stage)
        self.field = self.double = None
        self.power = self.shield = self.wind = 0.

    rest_frame = staticmethod(resting)
    glide = staticmethod(glide)
    told = staticmethod(partial(glide,story=True))      # the same, where a story chooses the pose (stories.py)
    paint = staticmethod(paint)

    def frame(self,name,index):
        return sample(self.body.c.parts,name,index)

    def hover(self,t):
        return resting(self.body)

    @staticmethod
    def greeting(u):
        return 'doom-channel',u

    @staticmethod
    def support(p,b,lift=.68,wind=0.):
        transform = b.picture_transform()
        feet = [transform.map(QPointF(*pt)) for name in ('left','right') if (pt:=b.art_point(name))]
        p.save()
        if b.aperture is not None:p.setClipPath(b.aperture,Qt.IntersectClip)
        jets(p,[(pt.x(),pt.y()) for pt in feet],b.s.clock,lift*min(1.,b.scale.v),wind)
        p.restore()

    def home(self):
        self.field = self.double = None
        self.wind = self.power = 0.
        from air_travel import journey
        yield from journey(self)

    def charge(self,u):
        self.shield = sin(pi*u)**2
        return self.frame('ward',18*u)

    def ignite(self):
        self.power = 1.

    def step(self,dt):
        if self.travelling:self.power = max(0.,self.power-dt*3)

    def rect(self):
        box = around(self.center,118*self.body.u*self.body.scale.v/4+42)
        if self.field:box = box.united(span(self.hand(),self.field[0],53))
        if self.double:box = box.united(around(self.double[0],125))
        return box

    def draw(self,p):
        b,t = self.body,self.stage.clock
        p.save()
        if self.shield:
            shield(p,self.center,21*b.u*b.scale.v*self.shield,t,self.shield)
        if self.double:
            center,key,k = self.double
            seal(p,center,86*k,-t,k)
            p.save()
            p.translate(*center)
            p.scale(-3.6*k,3.6*k)
            p.translate(0,6)
            p.setOpacity(.83*k)
            b.c.parts.draw(p,key)
            p.restore()
            px,py = b.c.parts.point(key,'carry')
            reflected = center[0]-3.6*k*px,center[1]+3.6*k*(py+6)
            lightning(p,self.hand(),reflected,t,k)
        if self.field:
            pt,k = self.field
            seal(p,pt,30+3*sin(t*9),t,k)
            lightning(p,self.hand(),pt,t,k)
        if self.power:
            a,c = self.hand(),self.point(*b.art_point('other'))
            for pt in (a,c):
                seal(p,pt,25*self.power,t,self.power)
                flare(p,*pt,18,JADE,self.power)
            lightning(p,a,c,t,self.power)
        if not b.hidden:self.support(p,b,.68+.32*smooth(b.scale.v-1+abs(self.wind)*.04),self.wind)
        p.restore()


def perform(stage,trick):
    """A reflected double, a suit shield or a circuit closed between the gloves."""
    g = Monarch(stage)
    try:
        x = g.start[0]
        if trick=='mirror_gate':x = min(x-82,stage.right-282)
        center = inside(g,x,stage.floor*.48)
        for u in g.frames(.88):
            g.pose(g.launch(u),mix(g.start,center,smooth(u)),6*sin(pi*u),u)
            yield 0
        for u in g.frames(3.4):
            t = u*3.4
            k = smooth(t/.7)*smooth((3.4-t)/.76)
            x,y = center
            if trick=='mirror_gate':
                key = g.frame('channel',6*k+2*k*sin(t*4))
                at = inside(g,x+174+18*cos(t*3),y+17*sin(4*t))
                g.double = at,g.frame('bolt',16*smooth((t-.76)/1.7)),k
            elif trick=='iron_ward':
                key = g.frame('ward',k*(11+2*sin(5*t)))
                g.shield = k*(.95+.05*cos(t*9))
            else:
                key = g.frame('ward',k*(6+2*sin(6*t)))
                g.power = k
                y -= 20*k
            g.pose(key,(x,y+6*sin(5*t)),3*k*sin(t*4))
            yield 0
        yield from g.home()
    finally:
        g.done()
