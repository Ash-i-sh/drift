"""Superman's flight poses and sockets, cues, interruptible catch and return to the notch."""
import random, sys
from math import dist
from types import SimpleNamespace
sys.path[:0] = ['app','build']
from PySide6.QtCore import QEvent, QPointF, Qt
from PySide6.QtGui import QMouseEvent
from cast import Stage
from film import Film, finish
from kinds import sprite_frame
from screen_play import PLAY, menu
from superman import EVENTS, ID, MOVES, Kryptonian, ready
from super_ball import palm
from super_games import GAMES, POINTS

film = Film(size=(960,540),themeSync=False,season='Off',updates='Off',claude=False,codex=False)
look = film.h.packs.cast[ID]
parts = look.parts
assert ready(look) and set(MOVES)<=set(look.tricks)
assert not ready(SimpleNamespace(id=ID,parts=SimpleNamespace(point=parts.point,motion={})))
for key,image in parts.raw.items():
    if key in ('head','head-shut'):continue
    box = parts.box[key]
    for name in ('carry','other','eye','eye2','mouth','shield'):
        x,y = parts.point(key,name)
        u = round((x-box.x())*image.width()/box.width())
        v = round((y-box.y())*image.height()/box.height())
        assert image.pixelColor(u,v).alpha()>220,(key,name)
for seq in ('hang','climb','greeting'):
    for key in parts.motion[seq]:
        assert parts.point(key,'other')==parts.point('hang','grip')==parts.point(key,'grip')


def stage():
    random.seed(6)
    s = Stage(film.h,film.i,look)
    s.resize(960,540)
    s.left,s.right,s.floor = 0,960,538
    s.anchor = lambda:(480.,30.)
    s.gx,s.gy = 480.,30+s.want
    s.len.snap(s.want)
    s.join()
    s.hang()
    s.next = 1e9
    s.pointer = lambda:(745.,255.)
    return s


def reset(s):
    assert s.hero.mode=='rope' and s.rope and not s.hero.clip_frame
    assert s.hero.aperture is None and not s.hero.hidden
    assert not (s.strings or s.things or s.spectacle or s.grab or s.wings or s.ground_rows)
    s.deleteLater()


s = stage()
assert s.hoverer is Kryptonian
popup = menu(s)
assert [a.text() for a in popup.actions() if a.text()]==[*PLAY.values(),*MOVES.values(),'Companion settings…']
seen = set()
for _ in range(300):
    s.advance(1/60)
    seen.add(sprite_frame(s.hero))
assert seen==set(parts.motion['sky-drift']+parts.motion['sky-blink'])
film.h.o.update(displayActions='Often',calm=False)
for trigger,move in EVENTS.items():assert s.director._scene(trigger)==move
film.h.o['displayActions'] = 'Off'
for trigger in EVENTS:assert s.director._scene(trigger) is None
reset(s)

for key in (*MOVES,*GAMES):
    s = stage()
    if key in MOVES:
        popup = menu(s)
        action, = [a for a in popup.actions() if a.text()==MOVES[key]]
        action.trigger()
        assert s.lasttrick==key or s.pending_trick==key
    else:
        assert s.perform(key)
    frames = set()
    for i in range(1500):
        s.advance(1/30)
        if not i and key in GAMES:
            game = s.spectacle
            assert type(game)==GAMES[key]
        if not s.performing:break
        if s.hero.clip_frame:frames.add(s.hero.clip_frame)
    assert not s.performing and len(frames)>9 and 'hang' not in frames,(key,frames)
    if key=='sonic_clap':assert 'ward-12' in frames
    if key=='solar_charge':assert 'ward-05' in frames
    if key=='sky_rescue':assert 'channel-15' in frames
    if key=='stars':assert len(game.picture.points)==len(POINTS) and all(game.picture.sent)
    if key=='bubbles':
        assert game.count==len(game.rows) and game.shots
        assert 'sweep-12' in frames
    if key=='planes':
        assert 'bolt-09' in frames
        for row in game.rows:
            assert row['sent'] and dist(game.course(row,row['born']),row['sent'])<.01
    if key=='ribbon':assert game.tip and game.path and {'flight-13','rise-13'}<=frames,frames
    print(key,len(frames),'poses')
    reset(s)


def throw(s,ball,vx):
    pt = QPointF(ball.x,ball.y)
    s.mousePressEvent(QMouseEvent(QEvent.MouseButtonPress,pt,pt,Qt.LeftButton,Qt.LeftButton,Qt.NoModifier))
    for _ in range(26):s.advance(1/60)
    assert s.grab is ball and not ball.fixed and not ball.front
    s.throw = vx,-580.
    s.mouseReleaseEvent(QMouseEvent(QEvent.MouseButtonRelease,pt,pt,Qt.LeftButton,Qt.NoButton,Qt.NoModifier))


s = stage()
assert s.perform('fetch')
for _ in range(145):s.advance(1/60)
ball, = s.things
g, = s.strings
for vx in (-930.,820.):
    # Grab the first throw during the catch, then wait for the second delivery.
    throw(s,ball,vx)
    for i in range(320):
        s.advance(1/60)
        if ball.fixed:break
    assert ball.fixed and ball.front and i>20
    for _ in range(22):
        before = ball.x,ball.y
        s.advance(1/60)
        assert ball.fixed and dist(before,(ball.x,ball.y))<32
    assert s.hero.clip_frame.startswith('channel-')
for _ in range(212):s.advance(1/60)
assert s.hero.clip_frame=='channel-15'
assert dist((ball.x,ball.y),palm(g,ball))<.1 and dist(palm(g,ball),s.pointer())<34
throw(s,ball,935.)
s.clear()
s.begin(s.life())
reset(s)
for key in (*GAMES,*MOVES):
    s = stage()
    assert s.perform(key)
    for _ in range(137):s.advance(1/60)
    s.clear()
    s.begin(s.life())
    reset(s)
print('Superman passed the hover, power, game, mid-catch grab and interruption checks.')
film.close()
finish()
