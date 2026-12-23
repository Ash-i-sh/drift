"""Exercise Doctor Doom’s painted sockets, desktop cues and interruptible gauntlet games."""
import math,random,sys
from types import SimpleNamespace
sys.path[:0]=['app','build']
from PySide6.QtCore import QEvent,QPointF,Qt
from PySide6.QtGui import QMouseEvent
from cast import Stage
from doom import EVENTS,ID,MOVES,Monarch,ready
from doom_ball import palm
from doom_games import GAMES,MASK
from film import Film,finish
from kinds import sprite_frame
from performer import Swinger,performer
from screen_play import PLAY,menu

film=Film(size=(960,540),themeSync=False,season='Off',updates='Off',claude=False,codex=False)
look=film.h.packs.cast[ID]
assert ready(look) and MOVES.keys()<=set(look.tricks)
parts=look.parts
grip=parts.point('hang','grip')
for k,image in parts.raw.items():
    if k in ('head','head-shut'):continue
    box=parts.box[k]
    for name in ('other','carry'):
        x,y=parts.point(k,name)
        u=round((x-box.x())/box.width()*image.width())
        v=round((y-box.y())/box.height()*image.height())
        assert image.pixelColor(u,v).alpha()>220,(k,name)
    if k in parts.motion['walk']:assert abs(box.bottom()-9.65)<.1
for name in ('hang','climb','greeting'):
    for k in parts.motion[name]:assert parts.point(k,'other')==parts.point(k,'grip')==grip


def stage():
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
    return s


def start(key):
    s=stage()
    m=menu(s)
    action,=[a for a in m.actions() if a.text()==PLAY[key]]
    action.trigger()
    s.advance(1/60)
    assert s.performing and s.rope is None and isinstance(s.strings[0],Monarch)
    return s


def clean(s):
    assert s.hero.mode=='rope' and s.rope and not s.hero.clip_frame and not s.performing
    assert not (s.strings or s.things or s.spectacle or s.wings or s.theatre or s.grab or s.ground_rows)
    assert s.hero.scale.v==1 and math.dist((s.gx,s.gy),(480.,30+s.want))<8
    s.deleteLater()


s=stage()
film.h.o.update(displayActions='Often',calm=False)
for trigger,move in EVENTS.items():assert s.director._scene(trigger)==move
film.h.o['displayActions']='Off'
for trigger in EVENTS:assert s.director._scene(trigger) is None
s.c=SimpleNamespace(id=ID,parts=SimpleNamespace(point=parts.point,motion={}))
assert not ready(s.c) and isinstance(performer(s),Swinger)
s.deleteLater()

# A wave must traverse the whole gesture, including the return, without changing grips.
s=stage()
assert s.perform('wave')
wave=[]
for _ in range(120):
    s.advance(1/60)
    if s.hero.sprite_action:
        k=sprite_frame(s.hero)
        if not wave or k!=wave[-1]:wave.append(k)
assert tuple(wave)==parts.motion['greeting'],wave
clean(s)

for key in ('charging','delivery','cursor','perch_edge','boundary','dance_music'):
    s=stage()
    assert s.perform(key)
    seen=set()
    for _ in range(360):
        s.advance(1/30)
        if not s.performing:break
        scene=s.suit_scene
        if scene and scene.t>=0 and scene.rig:seen.add(scene.rig.key)
    assert len(seen)>=8,(key,seen)
    clean(s)

for key,kind in GAMES.items():
    s=start(key)
    z=s.spectacle
    assert type(z)==kind
    frames=set()
    for _ in range(1200):
        s.advance(1/30)
        if not s.performing:break
        if s.hero.clip_frame:frames.add(s.hero.clip_frame)
    assert len(frames)>38 and 'ward-09' in frames,(key,len(frames))
    if key=='bubbles':assert 0<len(z.shots)<z.count==len(z.rows)
    if key=='stars':assert all(z.picture.sent) and z.t>z.picture.done and len(z.picture.points)==len(MASK)
    if key=='planes':assert all(b['sent'] for b in z.rows) and {'bolt-10','channel-10'}<=frames
    if key=='ribbon':assert z.tip and z.path
    print(key,len(frames),'poses')
    clean(s)


def throw(s,ball,vx):
    pt=QPointF(ball.x,ball.y)
    s.mousePressEvent(QMouseEvent(QEvent.MouseButtonPress,pt,pt,Qt.LeftButton,Qt.LeftButton,Qt.NoModifier))
    for _ in range(26):s.advance(1/60)
    assert s.grab is ball and not ball.fixed and not s.strings[0].field
    s.throw=(vx,-550.)
    s.mouseReleaseEvent(QMouseEvent(QEvent.MouseButtonRelease,pt,pt,Qt.LeftButton,Qt.NoButton,Qt.NoModifier))
    assert not s.grab and not ball.held


s=start('fetch')
g,=s.strings
for _ in range(140):s.advance(1/60)
ball,=s.things
for vx in (820.,-925.):
    throw(s,ball,vx)
    for n in range(320):
        s.advance(1/60)
        if ball.fixed:break
    assert 20<n<319 and g.field and ball.front
    # Take the first catch out of the moving field and throw it back.
    for _ in range(12):s.advance(1/60)
    assert g.field[0]==(ball.x,ball.y)
for _ in range(250):s.advance(1/60)
assert ball.fixed and math.dist((ball.x,ball.y),palm(g,ball))<.1
assert math.dist((ball.x,ball.y),s.pointer())<80
throw(s,ball,-900.)
s.clear()
s.begin(s.life())
clean(s)

for key in [*PLAY,*MOVES]:
    if key in PLAY:s=start(key)
    else:
        s=stage()
        assert s.perform(key)
    for _ in range(136):s.advance(1/60)
    s.clear()
    s.begin(s.life())
    clean(s)
print('Doom grips, triggers, mid-catch grabs, palm handoff and cancellation passed.')
film.close()
finish()
