"""Local, click-through scenes on one explicitly chosen display."""
from dataclasses import dataclass
import math
import time

from PySide6.QtCore import QElapsedTimer, QRect, QTimer, Qt
from PySide6.QtGui import QCursor, QPainter, QRegion
from PySide6.QtWidgets import QWidget

from cast import Body, Chain, Sprite, Thing
from cast_dialogue import SpeechBubble
from cast_sets import SceneSet
from kinds import GRIP
from motion import clamp, lerp, smooth


@dataclass(frozen=True)
class Beat:
    actor: str
    line: str
    pose: str = 'drift'
    prop: str = ''
    effect: str = ''
    receiver: str = ''


@dataclass(frozen=True)
class Script:
    title: str
    collection: str
    actors: tuple[str, ...]
    color: str
    beats: tuple[Beat, ...]
    crossover: bool = False
    setting: str = ''


SCENES = {
    'blue-candy': Script(
        'The candy test','Breaking Bad',('jesse-pinkman','walter-white','saul-goodman'),'#83eee2',(
            Beat('walter-white','This batch is for the bake sale. Where is my timer?','pour','lab-glass','bubbles'),
            Beat('jesse-pinkman','You set it to focus mode. The candy is extremely productive.','punch','blue-candy'),
            Beat('walter-white','Check the color under the light. I want sky blue.','reach','blue-candy'),
            Beat('saul-goodman','I brought labels. My fee is one bag and a good review.','cheer','case'),
            Beat('jesse-pinkman','Catch your sample, counselor.','pour','blue-candy','pass','saul-goodman'),
            Beat('saul-goodman','That is a very convincing argument.','cheer','blue-candy'),
        )),
    'breakfast': Script(
        'The pancake incident','Friends',('joey-tribbiani','monica-geller','phoebe-buffay'),'#ffd588',(
            Beat('monica-geller','One pancake, one flip. Everybody stay calm.','pour','pan'),
            Beat('joey-tribbiani','I can stay calm or catch breakfast. Pick one.','reach'),
            Beat('monica-geller','Hands up! This one has a window seat.','pour','pancake','pass','joey-tribbiani'),
            Beat('joey-tribbiani','Caught it. Should I file an expense report for the syrup?','cheer','pancake'),
            Beat('phoebe-buffay','I wrote it a theme song. The chorus is mostly butter.','pour','guitar','notes'),
            Beat('monica-geller','Fine. Next round comes with tickets.','cheer','pan'),
        )),
    'staff-meeting': Script(
        'The meeting about meetings','The Office',('dwight-schrute','michael-scott','pam-beesly'),'#a8c9ff',(
            Beat('michael-scott','Good news. I scheduled a meeting to clear our schedules.','cheer','agenda'),
            Beat('dwight-schrute','I brought the attendance sheet. The rope is already signed in.','punch','clipboard'),
            Beat('pam-beesly','Could we call it a sketch session and let everyone go?','reach','paper-art'),
            Beat('michael-scott','Take the agenda, Pam. Draw an exit in the bottom right.','pour','agenda','pass','pam-beesly'),
            Beat('pam-beesly','Right here. It leads straight to lunch.','cheer','paper-art'),
        )),
    'coffeehouse-reunion': Script(
        'One more coffee','Friends',('ross-geller','rachel-green','monica-geller','chandler-bing',
           'phoebe-buffay','joey-tribbiani'),'#ffcfa8',(
            Beat('monica-geller','Six mugs. Everybody remembers what they ordered, right?','reach'),
            Beat('rachel-green','I remember the mug. It is the one that goes with my jacket.','pour','mug'),
            Beat('ross-geller','You know, there is a proper way to organize a coffee order.','reach'),
            Beat('phoebe-buffay','I organized mine into a song. The bridge is for decaf.','pour','guitar','notes'),
            Beat('chandler-bing','Finally, a coffee order with a running time.','flail'),
            Beat('joey-tribbiani','I ordered a slice of pizza. Is that why this took so long?','cheer','pizza'),
        )),
    'office-drill': Script(
        'One very routine drill','The Office',('dwight-schrute','michael-scott','jim-halpert','pam-beesly'),'#b6d3ff',(
            Beat('dwight-schrute','This is a drill. I have timed every possible route to the door.','punch','clipboard','drill'),
            Beat('michael-scott','As regional manager, I volunteer to supervise from outside.','flail','agenda'),
            Beat('jim-halpert','Pam, should I take the shortcut or finish this expense report?','pour','paper-plane','pass','pam-beesly'),
            Beat('pam-beesly','Take the shortcut. I will file your report under emergency landing.','cheer','paper-art'),
            Beat('dwight-schrute','Thirty-one seconds. We lose a point for paperwork in the air.','reach','clipboard'),
        ),setting='office'),
    'rooftop-takeout': Script(
        'Takeout after patrol','Superheroes',('iron-man','spider-man'),'#ffae79',(
            Beat('spider-man','A whole night of patrol and the toughest catch is dinner.','reach','case'),
            Beat('iron-man','I have the cart. Give the wheels something to hold on to.','punch','','stabilize'),
            Beat('spider-man','One web on the handle. Do you want the paper bag too?','reach','','web'),
            Beat('iron-man','Definitely. It is the first mission all day that comes with fries.','cheer','case'),
        ),setting='rooftop'),
    'rebel-relay': Script(
        'The relay is blinking','Star Wars',('r2-d2','princess-leia','c-3po'),'#8ce4ff',(
            Beat('princess-leia','R2, bring up the route. We need one quiet landing spot.','reach','holodisk','hologram'),
            Beat('r2-d2','Beep-bip. Three routes. The scenic one has excellent signal.','up','holodisk','hologram'),
            Beat('c-3po','The scenic route also has a seventeen-step parking process.','flail','note-card'),
            Beat('princess-leia','Send the short route to Threepio. Leave the scenic one in his notes.','pour','holodisk','pass','c-3po'),
            Beat('c-3po','Route received. I filed a polite objection under scenery.','cheer','holodisk'),
        )),
    'parking-citation': Script(
        'Visitor parking','Crossovers',('dwight-schrute','darth-vader','saul-goodman'),'#ffb093',(
            Beat('dwight-schrute','Sir, your shuttle is in the loading zone. I timed it.','punch','clipboard'),
            Beat('darth-vader','The shuttle was expected. The parking meter was not.','up','badge'),
            Beat('saul-goodman','Leave the meter to me. Is the loading zone marked on the ticket?','pour','case'),
            Beat('dwight-schrute','Read the back. I drew the entire lot to scale.','reach','clipboard','pass','saul-goodman'),
            Beat('saul-goodman','This is the most beautiful evidence I have ever billed for.','cheer','clipboard'),
        ),True),
    'bench-test': Script(
        'One spare fuse','Crossovers',('doc-brown','r2-d2','iron-man'),'#9bf4e5',(
            Beat('doc-brown','The time circuit needs one small part. It has a very particular socket.','pour','circuit'),
            Beat('iron-man','I have twelve adapters. One of them can probably tell time.','reach','servo'),
            Beat('r2-d2','Bip-bip. One fuse. Found it before the adapters finished syncing.','up','fuse'),
            Beat('r2-d2','Beep! Incoming spare.','pour','fuse','pass','doc-brown'),
            Beat('doc-brown','Perfect. We can finish yesterday and still take lunch today.','cheer','fuse'),
        ),True),
    'catering': Script(
        'Catering from another galaxy','Crossovers',('pam-beesly','monica-geller','yoda'),'#ffd891',(
            Beat('monica-geller','Six pancakes, six plates. Tell me everyone has a plate.','pour','pan'),
            Beat('pam-beesly','I painted the sign. Someone added a seventh table.','reach','paper-art'),
            Beat('yoda','An empty seat there is. For another guest, keep it.','drift','mug'),
            Beat('monica-geller','Take this to the empty seat, then. And tell them syrup is self-serve.','reach','pancake','pass','yoda'),
            Beat('yoda','On the list for seconds, put me.','cheer','pancake'),
        ),True),
}

