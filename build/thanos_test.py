"""Gauntlet anchors, timed stone effects, user-controlled catches and interrupting a show."""
import math,random,sys
from math import pi
from types import SimpleNamespace
sys.path[:0]=['app','build']
from PySide6.QtCore import QEvent,QPointF,Qt
from PySide6.QtGui import QImage,QMouseEvent,QPainter
from cast import Stage
from film import Film,finish
from performer import Swinger,performer
from screen_play import PLAY,menu
import supple
from supple import showing
from thanos import Gauntlet,REST,STEP,ready,resting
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

# He is never a still picture: a long rest that goes round, and begins anew when he comes back to it.
def fresh(**options):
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
    return s


def run(s,seconds,see=lambda:None):
    for _ in range(round(seconds*60)):
        s.advance(1/60)
        see()


film.h.o['adventure']='Never'   # nothing by himself while the test looks
parts=look.parts
rest=resting(parts)
assert len(rest)>=32 and len(set(rest))==len(rest),'the rest is a row of its own'
s=fresh()
run(s,1)
seen=[]
def see():
    k=showing(s.hero)
    if k in rest and (not seen or seen[-1]!=k):seen.append(k)
run(s,REST,see)
steps={(rest.index(b)-rest.index(a))%len(rest) for a,b in zip(seen,seen[1:])}
assert len(set(seen))>=len(rest)-2 and steps=={1},(len(set(seen)),steps)
print('rest',len(set(seen)),'pictures, one after the other')

# His own small things begin and end in the first picture of the rest. Nothing jumps in between.
own=[k for k in parts.motion if k.startswith('act-')]
assert set(own)=={'act-glove','act-balance','act-sigh'}==set(look.own)
for key in own:
    run(s,1.7)   # somewhere in the middle of the rest
    assert s.perform(key),key
    row,seen=parts.motion[key],[]
    def see():
        k=showing(s.hero)
        if not seen or seen[-1]!=k:seen.append(k)
    while s.performing:run(s,1/60,see)
    first=next(i for i,k in enumerate(seen) if k in row)
    assert first and seen[first]==row[0] and rest.index(seen[first-1]) in (*range(3),*range(len(rest)-3,len(rest))),(key,seen[:first+1][-3:])
    assert [k for k in seen if k in row]==list(row),(key,'every picture, in order')
    assert seen[-1] in rest[:6],(key,seen[-1])
s.deleteLater()

# From pose to pose of the gauntlet there is a painted way, also on a quick move.
s=start('stars')
seen=[]
def see():
    k=s.hero.clip_frame
    if k and (not seen or seen[-1]!=k):seen.append(k)
while s.performing:run(s,1/30,see)
ways={k for row in parts.between.values() for k in row}
assert len(ways&set(seen))>=12,len(ways&set(seen))
clean(s)

# The walk is painted step by step: with every picture he moves on by just as much floor.
walk=parts.motion['walk']
assert len(walk)>=16
for key in ('patrol','ledge','encounter'):
    s=fresh()
    run(s,.5)
    assert s.perform(key)
    slip,last=[],None
    while s.performing:
        s.advance(1/60)
        scene=s.suit_scene
        if not scene or scene.pose!='walk':last=None;continue
        at=scene.phase/(2*pi)*STEP*s.hero.u
        if last and abs(scene.dx-last[0])>.01:slip.append(abs(abs(at-last[1])-abs(scene.dx-last[0]))/abs(scene.dx-last[0]))
        last=scene.dx,at
    assert slip and max(slip)<.2,(key,max(slip or [9]))
    s.deleteLater()
# On the way to the edge of the screen his rock carries him: he walks, he does not run, however wide the screen is.
for wide in (960,3440):
    s=fresh()
    s.right=wide
    run(s,.5)
    assert s.perform('boundary')
    pace,last=[],None
    while s.performing:
        s.advance(1/60)
        scene=s.suit_scene
        walks=scene and scene.pose=='walk'
        if walks and last is not None:pace.append(abs(scene.phase-last)/(2*pi)*60)
        last=scene.phase if walks else None
    assert .8<max(pace)<4,(wide,max(pace))   # rounds of two steps in a second
    s.deleteLater()

