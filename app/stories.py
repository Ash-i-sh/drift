"""Local direction for the original companions and the supplied miniature packs.

Actors share the stage clock, not a toplevel window per effect. Each scene uses
logical coordinates relative to its actor. The right hand's socket and the
painting use the same shoulder, elbow and wrist transforms.
"""
from math import sin, cos, pi, radians, hypot, atan2, degrees
from importlib import import_module
from PySide6.QtCore import QPointF,QRectF,Qt
from PySide6.QtGui import QPainter,QTransform,QColor,QPen
from shiboken6 import isValid
from motion import clamp, lerp, smooth
from armour import interval
from suit_fx import line, flare, tile, ring, burst
from suit_show import DESKTOP, PHYSICS, attach, take_off

GROUPS = {
    'wild': 'echo fern gloop lupe moko pinch snowman sundae thimble wisp',
    'studio': 'chandler-bing dwight-schrute jim-halpert joey-tribbiani michael-scott monica-geller pam-beesly phoebe-buffay rachel-green ross-geller',
    'screen': 'thor superman batman doctor-doom doctor-strange jesse-pinkman marty-mcfly princess-leia r2-d2 saul-goodman scarlet-witch spider-man-stark thanos walter-white',
}
PACKS={k:group for group,ids in GROUPS.items() for k in ids.split()}
SLOTS=('craft','encounter','playtime','festival')
EXTRA=dict(patrol='Walk and turn',**PHYSICS,**DESKTOP,portal='Portal crossing')
ALL=(*SLOTS,*EXTRA)
STANCES=dict(reach='reach',idle='stand',offer='pour',act='reach',cheer='cheer',react='wind',
              give='punch',listen='stand',wave='cheer',pull='crouch',walk='stand',snap='wind')
DURATIONS={**dict.fromkeys(SLOTS,6.),**dict.fromkeys(EXTRA,4.2), 'patrol':5.6,
           'ledge':5.4,'transfer':3.7,'portal':4.1,'cursor':3.2,'dance_music':5.3}
GROUND=set(DURATIONS)-{'cursor','portal','transfer','boundary','invert_suit'}
SKY={'bat','ghost'}
OFFWHITE='#f3fbff'


def available(look):
    return look and look.id in PACKS and look.body!='sprite'


def module(actor):
    return import_module('stories_'+PACKS[actor])


def profile(actor):
    return module(actor).PROFILES[actor]


def names(look):
    if not available(look):return {}
    import spider
    titles={**dict(zip(SLOTS,profile(look.id)[2])),**EXTRA}
    from performer import hoverer
    if hoverer(look):
        if look.id=='thor':
            from thor import TRANSFER
            titles.update(transfer=TRANSFER,portal='Summon the Bifrost')
        elif look.id=='superman':
            from superman import TRANSFER
            titles.update(transfer=TRANSFER,portal='Fly a rescue patrol')
        elif look.id=='doctor-strange':
            titles.update(transfer='Portal to the next notch',portal='Step through the sling ring')
        elif look.id=='scarlet-witch':
            titles.update(transfer='Fold space to the next notch',portal='Step through the Hex')
        elif look.id=='doctor-doom':
            titles.update(transfer='Gate to the next notch',portal='Cross a sorcerer’s gate')
        else:
            titles.update(transfer='Snap to the next notch',portal='Space Stone portal')
    if spider.available(look):titles['transfer']=spider.TRANSFER
    return titles


def item(p,s,x,y,scale=1.,angle=0.):
    p.save()
    p.translate(x,y)
    p.rotate(angle)
    p.scale(scale,scale)
    s.script.icon(p,s.actor,s.t)
    p.restore()


def mask(p,rect,draw):
    p.save()
    p.setClipRect(rect,Qt.IntersectClip)
    draw()
    p.restore()


def spin(transform,x,y,angle):
    transform.translate(x,y)
    transform.rotate(angle)
    transform.translate(-x,-y)


def screen_point(b,x,y):
    pt=b.picture_transform().map(QPointF(x,y))
    return (pt.x()-b.x)*b.face,pt.y()-b.y


