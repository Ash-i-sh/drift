"""Exercise Doctor Doom’s painted sockets, desktop cues and interruptible gauntlet games."""
import math,random,sys
from types import SimpleNamespace
sys.path[:0]=['app','build']
from PySide6.QtCore import QEvent,QPointF,Qt
from PySide6.QtGui import QImage,QMouseEvent,QPainter
import supple
from cast import Stage
from doom import EVENTS,ID,MOVES,Monarch,ready
from doom_ball import palm
from doom_games import GAMES,MASK
from film import Film,finish
from kinds import sprite_frame
from performer import Swinger,performer
from screen_play import PLAY,menu

CUT=3.9           # body units in one tick of 1/60 s
ALLOWED={}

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

# The hovering salute raises a palm and returns to the same drifting pose.
s=stage()
assert s.perform('wave')
wave=[]
for _ in range(120):
    s.advance(1/60)
    if s.hero.sprite_action:
        k=sprite_frame(s.hero)
        if not wave or k!=wave[-1]:wave.append(k)
row=parts.motion['doom-channel']
poses=[k for k in wave if k in row]
assert tuple(poses)==row[-len(poses):] and len(poses)>=len(row)-2,wave
fine=set(parts.motion['doom-channel-fine'])
assert len(fine)>len(set(row)) and len(fine-set(wave))<=2,wave         # and the pictures between the poses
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


def far(a,b):
    return max(math.dist(parts.point(a,name),parts.point(b,name)) for name in ('carry','other'))


def shown(s):
    rig=getattr(s.suit_scene,'rig',None)
    return rig.key if rig else sprite_frame(s.hero)


# At rest he breathes, and the breath keeps time with the way he bobs: 64 pictures in two bobs.
s=stage()
row=parts.motion['doom-rest']
seen,quiet,own=[],0,set()
while quiet<480:                         # he does things of his own in between: look at a stretch without one
    s.advance(1/60)
    assert s.clock<240,'He never rests'
    quiet=quiet+1 if not s.hero.sprite_action and s.hero.mode=='rope' else 0
    if s.hero.sprite_action:own.add(s.hero.sprite_action[0])
    seen.append((s.clock,sprite_frame(s.hero)))
assert len({k for _,k in seen[-320:]})==len(row)==64,'He stands still between two pictures'
for t,k in seen[-320:]:
    late=(row.index(k)-t*2.45/(4*math.pi)*64)%64
    assert late<.01 or late>62.9,(t,k,late)
s.deleteLater()

# The poses of the great moves are all still there, with pictures in between, and the moves take as long as before.
old={k for name,row in parts.motion.items() if not name.endswith('-fine') for k in row}
new={k for name,row in parts.motion.items() if name.endswith('-fine') for k in row}-old
for key,long in (('mirror_gate',8.12),('iron_ward',8.05),('gauntlet_charge',8.05)):
    s=stage()
    assert s.perform(key)
    seen,first=[],s.clock
    while s.performing:
        s.advance(1/60)
        seen.append(shown(s))
        assert s.clock-first<12
    assert len(new&set(seen))>=20 and abs(s.clock-first-long)<.06,(key,s.clock-first)
    print(key,round(s.clock-first,2),'seconds',len(set(seen)),'pictures')
    s.deleteLater()

# From any picture to any other he goes over pictures in between. No hand is somewhere else at once.
for key in (*MOVES,*parts.own,'character_bit','patrol','ledge','perch_edge','charging','delivery','wake_up','transfer','wave'):
    s=stage()
    for _ in range(90):s.advance(1/60)
    assert s.perform(key),key
    last,cuts=shown(s),0
    for _ in range(900):
        s.advance(1/60)
        k=shown(s)
        if k!=last and far(k,last)>CUT:cuts+=1
        last=k
        if not s.performing and not s.hero.sprite_action:break
    assert cuts<=ALLOWED.get(key,0),(key,cuts)
    s.deleteLater()


