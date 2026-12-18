"""Timing, stage blocking and small effects for data-only imported sprite actions."""
from math import pi, sin, cos

from PySide6.QtCore import QPointF, QRectF
from PySide6.QtGui import QColor, QPainterPath
from motion import smooth
from sprite_clips import JINBE_EFFECTS, BROOK_EFFECTS, CHEF_EFFECTS, CYBORG_EFFECTS, DOCTOR_EFFECTS, FLEUR_EFFECTS, NAVIGATOR_EFFECTS, SNIPER_EFFECTS, SWORD_EFFECTS
from suit_fx import burst, flare, line, ring
from suit_views import disk


def _pose(body, key):
    pictures = body.c.parts.motion.get(key)
    body.clip_frame = pictures[0] if pictures else None


def _turn(stage, side):
    """Show a profile, a three-quarter view and a frontal view before switching sides."""
    body = stage.hero
    if body.face != side:
        for key, delay in [('idle', .085), ('front', .115)]:
            _pose(body, key)
            yield delay
        body.face = side
        _pose(body, 'idle')
        yield .09
    _pose(body, 'side')
    yield .085


def _walk(stage, target):
    body = stage.hero
    dx = target-body.x
    gait = body.c.parts.motion.get('walk')
    if not gait or abs(dx)<body.u*3:
        return
    yield from _turn(stage, 1 if dx>0 else -1)
    # Half a stride covers the space between the leading and trailing sandals.
    # Advance from distance so slower starts and stops do not shuffle in place.
    start, origin = stage.clock, body.x
    strides = max(1, round(abs(dx)/(24*body.u)))
    duration = max(.42, abs(dx)/(body.u*40))
    while True:
        t = min(1., (stage.clock-start)/duration)
        ease = (t*t/.32 if t < .16 else
                .84-(1-t)**2/.32 if t > .84 else t-.08)/.84
        body.x = origin+dx*ease
        cycle = ease*strides
        body.clip_frame = gait[int(cycle*len(gait))%len(gait)]
        if t>=1:break
        yield 0
    _pose(body, 'side')
    yield .09


def perform(stage, clip):
    body = stage.hero
    motion = body.c.parts.motion
    yield from stage.land()
    if body.mode != 'floor':return
    body.vx = 0.
    body.tilt.snap(0)
    body.squash.snap(0)
    distance = clip.get('walk', 0) if motion.get('walk') else 0
    scene = None
    effect=clip.get('effect')
    from sprite_adventures import MARGINS, Adventure, layout
    scenario = None
    if effect in SWORD_EFFECTS:
        from sword_stage import SwordScene, position
        scenario, placement = SwordScene, position
    elif effect in CHEF_EFFECTS:
        from chef_stage import ChefScene, position
        scenario, placement = ChefScene, position
    elif effect in NAVIGATOR_EFFECTS:
        from navigator_stage import NavigatorScene, position
        scenario, placement = NavigatorScene, position
    elif effect in SNIPER_EFFECTS:
        from sniper_stage import SniperScene, position
        scenario, placement = SniperScene, position
    elif effect in DOCTOR_EFFECTS:
        from doctor_stage import DoctorScene, position
        scenario, placement = DoctorScene, position
    elif effect in FLEUR_EFFECTS:
        from fleur_stage import FleurScene, position
        scenario, placement = FleurScene, position
    elif effect in CYBORG_EFFECTS:
        from cyborg_stage import CyborgScene, position
        scenario, placement = CyborgScene, position
    elif effect in JINBE_EFFECTS:
        from jinbe_stage import JinbeScene, position
        scenario, placement = JinbeScene, position
    elif effect in BROOK_EFFECTS:
        from brook_stage import BrookScene, position
        scenario, placement = BrookScene, position
    elif effect in MARGINS:
        scenario, placement = Adventure, layout
    try:
        if scenario:
            side,origin=placement(stage,effect)
            if abs(body.x-origin)>body.u*3:
                yield from _walk(stage,origin)
            if body.face!=side:
                yield from _turn(stage,side)
            scene=scenario(stage,clip)
        elif distance:
            room = (body.x-stage.left, stage.right-body.x)
            side = 1 if room[1]>=room[0] else -1
            clearance = (33 if clip.get('effect')=='impact' else 18)*body.u
            stride = min(body.u*distance, max(0, max(room)-clearance))
            yield from _walk(stage, body.x+side*stride)
        start = stage.clock
        if 'effect' in clip:
            stage.clip_effect = scene or Accent(stage, clip)
        end_ms = 0
        for key,ms in zip(clip['frames'],clip['ms']):
            end_ms += ms
            body.clip_frame = key
            while (stage.clock-start)*1000+1e-6<end_ms:
                if scene:scene.step()
                yield 0
        stage.clip_effect = None
        if scene:
            scene.reset()
            body.y=stage.floor-body.foot*body.u
            distance=abs(body.x-stage.anchor()[0])>body.u*3
        if distance:
            yield from _walk(stage,stage.anchor()[0])
            _pose(body,'idle')
            yield .09
    finally:
        if scene:scene.reset()
        body.clip_frame = None
        stage.clip_effect = None
    yield from stage.finish()


