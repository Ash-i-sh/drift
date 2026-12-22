"""Check stance, pivots, recovery and notch states against the runtime stage."""
import sys, os, math
from hashlib import sha256
from pathlib import Path
os.environ['QT_QPA_PLATFORM']='offscreen'
sys.path[:0]=['app','build']
from PySide6.QtCore import QPointF
from PySide6.QtGui import QImage,QPainter
from PySide6.QtWidgets import QApplication
from cast import portrait
from armour_preview import Preview, HEADS
from suit_views import views

app = QApplication([])
window = Preview()
window.timer.stop()
surface = QImage(480,280,QImage.Format_ARGB32_Premultiplied)
runs = samples = 0
slide = max_gap = 0.
for hz in (30,60,120):
    for x,width,height in ((125,410,228),(901,1080,1080),(720,1920,2034)):
        for face in (-1,1):
            window.canvas.use(True)
            s = window.canvas.stage
            b = s.hero
            s.anchor = lambda:(x,33.)
            s.right = width
            s.floor = height-4
            s.gx,s.gy = x,109.
            s.gvx = 31.
            b.face = face
            # Hovering at rest has its own test. Here he holds the rope, so the grip can be measured.
            s.hovers = False
            b.armour.float.snap(0)
            s.join()
            s.hang()
            for action in ('patrol','meteor'):
                assert s.perform(action)
                story = s.script
                contacts = {}
                angles = set()
                fired = False
                for _ in range(14*hz):
                    s.advance(1/hz)
                    samples += 1
                    assert math.isfinite(b.x+b.y) and s.left<b.x<s.right
                    surface.fill(0)
                    with QPainter(surface) as p:
                        p.translate(240-b.x,160-b.y)
                        s.paint(p)
                    if b.mode == 'rope':
                        grip = b.picture_transform().map(QPointF(*s.grip()))
                        max_gap = max(max_gap,math.dist((grip.x(),grip.y()),s.rope.p[-1]))
                        fired |= b.armour.pose().charge>.95
                    if b.armour.walk.active():
                        walk = b.armour.walk
                        angles.add(round(walk.yaw,1))
                        assert len(walk.soles)==2
                        # Only a run leaves the ground, between two contacts.
                        assert min(sole[2] for sole in walk.soles.values())==0 or walk.gait.flight(walk.steps)>0
                        for foot,(sx,sy,lift) in walk.soles.items():
                            if lift>0:
                                contacts.pop(foot,None)
                            else:
                                assert abs(sy-s.floor)<.01
                                if foot in contacts:
                                    slide=max(slide,abs(sx-contacts[foot]))
                                contacts[foot]=sx
                    if s.script is not story:
                        break
                assert not s.performing and b.mode=='rope' and not s.strings
                assert not b.armour.walk.control and b.sprite_action is None
                if action=='patrol':
                    assert {-1.,-.4,0.,.4,1.} <= angles
                else:
                    assert fired
                runs += 1
assert max_gap<.001,max_gap
assert slide<.001,slide
print(f'{runs} sequences, {samples} steps. Max planted slip {slide:.7f}, grip error {max_gap:.7f}.')
actor = window.canvas.actor
def frame(activity,turn,phase=1,t=1.2):
    surface.fill(0)
    with QPainter(surface) as p:
        crown = activity=='crown'
        portrait(p,actor,240,205,10,phase,turn,[] if crown else activity.split(),t,1,None,
                 {'hat':'Crown' if crown else None})
    return sha256(surface.constBits()).digest()
assert len({frame(key,0) for key,_ in HEADS}) == len(HEADS)
assert len({frame('',yaw) for yaw in (-1,0,1)}) == 3
assert frame('music',0,t=1.3)!=frame('music',0,t=1.6)
assert frame('music',-1,0,1.4)==frame('music',1,0,3.5)
assert len(views(actor.parts).faces)<=11
print('All portrait modes distinct, both gaze directions, moving notes, reduced motion and bounded cache passed.')
