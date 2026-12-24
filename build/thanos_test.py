"""Gauntlet anchors, timed stone effects, user-controlled catches and interrupting a show."""
import math,random,sys
from types import SimpleNamespace
sys.path[:0]=['app','build']
from PySide6.QtCore import QEvent,QPointF,Qt
from PySide6.QtGui import QMouseEvent
from cast import Stage
from film import Film,finish
from performer import Swinger,performer
from screen_play import PLAY,menu
from thanos import Gauntlet,ready
from thanos_games import GAMES,JEWELS
from thanos_ball import palm

film=Film(size=(960,540),themeSync=False,season='Off',updates='Off',claude=False,codex=False)
look=film.h.packs.cast['thanos']
assert ready(look) and len(set(JEWELS))==6


def start(key):
    random.seed(6)
    s=Stage(film.h,film.i,look)
    s.resize(960,540)
    s.left,s.right,s.floor=0,960,538
    s.anchor=lambda:(480.,30.)
    s.gx,s.gy=480.,30+s.want
    s.len.snap(s.want)
    s.join()
    s.hang()
    s.next=1e9
    s.pointer=lambda:(730.,250.)
    m=menu(s)
    action,=[a for a in m.actions() if a.text()==PLAY[key]]
    action.trigger()
    s.advance(1/60)
    assert s.performing and s.rope is None and isinstance(s.strings[0],Gauntlet)
    return s


def clean(s):
    assert s.hero.mode=='rope' and s.rope and not s.hero.clip_frame and not s.performing
    assert not (s.strings or s.things or s.spectacle or s.wings or s.theatre or s.grab or s.ground_rows)
    assert s.hero.scale.v==1 and math.dist((s.gx,s.gy),(480.,30+s.want))<8
    s.deleteLater()


# Drawn anchors must land on the glove and planted boots must stay level across all seven sequences.
for name,frames in look.parts.motion.items():
    if not name.startswith('stone-'):continue
    for k in frames:
        box=look.parts.box[k]
        image=look.parts.raw[k]
        assert abs(box.bottom()-9.64)<.1,(k,box)
        for joint in ('carry','hold'):
            x,y=look.parts.point(k,joint)
            u=round((x-box.x())/box.width()*image.width())
            v=round((y-box.y())/box.height()*image.height())
            assert image.pixelColor(u,v).alpha()>220,(k,joint)
for key,kind in GAMES.items():
    s=start(key)
    z=s.spectacle
    assert type(z)==kind
    frames=set()
    for i in range(1200):
        s.advance(1/30)
        if not s.performing:break
        if s.hero.clip_frame:
            frames.add(s.hero.clip_frame)
            assert s.hero.face==1
    assert len(frames)>37 and 'snap-09' in frames,(key,len(frames))
    if key=='bubbles':assert z.origin and len(z.shots)<z.count==len(z.rows)
    if key=='stars':assert all(z.picture.sent) and z.t>z.picture.done
    if key=='planes':
        assert all(b['sent'] for b in z.rows)
        assert {'cast-10','cross-10'}<=frames
    if key=='ribbon':assert z.tip and z.path
    print(key,len(frames),'poses, including the snap')
    clean(s)


def mouse(kind,ball):
    pt=QPointF(ball.x,ball.y)
    return QMouseEvent(kind,pt,pt,Qt.LeftButton,Qt.LeftButton,Qt.NoModifier)


def throw(s,ball,vx,hold=7):
    g,=s.strings
    at=g.center
    s.mousePressEvent(mouse(QEvent.MouseButtonPress,ball))
    seen=set()
    for _ in range(hold):
        s.advance(1/60)
        seen.add(s.hero.clip_frame)
    assert s.grab is ball and not ball.fixed and not g.field
    assert math.dist(at,g.center)<3.1
    if hold>=90:assert len(seen)>3
    s.throw=(vx,-550.)
    s.mouseReleaseEvent(mouse(QEvent.MouseButtonRelease,ball))
    assert not s.grab and not ball.held


# Catch the time field during the rewind, throw again, then take the ball from the open palm.
s=start('fetch')
g,=s.strings
for _ in range(140):s.advance(1/60)
ball,=s.things
for trial in range(2):
    throw(s,ball,(-1)**trial*800)
    track=[]
    for n in range(540):
        track.append((ball.x,ball.y))
        s.advance(1/60)
        if ball.fixed:break
    assert 20<n<539 and g.field
    for _ in range(11):s.advance(1/60)
    assert math.dist(track[-1],(ball.x,ball.y))>2
    assert min(math.dist(pt,(ball.x,ball.y)) for pt in track[-20:])<10
for _ in range(420):
    s.advance(1/60)
    assert ball.fixed
    if s.hero.clip_frame=='draw-20' and math.dist((ball.x,ball.y),s.pointer())<100:break
assert math.dist((ball.x,ball.y),palm(g,ball))<.1
throw(s,ball,-950.,hold=108)
s.clear()
s.begin(s.life())
clean(s)

# Dropping the game generator must also clear its shard, field and custom pose.
for key in PLAY:
    s=start(key)
    for _ in range(195):s.advance(1/60)
    s.clear()
    s.begin(s.life())
    clean(s)

# Older packs still use the existing rope performer, even if the pack ID matches.
s=Stage(film.h,film.i,look)
s.c=SimpleNamespace(id='thanos',parts=SimpleNamespace(point=look.parts.point,motion={}))
assert not ready(s.c) and isinstance(performer(s),Swinger)
s.deleteLater()
print('Gauntlet handoffs, interruption and old-pack fallback passed.')
film.close()
finish()