def frame(b,pose,phase):
    """Use grounded poses here. A hanging high five would lift the feet."""
    parts=b.c.parts
    if not parts or not parts.motion:return
    if b.c.id=='spider-man-stark' and parts.can('land-11','stride-11'):
        from spider import story_pose
        if key:=story_pose(b.s.suit_scene):return key
    # Fold the knees for the inverted half of a flip, including arrivals and departures.
    if (tuck:=parts.motion.get('web-invert')) and abs(b.turn.v)>=90:
        return tuck[0]
    if pose=='walk':
        seq=parts.motion.get('walk') or parts.motion['idle']
        return seq[int((phase/(2*pi)%1)*len(seq))]
    if b.kind=='astromech':
        seq=('scan-a','scan-b','scan-c','scan-b')
        return seq[int(phase*1.12)%4] if pose!='idle' else 'idle'
    key={'reach':'hang','give':'offer','listen':'idle','wave':'cheer','pull':'react'}.get(pose,pose)
    if b.c.id=='batman' and key=='act' and abs(b.s.suit_scene.bob)<4:
        key='offer'
    return key if key in parts.raw else 'idle'


class Joints:
    """Separate head and outstretched arm at the neck and sleeve seams."""
    def __init__(self,s,key):
        b=s.body
        self.parts=b.c.parts
        self.key=key
        box=self.parts.box[key]
        self.seated=s.key=='perch_edge' and s.t>=0 and b.kind=='climber' and 'pull' in self.parts.raw
        self.kick=6*sin(s.t*4)
        droid=b.kind=='astromech'
        self.droid=droid
        self.brow=box.top()+(.21 if droid else .185)*box.height()
        self.neck=box.top()+(.34 if droid else .36)*box.height()
        self.skull=QTransform()
        self.palm=self.parts.point(key,'carry') or (5.7,-7.)
        # A raised arm can cross the neck seam in a climbing or swinging pose.
        self.whole=any(key in self.parts.motion.get(group,()) for group in ('whole','wall-crawl','wall-plant'))
        if b.c.id=='spider-man-stark':
            if s.slot==3 and key.startswith('swing-'):
                self.palm=self.parts.point(key,'grip') or self.palm
            self.whole |= key.startswith(('invert-','swing-','stride-','tuck-','land-','alert-'))
        self.whole |= b.c.id in ('doctor-doom','doctor-strange','scarlet-witch','superman','thor')
        if self.whole:return
        angle=clamp(s.nod+2.8*s.look+1.6*sin(4*s.t),-11,11)
        if key in ('act','cheer','react','snap'):angle*=.42
        spin(self.skull,0,self.neck,angle if not droid else angle*.24)
        self.elbow=QTransform()
        self.wrist=QTransform()
        self.reach=key=='offer' and self.palm[0]>7
        if self.reach:
            px,py=self.palm
            self.cuff=px-2.35
            self.joint=max(3.5,px*.48)
            self.line=py+.9
            spin(self.elbow,self.joint,self.line,clamp(-s.swing*.52+2*sin(5*s.t),-22,24))
            self.wrist=QTransform(self.elbow)
            spin(self.wrist,self.cuff,py+.6,clamp(s.swing*.36+5*sin(4*s.t-.3),-17,17))
            q=self.wrist.map(QPointF(*self.palm))
            self.palm=q.x(),q.y()

    def draw(self,p):
        p.setRenderHint(QPainter.SmoothPixmapTransform)
        def render():self.parts.draw(p,self.key)
        if self.whole:return render()
        # Draw a small overlap at each hinge to keep the seam closed at 1x DPI.
        neck=self.neck
        end=self.joint if self.reach else 40
        hip=-1 if self.seated else 34
        mask(p,QRectF(-40,neck-.32,40+end+.24,hip-neck+.64),render)
        if self.seated:
            p.save()
            p.rotate(self.kick)
            box=self.parts.box['pull']
            p.translate(0,6-box.bottom())
            mask(p,QRectF(-24,box.bottom()-7.8,48,9),lambda:self.parts.draw(p,'pull'))
            p.restore()
        if self.reach:
            mask(p,QRectF(end,self.line+4.8,38,34),render)
            p.save()
            p.setWorldTransform(self.elbow,True)
            mask(p,QRectF(end-.36,neck-.3,self.cuff-end+.62,self.line+5.1-neck),render)
            p.restore()
            p.save()
            p.setWorldTransform(self.wrist,True)
            mask(p,QRectF(self.cuff-.34,-22,18,self.line+27),render)
            p.restore()
        p.save()
        p.setWorldTransform(self.skull,True)
        mask(p,QRectF(-40,-44,40+end,neck+44.46),render)
        p.restore()