# A held pose is not a still one. Where he waits he goes on resting, where he is tired he sits down on his rock, and on a window he sits.
def pictures(key):
    s=fresh()
    run(s,.5)
    assert s.perform(key)
    seen=[]
    while s.performing:
        s.advance(1/60)
        seen.append((s.suit_scene.t if s.suit_scene else -1.,showing(s.hero)))
    s.deleteLater()
    return seen
assert len({k for t,k in pictures('focus_mode') if t>=0 and k in rest})>=30
for key in ('low_power','wake_up'):
    seen=[k for t,k in pictures(key) if t>=0]
    row=[k for k in seen if k in parts.motion['act-sigh']]
    assert len(set(row))>=25 and 'cheer' in seen,(key,len(set(row)))
assert sum(k=='cheer' for t,k in pictures('perch_edge') if t>=0)>150
# The fingers meet when the burst goes off, not after it.
seen=pictures('craft')
assert next(t for t,k in seen if k=='snap')<=2.56-.1
# The open hand goes up under the moon rock and comes down with it.
seen=[k for t,k in pictures('stone_balance')]
assert {'draw-02','draw-04','draw-05'}<=set(seen)

# From the floor the gauntlet comes up before he pushes off.
s=fresh()
run(s,.5)
s.release((260,-240))
s.begin(s.life())
seen=[]
def see():
    k=showing(s.hero)
    if not seen or seen[-1]!=k:seen.append(k)
run(s,4,see)
rise=[k for k in seen[seen.index('idle')+1:] if k!='idle']
assert rise[0]=='snap-00' or 'awaken-14' in rise[0],rise[:4]
s.deleteLater()

# A heavy arm swings from one bubble to the next, it does not jump.
s=start('bubbles')
g,=s.strings
last,most=None,0.
while s.performing:
    s.advance(1/60)
    z=s.spectacle
    now=g.aim.now[0] if z and 1.3<z.t and z.beat<0 else None
    if now is not None and last is not None:most=max(most,abs(now-last))
    last=now
assert .5<most<=110/60+.01,most
clean(s)

# No pose of a story follows straight on another one, and the greeting shows its ways too.
canvas=QImage(4,4,QImage.Format_ARGB32_Premultiplied)
painted=[]
plain=supple.bent
def bent(b,p,key,fresh=True):
    if fresh and (not painted or painted[-1]!=key):painted.append(key)
    plain(b,p,key,fresh)
supple.bent=bent
POSES={'idle','offer','react','cheer','act','snap',*walk}
for key in ('festival','encounter','charging','wake_up','dance_music','wave'):
    s=fresh()
    run(s,2.4)
    painted.clear()
    assert s.perform(key)
    while s.performing:
        s.advance(1/60)
        p=QPainter(canvas)
        s.paint(p)
        p.end()
    cuts=[pair for pair in zip(painted,painted[1:]) if len(POSES.intersection(pair))+len(set(rest).intersection(pair))==2 and not set(pair)<=set(walk) and not set(pair)<=set(rest)]
    assert not cuts,(key,cuts)
    if key=='wave':assert len(set(painted))>=18,len(set(painted))
    s.deleteLater()
supple.bent=plain
print('his own actions, the ways and the walk passed')

# Older packs still use the existing rope performer, even if the pack ID matches.
s=Stage(film.h,film.i,look)
s.c=SimpleNamespace(id='thanos',parts=SimpleNamespace(point=look.parts.point,motion={}))
assert not ready(s.c) and isinstance(performer(s),Swinger)
s.deleteLater()
print('Gauntlet handoffs, interruption and old-pack fallback passed.')
film.close()
finish()
