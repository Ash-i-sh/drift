"""A rope race between the active companion and up to two visiting sprite packs."""
from math import atan2, degrees, hypot, pi, sin

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QPainter, QTransform

from motion import lerp, smooth
from suit_fx import line


def _ready(guest):
    # Imports can share action IDs without supplying any registered rope poses.
    parts = getattr(guest, 'parts', None)
    motion = getattr(parts, 'motion', {})
    return all(motion.get(pose) and all(parts.point(key,'grip') is not None
               for key in motion[pose]) for pose in ('hang','climb'))


def crew(stage):
    """Resolve each role once, regardless of import order or duplicate installations."""
    candidates = getattr(stage.c, 'guest_actors', ()) or getattr(stage.h.packs, 'cast', {}).values()
    found = []
    roles = (('clip-pistol','clip-dinner','clip-crosscut') if 'clip-squall' in stage.c.clips
             else ('clip-pistol','clip-crosscut'))
    if 'clip-superpose' in stage.c.clips:
        roles = ('clip-kabuto','clip-pistol','clip-monster','clip-seis')
    elif 'clip-karate' in stage.c.clips:
        roles = ('clip-pistol','clip-soulking','clip-monster','clip-kabuto')
    elif 'clip-seis' in stage.c.clips or 'clip-soulking' in stage.c.clips:
        roles = ('clip-pistol','clip-monster','clip-kabuto','clip-crosscut')
    elif 'clip-monster' in stage.c.clips:
        roles = ('clip-pistol','clip-kabuto','clip-crosscut')
    for action in roles:
        if len(found)==2:
            break
        for guest in candidates:
            if guest is not stage.c and guest not in found and action in getattr(guest,'clips',{}) and _ready(guest):
                found.append(guest)
                break
    return tuple(found)


def race(stage, guest, second=None):
    """Run the hero on its real pendulum while the visitor pulls hand over hand."""
    hero = stage.hero
    if hero.mode != 'rope':
        return
    # Imported packs can share action IDs without providing matching rope art.
    # Fall back to a solo climb if a pose or a registered grip is missing.
    if not _ready(guest):
        try:
            stage.len.to = stage.want*.57
            yield .91
            stage.len.to = stage.want*1.15
            yield 1.
        finally:
            stage.len.to = stage.want
        yield .55
        return
    trio = _ready(second)
    rival = _Trio(stage,guest,second) if trio else _Racer(stage,guest)
    stage.clip_effect = rival
    previous_look = hero.look.to
    # Each pull changes the rest length. The rope spring handles the recoil.
    pulls = iter(((0.,1.), (.83,.89), (1.10,.54), (1.68,.48), (2.,.40),
                  (2.32,.46), (2.54,.17), (3.26,.36), (3.81,None)))
    due, length = next(pulls)
    won = False
    try:
        hero.look.to = -1.
        while hero.mode == 'rope':
            age = stage.clock-rival.time
            if age >= 4.6-1e-8:
                break
            rival.step(age)
            while age >= due:
                stage.len.to = stage.want if length is None else rival.course*length
                due, length = next(pulls,(float('inf'),None))
            if not won and age >= 2.91:
                won = True
                stage.spark(stage.gx, stage.gy+4, 14, ['#ffe382','#fff9ce','#66e3ac'], 100)
            yield 0
    finally:
        if trio:
            rival.release()
        if stage.clip_effect is rival:
            stage.clip_effect = None
        stage.len.to = stage.want
        hero.look.to = previous_look


def _lanes(stage):
    """Keep the rope pins under the visible notch, including at double size."""
    anchor, top = stage.anchor()
    island = getattr(getattr(stage,'i',None),'island',None)
    width = island().width() if island else 196.
    center = anchor-min(width*.27,120)*(-1 if getattr(stage,'guest',False) else 1)
    radius = max(0.,min(width*.5-12,28*stage.hero.u,
                        center-stage.left-10*stage.hero.u, stage.right-center-10*stage.hero.u))
    return center,top,radius


class _Trio:
    """The real pendulum slides to the middle lane as the two guests arrive."""
    kind = 'race'

    def __init__(self,stage,left,right):
        self.stage = stage
        self.time = stage.clock
        self.runners = (_Racer(stage,left,-1), _Racer(stage,right,1))
        self.course = self.runners[0].course
        self.previous = stage.pivot
        self.pin = None
        self.offset = 0.

    def step(self,age):
        s = self.stage
        center,top,_ = _lanes(s)
        ax,_ = s.anchor()
        offset = (center-ax)*smooth(age/.42)*(1-smooth((age-4.07)/.51))
        # Translate the endpoint with the pin, retaining its pendulum velocity.
        s.gx += offset-self.offset
        self.offset = offset
        self.pin = s.pivot = (ax+offset,top)
        for runner in self.runners:
            runner.step(age)

    def release(self):
        # A drag or drop may have already switched the actor onto another tether.
        if self.stage.pivot is self.pin:
            self.stage.pivot = self.previous

    def bounds(self):
        return self.runners[0].bounds().united(self.runners[1].bounds())

    def draw(self,p,behind=False):
        for runner in self.runners:
            runner.draw(p,behind)