class Story:
    def __init__(self,stage,key):
        self.stage=stage
        self.body=b=stage.hero
        self.actor=b.c.id
        self.script=module(self.actor)
        self.asgardian=self.actor=='thor' and bool(stage.hoverer)
        self.kryptonian=self.actor=='superman' and bool(stage.hoverer)
        self.sorcerer=self.actor=='doctor-strange' and bool(stage.hoverer)
        self.witch=self.actor=='scarlet-witch' and bool(stage.hoverer)
        self.monarch=False
        if self.actor=='doctor-doom':
            from doom import ready
            self.monarch=ready(b.c)
        self.role,self.colour,_=profile(self.actor)
        self.key=key
        self.duration=DURATIONS[key]
        self.slot=SLOTS.index(key) if key in SLOTS else -1
        self.storm=self.actor=='thor' and self.slot>=0
        self.t=0.
        self.floor=b.foot*b.u
        self.extra={}
        self.base=b.x,b.y
        self.surface=stage.floor
        self.trail=[]
        self.hover=0.
        self.rig=None
        self.reset()

    def peer(self,stage):return Story(stage,self.key)

    def reset(self):
        self.dx=self.bob=self.lean=self.turn=self.nod=self.swing=self.squash=0.
        self.look=.2
        self.phase=self.t*7
        self.pose='idle'
        self.alpha=self.size=1.
        self.yaw=self.thrust=self.hold=0.
        self.direction=1

    def hand(self,side=1):
        b=self.body
        if self.rig:
            x,y=self.rig.palm if side>0 else (-4.1,-3.1)
            return screen_point(b,x*self.direction,y)
        if b.kind in ('climber','snowman'):
            j=0 if side>0 else 2
            a,c=(radians(b.joints[i].v) for i in (j,j+1))
            if b.kind=='snowman':
                x,y=side*4.5+7.5*sin(a),-9+7.5*cos(a)
            else:
                x,y=3*side+4.2*sin(a)+4.6*sin(c),-6+4.2*cos(a)+4.6*cos(c)
            return screen_point(b,x*self.direction,y)
        x,y={'bat':(7.5,-5),'crab':(8,-3),'ghost':(6,-2),'slime':(5,-3),
             'spider':(7,0),'cone':(4,-5),'bud':(4.8,-2),'astromech':(4,-5)}.get(b.kind,(5,-4))
        return screen_point(b,self.direction*side*x,y)

    def head(self):
        b=self.body
        if self.rig:
            q=self.rig.skull.map(QPointF(0,self.rig.brow))
            return screen_point(b,q.x(),q.y())
        return screen_point(b,0,{'bat':0,'crab':-1,'spider':0,'slime':0,'ghost':-3,
                                'bud':0,'cone':-7,'snowman':-13}.get(b.kind,-11))

    def to_local(self,x,y):
        return (x-self.body.x)*self.body.face,y-self.body.y

    def set_pose(self):
        b=self.body
        b.x=self.base[0]+b.face*self.dx
        b.y=self.base[1]+self.bob
        b.turn.snap(b.face*(self.turn+self.lean))
        b.scale.snap(max(.01,self.size))
        b.look.snap(clamp(self.look+self.nod/8,-1,1))
        b.squash.snap(clamp(self.squash,-.32,.32))
        b.phase=self.phase
        b.running=self.pose=='walk'
        b.open.snap(self.extra.get('open',.77+.22*sin(self.phase)))
        b.shy.snap(self.extra.get('shy',.72 if self.pose=='react' else 0.))
        b.lag.snap(self.extra.get('lag',4*sin(self.phase*.65)))
        b.snap=self.extra.get('snap',self.pose in ('cheer','give','act') and sin(self.phase)>.16)
        stance=STANCES.get(self.pose,'stand')
        if b.stance!=stance:b.stand(stance)
        from cast import poses
        for j,(joint,angle) in enumerate(zip(b.joints,poses[stance])):
            if self.pose=='walk':
                v=sin(self.phase+pi*(j//2%2))
                angle=(33*v-5 if j<4 else -31*v+4)+(36 if j<4 else -21)*(j%2)
            if j<2:angle+=self.swing*(1 if j==0 else 1.3)
            joint.to=angle
            joint.step(self.stage.dt,'settle')
        key=frame(b,self.pose,self.phase)
        self.rig=Joints(self,key) if key else None
        if self.storm and self.asgardian and self.slot!=3 and self.t>=0:
            # Keep a sole in contact through the landing squash and weapon swing.
            feet=(b.c.parts.point(key,foot) for foot in ('left','right'))
            sole=max((screen_point(b,*pt)[1] for pt in feet if pt),default=self.floor)
            shift=self.surface-b.y-sole
            self.bob+=shift
            b.y+=shift

    def bounds(self):
        r=QRectF(self.body.x-305,self.body.y-245,610,474)
        if self.storm and self.t>=0:
            r=r.united(QRectF(0,0,self.stage.right,self.stage.floor+2))
        if 'gate' in self.extra:
            x,y=self.extra['gate']
            r=r.united(QRectF(x-76,y-108,152,216))
        if self.key in ('cursor','boundary','invert_suit'):
            ax,ay=self.stage.anchor()
            r=r.united(QRectF(ax-6,ay-6,12,12))
        for _,x,y in self.trail:
            r=r.united(QRectF(x-10,y-10,20,20))
        return r

    def effects(self,p,front):
        if not front and self.hover and self.stage.hoverer:
            p.save()
            p.setOpacity(p.opacity()*self.hover)
            self.stage.hoverer.support(p,self.body)
            p.restore()
        if self.t<0:return
        p.save()
        try:
            p.setRenderHint(QPainter.Antialiasing)
            if not front and self.storm:
                from thor_stories import backdrop
                backdrop(p,self)
            p.translate(self.body.x,self.body.y)
            p.scale(self.body.face,1.)
            if self.key in ('transfer','portal'):
                from suit_travel import gate
                gate(p,self,front)
                if not front and self.actor!='spider-man-stark':
                    for at,x,y in self.trail:
                        u=clamp((self.stage.clock-at)/.42)
                        flare(p,*self.to_local(x,y),8*(1-u),self.colour,.7)
                    item(p,self,-24,-4,.62,self.t*85)
                return
            if self.slot>=0:
                draw=getattr(self.script,'paint' if front else 'behind',None)
                if draw:draw(p,self,self.t)
            else:
                import story_signals
                if self.monarch and not front and self.key in ('cursor','invert_suit','boundary'):
                    from doom_stories import airborne
                    airborne(p,self,self.t)
                else:
                    story_signals.paint(p,self,self.t,front)
        finally:
            p.restore()


def land(s):
    b,stage=s.body,s.stage
    grounded_thor=s.asgardian and s.key in GROUND
    x0,y0=b.x,b.y
    # On a distant monitor, keep the activity on this stage and leave space
    # on both sides for its visitor. Only use exposed edges.
    x=clamp(x0,stage.left+min(202,(stage.right-stage.left)*.5),
            stage.right-min(202,(stage.right-stage.left)*.5))
    s.extra['span']=min(106,x-stage.left-42,stage.right-x-42)
    if s.key in ('ledge','perch_edge'):
        rows=getattr(stage.h,'tops',lambda _:[])(stage)
        choices=[(max(stage.left,l),y,min(stage.right,l+w)) for l,y,w in rows
                 if 142<y<stage.floor-40 and min(stage.right,l+w)-max(stage.left,l)>178]
        if choices:
            l,s.surface,r=min(choices,key=lambda row:abs(x-(row[0]+row[2])*.5))
            x=(l+r)*.5
            s.extra['span']=min(104,(r-l)*.5-34)
        else:
            s.surface=stage.floor-44
            s.extra['shelf']=x
    if s.key in ('boundary','cursor','invert_suit'):
        x=x0
        s.surface=max(132,min(y0,stage.floor-63))+s.floor
        if s.key=='cursor' and not getattr(stage,'suit_preview',False):
            mx,my=stage.mouse
            if hypot(mx-x0,my-y0)<102:s.extra['target']=stage.mouse
    if grounded_thor:
        from thor import touchdown
        # Leave room for the soles even in the stretched contact pose.
        s.surface-=6
        s.floor=max(b.c.parts.point(stage.hoverer.rest_frame(b),foot)[1] for foot in ('left','right'))*b.u
    y=s.surface-s.floor
    length=clamp(hypot(x-x0,y-y0)/980,.42,1.2)
    if grounded_thor:length=.76+min(.65,abs(y-y0)/1400)
    then=stage.clock
    angle=180 if stage.top else 0
    while (u:=(stage.clock-then)/length)<1:
        s.t=-1.
        s.reset()
        s.base=lerp(x0,x,smooth(u)),lerp(y0,y,u*u if b.kind not in SKY else smooth(u))
        s.pose='idle' if u<.1 else 'react' if u<.7 else 'idle'
        if stage.hoverer:
            s.hover=1-smooth((u-.42)/.48) if s.key in GROUND else 1.
            if s.hover:s.pose=stage.hoverer.rest_frame(b)
        s.turn=angle*(1-smooth(u))
        s.lean=8*sin(pi*u)
        if grounded_thor:
            s.pose=touchdown(b.c.parts,1 if x>=x0 else -1,u)
            s.base=lerp(x0,x,smooth(u)),lerp(y0,y,smooth(u/.83))
            s.lean*=1-smooth((u-.6)/.3)
        s.set_pose()
        yield 0
    s.base=x,y
    if s.key in GROUND:stage.dust(x,s.surface,4)


def rope_pose(stage):
    b=stage.hero
    stage.gx,stage.gy=stage.anchor()
    stage.gy+=stage.want
    stage.gvx=stage.gvy=0.
    stage.len.snap(stage.want)
    b.turn.snap(180 if stage.top else 0)
    b.scale.snap(1.)
    b.squash.snap(0)
    b.tilt.snap(0)
    b.hop=0.
    b.snap=False
    b.open.snap(0.)
    b.shy.snap(0.)
    b.lag.snap(0.)
    b.running=False
    b.stand(stage.rest,True)
    stage.join()
    stage.hang()


def catch(stage):
    b=stage.hero
    x,y=b.x,b.y
    rope_pose(stage)
    dest=b.x,b.y
    stage.rope=None
    b.mode='show'
    b.x,b.y=x,y
    return dest


def return_home(s):
    b,stage=s.body,s.stage
    if s.asgardian and s.key in GROUND:
        # Release the story rig so the hammer pull can drive the visible pose.
        import thor
        attach(stage,None)
        yield from thor.take_off(stage,s.surface)
        return
    start=b.x,b.y
    end=catch(stage)
    then=stage.clock
    length=clamp(hypot(start[0]-end[0],start[1]-end[1])/940,.61,1.5)
    while (u:=(stage.clock-then)/length)<1.:
        s.t=-.6
        s.reset()
        s.base=lerp(start[0],end[0],smooth(u)),lerp(start[1],end[1],smooth(u))-24*sin(pi*u)
        s.turn=(180 if stage.top else 0)*smooth(u)
        s.pose='reach' if u>.58 else 'idle'
        if stage.hoverer:
            s.hover=smooth(u/.34) if s.key in GROUND else 1.
            s.pose=stage.hoverer.rest_frame(b)
        s.phase=stage.clock*15
        s.lean=-6*sin(pi*u)
        s.squash=.09*sin(2*pi*u)
        s.set_pose()
        yield 0
    rope_pose(stage)


def play(stage,key):
    s=Story(stage,key)
    b=stage.hero
    if key in ('portal','transfer'):
        from suit_travel import travel
        return (yield from travel(s))
    if stage.right-b.x<170 and b.face>0 or b.x-stage.left<170 and b.face<0:b.face*=-1
    take_off(stage)
    b.hop=0.
    attach(stage,s)
    if s.storm:
        from suit_display import open_window,close_window
        open_window(stage)
    try:
        yield from land(s)
        if s.monarch:s.hover=0.  # Doom's signals have their own jets and inversion seal.
        then=stage.clock
        while stage.clock-then<s.duration:
            s.t=stage.clock-then
            s.reset()
            if s.slot>=0:s.script.animate(s,s.t)
            else:
                import story_signals
                story_signals.animate(s,s.t)
                if s.asgardian:
                    from thor_stories import react
                    react(s,s.t)
                if s.kryptonian:
                    from super_stories import react
                    react(s,s.t)
                if s.sorcerer:
                    from strange_stories import react
                    react(s,s.t)
                if s.witch:
                    from scarlet_stories import react
                    react(s,s.t)
                if s.monarch:
                    from doom_stories import react
                    react(s,s.t)
            if key in GROUND:
                s.squash+=.15*sin(18*s.t)*max(0,1-4*s.t)
            s.set_pose()
            yield 0
        yield from return_home(s)
    finally:
        attach(stage,None)
        if s.storm and isValid(stage):
            close_window(stage)
            if b.mode=='show':rope_pose(stage)
        b.snap=False
        b.running=False
        b.shy.to=b.open.to=b.squash.to=0.
        b.scale.snap(1.)
    yield .2