class Accent:
    """Sample effects in the same clock domain as the PNGs, even after a skipped frame."""
    def __init__(self,stage,clip):
        self.stage = stage
        self.kind = clip['effect']
        self.time = stage.clock + sum(clip['ms'][:clip['cue']])/1000
        b = stage.hero
        frame = clip['frames'][clip['cue']]
        parts = b.c.parts
        box = parts.box[frame]
        if self.kind == 'impact':
            x,y = parts.point(frame,'carry') or (box.right(),box.center().y())
        else:
            x,y = box.center().x(),box.top()+.8
        pos = b.picture_transform().map(QPointF(x,y))
        self.x,self.y,self.side,self.unit = pos.x(),pos.y(),b.face,b.u

    def bounds(self):
        r = 50*self.unit if self.kind=='impact' else 24*self.unit
        return QRectF(self.x-r,self.y-r,2*r,2*r)

    def draw(self,p,behind=False):
        if behind:return
        age = self.stage.clock-self.time
        if age<0 and self.kind!='impact':return
        p.save()
        try:
            p.translate(self.x,self.y)
            k = self.unit/3.1
            p.scale(self.side*k,k)
            if self.kind=='impact':
                self.impact(p, age)
            elif self.kind=='sleep':
                self.sleep(p, age)
            elif self.kind=='snack':
                for offset in (0.,.37,1.01):
                    burst(p,4,24,age-offset,'#ffd569',15,6,.32)
            elif self.kind=='cheer':
                burst(p,0,0,age,'#ffd55b',42,11,.55)
        finally:
            p.restore()

    def impact(self,p,t):
        if t<-.75:return
        if t<0:
            # The approaching object meets the fist at the declared carry point.
            x,y = -t*139+6, t*62
            flare(p,x,y,20,'#ff7130',.8)
            for j in (-1,0,1):
                line(p,x+3,y+4*j,x+24-6*abs(j),y-8+4*j,'#f67838',3)
                line(p,x+4,y+4*j,x+17-6*abs(j),y-5+4*j,'#ffe387',1.3)
            p.translate(x,y)
            p.rotate(t*325)
            disk(p,(0,0),8.2,8.2,QColor('#f78c3e'))
            disk(p,(0,0),6.9,6.9,QColor('#592b30'))
            disk(p,(-1,-1),5.3,5.4,QColor('#874132'))
            for xx,yy,r in ((2,2,2),(-2,-3,1.3),(-3,2,1)):
                disk(p,(xx,yy),r,r,QColor('#492b36'))
            return
        if t<.145:
            shape=QPainterPath()
            for i in range(22):
                angle = pi*i/11
                r = (25 if i%2==0 else 9)*(1-t/.15)
                x,y = r*cos(angle),r*sin(angle)
                if i:shape.lineTo(x,y)
                else:shape.moveTo(x,y)
            shape.closeSubpath()
            p.fillPath(shape,QColor('#fff5af'))
        burst(p,0,0,t,'#ffb139',56,16,.54)
        if t<.29:
            p.setOpacity(1-t/.29)
            ring(p,0,0,7+28*smooth(t/.29),'#ffed8f',1.6)

    @staticmethod
    def sleep(p,t):
        if t>2.12:return
        for i in range(3):
            u=(t-i*.38)/1.23
            if not 0<u<1:continue
            x,y=13+10*u+sin(6*u),3-22*u
            r=2+2*u
            p.setOpacity(min(1,5*u,5*(1-u)))
            for col,width in (('#403b5a',2.8),('#fffaf0',1.4)):
                line(p,x-r,y-r,x+r,y-r,col,width)
                line(p,x+r,y-r,x-r,y+r,col,width)
                line(p,x-r,y+r,x+r,y+r,col,width)