class _Racer:
    kind = 'race'
    # End time, height as a fraction of the course, and pose sequence.
    legs = ((.54,1.03,'hang'), (.71,1.,'hang'), (1.05,.65,'climb'),
            (1.32,.69,'hang'), (1.68,.37,'climb'), (1.97,.68,'hang'),
            (2.34,.31,'climb'), (2.59,.40,'hang'), (2.91,.28,'climb'),
            (3.27,.91,'hang'), (3.48,.79,'hang'), (3.83,.84,'hang'),
            (4.47,None,'climb'))

    # The swordsman catches up late, slips on his last pull and retreats first.
    chase = ((.22,None,'hang'), (.68,.96,'hang'), (.84,1.02,'hang'),
             (1.25,.50,'climb'), (1.55,.61,'hang'), (1.91,.34,'climb'),
             (2.15,.41,'hang'), (2.48,.23,'climb'), (2.67,.44,'hang'),
             (2.91,.34,'climb'), (3.15,.72,'hang'), (3.35,.57,'hang'),
             (3.58,.63,'hang'), (4.08,None,'climb'))

    def __init__(self, stage, guest, lane=0):
        from cast import Chain
        self.stage = stage
        self.time = stage.clock
        self.lane = lane
        if lane==1:
            self.legs = self.chase
        self.parts = guest.parts
        self.hang = self.parts.motion['hang']
        self.climb = self.parts.motion['climb']
        ax, ay = self.pin()
        unit = stage.hero.u
        self.course = max(12., min(stage.want, (stage.floor-ay-28*unit)/1.07))
        # Start with a collapsed tether. Its lower endpoint follows the grip.
        self.chain = Chain((ax,ay), (ax,ay), self.course, guest.style, guest.line)
        self.transform = QTransform()
        self.last = 0.

    def pin(self):
        s = self.stage
        if self.lane:
            center,top,radius = _lanes(s)
            return center+self.lane*radius,top
        unit = s.hero.u
        ax, ay = s.anchor()
        return max(s.left+15*unit, ax-(88+15*(unit-3.1))), ay

    def step(self, age):
        s = self.stage
        unit = s.hero.u
        x, self.top = self.pin()
        hidden = -28*unit
        start, y = 0., hidden
        for end, height, pose in self.legs:
            target = hidden if height is None else height*self.course
            u = smooth((age-start)/(end-start))
            if age <= end:
                y = lerp(y,target,u)
                break
            start, y = end,target
        seq = self.climb if pose == 'climb' else self.hang
        # Keep the raised hand on the rope while the other touches the hat.
        fraction = u if pose == 'climb' else .65 if 2.91 <= age < 3.83 else 0.
        self.frame = seq[min(len(seq)-1,int(fraction*len(seq)))]
        grip = self.parts.point(self.frame, 'grip')
        phase = age + (.43 if self.lane==1 else 0.)
        sway = (8*sin(phase*5.9)+4*sin(phase*9.1))*smooth(y/60)
        # Allow room for a swinging main character without dragging the knot.
        if self.lane:
            # Fan the lines apart below a compact notch when zoomed in.
            room = self.lane*(x-s.gx)
            spread = max(0.,24*unit-room)*smooth((y+20*unit)/(20*unit))
            sway += self.lane*spread
            sway = max(s.left+12*unit-x,min(sway,s.right-12*unit-x))
        else:
            sway = max(s.left+15*unit-x, -18., min(sway, s.gx-x-18*unit))
        self.end = x+sway, self.top+y
        self.chain.length = max(1., hypot(sway,y))
        if y > 0:
            self.chain.step(age-self.last, (x,self.top), self.end)
        self.last = age
        self.transform.reset()
        self.transform.translate(*self.end)
        self.transform.rotate(degrees(atan2(-sway,max(50.,y)))*.75)
        self.transform.scale(-unit if self.lane==1 else unit,unit)
        self.transform.translate(-grip[0],-grip[1])
        self.box = self.transform.mapRect(self.parts.box[self.frame])

    def bounds(self):
        area = self.box.adjusted(-20,-3,20,3)
        if self.end[1] > self.top:
            area = area.united(self.chain.rect())
        return area

    def draw(self, p, behind=False):
        if not behind or self.box.bottom() < self.top:
            return
        p.save()
        try:
            p.setClipRect(QRectF(self.stage.left,self.top,
                                 self.stage.right-self.stage.left,self.stage.floor-self.top),
                          Qt.IntersectClip)
            if self.end[1] > self.top:
                self.chain.draw(p)
            # A startled double take when the other climber reaches the top.
            age = self.stage.clock-self.time
            if 2.96 < age < 3.53:
                k = sin((age-2.96)*pi/.57)
                side = -1 if self.lane==1 else 1
                x = self.box.left() if side<0 else self.box.right()
                y = self.box.top()+self.box.height()*.25
                for rise in (-7,1):
                    line(p,x+side,y+rise*.4,x+side*(1+10*k),y+rise*k,'#a7edff',2.4*k)
            p.setWorldTransform(self.transform,True)
            p.setRenderHint(QPainter.SmoothPixmapTransform)
            self.parts.draw(p,self.frame)
        finally:
            p.restore()