SCENE_POOL_ALL='All visits'
SCENE_POOL_PACKS='Pack visits only'
SCENE_POOL_CROSSOVERS='Crossovers only'
SCENE_POOL_CLASSIC='Alternate both'
SCENE_THEMES = {'desert-night':'blue-candy','coffeehouse':'breakfast'}
FREQUENCIES = {'Manual only':0,'Every 5 minutes':300,'Every 15 minutes':900,
               'Every 30 minutes':1800,'Every hour':3600}
TARGET_ANY = 'any-visible'
TARGET_PRIMARY = 'primary'
TARGET_POINTER = 'pointer'


class SceneWindow(QWidget):
    """Draws a scene only while its visit is active."""
    def __init__(self, hub, island, script):
        super().__init__(None, Qt.Tool|Qt.FramelessWindowHint|Qt.WindowStaysOnTopHint|
                         Qt.WindowDoesNotAcceptFocus|Qt.WindowTransparentForInput|Qt.NoDropShadowWindowHint)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        self.setAttribute(Qt.WA_TransparentForMouseEvents)
        self.setWindowTitle('Drift · '+script.title)
        self.h, self.i, self.script = hub,island,script
        self.setScreen(island.scr)
        self.setGeometry(island.scr.availableGeometry())
        self.left,self.right,self.floor = 0,self.width(),self.height()
        self.dt = 1/60
        self.clock = 0.
        self.beat_index = -1
        self.beat_started = 0.
        self.beat_length = 0.
        self.end_at = None
        self.done = False
        self.props = []
        self.bubble = None
        self.dirty = QRegion()
        self.actors = {}
        self.lines = {}
        self.cache = {}
        self.item = None
        self.hologram = None
        self.last_effect = -1
        self.scenery = SceneSet(script.setting) if script.setting else None
        for slug in script.actors:
            look = hub.packs.cast[slug]
            body = Body(self,look,look.limbs,look.unit,look.body,look.head,look.torso)
            body.stand('drift',True)
            body.mode = 'rope'
            body.scale.snap(0.)
            self.actors[slug] = body
            self.lines[slug] = Chain((0,0),(0,0),120,look.style,look.line)
        self.elapsed = QElapsedTimer()
        self.timer = QTimer(self,timerType=Qt.PreciseTimer)
        self.timer.setInterval(16)
        self.timer.timeout.connect(self.frame)

    def showEvent(self, event):
        super().showEvent(event)
        self.elapsed.start()
        self.timer.start()

    def hideEvent(self,event):
        self.timer.stop()
        super().hideEvent(event)

    def anchor(self):
        notch = self.i.island()
        g = self.geometry()
        return notch.center().x()-g.x(),notch.bottom()-g.y()-2

    def frame(self):
        self.advance(clamp(self.elapsed.restart()/1000,.001,.05))
        self.redraw()

    def advance(self, dt):
        self.dt = dt
        self.clock += dt
        if self.beat_index<0 and self.clock>=1.45:
            self.next_beat()
        elif self.end_at is None and self.beat_index>=0 and self.clock-self.beat_started>=self.beat_length:
            self.next_beat()
        count = len(self.actors)
        available=max(65,self.right-128)
        span=min(171*(count-1), max(available*.46,min(100*(count-1),available)))
        base_x,base_y = self.anchor()
        margin = span/2+54
        mix = clamp(base_x,margin,max(margin,self.right-margin))
        for n,slug in enumerate(self.script.actors):
            self.advance_actor(n,slug,mix,base_x,base_y,span)
        if self.end_at is not None and self.clock-self.end_at>1.1:
            self.done = True
        if self.bubble:
            self.bubble.age = self.clock-self.beat_started
            # Leave every listener's feet clear, including those on the lower tier.
            self.bubble.clear_below=max(a.y+a.foot*a.u*a.scale.v for a in self.actors.values())+17
            if self.scenery:
                _,base,scale=self.scenery.location(self)
                self.bubble.clear_below=max(self.bubble.clear_below,base+10*scale+14)
        for item in self.props:
            item.step(dt)
        self.props = [p for p in self.props if not p.gone]
        if self.item and self.beat_index>=0 and self.end_at is None:
            self.move_prop(self.script.beats[self.beat_index])

    def advance_actor(self, n, slug, center, base_x, base_y, span):
        body,line = self.actors[slug],self.lines[slug]
        incoming = smooth((self.clock-n*.18)/.9)
        count = len(self.actors)
        edges = max(1,count-1)
        leaving = 1. if self.end_at is None else 1-smooth((self.clock-self.end_at-.26*(count-1-n)/edges)/.76)
        appear = incoming*leaving
        seat = n-edges/2
        target_x = center+seat*span/edges
        tier = 40*(n%2) if count>4 and span/edges<84 else 0
        target_y = min(base_y+151+17*abs(seat)+tier,self.floor-100)
        if self.scenery:
            dx,dy = self.scenery.actor_offset(self,n)
            target_x += dx
            target_y += dy
        anchor = (base_x+seat*28,base_y)
        speaking = self.beat_index>=0 and self.end_at is None and self.script.beats[self.beat_index].actor==slug
        body.scale.to = appear*(1.17 if self.scenery and count<=4 else 1)
        body.x = lerp(anchor[0],target_x,appear)+math.sin(self.clock*3+n)*2.4*appear
        hover=3.5 if body.c.gravity<.7 else 1.5/body.c.damping
        body.y = lerp(base_y+12,target_y,appear)+math.sin(self.clock*(8 if speaking else 2.4)+n)*(2 if speaking else hover)
        if body.kind=='astromech':
            body.phase += self.dt*(4 if appear<.99 else .5)
        if speaking:
            listener = self.script.beats[self.beat_index].receiver
            other = self.actors[listener] if listener else self.actors[self.script.actors[(n+1)%count]]
            body.face = 1 if other.x>body.x else -1
        else:
            actor = self.script.beats[self.beat_index].actor if self.beat_index>=0 and self.end_at is None else self.script.actors[count//2]
            body.face = 1 if body.x<self.actors[actor].x else -1
        body.look.to = .7 if speaking else .15
        body.outfit = self.h.packs.outfit
        for joint in body.joints:
            joint.step(self.dt,'settle')
        body.common(self.dt)
        if speaking:
            body.joints[1].to += math.sin(self.clock*10)*1.1
        grip = body.spot(*(body.art_point('grip') or GRIP.get(body.kind,(-2,-8))))
        line.length = max(12, math.hypot(grip[0]-anchor[0],grip[1]-anchor[1])+5)
        if not line.age:
            line.p = [[lerp(anchor[0],grip[0],k/line.n),lerp(anchor[1],grip[1],k/line.n)]
                      for k in range(line.n+1)]
            line.q = [point[:] for point in line.p]
        line.step(self.dt,anchor,grip)

    def next_beat(self):
        if self.item:
            self.item.life = .20
        if self.hologram:
            self.hologram.life = .16
        self.hologram = self.item = self.bubble = None
        self.beat_index += 1
        if self.beat_index>=len(self.script.beats):
            self.end_at = self.clock
            return
        beat = self.script.beats[self.beat_index]
        body = self.actors[beat.actor]
        for member in self.actors.values():
            pose=beat.pose if member is body else 'drift'
            if member is body and beat.prop and member.c.parts and 'collectible' in member.c.parts.motion:
                pose='reach'
            member.stand(pose)
        if beat.receiver:
            self.actors[beat.receiver].stand('reach')
        self.bubble = SpeechBubble(body,beat.line,self.script.color,self.right,self.floor)
        self.beat_started = self.clock
        self.beat_length = self.bubble.life
        self.last_effect = -1
        if beat.prop:
            self.item = self.new_prop(beat.prop,*body.hand(),1.04,holder=body)
            if beat.effect=='hologram':
                self.hologram = self.new_prop('holo',self.item.x,self.item.y-45,1.3)

    def new_prop(self, key, x, y, scale=.75, drift=None, holder=None):
        from cast_routines import PROPS
        from plays import ART
        if key not in self.cache:
            if key in PROPS:
                pixels,colors = PROPS[key]
                self.cache[key] = Sprite({'rows':pixels.split()},colors)
            else:
                self.cache[key] = Sprite({'rows':ART[key]['rows']},ART[key]['colors'])
        parts=holder.c.parts if holder else None
        art=parts.prop(key) if parts else None
        item = Thing(self,art or self.cache[key],x,y,3*scale)
        if holder:item.art_flip=holder.face<0
        item.fixed = drift is None
        item.flow = drift
        if drift:
            item.life = .82
        self.props.append(item)
        return item

    def move_prop(self, beat):
        actor = self.actors[beat.actor]
        elapsed = self.clock-self.beat_started
        x,y = actor.hand()
        self.item.follow(actor)
        self.item.turn = 10*math.sin(elapsed*8)
        if self.hologram:
            self.hologram.x = x
            self.hologram.y = y-48+4*math.sin(elapsed*5)
            self.hologram.show = smooth(elapsed/.36)
            self.hologram.turn = 7*math.sin(elapsed*4)
        if beat.receiver:
            friend = self.actors[beat.receiver]
            to_x,to_y = friend.hand()
            phase = smooth((elapsed-.68)/.74)
            self.item.x = lerp(x,to_x,phase)
            self.item.y = lerp(y,to_y,phase)-68*math.sin(math.pi*phase)
            self.item.turn = phase*360
        pulse = int(elapsed/.36)
        if pulse!=self.last_effect:
            self.last_effect = pulse
            if beat.effect=='bubbles':
                self.new_prop('bubble',x,y-15,.53,(10+6*(pulse%3),-53))
            if beat.effect=='notes':
                self.new_prop('note',x,y-15,.61,(23,-57))

    def redraw(self):
        region = QRegion()
        if self.scenery:
            region += self.scenery.bounds(self).toAlignedRect()
        for slug,body in self.actors.items():
            region += body.rect().toAlignedRect()
            region += self.lines[slug].rect().toAlignedRect()
        for item in self.props:
            region += item.rect().toAlignedRect()
        if self.bubble and self.h.o['sceneDialogue']:
            region += self.bubble.dirty()
        self.update(region.united(self.dirty))
        self.dirty = region

    def paintEvent(self, event):
        painter = QPainter(self)
        self.paint_scene(painter)
        painter.end()

    def paint_scene(self, painter):
        painter.setRenderHint(QPainter.Antialiasing)
        if self.scenery:
            self.scenery.paint(painter,self)
        for slug,body in self.actors.items():
            if body.scale.v>.035:
                self.lines[slug].draw(painter)
                body.draw(painter)
        if self.hologram:
            from PySide6.QtCore import QPointF
            from PySide6.QtGui import QPainterPath
            from art import col
            path=QPainterPath(QPointF(self.item.x,self.item.y))
            path.lineTo(self.hologram.x-21,self.hologram.y+12)
            path.lineTo(self.hologram.x+21,self.hologram.y+12)
            path.closeSubpath()
            painter.setPen(Qt.NoPen)
            painter.setBrush(col('#72daff',.19*self.hologram.show))
            painter.drawPath(path)
        for item in self.props:
            item.draw(painter)
        if self.bubble and self.h.o['sceneDialogue']:
            self.bubble.paint(painter)


class SceneDirector:
    def __init__(self, cast):
        self.cast = cast
        self.h = cast.h
        self.window = None
        self.frequency = ''
        self.next_at = math.inf
        self.last = ''

    @staticmethod
    def eligible(island):
        return (island and island.isVisible() and
                island.placement()[0]=='Top' and island.scr.availableGeometry().height()>=280)

    def target(self):
        h = self.h
        wanted = h.o['sceneDisplay']
        windows = h.windows
        if wanted.startswith('screen:'):
            island = windows.get(wanted[7:])
            return island if self.eligible(island) else None
        primary = next((i for i in windows.values() if i.scr==h.app.primaryScreen()),None)
        if wanted==TARGET_PRIMARY:
            return primary if self.eligible(primary) else None
        if wanted==TARGET_POINTER:
            screen = h.app.screenAt(QCursor.pos())
            return next((i for i in windows.values() if i.scr==screen and self.eligible(i)),None)
        if self.eligible(primary):
            return primary
        return next((i for i in windows.values() if self.eligible(i)),None)

    def available(self):
        packs=self.h.packs
        known=packs.cast.keys() | packs.library.keys()
        return {k:s for k,s in SCENES.items() if set(s.actors)<=known}

    def choose(self):
        preferred = self.h.o['scenePack']
        scenes=self.available()
        if preferred in scenes:
            return preferred
        theme = self.h.packs.now
        if preferred=='Match the theme' and theme and theme.id in SCENE_THEMES:
            return SCENE_THEMES[theme.id]
        if preferred==SCENE_POOL_CLASSIC:
            keys=['blue-candy','breakfast']
        elif preferred==SCENE_POOL_CROSSOVERS:
            keys=[key for key,scene in scenes.items() if scene.crossover]
        elif preferred==SCENE_POOL_ALL:
            keys=list(scenes)
        else:
            keys=[key for key,scene in scenes.items() if not scene.crossover]
        keys=[k for k in keys if k in scenes] or list(scenes)
        if not keys:return None
        previous=keys.index(self.last) if self.last in keys else -1
        return keys[(previous+1)%len(keys)]

    def start(self, key=None, automatic=False, now=None):
        h = self.h
        if self.window:
            return 'A scene is already playing.'
        if not h.o['motion']:
            return 'Turn on Animate to play a scene.'
        if h.calm():
            return 'Scenes are paused by Chill Mode or Quiet Mode.'
        island = self.target()
        if not island:
            return 'Choose a display with a visible notch at the top.'
        if automatic and (island.panel or island.hud or island.inside or h.live.source or h.idle>180):
            return 'Waiting for a quiet moment on that display.'
        key = key if key in SCENES else self.choose()
        if key is None:return 'No visits are available yet.'
        script = SCENES[key]
        if not all(slug in h.packs.cast for slug in script.actors):
            return 'This scene needs its character pack.'
        host = self.cast.stage
        if host and host.i is island and (host.performing or host.grab is not None):
            return 'Let the current character finish first.'
        if self.cast.guest and self.cast.guest.i is island:
            if automatic:
                return 'A guest is already visiting.'
            self.cast.drop()
        window = SceneWindow(h,island,script)
        self.last = key
        self.window = window
        now = time.monotonic() if now is None else now
        interval = FREQUENCIES.get(h.o['sceneFrequency'],0)
        self.next_at = now+interval if interval else math.inf
        self.update_host()
        window.show()
        return ''

    def update_host(self):
        host = self.cast.stage
        if host:
            visible = not self.window or self.window.i is not host.i
            if visible!=host.isVisible():
                host.setVisible(visible)

    def stop(self, restore=True):
        window,self.window = self.window,None
        if window:
            window.hide()
            window.deleteLater()
        if restore:
            self.update_host()

    def sync(self, now=None):
        h = self.h
        now = time.monotonic() if now is None else now
        frequency = h.o['sceneFrequency']
        interval = FREQUENCIES.get(frequency,0)
        if frequency!=self.frequency:
            self.frequency = frequency
            self.next_at = now+interval if interval else math.inf
        window = self.window
        if window and (window.done or not h.o['motion'] or h.calm() or
                       not self.eligible(window.i) or window.i not in h.windows.values() or
                       window.geometry()!=window.i.scr.availableGeometry()):
            self.stop()
        self.update_host()
        if interval and not self.window and now>=self.next_at:
            delayed = self.start(automatic=True,now=now)
            if delayed:
                self.next_at = now+min(30,interval)