# His own actions are never a way to somewhere else: no green eyes and no cape in the middle of a game.
own={k for name,row in parts.motion.items() if name.startswith('act-') for k in row[1:-1]}
for key in GAMES:
    s=start(key)
    seen,last=set(),shown(s)
    for _ in range(960):
        s.advance(1/60)
        k=shown(s)
        assert far(k,last)<CUT,(key,last,k)
        seen.add(k)
        last=k
    assert not own&seen,(key,sorted(own&seen))
    s.clear()
    s.deleteLater()

# Broken off in the middle of one of them he goes back without a flash of another, and his cape never lets the desktop through.
for name in parts.own:
    others={k for other,row in parts.motion.items() if other.startswith('act-') and other!=name for k in row[1:-1]}
    for at in (.2,.35,.5,.7):
        s=stage()
        for _ in range(60):s.advance(1/60)
        for n in range(60):
            s.hero.sprite_action=name,at*n/60
            s.advance(1/60)
            shown(s)
        s.hero.sprite_action=None
        for _ in range(40):
            s.advance(1/60)
            k=shown(s)
            page=QImage(8,8,QImage.Format_ARGB32_Premultiplied)
            p=QPainter(page)
            s.hero.hoverer.paint(s.hero,p,k)
            p.end()
            assert k not in others,(name,at,k)
            now,_,before,_,_=s.hero.melting
            assert not before or now not in own and before not in own,(name,at,before,now)
        s.deleteLater()

# He floats through his stories, and does not stand up for a moment when one begins or ends.
standing=set(parts.motion['idle'])
for key in ('craft','festival','charging','cursor','dance_music','wake_up'):
    s=stage()
    assert s.perform(key),key
    for _ in range(600):
        s.advance(1/60)
        assert not (s.suit_scene and shown(s) in standing),(key,shown(s))
        if not s.performing:break
    s.deleteLater()

# Torn off his place he lifts his arm, as painted, and gets there without a cut.
s=stage()
for _ in range(60):s.advance(1/60)
b=s.hero
x,y=b.x,b.y


def mouse(kind,x,y):
    pt=QPointF(x,y)
    button=Qt.NoButton if kind==QEvent.MouseMove else Qt.LeftButton
    e=QMouseEvent(kind,pt,pt,button,Qt.NoButton if kind==QEvent.MouseButtonRelease else Qt.LeftButton,Qt.NoModifier)
    {QEvent.MouseButtonPress:s.mousePressEvent,QEvent.MouseMove:s.mouseMoveEvent,QEvent.MouseButtonRelease:s.mouseReleaseEvent}[kind](e)


mouse(QEvent.MouseButtonPress,x,y)
assert s.grab is b
seen=[shown(s)]
for n in range(90):
    a=min(1.,n/60)
    mouse(QEvent.MouseMove,x-420*math.sin(a*math.pi/2),y+330*a*a)
    s.advance(1/60)
    seen.append(shown(s))
assert 'hang' in seen,seen
assert all(far(a,c)<5.5 for a,c in zip(seen,seen[1:])),'A cut on the way to the raised arm'
mouse(QEvent.MouseButtonRelease,x-420,y+330)
s.clear()
s.deleteLater()

# Two pictures of the rest are truly mixed: what is solid stays solid, and the edge of the cape is not there twice.
s=stage()
b=s.hero
for _ in range(400):
    s.advance(1/60)
    if b.sprite_action or b.mode!='rope':continue
    key=shown(s)

    def picture(draw):
        im=QImage(400,400,QImage.Format_ARGB32_Premultiplied)
        im.fill(0)
        p=QPainter(im)
        p.translate(200,200)
        p.scale(7,7)
        draw(p)
        p.end()
        return im


    mixed=picture(lambda p:supple.draw(b,p,key))
    now,since,before=b.melting[:3]
    k=(s.clock-since+.017)/(b.melting[3]+.017)
    if not before or not .35<k<.65:continue
    one,two=(picture(lambda p:supple.bent(b,p,q)) for q in (before,now))
    worst=max(abs(mixed.pixelColor(x,y).alpha()-(1-k)*one.pixelColor(x,y).alpha()-k*two.pixelColor(x,y).alpha()) for y in range(0,400,3) for x in range(0,400,3))
    assert worst<4,('The pictures are not mixed',worst)
    break
else:raise AssertionError('No picture turned into the next')
s.deleteLater()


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
