"""Check the real stage at several frame rates, both directions and mirrored grips."""
import math, os, random, statistics, sys, time
from types import SimpleNamespace
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
sys.path[:0] = ['app','build']
from PySide6.QtCore import QPointF
from PySide6.QtGui import QImage, QPainter
from armour import for_body, hinge, offset, local
from cast import Stage
from film import Film, finish

for target in [(0,0),(0,1000),(24,25),(-20,-37),(-1,-42)]:
    for bend in (-1,1):
        a,b = hinge((0,0),target,24,25,bend)
        wrist = offset(offset((0,0),24,a),25,b)
        assert math.isfinite(sum(wrist))
        if 1 < math.hypot(*target) < 49:
            assert math.dist(wrist,target) < 1e-6
f = Film(size=(960,480),themeSync=False,season='Off',updates='Off',claude=False,codex=False)
look = f.h.packs.cast['iron-man']
assert look.version == 6
for version, parts in ((5,look.parts),(6,None),(6,SimpleNamespace(motion={},raw={}))):
    dummy = SimpleNamespace(c=SimpleNamespace(id=look.id,version=version,parts=parts),foe=False)
    assert for_body(dummy) is None
sheet = QImage(960,480,QImage.Format_ARGB32_Premultiplied)
runs = frames = 0
peak = catch = 0.
for hz in (30,60,120):
    for x in (180,780):
        for face in (1,-1):
            random.seed(hz+face)
            s = Stage(f.h,f.i,look)
            s.left,s.right,s.floor = 0,960,470
            s.anchor = lambda:(x,34)
            s.gx,s.gy = x+2,135
            s.len.snap(s.want)
            s.hero.face = face
            # Hovering at rest has its own test. Here he holds the rope, so the grip can be measured.
            s.hovers = False
            s.hero.armour.float.snap(0)
            s.join()
            s.begin(iter([999]))
            h = s.hero
            assert h.armour and h.armour.active()
            for _ in range(hz):
                s.advance(1/hz)
            for trick in ('wave','climb','character_bit','repulsor'):
                assert s.perform(trick)
                story = s.script
                palms, wrists = [], []
                holo = False
                jets = set()
                for i in range(9*hz):
                    prev = h.mode
                    pos = h.x,h.y
                    s.advance(1/hz)
                    frames += 1
                    assert h.armour.active()
                    pose = h.armour.pose()
                    holo |= pose.holo > .99
                    assert all(math.isfinite(x+y) for x,y in pose.points.values())
                    for side,(root,_,elbow,_,wrist,angle,palm) in pose.arms.items():
                        assert abs(math.dist(root,elbow)-24)<1e-6
                        assert abs(math.dist(elbow,wrist)-25)<1e-6
                        name = 'palm-left' if side < 0 else 'palm-right'
                        assert h.art_point(name) == local(palm)
                        if side > 0:
                            palms.append(palm[1])
                            wrists.append(angle)
                    for side,(hip,_,knee,_,ankle,toe) in pose.legs.items():
                        assert abs(math.dist(hip,knee)-30)<1e-6
                        assert abs(math.dist(knee,ankle)-25)<1e-6
                        socket = 'boot-left' if side < 0 else 'boot-right'
                        assert h.art_point(socket) == local(offset(ankle,20 if side<0 else 23,toe))
                    if h.mode == 'rope':
                        fist = h.picture_transform().map(QPointF(*local(pose.arms[-1][-1])))
                        error = math.dist((fist.x(),fist.y()),s.rope.p[-1])
                        peak = max(peak,error)
                        assert error < .001,(trick,hz,error)
                        if prev == 'fly':
                            catch = max(catch,math.dist(pos,(h.x,h.y)))
                    else:
                        jets.add(h.sprite_action[0])
                        if s.shots:
                            assert pose.aim > .9
                    if i%6 == 0:
                        sheet.fill(0)
                        with QPainter(sheet) as p:
                            s.paint(p)
                    if s.script is not story:
                        break
                assert s.script is not story and h.mode == 'rope' and not s.performing
                assert not s.speech and not h.sprite_action and not h.jet
                if trick == 'wave':
                    assert max(palms)-min(palms)>80 and max(wrists)-min(wrists)>120
                if trick == 'character_bit':
                    assert holo
                if trick == 'repulsor':
                    assert jets == {'jet-start','jet-lift','jet-cruise','jet-brake','jet-home'}
                    assert h.armour.side == (face if x<480 else -face)
                runs += 1
            if hz != 120 or x != 780 or face != 1:
                s.deleteLater()
assert catch < 8,catch
print(f'{runs} complete routines, {frames} steps. Max rope gap {peak:.7f}px, catch displacement {catch:.2f}px')
# The film harness replaces perf_counter. Use the unpatched nanosecond clock.
rig = h.armour
for label,armour in [('v1.4.1',None),('prototype',rig)]:
    h.armour = armour
    samples = []
    with QPainter(sheet) as p:
        for i in range(1050):
            s.clock += 1/60
            t0 = time.perf_counter_ns()
            s.hang()
            h.draw(p)
            if i>=50:
                samples.append((time.perf_counter_ns()-t0)/1e6)
    print(label,'warm hanging pose + draw, 1000 frames',
          f'median {statistics.median(samples):.3f}ms  p95 {sorted(samples)[949]:.3f}ms')
s.deleteLater()
f.close()
finish()
